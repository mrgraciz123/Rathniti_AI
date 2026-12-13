import { useMemo, useState } from 'react';
import {
  AlertTriangle,
  Bus,
  Activity,
  Route as RouteIcon,
  Play,
  RotateCcw,
  StepForward,
  ArrowRight,
  Clock,
  Leaf,
  Gauge,
  Layers,
  Map as MapIcon,
} from 'lucide-react';
import type { OptimizationResult, Route, RouteDemand, ServiceAlert, Vehicle } from '../../types';
import {
  PageContainer,
  PageHeader,
  ContentGrid,
  SectionHeader,
  MetricCard,
  StatusBadge,
  DataTable,
} from '../ui/LayoutPrimitives';
import MapPanel from '../ui/MapPanel';

interface OperatorOverviewProps {
  vehicles: Vehicle[];
  routes: Route[];
  demandList: RouteDemand[];
  alerts: ServiceAlert[];
  optimizationResult?: OptimizationResult | null;
  onNavigateTab?: (tab: 'overview' | 'map' | 'fleet' | 'optimization' | 'analytics' | 'sustainability' | 'sources') => void;
  isSimulating: boolean;
  onToggleAutoSim: () => void;
  onStepSimulation: () => void;
  onResetFleet: () => void;
  isProduction?: boolean;
  isDemoMode?: boolean;
}

