/**
 * Pure environment-gating helper for WeatherPanel so demo mode never emits
 * 403 /api/weather/lucknow requests while production/dev modes remain active.
 */

export function shouldFetchWeatherForMode({ enabled, isDemoMode, healthOk, healthMode }) {
  if (!enabled || isDemoMode) {
    return { allowed: false, reason: 'DISABLED_OR_DEMO' };
  }
  if (!healthOk || !healthMode) {
    return { allowed: false, reason: 'HEALTH_UNAVAILABLE' };
  }
  if (String(healthMode).toLowerCase() === 'demo') {
    return { allowed: false, reason: 'DEMO_MODE' };
  }
  return { allowed: true, reason: 'ALLOWED' };
}

export async function executeWeatherFetchFlow({
  apiBaseUrl,
  enabled,
  isDemoMode,
  fetchFn,
  signal,
}) {
  if (!enabled || isDemoMode) {
    return { weather: null, unavailable: true, reason: 'DISABLED_OR_DEMO' };
  }

  let healthOk = false;
  let healthMode = null;
  try {
    const healthRes = await fetchFn(`${apiBaseUrl}/api/health`, { signal });
    if (healthRes && healthRes.ok) {
      const health = await healthRes.json();
      healthOk = true;
      healthMode = health?.mode ?? null;
    }
  } catch {
    return { weather: null, unavailable: true, reason: 'HEALTH_FAILED' };
  }

  const gate = shouldFetchWeatherForMode({ enabled, isDemoMode, healthOk, healthMode });
  if (!gate.allowed) {
    return { weather: null, unavailable: true, reason: gate.reason };
  }

  try {
    const weatherRes = await fetchFn(`${apiBaseUrl}/api/weather/lucknow`, { signal });
    if (!weatherRes || !weatherRes.ok) {
      return { weather: null, unavailable: true, reason: 'WEATHER_HTTP_ERROR' };
    }
    const result = await weatherRes.json();
    return { weather: result, unavailable: false, reason: 'OK' };
  } catch {
    return { weather: null, unavailable: true, reason: 'WEATHER_FETCH_ERROR' };
  }
}
