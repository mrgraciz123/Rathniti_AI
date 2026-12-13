import { useState } from 'react';
import {
  Bus,
  Clock,
  MapPin,
  Navigation,
  Search,
  AlertTriangle,
  ArrowLeftRight,
} from 'lucide-react';
import type { NearbyStop, NearbyBus, ServiceAlert, Route, Vehicle } from '../../types';
import {
  PageContainer,
  PageHeader,
  ContentGrid,
  SectionHeader,
  MetricCard,
  StatusBadge,
  EmptyState,
} from '../ui/LayoutPrimitives';
import MapPanel from '../ui/MapPanel';
import { LucknowBusStopIllustration } from '../ui/LucknowIllustrations';
import WeatherPanel from './WeatherPanel';

interface PassengerHomeProps {
  nearbyStops: NearbyStop[];
  nearbyBuses: NearbyBus[];
  alerts: ServiceAlert[];
  routes: Route[];
  vehicles: Vehicle[];
  onSelectBus: (vehicleId: string) => void;
  onNavigateTab: (tab: 'home' | 'explore' | 'plan' | 'track' | 'mobility' | 'harit') => void;
  onQuickPlan: (origin: string, destination: string) => void;
  isProduction?: boolean;
  isDemoMode?: boolean;
}

export default function PassengerHome({
  nearbyStops,
  nearbyBuses,
  alerts,
  routes,
  vehicles,
  onSelectBus,
  onNavigateTab,
  onQuickPlan,
  isProduction = false,
  isDemoMode = false,
}: PassengerHomeProps) {
  const [sourceQuery, setSourceQuery] = useState('');
  const [destQuery, setDestQuery] = useState('');

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onQuickPlan(sourceQuery || 'Charbagh Station', destQuery || 'Munshi Pulia');
    onNavigateTab('plan');
  };

  const handleSwap = () => {
    const nextSource = destQuery;
    const nextDest = sourceQuery;
    setSourceQuery(nextSource);
    setDestQuery(nextDest);
  };

  const handlePresetSelect = (origin: string, dest: string) => {
    onQuickPlan(origin, dest);
    onNavigateTab('plan');
  };

  const nearestWalkMin =
    nearbyStops.length > 0 ? Math.min(...nearbyStops.map((s) => s.walking_time_min)) : null;

  return (
    <PageContainer>
      <PageHeader
        title="Lucknow"
        accentTitle="Transit Home"
        subtitle="Simulation-first Lucknow multimodal bus & metro explorer (SIMULATED)"
        showArchitecture
      />

      {/* Row 1: Four Coordinated Metric Cards with Bottom Wave Accents */}
      <ContentGrid>
        <div className="col-span-3">
          <MetricCard
            label="Nearby Stops"
            value={isProduction ? '—' : nearbyStops.length}
            sub={isProduction ? 'Verified stops unavailable' : 'Simulated corridor stops'}
            icon={<MapPin size={16} />}
            accentColor="#527D8A"
            mono
          />
        </div>
        <div className="col-span-3">
          <MetricCard
            label="Approaching Buses"
            value={isProduction ? '—' : nearbyBuses.length}
            sub={isProduction ? 'Live telemetry unavailable' : 'SIMULATED fleet units'}
            icon={<Bus size={16} />}
            accentColor="#E58A27"
            mono
          />
        </div>
        <div className="col-span-3">
          <MetricCard
            label="Nearest Walk"
            value={isProduction || nearestWalkMin === null ? '—' : `${nearestWalkMin} min`}
            sub={isProduction ? 'Unavailable' : 'To closest transit stop'}
            icon={<Clock size={16} />}
            accentColor="#315B46"
            mono
          />
        </div>
        <div className="col-span-3">
          <MetricCard
            label="Service Alerts"
            value={alerts.length}
            sub={alerts.length > 0 ? alerts[0].corridor : 'No active disruptions'}
            icon={<AlertTriangle size={16} />}
            accentColor="#B69A6A"
            mono
          />
        </div>
      </ContentGrid>

      {/* Row 2: 8:4 Split (Search + Map on Left | Nearby Departures + Stops on Right) */}
      <ContentGrid>
        <div
          className="col-span-8"
          style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}
        >
          {/* Layered Glass Journey Planner Card */}
          <div className="glass-panel" style={{ padding: '18px 20px' }}>
            <form
              onSubmit={handleSearchSubmit}
              style={{
                display: 'grid',
                gridTemplateColumns: 'minmax(0, 1fr) auto minmax(0, 1fr) auto',
                gap: 12,
                alignItems: 'end',
              }}
              className="home-search-grid"
            >
              <div className="field-group">
                <label className="field-label" htmlFor="home-origin">
                  <MapPin size={12} style={{ color: 'var(--navy)' }} /> Origin
                </label>
                <input
                  id="home-origin"
                  type="text"
                  className="ui-input"
                  placeholder="e.g. Charbagh Station"
                  value={sourceQuery}
                  onChange={(e) => setSourceQuery(e.target.value)}
                />
              </div>

              <button
                type="button"
                className="btn btn-secondary"
                onClick={handleSwap}
                title="Swap origin and destination"
                aria-label="Swap origin and destination"
                style={{
                  width: 38,
                  height: 40,
                  padding: 0,
                  borderRadius: '50%',
                  borderColor: 'var(--border)',
                }}
              >
                <ArrowLeftRight size={15} />
              </button>

              <div className="field-group">
                <label className="field-label" htmlFor="home-dest">
                  <MapPin size={12} style={{ color: 'var(--saffron)' }} /> Destination
                </label>
                <input
                  id="home-dest"
                  type="text"
                  className="ui-input"
                  placeholder="e.g. Munshi Pulia"
                  value={destQuery}
                  onChange={(e) => setDestQuery(e.target.value)}
                />
              </div>

              <button type="submit" className="btn btn-primary" style={{ height: 40, padding: '0 20px' }}>
                <Search size={15} />
                Plan Route
              </button>
            </form>

            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                flexWrap: 'wrap',
                marginTop: 14,
              }}
            >
              <span style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)' }}>
                Quick corridors:
              </span>
              {[
                { label: 'Charbagh → Munshi Pulia', orig: 'Charbagh Station', dest: 'Munshi Pulia' },
                { label: 'Airport Metro → Ekana (Multimodal)', orig: 'CCS Airport Metro', dest: 'Ekana Stadium' },
                { label: 'Hazratganj → Ekana Stadium', orig: 'Hazratganj Square', dest: 'Ekana Stadium' },
                { label: 'Alambagh → Engg. College', orig: 'Alambagh Terminal', dest: 'Engineering College' },
              ].map((preset) => (
                <button
                  key={`${preset.orig}-${preset.dest}`}
                  type="button"
                  className="chip"
                  onClick={() => handlePresetSelect(preset.orig, preset.dest)}
                >
                  {preset.label}
                </button>
              ))}
            </div>
          </div>

          {/* Prominent Rounded Map Frame */}
          <MapPanel
            routes={routes}
            vehicles={vehicles}
            allowSimulation={!isProduction}
            onSelectVehicle={(vid) => {
              onSelectBus(vid);
              onNavigateTab('track');
            }}
            height={410}
            footerLeft={
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <StatusBadge tone="navy">Lucknow</StatusBadge>
                <span>
                  {routes.length > 0
                    ? `${routes.length} simulated bus corridors · ${vehicles.length} simulated vehicles`
                    : 'Verified live routes unavailable · OpenStreetMap base active'}
                </span>
              </div>
            }
            footerRight={
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={() => onNavigateTab('explore')}
              >
                <Navigation size={13} /> Explore Network
              </button>
            }
          />
        </div>

        {/* Right 4 cols: Dedicated Nearby Departures Panel + Nearest Stops + Weather */}
        <div
          className="col-span-4"
          style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}
        >
          <div className="ui-card" style={{ height: 'auto' }}>
            <SectionHeader
              title="Nearby Departures"
              subtitle={isProduction ? 'Live telemetry unavailable' : 'SIMULATED vehicle positions'}
              action={
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  style={{ color: 'var(--saffron)', fontWeight: 700 }}
                  onClick={() => onNavigateTab('track')}
                >
                  Live Track →
                </button>
              }
            />

            {nearbyBuses.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {nearbyBuses.slice(0, 4).map((bus) => (
                  <button
                    key={bus.vehicle_id}
                    type="button"
                    onClick={() => {
                      onSelectBus(bus.vehicle_id);
                      onNavigateTab('track');
                    }}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: '10px 12px',
                      borderRadius: 'var(--radius-md)',
                      background: 'var(--pearl)',
                      border: '1px solid var(--border-subtle)',
                      textAlign: 'left',
                      width: '100%',
                    }}
                  >
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                        <span
                          className="mono"
                          style={{ fontWeight: 700, fontSize: '0.84rem', color: 'var(--navy)' }}
                        >
                          {bus.vehicle_id}
                        </span>
                        <StatusBadge tone="gold">SIMULATED</StatusBadge>
                      </div>
                      <div style={{ fontSize: '0.76rem', color: 'var(--text-secondary)', marginTop: 2 }}>
                        {bus.route_name.split(':')[0]} · {(bus.distance_m / 1000).toFixed(1)} km
                      </div>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <div
                        className="mono"
                        style={{ fontWeight: 800, color: 'var(--saffron)', fontSize: '0.95rem' }}
                      >
                        {bus.eta_min} min
                      </div>
                      <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>
                        {bus.speed_kmph.toFixed(0)} km/h
                      </div>
                    </div>
                  </button>
                ))}
              </div>
            ) : (
              <div className="state-box" role="status">
                <LucknowBusStopIllustration />
                <div className="state-box__title">Departures Unavailable</div>
                <p className="state-box__desc">
                  Live bus departures require an authorized transit telemetry feed or active simulation mode.
                </p>
              </div>
            )}
          </div>

          <div className="ui-card" style={{ height: 'auto' }}>
            <SectionHeader title="Nearest Stops" subtitle="Walkable boarding points" />
            {nearbyStops.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {nearbyStops.slice(0, 4).map((stop) => (
                  <div
                    key={stop.stop_id}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: '8px 10px',
                      borderRadius: 'var(--radius-md)',
                      background: 'var(--pearl)',
                      border: '1px solid var(--border-subtle)',
                    }}
                  >
                    <div>
                      <div style={{ fontWeight: 600, fontSize: '0.84rem' }}>{stop.name}</div>
                      <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                        {stop.route_id}
                      </div>
                    </div>
                    <div style={{ textAlign: 'right', fontSize: '0.76rem' }}>
                      <strong style={{ color: 'var(--nawabi-green)' }}>
                        {stop.walking_time_min} min
                      </strong>
                      <div style={{ color: 'var(--text-muted)' }}>{stop.distance_m} m</div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <EmptyState
                icon={<MapPin size={18} />}
                title="Stop Directory Unavailable"
                description="Verified public stop locations are not currently loaded."
              />
            )}
          </div>

          <WeatherPanel enabled={!isProduction && !isDemoMode} isDemoMode={isDemoMode} />
        </div>
      </ContentGrid>
    </PageContainer>
  );
}
