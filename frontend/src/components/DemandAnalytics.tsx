import { useState, useEffect } from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import { Users, Bus, Clock, Leaf, Sparkles } from 'lucide-react';
import { API_BASE_URL } from '../apiConfig';
import type { Vehicle, RouteDemand, OptimizationResult } from '../types';
import {
  PageContainer,
  PageHeader,
  ContentGrid,
  SectionHeader,
  MetricCard,
  StatusBadge,
  EmptyState,
  ErrorState,
} from './ui/LayoutPrimitives';

interface DemandAnalyticsProps {
  vehicles: Vehicle[];
  demandList: RouteDemand[];
  optimizationResult: OptimizationResult | null;
  isProduction?: boolean;
}

interface DemoStopOption {
  stop_id: string;
  stop_name: string;
}

interface DemoRouteOption {
  route_id: string;
  stops: DemoStopOption[];
}

interface DemoCatalogResponse {
  provenance: string;
  replay_mode: string;
  date_range: [string, string];
  replay_notice: string;
  routes: DemoRouteOption[];
  timestamps: string[];
}

interface DemoForecastResponse {
  route_id: string;
  stop_id: string;
  stop_name: string;
  prediction_timestamp: string;
  observed_arrivals_at_t: number;
  rolling_mean_1h: number;
  prediction_15m: number;
  prediction_30m: number;
  prediction_60m: number;
  model_version: string;
  target_interval_semantics: string;
  source_provenance: string;
  replay_mode: string;
}

