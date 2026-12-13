<div align="center">

<img src="docs/assets/rathniti-logo.jpg" alt="Rathniti AI Logo" width="84" />

# Rathniti AI

### *Tehzeeb in Every Journey* • Lucknow Urban Mobility Intelligence

**A local-first, simulation-first multimodal public transport planning, demand forecasting & fleet optimization platform**

<p>
  <img src="https://img.shields.io/badge/Frontend-React_19_+_TypeScript-315B46?style=for-the-badge&logo=react&logoColor=white" alt="React 19 + TypeScript" />
  <img src="https://img.shields.io/badge/Backend-FastAPI_+_Python_3.12-527D8A?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI + Python 3.12" />
  <img src="https://img.shields.io/badge/ML_%26_Routing-Random_Forest_v2_+_RAPTOR-B69A6A?style=for-the-badge" alt="Random Forest v2 + RAPTOR" />
  <img src="https://img.shields.io/badge/GIS-Leaflet_+_OpenStreetMap-E58A27?style=for-the-badge&logo=leaflet&logoColor=white" alt="Leaflet + OpenStreetMap" />
  <img src="https://img.shields.io/badge/Tests-297_Pytest_+_16_Unit_+_8_E2E-315B46?style=for-the-badge" alt="297 Pytest + 16 Unit + 8 E2E Passing" />
</p>

<p>
  <a href="#-project-overview--the-problem">Overview</a> •
  <a href="#-the-solution">Solution</a> •
  <a href="#-product-showcase">Showcase</a> •
  <a href="#%EF%B8%8F-platform-architecture">Architecture</a> •
  <a href="#-core-features">Features</a> •
  <a href="#-quick-start-guide-windows-powershell">Quick Start</a> •
  <a href="#%EF%B8%8F-safety-data-provenance--ethical-guardrails">Provenance</a>
</p>

</div>

---

## 🌍 Project Overview & The Problem

**Rathniti AI** is a local-first, simulation-first urban mobility intelligence platform focused on **Lucknow, Uttar Pradesh** (`LCTSL` city buses, **Lucknow Metro**, and pedestrian access). Built with the **Awadhi Botanical / Nawabi Modernism** design system, it pairs a **Passenger App (*Safar*)** and an **Operator Suite (*Sanchaalan*)** over a transparent FastAPI + SQLite backend.

### ❌ The Problem in Urban Transit Planning

```mermaid
flowchart LR
    P1["🚌 Siloed Bus & Metro<br/>No unified Bus + Metro + Walk routing"] --> GAP["⚠️ Commuter & Operator Blind Spots"]
    P2["📋 Static Timetables<br/>Cannot react to peak surges or fleet shortages"] --> GAP
    P3["🎭 Opaque Mockups<br/>Simulated pins often disguised as live feeds"] --> GAP
```

---

## 💡 The Solution

> **Static timetables** organize schedules. **ML demand forecasting & RAPTOR routing** turn schedules into decisions. **Rathniti AI** unifies the journey — with strict, fail-closed data provenance.

<table>
<tr>
<th width="50%" align="left">❌ Urban Transit Pain Point</th>
<th width="50%" align="left">✅ Rathniti AI Solution</th>
</tr>
<tr>
<td valign="top"><strong>Fragmented Multimodal Trips</strong><br/>Passengers must check buses, metro lines, and walking links separately.</td>
<td valign="top"><strong>Custom Python RAPTOR + Opportunistic Routing</strong><br/>Computes round-based <code>BUS</code> + <code>METRO</code> + <code>WALK</code> itineraries with transfer rules, alternative boarding, and immutable-snapshot replanning.</td>
</tr>
<tr>
<td valign="top"><strong>Reactive Fleet Allocation</strong><br/>Fixed dispatch leaves high-demand corridors underserved while idle units sit unused.</td>
<td valign="top"><strong>Random Forest v2 + Capacity-Aware FleetOptimizer</strong><br/>Replays 15m/30m/60m demand forecasts and runs deterministic allocation that explicitly surfaces <code>INFEASIBLE_CAPACITY</code> and unserved demand.</td>
</tr>
<tr>
<td valign="top"><strong>Misleading "Live" Demos</strong><br/>Prototypes often present synthetic GPS coordinates or fake tokens as real-world feeds.</td>
<td valign="top"><strong>Fail-Closed Provenance Governance</strong><br/>Tags every record as <code>SIMULATED</code>, <code>OFFICIAL_STATIC</code>, <code>AUTHORIZED_LIVE</code>, <code>MANUAL_VERIFIED</code>, <code>UNVERIFIED</code>, or <code>UNAVAILABLE</code> — returning <code>503</code> in unconfigured production.</td>
</tr>
</table>

