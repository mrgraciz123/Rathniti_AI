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

3. Start the FastAPI backend server:
   ```powershell
   .venv\Scripts\uvicorn backend.main:app --reload --port 8000
   ```

4. **Expected Output:**
   ```text
   INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
   INFO:     Started reloader process [...]
   INFO:     Application startup complete.
   ```

5. Available Endpoints:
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

### 3. Running Backend Automated Tests

In your PowerShell terminal, execute:

```powershell
.venv\Scripts\pytest -v backend/tests/
```

**Expected Output:**
```text
58 passed in 1.7s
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
│   └── tests/                  # Automated pytest test suites (51 passing unit tests)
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
