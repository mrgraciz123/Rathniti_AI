import { useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import type { Vehicle, Route } from '../types';
import { escapeMapText, mapVehicleDisplayState } from '../mapVehicleEligibility.mjs';

interface UrbanMapProps {
  vehicles: Vehicle[];
  routes: Route[];
  onStepSimulation: () => void;
  onResetFleet: () => void;
  isSimulating: boolean;
  onToggleAutoSim: () => void;
  allowSimulation?: boolean;
}

export default function UrbanMap({
  vehicles,
  routes,
  onStepSimulation,
  onResetFleet,
  isSimulating,
  onToggleAutoSim,
  allowSimulation = true,
}: UrbanMapProps) {
  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);
  const routeLayerGroupRef = useRef<L.LayerGroup | null>(null);
  const vehicleLayerGroupRef = useRef<L.LayerGroup | null>(null);
  const stopCount = routes.reduce((count, route) => count + route.stops.length, 0);
  const displayableVehicleCount = vehicles.filter(
    (vehicle) => mapVehicleDisplayState(vehicle, allowSimulation) !== null,
  ).length;

  // Initialize Leaflet Map once
  useEffect(() => {
    if (!mapContainerRef.current || mapInstanceRef.current) return;

    // Center on Lucknow (Hazratganj / Charbagh core)
    const map = L.map(mapContainerRef.current, {
      center: [26.8467, 80.9462],
      zoom: 12,
      zoomControl: true,
    });

    // Dark-themed or standard OpenStreetMap tiles
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> | Rathniti AI',
      maxZoom: 18,
    }).addTo(map);

    routeLayerGroupRef.current = L.layerGroup().addTo(map);
    vehicleLayerGroupRef.current = L.layerGroup().addTo(map);

    mapInstanceRef.current = map;

    return () => {
      map.remove();
      mapInstanceRef.current = null;
    };
  }, []);

  // Update Route Polylines and Stop Circles
  useEffect(() => {
    const layer = routeLayerGroupRef.current;
    if (!layer || routes.length === 0) return;

    layer.clearLayers();

    routes.forEach((route) => {
      if (!route.stops || route.stops.length === 0) return;

      const latlngs: [number, number][] = route.stops.map((s) => [s.latitude, s.longitude]);

      // Route polyline with corridor styling
      const polyline = L.polyline(latlngs, {
        color: route.color || '#3b82f6',
        weight: 5,
        opacity: 0.8,
        dashArray: route.route_id === 'ROUTE-LKO-308' ? '6, 8' : undefined,
      });

      polyline.bindTooltip(`<b>${route.name}</b><br/>Distance: ${route.distance_km} km`, {
        sticky: true,
      });

      polyline.addTo(layer);

      // Stop markers
      route.stops.forEach((stop) => {
        const isOfficialStop = stop.source_type === 'OFFICIAL_STATIC' || stop.is_simulated === false;
        const stopCircle = L.circleMarker([stop.latitude, stop.longitude], {
          radius: isOfficialStop ? 7 : 6,
          fillColor: isOfficialStop ? '#10b981' : '#ffffff',
          color: isOfficialStop ? '#047857' : (route.color || '#3b82f6'),
          weight: 3,
          fillOpacity: 1,
        });

        stopCircle.bindPopup(`
          <div style="font-family: var(--font-sans, sans-serif); min-width: 170px; color: #293B36;">
            <div style="font-size: 0.75rem; color: #68766E; text-transform: uppercase; font-weight: bold;">
              ${route.route_id} &bull; Stop #${stop.sequence}
            </div>
            <div style="font-size: 0.95rem; font-weight: bold; margin: 4px 0; color: #293B36;">
              ${stop.name}
            </div>
            <div style="font-size: 0.75rem; color: #68766E;">
              GPS: ${stop.latitude.toFixed(4)}°N, ${stop.longitude.toFixed(4)}°E
            </div>
            <span style="display: inline-block; background: ${isOfficialStop ? 'rgba(49, 91, 70, 0.12)' : 'rgba(182, 154, 106, 0.15)'}; color: ${isOfficialStop ? '#315B46' : '#7A6035'}; border: 1px solid ${isOfficialStop ? '#315B46' : '#B69A6A'}; font-size: 0.65rem; padding: 2px 6px; border-radius: 4px; margin-top: 6px; font-weight: bold;">
              ${isOfficialStop ? 'OFFICIAL LCTSL STOP (UPGOV.NET)' : 'SIMULATED TRANSIT STOP'}
            </span>
          </div>
        `);

        stopCircle.addTo(layer);
      });
    });
  }, [routes]);

  // Update Vehicle Markers
  useEffect(() => {
    const layer = vehicleLayerGroupRef.current;
    if (!layer) return;

    layer.clearLayers();

    const now = Date.now();

    vehicles.forEach((v) => {
      const displayState = mapVehicleDisplayState(v, allowSimulation);
      if (!displayState) return;
      const isSimulated = displayState === 'SIMULATED';
      const isStale = displayState === 'STALE';
      const provenance = v.provenance;
      const receivedAt = provenance?.received_at ?? null;
      const receivedTime = receivedAt ? Date.parse(receivedAt) : Number.NaN;
      const ageSec = Number.isFinite(receivedTime)
        ? Math.max(0, Math.round((now - receivedTime) / 1000))
        : null;
      const freshnessLabel = isSimulated ? 'SIMULATED' : displayState;
      const providerLabel = isSimulated
        ? (v.source_name ?? 'SIMULATION')
        : (provenance?.provider_name ?? 'Provider unavailable');
      const vehicleLabel = escapeMapText(v.vehicle_id);
      const routeLabel = escapeMapText(v.route_id);
      const safeProviderLabel = escapeMapText(providerLabel);
      const recordedLabel = escapeMapText(isSimulated ? 'Unavailable' : provenance?.recorded_at ?? 'Unavailable');
      const receivedLabel = escapeMapText(isSimulated ? 'Unavailable' : provenance?.received_at ?? 'Unavailable');
      const sourceLabel = escapeMapText(isSimulated
        ? 'SIMULATED'
        : `${provenance?.source_id} · ${provenance?.record_identifier}`);

      // Color based on status and staleness
      const statusColor = isStale
        ? '#A0392C'
        : v.status === 'IN_TRANSIT'
        ? '#315B46'
        : v.status === 'STOPPED'
        ? '#E58A27'
        : '#B69A6A';

      const customIcon = L.divIcon({
        className: 'custom-bus-marker',
        html: `
          <div style="
            background: #FFFFFF;
            border: 2px solid ${statusColor};
            box-shadow: 0 4px 14px rgba(41, 59, 54, 0.18);
            border-radius: 8px;
            padding: 3px 6px;
            color: #293B36;
            font-family: var(--font-sans, sans-serif);
            font-size: 11px;
            font-weight: bold;
            display: flex;
            align-items: center;
            gap: 4px;
            white-space: nowrap;
            transform: translate(-50%, -50%);
          ">
            <span style="font-size: 13px;">🚌</span>
            <span style="color: #293B36;">${vehicleLabel}</span>
            <span style="
              background: ${isSimulated ? 'rgba(229, 138, 39, 0.15)' : 'rgba(49, 91, 70, 0.15)'};
              color: ${isSimulated ? '#B56A14' : '#315B46'};
              border: 1px solid ${isSimulated ? 'rgba(229, 138, 39, 0.3)' : 'rgba(49, 91, 70, 0.3)'};
              font-size: 8px;
              padding: 1px 3px;
              border-radius: 3px;
              font-weight: 800;
            ">${freshnessLabel}</span>
            <span style="
              background: ${statusColor};
              color: #FFFFFF;
              font-size: 9px;
              padding: 1px 4px;
              border-radius: 4px;
              font-weight: 800;
            ">${v.speed_kmph.toFixed(0)} km/h</span>
          </div>
        `,
        iconSize: [95, 30],
        iconAnchor: [47, 15],
      });

      const marker = L.marker([v.latitude, v.longitude], { icon: customIcon });

      marker.bindPopup(`
        <div style="font-family: var(--font-sans, sans-serif); min-width: 220px; line-height: 1.4; color: #293B36;">
          <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #E6DFD2; padding-bottom: 4px; margin-bottom: 6px;">
            <strong style="font-size: 1.05rem; color: #293B36;">🚌 ${vehicleLabel}</strong>
            <span style="background: ${isSimulated ? 'rgba(182, 154, 106, 0.15)' : 'rgba(49, 91, 70, 0.12)'}; color: ${isSimulated ? '#7A6035' : '#315B46'}; font-size: 0.72rem; font-weight: bold; padding: 2px 6px; border-radius: 4px; border: 1px solid ${isSimulated ? '#B69A6A' : '#315B46'};">
              ${isSimulated ? '🟡 SIMULATED' : isStale ? '🔴 STALE VERIFIED GPS' : `🟢 VERIFIED ${displayState} GPS`}
            </span>
          </div>
          <div style="font-size: 0.8rem; color: #68766E; margin-bottom: 3px;">
            <b>Assigned Route:</b> <span style="font-family: monospace; font-weight: bold; color: #293B36;">${routeLabel}</span>
          </div>
          <div style="font-size: 0.8rem; color: #68766E; margin-bottom: 3px;">
            <b>Telemetry Speed:</b> ${v.speed_kmph.toFixed(1)} km/h
          </div>
          <div style="font-size: 0.8rem; color: #68766E; margin-bottom: 3px;">
            <b>GPS Coordinates:</b> ${v.latitude.toFixed(4)}°N, ${v.longitude.toFixed(4)}°E
          </div>
          <div style="font-size: 0.8rem; color: #68766E; margin-bottom: 3px;">
            <b>Provider:</b> ${safeProviderLabel}
          </div>
          <div style="font-size: 0.8rem; color: #68766E; margin-bottom: 3px;">
            <b>Freshness:</b> ${freshnessLabel} · <b>Verification:</b> ${isSimulated ? 'NOT VERIFIED LIVE' : provenance?.verification_status}
          </div>
          <div style="font-size: 0.8rem; color: #68766E; margin-bottom: 3px;">
            <b>Provider recorded:</b> ${recordedLabel}
          </div>
          <div style="font-size: 0.8rem; color: #68766E; margin-bottom: 6px;">
            <b>Server received:</b> ${receivedLabel}${ageSec === null ? '' : ` (${ageSec}s ago)`}
          </div>
          <div style="font-size: 0.8rem; color: #68766E; margin-bottom: 6px;">
            <b>Passenger Capacity:</b> ${v.capacity} seats
          </div>
          ${
            isStale
              ? `<div style="background: rgba(160, 57, 44, 0.1); border: 1px solid #A0392C; color: #A0392C; font-size: 0.7rem; font-weight: bold; padding: 4px; border-radius: 4px; text-align: center; margin-bottom: 6px;">
                  ⚠️ TELEMETRY STALE (>120s) — LIVE TRACKING PAUSED
                </div>`
              : ''
          }
          <div style="background: ${isSimulated ? 'rgba(182, 154, 106, 0.12)' : 'rgba(49, 91, 70, 0.1)'}; border: 1px solid ${isSimulated ? '#B69A6A' : '#315B46'}; color: ${isSimulated ? '#7A6035' : '#315B46'}; font-size: 0.7rem; font-weight: bold; padding: 4px; border-radius: 4px; text-align: center;">
            PROVENANCE: ${sourceLabel}
          </div>
        </div>
      `);

      marker.addTo(layer);
    });
  }, [vehicles, allowSimulation]);

  return (
    <div className="urban-map-wrapper">
      {/* Map Control Bar */}
      <div className="map-toolbar">
        <div className="map-title-info">
          <h3 className="section-title">Lucknow Urban Mobility Corridor Map</h3>
          <p className="section-desc">
            {allowSimulation
              ? 'Development map; vehicle records are synthetic and are not live.'
              : 'Vehicle locations are unavailable until a verified live provider is connected.'}
          </p>
        </div>

        {allowSimulation && <div className="map-actions">
          <button
            type="button"
            className={`btn-control ${isSimulating ? 'active-pulse' : ''}`}
            onClick={onToggleAutoSim}
          >
            {isSimulating ? '⏸ Pause Auto-Movement' : '▶ Auto-Advance (2s)'}
          </button>
          <button
            type="button"
            className="btn-control"
            onClick={onStepSimulation}
          >
            ⏭ Step Telemetry
          </button>
          <button
            type="button"
            className="btn-control"
            onClick={onResetFleet}
          >
            ↺ Reset Fleet
          </button>
        </div>}
      </div>

      {/* Map Container */}
      <div className="map-container-frame" ref={mapContainerRef} style={{ height: '520px', width: '100%', borderRadius: '12px', overflow: 'hidden' }} />

      {/* Corridor Legend & Simulation Status */}
      <div className="map-legend-bar">
        {routes.length > 0 ? <div className="legend-items">
          {routes.map((route) => <div className="legend-item" key={route.route_id}>
            <span className="legend-color-box" style={{ background: route.color }} />
            <span>{route.name}</span>
          </div>)}
        </div> : <span role="status">Verified route data is unavailable.</span>}
        <div className="map-status-pill">
          <span>{displayableVehicleCount > 0 ? `${displayableVehicleCount} vehicles shown` : 'Verified vehicle locations unavailable'} | {routes.length > 0 ? `${stopCount} sourced stops` : 'Stop data unavailable'}</span>
        </div>
      </div>
    </div>
  );
}
