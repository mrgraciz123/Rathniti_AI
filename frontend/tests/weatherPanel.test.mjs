import test from 'node:test';
import assert from 'node:assert/strict';
import { executeWeatherFetchFlow } from '../src/utils/weatherEligibility.mjs';

test('1. isDemoMode=true makes zero weather or health calls', async () => {
  const called = [];
  const res = await executeWeatherFetchFlow({
    apiBaseUrl: 'http://127.0.0.1:8000',
    enabled: true,
    isDemoMode: true,
    fetchFn: async (url) => {
      called.push(url);
      return { ok: true, json: async () => ({}) };
    },
  });
  assert.equal(called.length, 0);
  assert.equal(res.unavailable, true);
  assert.equal(res.weather, null);
});

test('2. health reports mode=demo makes zero weather calls', async () => {
  const called = [];
  const res = await executeWeatherFetchFlow({
    apiBaseUrl: 'http://127.0.0.1:8000',
    enabled: true,
    isDemoMode: false,
    fetchFn: async (url) => {
      called.push(url);
      if (url.endsWith('/api/health')) {
        return { ok: true, json: async () => ({ mode: 'demo' }) };
      }
      throw new Error('Weather endpoint must not be called in demo mode');
    },
  });
  assert.deepEqual(called, ['http://127.0.0.1:8000/api/health']);
  assert.equal(res.unavailable, true);
  assert.equal(res.reason, 'DEMO_MODE');
});

test('3. health reports mode=production calls authorized weather endpoint', async () => {
  const called = [];
  const sampleWeather = {
    availability: 'AVAILABLE',
    current_model: { temperature_c: 24.5, relative_humidity_pct: 55, wind_speed_kmh: 8.2 },
  };
  const res = await executeWeatherFetchFlow({
    apiBaseUrl: 'https://api.example.com',
    enabled: true,
    isDemoMode: false,
    fetchFn: async (url) => {
      called.push(url);
      if (url.endsWith('/api/health')) {
        return { ok: true, json: async () => ({ mode: 'production' }) };
      }
      if (url.endsWith('/api/weather/lucknow')) {
        return { ok: true, json: async () => sampleWeather };
      }
      return { ok: false };
    },
  });
  assert.deepEqual(called, [
    'https://api.example.com/api/health',
    'https://api.example.com/api/weather/lucknow',
  ]);
  assert.equal(res.unavailable, false);
  assert.deepEqual(res.weather, sampleWeather);
});

test('4. health request failure does not call weather endpoint and returns unavailable', async () => {
  const called = [];
  const res = await executeWeatherFetchFlow({
    apiBaseUrl: 'https://api.example.com',
    enabled: true,
    isDemoMode: false,
    fetchFn: async (url) => {
      called.push(url);
      return { ok: false, status: 503 };
    },
  });
  assert.deepEqual(called, ['https://api.example.com/api/health']);
  assert.equal(res.unavailable, true);
  assert.equal(res.weather, null);
});

test('5. production weather request failure preserves unavailable error fallback', async () => {
  const called = [];
  const res = await executeWeatherFetchFlow({
    apiBaseUrl: 'https://api.example.com',
    enabled: true,
    isDemoMode: false,
    fetchFn: async (url) => {
      called.push(url);
      if (url.endsWith('/api/health')) {
        return { ok: true, json: async () => ({ mode: 'production' }) };
      }
      return { ok: false, status: 503 };
    },
  });
  assert.deepEqual(called, [
    'https://api.example.com/api/health',
    'https://api.example.com/api/weather/lucknow',
  ]);
  assert.equal(res.unavailable, true);
  assert.equal(res.reason, 'WEATHER_HTTP_ERROR');
  assert.equal(res.weather, null);
});
