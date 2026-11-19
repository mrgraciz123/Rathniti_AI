import { useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import type { Vehicle, Route } from '../types';

interface UrbanMapProps {
  vehicles: Vehicle[];
  routes: Route[];
  onStepSimulation: () => void;
  onResetFleet: () => void;
  isSimulating: boolean;
  onToggleAutoSim: () => void;
}

export default function UrbanMap({
  vehicles,
  routes,
  onStepSimulation,
  onResetFleet,
  isSimulating,
  onToggleAutoSim,
}: UrbanMapProps) {
  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);
  const routeLayerGroupRef = useRef<L.LayerGroup | null>(null);
  const vehicleLayerGroupRef = useRef<L.LayerGroup | null>(null);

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
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors | Rathniti AI (Simulated)',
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
          <div style="font-family: sans-serif; min-width: 170px;">
            <div style="font-size: 0.75rem; color: #64748b; text-transform: uppercase; font-weight: bold;">
              ${route.route_id} &bull; Stop #${stop.sequence}
            </div>
            <div style="font-size: 0.95rem; font-weight: bold; margin: 4px 0; color: #0f172a;">
              ${stop.name}
            </div>
            <div style="font-size: 0.75rem; color: #475569;">
              GPS: ${stop.latitude.toFixed(4)}°N, ${stop.longitude.toFixed(4)}°E
            </div>
            <span style="display: inline-block; background: ${isOfficialStop ? '#d1fae5' : '#fef3c7'}; color: ${isOfficialStop ? '#065f46' : '#92400e'}; border: 1px solid ${isOfficialStop ? '#10b981' : '#f59e0b'}; font-size: 0.65rem; padding: 2px 6px; border-radius: 4px; margin-top: 6px; font-weight: bold;">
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
      // Provenance & Freshness evaluation
      const isSimulated = v.is_simulated !== false && v.source_type !== 'AUTHORIZED_LIVE' && v.source_type !== 'MANUAL_VERIFIED';
      const updatedTime = v.last_updated ? new Date(v.last_updated).getTime() : now;
      const ageSec = Math.max(0, Math.round((now - updatedTime) / 1000));
      const isStale = ageSec > 120 && !isSimulated;

      // Color based on status and staleness
      const statusColor = isStale
        ? '#ef4444'
        : v.status === 'IN_TRANSIT'
        ? '#10b981'
        : v.status === 'STOPPED'
        ? '#f59e0b'
        : '#94a3b8';

      const customIcon = L.divIcon({
        className: 'custom-bus-marker',
        html: `
          <div style="
            background: #0f172a;
            border: 2px solid ${statusColor};
            box-shadow: 0 4px 12px rgba(0,0,0,0.5);
            border-radius: 8px;
            padding: 3px 6px;
            color: #ffffff;
            font-family: sans-serif;
            font-size: 11px;
            font-weight: bold;
            display: flex;
            align-items: center;
            gap: 4px;
            white-space: nowrap;
            transform: translate(-50%, -50%);
          ">
            <span style="font-size: 13px;">🚌</span>
            <span>${v.vehicle_id}</span>
            <span style="
              background: ${isSimulated ? '#f59e0b' : '#10b981'};
              color: #0f172a;
              font-size: 8px;
              padding: 1px 3px;
              border-radius: 3px;
              font-weight: 900;
            ">${isSimulated ? 'SIM' : 'LIVE'}</span>
            <span style="
              background: ${statusColor};
              color: #0f172a;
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
        <div style="font-family: sans-serif; min-width: 220px; line-height: 1.4;">
          <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #e2e8f0; padding-bottom: 4px; margin-bottom: 6px;">
            <strong style="font-size: 1.05rem; color: #0f172a;">🚌 ${v.vehicle_id}</strong>
            <span style="background: ${isSimulated ? '#fef3c7' : '#d1fae5'}; color: ${isSimulated ? '#92400e' : '#065f46'}; font-size: 0.72rem; font-weight: bold; padding: 2px 6px; border-radius: 4px; border: 1px solid ${isSimulated ? '#f59e0b' : '#10b981'};">
              ${isSimulated ? '🟡 SIMULATED' : '🟢 REAL GPS'}
            </span>
          </div>
          <div style="font-size: 0.8rem; color: #334155; margin-bottom: 3px;">
            <b>Assigned Route:</b> <span style="font-family: monospace; font-weight: bold;">${v.route_id}</span>
          </div>
          <div style="font-size: 0.8rem; color: #334155; margin-bottom: 3px;">
            <b>Telemetry Speed:</b> ${v.speed_kmph.toFixed(1)} km/h
          </div>
          <div style="font-size: 0.8rem; color: #334155; margin-bottom: 3px;">
            <b>GPS Coordinates:</b> ${v.latitude.toFixed(4)}°N, ${v.longitude.toFixed(4)}°E
          </div>
          <div style="font-size: 0.8rem; color: #334155; margin-bottom: 3px;">
            <b>Data Freshness:</b> ${ageSec < 5 ? 'Just now' : `${ageSec}s ago`}
          </div>
          <div style="font-size: 0.8rem; color: #334155; margin-bottom: 6px;">
            <b>Passenger Capacity:</b> ${v.capacity} seats
          </div>
          ${
            isStale
              ? `<div style="background: #fee2e2; border: 1px solid #ef4444; color: #991b1b; font-size: 0.7rem; font-weight: bold; padding: 4px; border-radius: 4px; text-align: center; margin-bottom: 6px;">
                  ⚠️ TELEMETRY STALE (>120s) — LIVE TRACKING PAUSED
                </div>`
              : ''
          }
          <div style="background: ${isSimulated ? '#fef3c7' : '#f0fdf4'}; border: 1px solid ${isSimulated ? '#f59e0b' : '#22c55e'}; color: ${isSimulated ? '#92400e' : '#15803d'}; font-size: 0.7rem; font-weight: bold; padding: 4px; border-radius: 4px; text-align: center;">
            PROVENANCE: ${v.source_type || (isSimulated ? 'SIMULATED' : 'AUTHORIZED_LIVE')} &bull; ${v.source_name || (isSimulated ? 'RATHNITI_LOCAL_SIM' : 'LCTSL_TELEMETRY')}
          </div>
        </div>
      `);

      marker.addTo(layer);
    });
  }, [vehicles]);

  return (
    <div className="urban-map-wrapper">
      {/* Map Control Bar */}
      <div className="map-toolbar">
        <div className="map-title-info">
          <h3 className="section-title">Lucknow Urban Mobility Corridor Map</h3>
          <p className="section-desc">
            Displaying 5 simulated transit vehicles across 3 major Lucknow metropolitan corridors with OpenStreetMap tiles
          </p>
        </div>

        <div className="map-actions">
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
        </div>
      </div>

      {/* Map Container */}
      <div className="map-container-frame" ref={mapContainerRef} style={{ height: '520px', width: '100%', borderRadius: '12px', overflow: 'hidden' }} />

      {/* Corridor Legend & Simulation Status */}
      <div className="map-legend-bar">
        <div className="legend-items">
          <div className="legend-item">
            <span className="legend-color-box" style={{ background: '#f59e0b' }} />
            <span>Corridor 101: Charbagh &ndash; Munshi Pulia (Metro Hub)</span>
          </div>
          <div className="legend-item">
            <span className="legend-color-box" style={{ background: '#38bdf8' }} />
            <span>Corridor 204: Hazratganj &ndash; Gomti Nagar Ext</span>
          </div>
          <div className="legend-item">
            <span className="legend-color-box" style={{ background: '#a855f7' }} />
            <span>Corridor 308: Alambagh &ndash; Engineering College</span>
          </div>
        </div>
        <div className="map-status-pill">
          <span>Active Nodes: {vehicles.length} Buses | 14 Stops</span>
        </div>
      </div>
    </div>
  );
}
