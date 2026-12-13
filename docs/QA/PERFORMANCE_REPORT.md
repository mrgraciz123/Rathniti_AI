# Rathniti AI — Performance QA Report (Phase 3)

**Date:** `2026-12-11`  
**Environment:** Windows local host, FastAPI (`127.0.0.1:8000`, `demo` mode) + Vite dev server (`127.0.0.1:5173`), Chromium `160.0.8195.19`

---

## 1. Observed Browser & API Timings (`docs/QA/artifacts/telemetry.json`)

| Metric | Observed Value | Status |
| :--- | :---: | :---: |
| `domContentLoadedMs` (Navigation Timing) | `106 ms` | `PASS` |
| `loadEventEndMs` (Navigation Timing) | `107 ms` | `PASS` |
| `initialLoadMs` (Goto `/` until `Rathniti AI` `H1` visible) | `692 ms` | `PASS` |
| `journeyPlanMs` (`Charbagh Station -> Munshi Pulia` RAPTOR click to render) | `113 ms` | `PASS` |
| Full Playwright Suite (4 multi-step specs, 7 viewports) | `24.2 s` | `PASS` |
| Production Bundle (`tsc -b && vite build`) | `1.07 s` (`index-CBhbo7DH.js` `934.92 kB` / `268.98 kB` gzip) | `PASS` (bundle >500 kB Vite chunk warning noted) |
| Lighthouse CLI Audit | — | `NOT TESTED` (`lighthouse` CLI not installed) |
