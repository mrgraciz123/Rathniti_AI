# Rathniti AI &mdash; API Specification & Endpoint Documentation

**Service:** Rathniti AI Urban Public Transport Platform  
**Target Pilot:** LCTSL Route 101, Lucknow, Uttar Pradesh  
**Protocol:** REST over HTTPS / JSON  
**Base Path:** `/api` (with root alias compatibility)

---

## 1. Authentication & Security Architecture

1. **Administrative Endpoints:**
   - Protected via header `X-Admin-Key: <ADMIN_API_KEY>`.
   - Used for configuring enterprise partner credentials and database mappings.
2. **Partner Webhook Ingestion (`POST /api/chalo/telemetry`):**
   - Protected via HMAC-SHA256 signature verification in header `X-Chalo-Signature: sha256=<hex_digest>`.
   - Rate limited to 120 packets per minute per vehicle stream.
3. **Public Passenger & Operator Queries:**
   - Read-only endpoints for timetables, ETA calculations, routes, and vehicle positions.

---

## 2. Telemetry & Ingestion Endpoints

### `POST /api/gps/telemetry`
Ingests a single AVL/GPS observation.
- **Request Headers:** `Content-Type: application/json`
- **Request Body:**
```json
{
  "vehicle_id": "UP-32-LCT-101",
  "route_id": "LCTSL-101",
  "latitude": 26.8530,
  "longitude": 80.9450,
  "speed_kmph": 24.5,
  "timestamp": "2026-11-19T08:15:30Z",
  "source_type": "AUTHORIZED_LIVE",
  "source_name": "CHALO_AUTHORIZED_AVL",
  "driver_consent_verified": true,
  "device_id": "CHALO-OBU-901"
}
```
- **Validation Rules:**
  - Coordinates bounded within Lucknow metropolitan area (`26.60°N - 27.20°N`, `80.70°E - 81.30°E`).
  - Speed &le; 110 km/h.
  - Timestamp cannot be > 5 minutes in future.
  - If `source_type == "AUTHORIZED_LIVE"`, vehicle must exist in `chalo_vehicle_mappings` registry.
- **Response `200 OK`:**
```json
{
  "status": "ACCEPTED",
  "vehicle_id": "UP-32-LCT-101",
  "route_id": "LCTSL-101",
  "mapped_stop_id": "LCTSL-101-4",
  "is_stale": false,
  "data_quality": "VERIFIED",
  "source_type": "AUTHORIZED_LIVE",
  "message": "Telemetry ingested successfully."
}
```

### `POST /api/chalo/telemetry`
Ingestion endpoint for Chalo AVL webhook payloads.
- **Request Headers:**
  - `Content-Type: application/json`
  - `X-Chalo-Signature: sha256=<hmac_sha256_hex>` (when `CHALO_WEBHOOK_SECRET` is configured)
- **Request Body:**
```json
{
  "vehicle_id": "CHALO-UP32-101",
  "route_code": "101",
  "latitude": 26.8530,
  "longitude": 80.9450,
  "speed_kmph": 22.0,
  "heading": 85.0,
  "timestamp": "2026-11-19T08:15:30Z",
  "trip_id": "TRIP-101-UP-0815"
}
```
- **Response `200 OK`:** Returns standardized `GPSLocationResponse`.

### `GET /api/gps/vehicles/{vehicle_id}/history`
Retrieves chronological GPS breadcrumb history for spatial auditing.
- **Query Params:** `limit` (default: 30)
- **Response `200 OK`:**
```json
{
  "vehicle_id": "UP-32-LCT-101",
  "count": 30,
  "history": [
    {
      "vehicle_id": "UP-32-LCT-101",
      "latitude": 26.8530,
      "longitude": 80.9450,
      "speed_kmph": 24.5,
      "recorded_at": "2026-11-19T08:15:30Z",
      "source_type": "AUTHORIZED_LIVE",
      "source_name": "CHALO_AUTHORIZED_AVL"
    }
  ]
}
```

---

## 3. Route & Timetable Endpoints

### `GET /api/routes/101/timetable`
Retrieves official static schedule for Route 101.
- **Response `200 OK`:**
```json
{
  "route_id": "LCTSL-101",
  "route_name": "LCTSL Route 101: Charbagh to Dayal Institute / BBD",
  "operating_hours": "06:15 - 20:00",
  "frequency_min": 9,
  "depot": "Gomti Nagar Depot",
  "source_type": "OFFICIAL_STATIC",
  "source_name": "LCTSL_CITYBUS_PORTAL",
  "is_simulated": false,
  "entries": [
    {
      "departure_time": "06:15",
      "direction": "UP",
      "origin": "Charbagh Bus Station",
      "destination": "Dayal Institute / BBD",
      "frequency_min": 9
    }
  ]
}
```

---

## 4. ETA & Accuracy Verification Endpoints

### `GET /api/eta/{route_id}/{stop_id}`
Computes dual-mode ETA prediction.
- **Response `200 OK`:**
```json
{
  "route_id": "LCTSL-101",
  "stop_id": "LCTSL-101-4",
  "stop_name": "Hazratganj Chauraha",
  "vehicle_id": "UP-32-LCT-101",
  "eta_minutes": 6,
  "eta_display": "6 min",
  "confidence_score": 0.92,
  "data_freshness_seconds": 14,
  "source_of_information": "Live Telemetry (CHALO_AUTHORIZED_AVL)",
  "is_live_tracking": true,
  "is_stale": false,
  "observed_at": "2026-11-19T08:15:30Z",
  "data_source": "AUTHORIZED_LIVE"
}
```

### `GET /api/eta/quality-report`
Returns empirical accuracy validation metrics (MAE, MedAE, coverage).
- **Response `200 OK`:**
```json
{
  "total_observations": 35,
  "mean_absolute_error_minutes": 1.48,
  "median_absolute_error_minutes": 1.25,
  "prediction_coverage_pct": 91.4,
  "average_telemetry_freshness_seconds": 22.4,
  "confidence_calibration": {
    "high_confidence_mae_min": 1.15,
    "fallback_schedule_mae_min": 3.42
  },
  "insufficient_data": false,
  "accuracy_status": "VALIDATED_EMPIRICAL",
  "data_source": "LCTSL_CORRIDOR_CHECKPOINTS",
  "note": "Empirical validation report based on 35 ground-truth arrival checkpoints."
}
```

---

## 5. Partner Connector & Health Endpoints

### `GET /api/chalo/health`
Returns live connection state and metrics.
- **Response `200 OK`:**
```json
{
  "provider": "OFFICIAL_API",
  "connection_state": "LIVE_ACTIVE",
  "auth_configured": true,
  "base_url": "",
  "last_sync": "2026-11-19T08:15:30Z",
  "vehicles_tracked": 5,
  "telemetry_rate_per_min": 18.0,
  "consecutive_failures": 0,
  "error_message": null,
  "pilot_route_id": "LCTSL-101",
  "source_type": "AUTHORIZED_LIVE"
}
```

### `POST /api/chalo/credentials`
Administrative endpoint to configure partner API credentials.
- **Headers:** `X-Admin-Key: <ADMIN_API_KEY>`
- **Request Body:**
```json
{
  "client_id": "LCTSL_CLIENT_01",
  "client_secret": "secure_secret_key",
  "api_key": "partner_key"
}
```
- **Response `200 OK`:** Returns `status: "success"` with masked authentication status. Never reflects client secret.
