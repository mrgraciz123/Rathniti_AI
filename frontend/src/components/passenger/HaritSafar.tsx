import { useState } from 'react';
import { Leaf, Footprints, Bus, CarFront, Calculator } from 'lucide-react';
import { API_BASE_URL } from '../../apiConfig';
import type { MultimodalJourneyCandidate, RecommendJourneyResponse } from '../../types';
import {
  PageContainer,
  PageHeader,
  ContentGrid,
  SectionHeader,
  MetricCard,
  StatusBadge,
  EmptyState,
} from '../ui/LayoutPrimitives';

interface HaritSafarProps {
  plannedJourneys?: MultimodalJourneyCandidate[];
  isProduction?: boolean;
}

const SAMPLE_CORRIDORS = [
  { label: 'CCS Airport Metro → Ekana Stadium (Bus + Metro)', origin: 'CCS Airport Metro', destination: 'Ekana Stadium' },
  { label: 'Charbagh Station → Munshi Pulia (Bus)', origin: 'Charbagh Station', destination: 'Munshi Pulia' },
  { label: 'Charbagh Metro → Munshi Pulia Metro (Metro)', origin: 'Charbagh Metro', destination: 'Munshi Pulia Metro' },
];

export default function HaritSafar({
  plannedJourneys = [],
  isProduction = false,
}: HaritSafarProps) {
  const [sampleJourney, setSampleJourney] = useState<MultimodalJourneyCandidate | null>(null);
  const [isEvaluating, setIsEvaluating] = useState(false);
  const [evalError, setEvalError] = useState<string | null>(null);

  const activeJourneys = plannedJourneys.length > 0 ? plannedJourneys : sampleJourney ? [sampleJourney] : [];
  const validImpacts = activeJourneys
    .map((j) => j.sustainability)
    .filter((s): s is NonNullable<typeof s> => Boolean(s && s.availability === 'AVAILABLE'));

  const totalCo2Saved = validImpacts.reduce((acc, s) => acc + (s.co2_saved_kg || 0), 0);
  const totalWalkKm = validImpacts.reduce((acc, s) => acc + (s.walking_distance_km || 0), 0);
  const totalTransitKm = validImpacts.reduce((acc, s) => acc + (s.public_transit_distance_km || 0), 0);
  const totalTripsAvoided = validImpacts.reduce((acc, s) => acc + (s.estimated_private_trips_avoided || 0), 0);
  const avgGreenScore =
    validImpacts.length > 0
      ? Math.round(validImpacts.reduce((acc, s) => acc + (s.green_mobility_score || 0), 0) / validImpacts.length)
      : null;

  const handleEvaluateSample = async (origin: string, destination: string) => {
    if (isProduction) return;
    setIsEvaluating(true);
    setEvalError(null);
    try {
      const res = await fetch(`${API_BASE_URL}/api/journeys/recommend`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          origin,
          destination,
          departure_time: '08:00',
          preferences: { max_walking_distance_m: 800, max_transfers: 2, allowed_modes: ['BUS', 'METRO', 'WALK'] },
        }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: RecommendJourneyResponse = await res.json();
      if (data.recommended_journey) {
        setSampleJourney(data.recommended_journey);
      } else {
        setEvalError(data.message || 'No feasible journey found for this corridor.');
      }
    } catch {
      setEvalError('Unable to reach journey sustainability calculator.');
    } finally {
      setIsEvaluating(false);
    }
  };

  return (
    <PageContainer>
      <PageHeader
        title="Harit Safar — Green Mobility"
        subtitle="Estimated modal-shift carbon savings, walking contribution, and avoided private vehicle trips"
        actions={
          <StatusBadge tone={isProduction ? 'neutral' : validImpacts.length > 0 ? 'green' : 'gold'}>
            {isProduction ? 'UNAVAILABLE (PRODUCTION)' : 'SIMULATED SESSION ESTIMATES'}
          </StatusBadge>
        }
      />

      <div className="alert alert--info" role="status">
        <div>
          <strong>Simulated Session Estimates:</strong>{' '}
          {isProduction
            ? 'Verified commuter trip logs are not connected in production mode.'
            : 'Totals below are SIMULATED SESSION ESTIMATES aggregated from journeys you evaluated in this browser session (TTW for Bus/Car, Scope-2 grid for Metro; no personal GPS tracking, no measured citywide emissions).'}
        </div>
      </div>

      {/* Row 1: 4 Impact Metric Cards */}
      <ContentGrid>
        <div className="col-span-3">
          <MetricCard
            label="Estimated CO₂e Saved"
            value={!isProduction && validImpacts.length > 0 ? `${totalCo2Saved.toFixed(2)} kg` : 'Unavailable'}
            sub={validImpacts.length > 0 ? `Across ${validImpacts.length} evaluated trip(s)` : 'Plan or evaluate a journey below'}
            icon={<Leaf size={16} />}
            accentColor="var(--nawabi-green)"
            mono
          />
        </div>
        <div className="col-span-3">
          <MetricCard
            label="Public Transit Distance"
            value={!isProduction && validImpacts.length > 0 ? `${totalTransitKm.toFixed(2)} km` : 'Unavailable'}
            sub="Bus + Metro combined (no double-count)"
            icon={<Bus size={16} />}
            accentColor="var(--muted-teal)"
            mono
          />
        </div>
        <div className="col-span-3">
          <MetricCard
            label="Walking Contribution"
            value={!isProduction && validImpacts.length > 0 ? `${totalWalkKm.toFixed(2)} km` : 'Unavailable'}
            sub="First/last-mile & transfer walk"
            icon={<Footprints size={16} />}
            accentColor="var(--saffron)"
            mono
          />
        </div>
        <div className="col-span-3">
          <MetricCard
            label="Est. Car Trips Avoided"
            value={!isProduction && validImpacts.length > 0 ? `${totalTripsAvoided.toFixed(2)}` : 'Unavailable'}
            sub={avgGreenScore !== null ? `Avg Green Score: ${avgGreenScore}/100` : 'Assumes 1.3 pax/private car'}
            icon={<CarFront size={16} />}
            accentColor="var(--antique-gold)"
            mono
          />
        </div>
      </ContentGrid>

      <ContentGrid>
        <div className="col-span-12">
          <div className="ui-card">
            <SectionHeader
              title="Corridor Impact Explorer"
              subtitle="Run a real RAPTOR multimodal search to inspect estimated emissions vs private car baseline"
            />
            {!isProduction && (
              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 12 }}>
                {SAMPLE_CORRIDORS.map((c) => (
                  <button
                    key={c.label}
                    type="button"
                    className="btn btn-secondary btn-sm"
                    disabled={isEvaluating}
                    onClick={() => handleEvaluateSample(c.origin, c.destination)}
                  >
                    <Calculator size={13} /> {c.label}
                  </button>
                ))}
              </div>
            )}

            {evalError && (
              <div className="alert alert--warning" role="alert" style={{ marginBottom: 12 }}>
                {evalError}
              </div>
            )}

            {validImpacts.length === 0 ? (
              <EmptyState
                title={isProduction ? 'Personal Sustainability History Unavailable' : 'No Evaluated Journeys Yet'}
                description={
                  isProduction
                    ? 'Once verified trip logging is enabled, actual progress will appear here.'
                    : 'Use Journey Plan or click a corridor button above to compute estimated CO₂e savings and Green Mobility Score.'
                }
              />
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {activeJourneys.map((j) => {
                  const s = j.sustainability;
                  if (!s || s.availability !== 'AVAILABLE') return null;
                  return (
                    <div
                      key={j.journey_id}
                      style={{
                        padding: 12,
                        borderRadius: 'var(--radius-md)',
                        background: 'var(--pearl)',
                        border: '1px solid var(--border)',
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8, marginBottom: 6 }}>
                        <strong>
                          {j.origin} → {j.destination} ({j.total_duration_minutes} min)
                        </strong>
                        <div style={{ display: 'flex', gap: 6 }}>
                          <StatusBadge tone="green">Green Score {s.green_mobility_score}/100</StatusBadge>
                          <StatusBadge tone="gold">ESTIMATED · {j.provenance}</StatusBadge>
                        </div>
                      </div>
                      <div className="mono" style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginBottom: 4 }}>
                        Bus {s.bus_distance_km} km · Metro {s.metro_distance_km} km · Walk {s.walking_distance_km} km · Public CO₂e: {s.public_transport_co2_kg ?? 0} kg · Car Baseline: {s.baseline_private_co2_kg != null ? `${s.baseline_private_co2_kg} kg` : 'Unavailable'} · Saved: {s.co2_saved_kg != null ? `${s.co2_saved_kg} kg` : 'Unavailable'}
                      </div>
                      <div style={{ fontSize: '0.74rem', color: 'var(--text-muted)' }}>
                        {s.assumptions_summary}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </ContentGrid>

      <ContentGrid>
        <div className="col-span-6">
          <div className="ui-card">
            <SectionHeader
              title="Green Mobility Recommendations"
              subtitle="Actionable corridor choices for Lucknow commuters"
            />
            <ul style={{ paddingLeft: 18, display: 'flex', flexDirection: 'column', gap: 8, fontSize: '0.84rem', color: 'var(--text-secondary)' }}>
              <li>Prefer the Charbagh ↔ Hazratganj transit corridor during peak hours to reduce single-occupant car trips.</li>
              <li>Combine UPMRC North–South Metro trunks with short feeder bus legs for lower per-passenger CO₂e.</li>
              <li>Walk short stop-access legs under 600 m instead of single-occupancy motorized rides.</li>
            </ul>
          </div>
        </div>

        <div className="col-span-6">
          <div className="ui-card">
            <SectionHeader
              title="Methodology & Assumptions"
              subtitle="Documented factors & zero double-counting"
            />
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8, fontSize: '0.84rem', color: 'var(--text-secondary)' }}>
              <p>
                <strong>Emission Factors:</strong> Bus 68 g CO₂e/pkm (30 pax), Metro 28 g CO₂e/pkm (180 pax), Walking 0 g/pkm, vs Private Car baseline 142 g CO₂e/pkm (1.3 pax/vehicle).
              </p>
              <p>
                <strong>Transfer Accounting:</strong> Each leg's physical distance is summed once; interchanges never double-count emissions or avoided trips.
              </p>
            </div>
          </div>
        </div>
      </ContentGrid>
    </PageContainer>
  );
}
