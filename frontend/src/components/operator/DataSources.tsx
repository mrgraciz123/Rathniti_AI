import { useEffect, useState } from 'react';
import { RefreshCw, Database } from 'lucide-react';
import type { ChaloStatus, SyncNotification } from '../../types';
import { API_BASE_URL } from '../../apiConfig';
import {
  PageContainer,
  PageHeader,
  ContentGrid,
  SectionHeader,
  StatusBadge,
  DataTable,
} from '../ui/LayoutPrimitives';

interface DataSourcesProps {
  chaloStatus: ChaloStatus | null;
  onSetProvider: (provider: 'MOCK' | 'OFFICIAL_API') => void;
  onSyncTelemetry: () => void;
  isSyncing: boolean;
  syncNotification: SyncNotification | null;
  isProduction?: boolean;
  isDemoMode?: boolean;
}

interface NetworkDataStatus {
  available?: boolean;
  source?: string;
  node_count?: number;
  edge_count?: number;
  message?: string;
}

export default function DataSources({
  chaloStatus,
  onSetProvider,
  onSyncTelemetry,
  isSyncing,
  syncNotification,
  isProduction = false,
  isDemoMode = false,
}: DataSourcesProps) {
  const [walkingStatus, setWalkingStatus] = useState<NetworkDataStatus | null>(null);
  const [roadStatus, setRoadStatus] = useState<NetworkDataStatus | null>(null);

  useEffect(() => {
    fetch(`${API_BASE_URL}/api/walking/data-status`)
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => setWalkingStatus(d))
      .catch(() => setWalkingStatus(null));

    fetch(`${API_BASE_URL}/api/road/data-status`)
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => setRoadStatus(d))
      .catch(() => setRoadStatus(null));
  }, []);

  const currentProvider = chaloStatus?.provider || (isProduction ? 'OFFICIAL_API' : 'MOCK');

  return (
    <PageContainer>
      <PageHeader
        title="Data Sources & Provenance"
        subtitle="Inspect external telemetry adapters, OSM network imports, and verification rules"
        actions={
          !isProduction && !isDemoMode ? (
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={onSyncTelemetry}
              disabled={isSyncing}
            >
              <RefreshCw size={13} />
              {isSyncing ? 'Syncing…' : 'Sync Partner Telemetry'}
            </button>
          ) : isDemoMode ? (
            <StatusBadge tone="gold">READ-ONLY DEMO</StatusBadge>
          ) : undefined
        }
      />

      {syncNotification && (
        <div
          className={`alert ${syncNotification.type === 'error' ? 'alert--warning' : 'alert--success'}`}
          role="alert"
        >
          {syncNotification.text}
        </div>
      )}

      {isDemoMode && (
        <div className="alert alert--info" role="status">
          <div>
            <strong>Demo Mode Governance:</strong> Provider credential configuration, telemetry sync, and provider switching are disabled in read-only demo mode. Unconnected live feeds remain <span className="mono">NOT_CONFIGURED</span> / <span className="mono">UNAVAILABLE</span>.
          </div>
        </div>
      )}

      {/* Structured Tables */}
      <ContentGrid>
        <div className="col-span-12">
          <div className="ui-card">
            <SectionHeader
              title="Provenance Classification Standards"
              subtitle="Rathniti strictly separates simulated, static, and authorized live data"
            />
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              <StatusBadge tone="green">OFFICIAL_STATIC</StatusBadge>
              <StatusBadge tone="teal">AUTHORIZED_LIVE</StatusBadge>
              <StatusBadge tone="green">MANUAL_VERIFIED</StatusBadge>
              <StatusBadge tone="gold">SIMULATED</StatusBadge>
              <StatusBadge tone="saffron">UNVERIFIED</StatusBadge>
              <StatusBadge tone="neutral">UNAVAILABLE</StatusBadge>
            </div>
          </div>
        </div>

        <div className="col-span-12">
          <div className="ui-card">
            <SectionHeader
              title="Telemetry & Partner Adapters"
              subtitle="Live partner credentials remain gated behind official authorization"
              action={
                !isProduction && !isDemoMode ? (
                  <div style={{ display: 'flex', gap: 6 }}>
                    <button
                      type="button"
                      className={`chip ${currentProvider === 'MOCK' ? 'active' : ''}`}
                      onClick={() => onSetProvider('MOCK')}
                    >
                      MOCK Feed
                    </button>
                    <button
                      type="button"
                      className={`chip ${currentProvider === 'OFFICIAL_API' ? 'active' : ''}`}
                      onClick={() => onSetProvider('OFFICIAL_API')}
                    >
                      OFFICIAL API
                    </button>
                  </div>
                ) : isDemoMode ? (
                  <StatusBadge tone="neutral">Adapter controls disabled in demo mode</StatusBadge>
                ) : undefined
              }
            />

            <DataTable>
              <thead>
                <tr>
                  <th>Adapter / Feed</th>
                  <th>Mode</th>
                  <th>State</th>
                  <th>Last Sync</th>
                  <th>Vehicles</th>
                  <th>Provenance</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <Database size={14} style={{ color: 'var(--nawabi-green)' }} />
                      <strong>Simulated Telemetry Gateway (Chalo / LCTSL — Not Connected)</strong>
                    </div>
                  </td>
                  <td className="mono">{currentProvider}</td>
                  <td>
                    <StatusBadge tone={isProduction ? 'error' : chaloStatus ? 'gold' : 'neutral'}>
                      {chaloStatus?.status || (isProduction ? 'AUTH_REQUIRED' : 'UNAVAILABLE')}
                    </StatusBadge>
                  </td>
                  <td className="mono">{chaloStatus?.last_sync || 'Unavailable'}</td>
                  <td className="mono">{chaloStatus ? chaloStatus.vehicles_synced : 'Unavailable'}</td>
                  <td>
                    <StatusBadge tone={isProduction || !chaloStatus ? 'neutral' : 'gold'}>
                      {chaloStatus?.data_source || 'UNAVAILABLE'}
                    </StatusBadge>
                  </td>
                </tr>
              </tbody>
            </DataTable>
          </div>
        </div>

        <div className="col-span-12">
          <div className="ui-card">
            <SectionHeader
              title="Local Geographic & Network Datasets"
              subtitle="OpenStreetMap walking and road graphs stored in local SQLite/graph storage"
            />
            <DataTable>
              <thead>
                <tr>
                  <th>Dataset</th>
                  <th>Status</th>
                  <th>Nodes</th>
                  <th>Edges</th>
                  <th>Attribution</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td><strong>Pedestrian Walking Network (M3)</strong></td>
                  <td>
                    <StatusBadge tone={walkingStatus?.available ? 'green' : 'neutral'}>
                      {walkingStatus?.available ? 'LOADED' : 'NOT IMPORTED'}
                    </StatusBadge>
                  </td>
                  <td className="mono">{walkingStatus?.node_count ?? '—'}</td>
                  <td className="mono">{walkingStatus?.edge_count ?? '—'}</td>
                  <td>OpenStreetMap (ODbL)</td>
                </tr>
                <tr>
                  <td><strong>Lucknow Road Network Graph</strong></td>
                  <td>
                    <StatusBadge tone={roadStatus?.available ? 'green' : 'neutral'}>
                      {roadStatus?.available ? 'LOADED' : 'NOT IMPORTED'}
                    </StatusBadge>
                  </td>
                  <td className="mono">{roadStatus?.node_count ?? '—'}</td>
                  <td className="mono">{roadStatus?.edge_count ?? '—'}</td>
                  <td>OpenStreetMap (ODbL)</td>
                </tr>
                <tr>
                  <td><strong>Official LCTSL Route &amp; Timetable Reference</strong></td>
                  <td><StatusBadge tone="green">OFFICIAL_STATIC</StatusBadge></td>
                  <td className="mono">22 timetable + 8 route-list</td>
                  <td className="mono">Missing freq: UNKNOWN</td>
                  <td>citybus.upgov.net &amp; lctsl.co.in (static reference; no stop coords)</td>
                </tr>
                <tr>
                  <td><strong>Dev Bus &amp; Metro Simulation Fixtures</strong></td>
                  <td><StatusBadge tone="gold">SIMULATED</StatusBadge></td>
                  <td className="mono">30 stops</td>
                  <td className="mono">4 Bus + 1 Metro</td>
                  <td>gtfs_dev_fixture + METRO-LKO-NS (Demo/Dev only)</td>
                </tr>
              </tbody>
            </DataTable>
          </div>
        </div>
      </ContentGrid>
    </PageContainer>
  );
}

