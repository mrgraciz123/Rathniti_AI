const validTimestamp = (value) => typeof value === 'string' && Number.isFinite(Date.parse(value));

export function escapeMapText(value) {
  return String(value).replace(/[&<>"']/g, (character) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  })[character]);
}

/** Returns display state only when the record has enough evidence for that label. */
export function mapVehicleDisplayState(vehicle, allowSimulation = false) {
  const simulated = vehicle.is_simulated === true || vehicle.source_type === 'SIMULATED';
  if (simulated) return allowSimulation ? 'SIMULATED' : null;

  const provenance = vehicle.provenance;
  if (
    !provenance ||
    vehicle.source_type !== 'AUTHORIZED_LIVE' ||
    provenance.verification_status !== 'VERIFIED' ||
    !provenance.source_id ||
    !provenance.provider_name ||
    !provenance.record_identifier ||
    !validTimestamp(provenance.recorded_at) ||
    !validTimestamp(provenance.received_at) ||
    !Number.isFinite(vehicle.latitude) ||
    !Number.isFinite(vehicle.longitude) ||
    vehicle.latitude < -90 || vehicle.latitude > 90 ||
    vehicle.longitude < -180 || vehicle.longitude > 180
  ) return null;

  if (provenance.freshness === 'LIVE' || provenance.freshness === 'DELAYED') return provenance.freshness;
  if (provenance.freshness === 'STALE') return 'STALE';
  return null;
}
