# Rathniti AI &mdash; Pre-Partnership Security Checklist

## 1. Authentication & Authorization Controls

- [x] **No Hardcoded Secrets:** Zero credentials, API keys, private tokens, or webhook secrets exist in Git source control.
- [x] **Environment Variable Ingestion:** All sensitive keys (`ADMIN_API_KEY`, `CHALO_API_KEY`, `CHALO_CLIENT_SECRET`, `CHALO_WEBHOOK_SECRET`) load exclusively via environment variables.
- [x] **Safe Default State:** System starts in `AUTH_REQUIRED` mode. Live data collection is locked until explicit authorized configuration.
- [x] **Admin Route Gating:** Administrative configuration (`POST /api/chalo/credentials`) requires valid `X-Admin-Key` header when `ADMIN_API_KEY` is set.
- [x] **Secret Redaction:** API responses never reflect `client_secret` or raw authorization bearer tokens.

---

## 2. Telemetry & Webhook Security

- [x] **HMAC-SHA256 Webhook Verification:** When `CHALO_WEBHOOK_SECRET` is set, incoming payloads must pass cryptographic hash verification (`X-Chalo-Signature: sha256=...`).
- [x] **Sliding-Window Rate Limiting:** All ingestion endpoints enforce a sliding-window rate limit (120 requests/minute per vehicle stream) to mitigate denial-of-service attempts.
- [x] **Strict Geofence Bounding:** Coordinates are mathematically validated within the Lucknow municipal transit rectangle (`26.60°N - 27.20°N`, `80.70°E - 81.30°E`). Out-of-bounds telemetry is rejected with `422 Unprocessable Entity`.
- [x] **Velocity Sanitization:** Speeds exceeding 110 km/h are rejected to prevent sensor glitch spoofing.
- [x] **Authorized Asset Mapping Enforcement:** Unmapped vehicles attempting `AUTHORIZED_LIVE` ingestion are rejected with `403 Forbidden`.

---

## 3. Data Privacy & Compliance (DPDP Act 2023)

- [x] **Zero Commuter PII:** No passenger names, mobile numbers, Aadhaar numbers, IP addresses, or payment tokens are recorded anywhere in the schema.
- [x] **Aggregated Boarding Tallies:** Passenger demand is recorded strictly as anonymous count tallies per stop and time window.
- [x] **Synthetic Registration Labeling:** Demonstration vehicles and placeholder registration numbers (`UP-32-LN-1001` to `1005`) are classified as `DEMONSTRATION_DATA` to prevent misleading representation.

---

## 4. Network & Transport Security

- [x] **CORS Origin Restraints:** Cross-Origin Resource Sharing is restricted to configured origins via `CORS_ORIGINS`. Wildcard `*` origins with credentials are prohibited.
- [x] **TLS 1.3 Transport:** Production deployments terminate TLS at reverse proxy (Caddy / Nginx) using modern cipher suites.
- [x] **HTTP Method Gating:** Only explicit methods (`GET`, `POST`, `PUT`, `OPTIONS`) are permitted on public routes.
