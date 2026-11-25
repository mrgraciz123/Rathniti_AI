import { useState } from 'react';
import { Bell, Bookmark, MessageSquare, Settings, Trash2 } from 'lucide-react';
import type { Route, ServiceAlert, UserSavedData } from '../../types';
import {
  PageContainer,
  PageHeader,
  ContentGrid,
  SectionHeader,
  StatusBadge,
  EmptyState,
} from '../ui/LayoutPrimitives';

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
    onUpdateSavedData({
      savedRoutes: savedData.savedRoutes.filter((r) => r !== routeId),
    });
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
    <PageContainer>
      <PageHeader
        title="Meri Sawari"
        subtitle="Saved corridors, commute preferences, service announcements, and feedback"
        actions={<StatusBadge tone="teal">Commuter Profile</StatusBadge>}
      />

      {/* Row 1: Saved Routes (6 cols) + Commute Preferences (6 cols) */}
      <ContentGrid>
        <div className="col-span-6">
          <div className="ui-card">
            <SectionHeader
              title={`Saved Routes (${savedData.savedRoutes.length})`}
              subtitle="Bookmarked Lucknow transit corridors"
              action={<Bookmark size={16} style={{ color: 'var(--nawabi-green)' }} />}
            />

            {savedData.savedRoutes.length === 0 ? (
              <EmptyState
                icon={<Bookmark size={18} />}
                title="No Saved Routes"
                description="Save any corridor from Journey Planner or Live Track to access it quickly here."
              />
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {savedData.savedRoutes.map((rId) => {
                  const rObj = routes.find((r) => r.route_id === rId);
                  return (
                    <div
                      key={rId}
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        padding: '10px 12px',
                        borderRadius: 'var(--radius-md)',
                        background: 'var(--pearl)',
                        border: '1px solid var(--border-subtle)',
                        gap: 12,
                      }}
                    >
                      <div style={{ minWidth: 0 }}>
                        <span className="mono" style={{ fontSize: '0.74rem', fontWeight: 700, color: 'var(--nawabi-green)' }}>
                          {rId}
                        </span>
                        <div style={{ fontSize: '0.84rem', fontWeight: 600, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                          {rObj ? rObj.name : rId}
                        </div>
                      </div>
                      <div style={{ display: 'flex', gap: 6, flexShrink: 0 }}>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => onTrackRoute(rId)}
                        >
                          Track
                        </button>
                        <button
                          type="button"
                          className="btn btn-ghost btn-sm"
                          onClick={() => handleRemoveSavedRoute(rId)}
                          aria-label={`Remove ${rId}`}
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        <div className="col-span-6">
          <div className="ui-card">
            <SectionHeader
              title="Commute Preferences"
              subtitle="Stored locally in your browser"
              action={<Settings size={16} style={{ color: 'var(--muted-teal)' }} />}
            />

            <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              <label
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  gap: 16,
                  padding: '10px 12px',
                  borderRadius: 'var(--radius-md)',
                  background: 'var(--pearl)',
                  border: '1px solid var(--border-subtle)',
                  cursor: 'pointer',
                }}
              >
                <div>
                  <div style={{ fontWeight: 600, fontSize: '0.86rem' }}>Prefer Direct Routes</div>
                  <div style={{ fontSize: '0.76rem', color: 'var(--text-secondary)' }}>
                    Prioritize single-seat rides without Hazratganj transfers when available
                  </div>
                </div>
                <input
                  type="checkbox"
                  checked={savedData.preferDirectOnly}
                  onChange={(e) => onUpdateSavedData({ preferDirectOnly: e.target.checked })}
                  style={{ width: 18, height: 18, accentColor: 'var(--nawabi-green)' }}
                />
              </label>

              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  gap: 16,
                  padding: '10px 12px',
                  borderRadius: 'var(--radius-md)',
                  background: 'var(--pearl)',
                  border: '1px solid var(--border-subtle)',
                }}
              >
                <div>
                  <div style={{ fontWeight: 600, fontSize: '0.86rem' }}>Arrival Lead Notification</div>
                  <div style={{ fontSize: '0.76rem', color: 'var(--text-secondary)' }}>
                    Advisory alert threshold before bus reaches boarding stop
                  </div>
                </div>
                <select
                  className="ui-select"
                  style={{ width: 140 }}
                  value={savedData.preferredNotifyMin}
                  onChange={(e) => onUpdateSavedData({ preferredNotifyMin: Number(e.target.value) })}
                  aria-label="Arrival lead notification time"
                >
                  <option value={3}>3 min before</option>
                  <option value={5}>5 min before</option>
                  <option value={10}>10 min before</option>
                </select>
              </div>
            </div>
          </div>
        </div>
      </ContentGrid>

      {/* Row 2: Notifications & Service Announcements (12 cols) */}
      <ContentGrid>
        <div className="col-span-12">
          <div className="ui-card">
            <SectionHeader
              title={`Notifications & Service Announcements (${alerts.length})`}
              subtitle="Corridor advisories and operational updates"
              action={<Bell size={16} style={{ color: 'var(--saffron)' }} />}
            />

            {alerts.length === 0 ? (
              <EmptyState
                icon={<Bell size={18} />}
                title="No Active Announcements"
                description="No service advisories are currently reported for Lucknow corridors."
              />
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {alerts.map((al) => (
                  <div
                    key={al.alert_id}
                    className={`alert ${
                      al.severity === 'WARNING'
                        ? 'alert--warning'
                        : al.severity === 'SUCCESS'
                        ? 'alert--success'
                        : 'alert--info'
                    }`}
                  >
                    <div style={{ flex: 1 }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, flexWrap: 'wrap' }}>
                        <strong>{al.title}</strong>
                        <span className="mono" style={{ fontSize: '0.74rem' }}>{al.corridor}</span>
                      </div>
                      <p style={{ marginTop: 2 }}>{al.description}</p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </ContentGrid>

      {/* Row 3: Commuter Feedback Form (12 cols) */}
      <ContentGrid>
        <div className="col-span-12">
          <div className="ui-card">
            <SectionHeader
              title="Commuter Feedback"
              subtitle="Report crowding, delays, or route suggestions (local prototype form)"
              action={<MessageSquare size={16} style={{ color: 'var(--nawabi-green)' }} />}
            />

            {feedbackSubmitted ? (
              <div className="alert alert--success" role="alert">
                Feedback recorded locally for prototype evaluation. Thank you.
              </div>
            ) : (
              <form
                onSubmit={handleFeedbackSubmit}
                style={{ display: 'flex', flexDirection: 'column', gap: 12, maxWidth: 720 }}
              >
                <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                  {(
                    [
                      ['CROWDING', 'Overcrowded Bus'],
                      ['DELAY', 'Service Delay'],
                      ['SUGGESTION', 'Route Suggestion'],
                    ] as const
                  ).map(([key, label]) => (
                    <button
                      key={key}
                      type="button"
                      className={`chip ${feedbackCategory === key ? 'active' : ''}`}
                      onClick={() => setFeedbackCategory(key)}
                    >
                      {label}
                    </button>
                  ))}
                </div>

                <div className="field-group">
                  <label className="field-label" htmlFor="commuter-feedback">Details</label>
                  <textarea
                    id="commuter-feedback"
                    className="ui-textarea"
                    rows={3}
                    placeholder="Describe stop, corridor, and time of observation…"
                    value={feedbackComment}
                    onChange={(e) => setFeedbackComment(e.target.value)}
                  />
                </div>

                <div>
                  <button
                    type="submit"
                    className="btn btn-primary"
                    disabled={!feedbackComment.trim()}
                  >
                    Submit Feedback
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      </ContentGrid>
    </PageContainer>
  );
}
