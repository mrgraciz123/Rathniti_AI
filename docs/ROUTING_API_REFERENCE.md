# Routing & Trajectory API Reference

All endpoints support both `/...` and `/api/...` prefixes.

| Method | Path | Purpose | Demo Mode | Production Mode (Unconnected) |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/vehicles/{vehicle_id}/predicted-route` | Upcoming stops, ETAs, delay, confidence, provenance | `200` (`SIMULATED`) | `503 UNAVAILABLE` |
| `POST` | `/api/journeys/recommend` | Multimodal RAPTOR + opportunistic recommendations | `200` (`SIMULATED`) | `503 UNAVAILABLE` |
| `POST` | `/api/journeys/recalculate` | Dynamic replanning with stability threshold | `200` (`SIMULATED`) | `503 UNAVAILABLE` |
| `GET` | `/api/journeys/{journey_id}` | Retrieve stored journey recommendation session | `200` | `503 UNAVAILABLE` |
| `GET` | `/api/journeys/{journey_id}/alternatives` | List alternative itineraries for a session | `200` | `503 UNAVAILABLE` |
| `POST` | `/api/optimize` | Capacity-aware operator fleet optimization | `200` (`SIMULATED`) | `503 UNAVAILABLE` |
