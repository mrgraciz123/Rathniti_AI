# M2.1 — Lucknow Road Network and Public Data

**Snapshot retrieved:** 23 November 2026  
**Area query:** Overpass bounding box `26.55,80.55,27.25,81.35` (south, west, north, east)  
**OSM snapshot timestamp:** `2026-11-23T16:06:57Z`  
**CRS:** WGS 84 longitude/latitude (EPSG:4326)

## OSM source and provenance

The OSM extract was retrieved from the public [Overpass API](https://overpass-api.de/api/interpreter) with a single area-bounded query for highway ways and their referenced nodes. The public-instance [usage guidance](https://wiki.openstreetmap.org/wiki/Overpass_API) describes fair use and recommends regional extracts for bulk downloads; this was one bounded, one-time local snapshot, not a recurring application query. The downloaded XML was kept outside the repository.

- Download date: 2026-11-23 (local date)
- Provider: OpenStreetMap contributors via Overpass API
- Source URL: `https://overpass-api.de/api/interpreter`
- Query: `[out:xml][timeout:180];way["highway"](26.55,80.55,27.25,81.35);(._;>;);out body;`
- Query bounds: 26.55–27.25 latitude, 80.55–81.35 longitude
- Snapshot time from OSM XML metadata: `2026-11-23T16:06:57Z`
- Download size: 41,572,247 bytes
- SHA-256: `9850D304BE8225B0D1A9BCF9D3CE752ACD9EA41D406B200886AC361CC7524529`
- License: OpenStreetMap data, ODbL 1.0; attribution is returned by the APIs and displayed on the map.
- Processing version: `rathniti-osm-importer-1.1`

Overpass returns complete ways that intersect the requested rectangle. Their endpoint nodes extend the actual imported bounds to latitude 26.481453–27.419926 and longitude 80.360337–81.445357. The importer preserves that measured coverage and does not clip nodes to the application's older metro rectangle. The coverage is therefore larger than the request rectangle and does not imply an official Lucknow boundary.

## Source inspection and imported graphs

The raw extract contains 63,808 highway ways and 363,261 nodes. It includes residential, service, tertiary, trunk, primary, secondary, motorway and pedestrian classes. Tag review found 1,570 `bridge=*` ways, 3,945 `oneway=yes` ways, 60 `oneway=no` ways, and explicit `access` restrictions including 3,165 private and 85 no-access ways. A total of 137 ways had explicit `motor_vehicle` or `motorcar` restrictions. Walking access tags included 94 `foot=yes`, 3 `foot=designated`, 1 `foot=private`, and 1 `foot=no` ways.

The existing OSM importer now supports two separately identified graph datasets. The walking graph includes pedestrian-accessible OSM ways and respects `foot`, `access`, and `oneway:foot`; ordinary vehicle one-way does not incorrectly prevent walking. The road graph filters out pedestrian-only classes, excludes explicit private/no motor access, and represents `oneway=yes`, `oneway=-1`, and roundabout directionality. Both are imported transactionally and keyed by separate dataset IDs, so the road graph cannot become the active walking graph.

Imported into the previously empty OSM tables in `backend/rathniti-production.db`:

| Dataset ID | Graph | Nodes | Directed edges |
|---|---|---:|---:|
| `OSM-LKO-WALK-20261123` | Pedestrian graph | 344,007 | 756,388 |
| `OSM-LKO-ROAD-20261123` | Motor-road graph | 342,269 | 719,290 |

Both dataset records retain provider, source URL, download date, exact OSM timestamp, coverage bounds, CRS, license, processing version and query notes. Existing route/fleet/provider records were not modified. No schema migration was performed: the graph data uses the already-created walking tables, with the additional source details stored in the existing dataset `notes` JSON field.

The imported production database is about 728 MB. It was empty of walking datasets before this additive import. The OSM XML archive itself remains in the local temporary directory and is not committed; recreate it with the documented bounded Overpass query if needed.

## Routing API and limitations

- `GET /api/road/data-status` lists imported road datasets, their metadata and attribution. Static OSM snapshots report `availability=UNKNOWN` and `freshness=UNKNOWN`; they are not described as live traffic.
- `GET /api/road/nearest-node` returns the nearest indexed OSM road node and snap distance; callers must inspect `snapped` before using it.
- `POST /api/road/route` calculates a shortest-distance path over the directed motor-road graph and returns the real OSM-derived path length and geometry. It deliberately omits travel time and live ETA.
- `POST /api/walking/route` uses the separately loaded pedestrian graph and returns pedestrian network distance and an explicitly assumption-based walk duration.
- Production isolation permits only read-only static network status/nearest-node/routing paths. The import endpoint remains administrative; fleet, demand, GPS, occupancy and dispatch APIs remain blocked without authorized providers.

One-way and explicit way-level access tags are considered. OSM turn-restriction relations were not requested in this extract and are not implemented in this graph; road routes may therefore include turns that a local turn restriction would prohibit. Complex vehicle dimensions, height/weight restrictions, time-dependent access, tolls and live closures are also not modeled. The road graph is for distance analysis and route geometry only, not navigation or dispatch.

The current nearest-node lookup scans graph nodes and can be slow at this dataset size. A spatial index is a future optimization; none was added as a new dependency. Stop-to-road lookup remains unavailable because Rathniti has no stop dataset with confirmed reuse rights.

## Weather evaluation and integration

The official [Open-Meteo forecast API](https://open-meteo.com/en/docs) was queried for Lucknow. It returned current-model values, provider time, timezone and three daily forecast rows. Open-Meteo describes current values as model data; the adapter labels them `CURRENT_MODEL_AND_FORECAST`, preserves the original provider timestamp and timezone, records server receive time separately, and never calls them station observations.

The adapter at `GET /api/weather/lucknow` is isolated and disabled by default. It works only when `RATHNITI_ENV=development` and `RATHNITI_OPEN_METEO_NONCOMMERCIAL_ENABLED=true`; production always rejects it. It caches for ten minutes, checks response completeness, and applies a separate configurable `weather_model` freshness policy. The frontend shows source attribution, timestamp, freshness, model conditions and daily forecast. The API's current-model fields are not verified station observations.

Open-Meteo's [free API terms](https://open-meteo.com/en/terms) restrict free use to non-commercial use and publish request quotas; there is no production SLA. Its published limits include 10,000 calls/day, 5,000/hour and 600/minute; this adapter caches for ten minutes per process and does not poll continuously. Do not enable this free endpoint in a commercial deployment without an appropriate license. No station-observation source was confirmed, so actual observed weather remains unavailable.

IMD's [official API reference](https://api.imd.gov.in/public/api_reference.html) documents current weather observations with station and observation timestamps. The documented endpoint returned HTTP 401 to an unauthenticated request. IMD's portal describes an API management process; no credential or IP-whitelist request was made. Therefore this source is a documented lead, not an accessible integration for Rathniti.

## Traffic assessment

No publicly documented, authorized real-time Lucknow traffic feed with validated coverage, access rights and cadence was found. Traffic remains unavailable. Road classifications and weather are never used as substitutes for congestion. The [OSRM public demo policy](https://github.com/Project-OSRM/osrm-backend/wiki/Api-usage-policy) is best-effort and does not supply traffic data; [Google Routes billing](https://developers.google.com/maps/documentation/routes/usage-and-billing) applies to traffic-aware routing. No traffic provider or private endpoint was added.

## Validation record

Production-mode API calls against the imported databases produced these network paths (input coordinates are WGS84; distances are from the imported network, not straight-line estimates):

| Network | Origin → destination | Result |
|---|---|---|
| Road | `(26.8310, 80.9215)` → `(26.8500, 80.9470)` | Found; 3,722.15 m; 103 road segments |
| Road | `(26.8310, 80.9215)` → `(26.8520, 81.0000)` | Found; 9,833.39 m; 251 road segments |
| Walking | `(26.8310, 80.9215)` → `(26.8500, 80.9470)` | Found; 3,707.48 m; 101 pedestrian segments |

The road graph contains 77 weakly connected components; its largest has 341,530 nodes. A route between source nodes in separate components returned `found=false` and no route distance. A point outside the extract was 86,972.65 m from the nearest graph node with a 50 m snap limit and was rejected with `found=false`. Invalid latitude was rejected by the API with HTTP 422. An actual `oneway=yes` tertiary way was stored only in its permitted direction. Synthetic tests separately check reverse one-way and private-road exclusion.

The road API has no travel-time or live-traffic field. Open-Meteo was called successfully on 2026-11-23; its provider timestamp and the server receive timestamp were both retained. Current values are labeled model output, not station observations. IMD's official API documentation lists a current observation endpoint, but a direct unauthenticated request returned HTTP 401; no credentials or IP-whitelisting workaround was used. Thus actual station observations remain unavailable.

Automated verification:

- `.venv\Scripts\pytest -q backend/tests` — 204 passed, 1 dependency deprecation warning.
- `npm test` — 7 passed.
- `npm run build` — passed; Vite reports the existing >500 kB bundle warning.
- `npm run lint` — completed with 2 React state-in-effect warnings in `LiveBusTracking.tsx` and `App.tsx`.
- `git diff --check` — passed.

Synthetic networks and weather payloads are used only inside automated tests. Actual road/walking paths and the Open-Meteo response were separately checked against external public data.

