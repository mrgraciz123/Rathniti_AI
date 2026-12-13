import { useEffect, useState } from 'react';
import { CloudSun } from 'lucide-react';
import { API_BASE_URL } from '../../apiConfig';
import { executeWeatherFetchFlow } from '../../utils/weatherEligibility.mjs';
import { SectionHeader, StatusBadge } from '../ui/LayoutPrimitives';

interface WeatherData {
  availability: string;
  freshness: string;
  attribution: string;
  data_kind: string;
  current_model: {
    temperature_c: number;
    apparent_temperature_c: number;
    relative_humidity_pct: number;
    precipitation_mm: number;
    wind_speed_kmh: number;
    provider_timestamp: string;
    timezone: string;
  };
  forecast: Array<{
    date: string;
    temperature_max_c: number;
    temperature_min_c: number;
    precipitation_probability_max_pct: number;
  }>;
  received_at: string;
}

export default function WeatherPanel({
  enabled = true,
  isDemoMode = false,
}: {
  enabled?: boolean;
  isDemoMode?: boolean;
}) {
  const [weather, setWeather] = useState<WeatherData | null>(null);
  const [unavailable, setUnavailable] = useState(false);

  const effectiveWeather = enabled && !isDemoMode ? weather : null;
  const isUnavailable = !enabled || isDemoMode || unavailable;

  useEffect(() => {
    if (!enabled || isDemoMode) {
      return;
    }
    const controller = new AbortController();
    void executeWeatherFetchFlow({
      apiBaseUrl: API_BASE_URL,
      enabled,
      isDemoMode,
      fetchFn: fetch,
      signal: controller.signal,
    }).then((outcome) => {
      if (controller.signal.aborted) return;
      if (outcome.unavailable) {
        setUnavailable(true);
      } else {
        setWeather(outcome.weather as WeatherData);
        setUnavailable(false);
      }
    });
    return () => controller.abort();
  }, [enabled, isDemoMode]);

  return (
    <section className="ui-card" aria-label="Lucknow weather" style={{ height: 'auto' }}>
      <SectionHeader
        title="Lucknow Microclimate"
        subtitle="Open-Meteo model advisory"
        action={
          <StatusBadge tone={effectiveWeather ? 'teal' : 'neutral'}>
            <CloudSun size={12} /> {effectiveWeather ? 'Active' : 'Offline'}
          </StatusBadge>
        }
      />
      {effectiveWeather ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8 }}>
            <div style={{ background: 'var(--pearl)', padding: 8, borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-subtle)' }}>
              <div style={{ fontSize: '0.68rem', color: 'var(--text-muted)', fontWeight: 700 }}>TEMP</div>
              <div className="mono" style={{ fontSize: '1rem', fontWeight: 700 }}>{effectiveWeather.current_model.temperature_c}°C</div>
            </div>
            <div style={{ background: 'var(--pearl)', padding: 8, borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-subtle)' }}>
              <div style={{ fontSize: '0.68rem', color: 'var(--text-muted)', fontWeight: 700 }}>HUMIDITY</div>
              <div className="mono" style={{ fontSize: '1rem', fontWeight: 700 }}>{effectiveWeather.current_model.relative_humidity_pct}%</div>
            </div>
            <div style={{ background: 'var(--pearl)', padding: 8, borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-subtle)' }}>
              <div style={{ fontSize: '0.68rem', color: 'var(--text-muted)', fontWeight: 700 }}>WIND</div>
              <div className="mono" style={{ fontSize: '1rem', fontWeight: 700 }}>{effectiveWeather.current_model.wind_speed_kmh} km/h</div>
            </div>
          </div>
          <small style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
            {effectiveWeather.attribution} · Model output, not station observation.
          </small>
        </div>
      ) : (
        <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
          {isUnavailable
            ? isDemoMode
              ? 'Live weather adapter is disabled in demo mode. Source: Open-Meteo (Offline).'
              : 'Weather model adapter is disabled or offline. Source: Open-Meteo.'
            : 'Checking Open-Meteo weather advisory…'}
        </p>
      )}
    </section>
  );
}
