# Rathniti AI — Urban Mobility Intelligence Platform

Welcome to **Rathniti AI**, a local-first, simulation-first urban public transport intelligence and fleet optimization platform focused on Lucknow metropolitan transit corridors.

> **⚠️ SAFETY & ETHICAL PRINCIPLES**  
> - **Simulated Data Mode:** All vehicle telemetry, GPS coordinates, passenger loads, and headway metrics are synthetic simulation records for Lucknow.  
> - **Zero Budget (₹0):** Built entirely with free, local tools (SQLite, FastAPI, React, Leaflet, OpenStreetMap, Recharts). No paid cloud services or paid APIs.  
> - **Advisory Decision Support:** Zero automatic vehicle control and zero connection to real emergency services.  
> - **Non-Intrusive Chalo Integration Adapter:** Operates via a modular interface with synthetic GTFS-RT demo telemetry. Strictly respects platform terms without scraping or unauthorized API calls; live feeds require enterprise partner credentials.

---

## 🚀 Quick Start Guide (Windows PowerShell)

Follow these exact steps in Windows PowerShell to run and test the complete prototype locally on your laptop.

### 1. Prerequisites Check

Make sure you have Python, Node.js, and npm installed:

```powershell
python --version
node -v
npm -v
```

---

### 2. Backend Setup & Startup (Terminal 1)

1. Open a PowerShell terminal in the project root: `d:\SaathiRide\Rathniti_Antigravity_Bootstrap`.
2. Activate the virtual environment:
   ```powershell
   .venv\Scripts\Activate.ps1
   ```
   *(If PowerShell displays an execution policy error, run `.venv\Scripts\python` directly without activating).*

3. Explicitly select the local development environment (synthetic data is for development only):
   ```powershell
   $env:RATHNITI_ENV = "development"
   ```

4. Start the FastAPI backend server:
   ```powershell
   .venv\Scripts\uvicorn backend.main:app --reload --port 8000
   ```

5. **Expected Output:**
   ```text
   INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
   INFO:     Started reloader process [...]
   INFO:     Application startup complete.
   ```

6. Available Endpoints:
   - `GET  /health` & `GET /api/health` &mdash; System status & SQLite persistence readiness.
   - `GET  /vehicles` & `GET /api/vehicles` &mdash; 5 simulated vehicles (RTH-101 to RTH-105).
   - `PUT  /vehicles/{id}` & `PUT /api/vehicles/{id}` &mdash; Update vehicle assignment, status, speed, or coordinates.
   - `POST /vehicles/reset` & `POST /api/vehicles/reset` &mdash; Reset fleet to Lucknow baseline.
   - `GET  /routes` & `GET /api/routes` &mdash; Lucknow transit corridors with sequential stops.
   - `GET  /demand` & `GET /api/demand` &mdash; Simulated passenger loads by corridor (peak vs off-peak).
   - `POST /optimize` & `POST /api/optimize` &mdash; Fleet optimization solver (before/after comparisons & explanations).
   - `POST /optimize/apply` & `POST /api/optimize/apply` &mdash; Apply recommendations directly to the active fleet.
   - `GET  /chalo/status` & `GET /api/chalo/status` &mdash; Chalo adapter provider, sync status, and auth config.
   - `POST /chalo/provider` & `POST /api/chalo/provider` &mdash; Toggle provider (MOCK vs OFFICIAL_API).
   - `POST /chalo/sync` & `POST /api/chalo/sync` &mdash; Ingest and normalize transit telemetry.
   - `POST /simulation/tick` & `POST /api/simulation/tick` &mdash; Advance simulated vehicle positions along corridors.
   - `GET  /api/passenger/routes` &mdash; Passenger-accessible transit corridors & stop sequences.
   - `GET  /api/passenger/stops` &mdash; All monitored Lucknow transit stops with GPS coordinates.
   - `GET  /api/passenger/nearby` &mdash; Nearby bus stops & approaching vehicles with ETA countdowns.
   - `GET  /api/passenger/journey-plan` &mdash; Ranked multi-leg itineraries with interchange intelligence.
   - `GET  /api/passenger/bus/{id}` &mdash; Live telemetry, occupancy breakdown, upcoming stops, & crowd alternatives.
   - `GET  /api/passenger/occupancy` &mdash; Seating capacity, occupancy levels (Low/Moderate/High), & crowd warnings.
   - `GET  /api/passenger/alerts` &mdash; Real-time commuter service announcements & corridor advisories.

---

### Production data isolation