export default function OperatorOverview({
  vehicles,
  routes,
  demandList,
  alerts,
  optimizationResult = null,
  onNavigateTab,
  isSimulating,
  onToggleAutoSim,
  onStepSimulation,
  onResetFleet,
  isProduction = false,
  isDemoMode = false,
}: OperatorOverviewProps) {
  const [selectedVehicleId, setSelectedVehicleId] = useState<string | null>(null);
  const [corridorFilter, setCorridorFilter] = useState<string>('ALL');

  const inTransit = vehicles.filter((v) => v.status === 'IN_TRANSIT').length;
  const stoppedCount = vehicles.filter((v) => v.status === 'STOPPED').length;
  const idleCount = vehicles.filter((v) => v.status === 'IDLE').length;
  const maintenanceCount = vehicles.filter((v) => v.status === 'MAINTENANCE').length;
  const visibleRoutes = useMemo(
    () => (corridorFilter === 'ALL' ? routes : routes.filter((r) => r.route_id === corridorFilter)),
    [routes, corridorFilter]
  );

  const avgUtilization = useMemo(() => {
    if (!optimizationResult?.allocations?.length) return null;
    const sum = optimizationResult.allocations.reduce((acc, a) => acc + a.expected_utilization_pct, 0);
    return Math.round(sum / optimizationResult.allocations.length);
  }, [optimizationResult]);

  return (
    <PageContainer>
      <PageHeader
        title="Sanchaalan —"
        accentTitle="Fleet Operations"
        subtitle="Operational summary, simulated corridor status, and system performance"
        showArchitecture
        actions={
          !isProduction ? (
            <>
              <button
                type="button"
                className={`btn btn-sm ${isSimulating ? 'btn-primary' : 'btn-secondary'}`}
                onClick={onToggleAutoSim}
              >
                <Play size={13} />
                {isSimulating ? 'Pause Auto-Tick' : 'Auto-Advance'}
              </button>
              <button type="button" className="btn btn-secondary btn-sm" onClick={onStepSimulation}>
                <StepForward size={13} /> Step
              </button>
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={onResetFleet}
                disabled={isDemoMode}
                title={isDemoMode ? 'Disabled in read-only demo mode' : 'Reset simulated fleet'}
              >
                <RotateCcw size={13} /> {isDemoMode ? 'Reset (Demo Read-Only)' : 'Reset'}
              </button>
            </>
          ) : (
            <StatusBadge tone="navy">Production Isolation Active</StatusBadge>
          )
        }
      />

      {/* Row 1: 4 Coordinated KPI Cards */}
      <ContentGrid>
        <div className="col-span-3">
          <MetricCard
            label="Total Fleet (SIMULATED)"
            value={isProduction ? '—' : `${vehicles.length} units`}
            sub={isProduction ? 'Provider disconnected' : 'Synthetic demo fleet'}
            icon={<Bus size={16} />}
            accentColor="#527D8A"
            mono
          />
        </div>
        <div className="col-span-3">
          <MetricCard
            label="Active Routes (Bus)"
            value={isProduction ? '—' : `${routes.length} routes`}
            sub={isProduction ? 'No route service available' : 'SIMULATED corridors'}
            icon={<RouteIcon size={16} />}
            accentColor="#315B46"
            mono
          />
        </div>
        <div className="col-span-3">
          <MetricCard
            label="In-Transit Ratio (SIMULATED)"
            value={isProduction || vehicles.length === 0 ? '—' : `${inTransit}/${vehicles.length}`}
            sub={
              isProduction
                ? 'Status unavailable'
                : `${inTransit} transit · ${stoppedCount} stopped · ${idleCount} idle · ${maintenanceCount} maint`
            }
            icon={<Activity size={16} />}
            accentColor="#E58A27"
            mono
          />
        </div>
        <div className="col-span-3">
          <MetricCard
            label="Service Alerts (SIMULATED)"
            value={`${alerts.length}`}
            sub={alerts.length > 0 ? alerts[0].corridor : 'No active disruptions'}
            icon={<AlertTriangle size={16} />}
            accentColor="#B69A6A"
            mono
          />
        </div>
      </ContentGrid>

      {!isProduction && (
        <div className="alert alert--info" role="status">
          <div>
            <strong>Simulation Scope (Not Live Citywide Operations):</strong>{' '}
            {isDemoMode
              ? 'Demo mode is read-only. Step and Auto-Advance compute simulated positions in memory without persisting to SQLite; Reset is disabled.'
              : 'Showing simulated fleet units and corridor demand. All metrics are explicitly tagged SIMULATED.'}
          </div>
        </div>
      )}

      {/* Row 2: 8:4 Split — Network Map Card (8 cols) + Operational Insights & Corridor Status (4 cols) */}
      <ContentGrid>
        <div className="col-span-8">
          <div className="ui-card" style={{ gap: 14 }}>
            <div className="section-header" style={{ marginBottom: 0 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <span
                  style={{
                    width: 34,
                    height: 34,
                    borderRadius: 'var(--radius-md)',
                    background: 'rgba(23, 43, 64, 0.07)',
                    color: 'var(--navy)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                  }}
                >
                  <MapIcon size={17} />
                </span>
                <div>
                  <h3 className="section-header__title">Network Map</h3>
                  <p className="section-header__subtitle">
                    Lucknow transit network and operational coverage
                  </p>
                </div>
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                <select
                  className="ui-select"
                  style={{ width: 'auto', minWidth: 145, padding: '6px 12px', fontSize: '0.8rem' }}
                  value={corridorFilter}
                  onChange={(e) => setCorridorFilter(e.target.value)}
                  aria-label="Filter map corridors"
                >
                  <option value="ALL">All Corridors</option>
                  {routes.map((r) => (
                    <option key={r.route_id} value={r.route_id}>
                      {r.route_id}
                    </option>
                  ))}
                </select>
                {onNavigateTab && (
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() => onNavigateTab('map')}
                    title="Open full Network Map"
                  >
                    Expand
                  </button>
                )}
              </div>
            </div>

            <MapPanel
              routes={visibleRoutes}
              vehicles={vehicles}
              selectedVehicleId={selectedVehicleId}
              onSelectVehicle={setSelectedVehicleId}
              allowSimulation={!isProduction}
              height={390}
              footerLeft={
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <StatusBadge tone="navy">Lucknow</StatusBadge>
                  <span>
                    {visibleRoutes.length > 0
                      ? `${visibleRoutes.length} corridors · ${vehicles.length} vehicles`
                      : 'OpenStreetMap base · Live corridor geometry unavailable'}
                  </span>
                </div>
              }
              footerRight={
                <StatusBadge tone={isProduction ? 'gold' : 'saffron'}>
                  {isProduction ? 'UNAVAILABLE' : 'SIMULATED FLEET'}
                </StatusBadge>
              }
            />
          </div>
        </div>

        {/* Right 4 Columns: Operational Insights + Corridor Status */}
        <div
          className="col-span-4"
          style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}
        >
          {/* Operational Insights */}
          <div className="ui-card" style={{ height: 'auto' }}>
            <SectionHeader
              title="Operational Insights"
              subtitle="Key network indicators"
              action={
                onNavigateTab && (
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    onClick={() => onNavigateTab('optimization')}
                    aria-label="Go to Optimisation"
                  >
                    <ArrowRight size={15} />
                  </button>
                )
              }
            />

            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  padding: '10px 12px',
                  borderRadius: 'var(--radius-md)',
                  background: 'var(--pearl)',
                  border: '1px solid var(--border-subtle)',
                }}
              >
                <span style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.84rem', fontWeight: 500 }}>
                  <Gauge size={15} style={{ color: 'var(--nawabi-green)' }} /> Fleet Utilisation
                </span>
                <strong className="mono" style={{ fontSize: '0.88rem', color: 'var(--navy)' }}>
                  {!isProduction && avgUtilization !== null ? `${avgUtilization}%` : '—'}
                </strong>
              </div>

              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  padding: '10px 12px',
                  borderRadius: 'var(--radius-md)',
                  background: 'var(--pearl)',
                  border: '1px solid var(--border-subtle)',
                }}
              >
                <span style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.84rem', fontWeight: 500 }}>
                  <Clock size={15} style={{ color: 'var(--saffron)' }} /> Avg. Waiting Time
                </span>
                <strong className="mono" style={{ fontSize: '0.88rem', color: 'var(--navy)' }}>
                  {!isProduction && optimizationResult
                    ? `${optimizationResult.after_avg_waiting_time_min} min`
                    : '—'}
                </strong>
              </div>

              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  padding: '10px 12px',
                  borderRadius: 'var(--radius-md)',
                  background: 'var(--pearl)',
                  border: '1px solid var(--border-subtle)',
                }}
              >
                <span style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.84rem', fontWeight: 500 }}>
                  <Leaf size={15} style={{ color: 'var(--botanical)' }} /> Est. Emissions (kg CO₂)
                </span>
                <strong className="mono" style={{ fontSize: '0.88rem', color: 'var(--navy)' }}>
                  {!isProduction && optimizationResult
                    ? `${optimizationResult.total_emissions_saved_kg}`
                    : '—'}
                </strong>
              </div>
            </div>
          </div>

          {/* Corridor Status */}
          <div className="ui-card" style={{ flex: 1 }}>
            <SectionHeader
              title="Corridor Status"
              subtitle="Live and planned corridor health"
              action={
                onNavigateTab && (
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    onClick={() => onNavigateTab('fleet')}
                    aria-label="Go to Live Fleet"
                  >
                    <ArrowRight size={15} />
                  </button>
                )
              }
            />

            {routes.length === 0 ? (
              <div className="alert alert--warning" style={{ marginTop: 4 }}>
                <Layers size={18} style={{ flexShrink: 0, marginTop: 2 }} />
                <div>
                  <strong style={{ display: 'block', marginBottom: 2 }}>No operational data</strong>
                  <span style={{ fontSize: '0.78rem' }}>
                    Live corridor status will be available after an authorized provider connection.
                  </span>
                </div>
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {routes.map((r) => {
                  const dem = demandList.find((d) => d.route_id === r.route_id);
                  return (
                    <div
                      key={r.route_id}
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        padding: '8px 10px',
                        borderRadius: 'var(--radius-md)',
                        background: 'var(--pearl)',
                        border: '1px solid var(--border-subtle)',
                        fontSize: '0.8rem',
                      }}
                    >
                      <div style={{ minWidth: 0 }}>
                        <strong className="mono" style={{ color: 'var(--navy)' }}>{r.route_id}</strong>
                        <div style={{ fontSize: '0.72rem', color: 'var(--text-secondary)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                          {r.origin} ↔ {r.destination}
                        </div>
                      </div>
                      <StatusBadge tone={dem?.overcrowded ? 'saffron' : 'green'}>
                        {dem ? `${dem.hourly_passenger_demand} pax/h` : 'Active'}
                      </StatusBadge>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </ContentGrid>

      {/* Row 3: Route Performance Table when routes are loaded */}
      {routes.length > 0 && (
        <ContentGrid>
          <div className="col-span-12">
            <div className="ui-card">
              <SectionHeader
                title="Route Performance Summary"
                subtitle="Corridor demand, distance, and cycle time"
                action={
                  <StatusBadge tone={isProduction ? 'gold' : 'teal'}>
                    {isProduction ? 'UNAVAILABLE' : 'SIMULATED'}
                  </StatusBadge>
                }
              />
              <DataTable>
                <thead>
                  <tr>
                    <th>Route ID</th>
                    <th>Corridor</th>
                    <th>Distance</th>
                    <th>Cycle Time</th>
                    <th>Hourly Demand</th>
                    <th>Source</th>
                  </tr>
                </thead>
                <tbody>
                  {routes.map((r) => {
                    const dem = demandList.find((d) => d.route_id === r.route_id);
                    return (
                      <tr key={r.route_id}>
                        <td className="mono" style={{ fontWeight: 700 }}>{r.route_id}</td>
                        <td>{r.name}</td>
                        <td className="mono">{r.distance_km} km</td>
                        <td className="mono">{r.base_cycle_time_min} min</td>
                        <td className="mono">{dem ? `${dem.hourly_passenger_demand} pax/hr` : '—'}</td>
                        <td>
                          <StatusBadge tone={r.is_simulated === false ? 'green' : 'gold'}>
                            {r.source_type || (r.is_simulated === false ? 'OFFICIAL_STATIC' : 'SIMULATED')}
                          </StatusBadge>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </DataTable>
            </div>
          </div>
        </ContentGrid>
      )}
    </PageContainer>
  );
}
