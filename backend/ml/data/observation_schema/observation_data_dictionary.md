# Rathniti AI — Real Passenger Observation Data Dictionary (v1.0.0)

## 1. Provenance vs Observation Status Separation
- **`provenance`** (data trust level):
  - `UNVERIFIED`: Newly submitted observations awaiting quality review.
  - `MANUAL_VERIFIED`: Observations accepted after documented quality checks.
  - `SIMULATED`: Automated test fixtures only (never exported as real observations).
- **`observation_status`** (workflow state, kept strictly separate from `provenance`):
  - `DRAFT`, `SUBMITTED`, `UNDER_REVIEW`, `ACCEPTED`, `REJECTED`.

## 2. Entity 1: `observation_sessions`
| Field | Type | Nullable | Rules / Description |
|---|---|---|---|
| `session_id` | string | No | Unique session identifier |
| `observation_date` | string (YYYY-MM-DD) | No | Local service date (`Asia/Kolkata`) |
| `session_start` | ISO-8601 (`+05:30`) | No | Timezone-aware session start |
| `session_end` | ISO-8601 (`+05:30`) | No | Must be `> session_start` |
| `observer_code` | string | No | Pseudonymous ID matching `^OBS-[A-Z0-9_-]{3,24}$` |
| `collection_method` | enum | No | `MANUAL_TALLY`, `MANUAL_DIGITAL_SHEET`, `AUDIT_TEST_FIXTURE` |
| `protocol_version` | string | No | Protocol version (e.g. `1.0.0`) |
| `observation_status` | enum | No | Workflow status (`DRAFT`..`REJECTED`) |
| `provenance` | enum | No | `UNVERIFIED`, `MANUAL_VERIFIED`, or `SIMULATED` |

## 3. Entity 2: `stop_interval_observations`
| Field | Type | Nullable | Rules / Description |
|---|---|---|---|
| `observation_id` | string | No | Unique interval observation ID |
| `session_id` | string | No | Must reference `observation_sessions.session_id` |
| `source_namespace` | enum | No | `OFFICIAL_STATIC`, `COMMUNITY_GTFS_UNVERIFIED`, `CANONICAL_PENDING` |
| `source_stop_id` | string | No | Original source-specific stop ID (never auto-merged) |
| `interval_start` | ISO-8601 (`+05:30`) | No | Start-inclusive `[interval_start, interval_end)` |
| `interval_end` | ISO-8601 (`+05:30`) | No | End-exclusive; `interval_end - interval_start == 15 min`; no overlaps per `(session_id, source_stop_id)` |
| `queue_start` | int >= 0 | No | Waiting passengers at `interval_start` |
| `passenger_arrivals` | int >= 0 | No | New passengers arriving at the stop waiting area during the 15-min window |
| `boardings_total` | int >= 0 | No | Passengers boarding **from the monitored queue** during the 15-min window (`B` in `Q_end = Q_start + A - B - D`). Total vehicle boardings (including non-queue/other-door boardings) are recorded separately in `vehicle_stop_events.boardings`. |
| `passenger_departures_from_queue` | int >= 0 | No | Passengers leaving the queue without boarding (walk-offs / mode switch) |
| `queue_end` | int >= 0 | No | Must equal `queue_start + passenger_arrivals - boardings_total - passenger_departures_from_queue` |
| `measurement_method` | string | No | Tally/counting method |
| `provenance` | enum | No | `UNVERIFIED`, `MANUAL_VERIFIED`, or `SIMULATED` |

## 4. Entity 3: `vehicle_stop_events`
| Field | Type | Nullable | Rules / Description |
|---|---|---|---|
| `event_id` | string | No | Unique bus stop-event ID |
| `session_id` | string | No | Must reference `observation_sessions.session_id` |
| `source_namespace` | enum | No | `OFFICIAL_STATIC`, `COMMUNITY_GTFS_UNVERIFIED`, `CANONICAL_PENDING` |
| `source_stop_id` | string | No | Original source-specific stop ID |
| `source_route_id` | string | No | Original source-specific route ID (never auto-merged) |
| `raw_direction_id` | string | Yes | Raw direction identifier if observed |
| `trip_id` | string | Yes | Nullable; do not fabricate if unknown |
| `vehicle_id` | string | Yes | Nullable; do not fabricate if unknown |
| `arrival_timestamp` | ISO-8601 (`+05:30`) | No | Timezone-aware arrival time |
| `departure_timestamp` | ISO-8601 (`+05:30`) | No | Must be `>= arrival_timestamp` |
| `boardings` | int >= 0 | No | Passengers boarding this bus |
| `alightings` | int >= 0 | No | Passengers alighting from this bus |
| `onboard_load_before` | int >= 0 | Yes | Nullable; NEVER replace unknown with `0` |
| `onboard_load_after` | int >= 0 | Yes | Nullable; when both `before` and `after` are present, `after == before - alightings + boardings` |
| `measurement_method` | string | No | Observation method |
| `provenance` | enum | No | `UNVERIFIED`, `MANUAL_VERIFIED`, or `SIMULATED` |

## 5. ML Compatibility & Target Replacement Notes
- **Queue Arrivals (`stop_interval_observations.passenger_arrivals`)** directly matches the semantic definition of Rathniti's existing 15-minute demand target (`target_arrivals_15m`, `target_arrivals_30m`, `target_arrivals_60m`), representing new stop arrivals in a single future 15-minute interval.
- **Actual Boardings (`boardings` / `boardings_total`)** measure served demand (capped by bus capacity/frequency), NOT unserved queue arrivals.
- **Alightings (`alightings`)** measure exiting passengers and cannot proxy stop arrivals.
- **Occupancy (`onboard_load_before` / `onboard_load_after`)** measures in-vehicle crowding and informs remaining boarding capacity.
- Existing v1/v2 Random Forest models remain `SIMULATED` until a separate real-data model is trained and evaluated on held-out `MANUAL_VERIFIED` observations.
