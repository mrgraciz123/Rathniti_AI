# Rathniti AI — Master Real-Time Transformation Blueprint

**Prepared:** 23 November 2026  
**Mode:** Read-only repository and public-source assessment. No application code or data was changed.  
**Scope:** Lucknow public transport. This blueprint does not claim any external API is accessible to Rathniti.

## Executive decision

Rathniti has a substantial FastAPI + React prototype, but it is not connected to a verified live bus provider. GPS validation and persistence endpoints exist; that is not the same as a GPS source. Official portals and public project descriptions confirm that bus tracking infrastructure and eCityBus live tracking exist. They do not publish a third-party API contract or grant Rathniti access in the materials reviewed. The key first dependency is written authorization and a documented read-only interface from LCTSL / Directorate of Urban Transport / the responsible VTS or ICCC operator.

Do not implement live tracking against undocumented web/mobile app calls. Keep demo/test functionality separate. In production with no valid source, return `UNAVAILABLE` or `UNKNOWN`; never show seeded records, demo coordinates, a guessed zero count, or stale values as live.

## 1. Existing architecture assessment

- **Backend:** `backend/main.py` FastAPI routes; Pydantic contracts in `backend/models.py`; SQLAlchemy/SQLite and schemas/seeds in `backend/database.py`.
- **Services:** `fleet_service.py`, `demand_service.py`, `passenger_service.py`, `gps_service.py`, `eta_engine.py`, `eta_validator.py`, `optimizer.py`, `simulation_service.py`, `chalo_adapter.py`, `lctsl_importer.py`.
- **Transit and walking:** `backend/transit_data/` contains GTFS models/parser/validator/importer/dataset manager; `backend/walking/` contains OSM import, graph routing and footpaths.
- **Frontend:** React + TypeScript + Vite. `frontend/src/App.tsx` calls local backend endpoints; components cover fleet, map, optimization, demand analytics, Chalo adapter and passenger flows.
- **Tests:** Pytest under `backend/tests/`, including synthetic GTFS/OSM fixtures; no frontend test runner/script was found.
- **APIs:** 72 FastAPI routes including framework docs and aliases. Groups cover health, fleet, routes/timetable/import, demand/survey, GPS/history, ETA/quality, provenance, optimization/apply, Chalo, simulation, passenger and walking.
- **Models:** vehicle, route, stop, demand, timetable, GPS history, surveys, ETA observations, Chalo mappings, canonical transit and walking datasets. Existing provenance columns are not consistently mandatory across responses.
- **Current persistence:** SQLite. Do not migrate databases before source contracts and deployment needs are known.

Previous audit evidence: 140 backend tests passed, frontend TypeScript/Vite build passed with a large bundle warning, and `pip check` passed. This verifies prototype code paths, not live-provider or browser end-to-end behavior.

## 2. Lucknow data-source feasibility

Public pages prove the systems or functions described there exist; they do not prove API availability, present-day coverage, access rights, or Rathniti authorization.