export default function DemandAnalytics({
  vehicles,
  demandList,
  optimizationResult,
  isProduction = false,
}: DemandAnalyticsProps) {
  const [catalog, setCatalog] = useState<DemoCatalogResponse | null>(null);
  const [catalogLoading, setCatalogLoading] = useState<boolean>(false);
  const [catalogError, setCatalogError] = useState<string | null>(null);
  const [selectedRouteId, setSelectedRouteId] = useState<string>('');
  const [selectedStopId, setSelectedStopId] = useState<string>('');
  const [selectedTimestamp, setSelectedTimestamp] = useState<string>('');
  const [forecast, setForecast] = useState<DemoForecastResponse | null>(null);
  const [forecastError, setForecastError] = useState<string | null>(null);
  const [isForecasting, setIsForecasting] = useState<boolean>(false);

  useEffect(() => {
    if (isProduction) {
      return;
    }
    let active = true;
    void (async () => {
      await Promise.resolve();
      if (!active) return;
      setCatalogLoading(true);
      setCatalogError(null);
      try {
        const res = await fetch(`${API_BASE_URL}/ml/demo-catalog`);
        if (!res.ok) {
          const errBody = await res.json().catch(() => ({}));
          throw new Error(errBody.detail || errBody.message || `ML catalog API returned HTTP ${res.status}`);
        }
        const data: DemoCatalogResponse = await res.json();
        if (!active) return;
        setCatalog(data);
        if (data.routes.length > 0) {
          setSelectedRouteId(data.routes[0].route_id);
          if (data.routes[0].stops.length > 0) {
            setSelectedStopId(data.routes[0].stops[0].stop_id);
          }
        }
        if (data.timestamps.length > 0) {
          setSelectedTimestamp(data.timestamps[0]);
        }
      } catch (err: unknown) {
        if (!active) return;
        setCatalog(null);
        setCatalogError(err instanceof Error ? err.message : 'Unable to reach ML Forecast Service.');
      } finally {
        if (active) setCatalogLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [isProduction]);

  const activeCatalog = isProduction ? null : catalog;
  const currentStops =
    activeCatalog?.routes.find((r) => r.route_id === selectedRouteId)?.stops ?? [];

  const handleRouteChange = (nextRouteId: string) => {
    setSelectedRouteId(nextRouteId);
    const nextRoute = catalog?.routes.find((r) => r.route_id === nextRouteId);
    setSelectedStopId(nextRoute?.stops[0]?.stop_id ?? '');
    setForecast(null);
    setForecastError(null);
  };

  const handleGenerateForecast = async () => {
    if (!selectedRouteId || !selectedStopId || !selectedTimestamp) return;
    setIsForecasting(true);
    setForecastError(null);
    try {
      const res = await fetch(`${API_BASE_URL}/ml/demo-forecast`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          route_id: selectedRouteId,
          stop_id: selectedStopId,
          timestamp: selectedTimestamp,
        }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || `Forecast failed (HTTP ${res.status})`);
      }
      const data: DemoForecastResponse = await res.json();
      setForecast(data);
    } catch (e) {
      setForecastError(e instanceof Error ? e.message : 'Unable to generate forecast');
    } finally {
      setIsForecasting(false);
    }
  };

  const activeDemandList = isProduction ? [] : demandList;

  const demandChartData = activeDemandList.map((d) => {
    const assignedVehicles = vehicles.filter((v) => v.route_id === d.route_id && v.status !== 'IDLE' && v.status !== 'MAINTENANCE');
    const assignedCapacity = assignedVehicles.reduce((sum, v) => sum + (v.capacity || 0), 0);
    return {
      corridor: d.route_id.replace('ROUTE-LKO-', 'C-'),
      demand: d.hourly_passenger_demand,
      capacity: assignedCapacity,
    };
  });

  const headwayChartData =
    optimizationResult?.allocations.map((a) => ({
      corridor: a.route_id.replace('ROUTE-LKO-', 'C-'),
      beforeWait: Math.round(a.current_headway_min / 2),
      afterWait: a.estimated_waiting_time_min,
    })) || [];

  const totalDemand = activeDemandList.reduce((acc, curr) => acc + curr.hourly_passenger_demand, 0);
  const activeVehicles = vehicles.filter((v) => v.status === 'IN_TRANSIT').length;
  const sourceLabel = isProduction ? 'UNAVAILABLE' : 'SIMULATED';

  return (
    <PageContainer>
      <PageHeader
        title="Route & Demand Analytics"
        subtitle="ML passenger demand replay (Random Forest v2) and corridor throughput"
        actions={<StatusBadge tone={isProduction ? 'gold' : 'teal'}>Source: {sourceLabel}</StatusBadge>}
      />

      {/* Interactive ML Demand Forecast (Historical Simulated Replay) */}
      <ContentGrid>
        <div className="col-span-12">
          <div className="ui-card">
            <SectionHeader
              title="Stop-Level Demand Forecast (Random Forest v2)"
              subtitle={
                catalog?.replay_notice ||
                'Historical simulated replay (2026-09-24 to 2026-09-30). Server-side 21-feature lookup; not live passenger data.'
              }
              action={<StatusBadge tone="gold">SIMULATED · HISTORICAL REPLAY</StatusBadge>}
            />

            {isProduction ? (
              <EmptyState
                title="ML Replay Disabled in Production Mode"
                description="Simulated demand replay is quarantined when RATHNITI_ENV=production."
              />
            ) : catalogLoading ? (
              <EmptyState
                title="Loading ML Forecast Catalog…"
                description="Fetching historical simulated routes, stops, and replay timestamps."
              />
            ) : catalogError ? (
              <ErrorState
                title="ML Forecast Service Unavailable"
                description={catalogError}
              />
            ) : !catalog || catalog.routes.length === 0 ? (
              <EmptyState
                title="No Historical Replay Data Available"
                description="The ML catalog returned zero simulated routes or replay timestamps."
              />
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                <div
                  style={{
                    display: 'grid',
                    gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))',
                    gap: 12,
                    alignItems: 'end',
                  }}
                >
                  <div>
                    <label htmlFor="ml-route-select" style={{ display: 'block', fontSize: 12, opacity: 0.78, marginBottom: 4 }}>
                      Simulated Transport Route
                    </label>
                    <select
                      id="ml-route-select"
                      className="ui-input"
                      value={selectedRouteId}
                      onChange={(e) => handleRouteChange(e.target.value)}
                      style={{ width: '100%', padding: '8px 10px', borderRadius: 8 }}
                    >
                      {catalog.routes.map((r) => (
                        <option key={r.route_id} value={r.route_id}>
                          {r.route_id}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label htmlFor="ml-stop-select" style={{ display: 'block', fontSize: 12, opacity: 0.78, marginBottom: 4 }}>
                      Bus Stop
                    </label>
                    <select
                      id="ml-stop-select"
                      className="ui-input"
                      value={selectedStopId}
                      onChange={(e) => {
                        setSelectedStopId(e.target.value);
                        setForecast(null);
                      }}
                      style={{ width: '100%', padding: '8px 10px', borderRadius: 8 }}
                    >
                      {currentStops.map((s) => (
                        <option key={s.stop_id} value={s.stop_id}>
                          {s.stop_name} ({s.stop_id})
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label htmlFor="ml-ts-select" style={{ display: 'block', fontSize: 12, opacity: 0.78, marginBottom: 4 }}>
                      Historical Simulation Timestamp
                    </label>
                    <select
                      id="ml-ts-select"
                      className="ui-input"
                      value={selectedTimestamp}
                      onChange={(e) => {
                        setSelectedTimestamp(e.target.value);
                        setForecast(null);
                      }}
                      style={{ width: '100%', padding: '8px 10px', borderRadius: 8 }}
                    >
                      {catalog.timestamps.map((ts) => (
                        <option key={ts} value={ts}>
                          {ts.replace('T', ' ')}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <button
                      type="button"
                      className="btn btn-primary"
                      onClick={handleGenerateForecast}
                      disabled={isForecasting || !selectedRouteId || !selectedStopId || !selectedTimestamp}
                      style={{ width: '100%', display: 'inline-flex', justifyContent: 'center', gap: 6 }}
                    >
                      <Sparkles size={15} />
                      {isForecasting ? 'Forecasting…' : 'Generate Demand Forecast'}
                    </button>
                  </div>
                </div>

                {forecastError && (
                  <div style={{ color: '#e05252', fontSize: 13 }}>{forecastError}</div>
                )}

                {forecast && (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                    <div
                      style={{
                        display: 'grid',
                        gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
                        gap: 12,
                      }}
                    >
                      <MetricCard
                        label="t + 15 min Forecast"
                        value={`${forecast.prediction_15m.toFixed(1)} pax`}
                        sub="Single 15-min interval · SIMULATED"
                        accentColor="var(--saffron)"
                        mono
                      />
                      <MetricCard
                        label="t + 30 min Forecast"
                        value={`${forecast.prediction_30m.toFixed(1)} pax`}
                        sub="Single 15-min interval · SIMULATED"
                        accentColor="var(--muted-teal)"
                        mono
                      />
                      <MetricCard
                        label="t + 60 min Forecast"
                        value={`${forecast.prediction_60m.toFixed(1)} pax`}
                        sub="Single 15-min interval · SIMULATED"
                        accentColor="var(--nawabi-green)"
                        mono
                      />
                      <MetricCard
                        label="Observed at Origin (t)"
                        value={`${forecast.observed_arrivals_at_t} pax`}
                        sub={`1h rolling mean: ${forecast.rolling_mean_1h}`}
                        accentColor="var(--antique-gold)"
                        mono
                      />
                    </div>
                    <div style={{ fontSize: 12, opacity: 0.78 }}>
                      <strong>Model:</strong> {forecast.model_version} · <strong>Provenance:</strong>{' '}
                      {forecast.source_provenance} ({forecast.replay_mode}) ·{' '}
                      {forecast.target_interval_semantics}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </ContentGrid>

      {/* Row 1: 4 MetricCards */}
      <ContentGrid>
        <div className="col-span-3">
          <MetricCard
            label="Hourly Demand"
            value={activeDemandList.length ? `${totalDemand} pax/hr` : '—'}
            sub={activeDemandList.length ? `${activeDemandList.length} corridors · Today` : 'Source unavailable'}
            icon={<Users size={16} />}
            accentColor="var(--saffron)"
            mono
          />
        </div>
        <div className="col-span-3">
          <MetricCard
            label="Active In-Transit"
            value={isProduction || !vehicles.length ? '—' : `${activeVehicles} / ${vehicles.length}`}
            sub={isProduction ? 'Source unavailable' : 'SIMULATED fleet units'}
            icon={<Bus size={16} />}
            accentColor="var(--nawabi-green)"
            mono
          />
        </div>
        <div className="col-span-3">
          <MetricCard
            label="Target Avg Wait"
            value={optimizationResult ? `${optimizationResult.after_avg_waiting_time_min} min` : '—'}
            sub={optimizationResult ? `Source: ${optimizationResult.data_source}` : 'Unavailable'}
            icon={<Clock size={16} />}
            accentColor="var(--muted-teal)"
            mono
          />
        </div>
        <div className="col-span-3">
          <MetricCard
            label="Est. CO₂ Abatement"
            value={optimizationResult ? `${optimizationResult.total_emissions_saved_kg} kg/hr` : '—'}
            sub="Advisory modal-shift model"
            icon={<Leaf size={16} />}
            accentColor="var(--antique-gold)"
            mono
          />
        </div>
      </ContentGrid>

      {/* Row 2: Consistent 2-Column Chart Grid (6 cols + 6 cols) */}
      <ContentGrid>
        <div className="col-span-6">
          <div className="ui-card">
            <SectionHeader
              title="Passenger Demand vs. Seating Capacity"
              subtitle={`Unit: pax/hr · Window: Current Session · Source: ${sourceLabel}`}
            />
            {demandChartData.length === 0 ? (
              <EmptyState
                title="Demand Data Unavailable"
                description="Verified corridor demand surveys are not connected in production mode."
              />
            ) : (
              <div style={{ width: '100%', height: 280 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={demandChartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2DACB" />
                    <XAxis dataKey="corridor" stroke="#5C6B63" fontSize={12} />
                    <YAxis stroke="#5C6B63" fontSize={12} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#FFFCF5',
                        borderColor: '#E2DACB',
                        color: '#293B36',
                        borderRadius: 8,
                        fontSize: 12,
                      }}
                    />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Bar dataKey="demand" name="Demand (pax/hr)" fill="#E58A27" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="capacity" name="Capacity (pax/hr)" fill="#527D8A" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
        </div>

        <div className="col-span-6">
          <div className="ui-card">
            <SectionHeader
              title="Headway Wait Time: Current vs. Optimised"
              subtitle={`Unit: minutes · Window: Current Session · Source: ${optimizationResult?.data_source || sourceLabel}`}
            />
            {headwayChartData.length === 0 ? (
              <EmptyState
                title="Headway Analytics Unavailable"
                description="Run optimisation with verified inputs to generate before/after headway comparisons."
              />
            ) : (
              <div style={{ width: '100%', height: 280 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={headwayChartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2DACB" />
                    <XAxis dataKey="corridor" stroke="#5C6B63" fontSize={12} />
                    <YAxis stroke="#5C6B63" fontSize={12} unit="m" />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#FFFCF5',
                        borderColor: '#E2DACB',
                        color: '#293B36',
                        borderRadius: 8,
                        fontSize: 12,
                      }}
                    />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Bar dataKey="beforeWait" name="Current Wait (min)" fill="#B69A6A" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="afterWait" name="Optimised Wait (min)" fill="#315B46" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
        </div>
      </ContentGrid>
    </PageContainer>
  );
}
