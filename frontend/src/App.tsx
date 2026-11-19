import { useState, useEffect, useCallback, useMemo } from 'react';
import './App.css';
import type {
  Vehicle,
  FleetResponse,
  Route,
  RouteListResponse,
  RouteDemand,
  DemandResponse,
  OptimizationResult,
  ChaloStatus,
  HealthResponse,
} from './types';
import UrbanMap from './components/UrbanMap';
import OptimizationPanel from './components/OptimizationPanel';
import DemandAnalytics from './components/DemandAnalytics';
import ChaloIntegrationCard from './components/ChaloIntegrationCard';
import FleetManagement from './components/FleetManagement';

type NavTab = 'overview' | 'map' | 'fleet' | 'optimization' | 'analytics' | 'chalo';
type ConnectionState = 'checking' | 'connected' | 'disconnected';

export default function App() {
  const [activeTab, setActiveTab] = useState<NavTab>('overview');
  const [connectionState, setConnectionState] = useState<ConnectionState>('checking');
  const [healthData, setHealthData] = useState<HealthResponse | null>(null);
  const [lastChecked, setLastChecked] = useState<string>('Never');

  // Core Data States
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [routes, setRoutes] = useState<Route[]>([]);
  const [demandList, setDemandList] = useState<RouteDemand[]>([]);
  const [optimizationResult, setOptimizationResult] = useState<OptimizationResult | null>(null);
  const [chaloStatus, setChaloStatus] = useState<ChaloStatus | null>(null);

  // Loading & Async Flags
  const [isFleetLoading, setIsFleetLoading] = useState<boolean>(false);
  const [isOptimizing, setIsOptimizing] = useState<boolean>(false);
  const [isApplying, setIsApplying] = useState<boolean>(false);
  const [isSyncing, setIsSyncing] = useState<boolean>(false);
  const [isSimulating, setIsSimulating] = useState<boolean>(false);
  const [isPeak, setIsPeak] = useState<boolean>(true);

  // Status Banners
  const [syncMessage, setSyncMessage] = useState<string | null>(null);
  const [applySuccessMessage, setApplySuccessMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // 1. Health check
  const checkHealth = useCallback(async () => {
    setConnectionState('checking');
    try {
      const res = await fetch('http://localhost:8000/health');
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: HealthResponse = await res.json();
      setHealthData(data);
      setConnectionState('connected');
      setLastChecked(new Date().toLocaleTimeString());
    } catch {
      setConnectionState('disconnected');
      setHealthData(null);
      setLastChecked(new Date().toLocaleTimeString());
    }
  }, []);

  // 2. Fetch fleet
  const fetchVehicles = useCallback(async () => {
    setIsFleetLoading(true);
    try {
      const res = await fetch('http://localhost:8000/vehicles');
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: FleetResponse = await res.json();
      setVehicles(data.vehicles);
    } catch (err: unknown) {
      if (err instanceof Error) setErrorMessage(err.message);
    } finally {
      setIsFleetLoading(false);
    }
  }, []);

  // 3. Fetch routes
  const fetchRoutes = useCallback(async () => {
    try {
      const res = await fetch('http://localhost:8000/routes');
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: RouteListResponse = await res.json();
      setRoutes(data.routes);
    } catch (err: unknown) {
      console.error('Failed to load routes', err);
    }
  }, []);

  // 4. Fetch demand
  const fetchDemand = useCallback(async (peak: boolean) => {
    try {
      const res = await fetch(`http://localhost:8000/demand?is_peak=${peak}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: DemandResponse = await res.json();
      setDemandList(data.routes_demand);
    } catch (err: unknown) {
      console.error('Failed to load demand', err);
    }
  }, []);

  // 5. Fetch Chalo status
  const fetchChaloStatus = useCallback(async () => {
    try {
      const res = await fetch('http://localhost:8000/chalo/status');
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: ChaloStatus = await res.json();
      setChaloStatus(data);
    } catch (err: unknown) {
      console.error('Failed to load Chalo status', err);
    }
  }, []);

  // 6. Run Optimization
  const handleRunOptimization = useCallback(async (peak: boolean) => {
    setIsOptimizing(true);
    setApplySuccessMessage(null);
    try {
      const res = await fetch(`http://localhost:8000/optimize?is_peak=${peak}`, {
        method: 'POST',
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: OptimizationResult = await res.json();
      setOptimizationResult(data);
    } catch (err: unknown) {
      console.error('Failed to run optimization', err);
    } finally {
      setIsOptimizing(false);
    }
  }, []);

  // 7. Apply optimization plan
  const handleApplyPlan = useCallback(async () => {
    setIsApplying(true);
    try {
      const res = await fetch(`http://localhost:8000/optimize/apply?is_peak=${isPeak}`, {
        method: 'POST',
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setApplySuccessMessage('Plan successfully applied! Idle bus RTH-104 mobilized to Corridor 101.');
      await fetchVehicles();
    } catch (err: unknown) {
      console.error('Failed to apply plan', err);
    } finally {
      setIsApplying(false);
    }
  }, [isPeak, fetchVehicles]);

  // 8. Chalo provider switch
  const handleSetChaloProvider = useCallback(async (provider: 'MOCK' | 'OFFICIAL_API') => {
    try {
      const res = await fetch(`http://localhost:8000/chalo/provider?provider=${provider}`, {
        method: 'POST',
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: ChaloStatus = await res.json();
      setChaloStatus(data);
      setSyncMessage(null);
    } catch (err: unknown) {
      console.error('Failed to set provider', err);
    }
  }, []);

  // 9. Chalo sync
  const handleSyncChalo = useCallback(async () => {
    setIsSyncing(true);
    setSyncMessage(null);
    try {
      const res = await fetch('http://localhost:8000/chalo/sync', {
        method: 'POST',
      });
      if (res.status === 403) {
        setSyncMessage('Sync blocked: Official enterprise credentials required to fetch live feed. Switched to safe fallback.');
        await fetchChaloStatus();
        return;
      }
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: FleetResponse = await res.json();
      setVehicles(data.vehicles);
      setSyncMessage('Successfully ingested normalized telemetry feed for 5 Lucknow transit buses.');
      await fetchChaloStatus();
    } catch (err: unknown) {
      if (err instanceof Error) setSyncMessage(`Sync failed: ${err.message}`);
    } finally {
      setIsSyncing(false);
    }
  }, [fetchChaloStatus]);

  // 10. Simulation tick
  const handleStepSimulation = useCallback(async () => {
    try {
      const res = await fetch('http://localhost:8000/simulation/tick', {
        method: 'POST',
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: FleetResponse = await res.json();
      setVehicles(data.vehicles);
    } catch (err: unknown) {
      console.error('Failed to step simulation', err);
    }
  }, []);

  // 11. Reset fleet
  const handleResetFleet = useCallback(async () => {
    try {
      const res = await fetch('http://localhost:8000/vehicles/reset', {
        method: 'POST',
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: FleetResponse = await res.json();
      setVehicles(data.vehicles);
      setApplySuccessMessage(null);
    } catch (err: unknown) {
      console.error('Failed to reset fleet', err);
    }
  }, []);

  // 12. Update vehicle
  const handleUpdateVehicle = useCallback(async (vehicleId: string, updates: Partial<Vehicle>) => {
    try {
      const res = await fetch(`http://localhost:8000/vehicles/${vehicleId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(updates),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      await fetchVehicles();
    } catch (err: unknown) {
      console.error('Failed to update vehicle', err);
    }
  }, [fetchVehicles]);

  // Initial load
  useEffect(() => {
    checkHealth();
    fetchVehicles();
    fetchRoutes();
    fetchDemand(true);
    fetchChaloStatus();
    handleRunOptimization(true);
  }, [checkHealth, fetchVehicles, fetchRoutes, fetchDemand, fetchChaloStatus, handleRunOptimization]);

  // Auto simulation ticker (every 2.5 seconds when active)
  useEffect(() => {
    if (!isSimulating) return;
    const interval = setInterval(() => {
      handleStepSimulation();
    }, 2500);
    return () => clearInterval(interval);
  }, [isSimulating, handleStepSimulation]);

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
            <h1 className="brand-title">Rathniti AI &mdash; Urban Mobility Intelligence</h1>
            <p className="brand-subtitle">
              Fleet management & optimization platform &bull; Lucknow Metropolitan Transit
            </p>
          </div>
        </div>
        <div className="header-meta">
          <span className="tag-badge royal-badge">PROTOTYPE 2026</span>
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
            {connectionState === 'connected' ? 'SQLite Online' : connectionState === 'disconnected' ? 'Offline' : 'Connecting'}
          </div>
        </div>
      </header>

      {/* Persistent Safety Notice */}
      <div className="simulation-banner" role="alert">
        <span className="banner-pill">SIMULATED DATA ONLY</span>
        <span className="banner-text">
          All coordinates, telemetry, passenger loads, and headway metrics are synthetic simulation records for Lucknow.
          Zero live vehicle dispatch &bull; Zero emergency services &bull; Zero paid APIs.
        </span>
      </div>

      {errorMessage && (
        <div className="error-banner" style={{ margin: '0.5rem 1.75rem 0' }} role="alert">
          <span>⚠️</span>
          <span>{errorMessage}</span>
        </div>
      )}

      {/* Main Layout with Sidebar Navigation */}
      <div className="layout-body">
        {/* Sidebar */}
        <aside className="sidebar">
          <div className="sidebar-section-title">PLATFORM NAVIGATION</div>
          <nav className="sidebar-nav">
            <button
              type="button"
              className={`nav-item ${activeTab === 'overview' ? 'active' : ''}`}
              onClick={() => setActiveTab('overview')}
            >
              <span className="nav-icon">📊</span>
              <span>Overview & Fleet</span>
            </button>

            <button
              type="button"
              className={`nav-item ${activeTab === 'map' ? 'active' : ''}`}
              onClick={() => setActiveTab('map')}
            >
              <span className="nav-icon">🗺️</span>
              <span>Urban Mobility Map</span>
            </button>

            <button
              type="button"
              className={`nav-item ${activeTab === 'optimization' ? 'active' : ''}`}
              onClick={() => setActiveTab('optimization')}
            >
              <span className="nav-icon">⚡</span>
              <span>Fleet Optimization</span>
            </button>

            <button
              type="button"
              className={`nav-item ${activeTab === 'analytics' ? 'active' : ''}`}
              onClick={() => setActiveTab('analytics')}
            >
              <span className="nav-icon">📈</span>
              <span>Demand & Emissions</span>
            </button>

            <button
              type="button"
              className={`nav-item ${activeTab === 'chalo' ? 'active' : ''}`}
              onClick={() => setActiveTab('chalo')}
            >
              <span className="nav-icon">🔌</span>
              <span>Chalo Integration</span>
            </button>

            <button
              type="button"
              className={`nav-item ${activeTab === 'fleet' ? 'active' : ''}`}
              onClick={() => setActiveTab('fleet')}
            >
              <span className="nav-icon">🚌</span>
              <span>Vehicle Dispatch</span>
            </button>
          </nav>

          {/* Quick System Info in Sidebar */}
          <div className="sidebar-footer-card">
            <div style={{ fontSize: '0.75rem', color: '#94a3b8', fontWeight: 'bold', textTransform: 'uppercase' }}>
              System Integrity
            </div>
            <div style={{ fontSize: '0.8rem', color: '#f8fafc', marginTop: '0.2rem' }}>
              DB: SQLite ({healthData?.persistence || 'Persistent'})
            </div>
            <div style={{ fontSize: '0.8rem', color: '#f8fafc' }}>
              Corridors: {routes.length} Monitored
            </div>
            <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '0.3rem' }}>
              Ping: {lastChecked}
            </div>
          </div>
        </aside>

        {/* Primary Main Content Area */}
        <main className="content-area">
          {/* OVERVIEW TAB */}
          {activeTab === 'overview' && (
            <div className="tab-pane">
              {/* Fleet KPI Summary Cards */}
              <div className="fleet-stats-grid">
                <div className="stat-card">
                  <span className="stat-label">Total Fleet</span>
                  <span className="stat-value">{fleetStats.total}</span>
                  <span style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '0.2rem' }}>
                    RTH-101 to RTH-105
                  </span>
                </div>
                <div className="stat-card">
                  <span className="stat-label">In Transit</span>
                  <span className="stat-value" style={{ color: '#10b981' }}>
                    {fleetStats.inTransit}
                  </span>
                  <span style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '0.2rem' }}>
                    Serving Lucknow corridors
                  </span>
                </div>
                <div className="stat-card">
                  <span className="stat-label">Stopped at Stop</span>
                  <span className="stat-value" style={{ color: '#f59e0b' }}>
                    {fleetStats.stopped}
                  </span>
                  <span style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '0.2rem' }}>
                    Boarding passengers
                  </span>
                </div>
                <div className="stat-card">
                  <span className="stat-label">Idle / Depot</span>
                  <span className="stat-value" style={{ color: '#94a3b8' }}>
                    {fleetStats.idle}
                  </span>
                  <span style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '0.2rem' }}>
                    Available for reallocation
                  </span>
                </div>
              </div>

              {/* Map Preview */}
              <div style={{ marginTop: '1.5rem' }}>
                <UrbanMap
                  vehicles={vehicles}
                  routes={routes}
                  onStepSimulation={handleStepSimulation}
                  onResetFleet={handleResetFleet}
                  isSimulating={isSimulating}
                  onToggleAutoSim={() => setIsSimulating(!isSimulating)}
                />
              </div>

              {/* Optimization Preview */}
              <div style={{ marginTop: '1.5rem' }}>
                <OptimizationPanel
                  optimizationResult={optimizationResult}
                  onRunOptimization={handleRunOptimization}
                  onApplyPlan={handleApplyPlan}
                  isOptimizing={isOptimizing}
                  isApplying={isApplying}
                  isPeak={isPeak}
                  onTogglePeak={(peak) => {
                    setIsPeak(peak);
                    fetchDemand(peak);
                    handleRunOptimization(peak);
                  }}
                  applySuccessMessage={applySuccessMessage}
                />
              </div>

              {/* Chalo Integration Card */}
              <div style={{ marginTop: '1.5rem' }}>
                <ChaloIntegrationCard
                  status={chaloStatus}
                  onSetProvider={handleSetChaloProvider}
                  onSyncTelemetry={handleSyncChalo}
                  isSyncing={isSyncing}
                  syncMessage={syncMessage}
                />
              </div>
            </div>
          )}

          {/* MAP TAB */}
          {activeTab === 'map' && (
            <div className="tab-pane">
              <UrbanMap
                vehicles={vehicles}
                routes={routes}
                onStepSimulation={handleStepSimulation}
                onResetFleet={handleResetFleet}
                isSimulating={isSimulating}
                onToggleAutoSim={() => setIsSimulating(!isSimulating)}
              />
            </div>
          )}

          {/* OPTIMIZATION TAB */}
          {activeTab === 'optimization' && (
            <div className="tab-pane">
              <OptimizationPanel
                optimizationResult={optimizationResult}
                onRunOptimization={handleRunOptimization}
                onApplyPlan={handleApplyPlan}
                isOptimizing={isOptimizing}
                isApplying={isApplying}
                isPeak={isPeak}
                onTogglePeak={(peak) => {
                  setIsPeak(peak);
                  fetchDemand(peak);
                  handleRunOptimization(peak);
                }}
                applySuccessMessage={applySuccessMessage}
              />
            </div>
          )}

          {/* ANALYTICS TAB */}
          {activeTab === 'analytics' && (
            <div className="tab-pane">
              <DemandAnalytics
                vehicles={vehicles}
                demandList={demandList}
                optimizationResult={optimizationResult}
              />
            </div>
          )}

          {/* CHALO TAB */}
          {activeTab === 'chalo' && (
            <div className="tab-pane">
              <ChaloIntegrationCard
                status={chaloStatus}
                onSetProvider={handleSetChaloProvider}
                onSyncTelemetry={handleSyncChalo}
                isSyncing={isSyncing}
                syncMessage={syncMessage}
              />
            </div>
          )}

          {/* FLEET MANAGEMENT TAB */}
          {activeTab === 'fleet' && (
            <div className="tab-pane">
              <FleetManagement
                vehicles={vehicles}
                routes={routes}
                onUpdateVehicle={handleUpdateVehicle}
                onRefresh={fetchVehicles}
                isLoading={isFleetLoading}
              />
            </div>
          )}
        </main>
      </div>

      {/* Footer */}
      <footer className="app-footer">
        Rathniti AI &mdash; Urban Public Transport Intelligence Prototype &bull; Local-First &bull; SQLite Persistence &bull; Advisory Decision Support
      </footer>
    </div>
  );
}
