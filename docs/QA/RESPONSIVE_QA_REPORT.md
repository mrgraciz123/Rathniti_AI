# Rathniti AI — Responsive & Accessibility QA Report

**Date:** `2026-12-11`  
**Live Browser Checks (`360`, `390`, `768`, `1024`, `1366`, `1920` px):** `BLOCKED` (Chrome DevTools `DevToolsActivePort` missing; Playwright not installed).

---

## 1. Viewport Verification Matrix

| Width | Live Browser Status | Static CSS Breakpoint Evidence (`App.css` & `global.css`) |
| :--- | :--- | :--- |
| `360px` | `BLOCKED` | Covered by `@media (max-width: 430px)` (`App.css:515`), `@media (max-width: 671px)` (`App.css:501`), `@media (max-width: 768px)` (`App.css:527`, `global.css:140`) |
| `390px` | `BLOCKED` | Mobile drawer + single-column stacking via `@media (max-width: 768px)` |
| `768px` | `BLOCKED` | Breakpoint boundary at `@media (max-width: 768px)` (`App.css:527`, `global.css:140`) |
| `1024px` | `BLOCKED` | Covered by `@media (max-width: 1024px)` (`App.css:462`) and `@media (max-width: 1120px)` (`global.css:131`) |
| `1366px` | `BLOCKED` | Desktop 2-column shell (`.nawabi-sidebar` + `.workspace-column`), `.page-container` (`max-width: 1360px`) |
| `1920px` | `BLOCKED` | Full desktop shell with `1360px` max content width |

---

## 2. Static Accessibility Observations
- `DemandAnalytics.tsx` (`218, 236, 257`): `<label htmlFor=...>` properly bound to `<select id=...>`.
- `JourneyPlanner.tsx` (`184..315`): All inputs/selects (`jp-origin`, `jp-dest`, `jp-dep`, `jp-walk`, `jp-tx`, `jp-scenario`) have explicit `htmlFor`/`id` bindings.
- `MapPanel.tsx:266`: Map canvas `div` still lacks `role="region"` / `aria-label` (minor accessibility gap; live keyboard/focus testing `BLOCKED`).
- **Post-Remediation Frontend Verification (`BUG-003`):** `npm --prefix frontend exec oxlint` passes with `0 warnings, 0 errors`; `npm --prefix frontend test` passes `11/11`; `npm --prefix frontend run build` (`tsc -b && vite build`) succeeds. Live browser viewport checks (`360..1920px`) remain `BLOCKED` without Playwright or Chrome DevTools.
