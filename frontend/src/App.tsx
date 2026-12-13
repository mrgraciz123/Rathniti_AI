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
  SyncNotification,
  MultimodalJourneyCandidate,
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
  Bell,
  Menu,
  X,
  HelpCircle,
} from 'lucide-react';
import { PageContainer, PageHeader, StatusBadge } from './components/ui/LayoutPrimitives';
import MapPanel from './components/ui/MapPanel';
import { RumiDarwazaGoldIcon, SidebarGoldenSkyline } from './components/ui/LucknowIllustrations';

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
import HowItWorks from './components/operator/HowItWorks';

type AppRole = 'passenger' | 'operator';
type OperatorTab =
  | 'overview'
  | 'map'
  | 'fleet'
  | 'optimization'
  | 'analytics'
  | 'sustainability'
  | 'sources'
  | 'how-it-works';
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
  const [mobileMenuOpen, setMobileMenuOpen] = useState<boolean>(false);

  // System & Data Availability State
  const [connectionState, setConnectionState] = useState<ConnectionState>('checking');
  const [healthData, setHealthData] = useState<HealthResponse | null>(null);
  const [lastChecked, setLastChecked] = useState<string>('Never');
  const [vehiclesUnavailable, setVehiclesUnavailable] = useState<boolean>(false);
  const [apiError, setApiError] = useState<string | null>(null);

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
  const [plannedJourneys, setPlannedJourneys] = useState<MultimodalJourneyCandidate[]>([]);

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
      setApiError(null);
      setLastChecked(new Date().toLocaleTimeString());
    } catch (err: unknown) {
      setConnectionState('disconnected');
      setHealthData(null);
      setApiError(err instanceof Error ? `Backend unreachable: ${err.message}` : 'Unable to reach backend API.');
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
      if (!res.ok) throw new Error(`Vehicles API returned HTTP ${res.status}`);
      const data: FleetResponse = await res.json();
      setVehicles(data.vehicles || []);
      setVehiclesUnavailable(false);
    } catch (err: unknown) {
      setVehiclesUnavailable(true);
      setApiError(err instanceof Error ? err.message : 'Failed to load vehicle fleet.');
    } finally {
      setIsFleetLoading(false);
    }
  }, []);

  const fetchRoutes = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/routes`);
      if (res.status === 503) {
        setRoutes([]);
        return;
      }
      if (!res.ok) throw new Error(`Routes API returned HTTP ${res.status}`);
      const data: RouteListResponse = await res.json();
      setRoutes(data.routes || []);
    } catch (err: unknown) {
      setRoutes([]);
      setApiError(err instanceof Error ? err.message : 'Failed to load routes.');
    }
  }, []);

  const fetchDemand = useCallback(async (peak: boolean) => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/demand?is_peak=${peak}`);
      if (res.status === 503) {
        setDemandList([]);
        return;
      }
      if (!res.ok) throw new Error(`Demand API returned HTTP ${res.status}`);
      const data: DemandResponse = await res.json();
      setDemandList(data.routes_demand || []);
    } catch (err: unknown) {
      setDemandList([]);
      setApiError(err instanceof Error ? err.message : 'Failed to load demand data.');
    }
  }, []);

  const fetchChaloStatus = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/chalo/status`);
      if (res.status === 403 || res.status === 503) return;
      if (!res.ok) throw new Error(`Provider status API returned HTTP ${res.status}`);
      const data: ChaloStatus = await res.json();
      setChaloStatus(data);
    } catch (err: unknown) {
      setApiError(err instanceof Error ? err.message : 'Failed to load provider status.');
    }
  }, []);

  const fetchNearby = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/passenger/nearby`);
      if (res.status === 503) {
        setNearbyStops([]);
        setNearbyBuses([]);
        return;
      }
      if (!res.ok) throw new Error(`Nearby API returned HTTP ${res.status}`);
      const data: NearbyResponse = await res.json();
      setNearbyStops(data.nearby_stops || []);
      setNearbyBuses(data.nearby_buses || []);
    } catch (err: unknown) {
      setNearbyStops([]);
      setNearbyBuses([]);
      setApiError(err instanceof Error ? err.message : 'Failed to load nearby stops.');
    }
  }, []);

  const fetchAlerts = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/passenger/alerts`);
      if (res.status === 503) {
        setAlerts([]);
        return;
      }
      if (!res.ok) throw new Error(`Alerts API returned HTTP ${res.status}`);
      const data: AlertsResponse = await res.json();
      setAlerts(data.alerts || []);
    } catch (err: unknown) {
      setAlerts([]);
      setApiError(err instanceof Error ? err.message : 'Failed to load alerts.');
    }
  }, []);

  const handleRunOptimization = useCallback(async (peak: boolean) => {
    setIsOptimizing(true);
    setApplySuccessMessage(null);
    try {
      const res = await fetch(`${API_BASE_URL}/api/optimize?is_peak=${peak}`, { method: 'POST' });
      if (res.status === 503) {
        setOptimizationResult(null);
        return;
      }
      if (!res.ok) throw new Error(`Optimization API returned HTTP ${res.status}`);
      const data: OptimizationResult = await res.json();
      setOptimizationResult(data);
    } catch (err: unknown) {
      setOptimizationResult(null);
      setApiError(err instanceof Error ? err.message : 'Failed to run optimization.');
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
      if (res.status === 403) {
        setApiError('Demo mode is read-only: applying optimization assignments is disabled.');
        return;
      }
      if (!res.ok) throw new Error(`Apply plan failed with HTTP ${res.status}`);
      setApplySuccessMessage('Advisory assignments applied to local SQLite simulation fleet.');
      await fetchVehicles();
      await fetchNearby();
    } catch (err: unknown) {
      setApiError(err instanceof Error ? err.message : 'Failed to apply optimization plan.');
    } finally {
      setIsApplying(false);
    }
  }, [isPeak, fetchVehicles, fetchNearby]);

  const handleSetChaloProvider = useCallback(async (provider: 'MOCK' | 'OFFICIAL_API') => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/chalo/provider?provider=${provider}`, {
        method: 'POST',
      });
      if (res.status === 403) {
        setSyncNotification({ type: 'error', text: 'Demo mode is read-only: switching providers is disabled.' });
        return;
      }
      if (!res.ok) throw new Error(`Provider switch failed with HTTP ${res.status}`);
      const data: ChaloStatus = await res.json();
      setChaloStatus(data);
      setSyncNotification(null);
    } catch (err: unknown) {
      setSyncNotification({ type: 'error', text: err instanceof Error ? err.message : 'Failed to switch provider.' });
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
      if (!res.ok) throw new Error(`Simulation tick failed with HTTP ${res.status}`);
      const data: FleetResponse = await res.json();
      setVehicles(data.vehicles || []);
      fetchNearby();
    } catch (err: unknown) {
      setIsSimulating(false);
      setApiError(err instanceof Error ? err.message : 'Simulation step failed.');
    }
  }, [fetchNearby]);

  const handleResetFleet = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/vehicles/reset`, { method: 'POST' });
      if (res.status === 403) {
        setApiError('Demo mode is read-only: resetting the fleet is disabled.');
        return;
      }
      if (!res.ok) throw new Error(`Fleet reset failed with HTTP ${res.status}`);
      const data: FleetResponse = await res.json();
      setVehicles(data.vehicles || []);
      setApplySuccessMessage(null);
      fetchNearby();
    } catch (err: unknown) {
      setApiError(err instanceof Error ? err.message : 'Failed to reset fleet.');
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
        if (res.status === 403) {
          setApiError('Demo mode is read-only: editing vehicles is disabled.');
          return;
        }
        if (!res.ok) throw new Error(`Vehicle update failed with HTTP ${res.status}`);
        await fetchVehicles();
        await fetchNearby();
      } catch (err: unknown) {
        setApiError(err instanceof Error ? err.message : 'Failed to update vehicle.');
      }
    },
    [fetchVehicles, fetchNearby]
  );

  useEffect(() => {
    let active = true;
    void Promise.resolve().then(() => {
      if (!active) return;
      checkHealth();
      fetchVehicles();
      fetchRoutes();
      fetchDemand(true);
      fetchNearby();
      fetchAlerts();
      handleRunOptimization(true);
    });
    return () => {
      active = false;
    };
  }, [
    checkHealth,
    fetchVehicles,
    fetchRoutes,
    fetchDemand,
    fetchNearby,
    fetchAlerts,
    handleRunOptimization,
  ]);

  useEffect(() => {
    if (!healthData || healthData.mode === 'demo') return;
    let active = true;
    void Promise.resolve().then(() => {
      if (active) fetchChaloStatus();
    });
    return () => {
      active = false;
    };
  }, [healthData, fetchChaloStatus]);

  useEffect(() => {
    if (!isSimulating) return;
    const interval = setInterval(() => {
      handleStepSimulation();
    }, 2500);
    return () => clearInterval(interval);
  }, [isSimulating, handleStepSimulation]);

  const isDemoMode = healthData?.mode === 'demo';
  const productionView = healthData?.mode === 'production';
  const simulationAvailable = Boolean(healthData && healthData.mode !== 'production' && !vehiclesUnavailable);

  const passengerNavItems = [
    { key: 'home', label: 'Home', icon: <Home size={17} /> },
    { key: 'explore', label: 'Explore', icon: <Compass size={17} /> },
    { key: 'plan', label: 'Journey Plan', icon: <RouteIcon size={17} /> },
    { key: 'track', label: 'Track Bus', icon: <Radio size={17} /> },
    {
      key: 'mobility',
      label: 'Meri Sawari',
      icon: <User size={17} />,
      badge: savedData.savedRoutes.length,
    },
    { key: 'harit', label: 'Harit Safar', icon: <Leaf size={17} /> },
  ] as const;

  const operatorNavItems = [
    { key: 'overview', label: 'Overview', icon: <LayoutDashboard size={17} /> },
    { key: 'map', label: 'Network Map', icon: <MapIcon size={17} /> },
    { key: 'fleet', label: 'Simulated Fleet', icon: <Bus size={17} /> },
    { key: 'optimization', label: 'Optimisation', icon: <Zap size={17} /> },
    { key: 'analytics', label: 'Route Analytics', icon: <BarChart3 size={17} /> },
    { key: 'sustainability', label: 'Sustainability', icon: <Leaf size={17} /> },
    { key: 'sources', label: 'Data & Sources', icon: <Database size={17} /> },
    { key: 'how-it-works', label: 'How It Works', icon: <HelpCircle size={17} /> },
  ] as const;

  return (
    <div className="app-shell">
      {/* Mobile Drawer Backdrop */}
      <div
        className={`drawer-backdrop ${mobileMenuOpen ? 'is-open' : ''}`}
        onClick={() => setMobileMenuOpen(false)}
      />

      {/* =====================================================================
          PERMANENT LEFT SIDEBAR (Deep Midnight Navy — #172B40)
          ===================================================================== */}
      <aside className={`nawabi-sidebar ${mobileMenuOpen ? 'is-open' : ''}`} aria-label="Main navigation">
        {/* Sweeping Golden Decorative Ribbon */}
        <svg className="nawabi-sidebar__curve" viewBox="0 0 280 36" preserveAspectRatio="none" aria-hidden="true">
          <defs>
            <linearGradient id="sidebarGoldCurve" x1="0" y1="0" x2="280" y2="0" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#FBE5B2" stopOpacity="0.95" />
              <stop offset="55%" stopColor="#E58A27" stopOpacity="0.85" />
              <stop offset="100%" stopColor="#B69A6A" stopOpacity="0.2" />
            </linearGradient>
          </defs>
          <path d="M0 28 Q95 4 280 18 L280 24 Q95 10 0 33 Z" fill="url(#sidebarGoldCurve)" opacity="0.22" />
          <path d="M0 28 Q95 4 280 18" stroke="url(#sidebarGoldCurve)" strokeWidth="2" fill="none" />
        </svg>

        <div className="nawabi-sidebar__top">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div className="sidebar-brand">
              <div className="sidebar-brand__logo">
                <img src="/rathniti-logo.jpg" alt="Rathniti AI Logo" />
              </div>
              <div>
                <h1 className="sidebar-brand__name">Rathniti AI</h1>
                <p className="sidebar-brand__tagline">Tehzeeb in Every Journey</p>
              </div>
            </div>
            {mobileMenuOpen && (
              <button
                type="button"
                className="btn-ghost"
                style={{ color: '#fff', padding: 6 }}
                onClick={() => setMobileMenuOpen(false)}
                aria-label="Close navigation menu"
              >
                <X size={18} />
              </button>
            )}
          </div>

          <nav className="sidebar-nav-list">
            {appRole === 'passenger'
              ? passengerNavItems.map((item) => (
                  <button
                    key={item.key}
                    type="button"
                    className={`sidebar-nav-btn ${passengerTab === item.key ? 'active' : ''}`}
                    onClick={() => {
                      setPassengerTab(item.key);
                      setMobileMenuOpen(false);
                    }}
                  >
                    <span className="sidebar-nav-btn__left">
                      {item.icon}
                      <span>{item.label}</span>
                    </span>
                    {'badge' in item && item.badge > 0 && (
                      <span className="sidebar-nav-badge">{item.badge}</span>
                    )}
                  </button>
                ))
              : operatorNavItems.map((item) => (
                  <button
                    key={item.key}
                    type="button"
                    className={`sidebar-nav-btn ${operatorTab === item.key ? 'active' : ''}`}
                    onClick={() => {
                      setOperatorTab(item.key);
                      setMobileMenuOpen(false);
                    }}
                  >
                    <span className="sidebar-nav-btn__left">
                      {item.icon}
                      <span>{item.label}</span>
                    </span>
                  </button>
                ))}
          </nav>
        </div>

        {/* Bottom Lucknow Transit Network Identity + Golden Skyline */}
        <div className="sidebar-identity">
          <div className="sidebar-identity__card">
            <RumiDarwazaGoldIcon />
            <div>
              <div className="sidebar-identity__title">Lucknow Transit Network</div>
              <p className="sidebar-identity__meta">
                Public Bus Corridors<br />
                Planning &amp; Optimization
              </p>
            </div>
          </div>
          <div className="sidebar-skyline-wrap">
            <SidebarGoldenSkyline />
          </div>
        </div>
      </aside>

      {/* =====================================================================
          RIGHT WORKSPACE COLUMN
          ===================================================================== */}
      <div className="workspace-column">
        {/* Top Utility Bar */}
        <div className="top-utility-bar">
          <div className="top-utility-bar__left">
            <button
              type="button"
              className="mobile-menu-btn"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open navigation drawer"
            >
              <Menu size={18} />
            </button>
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
              className={`role-btn ${appRole === 'operator' ? 'active--navy' : ''}`}
              onClick={() => setAppRole('operator')}
            >
              <Monitor size={14} /> Sanchaalan
            </button>
          </div>

          <div className="top-utility-bar__right">
            <button
              type="button"
              className="notif-btn"
              onClick={() => {
                if (appRole === 'passenger') setPassengerTab('mobility');
                else setOperatorTab('overview');
              }}
              aria-label="Service alerts"
              title="View service alerts"
            >
              <Bell size={16} />
              {alerts.length > 0 && <span className="notif-btn__dot" />}
            </button>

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
        </div>

        {/* Workspace Main Screens */}
        <main className="workspace-main">
          {/* Compact Glass System Status Strip */}
          <div style={{ paddingTop: 12 }}>
            <div className="status-strip" role="status">
              <div className="status-strip__left">
                <StatusBadge tone={healthData?.provider_connected ? 'green' : 'saffron'}>
                  Live Feed: {healthData?.provider_connected ? 'Connected' : 'Unavailable'}
                </StatusBadge>
                <StatusBadge tone={simulationAvailable ? 'gold' : 'neutral'}>
                  Simulation: {simulationAvailable ? (isDemoMode ? 'Read-Only Demo (SIMULATED)' : 'Available (SIMULATED)') : 'Disabled in Production'}
                </StatusBadge>
                <span>
                  {connectionState === 'disconnected'
                    ? 'Backend API connection failed; check network or server configuration.'
                    : productionView
                      ? 'No authorized live transport provider is connected; synthetic data is isolated.'
                      : isDemoMode
                        ? 'Demo mode active (read-only): vehicle positions and ETAs are SIMULATED.'
                        : 'Development mode active: vehicle positions and ETAs are SIMULATED.'}
                </span>
              </div>
              <span className="mono" style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                Checked {lastChecked}
              </span>
            </div>

            {(connectionState === 'disconnected' || apiError) && (
              <div
                className="alert alert--error"
                role="alert"
                style={{
                  margin: '10px auto 0',
                  width: 'calc(100% - (var(--gutter-desktop) * 2))',
                  maxWidth: 'calc(var(--max-content-width) - (var(--gutter-desktop) * 2))',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  gap: 12,
                }}
              >
                <span>{apiError || 'Unable to connect to the Rathniti backend API.'}</span>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => {
                    setApiError(null);
                    checkHealth();
                    fetchVehicles();
                    fetchRoutes();
                  }}
                >
                  Retry
                </button>
              </div>
            )}
          </div>

          {appRole === 'passenger' && (
            <>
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
                  isDemoMode={isDemoMode}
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
                  onJourneyPlanned={(journey) =>
                    setPlannedJourneys((prev) => [journey, ...prev.filter((x) => x.journey_id !== journey.journey_id)].slice(0, 10))
                  }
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

              {passengerTab === 'harit' && (
                <HaritSafar plannedJourneys={plannedJourneys} isProduction={productionView} />
              )}
            </>
          )}

          {appRole === 'operator' && (
            <>
              {operatorTab === 'overview' && (
                <OperatorOverview
                  vehicles={vehicles}
                  routes={routes}
                  demandList={demandList}
                  alerts={alerts}
                  optimizationResult={optimizationResult}
                  onNavigateTab={(tab) => setOperatorTab(tab)}
                  isSimulating={isSimulating}
                  onToggleAutoSim={() => setIsSimulating(!isSimulating)}
                  onStepSimulation={handleStepSimulation}
                  onResetFleet={handleResetFleet}
                  isProduction={productionView}
                  isDemoMode={isDemoMode}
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
                    height={560}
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
                  isDemoMode={isDemoMode}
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
                  isDemoMode={isDemoMode}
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
                  isDemoMode={isDemoMode}
                />
              )}

              {operatorTab === 'how-it-works' && <HowItWorks />}
            </>
          )}
        </main>

        <footer className="app-footer">
          <span>Rathniti AI — Urban Public Transport Planning &amp; Fleet Optimization</span>
          <span>Map data &copy; OpenStreetMap contributors · Simulated data explicitly labelled</span>
        </footer>
      </div>
    </div>
  );
}
