# Rathniti AI — Agent Instructions

## Product goal
Build a local-first, simulation-first fleet management and optimization prototype. Rathniti AI is the software platform. SafeComm is a future onboard data-capture device.

## User skill level
The owner is a beginner. Explain decisions simply, give exact Windows PowerShell commands, and avoid unexplained jargon.

## Engineering workflow
1. Read the relevant docs before coding.
2. Work only on the current approved milestone.
3. Before editing, state which files will change and why.
4. Prefer small, reversible changes.
5. After changes, run relevant tests, type checks, and build checks.
6. Report exact commands, actual results, known failures, and next step.
7. Never silently delete or replace user files.
8. Do not invent successful test results.
9. Keep setup steps documented in README.md.
10. Keep code understandable and avoid premature abstraction.

## Product constraints
- Zero-budget development: local tools and simulated data first.
- Never label mock coordinates or generated events as live data.
- No direct control of real vehicles or dispatch decisions.
- Recommendations are advisory and require human review.
- No real payments, official tickets, or actual emergency response in the prototype.
- No camera/audio surveillance in the MVP.
- Do not put secrets, credentials, personal data, or API keys in source control.
- Do not add paid services without explicit approval.
- Preserve accessibility, privacy, security and clear data-source labels.

## Architecture direction
- Frontend: React + TypeScript + Vite.
- Map: Leaflet / React-Leaflet with OpenStreetMap tiles for development.
- Backend: Python + FastAPI.
- First persistence: SQLite.
- Tests: Pytest for backend; frontend build/typecheck.
- Optimization: transparent baseline rules first; OR-Tools later when constraints and data are defined.
- Hardware: phone GPS or simulated device messages first; ESP32 prototype only after API contract is stable.

## Done means
A milestone is complete only when its acceptance criteria pass, the app can be started from documented commands, and the documentation is updated.
