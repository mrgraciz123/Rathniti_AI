# Rathniti AI — Real Passenger Observation Collection Protocol (v1.0.0)

## 1. Privacy & Ethics Safeguards (Mandatory)
- **Aggregate counts only**: Record headcounts, never individuals.
- **Strictly forbidden**: Passenger names, phone numbers, emails, ticket/pass IDs, photographs, or video recordings.
- **Pseudonymous observers**: Use assigned codes (`OBS-001`, `OBS-LKO-A`, etc.); never store observer PII inside observation CSVs.

## 2. Interval & Boundary Rules
- Use **15-minute fixed intervals** in **`Asia/Kolkata` (`+05:30`)** timezone (e.g., `2026-12-01T08:00:00+05:30` to `2026-12-01T08:15:00+05:30`).
- Boundaries are **start-inclusive, end-exclusive** `[interval_start, interval_end)` so consecutive intervals (`08:00–08:15`, `08:15–08:30`) never overlap or double-count.

## 3. Distinguishing Arrivals, Boardings, Walk-offs, and Occupancy
1. At `interval_start`, count `queue_start` (people already waiting).
2. During `[interval_start, interval_end)`, tally:
   - `passenger_arrivals`: each person entering the waiting area.
   - `boardings_total`: each person boarding a bus.
   - `passenger_departures_from_queue`: each person leaving the waiting area *without* boarding (walk-offs).
3. At `interval_end`, verify `queue_end == queue_start + passenger_arrivals - boardings_total - passenger_departures_from_queue`.
4. For each bus stopping (`vehicle_stop_events`), record `boardings`, `alightings`, and `onboard_load_before` / `onboard_load_after` **only if reliably observable**. Leave unknown occupancy, `trip_id`, or `vehicle_id` blank (`null`) — **never enter `0` for an unknown value**.

## 4. Provenance Review Workflow
1. New submissions enter with `observation_status = SUBMITTED` and `provenance = UNVERIFIED`.
2. Automated validator (`observation_schema.py`) checks timestamps, 15-min duration, queue conservation, load conservation, and zero PII columns.
3. Only after human QA sign-off is `observation_status` set to `ACCEPTED` and `provenance` promoted to `MANUAL_VERIFIED`.
