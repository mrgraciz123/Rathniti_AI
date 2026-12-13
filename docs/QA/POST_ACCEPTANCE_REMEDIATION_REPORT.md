# Rathniti AI — Post-Acceptance Bug Remediation Report

**Date:** `2026-12-12`  
**Branch:** `feat/opportunistic-multimodal-routing` (HEAD `97ddf60`)  
**Scope:** Targeted remediation of `ACC-BUG-001`, `ACC-BUG-002`, and `ACC-BUG-003` from `MULTIMODAL_GREEN_MOBILITY_ACCEPTANCE_REPORT.md`, plus explicit `SIMULATED SESSION ESTIMATES` and hourly CO₂e derivation labeling. No commits, pushes, merges, or deployments performed.

---

## 1. Remediations Implemented

| Bug ID | Root Cause | Files Changed | Fix & Verification | Status |
| :--- | :--- | :--- | :--- | :---: |
| **ACC-BUG-001** | `.metric-card__value` used fixed `1.55rem` monospace inside `overflow: hidden` `col-span-3` cards, clipping `"Unavailable"` at `1280×720`. | `frontend/src/design/global.css` | Added responsive `clamp(...)` font sizing, `overflow-wrap: anywhere`, `word-break: break-word`, and `min-width: 0` on `.metric-card__value` and `.metric-card__value--mono`. Verified `"Unavailable"` unclipped in `docs/QA/artifacts/acc-sanchaalan-sustainability-1280.png` and across all 7 viewports (`360..1920px`). | `FIXED` |
| **ACC-BUG-002** | `.sidebar-nav-btn:hover` (`color: var(--white)`) overrode `.sidebar-nav-btn.active` when hovered/focused, reducing contrast on the gold gradient. | `frontend/src/App.css` | Set explicit `background: transparent; color: #F5F0E6` for inactive items, high-contrast `#FFFFFF` hover only on `:not(.active)`, visible `#FBE5B2` focus-visible outline, and `#0F1E2E` deep-navy text across `.active`, `.active:hover`, and `.active:focus-visible`. | `FIXED` |
| **ACC-BUG-003** | (a) Walking-only trips (`0.6 km`) were credited `0.77` avoided private car trips; (b) `EMISSIONS_METHODOLOGY.md` lacked explicit TTW vs WTW/Scope-2 boundaries and dated benchmarks; (c) Harit Safar and Sanchaalan needed clearer simulated/derivation disclosures. | `backend/sustainability_service.py`, `docs/QA/EMISSIONS_METHODOLOGY.md`, `frontend/src/components/passenger/HaritSafar.tsx`, `frontend/src/components/operator/Sustainability.tsx`, `backend/tests/test_multimodal_green_mobility.py` | Walking-only and zero-distance trips now fail closed on avoided-car attribution (`avoided_trips_status="UNAVAILABLE"`, `estimated_private_trips_avoided=None`, `estimated_vkt_avoided_km=None`); motorized `estimated_vkt_avoided_km` uses `transit_km / 1.3`. Documented TTW (Bus/Car) vs Scope-2 grid (Metro) boundaries and dated benchmark references (WRI India 2015, CEA v19.0 2023). Labeled Harit Safar as `SIMULATED SESSION ESTIMATES` and added explicit hourly derivation formula note to Sanchaalan `Sustainability.tsx`. | `FIXED` |

---

## 2. Verification Results (Post-Remediation)
- **Backend Pytest (`.venv\Scripts\python.exe -m pytest backend/tests/ -q`):** `297 passed, 1 warning in 44.02s`
- **Frontend Lint (`npm --prefix frontend exec oxlint`):** `Found 0 warnings and 0 errors.` (`34` files)
- **Frontend Unit Tests (`npm --prefix frontend test`):** `11/11` passed (`0` failed, `0` skipped)
- **Frontend Production Build (`npm --prefix frontend run build`):** `tsc -b && vite build` succeeded in `1.68s`
- **Playwright Acceptance Suite (`frontend/e2e/multimodal_acceptance.spec.ts`):** `3 passed (24.2s)`
- **Responsive Overflow Check (`360`, `390`, `768`, `1024`, `1280`, `1366`, `1920` px):** `0` horizontal overflow (`scrollWidth === innerWidth` on all `7` viewports, `docs/QA/artifacts/acceptance-telemetry.json`).

---

## 3. Remaining Data Blockers (Unchanged)
- Real Lucknow `.osm.pbf` pedestrian dataset (`walking_graph_imported=False`).
- Authorized live LCTSL / Chalo / UPMRC operational feeds and onboard OBD/fuel telemetry (`UNAVAILABLE`).
