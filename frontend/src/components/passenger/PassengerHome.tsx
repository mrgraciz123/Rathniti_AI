import { useState } from 'react';
import type { NearbyStop, NearbyBus, ServiceAlert } from '../../types';

interface PassengerHomeProps {
  nearbyStops: NearbyStop[];
  nearbyBuses: NearbyBus[];
  alerts: ServiceAlert[];
  onSelectBus: (vehicleId: string) => void;
  onNavigateTab: (tab: 'track' | 'plan' | 'mobility') => void;
  onQuickPlan: (origin: string, destination: string) => void;
}

export default function PassengerHome({
  nearbyStops,
  nearbyBuses,
  alerts,
  onSelectBus,
  onNavigateTab,
  onQuickPlan,
}: PassengerHomeProps) {
  const [sourceQuery, setSourceQuery] = useState('');
  const [destQuery, setDestQuery] = useState('');

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onQuickPlan(sourceQuery || 'Charbagh Station', destQuery || 'Munshi Pulia');
    onNavigateTab('plan');
  };

  const handlePresetSelect = (origin: string, dest: string) => {
    setSourceQuery(origin);
    setDestQuery(dest);
    onQuickPlan(origin, dest);
    onNavigateTab('plan');
  };

  return (
    <div className="passenger-home-container">
      {/* Hero Welcome Card */}
      <div className="passenger-hero-card">
        <div className="passenger-hero-badge">
          <span>📍 LUCKNOW METROPOLITAN TRANSIT</span>
        </div>
        <h2 className="passenger-hero-title">Where are you heading today?</h2>
        <p className="passenger-hero-subtitle">
          Real-time bus tracking, smart journey planning, and crowd intelligence across Lucknow
        </p>

        {/* Search Bar Box */}
        <form className="passenger-search-form" onSubmit={handleSearchSubmit}>
          <div className="search-input-group">
            <span className="search-icon">🟢</span>
            <input
              type="text"
              placeholder="From: e.g. Charbagh Station"
              value={sourceQuery}
              onChange={(e) => setSourceQuery(e.target.value)}
              className="passenger-input"
            />
          </div>

          <div className="search-input-group">
            <span className="search-icon">🔴</span>
            <input
              type="text"
              placeholder="To: e.g. Munshi Pulia / Ekana Stadium"
              value={destQuery}
              onChange={(e) => setDestQuery(e.target.value)}
              className="passenger-input"
            />
          </div>

          <button type="submit" className="btn-passenger-primary">
            🔍 Find Best Bus Routes
          </button>
        </form>

        {/* Quick Route Shortcuts */}
        <div className="quick-presets-row">
          <span style={{ fontSize: '0.75rem', color: '#94a3b8', fontWeight: 600 }}>Frequent:</span>
          <button
            type="button"
            className="preset-pill"
            onClick={() => handlePresetSelect('Charbagh Station', 'Munshi Pulia')}
          >
            Charbagh &rarr; Munshi Pulia
          </button>
          <button
            type="button"
            className="preset-pill"
            onClick={() => handlePresetSelect('Hazratganj Square', 'Ekana Stadium')}
          >
            Hazratganj &rarr; Ekana
          </button>
          <button
            type="button"
            className="preset-pill"
            onClick={() => handlePresetSelect('Alambagh Terminal', 'Engineering College')}
          >
            Alambagh &rarr; Engg College
          </button>
        </div>
      </div>

      {/* Live Alerts Notification Bar */}
      {alerts.length > 0 && (
        <div className="passenger-alerts-marquee">
          <span className="alert-badge">ANNOUNCEMENT</span>
          <span className="alert-text">{alerts[0].title}: {alerts[0].description}</span>
        </div>
      )}

      {/* Nearby Buses (Approaching Now) */}
      <section className="passenger-section">
        <div className="passenger-section-header">
          <div>
            <h3 className="section-title-clean">Approaching Buses Nearby</h3>
            <p className="section-sub-clean">Live synthetic telemetry from nearest transit corridors</p>
          </div>
          <button
            type="button"
            className="btn-link"
            onClick={() => onNavigateTab('track')}
          >
            View Live Map &rarr;
          </button>
        </div>

        <div className="nearby-buses-grid">
          {nearbyBuses.slice(0, 4).map((bus) => (
            <div
              key={bus.vehicle_id}
              className="passenger-bus-card"
              onClick={() => {
                onSelectBus(bus.vehicle_id);
                onNavigateTab('track');
              }}
            >
              <div className="bus-card-top">
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <span className="bus-emoji">🚌</span>
                  <div>
                    <span className="bus-id-tag">{bus.vehicle_id}</span>
                    <div style={{ fontSize: '0.72rem', color: '#94a3b8', marginTop: '2px' }}>
                      {bus.route_name.split(':')[0]}
                    </div>
                  </div>
                </div>

                <div className="bus-eta-badge">
                  <span className="eta-number">{bus.eta_min}</span>
                  <span className="eta-unit">min</span>
                </div>
              </div>

              <div className="bus-card-bottom">
                <span className="bus-dist-text">
                  📍 {(bus.distance_m / 1000).toFixed(1)} km away &bull; {bus.speed_kmph.toFixed(0)} km/h
                </span>
                <span
                  className={`crowd-badge ${
                    bus.occupancy === 'HIGH'
                      ? 'crowd-high'
                      : bus.occupancy === 'MODERATE'
                      ? 'crowd-mid'
                      : 'crowd-low'
                  }`}
                >
                  {bus.occupancy === 'HIGH' ? '🔴 Crowded' : bus.occupancy === 'MODERATE' ? '🟡 Moderate' : '🟢 Seats Avail'}
                </span>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Nearby Bus Stops */}
      <section className="passenger-section" style={{ marginTop: '1.5rem' }}>
        <div className="passenger-section-header">
          <div>
            <h3 className="section-title-clean">Nearest Transit Stops</h3>
            <p className="section-sub-clean">Walkable boarding locations in Lucknow central corridor</p>
          </div>
        </div>

        <div className="nearby-stops-list">
          {nearbyStops.map((stop) => (
            <div key={stop.stop_id} className="stop-item-card">
              <div className="stop-info-left">
                <div className="stop-pin-icon">🚏</div>
                <div>
                  <h4 className="stop-name">{stop.name}</h4>
                  <span className="stop-corridor-sub">
                    Served by {stop.route_id}
                  </span>
                </div>
              </div>

              <div className="stop-walk-right">
                <span className="walk-time">{stop.walking_time_min} min walk</span>
                <span className="walk-distance">{stop.distance_m}m away</span>
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
