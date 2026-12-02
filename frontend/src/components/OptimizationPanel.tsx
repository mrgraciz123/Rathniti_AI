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
}: OptimizationPanelProps) {
  const chartData =
    optimizationResult?.allocations.map((a) => ({
      corridor: a.route_id.replace('ROUTE-LKO-', 'C-'),
      beforeWait: Math.round(a.current_headway_min / 2),
      afterWait: a.estimated_waiting_time_min,
    })) || [];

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
      ) : optimizationResult ? (
        <>
          {/* Row 1: Current Allocation Summary KPIs */}
          <ContentGrid>
            <div className="col-span-3">
              <MetricCard
                label="Avg Wait (Before → After)"
                value={`${optimizationResult.before_avg_waiting_time_min}m → ${optimizationResult.after_avg_waiting_time_min}m`}
                sub={`↓ ${optimizationResult.improvement_pct}% estimated reduction`}
                icon={<Clock size={16} />}
                accentColor="var(--nawabi-green)"
                mono
              />
            </div>
            <div className="col-span-3">
              <MetricCard
                label="Est. Emissions Saved"
                value={`${optimizationResult.total_emissions_saved_kg} kg/hr`}
                sub="Advisory modal-shift estimate"
                icon={<Leaf size={16} />}
                accentColor="var(--saffron)"
                mono
              />
            </div>
            <div className="col-span-3">
              <MetricCard
                label="Strategy"
                value="Proportional"
                sub="Balanced corridor headway"
                icon={<Layers size={16} />}
                accentColor="var(--muted-teal)"
              />
            </div>
            <div className="col-span-3">
              <MetricCard
                label="Solver Data Source"
                value={optimizationResult.data_source}
                sub="Advisory only · Human review required"
                mono
              />
            </div>
          </ContentGrid>

          {/* Row 2: Before/After Chart (6 cols) + Explanations (6 cols) */}
          <ContentGrid>
            <div className="col-span-6">
              <div className="ui-card">
                <SectionHeader
                  title="Wait Time: Current vs. Optimised"
                  subtitle={`Minutes per passenger · ${isPeak ? 'Peak' : 'Off-Peak'} · Source: ${optimizationResult.data_source}`}
                />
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
                      <Bar dataKey="beforeWait" name="Current Wait (min)" fill="#B69A6A" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="afterWait" name="Optimised Wait (min)" fill="#315B46" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            <div className="col-span-6">
              <div className="ui-card">
                <SectionHeader
                  title="Advisory Explanations"
                  subtitle="Transparent rule-based allocation reasoning"
                />
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8, flex: 1 }}>
                  {optimizationResult.explanations.map((exp, idx) => (
                    <div key={idx} className="alert alert--info" style={{ padding: '8px 12px' }}>
                      <span>{exp}</span>
                    </div>
                  ))}
                </div>
                {!isProduction && (
                  <div style={{ marginTop: 16, display: 'flex', justifyContent: 'flex-end' }}>
                    <button
                      type="button"
                      className="btn btn-primary btn-sm"
                      onClick={onApplyPlan}
                      disabled={isApplying}
                    >
                      {isApplying ? 'Applying…' : 'Apply Advisory Assignments'}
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
                          <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
                            {alloc.assigned_vehicle_ids.map((vid) => (
                              <StatusBadge key={vid} tone={vid === 'RTH-104' ? 'teal' : 'neutral'}>
                                {vid}
                              </StatusBadge>
                            ))}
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
      ) : null}
    </PageContainer>
  );
}
