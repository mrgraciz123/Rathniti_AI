import { useState, useEffect } from 'react';
import type { JourneyPlanResponse, Stop } from '../../types';

interface JourneyPlannerProps {
  initialOrigin?: string;
  initialDestination?: string;
  onTrackBus: (routeId: string) => void;
  onSaveRoute: (routeId: string) => void;
  isRouteSaved: (routeId: string) => boolean;
}

export default function JourneyPlanner({
  initialOrigin = 'Charbagh Station',
  initialDestination = 'Munshi Pulia',
  onTrackBus,
  onSaveRoute,
  isRouteSaved,
}: JourneyPlannerProps) {
  const [origin, setOrigin] = useState(initialOrigin);
  const [destination, setDestination] = useState(initialDestination);
  const [planResult, setPlanResult] = useState<JourneyPlanResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [allStops, setAllStops] = useState<Stop[]>([]);

  // Load stops for autocomplete / selector
  useEffect(() => {
    fetch('http://localhost:8000/api/passenger/stops')
      .then((res) => res.json())
      .then((data) => {
        if (data.stops) setAllStops(data.stops);
      })
      .catch((err) => console.error(err));
  }, []);

  const searchJourneys = (orig: string, dest: string) => {
    setIsLoading(true);
    fetch(
      `http://localhost:8000/api/passenger/journey-plan?origin=${encodeURIComponent(
        orig
      )}&destination=${encodeURIComponent(dest)}`
    )
      .then((res) => res.json())
      .then((data: JourneyPlanResponse) => {
        setPlanResult(data);
      })
      .catch((err) => console.error(err))
      .finally(() => setIsLoading(false));
  };

  useEffect(() => {
    searchJourneys(initialOrigin, initialDestination);
  }, [initialOrigin, initialDestination]);

  const handleSwap = () => {
    const temp = origin;
    setOrigin(destination);
    setDestination(temp);
    searchJourneys(destination, temp);
  };

  return (
    <div className="journey-planner-container">
      {/* Search Header Card */}
      <div className="card journey-search-box">
        <h3 className="section-title-clean" style={{ marginBottom: '0.25rem' }}>
          Lucknow Multi-Modal Journey Planner
        </h3>
        <p className="section-sub-clean" style={{ marginBottom: '1.25rem' }}>
          Smart itinerary search with direct corridor ranking and Hazratganj interchange intelligence
        </p>

        <div className="journey-inputs-grid">
          <div className="journey-input-wrapper">
            <span className="input-dot green" />
            <div style={{ flex: 1 }}>
              <label className="input-label">FROM (BOARDING STOP / HUB)</label>
              <input
                type="text"
                className="passenger-input-field"
                value={origin}
                onChange={(e) => setOrigin(e.target.value)}
                placeholder="e.g. Charbagh Station"
                list="stops-datalist"
              />
            </div>
          </div>

          <button
            type="button"
            className="btn-swap-stops"
            onClick={handleSwap}
            title="Swap Origin and Destination"
          >
            ⇅
          </button>

          <div className="journey-input-wrapper">
            <span className="input-dot red" />
            <div style={{ flex: 1 }}>
              <label className="input-label">TO (DESTINATION STOP / HUB)</label>
              <input
                type="text"
                className="passenger-input-field"
                value={destination}
                onChange={(e) => setDestination(e.target.value)}
                placeholder="e.g. Munshi Pulia"
                list="stops-datalist"
              />
            </div>
          </div>

          <datalist id="stops-datalist">
            {allStops.map((s) => (
              <option key={s.stop_id} value={s.name} />
            ))}
          </datalist>

          <button
            type="button"
            className="btn-passenger-primary"
            onClick={() => searchJourneys(origin, destination)}
            disabled={isLoading}
          >
            {isLoading ? 'Finding Best Routes...' : 'Search Available Itineraries'}
          </button>
        </div>

        {/* Quick Presets */}
        <div className="planner-quick-presets">
          <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Popular corridors:</span>
          <button
            type="button"
            className="preset-tiny-btn"
            onClick={() => {
              setOrigin('Charbagh Station');
              setDestination('Munshi Pulia');
              searchJourneys('Charbagh Station', 'Munshi Pulia');
            }}
          >
            Charbagh &rarr; Munshi Pulia (Direct)
          </button>
          <button
            type="button"
            className="preset-tiny-btn"
            onClick={() => {
              setOrigin('Charbagh Station');
              setDestination('Ekana Stadium');
              searchJourneys('Charbagh Station', 'Ekana Stadium');
            }}
          >
            Charbagh &rarr; Ekana Stadium (Interchange)
          </button>
          <button
            type="button"
            className="preset-tiny-btn"
            onClick={() => {
              setOrigin('Alambagh Terminal');
              setDestination('Engineering College');
              searchJourneys('Alambagh Terminal', 'Engineering College');
            }}
          >
            Alambagh &rarr; Engg College
          </button>
        </div>
      </div>

      {/* Results Section */}
      <div className="journey-results-section" style={{ marginTop: '1.5rem' }}>
        <div className="results-header-row">
          <h4 style={{ fontSize: '1rem', color: '#f8fafc', fontWeight: 700 }}>
            Available Route Options ({planResult?.options.length || 0})
          </h4>
          <span className="sim-source-tag">LUCKNOW DEMO</span>
        </div>

        {isLoading ? (
          <div className="card" style={{ padding: '2rem', textAlign: 'center', color: '#94a3b8' }}>
            Calculating best bus combinations across Lucknow...
          </div>
        ) : planResult && planResult.options.length > 0 ? (
          <div className="journey-cards-list">
            {planResult.options.map((opt) => (
              <div key={opt.journey_id} className="journey-option-card">
                {/* Top Badge & Duration */}
                <div className="journey-card-header">
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
                    <span className="journey-duration-number">{opt.total_duration_min} min</span>
                    {opt.badge && <span className="journey-badge-pill">{opt.badge}</span>}
                  </div>

                  <div className="journey-fare-info">
                    <span className="fare-tag">₹{opt.fare_inr}</span>
                    <span
                      className={`crowd-badge ${
                        opt.crowd_level === 'HIGH'
                          ? 'crowd-high'
                          : opt.crowd_level === 'MODERATE'
                          ? 'crowd-mid'
                          : 'crowd-low'
                      }`}
                    >
                      {opt.crowd_level === 'HIGH' ? 'Crowded' : opt.crowd_level === 'MODERATE' ? 'Moderate' : 'Seats Available'}
                    </span>
                  </div>
                </div>

                {/* Subtitle Details */}
                <div className="journey-meta-sub">
                  <span>{opt.transfers === 0 ? '✓ Direct Bus' : `⇄ ${opt.transfers} Transfer`}</span>
                  <span>&bull;</span>
                  <span>Walking ~{opt.walking_distance_m}m</span>
                </div>

                {/* Leg Breakdown Timeline */}
                <div className="journey-legs-container">
                  {opt.legs.map((leg, lIdx) => (
                    <div key={lIdx} className="journey-leg-row">
                      <div className="leg-indicator" style={{ background: leg.color }} />
                      <div className="leg-details">
                        <div className="leg-title-row">
                          <span className="leg-route-badge" style={{ borderColor: leg.color }}>
                            {leg.route_id}
                          </span>
                          <span className="leg-route-name">{leg.route_name.split(':')[0]}</span>
                          <span className="leg-time-tag">~{leg.duration_min}m</span>
                        </div>
                        <div className="leg-stop-flow">
                          <span>Board at: <strong>{leg.from_stop}</strong></span>
                          <span> &rarr; </span>
                          <span>Alight at: <strong>{leg.to_stop}</strong></span>
                          <span style={{ color: '#94a3b8', fontSize: '0.75rem' }}> ({leg.stops_count} stops)</span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>

                {/* Bottom Actions */}
                <div className="journey-card-actions">
                  <button
                    type="button"
                    className="btn-tiny-action"
                    onClick={() => onTrackBus(opt.legs[0].route_id)}
                  >
                    📍 Track Bus on Live Map
                  </button>

                  <button
                    type="button"
                    className={`btn-tiny-action ${isRouteSaved(opt.legs[0].route_id) ? 'active' : ''}`}
                    onClick={() => onSaveRoute(opt.legs[0].route_id)}
                  >
                    {isRouteSaved(opt.legs[0].route_id) ? '★ Saved' : '☆ Save Route'}
                  </button>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="card" style={{ padding: '2rem', textAlign: 'center', color: '#94a3b8' }}>
            No routes found matching your query. Try searching &ldquo;Charbagh Station&rdquo; to &ldquo;Munshi Pulia&rdquo;.
          </div>
        )}
      </div>
    </div>
  );
}
