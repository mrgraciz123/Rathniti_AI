import { useState } from 'react';
import { AlertTriangle, Bus, Activity, PauseCircle, Play, RotateCcw, StepForward } from 'lucide-react';
import type { Route, RouteDemand, ServiceAlert, Vehicle } from '../../types';
import {
  PageContainer,
  PageHeader,
  ContentGrid,
  SectionHeader,
  MetricCard,
  StatusBadge,
  DataTable,
  EmptyState,
} from '../ui/LayoutPrimitives';
import MapPanel from '../ui/MapPanel';

interface OperatorOverviewProps {
  vehicles: Vehicle[];
  routes: Route[];
  demandList: RouteDemand[];
  alerts: ServiceAlert[];
  isSimulating: boolean;
  onToggleAutoSim: () => void;
  onStepSimulation: () => void;
  onResetFleet: () => void;
  isProduction?: boolean;
}

export default function OperatorOverview({
  vehicles,
  routes,
  demandList,
  alerts,
  isSimulating,
  onToggleAutoSim,
  onStepSimulation,
  onResetFleet,
  isProduction = false,
}: OperatorOverviewProps) {
  const [selectedVehicleId, setSelectedVehicleId] = useState<string | null>(null);

  const inTransit = vehicles.filter((v) => v.status === 'IN_TRANSIT').length;
  const stopped = vehicles.filter((v) => v.status === 'STOPPED').length;
  const idle = vehicles.filter((v) => v.status === 'IDLE').length;

  return (
    <PageContainer>
      <PageHeader
        title="Sanchaalan — Fleet Overview"
        subtitle="Operational summary, live corridor map, route performance, and active incidents"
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
              <button type="button" className="btn btn-ghost btn-sm" onClick={onResetFleet}>
                <RotateCcw size={13} /> Reset
              </button>
            </>
          ) : (
            <StatusBadge tone="gold">Live Provider: Unavailable</StatusBadge>
          )
        }
      />

      {/* Row 1: Compact KPI Row */}
      <ContentGrid>
        <div className="col-span-3">
          <MetricCard
            label="Total Fleet"
            value={isProduction ? '—' : vehicles.length}
            sub={isProduction ? 'Provider disconnected' : 'SIMULATED units'}
            icon={<Bus size={16} />}
            mono
          />
        </div>
        <div className="col-span-3">
          <MetricCard
            label="In Transit"
            value={isProduction ? '—' : inTransit}
            sub={isProduction ? 'Unavailable' : 'Active on corridors'}
            icon={<Activity size={16} />}
            accentColor="var(--nawabi-green)"
            mono
          />
        </div>
        <div className="col-span-3">
          <MetricCard
            label="At Stop"
            value={isProduction ? '—' : stopped}
            sub={isProduction ? 'Unavailable' : 'Boarding / alighting'}
            icon={<PauseCircle size={16} />}
            accentColor="var(--saffron)"
            mono
          />
        </div>
        <div className="col-span-3">
          <MetricCard
            label="Idle / Depot"
            value={isProduction ? '—' : idle}
            sub={isProduction ? 'Unavailable' : 'Reserve capacity'}
            accentColor="var(--antique-gold)"
            mono
          />
        </div>
      </ContentGrid>

      {/* Row 2: Network Map (8 cols) + Fleet Status & Recent Incidents (4 cols) */}
      <ContentGrid>
        <div className="col-span-8">
          <MapPanel
            routes={routes}
            vehicles={vehicles}
            selectedVehicleId={selectedVehicleId}
            onSelectVehicle={setSelectedVehicleId}
            allowSimulation={!isProduction}
            height={440}
            footerLeft={
              <span>
                {routes.length > 0
                  ? `${routes.length} corridors · ${vehicles.length} vehicles`
                  : 'Lucknow Geographic Base (verified corridors unavailable)'}
              </span>
            }
            footerRight={
              <StatusBadge tone={isProduction ? 'gold' : 'saffron'}>
                {isProduction ? 'UNAVAILABLE' : 'SIMULATED FLEET'}
              </StatusBadge>
            }
          />
        </div>

        <div className="col-span-4" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          <div className="ui-card" style={{ height: 'auto' }}>
            <SectionHeader title="Fleet Status" subtitle="Active telemetry state" />
            {vehicles.length === 0 ? (
              <EmptyState
                title="Telemetry Unavailable"
                description="Connect an authorized GPS provider or run in development simulation mode."
              />
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                {vehicles.map((v) => (
                  <div
                    key={v.vehicle_id}
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      padding: '8px 10px',
                      borderRadius: 'var(--radius-sm)',
                      background: 'var(--pearl)',
                      border: '1px solid var(--border-subtle)',
                      fontSize: '0.8rem',
                    }}
                  >
                    <div>
                      <strong className="mono">{v.vehicle_id}</strong>
                      <span style={{ color: 'var(--text-muted)', marginLeft: 8 }}>{v.route_id}</span>
                    </div>
                    <StatusBadge
                      tone={v.status === 'IN_TRANSIT' ? 'green' : v.status === 'STOPPED' ? 'saffron' : 'gold'}
                    >
                      {v.status}
                    </StatusBadge>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="ui-card" style={{ flex: 1 }}>
            <SectionHeader
              title="Recent Incidents"
              subtitle="Corridor alerts & disruptions"
              action={<AlertTriangle size={15} style={{ color: 'var(--saffron)' }} />}
            />
            {alerts.length === 0 ? (
              <EmptyState title="No Active Incidents" description="All monitored corridors report normal status." />
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {alerts.slice(0, 3).map((al) => (
                  <div
                    key={al.alert_id}
                    className={`alert ${al.severity === 'WARNING' ? 'alert--warning' : 'alert--info'}`}
                  >
                    <div>
                      <strong style={{ display: 'block', fontSize: '0.8rem' }}>{al.title}</strong>
                      <span style={{ fontSize: '0.75rem' }}>{al.corridor}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </ContentGrid>

      {/* Row 3: Route Performance Summary */}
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
            {routes.length === 0 ? (
              <EmptyState
                title="Route Performance Unavailable"
                description="Verified route geometry and demand data are not connected in production mode."
              />
            ) : (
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
            )}
          </div>
        </div>
      </ContentGrid>
    </PageContainer>
  );
}

