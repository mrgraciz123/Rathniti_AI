import test from 'node:test';
import assert from 'node:assert/strict';
import { availabilityMessage } from '../src/dataAvailability.mjs';

test('the unavailable state is explicit for users', () => {
  assert.equal(availabilityMessage('UNAVAILABLE'), 'Live operational data is unavailable.');
});

test('unknown or invalid states never appear as live', () => {
  assert.equal(availabilityMessage('UNKNOWN'), 'Data source or validity could not be verified.');
  assert.equal(availabilityMessage('invalid'), 'Data source or validity could not be verified.');
});
