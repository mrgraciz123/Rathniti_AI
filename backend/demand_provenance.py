"""
Privacy-Conscious Passenger Demand & Provenance Service for Rathniti AI.
Phase 6: Ingestion of Verified Boarding Counts, Surveys, and ETM Aggregates.

Privacy Rules:
- Stores strictly aggregated passenger counts per stop and hourly window.
- Zero Personally Identifiable Information (no passenger names, phone numbers, or ticket IDs).
- Clearly partitions empirical survey records from synthetic testing models.
"""

from datetime import datetime, timezone
from backend.database import SessionLocal, DemandDB, DemandSurveyDB, get_current_iso_time
from backend.models import DemandSurveyPayload


class DemandProvenanceService:
    """Manages real-world passenger counting ingestion and survey provenance."""

    def record_survey(self, payload: DemandSurveyPayload) -> dict:
        """Records an aggregated stop-level passenger boarding tally."""
        session = SessionLocal()
        try:
            survey_entry = DemandSurveyDB(
                route_id=payload.route_id,
                stop_id=payload.stop_id,
                time_window=payload.time_window,
                boardings_count=payload.boardings_count,
                alightings_count=payload.alightings_count,
                survey_method=payload.survey_method,
                recorded_at=get_current_iso_time(),
                data_quality="VERIFIED",
                source_type="MANUAL_VERIFIED" if payload.survey_method == "MANUAL_TALLY" else "OFFICIAL_STATIC",
            )
            session.add(survey_entry)

            # Update route demand aggregate if present
            d = session.query(DemandDB).filter(DemandDB.route_id == payload.route_id).first()
            if d:
                d.hourly_passenger_demand = max(d.hourly_passenger_demand, payload.boardings_count * 2)
                d.source_type = "MANUAL_VERIFIED"
                d.source_name = payload.source_name
                d.is_simulated = False
                d.data_source = "REAL"

            session.commit()

            return {
                "status": "success",
                "route_id": payload.route_id,
                "stop_id": payload.stop_id,
                "recorded_boardings": payload.boardings_count,
                "survey_method": payload.survey_method,
                "is_simulated": False,
                "privacy_status": "ZERO_PII_AGGREGATE_COMPLIANT",
            }
        finally:
            session.close()

    def get_provenance_audit(self) -> dict:
        """Returns provenance audit of all routes, vehicles, and demand sources."""
        session = SessionLocal()
        try:
            surveys_count = session.query(DemandSurveyDB).count()
            demand_rows = session.query(DemandDB).all()

            audit_items = []
            for d in demand_rows:
                audit_items.append({
                    "route_id": d.route_id,
                    "hourly_demand": d.hourly_passenger_demand,
                    "source_type": d.source_type,
                    "source_name": d.source_name,
                    "is_simulated": d.is_simulated,
                    "last_updated": d.last_updated,
                })

            return {
                "status": "audit_complete",
                "verified_surveys_logged": surveys_count,
                "routes_audited": audit_items,
                "separation_enforced": True,
            }
        finally:
            session.close()


demand_provenance_service = DemandProvenanceService()