```mermaid
flowchart LR
    subgraph Inputs["1. Verified & Labeled Inputs"]
        I1["Official LCTSL Static<br/>(OFFICIAL_STATIC)"]
        I2["Dev Bus & Metro Fixtures<br/>(SIMULATED)"]
        I3["OSM Walking Graph<br/>(OSM_DERIVED / Approx.)"]
    end

    subgraph Engine["2. Rathniti Intelligence & Guardrails"]
        E1["RAPTOR & Opportunistic<br/>Multimodal Router"]
        E2["Random Forest v2<br/>Demand Replay"]
        E3["Deterministic<br/>FleetOptimizer"]
        E4["Provenance & Auth Gate<br/>(prod 503 · demo 403)"]
    end

    subgraph Apps["3. Two Synchronized Experiences"]
        A1["🧭 Safar (Passenger)<br/>Plan · Track · Harit Safar"]
        A2["🖥️ Sanchaalan (Operator)<br/>Fleet · Optimise · Sources"]
    end

    Inputs --> Engine --> Apps
```

---

## ⚡ Why Rathniti AI?

<table>
<tr>
<td width="33%" valign="top">

### 🚌 Passengers (*Safar*)
- **Corridor Home** with nearby simulated stops & buses
- **Multimodal RAPTOR Planner** (`BUS`, `METRO`, `WALK`) with opportunistic reranking & scenario replanning
- **Map Leg Rendering** (solid Bus/Metro + dashed approximate Walk polylines)
- **Bus Tracking** with `SIMULATED` occupancy & kinematic stop ETAs
- **Meri Sawari & Harit Safar** (explicit `UNAVAILABLE` states where backend telemetry is absent)

</td>
<td width="33%" valign="top">

### 🖥️ Operators (*Sanchaalan*)
- **Operations Overview** with KPIs, corridor filter & waypoint simulation controls
- **Simulated Fleet Registry** (`RTH-101`..`RTH-105`) with read-only demo protection
- **Capacity-Aware FleetOptimizer** with `INFEASIBLE_CAPACITY` detection & minimal redeployment
- **Route Analytics (RF v2)** 15m/30m/60m historical simulated demand replay
- **Data Sources & How It Works** live adapter status, OSM status & provenance matrix

</td>
<td width="33%" valign="top">

### 🏛️ Governance & Safety
- **Fail-Closed Production** defaults to `production` (`503 UNAVAILABLE`) when `RATHNITI_ENV` is unset
- **Read-Only Demo Gate** (`RATHNITI_ENV=demo` returns `403 DEMO_READ_ONLY` on mutations)
- **Fail-Closed Admin Auth** (`verify_admin_key` returns `503` if unconfigured, `401` on invalid key)
- **Zero-Budget (`₹0`)** 100% local open-source stack with Docker, Railway & Vercel support

</td>
</tr>
</table>

---

## 📸 Product Showcase (Real Application Screenshots)

