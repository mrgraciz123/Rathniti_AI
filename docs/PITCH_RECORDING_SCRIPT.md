# Rathniti AI — Pitch Deck & Screen Recording Runbook

Use this guide to record a crisp **3-minute product pitch + live demo video** using the interactive Awadhi Botanical pitch deck ([RATHNITI_PITCH_DECK.html](RATHNITI_PITCH_DECK.html)) and the live local application (`http://127.0.0.1:5173`).

---

## 1. Pre-Recording Setup (Windows PowerShell)

To show the **SIMULATED Lucknow fleet (`RTH-101` to `RTH-105`)**, corridors, and optimization engine live during your recording, start the backend in `development` mode:

### Terminal 1 — Backend (`development` mode for demo)
```powershell
cd d:\SaathiRide\Rathniti_Antigravity_Bootstrap
.venv\Scripts\Activate.ps1
$env:RATHNITI_ENV = "development"
.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

### Terminal 2 — Frontend
```powershell
cd d:\SaathiRide\Rathniti_Antigravity_Bootstrap\frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

### Open Two Browser Tabs
- **Tab 1 (Pitch Slides)**: Open `d:\SaathiRide\Rathniti_Antigravity_Bootstrap\docs\RATHNITI_PITCH_DECK.html` in Chrome/Edge and press **F11** (Fullscreen).
- **Tab 2 (Live App)**: Open `http://127.0.0.1:5173`.
- **Recorder**: Use **OBS Studio** (free) or **Windows + Alt + R** (Xbox Game Bar) / **Clipchamp** at `1920×1080`.

---

## 2. Shot-by-Shot Recording Script (~3 Minutes)

### Scene 1 — Hook & Vision (0:00 – 0:30) · *Tab 1: Slides 1–2*
- **On Screen**: Slide 1 (`Rathniti AI — Tehzeeb in Every Journey`), then press `→` to Slide 2 (`The Urban Transit Gap`).
- **Narration**:
  > "Public transport in growing Indian cities like Lucknow is fragmented — buses, metro, and walking connections live in separate silos. We built **Rathniti AI** — *Tehzeeb in Every Journey* — a local-first, zero-budget urban mobility platform that unifies passenger journeys and fleet intelligence."

### Scene 2 — Architecture & Trust (0:30 – 1:00) · *Tab 1: Slides 3–4 & 6*
- **On Screen**: Step through Slide 3 (`Safar & Sanchaalan`), Slide 4 (`GTFS + OSM Walking + Provenance`), and Slide 6 (`Safety & Transparency`).
- **Narration**:
  > "Rathniti combines two experiences on one FastAPI and SQLite foundation: **Safar** for commuters, and **Sanchaalan** for transit operators. Every record carries strict data provenance — synthetic demo vehicles are always labelled `SIMULATED`, and production mode safely isolates unverified feeds."

### Scene 3 — Live Demo: *Safar* Passenger App (1:00 – 1:50) · *Tab 2: `http://127.0.0.1:5173`*
1. **Home**: Show the 4 mobility metric cards, corridor search, and Lucknow Leaflet map.
2. **Explore**: Click **Explore**, type `Charbagh` or click a stop on the map to show stop details.
3. **Journey Plan**: Click **Journey Plan**, keep `Charbagh Station` → `Munshi Pulia`, click **Find Journeys** to show the 5:7 workspace and route overlays.
4. **Live Track**: Click **Live Track**, select `RTH-101` in the left vehicle list — point out the 3-column split (list, map, telemetry/provenance panel).
5. **Harit Safar**: Click **Harit Safar** briefly to show the sustainability insights (mentioning they are clearly labelled `SIMULATED` estimates).
- **Narration**:
  > "Switching to our live local build in the **Awadhi Botanical** interface — in **Safar**, passengers get a map-first home, corridor exploration, a 5:7 multimodal journey planner, and a 3-column live tracker showing our simulated Lucknow fleet `RTH-101` through `RTH-105` with explicit provenance."

### Scene 4 — Live Demo: *Sanchaalan* Operator Suite (1:50 – 2:40) · *Tab 2: Switch header pill to `Sanchaalan`*
1. **Overview**: Click **Auto-Advance** on Overview to show simulated buses moving on the Lucknow map alongside KPIs and active incidents.
2. **Live Fleet**: Click **Live Fleet**, click a vehicle row to highlight it on the map.
3. **Optimisation**: Click **Optimisation**, click **Run Optimisation** to show before/after passenger wait-time charts and transparent advisory explanations.
4. **Data & Sources**: Click **Data & Sources** to show the structured Chalo/LCTSL adapter and OSM walking/road graph tables.
- **Narration**:
  > "Switching to **Sanchaalan**, operators monitor fleet status, dispatch vehicles from a unified table-and-map view, and run our transparent proportional-headway optimizer — advisory recommendations with clear before-and-after wait time impact, while keeping partner feeds gated behind authorization."

### Scene 5 — Closing (2:40 – 3:00) · *Tab 1: Slides 7–8*
- **On Screen**: Switch back to Tab 1, show Slide 7 (`Roadmap: M1–M3 Done, M4 RAPTOR Next`) and Slide 8 (`Thank You`).
- **Narration**:
  > "Rathniti AI already passes 204 backend tests and full TypeScript verification on a zero-budget open stack. Next up is our custom Python RAPTOR multimodal engine and verified LCTSL/UPMRC schedule integration. Thank you."