- If `RATHNITI_ENV` is missing, the backend defaults to `production`.
- Production uses `backend/rathniti-production.db`, separate from the development database, and does not seed demo records.
- No authorized live provider adapter is currently configured. Production health reports `UNAVAILABLE`, and operational API requests return HTTP 503 with `availability: "UNAVAILABLE"` and `data: null`.
- Set `RATHNITI_ENV="development"` only for the local prototype. Automated tests select `testing` and use isolated in-memory SQLite through `backend/tests/conftest.py`.
- To override a database, set `RATHNITI_DATABASE_URL`. Production refuses to use the known development SQLite database file.

### Provenance and freshness (M1.2/M1.3)

- GPS ingestion requires provider-supplied `source_id`, stable `record_identifier`, and an observation timestamp. Missing event identity is rejected; future timestamps and unknown vehicles are rejected.
- Freshness is centralized in `backend/provenance.py`. GPS, static schedules, and historical records have separate default windows. Optional per-provider/type overrides use `RATHNITI_FRESHNESS_THRESHOLDS` JSON, keyed like `provider-name:gps` or `*:static_schedule` with `live_seconds` and `delayed_seconds`.
- `LIVE` requires a registered/known provider, verified record, and timestamp. No provider registry or authorized Lucknow provider is configured yet, so submitted GPS provenance stays `UNVERIFIED` / `UNKNOWN`; production endpoints remain unavailable under M1.1.
- Legacy SQLite GPS history has no separate received/processed timestamps or event identifier. It is reported with those fields absent and verification/freshness `UNKNOWN`. Durable expansion waits for a reviewed, reversible database migration plan; existing tables were not altered.
- GPS history, route updates, schedule versions, provider availability, and data-quality events have a common history interface, but durable writes for new record types await that migration plan.

### Provider trust management (M1.4)

- Provider configuration is empty by default. A provider ID is only a registry lookup; ingestion also requires configured API-key, HMAC signature, or mTLS evidence and the provider state `AUTHORIZED`.
- Credentials stay in backend environment variables. The provider registry API omits secrets. Expired credentials, replayed event IDs, unknown providers, non-authorized states, unsupported data types, and out-of-coverage GPS points are rejected.
- Provider state and replay IDs are kept in a separate provider-state SQLite file, not the application database. See [provider onboarding](docs/PROVIDER_ONBOARDING.md) for setup, rotation, lifecycle, and incident steps.
- Provider fixtures and their API keys exist only in the isolated automated tests. No production provider is preconfigured.

### Durable GPS storage (M1.5)

- Verified GPS events are appended to `gps_provider_events`, uniquely keyed by provider and provider event ID. The history insert and current-position update share one SQLite transaction; source, received, and processing timestamps are stored separately.
- The old GPS history table and existing rows are preserved as legacy history with unknown provenance. No existing records are backfilled or reclassified.
- Provider claims and security audit events remain in the separate provider-state database. Pending claims from a process crash can be retried after 15 minutes; the operational unique key remains authoritative.
- No automatic GPS retention/deletion is enabled. See [M1.5 migration and recovery](docs/M1_5_MIGRATION_AND_RECOVERY.md) for backups, integrity checks, rollback, retention planning, and the PostgreSQL/PostGIS decision.

### M2.0 GPS provider readiness

- No real LCTSL/VTS provider is connected. Production operational endpoints remain `UNAVAILABLE` until a provider's written authorization and technical contract are supplied and an adapter is implemented and verified.
- The provider-neutral adapter contract and external onboarding checklist are documented in [M2.0 GPS provider integration readiness](docs/M2_GPS_PROVIDER_INTEGRATION_READINESS.md).
- The map only labels a provider vehicle verified when coordinates, provider/event identity, timestamps, and verified provenance are present. The production fleet API projection is still blocked pending implementation of an authorized provider adapter.

### Public data first assessment

- See [public data source assessment](docs/PUBLIC_DATA_FIRST_ASSESSMENT.md) for source URLs, access and licensing status, GTFS validation counts, coverage limits, and current integration blockers.
- At the initial assessment, no public dataset was loaded. M2.1 later imported a dated OSM road and walking snapshot; no Lucknow bus schedule, live traffic, or GPS source is loaded. The community GTFS archive remains unimported because its license is not stated.
- The journey-plan API now returns an empty result with `UNAVAILABLE` availability until a validated schedule with confirmed reuse rights is loaded. It no longer returns hard-coded example routes, fares, duration, walking distance, or crowd estimates.
- OSM base-map tiles remain a visualization only; the separate M2.1 graph datasets provide static road and walking routing, not vehicle positions or traffic.

