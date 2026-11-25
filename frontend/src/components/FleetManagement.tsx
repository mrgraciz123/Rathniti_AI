import { useState } from 'react';
import type { Vehicle, Route } from '../types';

interface FleetManagementProps {
  vehicles: Vehicle[];
  routes: Route[];
  onUpdateVehicle: (vehicleId: string, updates: Partial<Vehicle>) => void;
  onRefresh: () => void;
  isLoading: boolean;
}

type StatusFilter = 'ALL' | 'IN_TRANSIT' | 'STOPPED' | 'IDLE';

export default function FleetManagement({
  vehicles,
  routes,
  onUpdateVehicle,
  onRefresh,
  isLoading,
}: FleetManagementProps) {
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('ALL');
  const [editingVehicleId, setEditingVehicleId] = useState<string | null>(null);
  const [selectedRoute, setSelectedRoute] = useState<string>('');
  const [selectedStatus, setSelectedStatus] = useState<Vehicle['status']>('IN_TRANSIT');

  const filtered = vehicles.filter((v) => {
    if (statusFilter === 'ALL') return true;
    return v.status === statusFilter;
  });

  const handleStartEdit = (v: Vehicle) => {
    setEditingVehicleId(v.vehicle_id);
    setSelectedRoute(v.route_id);
    setSelectedStatus(v.status);
  };

  const handleSaveEdit = (v: Vehicle) => {
    onUpdateVehicle(v.vehicle_id, {
      route_id: selectedRoute,
      status: selectedStatus,
      latitude: v.latitude,
      longitude: v.longitude,
      speed_kmph: selectedStatus === 'STOPPED' || selectedStatus === 'IDLE' ? 0.0 : v.speed_kmph,
      capacity: v.capacity,
    });
    setEditingVehicleId(null);
  };

  return (
    <div className="card fleet-management-card">
      <div className="fleet-header-row">
        <div>
          <h2 className="card-title">Simulated Fleet Operations & Reallocation</h2>
          <p className="card-desc">
            Direct dispatch and route assignment controls backed by persistent SQLite storage
          </p>
        </div>

        <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
          <div className="fleet-filters">
            <button
              type="button"
              className={`filter-btn ${statusFilter === 'ALL' ? 'active' : ''}`}
              onClick={() => setStatusFilter('ALL')}
            >
              All ({vehicles.length})
            </button>
            <button
              type="button"
              className={`filter-btn ${statusFilter === 'IN_TRANSIT' ? 'active' : ''}`}
              onClick={() => setStatusFilter('IN_TRANSIT')}
            >
              In Transit ({vehicles.filter((v) => v.status === 'IN_TRANSIT').length})
            </button>
            <button
              type="button"
              className={`filter-btn ${statusFilter === 'STOPPED' ? 'active' : ''}`}
              onClick={() => setStatusFilter('STOPPED')}
            >
              Stopped ({vehicles.filter((v) => v.status === 'STOPPED').length})
            </button>
            <button
              type="button"
              className={`filter-btn ${statusFilter === 'IDLE' ? 'active' : ''}`}
              onClick={() => setStatusFilter('IDLE')}
            >
              Idle ({vehicles.filter((v) => v.status === 'IDLE').length})
            </button>
          </div>

          <button
            type="button"
            className="filter-btn"
            onClick={onRefresh}
            disabled={isLoading}
          >
            {isLoading ? 'Refreshing...' : '↻ Refresh Fleet'}
          </button>
        </div>
      </div>

      <div className="table-container" style={{ marginTop: '1rem' }}>
        <table className="fleet-table">
          <thead>
            <tr>
              <th>Vehicle ID</th>
              <th>Assigned Corridor</th>
              <th>Operational Status</th>
              <th>Speed</th>
              <th>Coordinates</th>
              <th>Capacity</th>
              <th>Data Source</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((v) => {
              const isEditing = editingVehicleId === v.vehicle_id;

              return (
                <tr key={v.vehicle_id}>
                  <td>
                    <div className="vehicle-id-cell">
                      <span>🚌</span>
                      <span style={{ fontWeight: 'bold' }}>{v.vehicle_id}</span>
                    </div>
                  </td>

                  {/* Corridor */}
                  <td>
                    {isEditing ? (
                      <select
                        className="select-input"
                        value={selectedRoute}
                        onChange={(e) => setSelectedRoute(e.target.value)}
                      >
                        {routes.map((r) => (
                          <option key={r.route_id} value={r.route_id}>
                            {r.route_id} ({r.name.split(':')[0]})
                          </option>
                        ))}
                      </select>
                    ) : (
                      <span className="route-badge">{v.route_id}</span>
                    )}
                  </td>

                  {/* Status */}
                  <td>
                    {isEditing ? (
                      <select
                        className="select-input"
                        value={selectedStatus}
                        onChange={(e) => setSelectedStatus(e.target.value as Vehicle['status'])}
                      >
                        <option value="IN_TRANSIT">IN_TRANSIT</option>
                        <option value="STOPPED">STOPPED</option>
                        <option value="IDLE">IDLE</option>
                        <option value="MAINTENANCE">MAINTENANCE</option>
                      </select>
                    ) : (
                      <span
                        className={`veh-status ${
                          v.status === 'IN_TRANSIT'
                            ? 'veh-status-transit'
                            : v.status === 'STOPPED'
                            ? 'veh-status-stopped'
                            : 'veh-status-idle'
                        }`}
                      >
                        <span className="status-indicator-dot" />
                        {v.status.replace('_', ' ')}
                      </span>
                    )}
                  </td>

                  {/* Speed */}
                  <td>
                    <span className="speed-meter">{v.speed_kmph.toFixed(1)} km/h</span>
                  </td>

                  {/* Coordinates */}
                  <td>
                    <span className="coord-display">
                      {v.latitude.toFixed(4)}°N, {v.longitude.toFixed(4)}°E
                    </span>
                  </td>

                  {/* Capacity */}
                  <td style={{ color: 'var(--text-secondary)' }}>
                    {v.capacity} seats
                  </td>

                  {/* Source */}
                  <td>
                    <span className="sim-source-tag">{v.provenance?.provider_name ?? v.source_name ?? v.data_source}</span>
                    <small style={{ display: 'block', color: 'var(--text-secondary)' }}>
                      {v.provenance?.freshness ?? 'UNKNOWN'} · {v.provenance?.verification_status ?? 'UNKNOWN'}
                      <br />Updated: {v.provenance?.recorded_at ? new Date(v.provenance.recorded_at).toLocaleString() : 'Unavailable'}
                    </small>
                  </td>

                  {/* Actions */}
                  <td>
                    {isEditing ? (
                      <div style={{ display: 'flex', gap: '0.4rem' }}>
                        <button
                          type="button"
                          className="btn-tiny btn-save"
                          onClick={() => handleSaveEdit(v)}
                        >
                          Save
                        </button>
                        <button
                          type="button"
                          className="btn-tiny btn-cancel"
                          onClick={() => setEditingVehicleId(null)}
                        >
                          Cancel
                        </button>
                      </div>
                    ) : (
                      <button
                        type="button"
                        className="btn-tiny btn-edit"
                        onClick={() => handleStartEdit(v)}
                      >
                        ✎ Edit
                      </button>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
