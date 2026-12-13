import { useEffect, useMemo, useState } from 'react';
import { MapPin, Search, Route as RouteIcon, TrainFront } from 'lucide-react';
import type { MultimodalNetworkResponse, MultimodalNetworkRoute, NearbyStop, Route, Stop, Vehicle } from '../../types';
import { API_BASE_URL } from '../../apiConfig';
import {
  PageContainer,
  PageHeader,
  ContentGrid,
  SectionHeader,
  StatusBadge,
  EmptyState,
} from '../ui/LayoutPrimitives';
import MapPanel from '../ui/MapPanel';

interface ExploreProps {
  nearbyStops: NearbyStop[];
  routes: Route[];
  vehicles: Vehicle[];
  isProduction?: boolean;
  onPlanToStop: (stopName: string) => void;
}

export default function Explore({
  nearbyStops,
  routes,
  vehicles,
  isProduction = false,
  onPlanToStop,
}: ExploreProps) {
  const [query, setQuery] = useState('');
  const [filterMode, setFilterMode] = useState<'all' | 'stops' | 'routes'>('all');
  const [selectedStop, setSelectedStop] = useState<Stop | null>(null);
  const [multimodalNet, setMultimodalNet] = useState<MultimodalNetworkResponse | null>(null);

  useEffect(() => {
    if (isProduction) return;
    let active = true;
    void (async () => {
      await Promise.resolve();
      if (!active) return;
      try {
        const res = await fetch(`${API_BASE_URL}/api/network/multimodal`);
        if (!res.ok) return;
        const data: MultimodalNetworkResponse = await res.json();
        if (active && data.availability === 'AVAILABLE') {
          setMultimodalNet(data);
        }
      } catch {
        // Fallback to bus routes prop
      }
    })();
    return () => {
      active = false;
    };
  }, [isProduction]);

  const metroRoutes: MultimodalNetworkRoute[] = useMemo(
    () => (multimodalNet?.routes || []).filter((r) => r.mode === 'METRO'),
    [multimodalNet]
  );

  const allStops = useMemo(() => {
    const map = new Map<string, Stop>();
    routes.forEach((r) => {
      r.stops.forEach((s) => map.set(s.stop_id, s));
    });
    (multimodalNet?.routes || []).forEach((mr) => {
      mr.stops.forEach((ms) => {
        if (!map.has(ms.stop_id)) {
          map.set(ms.stop_id, {
            stop_id: ms.stop_id,
            route_id: mr.route_id,
            name: ms.name,
            sequence: ms.sequence,
            latitude: ms.latitude,
            longitude: ms.longitude,
            is_simulated: ms.provenance === 'SIMULATED',
          });
        }
      });
    });
    nearbyStops.forEach((ns) => {
      if (!map.has(ns.stop_id)) {
        map.set(ns.stop_id, {
          stop_id: ns.stop_id,
          route_id: ns.route_id,
          name: ns.name,
          sequence: 1,
          latitude: ns.latitude,
          longitude: ns.longitude,
        });
      }
    });
    return Array.from(map.values());
  }, [routes, multimodalNet, nearbyStops]);

  const filteredStops = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return allStops;
    return allStops.filter(
      (s) => s.name.toLowerCase().includes(q) || s.route_id.toLowerCase().includes(q)
    );
  }, [allStops, query]);

  const filteredRoutes = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return routes;
    return routes.filter(
      (r) =>
        r.name.toLowerCase().includes(q) ||
        r.route_id.toLowerCase().includes(q) ||
        r.origin.toLowerCase().includes(q) ||
        r.destination.toLowerCase().includes(q)
    );
  }, [routes, query]);

  return (
    <PageContainer>
      <PageHeader
        title="Explore Lucknow Transit"
        subtitle="Inspect corridors, boarding stops, and geographic coverage"
        actions={
          <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
            <div style={{ position: 'relative', minWidth: 220 }}>
              <input
                type="text"
                className="ui-input"
                placeholder="Filter stops or corridors…"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                aria-label="Filter stops or corridors"
              />
            </div>
            {(['all', 'stops', 'routes'] as const).map((mode) => (
              <button
                key={mode}
                type="button"
                className={`chip ${filterMode === mode ? 'active' : ''}`}
                onClick={() => setFilterMode(mode)}
              >
                {mode === 'all' ? 'All' : mode === 'stops' ? 'Stops' : 'Corridors'}
              </button>
            ))}
          </div>
        }
      />

      {/* 7:5 Map-to-Information-Panel Layout */}
      <ContentGrid>
        <div className="col-span-7">
          <MapPanel
            routes={filterMode === 'stops' ? [] : filteredRoutes}
            stops={filterMode === 'routes' ? [] : filteredStops}
            vehicles={vehicles}
            allowSimulation={!isProduction}
            onSelectStop={(stop) => setSelectedStop(stop)}
            height={540}
            footerLeft={
              <span>
                {filteredStops.length} stops · {filteredRoutes.length} corridors displayed
              </span>
            }
            footerRight={
              <StatusBadge tone={isProduction ? 'gold' : 'teal'}>
                {isProduction ? 'OSM Base Only' : 'Development Fixtures'}
              </StatusBadge>
            }
          />
        </div>

        <div className="col-span-5" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          {selectedStop && (
            <div className="ui-card ui-card--pearl" style={{ height: 'auto' }}>
              <SectionHeader
                title={selectedStop.name}
                subtitle={`Stop ID: ${selectedStop.stop_id} · Corridor ${selectedStop.route_id}`}
                action={
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    onClick={() => onPlanToStop(selectedStop.name)}
                  >
                    Plan Here
                  </button>
                }
              />
              <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'flex', gap: 16 }}>
                <span className="mono">
                  {selectedStop.latitude.toFixed(4)}°N, {selectedStop.longitude.toFixed(4)}°E
                </span>
                <StatusBadge tone={selectedStop.is_simulated === false ? 'green' : 'gold'}>
                  {selectedStop.is_simulated === false ? 'OFFICIAL_STATIC' : 'SIMULATED'}
                </StatusBadge>
              </div>
            </div>
          )}

          <div className="ui-card" style={{ flex: 1 }}>
            <SectionHeader
              title={filterMode === 'routes' ? 'Transit Corridors' : 'Stops & Corridor Directory'}
              subtitle={
                isProduction
                  ? 'Verified public stop feed unavailable; showing only confirmed geographic info'
                  : 'Select any stop to inspect coordinates or plan a journey'
              }
            />

            {filteredStops.length === 0 && filteredRoutes.length === 0 ? (
              <EmptyState
                icon={<Search size={18} />}
                title={isProduction ? 'Stop Data Unavailable' : 'No Matching Stops or Routes'}
                description={
                  isProduction
                    ? 'No verified GTFS stop feed is connected in production mode. The map remains active over Lucknow.'
                    : 'Try clearing your search filter to view all available Lucknow stops.'
                }
              />
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8, maxHeight: 420, overflowY: 'auto' }}>
                {filterMode !== 'stops' &&
                  metroRoutes
                    .filter((mr) => {
                      const q = query.trim().toLowerCase();
                      return !q || mr.name.toLowerCase().includes(q) || mr.route_id.toLowerCase().includes(q);
                    })
                    .map((mr) => (
                      <div
                        key={mr.route_id}
                        style={{
                          padding: '10px 12px',
                          borderRadius: 'var(--radius-md)',
                          background: 'rgba(229, 138, 39, 0.08)',
                          border: '1px solid rgba(229, 138, 39, 0.3)',
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center',
                          gap: 12,
                        }}
                      >
                        <div>
                          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                            <TrainFront size={14} style={{ color: 'var(--saffron)' }} />
                            <span className="mono" style={{ fontWeight: 700, fontSize: '0.78rem' }}>{mr.route_id}</span>
                            <span style={{ fontWeight: 600, fontSize: '0.84rem' }}>{mr.name}</span>
                          </div>
                          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: 2 }}>
                            METRO · {mr.stops[0]?.name} ↔ {mr.stops[mr.stops.length - 1]?.name}
                          </div>
                        </div>
                        <StatusBadge tone="saffron">
                          {mr.stops.length} stations · {mr.provenance}
                        </StatusBadge>
                      </div>
                    ))}
                {filterMode !== 'stops' &&
                  filteredRoutes.map((route) => (
                    <div
                      key={route.route_id}
                      style={{
                        padding: '10px 12px',
                        borderRadius: 'var(--radius-md)',
                        background: 'var(--pearl)',
                        border: '1px solid var(--border-subtle)',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        gap: 12,
                      }}
                    >
                      <div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                          <RouteIcon size={14} style={{ color: 'var(--nawabi-green)' }} />
                          <span className="mono" style={{ fontWeight: 700, fontSize: '0.78rem' }}>{route.route_id}</span>
                          <span style={{ fontWeight: 600, fontSize: '0.84rem' }}>{route.name}</span>
                        </div>
                        <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: 2 }}>
                          {route.origin} ↔ {route.destination} · {route.distance_km} km
                        </div>
                      </div>
                      <StatusBadge tone={route.is_simulated === false ? 'green' : 'gold'}>
                        {route.stops.length} stops
                      </StatusBadge>
                    </div>
                  ))}

                {filterMode !== 'routes' &&
                  filteredStops.slice(0, 12).map((stop) => (
                    <button
                      key={stop.stop_id}
                      type="button"
                      onClick={() => setSelectedStop(stop)}
                      style={{
                        padding: '10px 12px',
                        borderRadius: 'var(--radius-md)',
                        background: selectedStop?.stop_id === stop.stop_id ? 'rgba(49,91,70,0.08)' : 'var(--white)',
                        border: `1px solid ${selectedStop?.stop_id === stop.stop_id ? 'var(--nawabi-green)' : 'var(--border-subtle)'}`,
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        textAlign: 'left',
                        width: '100%',
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                        <MapPin size={15} style={{ color: 'var(--muted-teal)', flexShrink: 0 }} />
                        <div>
                          <div style={{ fontWeight: 600, fontSize: '0.84rem' }}>{stop.name}</div>
                          <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                            {stop.route_id} · Seq #{stop.sequence}
                          </div>
                        </div>
                      </div>
                      <span className="mono" style={{ fontSize: '0.72rem', color: 'var(--text-secondary)' }}>
                        {stop.latitude.toFixed(3)}°N
                      </span>
                    </button>
                  ))}
              </div>
            )}
          </div>
        </div>
      </ContentGrid>
    </PageContainer>
  );
}

