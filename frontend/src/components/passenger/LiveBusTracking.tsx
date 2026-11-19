import { useState, useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import type { Vehicle, Route, BusDetailResponse } from '../../types';

interface LiveBusTrackingProps {
  vehicles: Vehicle[];
  routes: Route[];
  selectedVehicleId: string | null;
  onSelectVehicle: (vehicleId: string) => void;
  onSaveRoute: (routeId: string) => void;
  isRouteSaved: (routeId: string) => boolean;
}

export default function LiveBusTracking({
  vehicles,
  routes,
  selectedVehicleId,
  onSelectVehicle,
  onSaveRoute,
  isRouteSaved,
}: LiveBusTrackingProps) {
  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);
  const routeLayerGroupRef = useRef<L.LayerGroup | null>(null);
  const vehicleLayerGroupRef = useRef<L.LayerGroup | null>(null);

  const [busDetails, setBusDetails] = useState<BusDetailResponse | null>(null);
  const [isLoadingDetails, setIsLoadingDetails] = useState(false);

  // Initialize Map
  useEffect(() => {
    if (!mapContainerRef.current || mapInstanceRef.current) return;

    const map = L.map(mapContainerRef.current, {
      center: [26.8467, 80.9462],
      zoom: 12,
      zoomControl: true,
    });

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap | Rathniti Passenger Mobility',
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

  // Draw Routes and Stops
  useEffect(() => {
    const layer = routeLayerGroupRef.current;
    if (!layer || routes.length === 0) return;

    layer.clearLayers();

    routes.forEach((route) => {
      if (!route.stops || route.stops.length === 0) return;

      const latlngs: [number, number][] = route.stops.map((s) => [s.latitude, s.longitude]);

      const polyline = L.polyline(latlngs, {
        color: route.color || '#3b82f6',
        weight: 4,
        opacity: 0.85,
      });
      polyline.addTo(layer);

      route.stops.forEach((stop) => {
        const stopCircle = L.circleMarker([stop.latitude, stop.longitude], {
          radius: 5,
          fillColor: '#ffffff',
          color: route.color || '#3b82f6',
          weight: 2,
          fillOpacity: 1,
        });

        stopCircle.bindTooltip(`<b>${stop.name}</b>`, { direction: 'top' });
        stopCircle.addTo(layer);
      });
    });
  }, [routes]);

  // Draw Vehicles
  useEffect(() => {
    const layer = vehicleLayerGroupRef.current;
    if (!layer) return;

    layer.clearLayers();

    vehicles.forEach((v) => {
      const isSelected = v.vehicle_id === selectedVehicleId;
      const isSimulated = v.is_simulated !== false && v.source_type !== 'AUTHORIZED_LIVE' && v.source_type !== 'MANUAL_VERIFIED';
      const statusColor =
        v.status === 'IN_TRANSIT'
          ? '#10b981'
          : v.status === 'STOPPED'
          ? '#f59e0b'
          : '#94a3b8';

      const customIcon = L.divIcon({
        className: 'passenger-bus-marker',
        html: `
          <div style="
            background: ${isSelected ? '#f59e0b' : '#0f172a'};
            border: 2px solid ${isSelected ? '#ffffff' : statusColor};
            box-shadow: 0 4px 12px rgba(0,0,0,0.6);
            border-radius: 8px;
            padding: 3px 6px;
            color: ${isSelected ? '#070d1e' : '#ffffff'};
            font-family: sans-serif;
            font-size: 11px;
            font-weight: 800;
            display: flex;
            align-items: center;
            gap: 4px;
            cursor: pointer;
            transform: translate(-50%, -50%);
          ">
            <span>🚌</span>
            <span>${v.vehicle_id}</span>
            <span style="
              background: ${isSimulated ? '#d97706' : '#10b981'};
              color: #ffffff;
              font-size: 8px;
              padding: 1px 3px;
              border-radius: 3px;
              font-weight: 900;
            ">${isSimulated ? 'SIM' : 'LIVE'}</span>
          </div>
        `,
        iconSize: [75, 26],
        iconAnchor: [37, 13],
      });

      const marker = L.marker([v.latitude, v.longitude], { icon: customIcon });
      marker.on('click', () => {
        onSelectVehicle(v.vehicle_id);
      });

      marker.addTo(layer);
    });
  }, [vehicles, selectedVehicleId, onSelectVehicle]);

  // Fetch Bus Details when selected
  useEffect(() => {
    if (!selectedVehicleId) {
      setBusDetails(null);
      return;
    }

    let isMounted = true;
    setIsLoadingDetails(true);

    fetch(`http://localhost:8000/api/passenger/bus/${selectedVehicleId}`)
      .then((res) => {
        if (!res.ok) throw new Error('Failed to load bus details');
        return res.json();
      })
      .then((data: BusDetailResponse) => {
        if (isMounted) setBusDetails(data);
      })
      .catch((err) => {
        console.error(err);
      })
      .finally(() => {
        if (isMounted) setIsLoadingDetails(false);
      });

    return () => {
      isMounted = false;
    };
  }, [selectedVehicleId]);

  const activeVehicle = vehicles.find((v) => v.vehicle_id === selectedVehicleId);

  return (
    <div className="passenger-tracking-container">
      {/* Bus Selector Header Pills */}
      <div className="tracking-header-selector">
        <span style={{ fontSize: '0.82rem', fontWeight: 700, color: '#f8fafc' }}>
          Select Bus to Track:
        </span>
        <div className="bus-pills-scroll">
          {vehicles.map((v) => (
            <button
              key={v.vehicle_id}
              type="button"
              className={`bus-select-pill ${v.vehicle_id === selectedVehicleId ? 'active' : ''}`}
              onClick={() => onSelectVehicle(v.vehicle_id)}
            >
              🚌 {v.vehicle_id} ({v.route_id.replace('ROUTE-LKO-', 'C-')})
            </button>
          ))}
        </div>
      </div>

      {/* Map Element */}
      <div
        className="passenger-map-frame"
        ref={mapContainerRef}
        style={{ height: '420px', width: '100%', borderRadius: '12px', overflow: 'hidden' }}
      />

      {/* Bus Details Bottom Sheet / Panel */}
      {selectedVehicleId && (
        <div className="bus-detail-bottom-sheet">
          <div className="sheet-handle" />

          {isLoadingDetails && !busDetails ? (
            <div style={{ padding: '1rem', textAlign: 'center', color: '#94a3b8' }}>
              Loading live bus intelligence...
            </div>
          ) : busDetails ? (
            <div className="sheet-content">
              {/* Top Row: Vehicle ID, Status, and Save Route */}
              <div className="sheet-header-row">
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
                    <h3 className="sheet-bus-id">🚌 {busDetails.vehicle_id}</h3>
                    <span
                      style={{
                        fontSize: '0.68rem',
                        fontWeight: 800,
                        padding: '2px 6px',
                        borderRadius: '4px',
                        background: busDetails.data_source === 'SIMULATED' ? '#fef3c7' : '#d1fae5',
                        color: busDetails.data_source === 'SIMULATED' ? '#92400e' : '#065f46',
                        border: `1px solid ${busDetails.data_source === 'SIMULATED' ? '#f59e0b' : '#10b981'}`,
                      }}
                    >
                      {busDetails.data_source === 'SIMULATED' ? '🟡 SIMULATED TELEMETRY' : '🟢 VERIFIED REAL AVL'}
                    </span>
                    <span
                      className={`crowd-badge ${
                        busDetails.crowd_level === 'HIGH'
                          ? 'crowd-high'
                          : busDetails.crowd_level === 'MODERATE'
                          ? 'crowd-mid'
                          : 'crowd-low'
                      }`}
                    >
                      {busDetails.crowd_level === 'HIGH'
                        ? '🔴 Heavy Crowd'
                        : busDetails.crowd_level === 'MODERATE'
                        ? '🟡 Moderate Seating'
                        : '🟢 Plentiful Seats'}
                    </span>
                  </div>
                  <p className="sheet-route-name">{busDetails.route_name}</p>
                </div>

                <button
                  type="button"
                  className={`btn-save-route ${isRouteSaved(busDetails.route_id) ? 'saved' : ''}`}
                  onClick={() => onSaveRoute(busDetails.route_id)}
                >
                  {isRouteSaved(busDetails.route_id) ? '★ Route Saved' : '☆ Save Route'}
                </button>
              </div>

              {/* Next Stop & Speed Row */}
              <div className="sheet-eta-highlight">
                <div className="eta-left">
                  <span className="eta-label">NEXT STOP</span>
                  <strong className="eta-stop-name">{busDetails.next_stop}</strong>
                </div>
                <div className="eta-right">
                  <span className="eta-minutes">ETA {busDetails.next_stop_eta_min} min</span>
                  <span className="eta-speed">Speed: {busDetails.speed_kmph.toFixed(0)} km/h</span>
                </div>
              </div>

              {/* Provenance & Prediction Mode Note */}
              <div style={{
                background: '#0b1329',
                border: '1px solid #1e293b',
                borderRadius: '8px',
                padding: '6px 10px',
                margin: '8px 0',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                fontSize: '0.72rem',
                color: '#94a3b8'
              }}>
                <span><b>Provenance:</b> {busDetails.data_source} &bull; LKO Metro</span>
                <span><b>Prediction Basis:</b> {busDetails.data_source === 'SIMULATED' ? 'Corridor Simulation Heuristic' : 'Verified AVL Telemetry'}</span>
              </div>

              {/* Occupancy Intelligence Bar */}
              <div className="sheet-occupancy-section">
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', marginBottom: '4px' }}>
                  <span style={{ color: '#94a3b8' }}>Seat Occupancy</span>
                  <span style={{ fontWeight: 'bold', color: '#f8fafc' }}>
                    {busDetails.current_occupancy} / {busDetails.capacity} seats ({busDetails.available_seats} available)
                  </span>
                </div>
                <div className="occupancy-progress-bar">
                  <div
                    className="occupancy-progress-fill"
                    style={{
                      width: `${Math.round((busDetails.current_occupancy / busDetails.capacity) * 100)}%`,
                      background:
                        busDetails.crowd_level === 'HIGH'
                          ? '#fb7185'
                          : busDetails.crowd_level === 'MODERATE'
                          ? '#f59e0b'
                          : '#10b981',
                    }}
                  />
                </div>
              </div>

              {/* Crowded Alternative Advice */}
              {busDetails.alternative_recommendation && (
                <div className="crowd-tip-box">
                  <span className="tip-icon">💡</span>
                  <span>{busDetails.alternative_recommendation}</span>
                </div>
              )}

              {/* Upcoming Stops List */}
              <div className="sheet-upcoming-stops">
                <h4 style={{ fontSize: '0.82rem', color: '#94a3b8', textTransform: 'uppercase', marginBottom: '0.5rem' }}>
                  Approaching Stops Along Corridor
                </h4>
                <div className="upcoming-stops-timeline">
                  {busDetails.upcoming_stops.map((stop, idx) => (
                    <div key={stop.stop_id} className="timeline-stop-item">
                      <div className="timeline-dot-wrapper">
                        <span className={`timeline-dot ${idx === 0 ? 'next' : ''}`} />
                        {idx < busDetails.upcoming_stops.length - 1 && <span className="timeline-line" />}
                      </div>
                      <div className="timeline-stop-text">
                        <span className="timeline-stop-name">{stop.name}</span>
                        <span className="timeline-stop-eta">~{stop.eta_min} min</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ) : null}
        </div>
      )}

      {/* Quick Summary Pill when no bus selected */}
      {!selectedVehicleId && activeVehicle && (
        <div className="select-prompt-pill">
          Tap any bus marker on the map to view real-time arrival estimates and seating capacity
        </div>
      )}
    </div>
  );
}
