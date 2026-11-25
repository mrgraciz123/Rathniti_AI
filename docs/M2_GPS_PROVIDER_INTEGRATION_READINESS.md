# M2.0 GPS provider integration readiness

## Status

Rathniti is **not connected to a live GPS provider**. No LCTSL/VTS provider documentation, sandbox, authorization, credentials, vehicle roster, or delivery test was supplied for this milestone. Production operational endpoints remain quarantined as `UNAVAILABLE`. Do not change that gate until the operator grants access and an implementation has passed provider conformance checks.

The repository's public-source review found no documented third-party LCTSL/VTS GPS API or permission to use one. Public tracking pages/apps are not API authorization. Do not scrape app traffic or infer private endpoints.

## Current architecture and integration boundary

1. **Transport/authentication:** `backend.provider_registry` identifies the configured provider, authenticates its credential/signature, checks authorization and event replay, then verifies geographic coverage. mTLS identity is accepted only from the trusted ASGI TLS connection extension.
2. **Provider adapter:** `backend.gps_provider_adapter` defines a provider-neutral contract. It requires an adapter to authenticate through `ProviderRegistry`, parse the provider's documented event into `NormalizedGPSEvent`, report redacted health, and resolve provider vehicle IDs through an explicit mapping. It does not implement an HTTP client, provider endpoint, credential, or integration.
3. **Canonical validation/storage:** `backend.gps_service.GPSService` validates and stores provider events with source timestamps, received and processed timestamps, accuracy, verification, freshness, and quality. The append-only GPS event table has provider-scoped event uniqueness. Invalid or unmapped records must not reach operational calculations.
4. **Application API:** `/api/gps/telemetry` is an authenticated normalized ingestion endpoint; it is not an LCTSL client. The production middleware still returns `UNAVAILABLE` for operational routes because no real adapter is connected. `/api/vehicles` currently reads the demo fleet service rather than projecting verified GPS history; the end-to-end provider-to-fleet API projection remains future implementation work.
5. **Map:** `UrbanMap` now requires explicit simulation mode to show simulated records and complete verified provenance to show provider records. It displays provider, recorded/received timestamps, freshness, and verification status; stale verified records are marked stale and unknown/unverified records are withheld. The frontend is ready to render such records when an API supplies them, but production currently does not supply them.

`backend/chalo_adapter.py` is not a live provider integration. Its mock connector is synthetic. The class called `AuthorizedChaloConnector` has a simulated authentication success path, no genuine provider network transport, and defaults missing packet route information. Do not configure or present it as an LCTSL/VTS integration. The generic authenticated ingestion route and provider adapter contract are the safe direction for an actual approved adapter.

## Adapter contract

Implement a concrete `GPSProviderAdapter` only after receiving the provider's written specification. The interface is in `backend/gps_provider_adapter.py`.

| Concern | Contract / rule |
|---|---|
| Authentication | Adapter extracts the documented credential/signature and calls the central provider registry. A source ID in a body is not authentication. mTLS identity must originate from a validated trusted TLS connection. |
| Event parsing | Preserve provider event ID and original zoned timestamp. Missing fields stay missing or reject the event; never fill timestamps, coordinates, speed, route, or IDs with defaults. |
| Vehicle identity | `VehicleIdentifierMapper` must return a provider-scoped explicit mapping. Unknown or mismatched IDs reject; no guessed ID/route. |
| Coordinates/accuracy | Validate finite geographic bounds and provider-specific Lucknow coverage. Preserve accuracy when present; reject invalid values. |
| Persistence | Pass only an authenticated, authorized, mapped and validated canonical record to ingestion. Durable uniqueness is `(provider_id, event_id)`; replays must not be accepted twice. |
| Errors | Raise a classified `ProviderAdapterError` code without raw payloads, headers, tokens, or secrets in logs/responses. Distinguish permanent validation/auth failures from retryable transport failures. |
| Timeouts/retries | Configure finite connect/read timeouts from the provider contract. Default retry count is one. Increase it only when provider event idempotency and retry/rate-limit semantics are documented. Use bounded exponential backoff and honor `Retry-After` only if specified. |
| Health | Report status and available timestamps as optional values. Health is connection/provider state, separate from per-record freshness. Do not mint health timestamps or call credentials valid merely because configured. |

The current canonical GPS model still requires route and speed values. If the provider does not supply them, the adapter must obtain an approved route mapping and an explicit schema/product decision before ingestion; do not substitute zero or infer route from an ID.

## LCTSL / VTS onboarding checklist

Obtain and review these items with LCTSL, Directorate of Urban Transport, ICCC/system owner, and the authorized VTS operator as applicable:

