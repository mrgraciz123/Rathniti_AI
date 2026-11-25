import { useState } from 'react';
import { RefreshCw, Edit3, Check, X } from 'lucide-react';
import type { Route, Vehicle } from '../../types';
import {
  PageContainer,
  PageHeader,
  ContentGrid,
  SectionHeader,
  StatusBadge,
  DataTable,
  EmptyState,
} from '../ui/LayoutPrimitives';
import MapPanel from '../ui/MapPanel';

interface LiveFleetProps {
  vehicles: Vehicle[];
  routes: Route[];
  onUpdateVehicle: (vehicleId: string, updates: Partial<Vehicle>) => void;
  onRefresh: () => void;
  isLoading: boolean;
  isProduction?: boolean;
}

export default function LiveFleet({
  vehicles,
  routes,
  onUpdateVehicle,
  onRefresh,
  isLoading,
  isProduction = false,
}: LiveFleetProps) {
  const [selectedVehicleId, setSelectedVehicleId] = useState<string | null>(
    vehicles[0]?.vehicle_id || null
  );
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editRoute, setEditRoute] = useState('');
  const [editStatus, setEditStatus] = useState<Vehicle['status']>('IN_TRANSIT');

  const selectedVehicle = vehicles.find((v) => v.vehicle_id === selectedVehicleId) || null;

  const startEdit = (v: Vehicle) => {
    setEditingId(v.vehicle_id);
    setEditRoute(v.route_id);
    setEditStatus(v.status);
  };

  const saveEdit = (v: Vehicle) => {
    onUpdateVehicle(v.vehicle_id, {
      route_id: editRoute,
      status: editStatus,
      latitude: v.latitude,
      longitude: v.longitude,
      speed_kmph: editStatus === 'STOPPED' || editStatus === 'IDLE' ? 0 : v.speed_kmph,
      capacity: v.capacity,
    });
    setEditingId(null);
  };

  const toneForStatus = (status: Vehicle['status']) => {
    if (status === 'IN_TRANSIT') return 'green';
    if (status === 'STOPPED') return 'saffron';
    if (status === 'MAINTENANCE') return 'error';
    return 'gold';
  };

  return (
    <PageContainer>
      <PageHeader
        title="Live Fleet & Dispatch"
        subtitle="Select any vehicle row to inspect its map position and provenance"
        actions={
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={onRefresh}
            disabled={isLoading || isProduction}
          >
            <RefreshCw size={13} />
            {isLoading ? 'Refreshing…' : 'Refresh Fleet'}
          </button>
        }
      />

      {/* 7:5 Split: Vehicle Table (7 cols) | Map + Detail Panel (5 cols) */}
      <ContentGrid>
        <div className="col-span-7">
          <div className="ui-card">
            <SectionHeader
              title="Fleet Registry"
              subtitle={
                isProduction
                  ? 'Live vehicle telemetry unavailable until authorized provider connects'
                  : `${vehicles.length} vehicles in SQLite registry`
              }
            />

            {vehicles.length === 0 ? (
              <EmptyState
                title="No Fleet Records"
                description="Vehicle records are unavailable in production mode without a verified live feed."
              />
            ) : (
              <DataTable>
                <thead>
                  <tr>
                    <th>Vehicle ID</th>
                    <th>Status</th>
                    <th>Route</th>
                    <th>Last Updated</th>
                    <th>Source</th>
                    <th>Dispatch</th>
                  </tr>
                </thead>
                <tbody>
                  {vehicles.map((v) => {
                    const isEditing = editingId === v.vehicle_id;
                    const isSelected = selectedVehicleId === v.vehicle_id;
                    return (
                      <tr
                        key={v.vehicle_id}
                        className={isSelected ? 'is-selected' : ''}
                        onClick={() => setSelectedVehicleId(v.vehicle_id)}
                        style={{ cursor: 'pointer' }}
                      >
                        <td className="mono" style={{ fontWeight: 700 }}>{v.vehicle_id}</td>
                        <td>
                          {isEditing ? (
                            <select
                              className="ui-select"
                              value={editStatus}
                              onClick={(e) => e.stopPropagation()}
                              onChange={(e) => setEditStatus(e.target.value as Vehicle['status'])}
                            >
                              <option value="IN_TRANSIT">IN_TRANSIT</option>
                              <option value="STOPPED">STOPPED</option>
                              <option value="IDLE">IDLE</option>
                              <option value="MAINTENANCE">MAINTENANCE</option>
                            </select>
                          ) : (
                            <StatusBadge tone={toneForStatus(v.status)}>{v.status}</StatusBadge>
                          )}
                        </td>
                        <td>
                          {isEditing ? (
                            <select
                              className="ui-select"
                              value={editRoute}
                              onClick={(e) => e.stopPropagation()}
                              onChange={(e) => setEditRoute(e.target.value)}
                            >
                              {routes.map((r) => (
                                <option key={r.route_id} value={r.route_id}>{r.route_id}</option>
                              ))}
                            </select>
                          ) : (
                            <span className="mono">{v.route_id}</span>
                          )}
                        </td>
                        <td className="mono" style={{ fontSize: '0.74rem', color: 'var(--text-secondary)' }}>
                          {v.last_updated ? new Date(v.last_updated).toLocaleTimeString() : '—'}
                        </td>
                        <td>
                          <StatusBadge tone={v.is_simulated !== false ? 'gold' : 'green'}>
                            {v.data_source || 'SIMULATED'}
                          </StatusBadge>
                        </td>
                        <td onClick={(e) => e.stopPropagation()}>
                          {isEditing ? (
                            <div style={{ display: 'flex', gap: 4 }}>
                              <button
                                type="button"
                                className="btn btn-green btn-sm"
                                onClick={() => saveEdit(v)}
                                aria-label="Save"
                              >
                                <Check size={13} />
                              </button>
                              <button
                                type="button"
                                className="btn btn-ghost btn-sm"
                                onClick={() => setEditingId(null)}
                                aria-label="Cancel"
                              >
                                <X size={13} />
                              </button>
                            </div>
                          ) : (
                            <button
                              type="button"
                              className="btn btn-secondary btn-sm"
                              onClick={() => startEdit(v)}
                            >
                              <Edit3 size={12} /> Edit
                            </button>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </DataTable>
            )}
          </div>
        </div>

        <div className="col-span-5" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          <MapPanel
            routes={routes}
            vehicles={vehicles}
            selectedVehicleId={selectedVehicleId}
            onSelectVehicle={setSelectedVehicleId}
            allowSimulation={!isProduction}
            height={340}
            footerLeft={<span>Selected: {selectedVehicle?.vehicle_id || 'None'}</span>}
          />

          <div className="ui-card" style={{ height: 'auto' }}>
            <SectionHeader
              title="Selected Vehicle Telemetry"
              subtitle={selectedVehicle ? selectedVehicle.vehicle_id : 'Click a table row or pin'}
            />
            {selectedVehicle ? (
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10, fontSize: '0.8rem' }}>
                <div>
                  <span style={{ color: 'var(--text-muted)', display: 'block', fontSize: '0.7rem' }}>ROUTE</span>
                  <strong className="mono">{selectedVehicle.route_id}</strong>
                </div>
                <div>
                  <span style={{ color: 'var(--text-muted)', display: 'block', fontSize: '0.7rem' }}>SPEED</span>
                  <strong className="mono">{selectedVehicle.speed_kmph.toFixed(1)} km/h</strong>
                </div>
                <div>
                  <span style={{ color: 'var(--text-muted)', display: 'block', fontSize: '0.7rem' }}>COORDINATES</span>
                  <strong className="mono">
                    {selectedVehicle.latitude.toFixed(4)}°N, {selectedVehicle.longitude.toFixed(4)}°E
                  </strong>
                </div>
                <div>
                  <span style={{ color: 'var(--text-muted)', display: 'block', fontSize: '0.7rem' }}>PROVENANCE</span>
                  <StatusBadge tone={selectedVehicle.is_simulated !== false ? 'gold' : 'green'}>
                    {selectedVehicle.data_source}
                  </StatusBadge>
                </div>
              </div>
            ) : (
              <EmptyState title="No Vehicle Selected" description="Select any vehicle from the table to inspect details." />
            )}
          </div>
        </div>
      </ContentGrid>
    </PageContainer>
  );
}

