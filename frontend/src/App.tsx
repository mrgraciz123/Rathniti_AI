import { useState, useEffect, useCallback, useMemo } from 'react';
import './App.css';

interface HealthResponse {
  status: string;
  service: string;
  mode: string;
  version: string;
}

interface Vehicle {
  vehicle_id: string;
  route_id: string;
  status: 'IN_TRANSIT' | 'STOPPED' | 'IDLE' | 'MAINTENANCE';
  latitude: number;
  longitude: number;
  speed_kmph: number;
  capacity: number;
  data_source: string;
  last_updated: string;
}

interface FleetResponse {
  total: number;
  data_source: string;
  vehicles: Vehicle[];
}

type ConnectionState = 'checking' | 'connected' | 'disconnected';
type StatusFilter = 'ALL' | 'IN_TRANSIT' | 'STOPPED' | 'IDLE';

export default function App() {
  const [connectionState, setConnectionState] = useState<ConnectionState>('checking');
  const [healthData, setHealthData] = useState<HealthResponse | null>(null);
  const [lastChecked, setLastChecked] = useState<string>('Never');
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Fleet state
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [isFleetLoading, setIsFleetLoading] = useState<boolean>(false);
  const [fleetError, setFleetError] = useState<string | null>(null);
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('ALL');

  const checkHealth = useCallback(async () => {
    setConnectionState('checking');
    setErrorMessage(null);

    try {
      const response = await fetch('http://localhost:8000/health');
      if (!response.ok) {
        throw new Error(`Server returned HTTP ${response.status}`);
      }
      const data: HealthResponse = await response.json();
      setHealthData(data);
      setConnectionState('connected');
      setLastChecked(new Date().toLocaleTimeString());
    } catch (err: unknown) {
      setConnectionState('disconnected');
      setHealthData(null);
      setLastChecked(new Date().toLocaleTimeString());
      if (err instanceof Error) {
        setErrorMessage(err.message);
      } else {
        setErrorMessage('Failed to connect to backend server');
      }
    }
  }, []);

  const fetchVehicles = useCallback(async () => {
    setIsFleetLoading(true);
    setFleetError(null);

    try {
      const response = await fetch('http://localhost:8000/vehicles');
      if (!response.ok) {
        throw new Error(`Failed to load vehicles (HTTP ${response.status})`);
      }
      const data: FleetResponse = await response.json();
      setVehicles(data.vehicles);
    } catch (err: unknown) {
      if (err instanceof Error) {
        setFleetError(err.message);
      } else {
        setFleetError('Unable to load simulated fleet');
      }
    } finally {
      setIsFleetLoading(false);
    }
  }, []);

  useEffect(() => {
    checkHealth();
    fetchVehicles();
  }, [checkHealth, fetchVehicles]);

  const filteredVehicles = useMemo(() => {
    if (statusFilter === 'ALL') return vehicles;
    return vehicles.filter((v) => v.status === statusFilter);
  }, [vehicles, statusFilter]);

  const fleetStats = useMemo(() => {
    return {
      total: vehicles.length,
      inTransit: vehicles.filter((v) => v.status === 'IN_TRANSIT').length,
      stopped: vehicles.filter((v) => v.status === 'STOPPED').length,
      idle: vehicles.filter((v) => v.status === 'IDLE').length,
    };
  }, [vehicles]);

  return (
    <div className="app-container">
      {/* Top Application Header */}
      <header className="app-header">
        <div className="brand-section">
          <div className="brand-icon">R</div>
          <div>
            <h1 className="brand-title">Rathniti AI — Fleet Operations</h1>
            <p className="brand-subtitle">Local simulation-first fleet management prototype</p>
          </div>
        </div>
        <div className="header-meta">
          <span className="tag-badge">MILESTONE 2.1: LUCKNOW DEMO</span>
          <span className="clock-display">Local Dev: localhost</span>
        </div>
      </header>

      {/* Persistent Safety Notice */}
      <div className="simulation-banner" role="alert">
        <span className="banner-pill">SIMULATED DATA ONLY</span>
        <span className="banner-text">
          All vehicle locations, telemetry, schedules, and occupancy metrics are synthetic mock data for development.
          This software has zero live vehicle controls, zero emergency service integration, and zero paid APIs.
        </span>
      </div>

      {/* Main Dashboard Layout */}
      <main className="main-content">
        {/* Fleet KPI Summary Cards */}
        <div className="fleet-stats-grid">
          <div className="stat-card">
            <span className="stat-label">Total Fleet</span>
            <span className="stat-value">{fleetStats.total}</span>
          </div>
          <div className="stat-card">
            <span className="stat-label">In Transit</span>
            <span className="stat-value" style={{ color: '#22d3ee' }}>
              {fleetStats.inTransit}
            </span>
          </div>
          <div className="stat-card">
            <span className="stat-label">Stopped at Stop</span>
            <span className="stat-value" style={{ color: '#fbbf24' }}>
              {fleetStats.stopped}
            </span>
          </div>
          <div className="stat-card">
            <span className="stat-label">Idle / Depot</span>
            <span className="stat-value" style={{ color: '#94a3b8' }}>
              {fleetStats.idle}
            </span>
          </div>
        </div>

        {/* Section: Simulated Vehicle Fleet Overview */}
        <section className="card fleet-section">
          <div className="fleet-header-row">
            <div>
              <h2 className="card-title">Simulated Fleet Overview (Lucknow Demo)</h2>
              <p style={{ color: 'var(--text-secondary)', fontSize: '0.82rem', marginTop: '0.2rem' }}>
                Displaying 5 simulated transit vehicles across Lucknow corridors with hardened coordinate and speed validation
              </p>
            </div>

            <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
              <div className="fleet-filters">
                <button
                  type="button"
                  className={`filter-btn ${statusFilter === 'ALL' ? 'active' : ''}`}
                  onClick={() => setStatusFilter('ALL')}
                >
                  All ({vehicles.length})
                </button>
                <button
                  type="button"
                  className={`filter-btn ${statusFilter === 'IN_TRANSIT' ? 'active' : ''}`}
                  onClick={() => setStatusFilter('IN_TRANSIT')}
                >
                  In Transit ({fleetStats.inTransit})
                </button>
                <button
                  type="button"
                  className={`filter-btn ${statusFilter === 'STOPPED' ? 'active' : ''}`}
                  onClick={() => setStatusFilter('STOPPED')}
                >
                  Stopped ({fleetStats.stopped})
                </button>
                <button
                  type="button"
                  className={`filter-btn ${statusFilter === 'IDLE' ? 'active' : ''}`}
                  onClick={() => setStatusFilter('IDLE')}
                >
                  Idle ({fleetStats.idle})
                </button>
              </div>

              <button
                type="button"
                className="filter-btn"
                onClick={fetchVehicles}
                disabled={isFleetLoading}
                title="Refresh vehicle fleet"
              >
                {isFleetLoading ? 'Refreshing...' : '↻ Refresh'}
              </button>
            </div>
          </div>

          {fleetError && (
            <div style={{ color: '#fb7185', fontSize: '0.85rem' }}>
              <strong>Error loading fleet:</strong> {fleetError}
            </div>
          )}

          <div className="table-container">
            <table className="fleet-table">
              <thead>
                <tr>
                  <th>Vehicle ID</th>
                  <th>Route</th>
                  <th>Status</th>
                  <th>Speed</th>
                  <th>Coordinates</th>
                  <th>Capacity</th>
                  <th>Data Source</th>
                </tr>
              </thead>
              <tbody>
                {filteredVehicles.map((v) => (
                  <tr key={v.vehicle_id}>
                    <td>
                      <div className="vehicle-id-cell">
                        <span>🚌</span>
                        <span>{v.vehicle_id}</span>
                      </div>
                    </td>
                    <td>
                      <span className="route-badge">{v.route_id}</span>
                    </td>
                    <td>
                      <span
                        className={`veh-status ${
                          v.status === 'IN_TRANSIT'
                            ? 'veh-status-transit'
                            : v.status === 'STOPPED'
                            ? 'veh-status-stopped'
                            : 'veh-status-idle'
                        }`}
                      >
                        <span className="status-indicator-dot" />
                        {v.status.replace('_', ' ')}
                      </span>
                    </td>
                    <td>
                      <span className="speed-meter">{v.speed_kmph.toFixed(1)} km/h</span>
                    </td>
                    <td>
                      <span className="coord-display">
                        {v.latitude.toFixed(4)}° N, {v.longitude.toFixed(4)}° E
                      </span>
                    </td>
                    <td style={{ color: 'var(--text-secondary)' }}>
                      {v.capacity} seats
                    </td>
                    <td>
                      <span className="sim-source-tag">{v.data_source}</span>
                    </td>
                  </tr>
                ))}
                {filteredVehicles.length === 0 && (
                  <tr>
                    <td colSpan={7} style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-muted)' }}>
                      No vehicles matching the selected filter.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>

        {/* System & Architecture Row */}
        <div className="grid-two-column">
          {/* Card: Backend Health Status */}
          <section className="card">
            <div className="card-header">
              <h2 className="card-title">Backend Health Status</h2>
              <div
                className={`status-pill ${
                  connectionState === 'connected'
                    ? 'status-online'
                    : connectionState === 'disconnected'
                    ? 'status-offline'
                    : 'status-checking'
                }`}
              >
                <span className="status-indicator-dot" />
                {connectionState === 'connected' && 'Online'}
                {connectionState === 'disconnected' && 'Offline'}
                {connectionState === 'checking' && 'Checking...'}
              </div>
            </div>

            <div className="kv-list">
              <div className="kv-item">
                <span className="kv-label">Endpoint</span>
                <span className="kv-value">http://localhost:8000/health</span>
              </div>
              <div className="kv-item">
                <span className="kv-label">Service</span>
                <span className="kv-value">{healthData?.service || 'rathniti-ai-api'}</span>
              </div>
              <div className="kv-item">
                <span className="kv-label">Data Mode</span>
                <span className="kv-value">{healthData?.mode || 'SIMULATED'}</span>
              </div>
              <div className="kv-item">
                <span className="kv-label">Version</span>
                <span className="kv-value">{healthData?.version || '0.2.0'}</span>
              </div>
              <div className="kv-item">
                <span className="kv-label">Last Ping</span>
                <span className="kv-value">{lastChecked}</span>
              </div>
            </div>

            {errorMessage && (
              <div style={{ color: '#fb7185', fontSize: '0.85rem', lineHeight: '1.4' }}>
                <strong>Troubleshooting:</strong> {errorMessage}. Make sure the FastAPI backend is running via{' '}
                <code>.venv\Scripts\uvicorn backend.main:app --reload</code> in PowerShell.
              </div>
            )}

            <button
              type="button"
              className="btn-primary"
              onClick={() => {
                checkHealth();
                fetchVehicles();
              }}
              disabled={connectionState === 'checking'}
            >
              {connectionState === 'checking' ? 'Pinging API...' : 'Recheck API & Fleet'}
            </button>
          </section>

          {/* Card: Roadmap Status */}
          <section className="card">
            <div className="card-header">
              <h2 className="card-title">Project Roadmap</h2>
              <span className="tag-badge">ZERO BUDGET ₹0</span>
            </div>

            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', lineHeight: '1.5' }}>
              Progressing through milestones in small, test-driven steps.
            </p>

            <ul className="roadmap-list">
              <li className="roadmap-item">
                <span className="roadmap-step-badge">M-1</span>
                <div>
                  <strong>Skeleton & Health Check</strong>
                  <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem', marginTop: '0.2rem' }}>
                    FastAPI server + React shell connected over local CORS.
                  </p>
                </div>
              </li>
              <li className="roadmap-item active">
                <span className="roadmap-step-badge">M-2.1</span>
                <div>
                  <strong>Lucknow Fleet & Hardened Validation (Active)</strong>
                  <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem', marginTop: '0.2rem' }}>
                    Five mock vehicles along Lucknow corridors with finite-numerical and boundary validation.
                  </p>
                </div>
              </li>
              <li className="roadmap-item">
                <span className="roadmap-step-badge">M-3</span>
                <div>
                  <strong>Map & Telemetry (Next)</strong>
                  <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem', marginTop: '0.2rem' }}>
                    Interactive Leaflet map with OpenStreetMap tiles and vehicle markers.
                  </p>
                </div>
              </li>
            </ul>
          </section>
        </div>
      </main>

      {/* Footer */}
      <footer className="app-footer">
        Rathniti AI — Fleet Visibility and Decision Support Prototype &bull; Local-First &bull; Advisory Only
      </footer>
    </div>
  );
}
