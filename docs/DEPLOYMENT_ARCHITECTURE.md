# Rathniti AI &mdash; Deployment Architecture

## 1. System Topology Overview

```
                      +---------------------------------------+
                      |       Chalo Mobility AVL Gateway       |
                      |   (Authorized Fleet Telemetry Source) |
                      +---------------------------------------+
                                          |
                                          | HTTPS / Webhook POST
                                          | (HMAC-SHA256 Signature)
                                          v
+-----------------------------------------------------------------------------------+
| Rathniti Ingestion Boundary (Reverse Proxy: Nginx / Caddy with TLS 1.3)          |
+-----------------------------------------------------------------------------------+
                                          |
                                          | FastHTTP / Unix Socket
                                          v
+-----------------------------------------------------------------------------------+
| FastAPI Application Server (Uvicorn / Python 3.12)                                |
|                                                                                   |
|  [Security Layer]                                                                 |
|   - Rate Limiter (120 req/min per vehicle)                                        |
|   - Webhook Signature Verifier (HMAC-SHA256)                                      |
|   - Admin Auth Check (X-Admin-Key)                                                |
|                                                                                   |
|  [Ingestion & Normalization Engine]                                               |
|   - Coordinate Bounding Box Filter (Lucknow 26.60-27.20°N, 80.70-81.30°E)         |
|   - Duplicate Packet Detector                                                     |
|   - Out-of-Order Temporal Sequence Handler                                        |
|   - 120s Stale Telemetry Filter                                                   |
|                                                                                   |
|  [Service Core]                                                                   |
|   - ChaloConnector (External ID to Internal Fleet Asset Mapping)                  |
|   - RealETAEngine (Dual-mode: Live GPS vs Timetable Schedule Fallback)            |
|   - FleetOptimizer (Transparent Vehicle-to-Route Allocation)                      |
|   - ETAValidatorService (MAE, MedAE, Empirical Checkpoint Calibration)            |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
| Persistence Tier: SQLite WAL Mode (Zero-Budget, Local-First, Encrypted at Rest)   |
|                                                                                   |
|  - routes (LCTSL-101 official spec + prototype corridors)                         |
|  - stops (GIS verified coordinates)                                               |
|  - vehicles (current active states with data provenance labels)                   |
|  - chalo_vehicle_mappings (external-to-internal verified asset registry)          |
|  - vehicle_location_history (spatial breadcrumb trails)                           |
|  - eta_observations (ground-truth arrival checkpoints)                            |
+-----------------------------------------------------------------------------------+
                                          ^
                                          | JSON over HTTPS
+-----------------------------------------------------------------------------------+
| Presentation Clients (React 19 + TypeScript + Vite + OpenStreetMap)              |
|                                                                                   |
|  A. Transport Operator Console: Real-time corridor telemetry, fleet optimization  |
|  B. Commuter Web Portal: Live bus tracking, timetable schedules, journey planner  |
+-----------------------------------------------------------------------------------+
```

---

## 2. Infrastructure Specifications (Zero-Budget Local-First Pilot)

| Layer | Technology | Specification / Sizing |
| :--- | :--- | :--- |
| **OS Platform** | Linux (Ubuntu 22.04 LTS / Debian 12) or Windows 11 Pro | 2 vCPU, 4 GB RAM, 40 GB NVMe SSD |
| **Reverse Proxy** | Caddy or Nginx | TLS 1.3, Let's Encrypt automated certificates, HTTP/2 |
| **Application Runtime** | Python 3.12 + FastAPI + Uvicorn | 2 worker processes (uvicorn ASGI) |
| **Database Engine** | SQLite 3.40+ (WAL mode active) | Single-file zero-maintenance persistence with automated schema migrations |
| **Frontend Serving** | Vite static build served by Nginx / Caddy | Compressed brotli/gzip assets (`dist/`) |
| **GIS Mapping** | OpenStreetMap (OSM) tile servers via Leaflet | Zero-cost open tiles, no Google Maps / TomTom billing |

---

## 3. Process Execution & Service Management

### Systemd Service Configuration (`/etc/systemd/system/rathniti.service`)

```ini
[Unit]
Description=Rathniti AI Fleet Intelligence Platform
After=network.target

[Service]
User=rathniti
WorkingDirectory=/opt/rathniti
ExecStart=/opt/rathniti/.venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8000 --workers 2
EnvironmentFile=/opt/rathniti/.env
Restart=always
RestartSec=5
LimitNOFILE=65536

[Install]
WantedBy=multi-user.target
```
