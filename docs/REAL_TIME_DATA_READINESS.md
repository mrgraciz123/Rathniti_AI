# Rathniti AI — Real-Time Data Readiness Report

**Assessment date:** 23 November 2026  
**Scope:** Repository inspection and public-source feasibility review. This report does not claim any real provider integration is operating.  
**Code changes:** None. The current application remains the local simulation-first prototype described by `AGENTS.md` and `docs/SYSTEM_DESIGN.md`.

## Executive assessment

Rathniti is not currently a real-time public transport intelligence platform. It contains a useful local prototype with GPS ingestion endpoints, SQLite persistence, a GTFS importer, and OSM walking-network code, but its passenger-facing vehicle positions, demand, occupancy, journey options, several ETAs, optimization assignments, and emissions metrics are generated from fixed demo values. The Chalo “official” connector does not make a verified live provider connection in the inspected implementation.

Public-source review found a third-party India GTFS catalog that lists a Lucknow static schedule feed and no Lucknow GTFS-Realtime feed. Its own notes say the Lucknow schedule is derived from Chalo’s public scheduler. That can be assessed as a candidate for schedule-only use, subject to source/licence review and feed validation. It does not provide evidence of live Lucknow vehicle locations, occupancy, demand, or authorized access to an operator AVL API. The official CityBus portal presents route/stoppage lookup and app links, but the reviewed public page does not document a developer API or downloadable GTFS/GTFS-RT feed.

**Safe present-day live status:** With no configured and verified live provider, the app should show vehicle tracking, occupancy, demand, and live ETA as `UNAVAILABLE` or `UNKNOWN`. Static schedule information should only be shown after importing and validating an identified schedule feed, with source, licence, service dates, and freshness visible. No credential, permission, or provider endpoint is assumed in this report.

## 1. Repository and implementation overview

- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy, SQLite; code in `backend/`.
- **Frontend:** React, TypeScript, Vite; code in `frontend/src/`.
- **Transit data:** GTFS parser, validator, importer, and dataset manager in `backend/transit_data/`.
- **Walking network:** OSM import, graph routing, and footpath logic in `backend/walking/`.
- **Tests:** Pytest suites in `backend/tests/`; no frontend test suite was found.
- **Registered API routes:** 72, including framework documentation routes and API aliases.

Earlier audit verification (23 November 2026): `.venv\Scripts\python -m pytest -v backend/tests/` passed **140 tests**; `npm run build` in `frontend/` passed TypeScript and Vite compilation, with a large-main-chunk warning (872.89 kB minified); `.venv\Scripts\python -m pip check` reported no broken requirements. These checks demonstrate prototype behavior only; they do not establish external provider connectivity or correctness of operational claims.

The working tree already contained user changes before this report was added: modified `backend/main.py`, `backend/database.py`, `backend/requirements.txt`; untracked `backend/transit_data/`, `backend/walking/`, and two related test files. Those files were not changed for this report.

## 2. Mock and fixed-data inventory

Inventory is based on repository-wide text searches and inspection of relevant services/components. Values below are not exhaustive listings of every coordinate literal; they identify the operational data classes and their code locations.

