# Multimodal Routing Architecture

## Overview
Rathniti AI implements a modular multimodal journey planning stack under `backend/routing/`:

- **`network_loader.py`**: Loads verified `TransitStopDB`, `TransitRouteDB`, `TransitTripDB`, `TransitStopTimeDB`, and `TransitTransferDB` records when present. In `production` mode without verified GTFS data, it fails closed (`is_available=False`, `provenance="UNAVAILABLE"`). In `demo`, `development`, and `testing` modes, it loads `backend/ml/data/gtfs_dev_fixture/` plus a deterministic simulated Lucknow Metro North-South corridor (`METRO-LKO-NS`) tagged `SIMULATED`.
- **`raptor.py`**: Implements Round-Based Public Transit Routing (RAPTOR) over `(BUS, METRO, WALK)` modes with configurable `max_transfers`, `max_walking_distance_m`, and `accessibility_required`.
- **Walking Integration**: Uses `walking_registry.get_active()` (`WalkingGraph` A* over OSM pedestrian data) when an OSM walking dataset is imported. When no OSM dataset is imported (`walking_graph_imported=False`), inter-stop transfers use bounded proximity (`<= 450 m` at `1.25 m/s`) and explicitly flag the missing OSM dependency.
