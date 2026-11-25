<div align="center">

<img src="docs/assets/rathniti-hero-banner.jpg" alt="Rathniti AI — Awadhi Botanical Mobility Banner" width="100%" />

<br />

# Rathniti AI

### *Tehzeeb in Every Journey* • Lucknow Urban Mobility Intelligence

**A local-first, simulation-first multimodal public transport & fleet optimization platform**

<p>
  <img src="https://img.shields.io/badge/Frontend-React_19_+_TypeScript-315B46?style=for-the-badge&logo=react&logoColor=white" alt="React 19 + TypeScript" />
  <img src="https://img.shields.io/badge/Backend-FastAPI_+_Python-527D8A?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI + Python" />
  <img src="https://img.shields.io/badge/Database-SQLite_+_NetworkX-B69A6A?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite + NetworkX" />
  <img src="https://img.shields.io/badge/GIS-Leaflet_+_OpenStreetMap-E58A27?style=for-the-badge&logo=leaflet&logoColor=white" alt="Leaflet + OpenStreetMap" />
  <img src="https://img.shields.io/badge/Tests-204_Pytest_+_7_Unit-315B46?style=for-the-badge" alt="Tests Passing" />
</p>

<p>
  <a href="#-the-vision">Vision</a> •
  <a href="#-product-showcase">Showcase</a> •
  <a href="#%EF%B8%8F-platform-architecture">Architecture</a> •
  <a href="#-core-features">Features</a> •
  <a href="#-quick-start-guide-windows-powershell">Quick Start</a> •
  <a href="#%EF%B8%8F-safety-data-provenance--ethical-guardrails">Provenance</a>
</p>

</div>

---

## 🌍 The Vision

> **Static timetables** organize schedules.  
> **Live telemetry** tracks vehicles.  
> **Rathniti AI** unifies the journey.

**Rathniti AI** transforms fragmented city transit data into a unified, provenance-aware mobility platform for Lucknow (LCTSL buses, Lucknow Metro, and pedestrian walking networks).  
Built with the **Awadhi Botanical** design system — combining warm ivory, Nawabi green, restrained saffron, and antique gold — it pairs a **Passenger App (*Safar*)** and an **Operator Suite (*Sanchaalan*)** over one transparent data foundation.

---

## ⚡ Why Rathniti AI?

<table>
<tr>
<td width="33%" valign="top">

### 🚌 Passengers (*Safar*)
- **Map-First Home** with nearby corridors & stops
- **5:7 Journey Planner** across bus, metro & walk
- **3-Column Live Track** with real coordinates
- **Meri Sawari** saved routes & preferences
- **Harit Safar** green mobility insights

</td>
<td width="33%" valign="top">

### 🖥️ Operators (*Sanchaalan*)
- **Fleet Overview** KPIs, map & incidents
- **Live Fleet & Dispatch** table + map sync
- **Headway Optimiser** before/after wait gains
- **Route Analytics** demand vs. capacity charts
- **Data & Sources** provenance & OSM status

</td>
<td width="33%" valign="top">

### 🏛️ City Authorities
- **Strict Provenance** (`SIMULATED`, `OFFICIAL_STATIC`, `OSM_DERIVED`)
- **Production Isolation** defaults safely to `UNAVAILABLE`
- **Advisory-Only AI** (no autonomous dispatch)
- **Zero-Budget (`₹0`)** 100% local open-source stack

</td>
</tr>
</table>

---

## 📸 Product Showcase

<div align="center">

<img src="docs/assets/showcase-sanchaalan.jpg" alt="Rathniti AI — Sanchaalan Operator Dashboard (Awadhi Botanical)" width="92%" />

*Sanchaalan Operator Suite — 12-column Awadhi Botanical layout with KPI metrics, Lucknow corridor map, fleet telemetry table, and headway optimization analytics.*

</div>

---

## 🏗️ Platform Architecture

```mermaid
flowchart LR
    UI["React 19 + TypeScript + Vite<br/>Awadhi Botanical 12-Col UI"] -->|REST / JSON| API["FastAPI Backend"]

    subgraph Core["Backend Services & Guardrails"]
        API --> GUARD["Runtime & Provenance Guard<br/>(production vs. development)"]
        API --> FLEET["Fleet & Simulation Engine<br/>(RTH-101 .. RTH-105)"]
        API --> GTFS["GTFS Static Importer<br/>& Validator (M1 / M2)"]
        API --> WALK["OSM Walking & Road<br/>NetworkX Graph (M3 / M2.1)"]
        API --> OPT["Proportional Headway<br/>Optimizer & ETA Engine"]
    end

    Core --> DB[("SQLite Databases<br/>dev · prod · provider_state")]
```

