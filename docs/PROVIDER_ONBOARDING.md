# Provider onboarding and trust lifecycle

Rathniti has no built-in government provider and ships with an empty provider registry outside automated tests. Public provider discovery or registration is not authorization to ingest operational records.

## Onboarding checklist

1. Obtain written, read-only authorization from the system/data owner and confirm the permitted data types, geographic scope, retention, cadence, and provider terms.
2. Obtain the provider's documented API/webhook contract, stable provider ID, stable event ID, timestamp semantics, and authentication method. Do not infer undocumented endpoints.
3. Add a non-secret provider entry to `RATHNITI_PROVIDERS`. State must be `PENDING_AUTHORIZATION` until written approval has been reviewed. Only an approved entry may transition to `AUTHORIZED`.
4. Put the credential in the server process environment named by `credential_env`. Never put a credential in the provider JSON, `.env.example`, a frontend variable, source control, or an API response.
5. Use `SIGNED_WEBHOOK` for HMAC-SHA256 over the exact raw request body, `API_KEY` for a provider-issued key over TLS, or `MTLS` only when a trusted reverse proxy terminates and validates the client certificate and forwards authenticated peer information.
6. Test against the isolated testing environment first. Test providers and their secrets exist only in `backend/tests/conftest.py`.

Provider configuration example (identifiers and coverage must come from an approved contract; this is a shape example, not an active provider):

```json
[
  {
    "provider_id": "owner-issued-id",
    "provider_name": "Owner supplied name",
    "provider_type": "AVL",
    "supported_data_types": ["gps"],
    "geographic_coverage": {"min_lat": 26.6, "max_lat": 27.2, "min_lon": 80.7, "max_lon": 81.3},
    "authentication_method": "SIGNED_WEBHOOK",
    "state": "PENDING_AUTHORIZATION",
    "credential_env": "RATHNITI_OWNER_WEBHOOK_SECRET",
    "credential_expires_at": "owner-supplied ISO 8601 expiry"
  }
]
```

The registry response at `GET /api/providers` omits credentials and environment variable names. Supported states are `REGISTERED`, `PENDING_AUTHORIZATION`, `AUTHORIZED`, `SUSPENDED`, `DISABLED`, and `REVOKED`; only `AUTHORIZED` can ingest. An administrator can suspend or revoke a known provider through `PUT /api/admin/providers/{provider_id}/state?state=SUSPENDED` (or `state=REVOKED`) with `X-Provider-Admin-Key`. Configure `RATHNITI_PROVIDER_ADMIN_KEY` before enabling that control. State changes are written to the separate provider state SQLite file and survive application restarts; the application database schema is not altered.

## Credential rotation and expiry

Issue a replacement credential through the provider's authorized process. Update the secret environment variable using the host's secret-management facility, restart/reload the backend, and verify a signed test request before retiring the old credential. Set `credential_expires_at` from the provider-issued expiry; missing or malformed credentials and expired credentials fail closed. Avoid logging request headers or raw webhook bodies.

## Suspension, revocation, and incidents

Use `SUSPENDED` for a temporary trust, quality, or security concern; use `REVOKED` when authorization is withdrawn or compromise is suspected; use `DISABLED` for planned shutdown. Any non-`AUTHORIZED` state immediately rejects new submissions. On suspected compromise, suspend/revoke, rotate credentials with the source owner, preserve provider health/error timestamps and relevant external evidence, assess accepted event IDs and affected downstream outputs, and reauthorize only after the owner confirms remediation.

The replay ledger stores only provider ID, event ID, and claim/acceptance time in `backend/provider-state-<environment>.sqlite` (overridable with `RATHNITI_PROVIDER_STATE_DB`). Claims older than 15 minutes are recoverable after a process crash; the unique key in operational GPS history remains authoritative. The ledger is separate from operational SQLite and does not alter its schema. Back it up and restrict file access as part of deployment operations. `health_status` reports the latest ingestion/authentication outcome; it is not a continuous connection heartbeat. Provider lifecycle and this registry do not assert any real provider is connected.

For mTLS, Rathniti accepts certificate identity only from the ASGI server's TLS connection extension. Arbitrary `X-Client-Cert` or forwarded certificate headers are ignored. A deployment must terminate TLS at a trusted server/proxy that validates the complete client chain against the configured CA, checks validity/revocation and intended client identity, strips client-supplied forwarding headers, and injects trusted certificate information into the ASGI scope over a protected proxy-to-app connection. The current local environment has no such deployed TLS terminator; mTLS is an extension point and is **not production-validated or production-ready**.
