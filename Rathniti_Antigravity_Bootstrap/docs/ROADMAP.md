# Rathniti AI — Milestone Roadmap

Do not skip ahead. Complete and verify one milestone before beginning the next.

## Milestone 0 — Workspace and prerequisites
**Goal:** make the project understandable and reproducible.
- Check Python, Node.js, npm, Git availability.
- Create a README and environment instructions.
- Add `.gitignore`.
**Acceptance:** exact setup commands are documented; no secrets committed.

## Milestone 1 — Running skeleton
**Goal:** frontend and backend run locally.
- FastAPI `GET /health`.
- React page with Rathniti title, demo-data banner and backend status.
- CORS configured for local Vite origin.
- Basic backend test.
**Acceptance:** API health works, dashboard shows API status, backend tests pass, frontend production build passes.

## Milestone 2 — Simulated fleet
- Five clearly labelled simulated vehicles.
- `GET /vehicles`.
- Dashboard vehicle cards/table.
- Validate coordinates and speed.
**Acceptance:** all vehicles show `SIMULATED`; invalid values rejected.

## Milestone 3 — Map and telemetry
- Add Leaflet map markers.
- `POST /telemetry`.
- Simulator advances sample coordinates.
- Dashboard refresh and API error state.
**Acceptance:** a test update changes a marker; API failure is visible.

## Milestone 4 — Persistence
- Add SQLite + SQLAlchemy.
- Add unique telemetry event IDs.
- Handle duplicate and out-of-order messages.
- Add migration/initialization notes.
**Acceptance:** records survive backend restart; duplicates do not create duplicate events.

## Milestone 5 — Fleet analytics
- Calculate delay flags only where scheduled-vs-observed data exists.
- Display data freshness.
- Use clearly labelled occupancy estimates or omit occupancy when unknown.
- Add explanations for each recommendation.
**Acceptance:** every recommendation includes evidence, limitation and human-review status.

## Milestone 6 — Optimization preview
- Define routes, stops, capacity, vehicle availability, service windows and constraints.
- Create a baseline and compare it to an OR-Tools model.
- Do not auto-dispatch.
**Acceptance:** tests verify hard constraints; report feasibility and objective value.

## Milestone 7 — SafeComm phone prototype
- Mobile-friendly device page sends GPS only with explicit local permission.
- Add device identity and authenticated requests before real network use.
- Test-only SOS event.
- Add offline queue and deduplication tests.
**Acceptance:** reconnect sync does not duplicate events; SOS is clearly test-only.

## Milestone 8 — Hardware experiment
Only if hardware is available or budget is approved:
- ESP32 + compatible GPS module.
- Send telemetry to local API over a safe test network.
- Add a physical test button.
- Test power, reconnects, GPS accuracy and failure modes.
**Acceptance:** repeatable bench test and written limitations.

## Milestone 9 — Authorized shadow pilot
- Get written permission from the operator.
- Define data purpose, access, retention, safety, and support.
- Collect only approved data.
- Keep recommendations advisory.
- Compare with a baseline before proposing changes.
**Acceptance:** stakeholder sign-off, security review, pilot report and go/no-go decision.