### M2.1 Lucknow public data

- A dated Lucknow-area OSM snapshot is imported into the production SQLite database as separate walking and road graphs. Dataset IDs, source URL, date, timestamp, bounds, CRS, license, processing version, counts and verified route outcomes are in [M2.1 road-network report](docs/M2_1_LUCKNOW_PUBLIC_DATA_IMPLEMENTATION.md).
- Static OSM read-only status, nearest-node and route endpoints are available in production. Road routing returns network distance and geometry only; it does not estimate drive time or traffic. OSM turn restrictions are not modeled.
- Optional Open-Meteo model weather is disabled by default and only works in non-commercial development when `RATHNITI_OPEN_METEO_NONCOMMERCIAL_ENABLED=true`. It is model output, not station observations. IMD current observation API returned HTTP 401 without credentials, so no IMD access is configured.
- Traffic, licensed bus stops, bus schedules and live GPS remain unavailable. The community schedule remains unimported because its license metadata is missing.

### 3. Running Backend Automated Tests

In your PowerShell terminal, execute:

```powershell
.venv\Scripts\pytest -v backend/tests/
```

**Expected Output:**
```text
204 passed (verified 23 November 2026; includes OSM road import and weather adapter coverage)
```

---

### 4. Frontend Setup & Startup (Terminal 2)

1. Open a **second** PowerShell terminal in the project root.
2. Navigate into the frontend folder:
   ```powershell
   cd frontend
   ```

3. Start the local Vite development server:
   ```powershell
   npm run dev
   ```

4. **Expected Output:**
   ```text
     VITE v8.3.5  ready in ... ms

     ➜  Local:   http://localhost:5173/
   ```

5. Open [http://localhost:5173](http://localhost:5173) in your web browser. You will see:
   - The **Navy Blue & Royal Yellow** operations dashboard.
   - The **Interactive Urban Mobility Map** with Leaflet and OpenStreetMap.
   - Five simulated buses moving along Lucknow corridors (Charbagh, Hazratganj, Gomti Nagar, Alambagh, Munshi Pulia).
   - **Fleet Optimization Engine** with before/after headway and waiting time comparisons.
   - **Chalo Transit Integration Adapter** panel with provider selection and telemetry sync.
   - **Mobility Demand & Environmental Analytics** powered by Recharts.

---

### 5. Frontend Production Build Check

To verify TypeScript and compilation:

```powershell
cd frontend
npm run build
```

**Expected Output:**
```text
✓ built in ~500ms
```

---

## 📁 Repository Structure

```text
d:\SaathiRide\Rathniti_Antigravity_Bootstrap\
├── backend/                    # Python FastAPI application
│   ├── main.py                 # API entry point & all REST endpoints
│   ├── models.py               # Pydantic schemas (Vehicle, Route, Demand, Optimization, Chalo)
│   ├── database.py             # SQLite database & SQLAlchemy ORM persistence
│   ├── fleet_service.py        # Fleet CRUD & persistence service
│   ├── demand_service.py       # Corridor routing & passenger demand modeling
│   ├── optimizer.py            # Transparent fleet allocation & headway optimization solver
│   ├── chalo_adapter.py        # Modular Chalo integration layer (Mock & Official API placeholder)
│   ├── simulation_service.py   # Telemetry ticker & coordinate interpolation along corridors
│   ├── requirements.txt        # Free, lightweight Python dependencies
│   └── tests/                  # Automated pytest unit and integration tests
├── frontend/                   # React 19 + TypeScript + Vite web application
│   ├── src/
│   │   ├── components/
│   │   │   ├── UrbanMap.tsx            # Interactive Leaflet map with OpenStreetMap & bus markers
│   │   │   ├── OptimizationPanel.tsx   # Fleet optimization engine with before/after comparisons
│   │   │   ├── DemandAnalytics.tsx     # Recharts demand distribution & emission analytics
│   │   │   ├── ChaloIntegrationCard.tsx# Chalo adapter status, provider toggle & telemetry sync
│   │   │   └── FleetManagement.tsx     # Vehicle dispatch, status updates & table
│   │   ├── App.tsx                     # Main operations dashboard & sidebar navigation
│   │   ├── App.css                     # Navy Blue & Royal Yellow design system
│   │   └── types.ts                    # TypeScript data contracts
│   ├── package.json            # Frontend dependencies (Leaflet, Recharts, React 19)
│   └── vite.config.ts          # Vite bundler configuration
└── README.md                   # This documentation guide
```
