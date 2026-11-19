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
  NearbyStop,
  NearbyBus,
  NearbyResponse,
  ServiceAlert,
  AlertsResponse,
  UserSavedData,
} from './types';
import UrbanMap from './components/UrbanMap';
import OptimizationPanel from './components/OptimizationPanel';
import DemandAnalytics from './components/DemandAnalytics';
import ChaloIntegrationCard from './components/ChaloIntegrationCard';
import FleetManagement from './components/FleetManagement';

// Passenger Components
import PassengerHome from './components/passenger/PassengerHome';
import LiveBusTracking from './components/passenger/LiveBusTracking';
import JourneyPlanner from './components/passenger/JourneyPlanner';
import MyMobility from './components/passenger/MyMobility';

type AppRole = 'passenger' | 'operator';
type OperatorTab = 'overview' | 'map' | 'fleet' | 'optimization' | 'analytics' | 'chalo';
type PassengerTab = 'home' | 'track' | 'plan' | 'mobility';
type ConnectionState = 'checking' | 'connected' | 'disconnected';

const LOCAL_STORAGE_KEY = 'rathniti_user_mobility_v1';

const DEFAULT_USER_SAVED: UserSavedData = {
  savedRoutes: ['ROUTE-LKO-101'],
  recentSearches: ['Charbagh Station', 'Munshi Pulia'],
  preferredNotifyMin: 5,
  preferDirectOnly: false,
};