| Data / behavior | Main locations | Current behavior and risk | Real source needed |
|---|---|---|---|
| Fleet identities, coordinates, speeds, capacities, and status | `backend/fleet_service.py`; `backend/database.py`; `backend/chalo_adapter.py` | Seeds five RTH demo vehicles and synthetic Lucknow positions. A sample adapter emits the same synthetic fleet. Health reports simulated mode. | Operator asset registry plus authorized AVL/device telemetry and vehicle metadata. |
| Moving vehicle locations | `backend/simulation_service.py`; `/simulation/tick` in `backend/main.py`; `frontend/src/components/UrbanMap.tsx` | Ticker advances vehicles along hardcoded route waypoints and changes speed. Map exposes auto-advance controls. | Authorized device or operator webhook/API. Without it, tracking is unavailable. |
| GPS ingestion / history | `backend/gps_service.py`; `/api/gps/telemetry`; `/api/chalo/telemetry`; `backend/database.py` | Validates and stores submitted telemetry, mapping and freshness fields exist. Endpoint capability does not make its inputs real; caller/provider authorization and actual source are still required. | Signed provider/device messages; source identity, event ID, timestamp, accuracy, and consent/authority contract. |
| Static routes, stops, timetable | `backend/database.py`; `backend/lctsl_importer.py`; `backend/demand_service.py` | Mix of fixed prototype corridors and a Route 101 record labelled official. Verify source and current service validity before treating seeded data as verified. | Authority-published, licensed GTFS/static timetable or written operator confirmation; retain source URL, licence, effective dates and import checksum. |
| Route shapes / road geometry | `backend/database.py`; `backend/walking/` | Some route locations are fixed demo stop coordinates. OSM pedestrian graph is import-driven; its existence is not a verified transit route shape. | Licensed GTFS shapes/operator route geometry; OSM-derived pedestrian edges with attribution and dataset date for walk legs. |
| Nearby bus ETA | `backend/passenger_service.py` | Straight-line distance divided by at least 15 km/h, even if a bus is stopped. Not an observed arrival and not road/path based. | Verified current location, route/direction/shape, timestamp, and optionally traffic or historically validated speed model. |
| Bus detail / next-stop ETAs | `backend/passenger_service.py` | Generates next stops from route list and ETAs from fixed `3 + 4*index` minutes. | Matched active trip updates or a documented prediction model with measured input and freshness. Otherwise unavailable. |
| Occupancy and crowd levels | `backend/passenger_service.py` (`OCCUPANCY_MAP`) | Fixed values per RTH vehicle; fallback values are also supplied. It can appear as seating/crowding information despite not being measured. | Authorized APC/ETM/ticketing aggregate feed or verified manual counts, with timestamp and methodology. Until then UNKNOWN. |
| Journey paths, transfers, times, fares, crowd labels | `backend/passenger_service.py`; `frontend/src/components/passenger/JourneyPlanner.tsx` | Adds predefined direct/interchange/feeder options with fixed stop counts, durations, fares and crowding. Unknown place text can still be mapped to a fallback display name. | Validated GTFS timetable and transfer graph, service calendar, routing engine; fare source only if officially published. Suppress unsupported options/fields. |
| Demand charts and fallback | `backend/database.py`; `backend/demand_service.py`; `frontend/src/components/DemandAnalytics.tsx` | Seeded route demand and frontend `FALLBACK_DEMAND` values make charts nonempty even without API data. | Authorized, aggregated boarding/alighting counts or survey inputs with sampling window, coverage, source and privacy controls. No fallback number. |
| Optimization assignments and wait/capacity estimates | `backend/optimizer.py`; `frontend/src/components/OptimizationPanel.tsx` | Fixed `TARGET_ASSIGNMENTS`, hardcoded explanatory claims, fixed average capacity 45, calculated projection. Assignment can include nonexistent/unavailable vehicles; app also has a state-changing apply action. | Real fleet status/capacity, route service requirements, schedule, operator constraints and demand data; validated solver model. Incomplete inputs => infeasible/insufficient-data response; no automatic dispatch. |
| Emissions savings | `backend/optimizer.py`; `frontend/src/components/DemandAnalytics.tsx` | Uses fixed 0.18 kg per estimated passenger served; UI includes a numeric fallback when result is falsey. No documented baseline or actual travel/fuel inputs. | Documented methodology plus actual vehicle distance/fuel or defensible mode-shift baseline. Otherwise report unavailable; no savings claim. |
| Alerts and commuter messages | `backend/passenger_service.py` | Inspect generated alert service before use; passenger alerts may be deterministic demo advisories rather than provider-issued notices. | Operator service-alert feed or clearly identified calculated advisory with evidence. No fabricated incident/closure announcements. |
| GTFS and walking test fixtures | `backend/tests/test_transit_data_m1_m2.py`; `backend/tests/test_walking_m3.py` | Synthetic feeds and small graphs are test fixtures; this is appropriate only while isolated to tests. | Keep fixtures under tests and ensure production-mode queries cannot return fixtures. |
| Map centering and example location | `frontend/src/components/UrbanMap.tsx`; passenger map components | Fixed Lucknow map center is a display default, not an observed vehicle measurement. Make the map’s view location clear and never treat it as feed data. | User-selected map center or configured service-area centroid, labelled as a map default. |
| Source/freshness metadata | `backend/models.py`; `backend/database.py`; map components | Some source fields, timestamps, quality flags and simulated labels exist. Some UI logic infers live status from `is_simulated`/`source_type`, with optimistic fallbacks. Metadata is not uniformly enforced or traceable to a source record. | Central source registry and consistent per-record provenance/freshness contract. Missing provenance must not default to LIVE. |
| Credentials / Chalo provider modes | `backend/chalo_adapter.py`; `backend/security.py`; `backend/main.py` | Provider mode is a local adapter abstraction; authentication can return a simulated result. Admin/webhook checks permit requests when their secret environment variables are absent. | Actual partner endpoint/spec, written authorization, secret provisioning, fail-closed enforcement, and provider integration tests. |

