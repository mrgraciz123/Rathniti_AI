/**
 * Pure geometry & styling helper for multimodal journey legs on Leaflet MapPanel.
 */

export function buildJourneyLegDisplay(leg) {
  if (!leg) return null;

  const rawCoords = Array.isArray(leg.path_coords) && leg.path_coords.length >= 2
    ? leg.path_coords
    : [
        [leg.boarding_stop?.latitude, leg.boarding_stop?.longitude],
        [leg.alighting_stop?.latitude, leg.alighting_stop?.longitude],
      ];

  const coords = rawCoords.filter(
    (pt) => Array.isArray(pt) && pt.length >= 2 && Number.isFinite(pt[0]) && Number.isFinite(pt[1])
  );

  if (coords.length < 2) {
    return null;
  }

  const isWalk = leg.mode === 'WALK';
  const isMetro = leg.mode === 'METRO';
  const isApproximate = Boolean(leg.is_approximate_geometry);
  const prov = leg.provenance || (isWalk && isApproximate ? 'SIMULATED' : 'UNAVAILABLE');

  if (isWalk) {
    return {
      mode: 'WALK',
      coords,
      color: '#527D8A',
      weight: 4,
      dashArray: '6, 8',
      opacity: 0.9,
      isApproximate,
      tooltip: isApproximate
        ? `WALK · Approximate straight-line connector (${Math.round(leg.distance_meters || 0)} m · no OSM street graph)`
        : `WALK · OSM pedestrian route (${Math.round(leg.distance_meters || 0)} m)`,
    };
  }

  if (isMetro) {
    return {
      mode: 'METRO',
      coords,
      color: '#E58A27',
      weight: 6,
      dashArray: null,
      opacity: 0.95,
      isApproximate: false,
      tooltip: `METRO · ${leg.route_id || 'METRO'} (${prov})`,
    };
  }

  return {
    mode: 'BUS',
    coords,
    color: '#315B46',
    weight: 6,
    dashArray: null,
    opacity: 0.95,
    isApproximate: false,
    tooltip: `BUS · ${leg.route_id || 'BUS'} (${prov})`,
  };
}
