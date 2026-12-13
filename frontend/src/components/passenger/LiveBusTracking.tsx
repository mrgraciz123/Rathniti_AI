import { useEffect, useState } from 'react';
import { Bus, Clock, MapPin, Radio, ShieldCheck } from 'lucide-react';
import type { BusDetailResponse, Route, Vehicle } from '../../types';
import { API_BASE_URL } from '../../apiConfig';
import {
  PageContainer,
  PageHeader,
  SectionHeader,
  StatusBadge,
  EmptyState,
  LoadingState,
} from '../ui/LayoutPrimitives';
import MapPanel from '../ui/MapPanel';

interface LiveBusTrackingProps {
  vehicles: Vehicle[];
  routes: Route[];
  selectedVehicleId: string | null;
  onSelectVehicle: (vehicleId: string) => void;
  onSaveRoute: (routeId: string) => void;
  isRouteSaved: (routeId: string) => boolean;
  isProduction?: boolean;
  lastUpdated?: string;
  vehiclesUnavailable?: boolean;
}

export default function LiveBusTracking({
  vehicles,
  routes,
  selectedVehicleId,
  onSelectVehicle,
  onSaveRoute,
  isRouteSaved,
  isProduction = false,
  lastUpdated = 'Never',
  vehiclesUnavailable = false,
}: LiveBusTrackingProps) {
  const [busDetails, setBusDetails] = useState<BusDetailResponse | null>(null);
  const [isLoadingDetails, setIsLoadingDetails] = useState(false);

  const activeVehicle = vehicles.find((v) => v.vehicle_id === selectedVehicleId) || null;
  const activeBusDetails = selectedVehicleId && !isProduction ? busDetails : null;

  useEffect(() => {
    if (!selectedVehicleId || isProduction) {
      return;
    }

    let mounted = true;
    void (async () => {
      await Promise.resolve();
      if (!mounted) return;
      setIsLoadingDetails(true);
      try {
        const res = await fetch(`${API_BASE_URL}/api/passenger/bus/${encodeURIComponent(selectedVehicleId)}`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data: BusDetailResponse = await res.json();
        if (mounted) setBusDetails(data);
      } catch {
        if (mounted) setBusDetails(null);
      } finally {
        if (mounted) setIsLoadingDetails(false);
      }
    })();

    return () => {
      mounted = false;
    };
  }, [selectedVehicleId, isProduction]);

  const statusTone = (status: Vehicle['status']) => {
    if (status === 'IN_TRANSIT') return 'green';
    if (status === 'STOPPED') return 'saffron';
    if (status === 'MAINTENANCE') return 'error';
    return 'gold';
  };

  return (
    <PageContainer>
      <PageHeader
        title="Live Fleet Tracking"
        subtitle="Inspect active vehicle records, coordinates, and corridor telemetry"
        actions={
          <>
            <StatusBadge tone={isProduction ? 'gold' : 'saffron'} dot>
              {isProduction ? 'Live Feed: Unavailable' : 'Simulation Active'}
            </StatusBadge>
            <StatusBadge tone="teal">
              <Bus size={12} /> {vehicles.length} Vehicles
            </StatusBadge>
            <StatusBadge tone="neutral">
              <Clock size={12} /> Updated: {lastUpdated}
            </StatusBadge>
          </>
        }
      />

      {/* 3-Column Split View: Vehicle List (310px) | Map (flexible) | Detail Panel (290px) */}
      <div className="live-track-grid">
        {/* Left Column: Vehicle List */}
        <div className="ui-card" style={{ padding: 'var(--space-4)' }}>
          <SectionHeader
            title="Fleet Vehicles"
            subtitle={
              vehiclesUnavailable || isProduction
                ? 'Live telemetry unavailable'
                : `${vehicles.length} units returned by API`
            }
          />

          {vehicles.length === 0 ? (
            <EmptyState
              icon={<Radio size={18} />}
              title="No Vehicles Available"
              description={
                isProduction
                  ? 'Verified live vehicle records are unavailable in production mode until an authorized provider is connected.'
                  : 'No vehicle records were returned by /api/vehicles.'
              }
            />
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8, maxHeight: 500, overflowY: 'auto' }}>
              {vehicles.map((v) => {
                const isSelected = v.vehicle_id === selectedVehicleId;
                const isSim = v.is_simulated !== false && v.source_type !== 'AUTHORIZED_LIVE';
                return (
                  <button
                    key={v.vehicle_id}
                    type="button"
                    onClick={() => onSelectVehicle(v.vehicle_id)}
                    style={{
                      padding: '10px 12px',
                      borderRadius: 'var(--radius-md)',
                      background: isSelected ? 'rgba(49, 91, 70, 0.08)' : 'var(--pearl)',
                      border: `1.5px solid ${isSelected ? 'var(--nawabi-green)' : 'var(--border-subtle)'}`,
                      textAlign: 'left',
                      width: '100%',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: 6,
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
                      <span className="mono" style={{ fontWeight: 700, fontSize: '0.88rem' }}>
                        {v.vehicle_id}
                      </span>
                      <StatusBadge tone={statusTone(v.status)}>
                        {v.status.replace('_', ' ')}
                      </StatusBadge>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                      <span>{v.route_id || 'Unassigned'}</span>
                      <StatusBadge tone={isSim ? 'gold' : 'green'}>
                        {isSim ? 'SIMULATED' : 'LIVE'}
                      </StatusBadge>
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {/* Center Column: Interactive Map */}
        <div>
          <MapPanel
            routes={routes}
            vehicles={vehicles}
            selectedVehicleId={selectedVehicleId}
            onSelectVehicle={onSelectVehicle}
            allowSimulation={!isProduction}
            height={540}
            footerLeft={
              <span>
                {vehicles.length > 0
                  ? `Plotting ${vehicles.filter((v) => Number.isFinite(v.latitude) && Number.isFinite(v.longitude)).length} vehicles with valid coordinates`
                  : 'No vehicle coordinates available to plot'}
              </span>
            }
            footerRight={
              <StatusBadge tone={isProduction ? 'gold' : 'saffron'}>
                {isProduction ? 'Live Data Unavailable' : 'SIMULATED Coordinates'}
              </StatusBadge>
            }
          />
        </div>

        {/* Right Column: Selected Vehicle Detail Panel */}
        <div className="ui-card live-track-detail-col" style={{ padding: 'var(--space-4)' }}>
          <SectionHeader
            title="Vehicle Details"
            subtitle={activeVehicle ? activeVehicle.vehicle_id : 'Select a unit'}
          />

          {!activeVehicle ? (
            <EmptyState
              icon={<MapPin size={18} />}
              title="No Vehicle Selected"
              description="Select a vehicle from the list or map to inspect its coordinates, route, and provenance."
            />
          ) : isLoadingDetails ? (
            <LoadingState label="Loading telemetry details…" />
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span className="mono" style={{ fontSize: '1.1rem', fontWeight: 800 }}>
                  {activeVehicle.vehicle_id}
                </span>
                <StatusBadge tone={statusTone(activeVehicle.status)}>
                  {activeVehicle.status.replace('_', ' ')}
                </StatusBadge>
              </div>

              <div
                style={{
                  background: 'var(--pearl)',
                  border: '1px solid var(--border-subtle)',
                  borderRadius: 'var(--radius-md)',
                  padding: 12,
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 8,
                  fontSize: '0.8rem',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-secondary)' }}>Route</span>
                  <strong className="mono">{activeVehicle.route_id}</strong>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-secondary)' }}>Coordinates</span>
                  <span className="mono">
                    {Number.isFinite(activeVehicle.latitude) && Number.isFinite(activeVehicle.longitude)
                      ? `${activeVehicle.latitude.toFixed(4)}°N, ${activeVehicle.longitude.toFixed(4)}°E`
                      : 'Unavailable'}
                  </span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-secondary)' }}>Speed</span>
                  <span className="mono">{activeVehicle.speed_kmph.toFixed(1)} km/h</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-secondary)' }}>Last Updated</span>
                  <span className="mono">
                    {activeVehicle.last_updated
                      ? new Date(activeVehicle.last_updated).toLocaleTimeString()
                      : 'Unavailable'}
                  </span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ color: 'var(--text-secondary)' }}>Provenance</span>
                  <StatusBadge tone={activeVehicle.is_simulated !== false ? 'gold' : 'green'}>
                    <ShieldCheck size={11} />
                    {activeVehicle.data_source || 'SIMULATED'}
                  </StatusBadge>
                </div>
              </div>

              {activeBusDetails && (
                <>
                  <div
                    style={{
                      background: 'rgba(49, 91, 70, 0.06)',
                      border: '1px solid rgba(49, 91, 70, 0.2)',
                      borderRadius: 'var(--radius-md)',
                      padding: 10,
                    }}
                  >
                    <div style={{ fontSize: '0.7rem', fontWeight: 700, color: 'var(--text-muted)' }}>
                      NEXT STOP ({activeBusDetails.data_source || 'SIMULATED'})
                    </div>
                    <div style={{ fontWeight: 700, fontSize: '0.9rem' }}>{activeBusDetails.next_stop}</div>
                    <div className="mono" style={{ fontSize: '0.78rem', color: 'var(--saffron)', fontWeight: 700 }}>
                      {activeBusDetails.next_stop_eta_min > 0
                        ? `Estimated ETA ~${activeBusDetails.next_stop_eta_min} min (${activeBusDetails.data_source || 'SIMULATED'})`
                        : 'Stationary — live arrival ETA unavailable'}
                    </div>
                  </div>

                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.76rem', marginBottom: 4 }}>
                      <span style={{ color: 'var(--text-secondary)' }}>
                        Simulated Occupancy ({activeBusDetails.data_source || 'SIMULATED'})
                      </span>
                      <span className="mono">
                        {activeBusDetails.current_occupancy}/{activeBusDetails.capacity}
                      </span>
                    </div>
                    <div className="progress-bar">
                      <div
                        className="progress-bar__fill"
                        style={{
                          width: `${Math.min(100, Math.round((activeBusDetails.current_occupancy / activeBusDetails.capacity) * 100))}%`,
                        }}
                      />
                    </div>
                  </div>
                </>
              )}

              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => onSaveRoute(activeVehicle.route_id)}
                style={{ width: '100%' }}
              >
                {isRouteSaved(activeVehicle.route_id) ? '★ Route Saved' : '☆ Save Corridor'}
              </button>
            </div>
          )}
        </div>
      </div>
    </PageContainer>
  );
}
