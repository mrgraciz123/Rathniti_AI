import { useState } from 'react';
import type { Route, ServiceAlert, UserSavedData } from '../../types';

interface MyMobilityProps {
  savedData: UserSavedData;
  onUpdateSavedData: (updates: Partial<UserSavedData>) => void;
  routes: Route[];
  alerts: ServiceAlert[];
  onTrackRoute: (routeId: string) => void;
}

export default function MyMobility({
  savedData,
  onUpdateSavedData,
  routes,
  alerts,
  onTrackRoute,
}: MyMobilityProps) {
  const [feedbackCategory, setFeedbackCategory] = useState<'CROWDING' | 'DELAY' | 'SUGGESTION'>('CROWDING');
  const [feedbackComment, setFeedbackComment] = useState('');
  const [feedbackSubmitted, setFeedbackSubmitted] = useState(false);

  const handleRemoveSavedRoute = (routeId: string) => {
    const updated = savedData.savedRoutes.filter((r) => r !== routeId);
    onUpdateSavedData({ savedRoutes: updated });
  };

  const handleFeedbackSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!feedbackComment.trim()) return;
    setFeedbackSubmitted(true);
    setTimeout(() => {
      setFeedbackComment('');
      setFeedbackSubmitted(false);
    }, 4000);
  };

  return (
    <div className="my-mobility-container">
      {/* Header */}
      <div className="card-header" style={{ marginBottom: '1.25rem' }}>
        <div>
          <h2 className="card-title">My Mobility & Commuter Profile</h2>
          <p className="card-desc">
            Personal transit bookmarks, travel preferences, and Lucknow service alerts
          </p>
        </div>
        <span className="tag-badge royal-badge">PASSENGER PROFILE</span>
      </div>

      <div className="grid-two-column">
        {/* Saved Routes Section */}
        <div className="card">
          <div className="card-header" style={{ marginBottom: '1rem' }}>
            <h3 style={{ fontSize: '1rem', color: '#f8fafc', fontWeight: 700 }}>
              ★ Saved Transit Routes ({savedData.savedRoutes.length})
            </h3>
          </div>

          {savedData.savedRoutes.length === 0 ? (
            <div style={{ color: '#94a3b8', fontSize: '0.85rem', padding: '1rem 0' }}>
              No saved routes yet. Tap &ldquo;Save Route&rdquo; on any bus or journey itinerary to bookmark your daily commute.
            </div>
          ) : (
            <div className="saved-routes-list">
              {savedData.savedRoutes.map((rId) => {
                const rObj = routes.find((r) => r.route_id === rId);
                const rName = rObj ? rObj.name : rId;

                return (
                  <div key={rId} className="saved-route-item">
                    <div>
                      <span className="route-badge">{rId}</span>
                      <div style={{ fontSize: '0.85rem', fontWeight: 600, color: '#f8fafc', marginTop: '4px' }}>
                        {rName}
                      </div>
                    </div>

                    <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                      <button
                        type="button"
                        className="btn-tiny btn-edit"
                        onClick={() => onTrackRoute(rId)}
                      >
                        📍 Track
                      </button>
                      <button
                        type="button"
                        className="btn-tiny btn-cancel"
                        onClick={() => handleRemoveSavedRoute(rId)}
                        title="Remove from saved"
                      >
                        ✕
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Travel Preferences Section */}
        <div className="card">
          <h3 style={{ fontSize: '1rem', color: '#f8fafc', fontWeight: 700, marginBottom: '1rem' }}>
            ⚙ Commute Preferences
          </h3>

          <div className="preferences-form">
            <div className="pref-toggle-row">
              <div>
                <strong style={{ fontSize: '0.85rem', color: '#f8fafc' }}>
                  Prefer Direct Routes
                </strong>
                <p style={{ fontSize: '0.75rem', color: '#94a3b8' }}>
                  Filter out itineraries requiring transfers at Hazratganj when direct options exist.
                </p>
              </div>
              <input
                type="checkbox"
                checked={savedData.preferDirectOnly}
                onChange={(e) => onUpdateSavedData({ preferDirectOnly: e.target.checked })}
                style={{ width: '18px', height: '18px', cursor: 'pointer' }}
              />
            </div>

            <div className="pref-toggle-row" style={{ marginTop: '1rem' }}>
              <div>
                <strong style={{ fontSize: '0.85rem', color: '#f8fafc' }}>
                  Bus Arrival Notifications
                </strong>
                <p style={{ fontSize: '0.75rem', color: '#94a3b8' }}>
                  Simulated lead time alert before your scheduled bus arrives at your stop.
                </p>
              </div>
              <select
                className="select-input"
                value={savedData.preferredNotifyMin}
                onChange={(e) => onUpdateSavedData({ preferredNotifyMin: Number(e.target.value) })}
              >
                <option value={3}>3 min before</option>
                <option value={5}>5 min before</option>
                <option value={10}>10 min before</option>
              </select>
            </div>
          </div>
        </div>
      </div>

      {/* Service Announcements & Live Notifications */}
      <div className="card" style={{ marginTop: '1.5rem' }}>
        <h3 style={{ fontSize: '1rem', color: '#f8fafc', fontWeight: 700, marginBottom: '1rem' }}>
          📢 Live Lucknow Transit Announcements ({alerts.length})
        </h3>

        <div className="alerts-list-full">
          {alerts.map((al) => (
            <div key={al.alert_id} className={`alert-card-row ${al.severity.toLowerCase()}`}>
              <div className="alert-icon-col">
                {al.severity === 'SUCCESS' ? '🟢' : al.severity === 'WARNING' ? '🟡' : '🔵'}
              </div>
              <div className="alert-content-col">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline' }}>
                  <h4 style={{ fontSize: '0.9rem', color: '#f8fafc', fontWeight: 600 }}>{al.title}</h4>
                  <span style={{ fontSize: '0.72rem', color: '#94a3b8' }}>{al.corridor}</span>
                </div>
                <p style={{ fontSize: '0.8rem', color: '#cbd5e1', marginTop: '2px' }}>
                  {al.description}
                </p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Commuter Feedback Form */}
      <div className="card" style={{ marginTop: '1.5rem' }}>
        <h3 style={{ fontSize: '1rem', color: '#f8fafc', fontWeight: 700, marginBottom: '0.25rem' }}>
          💬 Report Transit Issue / Commuter Feedback
        </h3>
        <p style={{ fontSize: '0.8rem', color: '#94a3b8', marginBottom: '1rem' }}>
          Help Rathniti AI improve fleet scheduling and crowd advisory predictions for Lucknow
        </p>

        {feedbackSubmitted ? (
          <div className="success-banner" role="alert">
            <span>✓</span>
            <span>Thank you! Your simulated feedback has been submitted to Rathniti transit dispatch.</span>
          </div>
        ) : (
          <form onSubmit={handleFeedbackSubmit} className="feedback-form">
            <div style={{ display: 'flex', gap: '0.75rem', marginBottom: '0.75rem', flexWrap: 'wrap' }}>
              <label style={{ fontSize: '0.8rem', color: '#cbd5e1', display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
                <input
                  type="radio"
                  name="cat"
                  checked={feedbackCategory === 'CROWDING'}
                  onChange={() => setFeedbackCategory('CROWDING')}
                />
                Overcrowded Bus
              </label>
              <label style={{ fontSize: '0.8rem', color: '#cbd5e1', display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
                <input
                  type="radio"
                  name="cat"
                  checked={feedbackCategory === 'DELAY'}
                  onChange={() => setFeedbackCategory('DELAY')}
                />
                Bus Delayed
              </label>
              <label style={{ fontSize: '0.8rem', color: '#cbd5e1', display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
                <input
                  type="radio"
                  name="cat"
                  checked={feedbackCategory === 'SUGGESTION'}
                  onChange={() => setFeedbackCategory('SUGGESTION')}
                />
                Route Suggestion
              </label>
            </div>

            <textarea
              className="passenger-textarea"
              rows={3}
              placeholder="e.g. Bus RTH-101 was full at Hazratganj Metro during 6 PM rush hour..."
              value={feedbackComment}
              onChange={(e) => setFeedbackComment(e.target.value)}
            />

            <button
              type="submit"
              className="btn-passenger-primary"
              style={{ alignSelf: 'flex-start', marginTop: '0.5rem' }}
              disabled={!feedbackComment.trim()}
            >
              Submit Commuter Report
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
