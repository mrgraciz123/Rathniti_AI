import type { ChaloStatus } from '../types';

export interface SyncNotification {
  type: 'success' | 'error';
  text: string;
}

interface ChaloIntegrationCardProps {
  status: ChaloStatus | null;
  onSetProvider: (provider: 'MOCK' | 'OFFICIAL_API') => void;
  onSyncTelemetry: () => void;
  isSyncing: boolean;
  syncNotification: SyncNotification | null;
  isProduction?: boolean;
}

export default function ChaloIntegrationCard({
  status,
  onSetProvider,
  onSyncTelemetry,
  isSyncing,
  syncNotification,
  isProduction = false,
}: ChaloIntegrationCardProps) {
  const currentProvider = status?.provider || (isProduction ? 'OFFICIAL_API' : 'MOCK');
  const displayStatus = status?.status || (isProduction ? 'UNAVAILABLE' : currentProvider === 'MOCK' ? 'SIMULATED_DEMO_READY' : 'STANDBY');
  const isOnline = !isProduction && (currentProvider === 'MOCK' || Boolean(status?.auth_configured));

  return (
    <div className="card chalo-card">
      <div className="card-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <div className="chalo-logo-badge">CHALO ADAPTER</div>
          <div>
            <h2 className="card-title">Chalo Transit Integration Adapter</h2>
            <p className="card-desc">
              Modular integration gateway for passenger-facing transit telemetry and GTFS-RT corridor feeds
            </p>
          </div>
        </div>

        <div className={`status-pill ${isOnline ? 'status-online' : 'status-offline'}`}>
          <span className="status-indicator-dot" />
          {displayStatus}
        </div>
      </div>

      {/* Provider Selector Switch */}
      {!isProduction && <div className="chalo-provider-select" style={{ marginTop: '1.25rem' }}>
        <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--deep-slate)' }}>
          Active Provider Adapter:
        </span>
        <div className="fleet-filters">
          <button
            type="button"
            className={`filter-btn ${currentProvider === 'MOCK' ? 'active' : ''}`}
            onClick={() => onSetProvider('MOCK')}
          >
            ● MOCK (Simulated Lucknow Feed)
          </button>
          <button
            type="button"
            className={`filter-btn ${currentProvider === 'OFFICIAL_API' ? 'active' : ''}`}
            onClick={() => onSetProvider('OFFICIAL_API')}
          >
            ● OFFICIAL API (Enterprise Gateway)
          </button>
        </div>
      </div>}

      {/* Robust Status Banner: Colors based explicitly on notification type, never provider */}
      {syncNotification && (
        <div
          className={syncNotification.type === 'error' ? 'error-banner' : 'success-banner'}
          style={{ marginTop: '1rem' }}
          role="alert"
        >
          <span>{syncNotification.type === 'error' ? '⚠️' : '✓'}</span>
          <span>{syncNotification.text}</span>
        </div>
      )}

      {/* Adapter Status Details */}
      <div className="kv-list" style={{ marginTop: '1.25rem' }}>
        <div className="kv-item">
          <span className="kv-label">Integration State</span>
          <span className="kv-value" style={{ color: isOnline ? 'var(--nawabi-green)' : 'var(--color-error)' }}>
            {status?.message || (isProduction ? 'No authorized provider is connected; live data is unavailable.' : currentProvider === 'MOCK' ? 'Development-only synthetic feed.' : 'Official provider is not configured.')}
          </span>
        </div>
        <div className="kv-item">
          <span className="kv-label">Authentication Credentials</span>
          <span className="kv-value">
            {isProduction ? 'Unavailable' : currentProvider === 'MOCK' ? 'Development fixture only' : 'Not configured'}
          </span>
        </div>
        <div className="kv-item">
          <span className="kv-label">Data Mode</span>
          <span className="kv-value">
            <span className="sim-source-tag">{status?.data_source || (isProduction ? 'UNAVAILABLE' : 'SIMULATED')}</span>
          </span>
        </div>
        <div className="kv-item">
          <span className="kv-label">Last Successful Telemetry Sync</span>
          <span className="kv-value">{status?.last_sync || (isProduction ? 'Never connected' : 'Development fixture')}</span>
        </div>
        <div className="kv-item">
          <span className="kv-label">Vehicles Monitored</span>
          <span className="kv-value">{status?.vehicles_synced ?? (isProduction ? 'Unavailable' : '5 Development Units')}</span>
        </div>
      </div>

      {/* Compliance & Safety Guarantee Box */}
      <div className="safety-box" style={{ marginTop: '1.25rem', padding: '1rem', background: 'rgba(182, 154, 106, 0.08)', border: '1px solid rgba(182, 154, 106, 0.25)', borderRadius: 'var(--radius-md)' }}>
        <h4 style={{ fontSize: '0.82rem', color: 'var(--saffron)', fontWeight: 'bold', textTransform: 'uppercase', marginBottom: '0.3rem' }}>
          🛡️ Enterprise Compliance & Non-Intrusive Guarantee
        </h4>
        <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', lineHeight: '1.4' }}>
          Rathniti AI strictly prohibits unauthenticated scraping or reverse-engineering of consumer APIs.
          Live production feeds are enabled exclusively via official authorized enterprise partner contracts.
          In demonstration mode, all transit positions conform to standard normalized GTFS-RT schemas.
        </p>
      </div>

      {/* Actions */}
      {!isProduction && <div style={{ marginTop: '1.25rem', display: 'flex', gap: '0.75rem', justifyContent: 'flex-end' }}>
        <button
          type="button"
          className="btn-primary"
          onClick={onSyncTelemetry}
          disabled={isSyncing}
        >
          {isSyncing ? 'Syncing Telemetry...' : '↻ Ingest & Normalize Telemetry'}
        </button>
      </div>}
    </div>
  );
}
