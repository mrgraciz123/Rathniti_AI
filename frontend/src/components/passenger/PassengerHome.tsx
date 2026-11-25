import { useState } from 'react';
import { Bus, Clock, MapPin, Navigation, Search, AlertTriangle } from 'lucide-react';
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
}: PassengerHomeProps) {
  const [sourceQuery, setSourceQuery] = useState('');
  const [destQuery, setDestQuery] = useState('');

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onQuickPlan(sourceQuery || 'Charbagh Station', destQuery || 'Munshi Pulia');
    onNavigateTab('plan');
  };

  const handlePresetSelect = (origin: string, dest: string) => {
    onQuickPlan(origin, dest);
    onNavigateTab('plan');
  };

  const nearestWalkMin = nearbyStops.length > 0 ? Math.min(...nearbyStops.map((s) => s.walking_time_min)) : null;

  return (
    <PageContainer>
      <PageHeader
        title="Lucknow Transit Home"
        subtitle="Plan multimodal journeys across bus, metro, and walking corridors"
        actions={
          <StatusBadge tone={isProduction ? 'gold' : 'saffron'} dot>
            {isProduction ? 'Live Feed: Unavailable' : 'Simulation Active'}
          </StatusBadge>
        }
      />

      {/* Row 1: Four Compact Mobility Insights */}
      <ContentGrid>
        <div className="col-span-3">
          <MetricCard
            label="Nearby Stops"
            value={isProduction ? '—' : nearbyStops.length}
            sub={isProduction ? 'Verified stops unavailable' : 'Walkable within 800 m'}
            icon={<MapPin size={16} />}
            mono
          />
        </div>
        <div className="col-span-3">
          <MetricCard
            label="Approaching Buses"
            value={isProduction ? '—' : nearbyBuses.length}
            sub={isProduction ? 'Live telemetry unavailable' : 'SIMULATED fleet units'}
            icon={<Bus size={16} />}
            mono
          />
        </div>
        <div className="col-span-3">
          <MetricCard
            label="Nearest Walk"
            value={isProduction || nearestWalkMin === null ? '—' : `${nearestWalkMin} min`}
            sub={isProduction ? 'Unavailable' : 'To closest transit stop'}
            icon={<Clock size={16} />}
            mono
          />
        </div>
        <div className="col-span-3">
          <MetricCard
            label="Service Alerts"
            value={alerts.length}
            sub={alerts.length > 0 ? alerts[0].corridor : 'No active disruptions'}
            icon={<AlertTriangle size={16} />}
            mono
          />
        </div>
      </ContentGrid>

      {/* Row 2: Map-First 8:4 Split Layout (~65% Map / ~35% Nearby & Search) */}
      <ContentGrid>
        {/* Left 8 cols: Search Panel + Interactive Map */}
        <div className="col-span-8" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          <div className="ui-card" style={{ height: 'auto' }}>
            <form
              onSubmit={handleSearchSubmit}
              style={{
                display: 'grid',
                gridTemplateColumns: 'minmax(0, 1fr) minmax(0, 1fr) auto',
                gap: 'var(--space-3)',
                alignItems: 'end',
              }}
              className="home-search-grid"
            >
              <div className="field-group">
                <label className="field-label" htmlFor="home-origin">Origin</label>
                <input
                  id="home-origin"
                  type="text"
                  className="ui-input"
                  placeholder="e.g. Charbagh Station"
                  value={sourceQuery}
                  onChange={(e) => setSourceQuery(e.target.value)}
                />
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="home-dest">Destination</label>
                <input
                  id="home-dest"
                  type="text"
                  className="ui-input"
                  placeholder="e.g. Munshi Pulia"
                  value={destQuery}
                  onChange={(e) => setDestQuery(e.target.value)}
                />
              </div>
              <button type="submit" className="btn btn-primary" style={{ height: 40 }}>
                <Search size={15} />
                Plan Route
              </button>
            </form>

            <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap', marginTop: 12 }}>
              <span style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)' }}>Quick corridors:</span>
              {[
                ['Charbagh Station', 'Munshi Pulia'],
                ['Hazratganj Square', 'Ekana Stadium'],
                ['Alambagh Terminal', 'Engineering College'],
              ].map(([orig, dest]) => (
                <button
                  key={`${orig}-${dest}`}
                  type="button"
                  className="chip"
                  onClick={() => handlePresetSelect(orig, dest)}
                >
                  {orig.split(' ')[0]} → {dest.split(' ')[0]}
                </button>
              ))}
            </div>
          </div>

          <MapPanel
            routes={routes}
            vehicles={vehicles}
            allowSimulation={!isProduction}
            onSelectVehicle={(vid) => {
              onSelectBus(vid);
              onNavigateTab('track');
            }}
            height={440}
            footerLeft={
              <span>
                {routes.length > 0
                  ? `${routes.length} transit corridors · ${vehicles.length} vehicles`
                  : 'Lucknow Metropolitan Geographic Base (verified live routes unavailable)'}
              </span>
            }
            footerRight={
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={() => onNavigateTab('explore')}
              >
                <Navigation size={13} /> Open Full Explore
              </button>
            }
          />
        </div>

        {/* Right 4 cols: Nearby Transport & Microclimate */}
        <div className="col-span-4" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          <div className="ui-card" style={{ height: 'auto' }}>
            <SectionHeader
              title="Nearby Departures"
              subtitle={isProduction ? 'Live telemetry unavailable' : 'SIMULATED vehicle positions'}
              action={
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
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
                        <span className="mono" style={{ fontWeight: 700, fontSize: '0.84rem', color: 'var(--nawabi-green)' }}>
                          {bus.vehicle_id}
                        </span>
                        <StatusBadge tone="gold">SIM</StatusBadge>
                      </div>
                      <div style={{ fontSize: '0.76rem', color: 'var(--text-secondary)', marginTop: 2 }}>
                        {bus.route_name.split(':')[0]} · {(bus.distance_m / 1000).toFixed(1)} km
                      </div>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <div className="mono" style={{ fontWeight: 800, color: 'var(--saffron)', fontSize: '0.95rem' }}>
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
              <EmptyState
                icon={<Bus size={18} />}
                title="Departures Unavailable"
                description="Live bus departures require an authorized transit telemetry feed or active simulation mode."
              />
            )}
          </div>

          <div className="ui-card" style={{ height: 'auto' }}>
            <SectionHeader
              title="Nearest Stops"
              subtitle="Walkable boarding points"
            />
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
                      <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>{stop.route_id}</div>
                    </div>
                    <div style={{ textAlign: 'right', fontSize: '0.76rem' }}>
                      <strong style={{ color: 'var(--nawabi-green)' }}>{stop.walking_time_min} min</strong>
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

          <WeatherPanel />
        </div>
      </ContentGrid>
    </PageContainer>
  );
}
