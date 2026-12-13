# Routing & Opportunistic Test Scenarios

Deterministic scenarios supported by `AvailabilityEvaluator` (`scenario` parameter on `POST /api/journeys/recommend` and `POST /api/journeys/recalculate`):

1. **`normal`**: Baseline simulated bus (`RTH-101..105`) and simulated Metro (`METRO-LKO-NS`) availability.
2. **`bus_delay`**: Injects `+720s` (`+12 min`) delay on `ROUTE-LKO-101` and `LCTSL-101`, triggering `DELAYED` status and reranking toward faster alternatives.
3. **`missed_transfer`**: Injects `+900s` (`+15 min`) delay on `ROUTE-LKO-101`, breaking scheduled connections and triggering replanning.
4. **`alternative_boarding`**: Marks `LCTSL-101` primary boarding stop unserved, triggering nearby alternative boarding stops within `max_walking_distance_m`.
5. **`service_disruption`**: Marks `ROUTE-LKO-101` `UNAVAILABLE`, excluding it from feasible RAPTOR rounds.
6. **`high_demand`**: Marks `ROUTE-LKO-101` / `LCTSL-101` as `LIMITED_CAPACITY` (`+180s` boarding delay).