## 3. Data-provider feasibility

### Candidate sources found

1. **LCTSL / Lucknow CityBus portal** — [official CityBus portal](https://citybus.upgov.net/) provides route/stoppage lookup and mobile-app links. In the page reviewed for this audit, I did not find a public developer API specification, downloadable GTFS feed, real-time vehicle feed, occupancy endpoint, or access/credential instructions. This is a finding about the reviewed public page, not proof that no private partner API exists. **Status: private/authorized inquiry needed for live operational data.**
2. **Third-party India GTFS catalog** — [India_GTFS catalog](https://github.com/reclaimchennai/India_GTFS) currently lists Lucknow static bus GTFS (32 routes, 707 stops, 444 trips per its catalog) and no Lucknow live feed in its realtime list. Its own notes attribute the Lucknow feed to Chalo’s public scheduler and describe it as third-party reconstructed schedule data. [Catalog API docs](https://api.reclaim.city/docs/) describe feed metadata and available realtime endpoints. **Status: candidate for schedule-only evaluation; not an authorized LCTSL source or live Lucknow AVL.** Validate exact archive, provenance, licence, service calendar, and accuracy before use.
3. **OpenStreetMap** — suitable for sourced static pedestrian network routing, subject to ODbL attribution and extract timestamp. It does not provide live bus positions, official transit timetables, occupancy, or demand. The repository already has OSM walking import/routing code.
4. **Phone GPS / SafeComm** — technically possible as an authorized first-party device stream, but requires a device client, device identity, explicit permissions, user/operator authorization, network security, and operational deployment. No such real device feed or verified live connection was found in this repository.
5. **Other routing/traffic providers** — no configured provider or credential was found. Some providers may require paid plans or licensing, which conflicts with the project’s zero-budget instruction unless explicitly approved. No service is selected here.

### External access required

- LCTSL/operator written approval and integration specification for AVL/webhook access, vehicle ID mapping, expected rate, timestamps, coordinate accuracy, data retention, and permitted use.
- Separate approved access to APC/ETM/ticketing counts if occupancy/demand is required; do not request passenger PII.
- Written terms/licence for any schedule or routing feed, plus effective dates and redistribution/attribution conditions.
- Credentials provisioned into backend-only environment variables or a secret store after the endpoint and auth method are verified. No secret belongs in frontend code or source control.

No external credentials or authorization are present in the inspected files. Do not attempt undocumented endpoints, scrape the app, or treat the “OFFICIAL_API” selector as a working integration.

## 4. Proposed real-data architecture

```text
Authorized provider/device
        │ signed webhook or documented polling adapter
        ▼
Provider adapter ── signature/auth + schema checks + rate limit
        ▼
Ingestion service ── dedupe + timestamp/accuracy/geo validation
        ▼
Canonical record + provenance ── SQLite initially; migrations and retention
        ▼
Freshness/status evaluator ── LIVE / DELAYED / STALE / UNAVAILABLE / UNKNOWN
        ▼
API response with source, timestamps, quality, attribution, coverage, status
        ▼
Dashboard refresh/SSE ── never presents old values as current
```

### Minimum common provenance fields

- `source_id`, `source_type`, `source_name`, provider licence/attribution.
- `observed_at` (source timestamp), `received_at` (ingestion timestamp), `updated_at`.
- `data_quality`, `verification_status`, `validation_errors`, `event_id`/deduplication key.
- `coverage` or route/vehicle scope, `is_simulated`/environment marker, and freshness status/age.
- For GPS: latitude, longitude, speed if supplied, heading if supplied, horizontal accuracy if supplied, vehicle mapping, and provider/device identity.

Do not fill missing source timestamps or quality values with current time, “verified”, or LIVE. Keep ingestion clock and event clock separate. Enforce a configured freshness threshold per feed; preserve old records for audit while excluding them from live responses.

## 5. Security and privacy assessment

- **Fail-closed gap:** `backend/security.py` enforces admin key and webhook signature only if the corresponding environment variable exists. For real-data mode, missing configuration must disable the protected operation, not bypass protection.
- **Authorization surface:** review every mutating route in `backend/main.py` (including fleet update/reset, optimize/apply, provider selection, route imports, survey/observation writes, simulation tick, and walking import). Apply role-based access only after actor roles and deployment boundary are specified.
- **Webhook protection:** use HMAC or provider-supported signed requests, constant-time comparison, replay/timestamp window, event deduplication, and per-provider/device rate limiting. In-memory limits do not coordinate across workers or survive restart.
- **Secrets:** backend only, environment/local secret store, redacted logs/responses, rotation procedure. Never place partner keys in Vite variables or bundle.
- **Input and file imports:** validate payload bounds, timestamps, accuracy, mapped vehicle IDs, content size, and feed provenance. Walking import accepts a server-side path; restrict it to an approved import directory and authenticated admin in any network-exposed deployment.
- **Privacy:** occupancy and demand should be aggregate counts only. Define purpose, collection minimization, retention/deletion, operator access, and consent/authority before using device or ticketing data.
- **Operations:** keep local binding and synthetic mode until security and provider checks pass. No production deployment, vehicle dispatch, or real passenger-facing claims are supported by this audit.

## 6. Feature implementation roadmap

### P0 — Establish a safe no-live-data state

- Add explicit `DATA_MODE` (`DEMO` or `LIVE`) with LIVE refusing startup/ingestion unless a verified provider is configured. Keep test fixtures isolated under tests.
- Make protected admin and webhook paths fail closed for LIVE mode; reject simulated connector selection in LIVE mode.
- Stop frontend fallback values and default-to-live source inference. Missing feed => explicit UNAVAILABLE/UNKNOWN.
- Update all live-looking copy; show simulation controls only in isolated demo/test experience.

**Acceptance tests:** no provider configured => zero vehicles presented as live, tracking unavailable; missing signature/admin key denied; absent demand/occupancy/ETA returns null/UNKNOWN; tests prove simulation fixtures are not reachable in LIVE mode.

### P1 — Verify static route/schedule source

- Obtain operator-approved schedule or vet the third-party candidate feed’s provenance/licence/service calendar.
- Store source record, import time, source effective dates, checksum, and attribution with dataset.
- Use GTFS trip/stop-time/service-date data for schedule-based planning; do not label schedules as live arrivals.

**Acceptance tests:** GTFS validation, expired-feed warning, known stop/time lookup against source, attribution, no unsupported fare.

### P2 — Integrate authorized AVL

- Select a documented operator/device endpoint only after written approval and spec/credentials.
- Implement provider adapter, signed ingestion, dedupe, timestamp/accuracy checks, stale/offline status, mapping registry, and audit logging.
- Show real coordinates only after valid provider payloads; retain provider timestamp and quality.

**Acceptance tests:** provider sandbox/approved test vehicle payload, signature failures, replay/duplicate/out-of-order/stale/offline cases, map shows unavailable on disconnect.

### P3 — Evidence-based passenger features

- Journey planner from validated GTFS and static walking graph. No invented fare, transfers, arrival, or duration; fields are omitted/unavailable when source lacks them.
- ETA only from matched trip updates or a measured GPS prediction model. Separate scheduled time from prediction and disclose confidence/age.
- Occupancy/demand only after approved aggregate feeds/counts. Otherwise UNKNOWN.

**Acceptance tests:** known itinerary fixtures; missing fare/occupancy/ETA stays unknown; freshness and attribution rendered; no hidden fallback values.

### P4 — Optimization and emissions

- Agree on operational constraints and objective with operator; use actual vehicle availability/capacity/service demand. OR-Tools is a candidate after inputs are agreed.
- Return `INSUFFICIENT_DATA` or `INFEASIBLE` with explanation when constraints/data do not support an assignment. Keep recommendations advisory; remove automatic apply until human review and authorization exist.
- Remove emissions savings until a documented baseline and real operational inputs are approved.

**Acceptance tests:** impossible fleet, maintenance/unavailable/duplicate/missing vehicle constraints; solver objective and feasibility reproducible; emissions formula and inputs traceable.

### P5 — Live dashboard and operations

- Use polling or SSE only after an approved data feed exists; expose last provider event, ingestion time, connection state, age and freshness category.
- Add frontend integration/end-to-end tests, failure/offline states, keyboard/accessibility checks, responsive checks, and provider contract tests.
- Establish backup, retention, monitoring, incident response, dependency scanning, security review, and deployment plan before any pilot.

## 7. Test plan for actual integrations

1. **Adapter contract:** provider sandbox or authorized test endpoint; verify authentication, schema version, timestamps, coordinate accuracy, identifiers, and documented error codes.
2. **Security:** missing/invalid signature, replayed event, wrong vehicle mapping, credential rotation, rate-limit threshold, error redaction.
3. **Data integrity:** duplicate ID, out-of-order timestamps, malformed coordinate, stale/future event, provider outage, database restart, migration and retention.
4. **Freshness:** test thresholds for LIVE/DELAYED/STALE/UNAVAILABLE/UNKNOWN and verify old data cannot silently remain live.
5. **Frontend:** provider unavailable, no vehicles, stale records, missing occupancy/fare, reconnect, malformed API response, browser console, keyboard use and mobile viewport.
6. **Operational shadow run:** compare app data with operator source for an approved period; report coverage, latency, mapping failures, freshness, ETA error only when ground truth is collected, and privacy/retention outcomes. No dispatch actions.

## 8. Blocked features and decisions needed

| Feature | Blocker | Until resolved |
|---|---|---|
| Live bus location / offline state | No verified authorized Lucknow AVL endpoint, credentials, or device feed | Show UNAVAILABLE; do not use simulator data in live mode. |
| Live arrival updates | No verified GTFS-RT trip updates or AVL feed | Show verified schedule separately, if a validated schedule feed is available. |
| Passenger load / seats / crowding | No authorized APC/ETM/count source | Show UNKNOWN. |
| Measured demand analytics | No verified boarding/alighting dataset or sampling methodology | Hide numeric live-demand metric. |
| Accurate journey durations/transfers | No validated current route/schedule feed; current options fixed | Suppress unsupported journey claims; static candidate feed requires source validation. |
| Official fares | No verified fare source | Omit fare. |
| Constraint-based allocation | No agreed constraints and no trusted availability/demand inputs | Return insufficient data; no allocation recommendation. |
| Emissions savings | No accepted methodology/baseline and actual inputs | Remove savings number/claim. |
| Real provider integration | No operator authorization/spec/credentials | Do not activate OFFICIAL_API selector as an operational provider. |

## Sources reviewed

- [Lucknow CityBus / LCTSL public portal](https://citybus.upgov.net/) — public route/stoppage and app information; no developer feed specification was found on the reviewed page.
- [India_GTFS catalog](https://github.com/reclaimchennai/India_GTFS) — third-party catalog and source notes; Lucknow listed as static, with no realtime feed in its realtime table.
- [Reclaim Chennai public API documentation](https://api.reclaim.city/docs/) — catalog and GTFS/GTFS-RT API format documentation.

Provider availability and catalogue contents can change. Recheck the source, licence, and feed status before implementation or any operational claim.