<table>
  <tr>
    <td width="50%" align="center" valign="top">
      <img src="docs/screenshots/01_safar_home.png" alt="Safar Passenger Home" width="100%" />
      <br />
      <sub><strong>Safar — Passenger Home</strong> · Corridor explorer, nearby stops &amp; demo weather guard</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <img src="docs/screenshots/03_safar_plan.png" alt="Safar Multimodal RAPTOR Journey Planner" width="100%" />
      <br />
      <sub><strong>Safar — Multimodal Journey Planner</strong> · RAPTOR Bus + Metro + Walk itineraries</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top">
      <img src="docs/screenshots/07_sanchaalan_overview.png" alt="Sanchaalan Operations Overview" width="100%" />
      <br />
      <sub><strong>Sanchaalan — Operations Overview</strong> · Simulated KPIs &amp; corridor scope disclosure</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <img src="docs/QA/artifacts/phase4_2-optimisation.png" alt="Sanchaalan Fleet Optimisation" width="100%" />
      <br />
      <sub><strong>Sanchaalan — Fleet Optimisation</strong> · Headway wait proxy, unserved demand &amp; advisory basis</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top">
      <img src="docs/screenshots/08_sanchaalan_map.png" alt="Sanchaalan Network Map" width="100%" />
      <br />
      <sub><strong>Sanchaalan — Interactive Network Map</strong> · Lucknow corridors &amp; simulated fleet markers</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <img src="docs/QA/artifacts/phase4_2-data-sources.png" alt="Sanchaalan Data Sources & Provenance" width="100%" />
      <br />
      <sub><strong>Sanchaalan — Data Sources &amp; Provenance</strong> · Static LCTSL references &amp; demo governance</sub>
    </td>
  </tr>
</table>

---

## 🏗️ Platform Architecture

```mermaid
flowchart LR
    UI["React 19 + TypeScript + Vite<br/>Awadhi Botanical / Nawabi Modernism UI"] -->|REST / JSON| API["FastAPI Backend"]

    subgraph Core["Backend Services, Routing & Guardrails"]
        API --> GUARD["Runtime & Auth Guard<br/>(prod 503 · demo 403 · X-Admin-Key)"]
        API --> RAPTOR["Multimodal RAPTOR &<br/>Opportunistic Engine"]
        API --> TRAJ["Bus Trajectory &<br/>ETA Predictor"]
        API --> ML["Random Forest v2<br/>Demand Replay (15/30/60m)"]
        API --> OPT["Deterministic Capacity-Aware<br/>FleetOptimizer"]
        API --> FLEET["Fleet, GTFS & OSM<br/>Walking Graph (M1–M3)"]
    end

    Core --> DB[("Mode-Isolated SQLite<br/>dev · test · demo · prod")]
```

---

## 🚀 Core Features & Honest Status

| Module | Capability | Data Provenance | Current Status |
| :--- | :--- | :--- | :--- |
| 🧭 **Multimodal RAPTOR Planner** | Round-based `BUS` + `METRO` + `WALK` search, opportunistic alternative boarding & immutable-snapshot replanning (`POST /api/journeys/recommend`, `/recalculate`) | `SIMULATED` | **Working (Demo/Dev)** |
| 🔮 **Bus Trajectory Predictor** | Upcoming stop sequence, kinematic ETAs, delay vs. `25 km/h` nominal & evidence-based confidence (`GET /api/vehicles/{id}/predicted-route`) | `SIMULATED` | **Working (Demo/Dev)** |
| 🧠 **ML Demand Forecasting** | 3 Random Forest v2 models (`15m`, `30m`, `60m`) using 21 leak-free point-in-time features (`/ml/demo-catalog`, `/ml/demo-forecast`) | `SIMULATED` | **Working (Replay)** |
| ⚡ **Fleet Optimizer** | Deterministic capacity- & cycle-time-aware allocation (`FleetOptimizer`), minimal redeployment & `INFEASIBLE_CAPACITY` reporting | `SIMULATED` / `ESTIMATED` | **Working (Rule-Based)** |
| 🗺️ **Interactive GIS Maps** | Leaflet + OpenStreetMap corridors, vehicles & selected journey `BUS`/`METRO`/dashed `WALK` leg polylines | `SIMULATED` / `OFFICIAL_STATIC` | **Working** |
| 📦 **GTFS & OSM Engines** | Transactional GTFS schema (`transit_data/`) & NetworkX A* walking graph (`walking/`) | `OFFICIAL_STATIC` / `OSM_DERIVED` | **Partial** *(no `.osm.pbf` committed; community GTFS quarantined)* |
| 🔌 **Chalo / LCTSL Live Feed** | Partner adapter & `ProviderRegistry` with HMAC/API-key replay protection | `UNAVAILABLE` / `NOT_CONFIGURED` | **Gated (No Live Creds)** |

---

