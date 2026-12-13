# Rathniti AI — Visual & Responsive QA Report (Phase 3)

**Date:** `2026-12-11`  
**Browser:** Chromium `160.0.8195.19` (Headless)  
**Artifacts Directory:** `docs/QA/artifacts/`

---

## 1. Responsive Viewport Matrix

| Device Class | Width × Height | `scrollWidth` | `innerWidth` | Horizontal Overflow | Screenshot Artifact | Status |
| :--- | :---: | :---: | :---: | :---: | :--- | :---: |
| Small mobile | `360 × 800` | `360` | `360` | `false` | `docs/QA/artifacts/viewport-360x800.png` | `PASS` |
| Mobile | `390 × 844` | `390` | `390` | `false` | `docs/QA/artifacts/viewport-390x844.png` | `PASS` |
| Large mobile | `430 × 932` | `430` | `430` | `false` | `docs/QA/artifacts/viewport-430x932.png` | `PASS` |
| Tablet | `768 × 1024` | `768` | `768` | `false` | `docs/QA/artifacts/viewport-768x1024.png` | `PASS` |
| Laptop | `1024 × 768` | `1024` | `1024` | `false` | `docs/QA/artifacts/viewport-1024x768.png` | `PASS` |
| Desktop | `1366 × 768` | `1366` | `1366` | `false` | `docs/QA/artifacts/viewport-1366x768.png` | `PASS` |
| Large desktop | `1920 × 1080` | `1920` | `1920` | `false` | `docs/QA/artifacts/viewport-1920x1080.png` | `PASS` |

---

## 2. Visual Inspection Findings (Observed in Screenshots)
- **`map-multimodal.png`:** Deep Midnight Navy sidebar, 44–52px logo, golden skyline footer, OpenStreetMap tiles, green Bus and saffron Metro polylines, and transfer pins all render cleanly without overlap. Explicit OSM approximate-walking banner is visible above the itinerary card.
- **`sanchaalan-overview-desktop.png`:** `LIVE FEED: UNAVAILABLE` and `SIMULATION: READ-ONLY DEMO (SIMULATED)` banners appear clearly at top; KPI cards (`5`, `4`, `3/5`, `4`) align in a balanced 4-column grid; `Reset (Demo Read-Only)` is disabled; Leaflet map shows `RTH-105 SIM` marker.
- **`safar-journey-mobile-390.png` & `viewport-360x800.png`:** Mobile hamburger drawer opens cleanly; form controls (`jp-origin`, `jp-dest`, `jp-dep`, `jp-walk`, `jp-tx`, `jp-scenario`) stack without clipping or horizontal overflow.
- **`map-default.png` & `journey-unavailable.png` & `sanchaalan-overview-mobile-390.png`:** Captured cleanly under `docs/QA/artifacts/`.
