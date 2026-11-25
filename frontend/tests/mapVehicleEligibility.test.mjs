import test from 'node:test';
import assert from 'node:assert/strict';
import { escapeMapText, mapVehicleDisplayState } from '../src/mapVehicleEligibility.mjs';

const providerVehicle = {
  vehicle_id: 'bus-1', source_type: 'AUTHORIZED_LIVE', is_simulated: false,
  latitude: 26.84, longitude: 80.94,
  provenance: {
    source_id: 'provider-1', provider_name: 'AVL provider', record_identifier: 'event-1',
    recorded_at: '2026-01-01T10:00:00Z', received_at: '2026-01-01T10:00:01Z',
    verification_status: 'VERIFIED', freshness: 'LIVE',
  },
};

test('verified provider GPS with provenance is eligible as live', () => {
  assert.equal(mapVehicleDisplayState(providerVehicle), 'LIVE');
});

test('unverified, provisional, or incomplete records are not shown as live', () => {
  assert.equal(mapVehicleDisplayState({ ...providerVehicle, provenance: { ...providerVehicle.provenance, verification_status: 'UNVERIFIED' } }), null);
  assert.equal(mapVehicleDisplayState({ ...providerVehicle, provenance: { ...providerVehicle.provenance, recorded_at: null } }), null);
  assert.equal(mapVehicleDisplayState({ ...providerVehicle, provenance: { ...providerVehicle.provenance, freshness: 'UNKNOWN' } }), null);
});

test('stale verified provider GPS is labelled stale, never live', () => {
  assert.equal(mapVehicleDisplayState({ ...providerVehicle, provenance: { ...providerVehicle.provenance, freshness: 'STALE' } }), 'STALE');
});

test('simulated vehicles are shown only when simulation is explicitly enabled', () => {
  const fixture = { is_simulated: true, source_type: 'SIMULATED' };
  assert.equal(mapVehicleDisplayState(fixture), null);
  assert.equal(mapVehicleDisplayState(fixture, true), 'SIMULATED');
});

test('provider supplied labels are escaped before insertion into Leaflet HTML', () => {
  assert.equal(escapeMapText('<img src=x onerror=alert(1)>'), '&lt;img src=x onerror=alert(1)&gt;');
});
