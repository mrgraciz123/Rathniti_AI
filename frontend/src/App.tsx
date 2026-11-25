import { useState, useEffect, useCallback } from 'react';
import './App.css';
import { API_BASE_URL } from './apiConfig';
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
import {
  Home,
  Compass,
  Route as RouteIcon,
  Radio,
  User,
  Leaf,
  LayoutDashboard,
  Map as MapIcon,
  Bus,
  Zap,
  BarChart3,
  Database,
  Monitor,
} from 'lucide-react';
import { PageContainer, PageHeader, StatusBadge } from './components/ui/LayoutPrimitives';
import MapPanel from './components/ui/MapPanel';

// Passenger Screens
import PassengerHome from './components/passenger/PassengerHome';
import Explore from './components/passenger/Explore';
import JourneyPlanner from './components/passenger/JourneyPlanner';
import LiveBusTracking from './components/passenger/LiveBusTracking';
import MyMobility from './components/passenger/MyMobility';
import HaritSafar from './components/passenger/HaritSafar';

// Operator Screens
import OperatorOverview from './components/operator/OperatorOverview';
import LiveFleet from './components/operator/LiveFleet';
import OptimizationPanel from './components/OptimizationPanel';
import DemandAnalytics from './components/DemandAnalytics';
import Sustainability from './components/operator/Sustainability';
import DataSources from './components/operator/DataSources';
import type { SyncNotification } from './components/ChaloIntegrationCard';

type AppRole = 'passenger' | 'operator';
type OperatorTab =
  | 'overview'
  | 'map'
  | 'fleet'
  | 'optimization'
  | 'analytics'
  | 'sustainability'
  | 'sources';
type PassengerTab = 'home' | 'explore' | 'plan' | 'track' | 'mobility' | 'harit';
type ConnectionState = 'checking' | 'connected' | 'disconnected';

const LOCAL_STORAGE_KEY = 'rathniti_user_mobility_v1';

const DEFAULT_USER_SAVED: UserSavedData = {
  savedRoutes: [],
  recentSearches: [],
  preferredNotifyMin: 5,
  preferDirectOnly: false,
};