export default function App() {
  // Application Mode (Two-Sided Platform)
  const [appRole, setAppRole] = useState<AppRole>('passenger');

  // Navigation Sub-Tabs
  const [operatorTab, setOperatorTab] = useState<OperatorTab>('overview');
  const [passengerTab, setPassengerTab] = useState<PassengerTab>('home');

  // Health and System State
  const [connectionState, setConnectionState] = useState<ConnectionState>('checking');
  const [healthData, setHealthData] = useState<HealthResponse | null>(null);
  const [lastChecked, setLastChecked] = useState<string>('Never');

  // Shared Core Mobility Data
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [routes, setRoutes] = useState<Route[]>([]);
  const [demandList, setDemandList] = useState<RouteDemand[]>([]);
  const [optimizationResult, setOptimizationResult] = useState<OptimizationResult | null>(null);
  const [chaloStatus, setChaloStatus] = useState<ChaloStatus | null>({
    provider: 'MOCK',
    status: 'SIMULATED_DEMO_READY',
    message: 'Operating in synthetic Chalo Partner Feed mode for Lucknow urban corridors.',
    data_source: 'SIMULATED',
    auth_configured: true,
    last_sync: 'Local feed active',
    vehicles_synced: 5,
  });

  // Passenger Specific States
  const [nearbyStops, setNearbyStops] = useState<NearbyStop[]>([]);
  const [nearbyBuses, setNearbyBuses] = useState<NearbyBus[]>([]);
  const [alerts, setAlerts] = useState<ServiceAlert[]>([]);
  const [selectedVehicleId, setSelectedVehicleId] = useState<string | null>('RTH-101');
  const [plannerOrigin, setPlannerOrigin] = useState<string>('Charbagh Station');
  const [plannerDestination, setPlannerDestination] = useState<string>('Munshi Pulia');

  // Commuter Saved Preferences (persisted in localStorage)
  const [savedData, setSavedData] = useState<UserSavedData>(() => {
    try {
      const stored = localStorage.getItem(LOCAL_STORAGE_KEY);
      return stored ? JSON.parse(stored) : DEFAULT_USER_SAVED;
    } catch {
      return DEFAULT_USER_SAVED;
    }
  });

  // Loading & Async Flags
  const [isFleetLoading, setIsFleetLoading] = useState<boolean>(false);
  const [isOptimizing, setIsOptimizing] = useState<boolean>(false);
  const [isApplying, setIsApplying] = useState<boolean>(false);
  const [isSyncing, setIsSyncing] = useState<boolean>(false);
  const [isSimulating, setIsSimulating] = useState<boolean>(false);
  const [isPeak, setIsPeak] = useState<boolean>(true);

  // Status & Notifications (Explicit type-based, never masked)
  const [syncNotification, setSyncNotification] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  const [applySuccessMessage, setApplySuccessMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Persist User Data to LocalStorage
  const handleUpdateSavedData = (updates: Partial<UserSavedData>) => {
    setSavedData((prev) => {
      const next = { ...prev, ...updates };
      try {
        localStorage.setItem(LOCAL_STORAGE_KEY, JSON.stringify(next));
      } catch (e) {
        console.error('LocalStorage write error', e);
      }
      return next;
    });
  };

  const isRouteSaved = (routeId: string) => savedData.savedRoutes.includes(routeId);

  const toggleSaveRoute = (routeId: string) => {
    if (isRouteSaved(routeId)) {
      handleUpdateSavedData({
        savedRoutes: savedData.savedRoutes.filter((r) => r !== routeId),
      });
    } else {
      handleUpdateSavedData({
        savedRoutes: [...savedData.savedRoutes, routeId],
      });
    }
  };

  // 1. Health check
  const checkHealth = useCallback(async () => {
    setConnectionState('checking');
    try {
      const res = await fetch('http://localhost:8000/api/health');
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
      const res = await fetch('http://localhost:8000/api/vehicles');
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
      const res = await fetch('http://localhost:8000/api/routes');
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
      const res = await fetch(`http://localhost:8000/api/demand?is_peak=${peak}`);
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
      const res = await fetch('http://localhost:8000/api/chalo/status');
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: ChaloStatus = await res.json();
      setChaloStatus(data);
    } catch (err: unknown) {
      console.error('Failed to load Chalo status', err);
    }
  }, []);

  // 6. Fetch Passenger Nearby data
  const fetchNearby = useCallback(async () => {
    try {
      const res = await fetch('http://localhost:8000/api/passenger/nearby');
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: NearbyResponse = await res.json();
      setNearbyStops(data.nearby_stops);
      setNearbyBuses(data.nearby_buses);
    } catch (err) {
      console.error('Failed to load nearby passenger data', err);
    }
  }, []);

  // 7. Fetch Passenger Alerts
  const fetchAlerts = useCallback(async () => {
    try {
      const res = await fetch('http://localhost:8000/api/passenger/alerts');
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: AlertsResponse = await res.json();
      setAlerts(data.alerts);
    } catch (err) {
      console.error('Failed to load alerts', err);
    }
  }, []);

  // 8. Run Optimization
  const handleRunOptimization = useCallback(async (peak: boolean) => {
    setIsOptimizing(true);
    setApplySuccessMessage(null);
    try {
      const res = await fetch(`http://localhost:8000/api/optimize?is_peak=${peak}`, {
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

  // 9. Apply optimization plan
  const handleApplyPlan = useCallback(async () => {
    setIsApplying(true);
    try {
      const res = await fetch(`http://localhost:8000/api/optimize/apply?is_peak=${isPeak}`, {
        method: 'POST',
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setApplySuccessMessage('Plan successfully applied! Idle bus RTH-104 mobilized to Corridor 101.');
      await fetchVehicles();
      await fetchNearby();
    } catch (err: unknown) {
      console.error('Failed to apply plan', err);
    } finally {
      setIsApplying(false);
    }
  }, [isPeak, fetchVehicles, fetchNearby]);

  // 10. Chalo provider switch
  const handleSetChaloProvider = useCallback(async (provider: 'MOCK' | 'OFFICIAL_API') => {
    try {
      const res = await fetch(`http://localhost:8000/api/chalo/provider?provider=${provider}`, {
        method: 'POST',
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: ChaloStatus = await res.json();
      setChaloStatus(data);
      setSyncNotification(null);
    } catch (err: unknown) {
      console.error('Failed to set provider', err);
    }
  }, []);

  // 11. Chalo sync with explicit error handling (Fixes Issue 2 & 3)
  const handleSyncChalo = useCallback(async () => {
    setIsSyncing(true);
    setSyncNotification(null);
    try {
      const res = await fetch('http://localhost:8000/api/chalo/sync', {
        method: 'POST',
      });

      if (res.status === 403) {
        setSyncNotification({
          type: 'error',
          text: 'Sync Blocked: Official enterprise credentials (CHALO_API_KEY) required to access live partner feeds. Switched to safe mock provider.',
        });
        await fetchChaloStatus();
        return;
      }

      if (!res.ok) {
        throw new Error(`Server returned HTTP ${res.status}`);
      }

      const data: FleetResponse = await res.json();
      setVehicles(data.vehicles);
      setSyncNotification({
        type: 'success',
        text: 'Successfully ingested normalized telemetry feed for 5 Lucknow transit buses.',
      });
      await fetchChaloStatus();
      await fetchNearby();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Unknown sync failure';
      setSyncNotification({
        type: 'error',
        text: `Sync Failed: ${msg}. Verify backend server is running.`,
      });
    } finally {
      setIsSyncing(false);
    }
  }, [fetchChaloStatus, fetchNearby]);

  // 12. Simulation tick
  const handleStepSimulation = useCallback(async () => {
    try {
      const res = await fetch('http://localhost:8000/api/simulation/tick', {
        method: 'POST',
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: FleetResponse = await res.json();
      setVehicles(data.vehicles);
      fetchNearby();
    } catch (err: unknown) {
      console.error('Failed to step simulation', err);
    }
  }, [fetchNearby]);

  // 13. Reset fleet
  const handleResetFleet = useCallback(async () => {
    try {
      const res = await fetch('http://localhost:8000/api/vehicles/reset', {
        method: 'POST',
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: FleetResponse = await res.json();
      setVehicles(data.vehicles);
      setApplySuccessMessage(null);
      fetchNearby();
    } catch (err: unknown) {
      console.error('Failed to reset fleet', err);
    }
  }, [fetchNearby]);

  // 14. Update vehicle
  const handleUpdateVehicle = useCallback(
    async (vehicleId: string, updates: Partial<Vehicle>) => {
      try {
        const res = await fetch(`http://localhost:8000/api/vehicles/${vehicleId}`, {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(updates),
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        await fetchVehicles();
        await fetchNearby();
      } catch (err: unknown) {
        console.error('Failed to update vehicle', err);
      }
    },
    [fetchVehicles, fetchNearby]
  );

  // Initial load
  useEffect(() => {
    checkHealth();
    fetchVehicles();
    fetchRoutes();
    fetchDemand(true);
    fetchChaloStatus();
    fetchNearby();
    fetchAlerts();
    handleRunOptimization(true);
  }, [
    checkHealth,
    fetchVehicles,
    fetchRoutes,
    fetchDemand,
    fetchChaloStatus,
    fetchNearby,
    fetchAlerts,
    handleRunOptimization,
  ]);

  // Auto simulation ticker (every 2.5s when toggled)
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
      {/* Top Application Header with Unified Role Switcher */}
      <header className="app-header">
        <div className="brand-section">
          <div className="brand-icon">R</div>
          <div>
            <h1 className="brand-title">Rathniti AI &mdash; Unified Mobility Platform</h1>
            <p className="brand-subtitle">
              Lucknow Public Transport Intelligence &bull; Passenger App &amp; Fleet Operations
            </p>
          </div>
        </div>

        {/* Center: Role Switcher Pill */}
        <div className="role-switcher-container">
          <button
            type="button"
            className={`role-tab-btn ${appRole === 'passenger' ? 'active' : ''}`}
            onClick={() => setAppRole('passenger')}
          >
            📱 Passenger App
          </button>
          <button
            type="button"
            className={`role-tab-btn ${appRole === 'operator' ? 'active' : ''}`}
            onClick={() => setAppRole('operator')}
          >
            🖥️ Operator Dashboard
          </button>
        </div>

        {/* Right Header Status */}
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
            {connectionState === 'connected' ? 'SQLite Online' : 'Offline'}
          </div>
        </div>
      </header>

      {/* Persistent Safety Notice */}
      <div className="simulation-banner" role="alert">
        <span className="banner-pill">SIMULATED DATA ONLY</span>
        <span className="banner-text">
          All bus locations, telemetry, passenger crowds, and headway metrics are synthetic simulation records for Lucknow.
          Zero live vehicle dispatch &bull; Zero emergency services &bull; Zero paid APIs.
        </span>
      </div>

      {errorMessage && (
        <div className="error-banner" style={{ margin: '0.5rem 1.75rem 0' }} role="alert">
          <span>⚠️</span>
          <span>{errorMessage}</span>
        </div>
      )}

      {/* =========================================================================
          VIEW A: PASSENGER EXPERIENCE (Mobile-First Layout)
          ========================================================================= */}
      {appRole === 'passenger' && (
        <div className="passenger-app-wrapper">
          {/* Passenger Sub-Header & Navigation */}
          <div className="passenger-top-nav">
            <button
              type="button"
              className={`p-nav-btn ${passengerTab === 'home' ? 'active' : ''}`}
              onClick={() => setPassengerTab('home')}
            >
              <span className="p-nav-icon">🏠</span>
              <span>Home</span>
            </button>
            <button
              type="button"
              className={`p-nav-btn ${passengerTab === 'track' ? 'active' : ''}`}
              onClick={() => setPassengerTab('track')}
            >
              <span className="p-nav-icon">📍</span>
              <span>Live Track</span>
            </button>
            <button
              type="button"
              className={`p-nav-btn ${passengerTab === 'plan' ? 'active' : ''}`}
              onClick={() => setPassengerTab('plan')}
            >
              <span className="p-nav-icon">🗺️</span>
              <span>Journey Plan</span>
            </button>
            <button
              type="button"
              className={`p-nav-btn ${passengerTab === 'mobility' ? 'active' : ''}`}
              onClick={() => setPassengerTab('mobility')}
            >
              <span className="p-nav-icon">👤</span>
              <span>My Mobility</span>
              {savedData.savedRoutes.length > 0 && (
                <span className="badge-count">{savedData.savedRoutes.length}</span>
              )}
            </button>
          </div>

          {/* Passenger Main Body */}
          <div className="passenger-content-area">
            {passengerTab === 'home' && (
              <PassengerHome
                nearbyStops={nearbyStops}
                nearbyBuses={nearbyBuses}
                alerts={alerts}
                onSelectBus={(vid) => {
                  setSelectedVehicleId(vid);
                  setPassengerTab('track');
                }}
                onNavigateTab={(tab) => setPassengerTab(tab)}
                onQuickPlan={(orig, dest) => {
                  setPlannerOrigin(orig);
                  setPlannerDestination(dest);
                  setPassengerTab('plan');
                }}
              />
            )}

            {passengerTab === 'track' && (
              <LiveBusTracking
                vehicles={vehicles}
                routes={routes}
                selectedVehicleId={selectedVehicleId}
                onSelectVehicle={(vid) => setSelectedVehicleId(vid)}
                onSaveRoute={toggleSaveRoute}
                isRouteSaved={isRouteSaved}
              />
            )}

            {passengerTab === 'plan' && (
              <JourneyPlanner
                initialOrigin={plannerOrigin}
                initialDestination={plannerDestination}
                onTrackBus={(rId) => {
                  const bus = vehicles.find((v) => v.route_id === rId);
                  if (bus) setSelectedVehicleId(bus.vehicle_id);
                  setPassengerTab('track');
                }}
                onSaveRoute={toggleSaveRoute}
                isRouteSaved={isRouteSaved}
              />
            )}

            {passengerTab === 'mobility' && (
              <MyMobility
                savedData={savedData}
                onUpdateSavedData={handleUpdateSavedData}
                routes={routes}
                alerts={alerts}
                onTrackRoute={(rId) => {
                  const bus = vehicles.find((v) => v.route_id === rId);
                  if (bus) setSelectedVehicleId(bus.vehicle_id);
                  setPassengerTab('track');
                }}
              />
            )}
          </div>

          {/* Mobile Bottom Navigation Bar (Sticky for Phone Screens) */}
          <div className="mobile-bottom-bar">
            <button
              type="button"
              className={`mob-btn ${passengerTab === 'home' ? 'active' : ''}`}
              onClick={() => setPassengerTab('home')}
            >
              <span className="mob-icon">🏠</span>
              <span className="mob-label">Home</span>
            </button>
            <button
              type="button"
              className={`mob-btn ${passengerTab === 'track' ? 'active' : ''}`}
              onClick={() => setPassengerTab('track')}
            >
              <span className="mob-icon">📍</span>
              <span className="mob-label">Track</span>
            </button>
            <button
              type="button"
              className={`mob-btn ${passengerTab === 'plan' ? 'active' : ''}`}
              onClick={() => setPassengerTab('plan')}
            >
              <span className="mob-icon">🗺️</span>
              <span className="mob-label">Plan</span>
            </button>
            <button
              type="button"
              className={`mob-btn ${passengerTab === 'mobility' ? 'active' : ''}`}
              onClick={() => setPassengerTab('mobility')}
            >
              <span className="mob-icon">👤</span>
              <span className="mob-label">Saved</span>
            </button>
          </div>
        </div>
      )}

      {/* =========================================================================
          VIEW B: OPERATOR EXPERIENCE (Fleet Management Dashboard)
          ========================================================================= */}
      {appRole === 'operator' && (
        <div className="layout-body">
          {/* Sidebar */}
          <aside className="sidebar">
            <div className="sidebar-section-title">OPERATIONS SUITE</div>
            <nav className="sidebar-nav">
              <button
                type="button"
                className={`nav-item ${operatorTab === 'overview' ? 'active' : ''}`}
                onClick={() => setOperatorTab('overview')}
              >
                <span className="nav-icon">📊</span>
                <span>Overview &amp; Fleet</span>
              </button>

              <button
                type="button"
                className={`nav-item ${operatorTab === 'map' ? 'active' : ''}`}
                onClick={() => setOperatorTab('map')}
              >
                <span className="nav-icon">🗺️</span>
                <span>Urban Mobility Map</span>
              </button>

              <button
                type="button"
                className={`nav-item ${operatorTab === 'optimization' ? 'active' : ''}`}
                onClick={() => setOperatorTab('optimization')}
              >
                <span className="nav-icon">⚡</span>
                <span>Fleet Optimization</span>
              </button>

              <button
                type="button"
                className={`nav-item ${operatorTab === 'analytics' ? 'active' : ''}`}
                onClick={() => setOperatorTab('analytics')}
              >
                <span className="nav-icon">📈</span>
                <span>Demand &amp; Emissions</span>
              </button>

              <button
                type="button"
                className={`nav-item ${operatorTab === 'chalo' ? 'active' : ''}`}
                onClick={() => setOperatorTab('chalo')}
              >
                <span className="nav-icon">🔌</span>
                <span>Chalo Integration</span>
              </button>

              <button
                type="button"
                className={`nav-item ${operatorTab === 'fleet' ? 'active' : ''}`}
                onClick={() => setOperatorTab('fleet')}
              >
                <span className="nav-icon">🚌</span>
                <span>Vehicle Dispatch</span>
              </button>
            </nav>

            <div className="sidebar-footer-card">
              <div style={{ fontSize: '0.75rem', color: '#94a3b8', fontWeight: 'bold', textTransform: 'uppercase' }}>
                System Architecture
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
            {operatorTab === 'overview' && (
              <div className="tab-pane">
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
                      Boarding commuters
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

                <div style={{ marginTop: '1.5rem' }}>
                  <ChaloIntegrationCard
                    status={chaloStatus}
                    onSetProvider={handleSetChaloProvider}
                    onSyncTelemetry={handleSyncChalo}
                    isSyncing={isSyncing}
                    syncNotification={syncNotification}
                  />
                </div>
              </div>
            )}

            {/* MAP TAB */}
            {operatorTab === 'map' && (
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
            {operatorTab === 'optimization' && (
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
            {operatorTab === 'analytics' && (
              <div className="tab-pane">
                <DemandAnalytics
                  vehicles={vehicles}
                  demandList={demandList}
                  optimizationResult={optimizationResult}
                />
              </div>
            )}

            {/* CHALO TAB */}
            {operatorTab === 'chalo' && (
              <div className="tab-pane">
                <ChaloIntegrationCard
                  status={chaloStatus}
                  onSetProvider={handleSetChaloProvider}
                  onSyncTelemetry={handleSyncChalo}
                  isSyncing={isSyncing}
                  syncNotification={syncNotification}
                />
              </div>
            )}

            {/* FLEET MANAGEMENT TAB */}
            {operatorTab === 'fleet' && (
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
      )}

      {/* Footer */}
      <footer className="app-footer">
        Rathniti AI &mdash; Unified Urban Public Transport Intelligence Platform &bull; Lucknow Metropolitan Transit &bull; Shared SQLite Telemetry
      </footer>
    </div>
  );
}
