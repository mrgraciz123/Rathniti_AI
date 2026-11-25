# Rathniti AI

**Tehzeeb in Every Journey • Unified Urban Mobility Intelligence**

*Building Lucknow's Data-First Multimodal Public Transport & Fleet Intelligence Platform*

---

## 🌍 The Vision

**Static timetables** organize schedules.  
**Live telemetry** tracks vehicles.  
**Rathniti AI** unifies the journey.

**Rathniti AI** is a local-first, simulation-first urban public transport intelligence and fleet optimization platform designed for Lucknow metropolitan transit corridors (LCTSL buses, Lucknow Metro, and pedestrian walking networks).

Instead of fragmented bus timetables, isolated GPS feeds, and disconnected commuter tools, Rathniti AI brings together a **passenger experience (*Safar*)** and an **operator command suite (*Sanchaalan*)** on a single verified-provenance data layer — built with the **Awadhi Botanical** design identity.

---

## ⚡ Why Rathniti AI?

### 🚌 Passengers (*Safar*)
- **Map-First Home**: Immediate view of nearby corridors, stops, and departures
- **Multimodal Journey Planner**: Bus, metro, and walking connections in one workspace
- **Live Fleet Tracking**: 3-column split map with real-time coordinates and provenance tags
- **Meri Sawari**: Saved corridors, commute preferences, alerts, and commuter feedback
- **Harit Safar**: Sustainability insights, walking challenges, and modal-shift education

### 🖥️ Transit Operators (*Sanchaalan*)
- **Fleet Overview**: Compact KPIs, network map, active incidents, and corridor performance
- **Live Fleet & Dispatch**: Vehicle registry table paired with live map inspection and editing
- **Fleet Optimisation**: Proportional-headway allocation with before/after wait comparisons
- **Route Analytics**: Hourly passenger demand vs. seating capacity and headway charts
- **Data & Sources**: Structured provenance tables for partner adapters and OSM graphs

### 🏛️ City & Mobility Authorities
- **Strict Data Provenance**: Every record is explicitly tagged (`OFFICIAL_STATIC`, `AUTHORIZED_LIVE`, `OSM_DERIVED`, or `SIMULATED`)
- **Production Isolation**: Defaults safely to `production` mode (`UNAVAILABLE`) until authorized live feeds are connected
- **Advisory-Only Control**: Zero autonomous dispatch or live vehicle override; human review required
- **Zero-Budget Infrastructure**: 100% local open-source stack (`₹0` cloud/API cost)

---

## 🏗️ Platform Architecture

```text
React 19 + TypeScript + Vite (Awadhi Botanical 12-Col UI)
        │
        ▼  REST / JSON
FastAPI Backend (Python)
  ├── Runtime & Provenance Guard (production vs. development isolation)
  ├── Fleet & Simulation Engine (RTH-101 .. RTH-105 SIMULATED fleet)
  ├── GTFS Static Data & Validation Engine (M1 / M2)
  ├── OSM Pedestrian Walking & Road Network Graph (M3 / M2.1)
  ├── Proportional Headway Optimizer & ETA Engine
  └── Partner Telemetry Gateway (Chalo / Provider Trust Registry)
        │
        ▼
SQLite Persistence (Separate dev, testing, production & provider-state DBs)
```

---

## 🚀 Core Features

| Feature | Description |
| :--- | :--- |
| 🗺️ **Interactive GIS Maps** | Leaflet + OpenStreetMap corridor overlays, stop markers, and provenance-tagged vehicle pins |
| 🧭 **Safar (Passenger App)** | 6-screen commuter suite: Home, Explore, Journey Plan, Live Track, Meri Sawari, Harit Safar |
| 🖥️ **Sanchaalan (Operator Suite)** | 7-screen operations suite: Overview, Network Map, Live Fleet, Optimisation, Analytics, Sustainability, Data & Sources |
| ⚡ **Headway Optimizer** | Rule-based proportional headway allocation with transparent explanations and before/after metrics |
| 🛡️ **Provenance & Trust Layer** | Strict separation between `App Online`, `Live Feed Unavailable`, and `SIMULATED` development data |
| 🚶 **OSM Walking Network** | Local NetworkX pedestrian graph imported from Lucknow OpenStreetMap data |
| 📊 **GTFS Static Engine** | Transactional GTFS importer, cross-file validator, and >24:00 overnight schedule support |
| 🌤️ **Microclimate Advisory** | Optional non-commercial Open-Meteo weather integration for local development |