## ⚙️ Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 19, TypeScript, Vite 8, Leaflet, Recharts, Lucide Icons |
| **Design System** | Awadhi Botanical / Nawabi Modernism (`Playfair Display`, `Inter`, `JetBrains Mono`) |
| **Backend** | Python 3.12, FastAPI, Pydantic, SQLAlchemy, Uvicorn |
| **ML & Routing** | scikit-learn (Random Forest v2), Custom Python RAPTOR, NetworkX |
| **Deployment** | Docker, Railway (FastAPI + SQLite `demo` API), Vercel (React SPA), Render Blueprint (`render.yaml`) |
| **Verification** | Pytest (`297` tests), Node Test Runner (`16` unit tests), Playwright E2E (`8` specs), `oxlint`, `tsc -b && vite build` |

---

## 🛡️ Safety, Data Provenance & Ethical Guardrails

> [!IMPORTANT]
> - **Simulated Data Labeling**: All synthetic fleet units (`RTH-101`–`RTH-105`), simulated Metro corridor (`METRO-LKO-NS`), and ML replay data are explicitly labelled `SIMULATED` and never represented as live LCTSL/UPMRC feeds.
> - **Production Isolation**: When `RATHNITI_ENV` is unset, the backend defaults to `production` (`backend/rathniti-production.db`), returning `503 UNAVAILABLE` for operational endpoints instead of synthetic fixtures.
> - **No Fabricated Auth or Walking Paths**: Missing Chalo credentials return `NOT_CONFIGURED` / `UNAVAILABLE` (never fake tokens); unimported OSM pedestrian paths are labeled as approximate straight-line connectors.
> - **Fail-Closed Admin Endpoints**: `verify_admin_key` fails closed with `503` if `ADMIN_API_KEY` is unset and `401` on invalid headers.

---

## 💻 Quick Start Guide (Windows PowerShell)

### 1. Start the Backend (Terminal 1)

```powershell
.venv\Scripts\Activate.ps1

# Use "demo" for read-only reviewer mode or "development" for local simulation mutations.
# Omit RATHNITI_ENV to run in fail-closed "production" mode.
$env:RATHNITI_ENV = "demo"

.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

### 2. Start the Frontend (Terminal 2)

```powershell
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Open **http://127.0.0.1:5173** in your browser.

### 3. Run Verification Suite

```powershell
# Backend Pytest suite (297 tests)
.venv\Scripts\python.exe -m pytest backend/tests/ -q

# Frontend TypeScript check, production build & unit tests (16 tests)
cd frontend
npm run build
npm test

# Frontend Playwright E2E suite (8 specs, requires backend + Vite running)
npm exec playwright -- test --config=playwright.config.ts
```

---

## 📁 Repository Structure

```text
Rathniti_Antigravity_Bootstrap/
├── backend/
│   ├── main.py                 # FastAPI app, CORS, prod/demo gates & API routes
│   ├── routing/                # RAPTOR engine, availability, opportunistic reranker & trajectory predictor
│   ├── ml/                     # Random Forest v2 demand forecasting, training & historical replay
│   ├── transit_data/           # Normalized GTFS models, parser, validator & dataset manager
│   ├── walking/                # OSM pedestrian/road NetworkX importer & A* footpath connector
│   ├── optimizer.py            # Deterministic capacity-aware FleetOptimizer
│   └── tests/                  # 297 Pytest unit, integration, security & regression tests
├── frontend/
│   ├── src/design/             # Awadhi Botanical tokens & responsive 12-column CSS
│   ├── src/components/ui/      # LayoutPrimitives & Leaflet MapPanel
│   ├── src/components/passenger/ # Safar screens (Home, Explore, JourneyPlanner, LiveTrack, Sawari, Harit)
│   ├── src/components/operator/  # Sanchaalan screens (Overview, LiveFleet, Analytics, Sustainability, Sources)
│   └── tests/                  # Node unit tests (availability, map eligibility, journey leg geometry)
├── docs/                       # Architecture, routing, provenance, pitch deck & audit docs
├── Dockerfile                  # Container image for demo API (RATHNITI_ENV=demo)
├── render.yaml                 # Render Blueprint configuration
└── .env.example                # Environment variable template (RATHNITI_DB_CONNECTION_URI, etc.)
```
