import { useEffect, useState } from 'react';
import { RefreshCw, Database } from 'lucide-react';
import type { ChaloStatus } from '../../types';
import type { SyncNotification } from '../ChaloIntegrationCard';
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
          !isProduction && (
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={onSyncTelemetry}
              disabled={isSyncing}
            >
              <RefreshCw size={13} />
              {isSyncing ? 'Syncing…' : 'Sync Partner Telemetry'}
            </button>
          )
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

      {/* Structured Tables */}
      <ContentGrid>
        <div className="col-span-12">
          <div className="ui-card">
            <SectionHeader
              title="Telemetry & Partner Adapters"
              subtitle="Live partner credentials remain gated behind official authorization"
              action={
                !isProduction && (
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
                )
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
                      <strong>Chalo / LCTSL Telemetry Gateway</strong>
                    </div>
                  </td>
                  <td className="mono">{currentProvider}</td>
                  <td>
                    <StatusBadge tone={isProduction ? 'error' : currentProvider === 'MOCK' ? 'gold' : 'neutral'}>
                      {chaloStatus?.status || (isProduction ? 'AUTH_REQUIRED' : 'STANDBY')}
                    </StatusBadge>
                  </td>
                  <td className="mono">{chaloStatus?.last_sync || 'Never'}</td>
                  <td className="mono">{chaloStatus?.vehicles_synced ?? (isProduction ? '0' : '5')}</td>
                  <td>
                    <StatusBadge tone={isProduction ? 'error' : 'gold'}>
                      {chaloStatus?.data_source || (isProduction ? 'UNAVAILABLE' : 'SIMULATED')}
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
              </tbody>
            </DataTable>
          </div>
        </div>
      </ContentGrid>
    </PageContainer>
  );
}