---

## ⚙️ Technology Stack

- **Frontend**: React 19, TypeScript, Vite 8, Leaflet, Recharts, Lucide Icons
- **Design System**: Awadhi Botanical (`Playfair Display`, `Inter`, `JetBrains Mono`, 12-column responsive grid)
- **Backend**: Python, FastAPI, Pydantic, SQLAlchemy
- **Database & GIS**: SQLite, NetworkX, Osmium
- **Testing**: Pytest (204 backend tests), Node test runner (7 frontend unit tests), TypeScript + Vite production build

---

## 🔄 User Journey

### Passenger Flow (*Safar*)
`Home (Map & Nearby)` │ ▼ `Explore (Stops & Corridors)` │ ▼ `Journey Plan (5:7 Workspace)` │ ▼ `Live Track (3-Col Split)` │ ▼ `Meri Sawari & Harit Safar`

### Operator Flow (*Sanchaalan*)
`Overview & KPIs` │ ▼ `Live Fleet & Dispatch` │ ▼ `Run Optimisation` │ ▼ `Route & Demand Analytics` │ ▼ `Verify Data Sources & Provenance`

---

## 🛡️ Safety, Data Provenance & Ethical Guardrails

- **Simulated Data Labeling**: All synthetic fleet units (`RTH-101` to `RTH-105`), coordinates, and green impact estimates are explicitly labelled `SIMULATED` and never presented as live LCTSL buses.
- **Production Isolation**: When `RATHNITI_ENV` is unset, the backend defaults to `production` (`backend/rathniti-production.db`), returning structured `UNAVAILABLE` states rather than synthetic fixtures.
- **No Unverified Live Claims**: Live partner feeds (e.g. Chalo / VTS) require authorized credentials and remain gated behind `AUTH_REQUIRED` / provider trust verification.
- **Advisory Only**: No automated control of real vehicles, no real fare/payment processing, and no camera/audio surveillance.

---

## 💻 Quick Start Guide (Windows PowerShell)

### 1. Start the Backend (Terminal 1)

```powershell
# Activate virtual environment
.venv\Scripts\Activate.ps1

# Use development mode to explore the SIMULATED Lucknow fleet (RTH-101..RTH-105)
# Omit this line to run in safe production mode (live feeds UNAVAILABLE)
$env:RATHNITI_ENV = "development"

# Start FastAPI server
.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

### 2. Start the Frontend (Terminal 2)

```powershell
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Open **http://127.0.0.1:5173** in your browser.

### 3. Run Tests & Production Build

```powershell
# Backend tests (204 tests)
.venv\Scripts\pytest backend/tests/ -q

# Frontend typecheck, production build & unit tests
cd frontend
npm run build
npm test
```

---

## 📁 Repository Structure

```text
Rathniti_Antigravity_Bootstrap/
├── backend/
│   ├── main.py                 # FastAPI app & REST endpoints
│   ├── runtime_config.py       # development / testing / production isolation
│   ├── provenance.py           # Freshness & verification metadata
│   ├── provider_registry.py    # Provider trust & replay protection
│   ├── fleet_service.py        # Fleet CRUD & simulation state
│   ├── optimizer.py            # Proportional headway optimization
│   ├── transit_data/           # M1/M2 GTFS data models & validator
│   ├── walking/                # M3 OSM pedestrian walking graph
│   └── tests/                  # Pytest suite (204 tests)
├── frontend/
│   ├── src/
│   │   ├── design/             # Awadhi Botanical tokens & 12-col global CSS
│   │   ├── components/
│   │   │   ├── ui/             # LayoutPrimitives & MapPanel
│   │   │   ├── passenger/      # Safar screens (Home, Explore, Plan, Track, Sawari, Harit)
│   │   │   └── operator/       # Sanchaalan screens (Overview, LiveFleet, Sustainability, DataSources)
│   │   └── App.tsx             # Unified shell & state management
│   └── tests/                  # Data availability & map eligibility tests
├── docs/                       # Architecture, M1.5, M2.0, M2.1 & onboarding docs
└── .env.example                # Environment configuration template
```
