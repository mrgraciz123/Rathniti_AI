# Rathniti AI — Accessibility QA Report (Phase 3)

**Date:** `2026-12-11`  
**Method:** Live Chromium DOM inspection via Playwright (`1366×768`)  
**Note:** Automated DOM checks do **not** constitute full WCAG 2.1 AA compliance certification.

---

## 1. Automated DOM & ARIA Checks

| Check | Observed Result | Status |
| :--- | :--- | :---: |
| **Heading Hierarchy (`Journey Plan`)** | `["H1", "H2", "H3", "H3"]` (semantic `H1 -> H2 -> H3` progression) | `PASS` |
| **Form Input Labels (`Journey Plan`)** | All 6 controls (`jp-origin`, `jp-dest`, `jp-dep`, `jp-walk`, `jp-tx`, `jp-scenario`) have explicit `<label for=...>` (`hasLabel: true` for `6/6`) | `PASS` |
| **Role Switcher Tabs (`Safar` / `Sanchaalan`)** | Uses `role="tablist"` and `role="tab"` with `aria-selected` state | `PASS` |
| **Mobile Drawer Controls** | Hamburger button has `aria-label="Open navigation drawer"`; close button has `aria-label="Close navigation menu"` | `PASS` |
| **Map Container ARIA (`P3-002`)** | `.leaflet-container` reports `role: null`, `ariaLabel: null` | `FAIL` (Low) |
| **Screen-Reader Live Navigation / Contrast Audit** | Not tested with NVDA/JAWS or axe-core | `NOT TESTED` |
