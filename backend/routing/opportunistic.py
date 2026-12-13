"""
Dynamic Opportunistic Multimodal Journey Recommendation Engine.

Combines:
- RAPTOR multimodal search (Bus + Metro + Walking)
- Availability-aware candidate filtering
- Opportunistic alternative boarding stop evaluation
- Normalized multi-criteria reranking
- Dynamic replanning with configurable stability thresholds
- Grounded, calculation-backed explanations
"""

from datetime import datetime, timezone
import copy
import threading
import time
from typing import Dict, List, Optional, Tuple
import uuid

from backend.routing.availability import availability_evaluator
from backend.routing.models import (
    AvailabilityState,
    JourneyCandidate,
    JourneyPreferences,
    JourneyStopRef,
    ProvenanceLabel,
    RecalculateJourneyRequest,
    RecalculateJourneyResponse,
    RecommendJourneyRequest,
    RecommendJourneyResponse,
    ScoringWeights,
)
from backend.routing.network_loader import load_transit_network, parse_gtfs_time_secs
from backend.routing.raptor import haversine_m, resolve_stops, run_raptor
from backend.sustainability_service import compute_journey_sustainability


_JOURNEY_STORE: Dict[str, dict] = {}
_JOURNEY_STORE_LOCK = threading.RLock()
DEFAULT_SESSION_TTL_SECONDS = 3600.0


def _reliability_penalty(state: AvailabilityState) -> float:
    return {
        "AVAILABLE": 0.0,
        "LIMITED_CAPACITY": 0.35,
        "DELAYED": 0.75,
        "UNAVAILABLE": 1.0,
        "UNKNOWN": 1.0,
    }[state]


def _effective_weights(prefs: JourneyPreferences, custom: Optional[ScoringWeights]) -> ScoringWeights:
    w = custom.model_copy() if custom else ScoringWeights()
    if prefs.prefer_fewer_transfers:
        w.transfer_weight += 0.15
        w.duration_weight = max(0.15, w.duration_weight - 0.10)
    if prefs.prefer_shorter_duration:
        w.duration_weight += 0.05
    total = w.duration_weight + w.waiting_weight + w.walking_weight + w.transfer_weight + w.reliability_weight
    if total > 0:
        w.duration_weight /= total
        w.waiting_weight /= total
        w.walking_weight /= total
        w.transfer_weight /= total
        w.reliability_weight /= total
    return w


def score_and_rank_candidates(
    candidates: List[JourneyCandidate],
    prefs: JourneyPreferences,
    weights: Optional[ScoringWeights] = None,
) -> List[JourneyCandidate]:
    """Normalizes duration, wait, walk, transfers, and reliability to [0, 1] before scoring."""
    if not candidates:
        return []

    w = _effective_weights(prefs, weights)
    max_dur = max(max(c.total_duration_minutes for c in candidates), 30.0)
    max_wait = max(max(c.waiting_duration_minutes for c in candidates), 15.0)
    max_walk = max(prefs.max_walking_distance_m, 1.0)
    max_tx = max(prefs.max_transfers, 1)

    for c in candidates:
        n_dur = min(1.0, c.total_duration_minutes / max_dur)
        n_wait = min(1.0, c.waiting_duration_minutes / max_wait)
        n_walk = min(1.0, c.walking_distance_meters / max_walk)
        n_tx = min(1.0, c.transfer_count / max_tx)
        n_rel = _reliability_penalty(c.availability)

        c.score = round(
            w.duration_weight * n_dur
            + w.waiting_weight * n_wait
            + w.walking_weight * n_walk
            + w.transfer_weight * n_tx
            + w.reliability_weight * n_rel,
            4,
        )

    candidates.sort(key=lambda c: (c.score, c.total_duration_minutes, c.transfer_count))
    return candidates


def _route_signature(c: JourneyCandidate) -> Tuple[str, ...]:
    return tuple(f"{l.mode}:{l.route_id}" for l in c.transport_legs if l.mode != "WALK")


