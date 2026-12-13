# Dynamic Opportunistic Journey Engine

Implemented in `backend/routing/opportunistic.py` and `backend/routing/availability.py`.

## Capabilities
1. **Availability Evaluation (`AvailabilityEvaluator`)**: Classifies each corridor into `AVAILABLE`, `LIMITED_CAPACITY`, `DELAYED`, `UNAVAILABLE`, or `UNKNOWN`. `UNKNOWN` and `UNAVAILABLE` services are excluded from feasible itineraries.
2. **Opportunistic Alternative Boarding**: Evaluates nearby stops within `max_walking_distance_m` (`forced_origin_stop_id`) and runs route-diversity passes (`blocked_routes`) to surface Bus, Metro, and Bus+Metro alternatives.
3. **Normalized Weighted Reranking (`score_and_rank_candidates`)**: Normalizes `total_duration_minutes`, `waiting_duration_minutes`, `walking_distance_meters`, `transfer_count`, and reliability penalty to `[0, 1]` before applying `ScoringWeights`.
4. **Dynamic Replanning & Stability Threshold**: `recalculate()` preserves the previous recommendation unless it becomes `DELAYED`/`UNAVAILABLE`/infeasible or an alternative improves the normalized score by more than `stability_threshold` (default `0.08`).
5. **Grounded Explanations**: Generates explanations directly from computed time savings, walk differences, transfer counts, and avoided disruptions.
