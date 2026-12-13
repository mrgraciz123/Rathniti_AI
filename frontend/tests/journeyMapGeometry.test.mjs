import test from 'node:test';
import assert from 'node:assert/strict';
import { buildJourneyLegDisplay } from '../src/journeyMapGeometry.mjs';

test('bus leg renders solid green polyline with stop-sequence coords and provenance', () => {
  const res = buildJourneyLegDisplay({
    mode: 'BUS',
    route_id: 'ROUTE-LKO-101',
    provenance: 'SIMULATED',
    path_coords: [
      [26.8324, 80.922],
      [26.842, 80.933],
      [26.853, 80.945],
    ],
    boarding_stop: { latitude: 26.8324, longitude: 80.922 },
    alighting_stop: { latitude: 26.853, longitude: 80.945 },
  });
  assert.equal(res.mode, 'BUS');
  assert.equal(res.coords.length, 3);
  assert.equal(res.dashArray, null);
  assert.match(res.tooltip, /BUS · ROUTE-LKO-101 \(SIMULATED\)/);
});

test('metro leg renders distinct saffron polyline with SIMULATED provenance', () => {
  const res = buildJourneyLegDisplay({
    mode: 'METRO',
    route_id: 'METRO-LKO-NS',
    provenance: 'SIMULATED',
    path_coords: [
      [26.7606, 80.8893],
      [26.853, 80.945],
    ],
    boarding_stop: { latitude: 26.7606, longitude: 80.8893 },
    alighting_stop: { latitude: 26.853, longitude: 80.945 },
  });
  assert.equal(res.mode, 'METRO');
  assert.equal(res.color, '#E58A27');
  assert.match(res.tooltip, /METRO · METRO-LKO-NS \(SIMULATED\)/);
});

test('walking leg renders dashed connector with explicit approximate label when no OSM graph', () => {
  const res = buildJourneyLegDisplay({
    mode: 'WALK',
    distance_meters: 447.1,
    is_approximate_geometry: true,
    provenance: 'SIMULATED',
    boarding_stop: { latitude: 26.853, longitude: 80.945 },
    alighting_stop: { latitude: 26.85, longitude: 80.948 },
  });
  assert.equal(res.mode, 'WALK');
  assert.equal(res.dashArray, '6, 8');
  assert.equal(res.isApproximate, true);
  assert.match(res.tooltip, /Approximate straight-line connector/);
});

test('missing or invalid coordinates return null without fabricating geometry', () => {
  assert.equal(buildJourneyLegDisplay(null), null);
  assert.equal(
    buildJourneyLegDisplay({
      mode: 'BUS',
      boarding_stop: { latitude: NaN, longitude: 80.9 },
      alighting_stop: { latitude: 26.8, longitude: 80.9 },
    }),
    null
  );
});