export default function App() {
  const [appRole, setAppRole] = useState<AppRole>('passenger');
  const [operatorTab, setOperatorTab] = useState<OperatorTab>('overview');
  const [passengerTab, setPassengerTab] = useState<PassengerTab>('home');

  // System & Data Availability State (explicitly separated)
  const [connectionState, setConnectionState] = useState<ConnectionState>('checking');
  const [healthData, setHealthData] = useState<HealthResponse | null>(null);
  const [lastChecked, setLastChecked] = useState<string>('Never');
  const [vehiclesUnavailable, setVehiclesUnavailable] = useState<boolean>(false);

  // Mobility Data
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [routes, setRoutes] = useState<Route[]>([]);
  const [demandList, setDemandList] = useState<RouteDemand[]>([]);
  const [optimizationResult, setOptimizationResult] = useState<OptimizationResult | null>(null);
  const [chaloStatus, setChaloStatus] = useState<ChaloStatus | null>(null);

  // Passenger State
  const [nearbyStops, setNearbyStops] = useState<NearbyStop[]>([]);
  const [nearbyBuses, setNearbyBuses] = useState<NearbyBus[]>([]);
  const [alerts, setAlerts] = useState<ServiceAlert[]>([]);
  const [selectedVehicleId, setSelectedVehicleId] = useState<string | null>(null);
  const [plannerOrigin, setPlannerOrigin] = useState<string>('Charbagh Station');
  const [plannerDestination, setPlannerDestination] = useState<string>('Munshi Pulia');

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
  const [syncNotification, setSyncNotification] = useState<SyncNotification | null>(null);
  const [applySuccessMessage, setApplySuccessMessage] = useState<string | null>(null);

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

  const checkHealth = useCallback(async () => {
    setConnectionState('checking');
    try {
      const res = await fetch(`${API_BASE_URL}/api/health`);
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

  const fetchVehicles = useCallback(async () => {
    setIsFleetLoading(true);
    try {
      const res = await fetch(`${API_BASE_URL}/api/vehicles`);
      if (res.status === 503) {
        setVehicles([]);
        setVehiclesUnavailable(true);
        return;
      }
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: FleetResponse = await res.json();
      setVehicles(data.vehicles || []);
      setVehiclesUnavailable(false);
    } catch {
      setVehiclesUnavailable(true);
    } finally {
      setIsFleetLoading(false);
    }
  }, []);

  const fetchRoutes = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/routes`);
      if (!res.ok) {
        setRoutes([]);
        return;
      }
      const data: RouteListResponse = await res.json();
      setRoutes(data.routes || []);
    } catch {
      setRoutes([]);
    }
  }, []);

  const fetchDemand = useCallback(async (peak: boolean) => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/demand?is_peak=${peak}`);
      if (!res.ok) {
        setDemandList([]);
        return;
      }
      const data: DemandResponse = await res.json();
      setDemandList(data.routes_demand || []);
    } catch {
      setDemandList([]);
    }
  }, []);

  const fetchChaloStatus = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/chalo/status`);
      if (!res.ok) return;
      const data: ChaloStatus = await res.json();
      setChaloStatus(data);
    } catch {
      // Non-fatal
    }
  }, []);

  const fetchNearby = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/passenger/nearby`);
      if (!res.ok) {
        setNearbyStops([]);
        setNearbyBuses([]);
        return;
      }
      const data: NearbyResponse = await res.json();
      setNearbyStops(data.nearby_stops || []);
      setNearbyBuses(data.nearby_buses || []);
    } catch {
      setNearbyStops([]);
      setNearbyBuses([]);
    }
  }, []);

  const fetchAlerts = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/passenger/alerts`);
      if (!res.ok) {
        setAlerts([]);
        return;
      }
      const data: AlertsResponse = await res.json();
      setAlerts(data.alerts || []);
    } catch {
      setAlerts([]);
    }
  }, []);

  const handleRunOptimization = useCallback(async (peak: boolean) => {
    setIsOptimizing(true);
    setApplySuccessMessage(null);
    try {
      const res = await fetch(`${API_BASE_URL}/api/optimize?is_peak=${peak}`, { method: 'POST' });
      if (!res.ok) {
        setOptimizationResult(null);
        return;
      }
      const data: OptimizationResult = await res.json();
      setOptimizationResult(data);
    } catch {
      setOptimizationResult(null);
    } finally {
      setIsOptimizing(false);
    }
  }, []);

  const handleApplyPlan = useCallback(async () => {
    setIsApplying(true);
    try {
      const res = await fetch(`${API_BASE_URL}/api/optimize/apply?is_peak=${isPeak}`, {
        method: 'POST',
      });
      if (!res.ok) return;
      setApplySuccessMessage('Advisory assignments applied to local SQLite simulation fleet.');
      await fetchVehicles();
      await fetchNearby();
    } finally {
      setIsApplying(false);
    }
  }, [isPeak, fetchVehicles, fetchNearby]);

  const handleSetChaloProvider = useCallback(async (provider: 'MOCK' | 'OFFICIAL_API') => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/chalo/provider?provider=${provider}`, {
        method: 'POST',
      });
      if (!res.ok) return;
      const data: ChaloStatus = await res.json();
      setChaloStatus(data);
      setSyncNotification(null);
    } catch {
      // Non-fatal
    }
  }, []);

  const handleSyncChalo = useCallback(async () => {
    setIsSyncing(true);
    setSyncNotification(null);
    try {
      const res = await fetch(`${API_BASE_URL}/api/chalo/sync`, { method: 'POST' });
      if (res.status === 403) {
        setSyncNotification({
          type: 'error',
          text: 'Sync blocked: Official partner credentials required for live feeds.',
        });
        await fetchChaloStatus();
        return;
      }
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: FleetResponse = await res.json();
      setVehicles(data.vehicles || []);
      setSyncNotification({
        type: 'success',
        text: 'Telemetry normalized into local SQLite registry.',
      });
      await fetchChaloStatus();
      await fetchNearby();
    } catch (err: unknown) {
      setSyncNotification({
        type: 'error',
        text: err instanceof Error ? err.message : 'Sync failed.',
      });
    } finally {
      setIsSyncing(false);
    }
  }, [fetchChaloStatus, fetchNearby]);

  const handleStepSimulation = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/simulation/tick`, { method: 'POST' });
      if (!res.ok) return;
      const data: FleetResponse = await res.json();
      setVehicles(data.vehicles || []);
      fetchNearby();
    } catch {
      // Non-fatal
    }
  }, [fetchNearby]);

  const handleResetFleet = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/vehicles/reset`, { method: 'POST' });
      if (!res.ok) return;
      const data: FleetResponse = await res.json();
      setVehicles(data.vehicles || []);
      setApplySuccessMessage(null);
      fetchNearby();
    } catch {
      // Non-fatal
    }
  }, [fetchNearby]);

  const handleUpdateVehicle = useCallback(
    async (vehicleId: string, updates: Partial<Vehicle>) => {
      try {
        const res = await fetch(`${API_BASE_URL}/api/vehicles/${vehicleId}`, {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(updates),
        });
        if (!res.ok) return;
        await fetchVehicles();
        await fetchNearby();
      } catch {
        // Non-fatal
      }
    },
    [fetchVehicles, fetchNearby]
  );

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

  useEffect(() => {
    if (!isSimulating) return;
    const interval = setInterval(() => {
      handleStepSimulation();
    }, 2500);
    return () => clearInterval(interval);
  }, [isSimulating, handleStepSimulation]);

  const productionView = !healthData || healthData.mode === 'production';
  const simulationAvailable = Boolean(healthData && healthData.mode !== 'production' && !vehiclesUnavailable);

  return (
    <div className="app-container">
      {/* Compact Brand & Mode Header */}
      <header className="app-header">
        <div className="brand-mark">
          <div className="brand-logo" aria-hidden="true">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
              <path d="M5 17L12 6L19 17" stroke="#315B46" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
              <circle cx="12" cy="6" r="2.2" fill="#E58A27" />
              <line x1="5" y1="20" x2="19" y2="20" stroke="#B69A6A" strokeWidth="1.6" strokeLinecap="round" />
            </svg>
          </div>
          <div>
            <h1 className="brand-name">Rathniti AI</h1>
            <p className="brand-tagline">Tehzeeb in Every Journey</p>
          </div>
        </div>

        <div className="role-switcher" role="tablist" aria-label="Application mode">
          <button
            type="button"
            role="tab"
            aria-selected={appRole === 'passenger'}
            className={`role-btn ${appRole === 'passenger' ? 'active' : ''}`}
            onClick={() => setAppRole('passenger')}
          >
            <User size={14} /> Safar
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={appRole === 'operator'}
            className={`role-btn ${appRole === 'operator' ? 'active' : ''}`}
            onClick={() => setAppRole('operator')}
          >
            <Monitor size={14} /> Sanchaalan
          </button>
        </div>

        <div className="header-right">
          <StatusBadge
            tone={
              connectionState === 'connected'
                ? 'green'
                : connectionState === 'disconnected'
                ? 'error'
                : 'gold'
            }
            dot
          >
            App: {connectionState === 'connected' ? 'Online' : connectionState === 'disconnected' ? 'Offline' : 'Checking'}
          </StatusBadge>
        </div>
      </header>

      {/* Compact Data & Simulation Status Strip (no raw 503 banners) */}
      <div className="status-strip" role="status">
        <div className="status-strip__left">
          <StatusBadge tone={healthData?.provider_connected ? 'green' : 'neutral'}>
            Live Feed: {healthData?.provider_connected ? 'Connected' : 'Unavailable'}
          </StatusBadge>
          <StatusBadge tone={simulationAvailable ? 'gold' : 'neutral'}>
            Simulation: {simulationAvailable ? 'Available (SIMULATED)' : 'Disabled in Production'}
          </StatusBadge>
          <span>
            {productionView
              ? 'No authorized live transport provider is connected; synthetic data is isolated.'
              : 'Development mode active: vehicle positions and ETAs are SIMULATED.'}
          </span>
        </div>
        <span className="mono" style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
          Checked {lastChecked}
        </span>
      </div>

      {/* =====================================================================
          PASSENGER EXPERIENCE — SAFAR
          ===================================================================== */}
      {appRole === 'passenger' && (
        <div className="passenger-shell">
          <nav className="passenger-top-nav" aria-label="Passenger navigation">
            {(
              [
                { key: 'home', label: 'Home', icon: <Home size={15} /> },
                { key: 'explore', label: 'Explore', icon: <Compass size={15} /> },
                { key: 'plan', label: 'Journey Plan', icon: <RouteIcon size={15} /> },
                { key: 'track', label: 'Live Track', icon: <Radio size={15} /> },
                {
                  key: 'mobility',
                  label: 'Meri Sawari',
                  icon: <User size={15} />,
                  badge: savedData.savedRoutes.length,
                },
                { key: 'harit', label: 'Harit Safar', icon: <Leaf size={15} /> },
              ] as const
            ).map((item) => (
              <button
                key={item.key}
                type="button"
                className={`p-nav-btn ${passengerTab === item.key ? 'active' : ''}`}
                onClick={() => setPassengerTab(item.key)}
              >
                {item.icon}
                <span>{item.label}</span>
                {'badge' in item && item.badge > 0 && (
                  <span className="badge-count">{item.badge}</span>
                )}
              </button>
            ))}
          </nav>

          <main className="passenger-main">
            {passengerTab === 'home' && (
              <PassengerHome
                nearbyStops={nearbyStops}
                nearbyBuses={nearbyBuses}
                alerts={alerts}
                routes={routes}
                vehicles={vehicles}
                onSelectBus={(vid) => {
                  setSelectedVehicleId(vid);
                  setPassengerTab('track');
                }}
                onNavigateTab={setPassengerTab}
                onQuickPlan={(orig, dest) => {
                  setPlannerOrigin(orig);
                  setPlannerDestination(dest);
                  setPassengerTab('plan');
                }}
                isProduction={productionView}
              />
            )}

            {passengerTab === 'explore' && (
              <Explore
                nearbyStops={nearbyStops}
                routes={routes}
                vehicles={vehicles}
                isProduction={productionView}
                onPlanToStop={(stopName) => {
                  setPlannerDestination(stopName);
                  setPassengerTab('plan');
                }}
              />
            )}

            {passengerTab === 'plan' && (
              <JourneyPlanner
                initialOrigin={plannerOrigin}
                initialDestination={plannerDestination}
                routes={routes}
                onTrackBus={(rId) => {
                  const bus = vehicles.find((v) => v.route_id === rId);
                  if (bus) setSelectedVehicleId(bus.vehicle_id);
                  setPassengerTab('track');
                }}
                onSaveRoute={toggleSaveRoute}
                isRouteSaved={isRouteSaved}
                isProduction={productionView}
              />
            )}

            {passengerTab === 'track' && (
              <LiveBusTracking
                vehicles={vehicles}
                routes={routes}
                selectedVehicleId={selectedVehicleId}
                onSelectVehicle={setSelectedVehicleId}
                onSaveRoute={toggleSaveRoute}
                isRouteSaved={isRouteSaved}
                isProduction={productionView}
                lastUpdated={lastChecked}
                vehiclesUnavailable={vehiclesUnavailable}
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

            {passengerTab === 'harit' && <HaritSafar />}
          </main>

          <nav className="mobile-bottom-bar" aria-label="Mobile passenger navigation">
            {(
              [
                { key: 'home', label: 'Home', icon: <Home size={18} /> },
                { key: 'explore', label: 'Explore', icon: <Compass size={18} /> },
                { key: 'plan', label: 'Plan', icon: <RouteIcon size={18} /> },
                { key: 'track', label: 'Track', icon: <Radio size={18} /> },
                { key: 'mobility', label: 'Sawari', icon: <User size={18} /> },
                { key: 'harit', label: 'Harit', icon: <Leaf size={18} /> },
              ] as const
            ).map((item) => (
              <button
                key={item.key}
                type="button"
                className={`mob-btn ${passengerTab === item.key ? 'active' : ''}`}
                onClick={() => setPassengerTab(item.key)}
              >
                {item.icon}
                <span>{item.label}</span>
              </button>
            ))}
          </nav>
        </div>
      )}

      {/* =====================================================================
          OPERATOR EXPERIENCE — SANCHAALAN
          ===================================================================== */}
      {appRole === 'operator' && (
        <div className="operator-shell">
          <aside className="operator-sidebar">
            <div className="op-sidebar-label">Sanchaalan Suite</div>
            <nav className="op-sidebar-nav" aria-label="Operator navigation">
              {(
                [
                  { key: 'overview', label: 'Overview', icon: <LayoutDashboard size={16} /> },
                  { key: 'map', label: 'Network Map', icon: <MapIcon size={16} /> },
                  { key: 'fleet', label: 'Live Fleet', icon: <Bus size={16} /> },
                  { key: 'optimization', label: 'Optimisation', icon: <Zap size={16} /> },
                  { key: 'analytics', label: 'Route Analytics', icon: <BarChart3 size={16} /> },
                  { key: 'sustainability', label: 'Sustainability', icon: <Leaf size={16} /> },
                  { key: 'sources', label: 'Data & Sources', icon: <Database size={16} /> },
                ] as const
              ).map((item) => (
                <button
                  key={item.key}
                  type="button"
                  className={`op-nav-item ${operatorTab === item.key ? 'active' : ''}`}
                  onClick={() => setOperatorTab(item.key)}
                >
                  {item.icon}
                  <span>{item.label}</span>
                </button>
              ))}
            </nav>

            <div className="op-sidebar-footer">
              <strong style={{ color: 'var(--deep-slate)' }}>System Runtime</strong>
              <span>Mode: {healthData?.mode || 'production'}</span>
              <span>DB: SQLite ({healthData?.persistence || 'Local'})</span>
              <span>Corridors: {routes.length}</span>
            </div>
          </aside>

          <main className="operator-main">
            {operatorTab === 'overview' && (
              <OperatorOverview
                vehicles={vehicles}
                routes={routes}
                demandList={demandList}
                alerts={alerts}
                isSimulating={isSimulating}
                onToggleAutoSim={() => setIsSimulating(!isSimulating)}
                onStepSimulation={handleStepSimulation}
                onResetFleet={handleResetFleet}
                isProduction={productionView}
              />
            )}

            {operatorTab === 'map' && (
              <PageContainer>
                <PageHeader
                  title="Lucknow Network Map"
                  subtitle="Corridor geometry, boarding stops, and vehicle positions"
                />
                <MapPanel
                  routes={routes}
                  vehicles={vehicles}
                  allowSimulation={!productionView}
                  height={580}
                  footerLeft={
                    <span>
                      {routes.length} corridors · {vehicles.length} vehicles
                    </span>
                  }
                  footerRight={
                    <StatusBadge tone={productionView ? 'gold' : 'saffron'}>
                      {productionView ? 'LIVE FEED UNAVAILABLE' : 'SIMULATED'}
                    </StatusBadge>
                  }
                />
              </PageContainer>
            )}

            {operatorTab === 'fleet' && (
              <LiveFleet
                vehicles={vehicles}
                routes={routes}
                onUpdateVehicle={handleUpdateVehicle}
                onRefresh={fetchVehicles}
                isLoading={isFleetLoading}
                isProduction={productionView}
              />
            )}

            {operatorTab === 'optimization' && (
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
                isProduction={productionView}
              />
            )}

            {operatorTab === 'analytics' && (
              <DemandAnalytics
                vehicles={vehicles}
                demandList={demandList}
                optimizationResult={optimizationResult}
                isProduction={productionView}
              />
            )}

            {operatorTab === 'sustainability' && (
              <Sustainability
                optimizationResult={optimizationResult}
                vehicles={vehicles}
                isProduction={productionView}
              />
            )}

            {operatorTab === 'sources' && (
              <DataSources
                chaloStatus={chaloStatus}
                onSetProvider={handleSetChaloProvider}
                onSyncTelemetry={handleSyncChalo}
                isSyncing={isSyncing}
                syncNotification={syncNotification}
                isProduction={productionView}
              />
            )}
          </main>
        </div>
      )}

      <footer className="app-footer">
        <span>Rathniti AI — Lucknow Urban Mobility Intelligence</span>
        <span>Map data &copy; OpenStreetMap contributors · Simulated data explicitly labelled</span>
      </footer>
    </div>
  );
}