| Source | Evidence and available data | API/access, credentials and restrictions | Cadence/coverage | Feasibility |
|---|---|---|---|---|
| **LCTSL CityBus** | [Official portal](https://citybus.upgov.net/) has route/stoppage search; [timetable page](https://citybus.upgov.net/time-table) publishes route schedule information. | Reviewed pages do not document a public developer API. Request written read-only access and terms from LCTSL. | Public static page; refresh/update cadence not stated; Lucknow. | Primary request for vehicle registry, route/timetable master and AVL/VTS. |
| **UP Transport VLTS & EAS** | [UP VLTS portal](https://vlts.up.gov.in/home) describes AIS-140 device enlistment, tracking/history dashboards and monitoring center. | No general third-party LCTSL bus feed documented. Vendor/device enlistment is not a data-consumer API entitlement. Obtain formal authorization from system/data owner. | Real-time tracking described; Rathniti coverage/cadence unknown; Uttar Pradesh system. | Strong lead to identify VTS owner, integration process and data-sharing terms. |
| **Lucknow Smart City / ICCC / ITMS** | [LSCL](https://www.lucknowsmartcity.com/) describes city-bus GPS/ICT and traffic infrastructure. [NIUA case study](https://iccc.niua.org/icc/city-details/28c8edde3d61a0411511d3b1866f0636) reports bus VTMS, tracking dashboard, ETA and AFC summaries. | Evidence of infrastructure, not a public API. Contact LSCL/ICCC, responsible department and system integrator; obtain written access. | Current fleet/cadence/coverage must be verified. | Request source owner, API/interface spec, access rules, data retention and traffic feed availability. |
| **eCityBus UP** | [Official privacy policy](https://utdecitybusapi.ayushicomputers.in/Policy/PrivacyPolicy) says live tracking/ETA depends on GPS from VTS devices; [app listing](https://play.google.com/store/apps/details?id=com.up.eCitybus) describes GPS-based tracking. | No third-party API contract found. App privacy terms govern sharing; seek authorized aggregate AVL only. Exclude identity, ticket, payment, SOS data. | Live feature depends on VTS/device/network; cadence and Lucknow coverage need confirmation. | Strong contact route to Directorate of Urban Transport; ask for read-only API or webhook. |
| **Lucknow traffic data** | LSCL materials describe ITMS, signals and sensors. | No public traffic API found. Separate written authorization, coverage, terms and credentials required. | Current operational state/cadence unknown. | Optional ETA enhancement after bus feed. No provider selected. |
| **Community Lucknow GTFS** | [India_GTFS catalog](https://github.com/reclaimchennai/India_GTFS) lists 32 routes, 707 stops, 444 trips. Its notes attribute Lucknow to Chalo public scheduler. [Catalog docs](https://api.reclaim.city/docs/). | Public third-party feed, not official LCTSL API. Review source/licence and catalog terms; no Lucknow GTFS-RT is listed. | Static reconstructed schedule, not live bus data. | Schedule-only candidate after validation; cannot power live positions or occupancy. |
| **OpenStreetMap** | Open pedestrian/road geometry via [OSM](https://www.openstreetmap.org/); repo already has OSM walking import/routing. | ODbL attribution/share-alike requirements; public tile service is not bulk routing API. | Static/community-maintained; coverage varies. | Pedestrian paths and basemaps, not bus schedule/GPS/demand. |
| **Traffic/routing vendors** | Example: [INRIX docs](https://docs.inrix.com/) describe token-authenticated APIs. OSRM/GraphHopper are routing engines and do not themselves prove traffic data access. | Provider-dependent credentials, contracts and potentially fees; no Rathniti account configured. | Lucknow coverage and cadence unverified. | Not selected; check zero-budget/government source first; paid service needs explicit approval. |
| **GPS/VTS device vendors** | UP VLTS portal describes AIS-140 device processes; no Rathniti device/provider configured. | Device/system feed is restricted/unknown. Existing government VTS should be investigated before purchasing hardware. | Device/network dependent. | Later SafeComm path only after API contract, consent, identity and security are stable. |
| **Ticketing / passenger counts** | NIUA case study describes aggregate AFC summaries; eCityBus policy describes personal ticket/pass data. | No Rathniti export/API access documented. Ticketing is sensitive and tickets alone do not equal occupancy. Request aggregate boarding/alighting only with authority. | Unknown. | If unavailable, occupancy/demand must be `UNKNOWN`. Never ingest PII for this MVP. |

## 3. Feature-to-source matrix

| Feature | Current source/behavior | Required real source | Access status | Priority |
|---|---|---|---|---|
| Fleet inventory/status | Seeded RTH demo fleet and mutable local DB | LCTSL/DUT asset registry/status | Restricted; request | M0/M2 |
| Live vehicle map | Fixed coordinates and simulation ticker | Authorized AVL/VTS GPS | No Rathniti access verified | M0/M2 |
| GPS history | Local submitted telemetry | Provider events with stable ID/source time | Endpoint exists; source not verified | M2 |
| Routes/stops/timetables | Seeded corridors and Route 101 data | Authority master or validated licensed GTFS | Public timetable pages; feed/license confirmation needed | M0/M3 |
| Nearby stops/walks | Local stops and imported OSM graph | Verified transit stops + dated OSM paths | OSM import supported; transit source requires validation | M3 |
| Nearby ETA/next-stop ETA | Straight-line speed heuristic and fixed minute offsets | Fresh AVL matched to trip/route shape; optional approved traffic | Unavailable | M2/M3 |
| Journey times/transfers/fare | Fixed journey alternatives and fare values | Active GTFS service, calendar, transfer rules; official fare source | Static candidate only | M3 |
| Occupancy/crowding | Hardcoded per-vehicle map and fallback | APC/ETM/operator count aggregate | No access verified | M0/M4; else UNKNOWN |
| Demand charts | Seeded demand and frontend fallback | Aggregate counts or documented survey protocol | Survey endpoint exists; no verified feed | M4; else unavailable |
| Alerts | Deterministic service notices | Operator alert feed or evidenced advisory | Not verified | M3; else no live alerts |
| Optimization | Fixed `TARGET_ASSIGNMENTS`, simplified estimates | Verified vehicles, capacity, demand, schedule, constraints | Inputs unavailable | M4; return insufficient data |
| Emissions | Fixed factor times estimated passengers and UI fallback | Documented formula/baseline and actual inputs | Not established | M4; suppress savings claim |
| Analytics/dashboard | API values plus fallback defaults | Provenanced backend metrics with freshness | Partly API-integrated; no frontend tests | M5 |
| Chalo connector | Mock and simulated auth paths | Written partner agreement + API spec + real credentials | No integration verified | M0/M2 |

## 4. Mock-data elimination plan

| File/module | Existing behavior | Replacement/source | Required tests |
|---|---|---|---|
| `backend/fleet_service.py` | Seeds five RTH vehicles; empty-list reseed; reset restores demo fleet | Provider asset registry + AVL; production empty means unavailable | Empty production DB yields no vehicles; no reseed/reset in LIVE |
| `backend/database.py` | Seeds routes, stops, timetable, demand and fleet with fixed values | Authority/validated GTFS imports with dataset provenance | Production DB starts schema-only; migrations/backups preserve existing local data |
| `backend/simulation_service.py` | Advances positions/speeds along fixed route waypoints | Authorized provider events | Production router cannot invoke simulation; fixture only in tests |
| `backend/chalo_adapter.py` | Mock feed; simulated auth/config behavior | Documented authorized provider contract | Missing credentials fail closed; provider contract and signature tests |
| `backend/demand_service.py` | Synthetic route demand | Aggregated observed counts/survey with time window/source | Missing source returns unavailable; data quality/window validation |
| `backend/passenger_service.py` | Hardcoded occupancy; heuristic ETA; fixed journeys, durations, fares, crowd labels, next-stop ETAs, alerts | AVL + active GTFS; count/fare/alert sources | Missing fields remain UNKNOWN; no fabricated itinerary/fare/occupancy |
| `backend/eta_engine.py` | Straight-line distance, assumed minimum speed, timetable fallback | Fresh AVL, verified route shape/trip; separate scheduled vs predicted | stale/missing/mismatched trip cannot yield live ETA |
| `backend/optimizer.py` | Fixed assignments, fixed capacity/explanation, emissions factor, plan-apply mutation | Real fleet/service constraints/demand; OR-Tools only after objective defined | maintenance/missing/duplicate/insufficient vehicles => infeasible/insufficient data; no dispatch |
| `backend/lctsl_importer.py` | Hardcoded Route 101 specification/stops/coordinates | Source-licensed import with version/checksum/effective dates | provenance required; expired/unverified feed rejected for production |
| `backend/eta_validator.py`, `/api/eta/seed-observations` | Can create sample ground-truth observations | Genuine paired prediction and observed arrival | seed route disabled in production; samples confined to test fixtures |
| `backend/main.py` | SIMULATED health; simulation tick; provider switch; seed/import/mutating endpoints | Explicit mode/source registry, protected admin/provider endpoints | no configured provider => no demo records; production route allowlist/auth tests |
| `backend/models.py` | Defaults/required numeric metrics can imply a value exists | Nullable values plus provenance/status contract | missing values encode UNKNOWN, never zero or LIVE by default |
| `backend/gps_service.py` | Validates submitted coordinates but cannot prove origin | Signed authorized device/provider source with accuracy, ID, replay protection | unauthorized source not marked verified/live; stale/duplicate/out-of-order tests |
| `backend/demand_provenance.py` | Accepts manual survey counts | Approved aggregate protocol with enumerator/source/window | authenticated write; aggregate-only privacy tests |
| `backend/transit_data/` | GTFS parser/importer; test fixtures and filtering | Validated licensed authority source for production | fixtures not importable by app; expiry/licence/provenance checks |
| `backend/walking/` | OSM graph algorithm; tests include synthetic graphs | Dated OSM extract with attribution (walk only) | production selection excludes synthetic graph; no claim of live bus info |
| `frontend/src/components/UrbanMap.tsx` | Demo positions, “REAL GPS” inference, auto movement controls | Backend verified status, source/time/age | no provider => no markers/live badge; stale and disconnected UI tests |
| `frontend/src/components/passenger/LiveBusTracking.tsx` | Shows generated ETAs/occupancy; infers LIVE from missing flags | AVL/GTFS/count data with source | status from explicit backend enum; unknown fields render UNKNOWN |
| `frontend/src/components/passenger/PassengerHome.tsx` | Shows simulated nearby buses/crowding | Verified AVL and stop data | unavailable differs from zero vehicles; no stale live display |
| `frontend/src/components/passenger/JourneyPlanner.tsx` | Displays fixed journey/fare/time values | Validated active GTFS and official fares | unsupported fare/time omitted; invalid/unknown stops produce no invented route |
| `frontend/src/components/passenger/MyMobility.tsx` | Simulated lead-time/dispatch-like feedback | Verified operator notice; non-operational feedback | simulated messages absent in LIVE profile |
| `frontend/src/components/DemandAnalytics.tsx` | `FALLBACK_DEMAND`, emissions fallback and synthetic chart | Aggregate data and documented emissions methodology | API failure yields unavailable, not fallback number |
| `frontend/src/components/OptimizationPanel.tsx` | Projection and Apply action | Feasible constrained advisory plan with input evidence | no result with incomplete inputs; no production apply/dispatch |
| `frontend/src/components/ChaloIntegrationCard.tsx` | Defaults to MOCK/ready status | Provider registry health from backend | no provider shows unavailable; no mock selector in production |
| `frontend/src/App.tsx`, `frontend/src/types.ts` | Direct local fetches; fixed numeric contracts/defaults | Central API client and nullable provenance-aware DTOs | API outage/null/freshness tests; no false zero or live fallback |
| `frontend/index.html`, README/docs | Simulation/live wording can conflict | Mode-accurate copy and setup | docs follow-through check and source-label review |
| `backend/tests/*` | Synthetic GTFS/OSM/API data | Keep synthetic fixtures only in isolated tests | import-boundary test proves production modules never import fixtures |

Map-center coordinates used only to set a visual viewport are not vehicle observations; label/default them as a map view. This inventory targets operational metrics and data paths, not every test coordinate literal. Add a CI scan of production modules and review every match rather than blindly deleting constants.

## 5. Target data architecture and contract

```text
Authorized LCTSL/DUT/VTS/provider
       │ documented API or signed webhook
       ▼
Provider adapter (server-only credentials)
       ▼
Auth/signature → schema → ID mapping → time/accuracy validation → dedupe
       ▼
Canonical event store + source registry + append-only audit trail
       ▼
Quality/freshness evaluator → FastAPI REST + SSE/WebSocket
       ▼
React UI with source, observed/received time, quality and freshness state
```

Each adapter implements only a supplied, authorized specification; normalizes to a canonical schema; preserves provider IDs and timestamps; rejects replay, malformed, unmapped or out-of-bounds events; applies rate limits and bounded payload sizes; and exposes connection health separately from record freshness. Do not retain unnecessary raw payloads or PII.

Required record metadata, where relevant: `source_id`, `source_type`, `source_name`, licence/attribution, `recorded_at`, `received_at`, `updated_at`, quality and verification status, event/deduplication ID, route/vehicle scope, coverage, and freshness status/age. GPS additionally includes provider vehicle mapping and horizontal accuracy when supplied. Never default a missing timestamp to now or missing verification to LIVE.

Freshness policy: thresholds are configured per feed from an agreed provider cadence. `LIVE` means verified and inside threshold; `DELAYED` means genuine but late; `STALE` means real but too old for operational use; `UNAVAILABLE` means no valid source/connection; `UNKNOWN` means source or validity cannot be established. Keep historical stale observations for audit but exclude them from live queries. A disconnected feed is not a zero count.

## 6. Database migration strategy

1. Keep SQLite for M0/provider contract work. Do not install PostgreSQL/PostGIS before a source, multi-writer need, spatial workload, deployment and backup plan justify it.
2. Back up the current local DB before any schema change; inventory demo and user records. Never silently reclassify/delete existing data.
3. Add versioned reversible migrations, source/dataset registry, ingestion event IDs, uniqueness constraints and indexed timestamps. Adopt Alembic or an equivalent migration workflow before production schema evolution.
4. Tests use a separate temporary SQLite database and test-only fixture seeding. A production runtime starts schema-only and never imports fixture modules.
5. When PostgreSQL/PostGIS is justified, migrate from a backed-up SQLite copy, reconcile record counts/provenance, compare spatial queries, test rollback, document downtime and retain a recoverable backup.
6. Redis/Celery is not automatic. Choose durable queue/worker technology only after provider cadence, retry guarantees and hosting are agreed; avoid unnecessary dependencies.

## 7. API and frontend changes

Proposed endpoint direction (these names are design suggestions, not existing endpoints):

- `GET /api/status/data-sources`: source configuration and health, last successful contact and feed age (never secrets).
- `GET /api/fleet/vehicles`: provenance/freshness on each record; distinguish unavailable from verified empty fleet.
- Provider-specific signed webhook only after provider contract is supplied.
- Position history with bounded retention/limits and provenance.
- Route/trip/journey APIs sourced from active validated dataset and service date.
- SSE or WebSocket for validated updates/status; REST polling can remain fallback.
- Optimization preview returns `INSUFFICIENT_DATA`, `INFEASIBLE` or a feasible advisory plan with input record IDs, constraints, solver/version and objective. No production dispatch/apply.

In LIVE mode, remove/disable public simulator, seed, demo reset and mock-provider routes. Protect all mutations and credential operations with fail-closed auth/RBAC. Startup refuses LIVE if provider configuration is absent/invalid. Do not add an undocumented LCTSL URL.

Frontend: central API client, explicit backend source/freshness status (never infer LIVE from missing `is_simulated`), timestamps/attribution, immediate stale/unavailable state on disconnect, nullable metric handling, no fallback operational numbers, no production simulation controls. Add Vitest/React Testing Library for component states and Playwright for end-to-end workflows once API contracts stabilize. Test browser console, responsive and keyboard access.

## 8. Security and privacy requirements

- Fail-closed live startup, admin authorization and provider signatures; absent secret disables access rather than bypassing checks.
- RBAC on fleet updates/reset, provider configuration, imports, surveys, seed routes and other mutations. Audit actor/action without logging secrets.
- Signed webhooks, constant-time validation, timestamp/replay windows, event dedupe, strict payload limits, provider/device rate limits and validation.
- Credentials only on backend in environment/local secret store during development and managed secret store in production; rotation/redaction; never Vite/frontend or Git.
- Restrict import file paths to an approved directory; validate archive sizes/content and decompression limits.
- Least-privilege DB roles, backups/restore drills, retention and deletion policy, structured redacted logs, dependency scanning and incident plan.
- GPS is sensitive location data. Document purpose, lawful authority/consent, retention, operator access and sharing before collection. Use aggregates only for demand/occupancy; do not ingest passenger identity, Aadhaar, phone, payment, ticket account, or SOS information.
- No vehicle control, official ticketing, real payment, or emergency response; all recommendations remain advisory/human-reviewed.

## 9. M0–M6 plan

### M0 — Data-source discovery and authorization

**Tasks:** Identify LCTSL/DUT/ICCC/VTS data owner and system integrator; make formal read-only request for provider, API spec, auth, test environment, IDs/mapping, routes/timetables, feed cadence/coverage, history, retention, attribution, SLA and permitted use. Ask separately about aggregate APC/ETM counts and traffic feeds. Validate timetable/GTFS source, licence, service window. Maintain a source register. No scraping or endpoint guessing.

**Dependency:** an accountable organization/contact and written authorization for data access.

**Acceptance:** each production metric has an identified source or is marked BLOCKED; exact access/licence and freshness facts documented; no unsupported integration claim.

**Checks/tests:** source URL/licence/date review, repository production-mock scan, no secret in Git, source matrix review.

### M1 — Data infrastructure

**Tasks:** Define `DATA_MODE`; provider registry and adapter interface; provenance/freshness schema; separate production/test DB; reversible migrations and backups; fail-closed auth; event dedupe and audit.

**Dependency:** live adapter awaits M0 contract; schema can be tested using illustrative synthetic fixtures.

**Acceptance:** test DB accepts fixtures; production starts empty without provider; no app service imports test fixtures; provenance required.

**Tests:** import boundary, absent secret denial, duplicate/replay/malformed inputs, migration/rollback/restore on copy, DB separation, empty production response.

### M2 — Live vehicle tracking

**Tasks:** Authorized GPS/VTS connector; identifier mapping; accuracy/time checks; history; stale/offline detection; SSE/WebSocket or measured polling; remove ticker from production.

**Dependency:** provider spec/sandbox and M1.

**Acceptance:** only genuine provider records show on map with timestamps/source/quality; disconnect becomes unavailable; no simulated coordinates.

**Tests:** provider contract/signature, mapping, duplicate/out-of-order, poor accuracy, stale/offline, outage/reconnect, concurrency, frontend freshness.

### M3 — Real transport intelligence

**Tasks:** Verified route/stop/calendar/trip/shape import; schedule-based itinerary and transfers; scheduled versus predicted separation; ETA only from verified matched AVL/trip and evaluated method; OSM walk leg with attribution.

**Dependency:** licensed valid schedule; AVL for live ETA.

**Acceptance:** itinerary inputs traceable and reproducible; missing fare/arrival/time remains unavailable/unknown.

**Tests:** feed expiration and validation, service-day/overnight, route matching, no service/missing values, GPS-trip mismatch, provenance/freshness.

### M4 — Operational optimization

**Tasks:** Agree objective and constraints with operator; ingest true vehicle availability/capacity/schedule/demand; evaluate OR-Tools only then; remove emissions claim until inputs/baseline accepted; no automatic dispatch.

**Dependency:** verified operational inputs and approved constraints.

**Acceptance:** feasible, provenance-linked advisory plan or explicit insufficient/infeasible result; never missing/duplicate/maintenance/unavailable vehicle.

**Tests:** no/insufficient fleet, availability, capacity, service windows, duplicate assignment, reproducible objective, no-data state, emissions evidence.

### M5 — Live frontend integration

**Tasks:** Central API client, freshness/source/time display, nullable/unknown states, remove production fallback/sample numbers and simulation controls; accessibility/responsive review.

**Dependency:** M1 response contract and M2/M3 APIs.

**Acceptance:** no synthetic operational information shown in production; zero differs from unavailable; metrics are traceable.

**Tests:** component states for all freshness values/nulls; Playwright dashboard/passenger flows, API outage, console, keyboard and mobile.

### M6 — End-to-end validation

**Tasks:** Provider sandbox tests and authorized shadow run; measure latency, coverage, freshness, mapping failure, GPS quality and prediction error only with ground truth; document monitoring, backup, retention, incident response and deployment security.

**Dependency:** M0–M5 plus signed authorization.

**Acceptance:** critical integration tests pass; operator reviews shadow report; security/privacy go/no-go; no vehicle control.

**Tests:** provider conformance, outages/stale/invalid GPS, concurrency/load, restart/backup restore, end-to-end provenance audit.

## 10. External permissions and blockers

1. Written read-only AVL/VTS authorization from the responsible LCTSL/DUT/ICCC owner.
2. Exact API/webhook documentation, sandbox, auth/signature scheme, cadence, timestamp/accuracy semantics, IDs, coverage and limits.
3. Vehicle/route/trip master and permission for historical GPS access/retention.
4. Separate privacy/authority approval for aggregate occupancy/boarding/alighting data; no passenger PII.
5. GTFS source licence, provenance, current service period and refresh method.
6. Traffic provider coverage/terms/price only if required; paid source needs explicit approval.
7. Hosting/deployment boundary and secret-management decision before network exposure.

Until resolved: live positions/ETA are unavailable; occupancy and demand are unknown; unsupported fares/journeys are suppressed; optimizer returns insufficient data; emissions savings are not shown; public access to live-provider actions stays disabled.

## 11. Risks

- Government tracking infrastructure exists but access may be restricted to staff/contractors. Public app availability is not API entitlement.
- Old proposals and case studies may not reflect the current integrator or operating state.
- Community GTFS can be reconstructed/stale and is not official/live by implication.
- Ticket sales do not equal occupancy; transfer/pass/cash use changes counts.
- GPS clock, accuracy, mapping, network and coverage gaps undermine live claims.
- PostgreSQL/PostGIS, Redis/Celery, WebSockets all increase operational burden; add only when justified.
- GPS is sensitive location data and needs a purpose, authority, minimization and retention plan.

## 12. Exact first implementation task without provider authorization

Implement a **production-mode data isolation and fail-closed contract**: explicit runtime mode; empty production DB returns `UNAVAILABLE`/`UNKNOWN`; production cannot seed demo fleet/route/demand, import fixture modules, select mock connector, call simulator or seed observations; add tests proving no fixture data appears in live APIs. Preserve existing demo data and tests in their own environment, with a backup/migration plan before changing how the local SQLite DB starts.

This blueprint assignment itself did not implement that task; it is the first safe code milestone after this read-only plan.

## Sources reviewed

- [LCTSL CityBus](https://citybus.upgov.net/) and [published timetable](https://citybus.upgov.net/time-table).
- [UP Transport VLT & EAS](https://vlts.up.gov.in/home) and [mobile app information](https://vlts.up.gov.in/mobile-app).
- [Lucknow Smart City](https://www.lucknowsmartcity.com/), [ICCC](https://lucknowsmartcity.com/static_content/ICCCPage.jsp), and [NIUA ICCC mobility case study](https://iccc.niua.org/icc/city-details/28c8edde3d61a0411511d3b1866f0636).
- [eCityBus privacy policy](https://utdecitybusapi.ayushicomputers.in/Policy/PrivacyPolicy) and [app listing](https://play.google.com/store/apps/details?id=com.up.eCitybus).
- [Lucknow Smart City pan-city plan](https://www.lucknowsmartcity.com/static_content/Lucknow_Pan%20City%20Development.jsp).
- [India_GTFS catalog](https://github.com/reclaimchennai/India_GTFS) and [catalog API docs](https://api.reclaim.city/docs/).
- [OpenStreetMap](https://www.openstreetmap.org/) and [INRIX API docs](https://docs.inrix.com/) (example of a credentialed commercial traffic API; not a recommendation).

Provider availability, coverage, licence and terms can change; verify with the data owner before implementation or operational claims.