def _attach_explanations(ranked: List[JourneyCandidate], avail_map: dict) -> None:
    if not ranked:
        return
    best = ranked[0]
    next_best = ranked[1] if len(ranked) > 1 else None

    unavailable_routes = [
        rid for rid, info in avail_map.items()
        if info.availability in {"UNAVAILABLE", "DELAYED"}
    ]

    for idx, c in enumerate(ranked):
        reasons: List[str] = []
        if idx == 0 and next_best is not None:
            saved_min = round(next_best.total_duration_minutes - c.total_duration_minutes, 1)
            if saved_min >= 1.0:
                reasons.append(f"Saves an estimated {saved_min:g} min compared to next alternative.")
            walk_saved = round(next_best.walking_distance_meters - c.walking_distance_meters)
            if walk_saved >= 50:
                reasons.append(f"Reduces walking by {walk_saved} meters.")
        if c.transfer_count == 0:
            reasons.append("Direct journey with zero transfers.")
        else:
            modes = " + ".join(dict.fromkeys(l.mode for l in c.transport_legs if l.mode != "WALK"))
            reasons.append(f"Multimodal {modes} connection with {c.transfer_count} transfer(s).")

        if c.is_alternative_boarding and c.boarding_stops:
            b = c.boarding_stops[0]
            walk_m = round(c.walking_distance_meters)
            c.alternative_boarding_note = f"Board at nearby stop {b.stop_name} ({walk_m}m walk)."
            reasons.append(c.alternative_boarding_note)

        if unavailable_routes and c.availability == "AVAILABLE":
            reasons.append(f"Avoids delayed/unavailable service on {', '.join(sorted(unavailable_routes)[:2])}.")

        c.explanations = reasons


