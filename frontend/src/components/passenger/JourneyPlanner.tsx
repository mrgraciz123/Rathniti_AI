import { useEffect, useMemo, useState } from 'react';
import { ArrowUpDown, Bus, Leaf, RefreshCw, Search, TrainFront, Footprints } from 'lucide-react';
import type {
  MultimodalJourneyCandidate,
  MultimodalNetworkResponse,
  RecalculateJourneyResponse,
  RecommendJourneyResponse,
  Route,
} from '../../types';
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
  onJourneyPlanned?: (journey: MultimodalJourneyCandidate) => void;
  isProduction?: boolean;
}

type ScenarioKey = 'normal' | 'bus_delay' | 'service_disruption' | 'missed_transfer' | 'high_demand';
type ModeFilterKey = 'ALL' | 'BUS' | 'METRO' | 'BUS+METRO';

function allowedModesForFilter(filter: ModeFilterKey): Array<'BUS' | 'METRO' | 'WALK'> {
  if (filter === 'BUS') return ['BUS', 'WALK'];
  if (filter === 'METRO') return ['METRO', 'WALK'];
  return ['BUS', 'METRO', 'WALK'];
}

export default function JourneyPlanner({
  initialOrigin = 'Charbagh Station',
  initialDestination = 'Munshi Pulia',
  routes = [],
  onTrackBus,
  onSaveRoute,
  isRouteSaved,
  onJourneyPlanned,
  isProduction = false,
}: JourneyPlannerProps) {
  const [origin, setOrigin] = useState(initialOrigin);
  const [destination, setDestination] = useState(initialDestination);
  const [departureTime, setDepartureTime] = useState('08:00');
  const [maxWalkM, setMaxWalkM] = useState<number>(800);
  const [maxTransfers, setMaxTransfers] = useState<number>(2);
  const [modeFilter, setModeFilter] = useState<ModeFilterKey>('ALL');
  const [scenario, setScenario] = useState<ScenarioKey>('normal');
  const [multimodalStops, setMultimodalStops] = useState<string[]>([]);
  const [planResult, setPlanResult] = useState<RecommendJourneyResponse | null>(null);
  const [selectedJourneyId, setSelectedJourneyId] = useState<string | null>(null);
  const [recalcNotice, setRecalcNotice] = useState<RecalculateJourneyResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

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
        if (!active || data.availability !== 'AVAILABLE') return;
        const names = Array.from(new Set(data.stops.map((s) => s.name)));
        setMultimodalStops(names);
      } catch {
        // Fallback silently to bus route stops prop
      }
    })();
    return () => {
      active = false;
    };
  }, [isProduction]);

  const searchJourneys = async (orig: string, dest: string, nextScenario: ScenarioKey = scenario) => {
    setIsLoading(true);
    setErrorMsg(null);
    setRecalcNotice(null);
    try {
      const res = await fetch(`${API_BASE_URL}/api/journeys/recommend`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          origin: orig,
          destination: dest,
          departure_time: departureTime,
          scenario: nextScenario,
          preferences: {
            max_walking_distance_m: maxWalkM,
            max_transfers: maxTransfers,
            allowed_modes: allowedModesForFilter(modeFilter),
          },
        }),
      });
      if (res.status === 503) {
        const body = await res.json().catch(() => null);
        setErrorMsg(
          body?.message ||
            'Verified public transit schedules are not connected. Journey calculation is unavailable.'
        );
        setPlanResult(null);
        return;
      }
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: RecommendJourneyResponse = await res.json();
      setPlanResult(data);
      setSelectedJourneyId(data.recommended_journey?.journey_id ?? null);
      if (data.recommended_journey && onJourneyPlanned) {
        onJourneyPlanned(data.recommended_journey);
      }
    } catch {
      setErrorMsg('Unable to reach multimodal journey planning service.');
      setPlanResult(null);
    } finally {
      setIsLoading(false);
    }
  };

  const handleScenarioChange = async (nextScenario: ScenarioKey) => {
    setScenario(nextScenario);
    if (!planResult?.journey_id || isProduction) return;
    setIsLoading(true);
    setErrorMsg(null);
    try {
      const res = await fetch(`${API_BASE_URL}/api/journeys/recalculate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          journey_id: planResult.journey_id,
          scenario: nextScenario,
          departure_time: departureTime,
          preferences: {
            max_walking_distance_m: maxWalkM,
            max_transfers: maxTransfers,
            allowed_modes: allowedModesForFilter(modeFilter),
          },
        }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const recalc: RecalculateJourneyResponse = await res.json();
      setRecalcNotice(recalc);
      setSelectedJourneyId(recalc.recommended_journey?.journey_id ?? null);
      setPlanResult((prev) =>
        prev
          ? {
              ...prev,
              availability: recalc.availability,
              provenance: recalc.provenance,
              recommended_journey: recalc.recommended_journey,
              alternatives: recalc.alternatives,
              message: recalc.reason,
            }
          : prev
      );
    } catch {
      setErrorMsg('Unable to recalculate journey under updated conditions.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleSwap = () => {
    setOrigin(destination);
    setDestination(origin);
  };

  const allOptions: MultimodalJourneyCandidate[] = useMemo(() => {
    if (!planResult) return [];
    return planResult.recommended_journey
      ? [planResult.recommended_journey, ...planResult.alternatives]
      : planResult.alternatives;
  }, [planResult]);

  const selectedJourney = useMemo<MultimodalJourneyCandidate | null>(() => {
    if (allOptions.length === 0) return null;
    return allOptions.find((o) => o.journey_id === selectedJourneyId) ?? allOptions[0];
  }, [allOptions, selectedJourneyId]);

  const mapPins = useMemo<MapMarkerPin[]>(() => {
    const pins: MapMarkerPin[] = [];
    if (selectedJourney && selectedJourney.boarding_stops.length > 0 && selectedJourney.alighting_stops.length > 0) {
      const firstLeg = selectedJourney.transport_legs[0];
      const lastLeg = selectedJourney.transport_legs[selectedJourney.transport_legs.length - 1];
      const startPt = firstLeg?.boarding_stop ?? selectedJourney.boarding_stops[0];
      const endPt = lastLeg?.alighting_stop ?? selectedJourney.alighting_stops[selectedJourney.alighting_stops.length - 1];
      pins.push({
        id: 'origin',
        latitude: startPt.latitude,
        longitude: startPt.longitude,
        label: `Start: ${startPt.stop_name}`,
        tone: 'green',
      });
      selectedJourney.interchange_points.forEach((pt, idx) => {
        pins.push({
          id: `transfer-${idx}`,
          latitude: pt.latitude,
          longitude: pt.longitude,
          label: `Transfer: ${pt.stop_name}`,
          tone: 'teal',
        });
      });
      pins.push({
        id: 'dest',
        latitude: endPt.latitude,
        longitude: endPt.longitude,
        label: `Arrive: ${endPt.stop_name}`,
        tone: 'saffron',
      });
      return pins;
    }

    const origQ = origin.trim().toLowerCase();
    const destQ = destination.trim().toLowerCase();
    const allStops = routes.flatMap((r) => r.stops);
    const origMatch = origQ ? allStops.find((s) => s.name.toLowerCase().includes(origQ)) : undefined;
    const destMatch = destQ ? allStops.find((s) => s.name.toLowerCase().includes(destQ)) : undefined;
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
  }, [selectedJourney, routes, origin, destination]);

  return (
    <PageContainer>
      <PageHeader
        title="Multimodal Journey Planner"
        subtitle="RAPTOR bus, simulated metro, and walking recommendations with dynamic replanning"
        actions={
          <StatusBadge tone={isProduction ? 'gold' : 'teal'}>
            {isProduction ? 'UNAVAILABLE (PRODUCTION)' : planResult?.provenance || 'SIMULATED FIXTURE'}
          </StatusBadge>
        }
      />

      <ContentGrid>
        {/* Left 5 Columns: Search Controls & Recommendations */}
        <div className="col-span-5" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          <div className="ui-card" style={{ height: 'auto' }}>
            <SectionHeader
              title="Route Search & Preferences"
              subtitle="Origin, destination, walking radius, and transfer constraints"
            />

            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              <div className="field-group">
                <label className="field-label" htmlFor="jp-origin">Origin Stop / Hub</label>
                <input
                  id="jp-origin"
                  type="text"
                  list="jp-stop-suggestions"
                  className="ui-input"
                  value={origin}
                  onChange={(e) => setOrigin(e.target.value)}
                  placeholder="e.g. Charbagh Station or CCS Airport Metro"
                />
              </div>

              <datalist id="jp-stop-suggestions">
                {(multimodalStops.length > 0
                  ? multimodalStops
                  : Array.from(new Set(routes.flatMap((r) => r.stops.map((s) => s.name))))
                ).map((stopName) => (
                  <option key={stopName} value={stopName} />
                ))}
              </datalist>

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
                  list="jp-stop-suggestions"
                  className="ui-input"
                  value={destination}
                  onChange={(e) => setDestination(e.target.value)}
                  placeholder="e.g. Munshi Pulia or Ekana Stadium"
                />
              </div>

              <div className="field-group">
                <span className="field-label">Transit Mode Filter</span>
                <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                  {(
                    [
                      { key: 'ALL', label: 'All Multimodal' },
                      { key: 'BUS', label: 'Bus Only' },
                      { key: 'METRO', label: 'Metro Only' },
                      { key: 'BUS+METRO', label: 'Bus + Metro' },
                    ] as const
                  ).map((item) => (
                    <button
                      key={item.key}
                      type="button"
                      className={`chip ${modeFilter === item.key ? 'active' : ''}`}
                      onClick={() => setModeFilter(item.key)}
                    >
                      {item.label}
                    </button>
                  ))}
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 8 }}>
                <div className="field-group">
                  <label className="field-label" htmlFor="jp-dep">Departure</label>
                  <input
                    id="jp-dep"
                    type="time"
                    className="ui-input"
                    value={departureTime}
                    onChange={(e) => setDepartureTime(e.target.value)}
                  />
                </div>
                <div className="field-group">
                  <label className="field-label" htmlFor="jp-walk">Max Walk</label>
                  <select
                    id="jp-walk"
                    className="ui-select"
                    value={maxWalkM}
                    onChange={(e) => setMaxWalkM(Number(e.target.value))}
                  >
                    <option value={400}>400 m</option>
                    <option value={800}>800 m</option>
                    <option value={1200}>1200 m</option>
                  </select>
                </div>
                <div className="field-group">
                  <label className="field-label" htmlFor="jp-tx">Max Transfers</label>
                  <select
                    id="jp-tx"
                    className="ui-select"
                    value={maxTransfers}
                    onChange={(e) => setMaxTransfers(Number(e.target.value))}
                  >
                    <option value={0}>Direct (0)</option>
                    <option value={1}>Up to 1</option>
                    <option value={2}>Up to 2</option>
                  </select>
                </div>
              </div>

              {!isProduction && (
                <div className="field-group">
                  <label className="field-label" htmlFor="jp-scenario">Availability Scenario (Demo)</label>
                  <select
                    id="jp-scenario"
                    className="ui-select"
                    value={scenario}
                    onChange={(e) => handleScenarioChange(e.target.value as ScenarioKey)}
                  >
                    <option value="normal">Normal Service</option>
                    <option value="bus_delay">Bus Delay (+12 min on C-101)</option>
                    <option value="service_disruption">Service Disruption (C-101 Unavailable)</option>
                    <option value="missed_transfer">Missed Transfer (+15 min delay)</option>
                    <option value="high_demand">High Corridor Demand</option>
                  </select>
                </div>
              )}

              <div style={{ display: 'flex', gap: 8, marginTop: 4 }}>
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => searchJourneys(origin, destination)}
                  disabled={isLoading || !origin.trim() || !destination.trim() || isProduction}
                  style={{ flex: 1 }}
                >
                  <Search size={15} />
                  {isLoading ? 'Computing RAPTOR Routes…' : 'Find Journeys'}
                </button>
                {planResult && (
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => {
                      setPlanResult(null);
                      setSelectedJourneyId(null);
                      setRecalcNotice(null);
                      setErrorMsg(null);
                    }}
                  >
                    Clear
                  </button>
                )}
              </div>
            </div>
          </div>

          {recalcNotice && recalcNotice.recommendation_changed && (
            <div className="alert alert--warning" role="status">
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6, width: '100%' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <strong><RefreshCw size={13} style={{ display: 'inline', marginRight: 4 }} /> Journey Recalculated</strong>
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    onClick={() => setRecalcNotice(null)}
                  >
                    Dismiss
                  </button>
                </div>
                <span style={{ fontSize: '0.8rem' }}>{recalcNotice.reason}</span>
                {recalcNotice.previous_journey && (
                  <span style={{ fontSize: '0.75rem', opacity: 0.85 }}>
                    Previous: {recalcNotice.previous_journey.total_duration_minutes} min ({recalcNotice.previous_journey.transport_legs.map((l) => l.route_id || l.mode).join(' → ')})
                  </span>
                )}
              </div>
            </div>
          )}

          {/* Results Area */}
          <div className="ui-card" style={{ flex: 1 }}>
            <SectionHeader
              title="Recommended & Alternative Journeys"
              subtitle={
                planResult
                  ? `${allOptions.length} feasible option(s) · ${planResult.walking_graph_imported ? 'OSM Walking Graph' : 'Approximate Straight-Line Walk'}`
                  : 'Enter origin and destination to run RAPTOR'
              }
            />

            {planResult && !planResult.walking_graph_imported && !isProduction && (
              <div className="alert alert--info" role="status" style={{ marginBottom: 10, fontSize: '0.78rem' }}>
                OSM pedestrian graph not imported: dashed walking segments on the map are approximate straight-line connectors, not verified street directions.
              </div>
            )}

            {isLoading ? (
              <LoadingState label="Running multimodal RAPTOR search…" />
            ) : errorMsg || isProduction ? (
              <ErrorState
                title="Verified Schedules Unavailable"
                description={
                  errorMsg ||
                  'No validated GTFS schedule is loaded in production mode.'
                }
              />
            ) : allOptions.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                {allOptions.map((opt, idx) => {
                  const firstTransit = opt.transport_legs.find((l) => l.mode !== 'WALK');
                  const isSelected = selectedJourney?.journey_id === opt.journey_id;
                  return (
                    <div
                      key={opt.journey_id}
                      onClick={() => setSelectedJourneyId(opt.journey_id)}
                      style={{
                        cursor: 'pointer',
                        border: isSelected ? '2px solid var(--nawabi-green)' : '1px solid var(--border)',
                        borderRadius: 'var(--radius-md)',
                        padding: 12,
                        background: isSelected ? 'rgba(49, 91, 70, 0.04)' : 'var(--pearl)',
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                          <strong style={{ fontSize: '1.05rem' }}>{opt.total_duration_minutes} min</strong>
                          <StatusBadge tone={idx === 0 ? 'green' : 'neutral'}>
                            {idx === 0 ? 'RECOMMENDED' : `ALT ${idx}`}
                          </StatusBadge>
                          <StatusBadge tone="gold">{opt.provenance}</StatusBadge>
                        </div>
                        <span className="mono" style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                          {opt.departure_time} → {opt.estimated_arrival_time}
                        </span>
                      </div>

                      <div style={{ fontSize: '0.76rem', color: 'var(--text-secondary)', marginBottom: 8 }}>
                        {opt.transfer_count === 0 ? 'Direct' : `${opt.transfer_count} transfer(s)`} · Walk {Math.round(opt.walking_distance_meters)} m · Wait {opt.waiting_duration_minutes} m
                        {opt.interchange_points.length > 0 && (
                          <span> · Interchange: {opt.interchange_points.map((p) => p.stop_name).join(', ')}</span>
                        )}
                      </div>

                      <div style={{ display: 'flex', flexDirection: 'column', gap: 6, marginBottom: 8 }}>
                        {opt.transport_legs.map((leg, i) => (
                          <div
                            key={i}
                            style={{
                              fontSize: '0.78rem',
                              paddingLeft: 8,
                              borderLeft: `3px solid ${leg.mode === 'METRO' ? 'var(--saffron)' : leg.mode === 'WALK' ? 'var(--muted-teal)' : 'var(--nawabi-green)'}`,
                              display: 'flex',
                              alignItems: 'center',
                              flexWrap: 'wrap',
                              gap: 6,
                            }}
                          >
                            {leg.mode === 'METRO' ? <TrainFront size={13} /> : leg.mode === 'WALK' ? <Footprints size={13} /> : <Bus size={13} />}
                            <StatusBadge tone={leg.mode === 'METRO' ? 'saffron' : leg.mode === 'WALK' ? 'teal' : 'green'}>
                              {leg.mode}
                            </StatusBadge>
                            <span>
                              <strong>{leg.route_id || 'Pedestrian'}</strong>: {leg.boarding_stop.stop_name} → {leg.alighting_stop.stop_name} ({leg.expected_duration_minutes}m)
                              {leg.mode === 'WALK' && leg.is_approximate_geometry ? ' · Approx. straight-line' : ''}
                            </span>
                          </div>
                        ))}
                      </div>

                      {opt.explanations.length > 0 && (
                        <div style={{ fontSize: '0.75rem', color: 'var(--nawabi-green)', marginBottom: 8 }}>
                          {opt.explanations.join(' ')}
                        </div>
                      )}

                      {opt.sustainability && opt.sustainability.availability === 'AVAILABLE' && (
                        <div
                          style={{
                            fontSize: '0.74rem',
                            background: 'rgba(49, 91, 70, 0.06)',
                            border: '1px solid rgba(49, 91, 70, 0.18)',
                            borderRadius: 'var(--radius-sm)',
                            padding: '6px 8px',
                            marginBottom: 8,
                            display: 'flex',
                            flexWrap: 'wrap',
                            gap: 10,
                            alignItems: 'center',
                          }}
                        >
                          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4, fontWeight: 700, color: 'var(--nawabi-green)' }}>
                            <Leaf size={12} />
                            EST. CO₂e Saved: {opt.sustainability.co2_saved_kg?.toFixed(2)} kg
                          </span>
                          <span className="mono" style={{ color: 'var(--text-secondary)' }}>
                            Transit {opt.sustainability.public_transport_co2_kg?.toFixed(2)} kg vs Car {opt.sustainability.baseline_private_co2_kg?.toFixed(2)} kg
                          </span>
                          <span className="mono" style={{ color: 'var(--muted-teal)', fontWeight: 600 }}>
                            Green Score: {opt.sustainability.green_mobility_score}/100
                          </span>
                        </div>
                      )}

                      {firstTransit?.route_id && (
                        <div style={{ display: 'flex', gap: 8 }}>
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            onClick={() => onTrackBus(firstTransit.route_id!)}
                          >
                            Track Corridor
                          </button>
                          <button
                            type="button"
                            className="btn btn-ghost btn-sm"
                            onClick={() => onSaveRoute(firstTransit.route_id!)}
                          >
                            {isRouteSaved(firstTransit.route_id) ? '★ Saved' : '☆ Save'}
                          </button>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            ) : (
              <EmptyState
                title="No Journey Computed"
                description={
                  planResult?.message ||
                  'Use the search panel to compute feasible Bus, Metro, and Walking journeys.'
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
            journeyLegs={selectedJourney?.transport_legs ?? []}
            allowSimulation={!isProduction}
            height={580}
            footerLeft={
              <span>
                {mapPins.length > 0
                  ? `Showing ${mapPins.map((p) => p.label).join(' · ')}`
                  : 'Lucknow corridor map · Search a journey to highlight boarding and transfer stops'}
              </span>
            }
            footerRight={
              <StatusBadge tone={isProduction ? 'neutral' : 'gold'}>
                {isProduction ? 'UNAVAILABLE' : planResult?.provenance || 'SIMULATED'}
              </StatusBadge>
            }
          />
        </div>
      </ContentGrid>
    </PageContainer>
  );
}