---

## 🚀 Core Features

| Module | Capability | Data Provenance |
| :--- | :--- | :--- |
| 🗺️ **Interactive GIS Maps** | Leaflet + OpenStreetMap corridor polylines, stops & vehicle pins | `OSM_DERIVED` / `SIMULATED` |
| 🧭 **Safar (Passenger)** | Home, Explore, Journey Plan, Live Track, Meri Sawari, Harit Safar | Explicit status strip |
| 🖥️ **Sanchaalan (Operator)** | Overview, Network Map, Live Fleet, Optimisation, Analytics, Sustainability, Data & Sources | Audit & freshness tags |
| ⚡ **Headway Optimizer** | Proportional headway allocation with wait-time & CO₂ abatement estimates | `ADVISORY` |
| 🚶 **OSM Walking Network** | Pedestrian routing & stop-access distances via NetworkX + Osmium | `OSM_DERIVED` |
| 📦 **GTFS Static Engine** | Transactional GTFS import, FK validation & `>24:00` overnight trips | `OFFICIAL_STATIC` |
| 🔌 **Partner Gateway** | Chalo / VTS adapter with HMAC & API-key trust registry | `AUTH_REQUIRED` |

---

## ⚙️ Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 19, TypeScript, Vite 8, Leaflet, Recharts, Lucide Icons |
| **Design System** | Awadhi Botanical (`Playfair Display`, `Inter`, `JetBrains Mono`, 8px grid) |
| **Backend** | Python, FastAPI, Pydantic, SQLAlchemy |
| **GIS & Graphs** | SQLite, NetworkX, Osmium, OpenStreetMap |
| **Verification** | Pytest (204 tests), Node Test Runner (7 unit tests), `tsc -b && vite build` |

---

## 🔄 User Journey

```text
Safar (Passenger):
  Home (Map & Nearby) ──▶ Explore (Stops) ──▶ Journey Plan (5:7) ──▶ Live Track (3-Col) ──▶ Meri Sawari & Harit Safar

Sanchaalan (Operator):
  Overview & KPIs ──▶ Live Fleet & Dispatch ──▶ Run Optimisation ──▶ Route Analytics ──▶ Data Sources & Provenance
```

---

## 🛡️ Safety, Data Provenance & Ethical Guardrails

> [!IMPORTANT]
> - **Simulated Data Labeling**: All synthetic fleet units (`RTH-101` to `RTH-105`), coordinates, and green estimates are explicitly labelled `SIMULATED` and never presented as live LCTSL buses.
> - **Production Isolation**: When `RATHNITI_ENV` is unset, the backend defaults to `production` (`backend/rathniti-production.db`), returning structured `UNAVAILABLE` states instead of synthetic fixtures.
> - **No Unverified Live Claims**: Live partner feeds require authorized credentials and remain gated behind `AUTH_REQUIRED`.
> - **Advisory Only**: No automated control of real vehicles, no real fare/payment processing, and no camera/audio surveillance.

---

## 💻 Quick Start Guide (Windows PowerShell)

### 1. Start the Backend (Terminal 1)

```powershell
.venv\Scripts\Activate.ps1

# Enable development mode to explore the SIMULATED Lucknow fleet (RTH-101..RTH-105)
# Omit this line to run in safe production mode (live feeds UNAVAILABLE)
$env:RATHNITI_ENV = "development"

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
# Backend test suite (204 tests)
.venv\Scripts\pytest backend/tests/ -q

# Frontend typecheck, build & unit tests
cd frontend
npm run build
npm test
```

---

## 📁 Repository Structure

```text
Rathniti_Antigravity_Bootstrap/
├── backend/                    # FastAPI server, GTFS engine (M1/M2), Walking graph (M3), Provenance
├── frontend/                   # React 19 + TypeScript + Awadhi Botanical 2.0 UI
│   ├── src/design/             # Design tokens & 12-column responsive global CSS
│   ├── src/components/ui/      # LayoutPrimitives & MapPanel
│   ├── src/components/passenger/  # Safar screens (Home, Explore, Plan, Track, Sawari, Harit)
│   └── src/components/operator/   # Sanchaalan screens (Overview, LiveFleet, Sustainability, DataSources)
├── docs/
│   ├── assets/                 # README hero banner & UI showcase visuals
│   └── ...                     # Architecture, M1.5, M2.0, M2.1 & onboarding documentation
└── .env.example                # Environment configuration template
```
