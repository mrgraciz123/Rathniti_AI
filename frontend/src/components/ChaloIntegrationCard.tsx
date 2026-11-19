import type { ChaloStatus } from '../types';

interface ChaloIntegrationCardProps {
  status: ChaloStatus | null;
  onSetProvider: (provider: 'MOCK' | 'OFFICIAL_API') => void;
  onSyncTelemetry: () => void;
  isSyncing: boolean;
  syncMessage: string | null;
}

export default function ChaloIntegrationCard({
  status,
  onSetProvider,
  onSyncTelemetry,
  isSyncing,
  syncMessage,
}: ChaloIntegrationCardProps) {
  return (
    <div className="card chalo-card">
      <div className="card-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <div className="chalo-logo-badge">CHALO</div>
          <div>
            <h2 className="card-title">Chalo Transit Integration Adapter</h2>
            <p className="card-desc">
              Modular integration gateway for passenger-facing transit telemetry and GTFS-RT corridor feeds
            </p>
          </div>
        </div>

        <div
          className={`status-pill ${
            status?.provider === 'MOCK'
              ? 'status-online'
              : status?.auth_configured
              ? 'status-online'
              : 'status-offline'
          }`}
        >
          <span className="status-indicator-dot" />
          {status?.status || 'INITIALIZING'}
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
            className={`filter-btn ${status?.provider === 'MOCK' ? 'active' : ''}`}
            onClick={() => onSetProvider('MOCK')}
          >
            ● MOCK (Simulated Lucknow Feed)
          </button>
          <button
            type="button"
            className={`filter-btn ${status?.provider === 'OFFICIAL_API' ? 'active' : ''}`}
            onClick={() => onSetProvider('OFFICIAL_API')}
          >
            ● OFFICIAL API (Enterprise Placeholder)
          </button>
        </div>
      </div>

      {syncMessage && (
        <div
          className={status?.provider === 'OFFICIAL_API' ? 'error-banner' : 'success-banner'}
          style={{ marginTop: '1rem' }}
          role="alert"
        >
          <span>{status?.provider === 'OFFICIAL_API' ? '⚠️' : '✓'}</span>
          <span>{syncMessage}</span>
        </div>
      )}

      {/* Adapter Status Details */}
      <div className="kv-list" style={{ marginTop: '1.25rem' }}>
        <div className="kv-item">
          <span className="kv-label">Integration State</span>
          <span className="kv-value" style={{ color: status?.auth_configured ? '#10b981' : '#fb7185' }}>
            {status?.message || 'Ready'}
          </span>
        </div>
        <div className="kv-item">
          <span className="kv-label">Authentication Credentials</span>
          <span className="kv-value">
            {status?.auth_configured ? 'Synthetic Credentials Active' : 'Unconfigured (CHALO_API_KEY Missing)'}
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
          <span className="kv-value">{status?.last_sync || 'Never'}</span>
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
          Rathniti AI strictly prohibits unauthenticated scraping or reverse engineering of consumer APIs.
          Live production feeds are strictly enabled exclusively via official authorized enterprise partner contracts.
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
