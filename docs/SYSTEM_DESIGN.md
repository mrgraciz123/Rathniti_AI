# Rathniti AI — System Design
**Version:** 0.1 concept  
**Status:** Proposed architecture; not a production design  
**Initial deployment:** Local Windows laptop  
**Budget:** ₹0  
**Initial data:** Simulated

## 1. Product definition

Rathniti AI is the software platform for fleet visibility and decision support. SafeComm is the future onboard device or phone-based client that sends trip telemetry. The first release is a fleet-management demo, not a live public-transport system.

## 2. MVP goals

1. Show a fleet overview dashboard.
2. Show five simulated vehicles on a map.
3. Display route labels, last update, speed, and illustrative delay.
4. Generate transparent advisory signals for possible delays and utilization review.
5. Accept a validated telemetry message through an API.
6. Run locally with free tools and documented commands.
7. Include automated backend tests.

## 3. Explicit non-goals for MVP

- No real-time integration with transport agencies.
- No real bus dispatch or vehicle control.
- No official ticket issuance, payment collection or fare enforcement.
- No passenger identity collection.
- No camera/audio surveillance.
- No claims that simulated occupancy equals measured passenger demand.
- No cloud deployment or paid APIs.
- No machine-learning claims before data and evaluation exist.

## 4. Architecture

```mermaid
flowchart TD
    A[Demo simulator / later SafeComm phone] -->|validated telemetry JSON| B[FastAPI backend]
    B --> C[Validation and fleet service]
    C --> D[(SQLite database - next milestone)]
    C --> E[Advisory rules / metrics]
    E --> B
    B -->|REST JSON| F[React + TypeScript dashboard]
    F --> G[Leaflet map + vehicle table]
    H[Authorized operator review] --> I[Future optimization workflow]
    I --> E
```

The first milestone may use in-memory sample data; SQLite is added only when that foundation passes tests.

## 5. Technology choices

| Layer | Choice | Reason |
|---|---|---|
| UI | React + TypeScript + Vite | Common frontend stack, local dev server |
| Map | Leaflet / React-Leaflet | Simple map markers and route display |
| API | Python + FastAPI | Easy-to-test Python API |
| First database | SQLite | No server or hosting cost |
| Backend tests | Pytest + FastAPI TestClient | Test routes and input validation |
| Future optimization | OR-Tools | Model constraints once requirements are known |
| Hardware first step | Phone GPS or simulated device client | No purchase needed |

## 6. Main data objects

### Vehicle
- `vehicle_id`: stable identifier such as `RTH-101`
- `route_id`: demo route identifier
- `status`: operational state (initially simulated)
- `capacity`: optional known vehicle capacity
- `data_source`: `SIMULATED` or an explicitly authorized source

### TelemetryEvent
- `event_id`: unique ID for duplicate protection
- `vehicle_id`
- `latitude`, `longitude`
- `speed_kmph`
- `recorded_at`: timestamp with timezone
- `received_at`: server receipt timestamp
- `source`
- `validation_status`

### Route and Stop
- `route_id`, route name, ordered stop IDs, geometry if available
- Stop ID, name, latitude, longitude
- Source/licence and last verification date for imported data

### Recommendation
- `recommendation_id`
- type and severity
- supporting evidence
- explanation
- created time
- status: pending/reviewed/dismissed
- never auto-dispatch

## 7. API contract (initial)

- `GET /health`: app health and data mode.
- `GET /vehicles`: fleet list with data-source labels.
- `GET /recommendations`: advisory signals with explanations.
- `POST /telemetry`: validate telemetry for a known demo vehicle.
- `POST /simulate/tick`: advance the simulator only.
- `POST /optimization/preview`: return a non-binding illustrative result in a later milestone.

All endpoints are local development endpoints. Before network exposure, add authentication, authorization, rate limiting, audit logs and secure transport.

## 8. Data flow

1. Simulator or device sends a telemetry event.
2. API validates vehicle ID, coordinates, speed, and timestamp.
3. Service rejects malformed or unknown-vehicle events.
4. Later persistence layer stores event using unique ID and prevents duplicates.
5. Dashboard requests fleet and recommendation data.
6. Rules calculate advisory signals from explicitly labelled sample fields.
7. Human operator reviews any recommendation; no automatic dispatch occurs.

## 9. Security and privacy

- Keep the API bound to localhost during development.
- Do not commit `.env`, secrets, credentials or personal data.
- Use synthetic IDs and sample coordinates.
- Add authentication and role-based authorization before multi-user or real-device use.
- Add encryption, device identity, replay protection, audit logs and retention rules before any field pilot.
- SOS in this prototype is only a UI/test event and does not contact emergency services.

## 10. Failure handling

- API unavailable: dashboard shows an error rather than silently showing stale data.
- Invalid telemetry: return a validation error.
- Unknown vehicle: reject the event.
- Old/out-of-order telemetry: future milestone should detect and label it.
- Network unavailable: future device client queues events locally and syncs safely later.
- Missing/uncertain occupancy: do not infer demand from ticket counts alone.

## 11. Success metrics

MVP technical acceptance:
- App starts from documented local commands.
- Health endpoint responds.
- Dashboard displays sample vehicles and source labels.
- Telemetry endpoint validates data.
- Tests pass.
- No live-system claims or unauthorized external connections.

Pilot metrics later:
- ETA error against observed arrivals.
- Schedule adherence.
- Service coverage and vehicle utilization.
- Ticket workflow time and reconciliation accuracy, if approved.
- Device uptime and telemetry delivery rate.
- Cost per vehicle/trip and operator feedback.

## 12. Architecture decisions

1. Local-first to keep cost at ₹0.
2. Simulated data until permissions and reliable sources exist.
3. Transparent rules before ML.
4. Human approval before any operational change.
5. Phone/simulator before custom hardware.
6. Keep SafeComm and Rathniti separate by a documented API contract.
