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
}

export default function ChaloIntegrationCard({
  status,
  onSetProvider,
  onSyncTelemetry,
  isSyncing,
  syncNotification,
}: ChaloIntegrationCardProps) {
  const currentProvider = status?.provider || 'MOCK';
  const displayStatus = status?.status || (currentProvider === 'MOCK' ? 'SIMULATED_DEMO_READY' : 'STANDBY');
  const isOnline = currentProvider === 'MOCK' || Boolean(status?.auth_configured);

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
      <div className="chalo-provider-select" style={{ marginTop: '1.25rem' }}>
        <span style={{ fontSize: '0.85rem', fontWeight: 600, color: '#f8fafc' }}>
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
      </div>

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
          <span className="kv-value" style={{ color: isOnline ? '#10b981' : '#fb7185' }}>
            {status?.message || (currentProvider === 'MOCK' ? 'Operating in synthetic Chalo Partner Feed mode for Lucknow.' : 'Official enterprise API credentials not configured.')}
          </span>
        </div>
        <div className="kv-item">
          <span className="kv-label">Authentication Credentials</span>
          <span className="kv-value">
            {currentProvider === 'MOCK' ? 'Synthetic Partner Credentials Active' : 'Unconfigured (CHALO_API_KEY required for live feed)'}
          </span>
        </div>
        <div className="kv-item">
          <span className="kv-label">Data Mode</span>
          <span className="kv-value">
            <span className="sim-source-tag">{status?.data_source || 'SIMULATED'}</span>
          </span>
        </div>
        <div className="kv-item">
          <span className="kv-label">Last Successful Telemetry Sync</span>
          <span className="kv-value">{status?.last_sync || 'Local simulation active'}</span>
        </div>
        <div className="kv-item">
          <span className="kv-label">Vehicles Monitored</span>
          <span className="kv-value">{status?.vehicles_synced ?? 5} Synthetic Units</span>
        </div>
      </div>

      {/* Compliance & Safety Guarantee Box */}
      <div className="safety-box" style={{ marginTop: '1.25rem' }}>
        <h4 style={{ fontSize: '0.82rem', color: '#f59e0b', fontWeight: 'bold', textTransform: 'uppercase', marginBottom: '0.3rem' }}>
          🛡️ Enterprise Compliance & Non-Intrusive Guarantee
        </h4>
        <p style={{ fontSize: '0.8rem', color: '#94a3b8', lineHeight: '1.4' }}>
          Rathniti AI strictly prohibits unauthenticated scraping or reverse-engineering of consumer APIs.
          Live production feeds are enabled exclusively via official authorized enterprise partner contracts.
          In demonstration mode, all transit positions conform to standard normalized GTFS-RT schemas.
        </p>
      </div>

      {/* Actions */}
      <div style={{ marginTop: '1.25rem', display: 'flex', gap: '0.75rem', justifyContent: 'flex-end' }}>
        <button
          type="button"
          className="btn-primary"
          onClick={onSyncTelemetry}
          disabled={isSyncing}
        >
          {isSyncing ? 'Syncing Telemetry...' : '↻ Ingest & Normalize Telemetry'}
        </button>
      </div>
    </div>
  );
}
