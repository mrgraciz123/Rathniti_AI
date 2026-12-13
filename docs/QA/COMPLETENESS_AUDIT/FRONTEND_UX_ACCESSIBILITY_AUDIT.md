# Rathniti AI — Frontend Engineering, UX & Accessibility Audit

**Status:** `FUNCTIONAL` (`oxlint` `0 warnings, 0 errors`; `tsc -b && vite build` passes; `0` responsive overflow `360..1920px`).

- **Build & Type Safety:** React 19 + TypeScript 6 + Vite 8 (`tsc -b && vite build` succeeds in `1.58s`). Note: main JS bundle is `946.85 kB` (`271.63 kB` gzip), triggering Vite's >500 kB chunking advisory.
- **Lint Hygiene:** `npm --prefix frontend exec oxlint` passes with `0` warnings and `0` errors across `34` files (no lint suppressions added).
- **Responsive Design:** Verified `scrollWidth === innerWidth` (`overflow: false`) at `360`, `390`, `768`, `1024`, `1280`, `1366`, and `1920` px. `ACC-BUG-001` (KPI `"Unavailable"` clipping) and `ACC-BUG-002` (sidebar contrast) verified fixed.
- **Accessibility:**
  - Semantic headings (`H1 -> H2 -> H3`) and `6/6` explicit `<label for=...>` bindings on `JourneyPlanner` inputs.
  - `role="tablist"` / `role="tab"` on Safar/Sanchaalan switcher; `aria-label` on mobile drawer buttons.
  - **Open Defect `P3-002` (Low):** `.leaflet-container` has `role=null` and `aria-label=null`.
  - **Not Tested:** Full WCAG contrast/screen-reader (`axe-core`/NVDA) and Lighthouse audits remain `NOT TESTED`.
- **Console Noise (`P3-001`, Low):** `WeatherPanel.tsx` fetches `/api/weather/lucknow` in `demo` mode, producing `403` console errors while degrading UI to `Offline`.
