import { useMemo, useState } from 'react';
import { ArrowUpDown, Bus, Footprints, Search, TrainFront } from 'lucide-react';
import type { JourneyPlanResponse, Route } from '../../types';
import { API_BASE_URL } from '../../apiConfig';
import {
  PageContainer,
  PageHeader,
  ContentGrid,
  SectionHeader,
  StatusBadge,
  EmptyState,
  ErrorState,
  LoadingState,
} from '../ui/LayoutPrimitives';
import MapPanel, { type MapMarkerPin } from '../ui/MapPanel';

interface JourneyPlannerProps {
  initialOrigin?: string;
  initialDestination?: string;
  routes?: Route[];
  onTrackBus: (routeId: string) => void;
  onSaveRoute: (routeId: string) => void;
  isRouteSaved: (routeId: string) => boolean;
  isProduction?: boolean;
}

type ModeFilter = 'all' | 'bus' | 'metro' | 'walk';

export default function JourneyPlanner({
  initialOrigin = 'Charbagh Station',
  initialDestination = 'Munshi Pulia',
  routes = [],
  onTrackBus,
  onSaveRoute,
  isRouteSaved,
  isProduction = false,
}: JourneyPlannerProps) {
  const [origin, setOrigin] = useState(initialOrigin);
  const [destination, setDestination] = useState(initialDestination);
  const [modeFilter, setModeFilter] = useState<ModeFilter>('all');
  const [planResult, setPlanResult] = useState<JourneyPlanResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [unavailableMsg, setUnavailableMsg] = useState<string | null>(null);

  const searchJourneys = async (orig: string, dest: string) => {
    setIsLoading(true);
    setUnavailableMsg(null);
    try {
      const res = await fetch(
        `${API_BASE_URL}/api/passenger/journey-plan?origin=${encodeURIComponent(orig)}&destination=${encodeURIComponent(dest)}`
      );
      if (res.status === 503) {
        const body = await res.json().catch(() => null);
        setUnavailableMsg(
          body?.message ||
            'Verified public transit schedules are not connected. Journey calculation is unavailable.'
        );
        setPlanResult(null);
        return;
      }
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: JourneyPlanResponse = await res.json();
      setPlanResult(data);
    } catch {
      setUnavailableMsg('Unable to reach journey planning service.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleSwap = () => {
    const nextOrig = destination;
    const nextDest = origin;
    setOrigin(nextOrig);
    setDestination(nextDest);
  };

  // Match stops in loaded routes for map visualization when available
  const mapPins = useMemo<MapMarkerPin[]>(() => {
    const pins: MapMarkerPin[] = [];
    const allStops = routes.flatMap((r) => r.stops);
    const origMatch = allStops.find((s) =>
      s.name.toLowerCase().includes(origin.trim().toLowerCase())
    );
    const destMatch = allStops.find((s) =>
      s.name.toLowerCase().includes(destination.trim().toLowerCase())
    );
    if (origMatch) {
      pins.push({
        id: 'origin',
        latitude: origMatch.latitude,
        longitude: origMatch.longitude,
        label: `A: ${origMatch.name}`,
        tone: 'green',
      });
    }
    if (destMatch) {
      pins.push({
        id: 'dest',
        latitude: destMatch.latitude,
        longitude: destMatch.longitude,
        label: `B: ${destMatch.name}`,
        tone: 'saffron',
      });
    }
    return pins;
  }, [routes, origin, destination]);

  return (
    <PageContainer>
      <PageHeader
        title="Multimodal Journey Planner"
        subtitle="Plan city bus, metro, and walking connections across Lucknow"
        actions={
          <StatusBadge tone={isProduction ? 'gold' : 'teal'}>
            {isProduction ? 'Schedule Source: Unavailable' : 'Development Preview'}
          </StatusBadge>
        }
      />

      {/* 5:7 Two-Column Workspace */}
      <ContentGrid>
        {/* Left 5 Columns: Search Controls & Route Alternatives */}
        <div className="col-span-5" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          <div className="ui-card" style={{ height: 'auto' }}>
            <SectionHeader
              title="Route Search"
              subtitle="Select origin, destination, and preferred modes"
            />

            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              <div className="field-group">
                <label className="field-label" htmlFor="jp-origin">Origin Stop / Hub</label>
                <input
                  id="jp-origin"
                  type="text"
                  className="ui-input"
                  value={origin}
                  onChange={(e) => setOrigin(e.target.value)}
                  placeholder="e.g. Charbagh Station"
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={handleSwap}
                  title="Swap origin and destination"
                >
                  <ArrowUpDown size={14} /> Swap
                </button>
              </div>

              <div className="field-group">
                <label className="field-label" htmlFor="jp-dest">Destination Stop / Hub</label>
                <input
                  id="jp-dest"
                  type="text"
                  className="ui-input"
                  value={destination}
                  onChange={(e) => setDestination(e.target.value)}
                  placeholder="e.g. Munshi Pulia"
                />
              </div>

              <div>
                <div className="field-label" style={{ marginBottom: 6 }}>Transport Modes</div>
                <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                  {(
                    [
                      { key: 'all', label: 'All', icon: null },
                      { key: 'bus', label: 'Bus', icon: <Bus size={13} /> },
                      { key: 'metro', label: 'Metro', icon: <TrainFront size={13} /> },
                      { key: 'walk', label: 'Walk', icon: <Footprints size={13} /> },
                    ] as const
                  ).map((m) => (
                    <button
                      key={m.key}
                      type="button"
                      className={`chip ${modeFilter === m.key ? 'active' : ''}`}
                      onClick={() => setModeFilter(m.key)}
                    >
                      {m.icon}
                      {m.label}
                    </button>
                  ))}
                </div>
              </div>

              <button
                type="button"
                className="btn btn-primary"
                onClick={() => searchJourneys(origin, destination)}
                disabled={isLoading || !origin.trim() || !destination.trim()}
                style={{ width: '100%', marginTop: 4 }}
              >
                <Search size={15} />
                {isLoading ? 'Searching Itineraries…' : 'Find Journeys'}
              </button>
            </div>
          </div>

          {/* Results / Limitation Area */}
          <div className="ui-card" style={{ flex: 1 }}>
            <SectionHeader
              title="Route Alternatives"
              subtitle={
                planResult
                  ? `${planResult.options.length} itineraries found`
                  : 'Timetable-verified journeys'
              }
            />

            {isLoading ? (
              <LoadingState label="Checking available corridors…" />
            ) : unavailableMsg || isProduction ? (
              <ErrorState
                title="Verified Schedules Unavailable"
                description={
                  unavailableMsg ||
                  'No validated GTFS schedule is loaded in production mode. Select stops to inspect geographic coverage on the map.'
                }
              />
            ) : planResult && planResult.options.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                {planResult.options.map((opt) => (
                  <div
                    key={opt.journey_id}
                    style={{
                      border: '1px solid var(--border)',
                      borderRadius: 'var(--radius-md)',
                      padding: 12,
                      background: 'var(--pearl)',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                        <strong style={{ fontSize: '1.05rem' }}>{opt.total_duration_min} min</strong>
                        {opt.badge && <StatusBadge tone="green">{opt.badge}</StatusBadge>}
                      </div>
                      <span className="mono" style={{ fontWeight: 700, color: 'var(--nawabi-green)' }}>
                        ₹{opt.fare_inr}
                      </span>
                    </div>
                    <div style={{ fontSize: '0.76rem', color: 'var(--text-secondary)', marginBottom: 8 }}>
                      {opt.transfers === 0 ? 'Direct' : `${opt.transfers} transfer`} · Walk ~{opt.walking_distance_m} m
                    </div>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 6, marginBottom: 10 }}>
                      {opt.legs.map((leg, i) => (
                        <div key={i} style={{ fontSize: '0.78rem', paddingLeft: 8, borderLeft: `3px solid ${leg.color || 'var(--nawabi-green)'}` }}>
                          <strong>{leg.route_id}</strong>: {leg.from_stop} → {leg.to_stop} ({leg.duration_min}m)
                        </div>
                      ))}
                    </div>
                    <div style={{ display: 'flex', gap: 8 }}>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => onTrackBus(opt.legs[0].route_id)}
                      >
                        Track Route
                      </button>
                      <button
                        type="button"
                        className="btn btn-ghost btn-sm"
                        onClick={() => onSaveRoute(opt.legs[0].route_id)}
                      >
                        {isRouteSaved(opt.legs[0].route_id) ? '★ Saved' : '☆ Save'}
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <EmptyState
                title="Enter Origin & Destination"
                description={
                  planResult?.message ||
                  'Use the search panel to query available Lucknow transit corridors.'
                }
              />
            )}
          </div>
        </div>

        {/* Right 7 Columns: Interactive Map */}
        <div className="col-span-7">
          <MapPanel
            routes={routes}
            customPins={mapPins}
            allowSimulation={!isProduction}
            height={580}
            footerLeft={
              <span>
                {mapPins.length > 0
                  ? `Showing ${mapPins.map((p) => p.label).join(' · ')}`
                  : 'Lucknow corridor map · Enter known stops to highlight endpoints'}
              </span>
            }
            footerRight={
              <StatusBadge tone="teal">Mode: {modeFilter.toUpperCase()}</StatusBadge>
            }
          />
        </div>
      </ContentGrid>
    </PageContainer>
  );
}
