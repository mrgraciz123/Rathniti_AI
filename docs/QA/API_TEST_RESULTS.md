# Rathniti AI — API & Data Integrity Test Results

**Target:** `http://127.0.0.1:8000` (`RATHNITI_ENV=demo`)  
**OpenAPI Paths Discovered:** `86` (`GET /openapi.json` -> `200 OK`)

---

## 1. Safar Journey & Trajectory Endpoints

| Test Case | Endpoint | HTTP | Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| Valid Bus (`Charbagh Station -> Munshi Pulia`) | `POST /api/journeys/recommend` | `200` | `AVAILABLE`, `20.0m`, `tx=0` | `PASS` |
| Empty Origin (`""`) | `POST /api/journeys/recommend` | `200` | `UNAVAILABLE`, `recommended_journey=None` | `PASS` |
| Identical Stop (`Charbagh Station -> Charbagh Station`) | `POST /api/journeys/recommend` | `200` | `AVAILABLE`, `0.0m`, `tx=0`, `ALREADY_AT_DESTINATION` (`BUG-001` fixed) | `PASS` |
| Invalid Stop (`INVALID_999`) | `POST /api/journeys/recommend` | `200` | `UNAVAILABLE` | `PASS` |
| Return Direction (`Ekana Stadium -> CCS Airport Metro`) | `POST /api/journeys/recommend` | `200` | `AVAILABLE`, Bus + Metro via `direction_id=1` (`BUG-004` fixed) | `PASS` |
| BUS-only (`Charbagh Bus Station -> Patrakar Puram`) | `POST /api/journeys/recommend` | `200` | `AVAILABLE`, `20.0m`, `tx=0` | `PASS` |
| METRO-only (`CCS Airport Metro -> Munshi Pulia Metro`) | `POST /api/journeys/recommend` | `200` | `AVAILABLE`, `28.0m`, `tx=0` | `PASS` |
| WALK-only (`Charbagh Station -> Munshi Pulia`) | `POST /api/journeys/recommend` | `200` | `UNAVAILABLE` (no walk-only itinerary) | `PASS` |
| BUS + METRO + WALK (`CCS Airport Metro -> Ekana Stadium`) | `POST /api/journeys/recommend` | `200` | `AVAILABLE`, `41.0m`, `tx=2` | `PASS` |
| Max Transfers `0` on Multimodal Pair | `POST /api/journeys/recommend` | `200` | `UNAVAILABLE` | `PASS` |
| Max Walk `100m` | `POST /api/journeys/recommend` | `200` | `UNAVAILABLE` | `PASS` |
| Predicted Route (`RTH-101`) | `GET /api/vehicles/RTH-101/predicted-route` | `200` | `AVAILABLE`, `provenance=SIMULATED` | `PASS` |

---

## 2. Sanchaalan & ML Endpoints

| Endpoint | HTTP | Observed Payload | Status |
| :--- | :--- | :--- | :--- |
| `GET /api/health` | `200` | `mode="demo"`, `persistence="SQLite"`, `provider_connected=false` | `PASS` |
| `GET /api/vehicles` | `200` | `total=5`, `data_source="SIMULATED"` | `PASS` |
| `GET /api/routes` | `200` | `total=4`, `data_source="SIMULATED"` | `PASS` |
| `GET /api/demand?is_peak=true` | `200` | `total_hourly_demand=750` | `PASS` |
| `POST /api/optimize?is_peak=true` | `200` | `optimization_status="INFEASIBLE_CAPACITY"` | `PASS` |
| `POST /api/simulation/tick` | `200` | Advances simulated positions in-memory | `PASS` |
| `GET /ml/demo-catalog` | `200` | `4` routes, `provenance="SIMULATED"` | `PASS` |
| `POST /ml/demo-forecast` | `200` | `17.5741 / 17.4251 / 18.4565`, `source_provenance="SIMULATED"` | `PASS` |

---

## 3. Validation & Error Handling

| Test Case | HTTP | Status |
| :--- | :--- | :--- |
| Invalid types & negative walk (`origin: 12345, max_walking_distance_m: -50`) | `422` (Pydantic validation) | `PASS` |
| Unsupported HTTP method (`DELETE /api/vehicles`) | `403` (demo middleware) | `PASS` |
| Automated Backend Suite (`pytest backend/tests/ -q`) | `285 passed, 0 failed` | `PASS` |
| Frontend Build & Unit Tests (`npm run build && npm test`) | `tsc -b && vite build` OK, `11/11` passed | `PASS` |
