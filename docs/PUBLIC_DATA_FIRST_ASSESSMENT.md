# Rathniti AI — Public Data First Assessment

**Assessment date:** 23 November 2026  
**Geography:** Lucknow, Uttar Pradesh  
**Scope:** Public source discovery, source validation and implementation status. A public page is not treated as permission to scrape or reuse its data.

## Executive result

Rathniti has code for importing static GTFS and OSM pedestrian data. It has no authorized live bus GPS feed and no traffic feed. The available community Lucknow GTFS file was downloaded and checked in a temporary location, but it was **not imported into the application database**: its feed metadata does not state a license, and the source identifies the schedules as reconstructed from Chalo's public scheduler. The file is not an official LCTSL feed.

To avoid presenting invented trips as transport information, the journey-plan endpoint now returns an empty options list with `availability=UNAVAILABLE` and `freshness=UNKNOWN` until an eligible schedule is loaded. Fare, journey duration, walking distance, crowding and live ETA are not inferred. Existing OSM walking graph import/routing code remains available, but no Lucknow road graph has been loaded into the application database in this work.

## Source register

| Source | Data and access checked | Update / coverage | License and integration decision |
|---|---|---|---|
| [LCTSL CityBus timetable](https://citybus.upgov.net/time-table) | Official public page displays route, start/end time, headway and depot fields. No public developer API contract was found. | Page is for Lucknow; published update cadence was not stated. | Page carries an all-rights-reserved notice. Do not scrape or import. Request a reusable data license or documented feed from LCTSL. |
| [reclaimchennai/India_GTFS](https://github.com/reclaimchennai/India_GTFS) | Public community GTFS archive, `uttar-pradesh/lucknow/bus.zip`; SHA-256 `f74c0d8082f9ef0207002ccc2dbeae29fcf686d859b7b8c7bcf315978eb2336c`. Catalog attributes it to Chalo's public scheduler and reclaim.city processing. | Describes trips sampled from one Monday in 30-minute sweeps, represented as repeating service; static only, not vehicle telemetry. Catalog has no Lucknow GTFS-Realtime feed. Feed period: 2026-11-02 through 2027-11-02. | Feed license metadata is null. Repository says public-interest reuse and advises checking before commercial use; this does not establish the license for this feed. Not imported into app DB. The operator terms state data rights remain with Chalo. Keep classified as community-derived, never official. |
| [OpenStreetMap data](https://www.openstreetmap.org/copyright) | Road/walking data is downloadable as OSM extracts. Backend already has an OSM pedestrian graph importer, nearest-node search, and network-distance router. | Community-maintained global data, including Lucknow; extract snapshot time and geographic boundary depend on the selected extract. | ODbL 1.0 with attribution and share-alike duties for derived databases. Suitable for road/walking graphs if attribution and licensing obligations are met. No graph dataset was imported into Rathniti's database in this task. |
| [OSM standard tile service policy](https://operations.osmfoundation.org/policies/tiles/) | The map uses the standard raster tile endpoint. | Tiles are a best-effort service, not a routing or traffic API. | Frontend now uses the documented single host URL, attribution link, and the existing zoom cap. Follow cache headers, avoid bulk downloads, and use another tile host or self-hosting for production-scale use. |
| [BBBike OSM extracts](https://extract.bbbike.org/extract.html) / [Geofabrik India](https://download.geofabrik.de/asia/india/index.html) | BBBike supports custom Lucknow-area OSM extracts; Geofabrik offers an India extract. No current Geofabrik Uttar Pradesh region extract was confirmed. | BBBike says its planet data is refreshed daily; custom extracts are generated on request. Geofabrik India file page reports a recent update, but is much broader than Lucknow. | OSM ODbL; attribute OpenStreetMap contributors. BBBike custom extract requires a user request and delivery link; no extract was downloaded in this task. India-wide PBF is unnecessarily large for local import. |
| [Open-Meteo API](https://open-meteo.com/en/docs) | Public current/model forecast API; no API key is required for the documented free API. | Forecast/model coverage includes Lucknow; returned `current.time` is a model/provider timestamp and must not be labeled a station observation. | Free API terms are non-commercial, with published call limits and no SLA/warranty. No weather call or integration was added. It is only suitable if Rathniti use remains within those terms; preserve provider time and server receive time separately. |
| Public traffic APIs | Reviewed public sources and official city/transport materials for a documented public Lucknow traffic feed. No suitable, authorized feed was confirmed. | Lucknow real-time traffic coverage and cadence unknown. | Traffic is `UNAVAILABLE`; no proxy or private endpoint is used. Google Routes requires billing for traffic-aware use; the public OSRM demo is a best-effort demonstration service with rate/usage limits and is not a production traffic provider. |
| [data.gov.in](https://www.data.gov.in/) | Search found national bus fleet statistics, but no validated Lucknow route/timetable or vehicle-position dataset. The portal was showing maintenance during review. Some APIs require a registered key; a generic bus-route API listing did not provide an API for the resource. | National / annual statistics are not route-level Lucknow schedules or live fleet data. | No relevant dataset imported. Government Open Data licensing applies only where attached to the individual dataset; it cannot be inferred for all portal content. |
| Publicly documented transport APIs | No LCTSL / Lucknow VTS third-party API contract, credentials, feed schema, or permission was located in the reviewed public documentation. | Actual coverage and update frequency unavailable. | No integration. Publicly visible app/website behavior does not authorize API access or reverse engineering. |

Primary references and checked pages are linked above. Online page content and provider terms can change; review current terms again before deploying or distributing an integration.

## Community GTFS validation record

The archive was downloaded to a temporary file outside the repository. Its SHA-256 matched the catalog value above. The existing GTFS validator reported:

- 2 agencies, 707 stops, 32 routes, 2 service calendars, 444 trips, 14,058 stop-time rows and 5,650 shape points.
- Structural validation passed when the validator's strict metro-bounds option was disabled. It reported 52 stops outside the current metropolitan bounding box.
- Strict metro-bounds validation failed on those 52 records. The file spans approximately latitude 26.657732–27.342989 and longitude 80.176357–81.196974, so it includes areas beyond the current metro bounding box. Do not silently widen the bounds or claim every row is a metro stop; define feed-specific coverage and confirm service coverage first.
- Route IDs had trips; trip IDs had stop times; stop-time stop IDs resolved. Feed `feed_info.txt` identifies the publisher as “Reclaim Chennai (from Chalo public scheduler)” and version `chalo-lucknow-20261102`.
- The date window is current on the assessment date, but its unusual reconstructed repeating-week schedule is not evidence of an operator-verified timetable.

This was an isolated validation of a downloaded archive, not a production database import. The original archive is not committed to the repository.

## Current implementation status

| Capability | Status |
|---|---|
| GTFS parser, validator and transactional importer | Existing code; no schedule dataset loaded by this assessment. Import should wait for documented reuse rights and feed-specific coverage policy. |
| Schedule database tables | Existing normalized agency, route, stop, trip, calendar, stop-time, transfer and shape tables. No schema migration was performed. |
| Schedule journey planning | **Unavailable.** The prior endpoint returned hard-coded journey options and values. It now returns no options and explicit unavailable/unknown metadata until real, eligible timetable records are available. This is a safe state, not a completed schedule planner. |
| OSM walking/road network | Existing pedestrian graph importer and network routing implementation. No Lucknow OSM graph was imported or exercised against a real extract here. |
| Map | Uses OSM raster tiles for map display, not for road routing, traffic or bus locations. OSM contributor attribution is linked in the map. |
| Traffic | Unavailable. No suitable public Lucknow traffic feed validated. |
| Weather | Not integrated. Open-Meteo is a candidate for non-commercial use subject to its current terms; source timestamp must remain distinct from retrieval time. |
| GPS | Unavailable. No public, authorized Lucknow live bus GPS source found. No vehicle markers can be inferred from schedules or static map data. |
| Occupancy and demand | Unavailable without verified fleet count / APC / ETM or other authorized operational records. |
| Fares | Unavailable without a reusable official fare source. |

## Integration gates and next steps

1. Obtain written reuse permission/license for the community GTFS feed, or obtain a licensed LCTSL timetable/GTFS feed. Retain attribution, source version, service dates and import hash.
2. Resolve the feed extent issue with source-specific coverage instead of changing a global Lucknow bounds constant. Confirm route, stop, calendar and geometry completeness before loading.
3. Import a source-approved snapshot using the existing transactional importer into an explicitly identified dataset. Preserve the original archive and ingestion timestamp; do not replace another dataset ID.
4. Implement schedule-only trip search against active service calendars and stop times. Label it static schedule information. Do not produce live ETA, fare, crowding, or walking access distance unless separately supported by eligible data.
5. Request an OSM custom Lucknow extract and record its timestamp, extent, hash and attribution. Import it into an isolated, backed-up database first; validate nearest-stop and network-route coverage before enabling it.
6. Consider weather only after confirming current terms fit the product's use. Keep traffic unavailable until a genuine, authorized Lucknow traffic data source is documented.
7. Keep production isolation enabled. Existing production middleware returns `UNAVAILABLE` for operational endpoints until valid sources and access controls are configured.

## Verification

This assessment's code change removes fixed journey planner results and updates the journey response/UI to display unavailable schedule status. The OSM tile URL change follows the published tile policy. Backend test suite and frontend tests/build are recorded in the milestone report after execution.
