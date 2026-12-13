import { Zap, Clock, Leaf, Layers } from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import type { OptimizationResult } from '../types';
import {
  PageContainer,
  PageHeader,
  ContentGrid,
  SectionHeader,
  MetricCard,
  StatusBadge,
  DataTable,
  ErrorState,
  EmptyState,
} from './ui/LayoutPrimitives';

interface OptimizationPanelProps {
  optimizationResult: OptimizationResult | null;
  onRunOptimization: (isPeak: boolean) => void;
  onApplyPlan: () => void;
  isOptimizing: boolean;
  isApplying: boolean;
  isPeak: boolean;
  onTogglePeak: (peak: boolean) => void;
  applySuccessMessage: string | null;
  isProduction?: boolean;
  isDemoMode?: boolean;
}

export default function OptimizationPanel({
  optimizationResult,
  onRunOptimization,
  onApplyPlan,
  isOptimizing,
  isApplying,
  isPeak,
  onTogglePeak,
  applySuccessMessage,
  isProduction = false,
  isDemoMode = false,
}: OptimizationPanelProps) {
  const chartData = (optimizationResult?.allocations || [])
    .filter(
      (a) =>
        Number.isFinite(a.current_headway_min) &&
        Number.isFinite(a.estimated_waiting_time_min)
    )
    .map((a) => ({
      corridor: a.route_id.replace('ROUTE-LKO-', 'C-'),
      beforeWait: Number((a.current_headway_min / 2).toFixed(1)),
      afterWait: Number(a.estimated_waiting_time_min.toFixed(1)),
    }));

  const totalDemand =
    optimizationResult?.allocations.reduce((sum, a) => sum + (a.passenger_demand || 0), 0) ?? 0;
  const totalUnserved =
    optimizationResult?.allocations.reduce((sum, a) => sum + (a.unallocated_demand || 0), 0) ?? 0;
  const totalServed = Math.max(0, totalDemand - totalUnserved);

  return (
    <PageContainer>
      <PageHeader
        title="Fleet Optimisation"
        subtitle="Prototype heuristic allocation (rule-based baseline · OR-Tools not yet integrated)"
        actions={
          !isProduction ? (
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
              <button
                type="button"
                className={`chip ${isPeak ? 'active' : ''}`}
                onClick={() => onTogglePeak(true)}
              >
                Peak (8–11 AM, 5–8 PM)
              </button>
              <button
                type="button"
                className={`chip ${!isPeak ? 'active' : ''}`}
                onClick={() => onTogglePeak(false)}
              >
                Off-Peak
              </button>
              <button
                type="button"
                className="btn btn-primary btn-sm"
                onClick={() => onRunOptimization(isPeak)}
                disabled={isOptimizing}
              >
                <Zap size={13} />
                {isOptimizing ? 'Computing…' : 'Run Optimisation'}
              </button>
            </div>
          ) : (
            <StatusBadge tone="gold">Inputs Unavailable</StatusBadge>
          )
        }
      />

      {applySuccessMessage && (
        <div className="alert alert--success" role="alert">
          {applySuccessMessage}
        </div>
      )}

      {isProduction && !optimizationResult ? (
        <ErrorState
          title="Optimisation Inputs Unavailable"
          description="Fleet optimisation requires verified route schedules, fleet positions, and demand inputs."
        />
      ) : !optimizationResult ? (
        <EmptyState
          title="No Optimisation Results Available"
          description="Click 'Run Optimisation' to evaluate eligible vehicles, seating capacities, cycle times, and corridor demand."
        />
      ) : optimizationResult.allocations.length === 0 ? (
        <EmptyState
          title="No Eligible Corridors or Vehicles"
          description={
            optimizationResult.explanations.join(' ') ||
            'No monitored corridors or eligible non-maintenance vehicles were available.'
          }
        />
      ) : (
        <>
          {/* Row 1: Current Allocation Summary KPIs */}
          <ContentGrid>
            <div className="col-span-3">
              <MetricCard
                label="Headway Wait Proxy (incl. 1.5× Zero-Service Fallback)"
                value={`${optimizationResult.before_avg_waiting_time_min}m → ${optimizationResult.after_avg_waiting_time_min}m`}
                sub={
                  totalUnserved > 0
                    ? `↓ ${optimizationResult.improvement_pct}% proxy wait (incl. 1.5× zero-service fallback · ${totalUnserved} pax/hr unserved)`
                    : `↓ ${optimizationResult.improvement_pct}% proxy wait (headway/2 + 1.5× zero-service fallback)`
                }
                icon={<Clock size={16} />}
                accentColor="var(--nawabi-green)"
                mono
              />
            </div>
            <div className="col-span-3">
              <MetricCard
                label="Est. Emissions Saved"
                value={`${optimizationResult.total_emissions_saved_kg} kg/hr`}
                sub="Advisory estimate: additional served pax/hr × 0.18 kg CO₂e/pax"
                icon={<Leaf size={16} />}
                accentColor="var(--saffron)"
                mono
              />
            </div>
            <div className="col-span-3">
              <MetricCard
                label="Strategy"
                value="Greedy Rule"
                sub="Heuristic · OR-Tools not integrated"
                icon={<Layers size={16} />}
                accentColor="var(--muted-teal)"
              />
            </div>
            <div className="col-span-3">
              <MetricCard
                label="Status & Source"
                value={(optimizationResult.optimization_status || optimizationResult.data_source).replace(/_/g, ' ')}
                sub={`${optimizationResult.data_source} · Advisory only (no auto-dispatch)`}
                mono
              />
            </div>
          </ContentGrid>

          {(optimizationResult.optimization_status === 'INFEASIBLE_CAPACITY' ||
            optimizationResult.optimization_status === 'NO_ELIGIBLE_VEHICLES') && (
            <div className="alert alert--warning" role="status">
              <div>
                <strong>{optimizationResult.optimization_status}:</strong>{' '}
                {optimizationResult.optimization_status === 'NO_ELIGIBLE_VEHICLES'
                  ? 'All fleet units are in MAINTENANCE or have zero capacity and cannot be assigned.'
                  : `Available eligible fleet capacity cannot serve full simulated corridor demand (${totalServed} pax/hr served vs. ${totalDemand} pax/hr demand; ${totalUnserved} pax/hr remain unserved). Headway wait reduction applies only to served trips and does not mean unmet demand is served.`}
              </div>
            </div>
          )}

          {/* Row 2: Before/After Chart (6 cols) + Explanations (6 cols) */}
          <ContentGrid>
            <div className="col-span-6">
              <div className="ui-card">
                <SectionHeader
                  title="Wait Time: Current vs. Optimised"
                  subtitle={`Headway / 2 proxy (1.5× cycle fallback if 0 buses) · ${isPeak ? 'Peak' : 'Off-Peak'} · Source: ${optimizationResult.data_source}`}
                />
                {chartData.length === 0 ? (
                  <EmptyState
                    title="Wait-Time Chart Unavailable"
                    description="No valid numeric headway or wait-time values were returned for plotting."
                  />
                ) : (
                  <div style={{ width: '100%', height: 240 }}>
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={chartData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E2DACB" />
                        <XAxis dataKey="corridor" stroke="#5C6B63" fontSize={12} />
                        <YAxis stroke="#5C6B63" fontSize={12} unit="m" />
                        <Tooltip
                          contentStyle={{
                            backgroundColor: '#FFFCF5',
                            borderColor: '#E2DACB',
                            borderRadius: 8,
                            fontSize: 12,
                          }}
                        />
                        <Legend wrapperStyle={{ fontSize: 12 }} />
                        <Bar
                          dataKey="beforeWait"
                          name="Current Wait (min)"
                          fill="#B69A6A"
                          radius={[4, 4, 0, 0]}
                          isAnimationActive={false}
                        />
                        <Bar
                          dataKey="afterWait"
                          name="Optimised Wait (min)"
                          fill="#315B46"
                          radius={[4, 4, 0, 0]}
                          isAnimationActive={false}
                        />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </div>
            </div>

            <div className="col-span-6">
              <div className="ui-card">
                <SectionHeader
                  title="Advisory Explanations"
                  subtitle="Transparent rule-based allocation reasoning"
                />
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8, flex: 1 }}>
                  {optimizationResult.explanations.map((exp, idx) => {
                    const displayExp = exp.replace(
                      /to cover (\d+) unserved passengers\/hr\./i,
                      'toward a $1 pax/hr deficit (partial coverage only; see Unserved column).'
                    );
                    return (
                      <div key={idx} className="alert alert--info" style={{ padding: '8px 12px' }}>
                        <span>{displayExp}</span>
                      </div>
                    );
                  })}
                  <div
                    style={{
                      marginTop: 4,
                      padding: '10px 12px',
                      borderRadius: 8,
                      border: '1px solid var(--border-subtle)',
                      backgroundColor: 'var(--bg-ivory)',
                      fontSize: '0.78rem',
                      color: 'var(--text-muted)',
                      lineHeight: 1.5,
                    }}
                  >
                    <strong style={{ color: 'var(--text-primary)' }}>
                      Assumptions &amp; Calculation Basis (SIMULATED · Advisory):
                    </strong>{' '}
                    Hourly capacity = <span className="mono">seats × (60 / cycle_min)</span> (e.g.,{' '}
                    <span className="mono">45 × 60/54 = 50 pax/hr</span> for RTH-104 toward 320 pax/hr demand, leaving 270 unserved).
                    Headway wait proxy = <span className="mono">headway / 2</span> for served trips, or{' '}
                    <span className="mono">(1.5 × cycle_min) / 2</span> zero-service fallback when 0 buses are assigned.
                    Emissions saved = <span className="mono">additional_served_pax/hr × 0.18 kg CO₂e/pax</span>.
                  </div>
                </div>
                {!isProduction && (
                  <div style={{ marginTop: 16, display: 'flex', justifyContent: 'flex-end', alignItems: 'center', gap: 10 }}>
                    {isDemoMode && (
                      <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                        Demo mode is read-only (advisory preview only)
                      </span>
                    )}
                    <button
                      type="button"
                      className="btn btn-primary btn-sm"
                      onClick={onApplyPlan}
                      disabled={isApplying || isDemoMode}
                      title={isDemoMode ? 'Disabled in read-only demo mode' : 'Apply assignments'}
                    >
                      {isApplying ? 'Applying…' : isDemoMode ? 'Apply (Demo Read-Only)' : 'Apply Advisory Assignments'}
                    </button>
                  </div>
                )}
              </div>
            </div>
          </ContentGrid>

          {/* Row 3: Recommendation Table */}
          <ContentGrid>
            <div className="col-span-12">
              <div className="ui-card">
                <SectionHeader
                  title="Recommended Corridor Allocations"
                  subtitle="Headway, assigned fleet, and utilization targets"
                />
                <DataTable>
                  <thead>
                    <tr>
                      <th>Corridor</th>
                      <th>Demand</th>
                      <th>Unserved</th>
                      <th>Assigned Fleet</th>
                      <th>Current Headway</th>
                      <th>Optimised Headway</th>
                      <th>Avg Wait</th>
                      <th>Utilization</th>
                    </tr>
                  </thead>
                  <tbody>
                    {optimizationResult.allocations.map((alloc) => (
                      <tr key={alloc.route_id}>
                        <td className="mono" style={{ fontWeight: 700 }}>{alloc.route_id}</td>
                        <td className="mono">{alloc.passenger_demand} pax/hr</td>
                        <td>
                          <StatusBadge tone={alloc.unallocated_demand > 0 ? 'saffron' : 'green'}>
                            {alloc.unallocated_demand > 0 ? `${alloc.unallocated_demand} pax/hr` : '0'}
                          </StatusBadge>
                        </td>
                        <td>
                          <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
                            {alloc.assigned_vehicle_ids.length === 0 ? (
                              <StatusBadge tone="error">None Assigned</StatusBadge>
                            ) : (
                              alloc.assigned_vehicle_ids.map((vid) => (
                                <StatusBadge key={vid} tone="neutral">
                                  {vid}
                                </StatusBadge>
                              ))
                            )}
                          </div>
                        </td>
                        <td className="mono" style={{ color: 'var(--text-muted)' }}>{alloc.current_headway_min} min</td>
                        <td className="mono" style={{ color: 'var(--nawabi-green)', fontWeight: 700 }}>
                          {alloc.optimized_headway_min} min
                        </td>
                        <td className="mono">{alloc.estimated_waiting_time_min} min</td>
                        <td>
                          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                            <div className="progress-bar" style={{ width: 64 }}>
                              <div
                                className="progress-bar__fill"
                                style={{ width: `${Math.min(100, alloc.expected_utilization_pct)}%` }}
                              />
                            </div>
                            <span className="mono" style={{ fontSize: '0.76rem' }}>
                              {alloc.expected_utilization_pct}%
                            </span>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </DataTable>
              </div>
            </div>
          </ContentGrid>
        </>
      )}
    </PageContainer>
  );
}