class OpportunisticJourneyEngine:
    """Orchestrates multimodal candidate generation, reranking, and replanning.

    Note: Sessions are stored in-memory with thread-safe locking and TTL expiry;
    they do not persist across backend process restarts.
    """

    def __init__(self, session_ttl_seconds: float = DEFAULT_SESSION_TTL_SECONDS) -> None:
        self.session_ttl_seconds = session_ttl_seconds

    @staticmethod
    def _purge_expired_locked(now: float) -> None:
        expired_ids = [
            jid for jid, entry in _JOURNEY_STORE.items()
            if now >= float(entry.get("expires_at", float("inf")))
        ]
        for jid in expired_ids:
            _JOURNEY_STORE.pop(jid, None)

    def recommend(self, req: RecommendJourneyRequest) -> RecommendJourneyResponse:
        return self._recommend_internal(req, store_session=True)

    def _recommend_internal(
        self,
        req: RecommendJourneyRequest,
        store_session: bool = True,
    ) -> RecommendJourneyResponse:
        net = load_transit_network()
        if not net.is_available:
            return RecommendJourneyResponse(
                journey_id=None,
                availability="UNAVAILABLE",
                provenance="UNAVAILABLE",
                walking_graph_imported=net.walking_graph_imported,
                recommended_journey=None,
                alternatives=[],
                missing_dependencies=net.missing_dependencies,
                message="No verified multimodal transit schedule is currently available.",
            )

        origin_stops = resolve_stops(
            net, req.origin, req.origin_lat, req.origin_lon, req.preferences.max_walking_distance_m
        )
        dest_stops = resolve_stops(
            net, req.destination, req.destination_lat, req.destination_lon, req.preferences.max_walking_distance_m
        )
        if not origin_stops or not dest_stops:
            return RecommendJourneyResponse(
                journey_id=None,
                availability="UNAVAILABLE",
                provenance=net.provenance,  # type: ignore[arg-type]
                walking_graph_imported=net.walking_graph_imported,
                recommended_journey=None,
                alternatives=[],
                missing_dependencies=net.missing_dependencies,
                message="Could not resolve valid origin or destination stops within walking distance.",
            )

        dep_str = (req.departure_time or "08:00").strip()
        try:
            dep_secs = parse_gtfs_time_secs(dep_str)
        except ValueError:
            return RecommendJourneyResponse(
                journey_id=None,
                availability="UNAVAILABLE",
                provenance=net.provenance,  # type: ignore[arg-type]
                walking_graph_imported=net.walking_graph_imported,
                message=f"Invalid departure_time '{dep_str}'. Expected HH:MM.",
            )

        origin_label = req.origin or origin_stops[0][0].stop_name
        dest_label = req.destination or dest_stops[0][0].stop_name

        # BUG-001: Detect identical resolved origin & destination (or co-located hub <50m) before running RAPTOR.
        primary_origin = origin_stops[0][0]
        primary_dest = dest_stops[0][0]
        if (
            primary_origin.stop_id == primary_dest.stop_id
            or haversine_m(
                primary_origin.latitude,
                primary_origin.longitude,
                primary_dest.latitude,
                primary_dest.longitude,
            ) < 50.0
        ):
            stop_ref = JourneyStopRef(
                stop_id=primary_origin.stop_id,
                stop_name=primary_origin.stop_name,
                latitude=primary_origin.latitude,
                longitude=primary_origin.longitude,
            )
            same_stop_candidate = JourneyCandidate(
                journey_id=f"same-stop-{uuid.uuid4().hex[:8]}",
                origin=origin_label,
                destination=dest_label,
                departure_time=dep_str,
                estimated_arrival_time=dep_str,
                total_duration_minutes=0.0,
                walking_duration_minutes=0.0,
                waiting_duration_minutes=0.0,
                transit_duration_minutes=0.0,
                walking_distance_meters=0.0,
                transfer_count=0,
                transport_legs=[],
                boarding_stops=[stop_ref],
                alighting_stops=[stop_ref],
                interchange_points=[],
                availability="AVAILABLE",
                feasibility_status="FEASIBLE",
                provenance=net.provenance,  # type: ignore[arg-type]
                score=0.0,
                is_alternative_boarding=False,
                explanations=[
                    f"ALREADY_AT_DESTINATION: Origin and destination both resolve to {primary_origin.stop_name}; no transit journey required."
                ],
                sustainability=compute_journey_sustainability([]).model_dump(),
            )
            session_id = f"session-{uuid.uuid4().hex[:10]}" if store_session else None
            response = RecommendJourneyResponse(
                journey_id=session_id,
                availability="AVAILABLE",
                provenance=net.provenance,  # type: ignore[arg-type]
                walking_graph_imported=net.walking_graph_imported,
                recommended_journey=same_stop_candidate,
                alternatives=[],
                rejected_count=0,
                missing_dependencies=net.missing_dependencies,
                message=f"Already at destination ({primary_origin.stop_name}); no transit or walking leg required.",
            )
            if store_session and session_id is not None:
                now = time.time()
                with _JOURNEY_STORE_LOCK:
                    self._purge_expired_locked(now)
                    _JOURNEY_STORE[session_id] = {
                        "original_request": req.model_dump(),
                        "original_response": response.model_dump(),
                        "latest_response": response.model_dump(),
                        "recalculation_history": [],
                        "created_at": now,
                        "last_accessed_at": now,
                        "expires_at": now + self.session_ttl_seconds,
                    }
            return response

        avail_map = availability_evaluator.evaluate_network_availability(
            list(net.routes.keys()), scenario=req.scenario
        )

        origin_coords = (req.origin_lat, req.origin_lon) if (req.origin_lat is not None and req.origin_lon is not None) else None
        dest_coords = (req.destination_lat, req.destination_lon) if (req.destination_lat is not None and req.destination_lon is not None) else None

        # Pass 1: Primary RAPTOR across all allowed stops & routes
        all_candidates = run_raptor(
            net=net,
            origin_stops=origin_stops,
            dest_stops=dest_stops,
            departure_secs=dep_secs,
            prefs=req.preferences,
            availability_map=avail_map,
            origin_label=origin_label,
            dest_label=dest_label,
            origin_coords=origin_coords,
            dest_coords=dest_coords,
        )

        # Pass 2: Opportunistic alternative boarding & alternative route diversity
        seen_sigs = {_route_signature(c) for c in all_candidates}
        for stop_node, _, _ in origin_stops[:4]:
            alt_cands = run_raptor(
                net=net,
                origin_stops=origin_stops,
                dest_stops=dest_stops,
                departure_secs=dep_secs,
                prefs=req.preferences,
                availability_map=avail_map,
                origin_label=origin_label,
                dest_label=dest_label,
                forced_origin_stop_id=stop_node.stop_id,
                origin_coords=origin_coords,
                dest_coords=dest_coords,
            )
            for c in alt_cands:
                sig = _route_signature(c)
                if sig not in seen_sigs:
                    seen_sigs.add(sig)
                    all_candidates.append(c)

        if all_candidates:
            primary_routes = {
                l.route_id for l in all_candidates[0].transport_legs
                if l.route_id is not None
            }
            if primary_routes:
                div_cands = run_raptor(
                    net=net,
                    origin_stops=origin_stops,
                    dest_stops=dest_stops,
                    departure_secs=dep_secs,
                    prefs=req.preferences,
                    availability_map=avail_map,
                    origin_label=origin_label,
                    dest_label=dest_label,
                    blocked_routes=primary_routes,
                    origin_coords=origin_coords,
                    dest_coords=dest_coords,
                )
                for c in div_cands:
                    sig = _route_signature(c)
                    if sig not in seen_sigs:
                        seen_sigs.add(sig)
                        all_candidates.append(c)

        if not all_candidates:
            return RecommendJourneyResponse(
                journey_id=None,
                availability="UNAVAILABLE",
                provenance=net.provenance,  # type: ignore[arg-type]
                walking_graph_imported=net.walking_graph_imported,
                recommended_journey=None,
                alternatives=[],
                missing_dependencies=net.missing_dependencies,
                message="No feasible journey found matching constraints and current service availability.",
            )

        ranked = score_and_rank_candidates(all_candidates, req.preferences, req.weights)
        _attach_explanations(ranked, avail_map)
        for cand in ranked:
            cand.sustainability = compute_journey_sustainability(cand.transport_legs).model_dump()

        session_id = f"session-{uuid.uuid4().hex[:10]}" if store_session else None
        best = ranked[0]
        alternatives = ranked[1:5]

        response = RecommendJourneyResponse(
            journey_id=session_id,
            availability=best.availability,
            provenance=best.provenance,
            walking_graph_imported=net.walking_graph_imported,
            recommended_journey=best,
            alternatives=alternatives,
            missing_dependencies=net.missing_dependencies,
            message=f"Found {len(ranked)} feasible journey option(s) ({best.provenance}).",
        )

        if store_session and session_id is not None:
            now = time.time()
            with _JOURNEY_STORE_LOCK:
                self._purge_expired_locked(now)
                _JOURNEY_STORE[session_id] = {
                    "original_request": req.model_dump(),
                    "original_response": response.model_dump(),
                    "latest_response": response.model_dump(),
                    "recalculation_history": [],
                    "created_at": now,
                    "last_accessed_at": now,
                    "expires_at": now + self.session_ttl_seconds,
                }
        return response

    def get_journey(self, journey_id: str) -> Optional[RecommendJourneyResponse]:
        now = time.time()
        with _JOURNEY_STORE_LOCK:
            self._purge_expired_locked(now)
            stored = _JOURNEY_STORE.get(journey_id)
            if not stored:
                return None
            stored["last_accessed_at"] = now
            return RecommendJourneyResponse(**copy.deepcopy(stored["latest_response"]))

    def get_original_journey(self, journey_id: str) -> Optional[RecommendJourneyResponse]:
        now = time.time()
        with _JOURNEY_STORE_LOCK:
            self._purge_expired_locked(now)
            stored = _JOURNEY_STORE.get(journey_id)
            if not stored:
                return None
            stored["last_accessed_at"] = now
            return RecommendJourneyResponse(**copy.deepcopy(stored["original_response"]))

    def recalculate(self, req: RecalculateJourneyRequest) -> Optional[RecalculateJourneyResponse]:
        with _JOURNEY_STORE_LOCK:
            now = time.time()
            self._purge_expired_locked(now)
            stored = _JOURNEY_STORE.get(req.journey_id)
            if not stored:
                return None
            orig_resp = RecommendJourneyResponse(**copy.deepcopy(stored["original_response"]))
            orig_req = RecommendJourneyRequest(**copy.deepcopy(stored["original_request"]))

            orig_best = orig_resp.recommended_journey

            updated_req = orig_req.model_copy(
                update={
                    "origin": req.origin or orig_req.origin,
                    "destination": req.destination or orig_req.destination,
                    "origin_lat": req.origin_lat if req.origin_lat is not None else orig_req.origin_lat,
                    "origin_lon": req.origin_lon if req.origin_lon is not None else orig_req.origin_lon,
                    "destination_lat": req.destination_lat if req.destination_lat is not None else orig_req.destination_lat,
                    "destination_lon": req.destination_lon if req.destination_lon is not None else orig_req.destination_lon,
                    "departure_time": req.departure_time or orig_req.departure_time,
                    "preferences": req.preferences or orig_req.preferences,
                    "scenario": req.scenario,
                }
            )

            new_resp = self._recommend_internal(updated_req, store_session=False)
            new_resp.journey_id = req.journey_id
            new_best = new_resp.recommended_journey

            if new_best is None:
                now_after = time.time()
                stored["latest_response"] = new_resp.model_dump()
                stored["last_accessed_at"] = now_after
                stored["expires_at"] = now_after + self.session_ttl_seconds
                stored["recalculation_history"].append(
                    {"scenario": req.scenario, "reason_code": "PREVIOUS_SERVICE_UNAVAILABLE", "recommendation_changed": (orig_best is not None)}
                )
                return RecalculateJourneyResponse(
                    journey_id=req.journey_id,
                    recalculated=True,
                    recommendation_changed=(orig_best is not None),
                    reason_code="PREVIOUS_SERVICE_UNAVAILABLE",
                    reason="Previous journey is no longer feasible under updated availability.",
                    original_journey=orig_best.model_copy(deep=True) if orig_best else None,
                    previous_journey=orig_best.model_copy(deep=True) if orig_best else None,
                    recommended_journey=None,
                    alternatives=[],
                    provenance=new_resp.provenance,
                    availability="UNAVAILABLE",
                )

            if orig_best is None:
                changed = True
                reason_code = "BETTER_ALTERNATIVE_FOUND"
                reason = "A feasible journey became available."
            else:
                orig_sig = _route_signature(orig_best)
                all_new = [new_best] + new_resp.alternatives
                matching_orig = next((c for c in all_new if _route_signature(c) == orig_sig), None)

                if matching_orig is None:
                    changed = True
                    reason_code = "PREVIOUS_SERVICE_UNAVAILABLE"
                    next_route = new_best.transport_legs[0].route_id if new_best.transport_legs else "alternative"
                    reason = f"Original route became unavailable under '{req.scenario}' conditions; switched to {next_route or 'alternative'}."
                elif _route_signature(new_best) == orig_sig:
                    changed = False
                    if matching_orig.availability == "DELAYED":
                        reason_code = "PREVIOUS_SERVICE_DELAYED"
                        reason = "Original route is delayed, but no faster or more reliable alternative exists within constraints."
                    else:
                        reason_code = "NO_MATERIAL_IMPROVEMENT"
                        reason = "Original recommendation remains optimal."
                else:
                    score_gain = matching_orig.score - new_best.score
                    if matching_orig.availability == "UNAVAILABLE":
                        changed = True
                        reason_code = "PREVIOUS_SERVICE_UNAVAILABLE"
                        reason = f"Original route became unavailable under '{req.scenario}' conditions."
                    elif matching_orig.availability == "DELAYED":
                        changed = True
                        time_diff = round(matching_orig.total_duration_minutes - new_best.total_duration_minutes, 1)
                        reason_code = "PREVIOUS_SERVICE_DELAYED"
                        reason = (
                            f"Replanned because original route is delayed "
                            f"(alternative saves ~{max(0.0, time_diff):g} min)."
                        )
                    elif score_gain > req.stability_threshold:
                        changed = True
                        walk_diff = round(matching_orig.walking_distance_meters - new_best.walking_distance_meters)
                        wait_diff = round(matching_orig.waiting_duration_minutes - new_best.waiting_duration_minutes, 1)
                        time_diff = round(matching_orig.total_duration_minutes - new_best.total_duration_minutes, 1)
                        if walk_diff >= 50:
                            reason_code = "WALKING_DISTANCE_REDUCED"
                            reason = f"Switched to an available alternative reducing walking by {walk_diff} m."
                        elif wait_diff >= 3.0:
                            reason_code = "WAITING_TIME_REDUCED"
                            reason = f"Switched to an available alternative reducing wait time by {wait_diff:g} min."
                        else:
                            reason_code = "BETTER_ALTERNATIVE_FOUND"
                            reason = f"Switched to a higher-scoring available alternative (saves ~{max(0.0, time_diff):g} min)."
                    else:
                        changed = False
                        new_best = matching_orig
                        new_resp.recommended_journey = new_best
                        new_resp.alternatives = [c for c in all_new if _route_signature(c) != orig_sig]
                        reason_code = "NO_MATERIAL_IMPROVEMENT"
                        reason = (
                            f"Kept original recommendation (alternative score gain {score_gain:.3f} <= "
                            f"stability threshold {req.stability_threshold:.2f})."
                        )

            # Preserve original_request & original_response immutably; only update latest_response & history
            now_after = time.time()
            stored["latest_response"] = new_resp.model_dump()
            stored["last_accessed_at"] = now_after
            stored["expires_at"] = now_after + self.session_ttl_seconds
            stored["recalculation_history"].append(
                {"scenario": req.scenario, "reason_code": reason_code, "recommendation_changed": changed}
            )

            return RecalculateJourneyResponse(
                journey_id=req.journey_id,
                recalculated=True,
                recommendation_changed=changed,
                reason_code=reason_code,
                reason=reason,
                original_journey=orig_best.model_copy(deep=True) if orig_best else None,
                previous_journey=orig_best.model_copy(deep=True) if orig_best else None,
                recommended_journey=new_best.model_copy(deep=True),
                alternatives=[a.model_copy(deep=True) for a in new_resp.alternatives],
                provenance=new_resp.provenance,
                availability=new_best.availability,
            )


opportunistic_engine = OpportunisticJourneyEngine()
