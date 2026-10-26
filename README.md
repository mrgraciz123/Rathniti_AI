# Rathniti AI — Fleet Operations Prototype

Welcome to **Rathniti AI**, a local-first, simulation-first fleet management and decision-support prototype.

> **⚠️ SAFETY & DATA PRINCIPLES**  
> - **Mode:** All vehicle telemetry, locations, and schedules are purely **`SIMULATED`**.  
> - **Zero Budget (₹0):** Built entirely with free, local tools. No paid cloud services or paid APIs.  
> - **Advisory Only:** There is zero automatic vehicle dispatch and zero connection to real emergency response systems.  
> - **Privacy First:** No camera/audio feeds or passenger personal identity data.

---

## 🚀 Quick Start Guide (Windows PowerShell)

Follow these exact steps in Windows PowerShell to run and test the prototype locally on your laptop.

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

5. Test the health and vehicles endpoints in your browser or with PowerShell:
   ```powershell
   Invoke-RestMethod http://localhost:8000/health
   Invoke-RestMethod http://localhost:8000/vehicles
   ```
   **Expected Fleet Response:** Returns 5 simulated vehicles situated in the Lucknow demo corridor (Charbagh, Hazratganj, Gomti Nagar, Alambagh, Munshi Pulia) with explicit `SIMULATED` tags.

---

### 3. Running Backend Automated Tests

In your PowerShell terminal, execute:

```powershell
.venv\Scripts\pytest -v backend/tests/
```

**Expected Output:**
```text
backend/tests/test_health.py::test_health_check_returns_200_and_simulated_mode PASSED
backend/tests/test_vehicles.py::test_get_vehicles_endpoint_returns_lucknow_simulated_fleet PASSED
... (boundary value and invalid rejection tests)
======================== 44 passed in ...s =========================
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
     ➜  Network: use --host to expose
     ➜  press h + enter to show help
   ```

5. Open [http://localhost:5173](http://localhost:5173) in your web browser. You will see:
   - The **Rathniti AI** header.
   - The amber **SIMULATED DATA ONLY** banner.
   - The **Simulated Fleet Overview (Lucknow Demo)** table with 5 vehicles.
   - The **Backend Health Status** card showing 🟢 **Online**.

---

### 5. Frontend Production Build Check

To verify TypeScript and compilation:

```powershell
cd frontend
npm run build
```

**Expected Output:**
```text
✓ built in ...ms
```

---

## 📁 Repository Structure

```text
d:\SaathiRide\Rathniti_Antigravity_Bootstrap\
├── .agents/                    # Antigravity agent instructions and core rules
├── docs/                       # Project documentation
│   ├── DECISIONS.md            # Architecture decision records (D-001 to D-006)
│   ├── ROADMAP.md              # Milestone progression (Milestone 0 to 9)
│   └── SYSTEM_DESIGN.md        # System architecture and data contracts
├── backend/                    # Python FastAPI application
│   ├── main.py                 # API entry point & /health, /vehicles endpoints
│   ├── models.py               # Pydantic schemas with hardened coordinate & speed validation
│   ├── fleet_service.py        # In-memory store of 5 simulated Lucknow vehicles
│   ├── requirements.txt        # Free, lightweight Python dependencies
│   └── tests/                  # Automated pytest suite
│       ├── test_health.py      # Health endpoint test
│       └── test_vehicles.py    # Lucknow fleet & validation hardening tests
├── frontend/                   # React + TypeScript + Vite web application
│   ├── src/                    # UI source code (App.tsx, styles, components)
│   ├── package.json            # Frontend dependencies and scripts
│   └── vite.config.ts          # Vite bundler configuration
├── .gitignore                  # Git ignore rules for venv, node_modules, and cache
└── README.md                   # This quick-start guide
```

---

## 🎯 Current Milestone Status

- [x] **Milestone 1 — Running Skeleton:** Complete (FastAPI backend + React/TS shell + automated tests + build checks).
- [x] **Milestone 2 — Simulated Fleet:** Complete (5 simulated vehicles + coordinate/speed validation + fleet table + tests).
- [x] **Milestone 2.1 — Lucknow Demo Data & Validation Hardening:** Complete (Plausible Lucknow demo coordinates + NaN/inf/boundary validation + 44 unit tests).
- [ ] **Milestone 3 — Map and Telemetry:** Next milestone (Leaflet map markers + `POST /telemetry` + route simulator).