- Written read-only authorization, permitted purpose/users, geographic/fleet scope, redistribution rules, privacy/legal basis, retention period, and attribution requirements.
- Named accountable system owner, integrator, technical contact, escalation path, SLA/maintenance windows, and incident process.
- Current API/webhook specification and version; production and sandbox base URLs; transport protocol; payload examples/schema; maximum payload/batch size; pagination and compression rules.
- Authentication type and exact signing rules: key/certificate issuance, signature input/canonicalization, timestamp and nonce requirements, expiry, clock skew, rotation/revocation process, and IP allow-list requirements.
- Delivery mode: push webhook, polling, or both; expected cadence, retry behavior, ordering guarantees, rate limits, burst limits, `429`/`Retry-After` semantics, timeout limits, and outage recovery/backfill behavior.
- Vehicle/device registry export: stable external vehicle ID, effective dates, route/trip identifiers, depot, inactive/replacement vehicle behavior, and an owner-approved mapping into Rathniti IDs. Confirm whether route and speed are supplied per GPS event.
- GPS event fields and units: stable event ID scope, latitude/longitude datum and order, coordinate precision, speed units, horizontal accuracy definition, heading if any, provider-recorded timestamp timezone/precision, received timestamp semantics, and correction/duplicate behavior.
- Coverage and quality behavior: supported vehicles/routes/region, expected GPS interval, device offline reporting, accuracy thresholds, clock synchronization, out-of-order events, maintenance/vehicle swaps, and provider health endpoint/reporting.
- Historical access: permitted window, query limits, completeness, pagination, correction/deletion behavior, event identity parity with the live feed, and retention authorization.
- Commercial and legal terms: fees, contract, data-sharing agreement, security review, privacy impact, applicable government approvals, and whether a test/sandbox account is allowed.
- Test evidence: authenticated sandbox events, invalid signature, expired/replayed event, unknown vehicle, malformed/incomplete response, stale/future/out-of-order timestamps, provider outage/reconnect, rate limiting, and a reviewed shadow run before operational display.

Do not request or ingest passenger names, phone numbers, ticket/account data, payment data, driver personal information, or SOS information for this GPS milestone.

## Map data contract

A map vehicle record is eligible as provider GPS only when all of the following exist: finite actual coordinates, `source_type=AUTHORIZED_LIVE`, `verification_status=VERIFIED`, provider ID/name, provider event ID, parseable provider-recorded time, parseable server-received time, and freshness `LIVE`, `DELAYED`, or `STALE`. `UNKNOWN` and `UNAVAILABLE` are not markers. `STALE` is shown with a stale label, never a live label. Simulation records are visible only when the parent explicitly enables simulation and remain labeled simulated.

The present `/api/vehicles` route does not yet expose verified GPS event projections, and production middleware intentionally blocks it. This is a known integration gap; do not turn off the production gate to make the map appear populated.

## Deployment security/readiness review

- **Cross-process revocation:** current registry reloads persisted state at authentication and immediately before ingestion. The final check and GPS database commit are not protected by a cross-process transaction; a separate process can revoke between them. Do not run multiple workers when strict revocation ordering is required. Before that deployment, put provider state/replay and GPS event acceptance under shared transactional coordination, or implement an equivalent tested lock/lease protocol.
- **Trusted TLS/mTLS:** local tests show arbitrary certificate HTTP headers do not authenticate. There is no tested production TLS terminator. Production requires full client-chain/expiry/revocation/identity validation, forwarded-header stripping, a protected proxy-to-app hop, and authenticated certificate identity injected by the trusted ASGI/server integration. mTLS is not production-ready until tested on the actual deployment path.
- **Credentials:** keep provider secrets in the host secret store or protected process environment, never provider JSON, logs, API responses, or Vite variables. Rotate with overlapping validity only if the provider supports it; test the replacement in sandbox, deploy, verify successful authenticated events, then retire the prior secret. Revoke immediately on suspected exposure.
- **Backups/recovery:** back up operational GPS SQLite and provider-state/replay SQLite together, stop ingestion for cross-file snapshots, keep backups off-repository with restrictive permissions, run integrity checks, restore to a new path, and verify row counts/provenance/replay behavior. The existing helper supports each file separately; it does not automate off-device backup or a coordinated snapshot.
- **Monitoring:** alert on provider contact age, accepted/rejected counts, auth failures, duplicates, unmapped vehicles, stale GPS age, coverage, database size/free disk, backup age, integrity failures, and ingestion latency. Avoid logging raw request content or secret-bearing headers. No production monitor, SLA, backup service, or retention job is configured yet.

## External blockers and go/no-go

**Blocked on external owner input:** no current provider documentation, authorization, sandbox, credentials, vehicle mapping export, cadence/rate limits, or retention terms were available. No real provider has submitted telemetry. A production go-live requires resolving these items, implementing the actual adapter without guessing, integrating verified event projections into the fleet API, validating the TLS/deployment boundary, and passing authenticated provider conformance plus restore/outage tests.

Until then, production remains unavailable for operational GPS data. No claim of live tracking, live ETA, or LCTSL/VTS integration is made.
