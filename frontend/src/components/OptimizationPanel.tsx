import type { OptimizationResult } from '../types';

interface OptimizationPanelProps {
  optimizationResult: OptimizationResult | null;
  onRunOptimization: (isPeak: boolean) => void;
  onApplyPlan: () => void;
  isOptimizing: boolean;
  isApplying: boolean;
  isPeak: boolean;
  onTogglePeak: (peak: boolean) => void;
  applySuccessMessage: string | null;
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
}: OptimizationPanelProps) {
  return (
    <div className="card optimization-panel">
      {/* Header and Controls */}
      <div className="opt-header-row">
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
            <h2 className="card-title">Fleet Optimization Engine</h2>
            <span className="tag-badge royal-badge">AI ADVISORY</span>
          </div>
          <p className="card-desc">
            Transparent demand-weighted mathematical solver for vehicle allocation, headway minimization, and crowd mitigation
          </p>
        </div>

        <div className="opt-control-group">
          <div className="peak-switch">
            <button
              type="button"
              className={`filter-btn ${isPeak ? 'active' : ''}`}
              onClick={() => onTogglePeak(true)}
            >
              Peak Hours (8-11 AM, 5-8 PM)
            </button>
            <button
              type="button"
              className={`filter-btn ${!isPeak ? 'active' : ''}`}
              onClick={() => onTogglePeak(false)}
            >
              Off-Peak Normal
            </button>
          </div>

          <button
            type="button"
            className="btn-primary"
            onClick={() => onRunOptimization(isPeak)}
            disabled={isOptimizing}
          >
            {isOptimizing ? 'Computing Allocation...' : '⚡ Run Optimization'}
          </button>
        </div>
      </div>

      {applySuccessMessage && (
        <div className="success-banner" role="alert">
          <span>✓</span>
          <span>{applySuccessMessage}</span>
        </div>
      )}

      {/* KPI Comparison Cards */}
      {optimizationResult && (
        <>
          <div className="fleet-stats-grid" style={{ marginTop: '1.25rem' }}>
            <div className="stat-card">
              <span className="stat-label">Avg Passenger Waiting Time</span>
              <div style={{ display: 'flex', alignItems: 'baseline', gap: '0.5rem', marginTop: '0.25rem' }}>
                <span style={{ fontSize: '1.3rem', color: '#94a3b8', textDecoration: 'line-through' }}>
                  {optimizationResult.before_avg_waiting_time_min}m
                </span>
                <span className="stat-value" style={{ color: '#10b981' }}>
                  {optimizationResult.after_avg_waiting_time_min} min
                </span>
                <span className="improvement-pill">
                  &darr; {optimizationResult.improvement_pct}%
                </span>
              </div>
            </div>

            <div className="stat-card">
              <span className="stat-label">Estimated Emissions Saved</span>
              <span className="stat-value" style={{ color: '#f59e0b' }}>
                {optimizationResult.total_emissions_saved_kg} kg CO₂/hr
              </span>
              <span style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '0.2rem' }}>
                From modal shift & reduced idling
              </span>
            </div>

            <div className="stat-card">
              <span className="stat-label">Optimization Strategy</span>
              <span className="stat-value" style={{ color: '#38bdf8', fontSize: '1.25rem' }}>
                Proportional Headway
              </span>
              <span style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '0.2rem' }}>
                Balanced load factor across routes
              </span>
            </div>

            <div className="stat-card">
              <span className="stat-label">Solver Data Integrity</span>
              <span className="stat-value" style={{ color: '#a855f7', fontSize: '1.25rem' }}>
                {optimizationResult.data_source}
              </span>
              <span style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '0.2rem' }}>
                Non-intrusive advisory model
              </span>
            </div>
          </div>

          {/* Allocation Comparison Table */}
          <div className="table-container" style={{ marginTop: '1.5rem' }}>
            <table className="fleet-table">
              <thead>
                <tr>
                  <th>Corridor</th>
                  <th>Hourly Demand</th>
                  <th>Recommended Fleet</th>
                  <th>Current Headway</th>
                  <th>Optimized Headway</th>
                  <th>Avg Wait Time</th>
                  <th>Unallocated Demand</th>
                  <th>Utilization</th>
                </tr>
              </thead>
              <tbody>
                {optimizationResult.allocations.map((alloc) => (
                  <tr key={alloc.route_id}>
                    <td>
                      <span className="route-badge">{alloc.route_id}</span>
                    </td>
                    <td>
                      <span style={{ fontWeight: 600 }}>{alloc.passenger_demand} pax/hr</span>
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap' }}>
                        {alloc.assigned_vehicle_ids.map((vid) => (
                          <span
                            key={vid}
                            className="vehicle-tag-pill"
                            style={{
                              background: vid === 'RTH-104' ? '#1e3a8a' : '#1e293b',
                              border: vid === 'RTH-104' ? '1px solid #3b82f6' : '1px solid #334155',
                              color: vid === 'RTH-104' ? '#60a5fa' : '#f8fafc',
                            }}
                          >
                            🚌 {vid} {vid === 'RTH-104' ? '★ (Mobilized)' : ''}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td style={{ color: '#94a3b8' }}>{alloc.current_headway_min} min</td>
                    <td>
                      <span style={{ color: '#10b981', fontWeight: 'bold' }}>
                        {alloc.optimized_headway_min} min
                      </span>
                    </td>
                    <td>
                      <span style={{ color: '#38bdf8', fontWeight: 600 }}>
                        {alloc.estimated_waiting_time_min} min
                      </span>
                    </td>
                    <td>
                      {alloc.unallocated_demand > 0 ? (
                        <span style={{ color: '#fb7185', fontWeight: 'bold' }}>
                          +{alloc.unallocated_demand} pax
                        </span>
                      ) : (
                        <span style={{ color: '#10b981' }}>0 (Full coverage)</span>
                      )}
                    </td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <div className="progress-bar-bg">
                          <div
                            className="progress-bar-fill"
                            style={{
                              width: `${Math.min(alloc.expected_utilization_pct, 100)}%`,
                              backgroundColor:
                                alloc.expected_utilization_pct > 90
                                  ? '#f59e0b'
                                  : alloc.expected_utilization_pct < 50
                                  ? '#94a3b8'
                                  : '#10b981',
                            }}
                          />
                        </div>
                        <span style={{ fontSize: '0.8rem', fontFamily: 'monospace' }}>
                          {alloc.expected_utilization_pct}%
                        </span>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* AI Decision Explanations */}
          <div className="explanations-box" style={{ marginTop: '1.5rem' }}>
            <h4 style={{ fontSize: '0.95rem', color: '#f8fafc', marginBottom: '0.75rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <span>🧠</span> Transparent Optimization Explanations
            </h4>
            <div className="explanation-items">
              {optimizationResult.explanations.map((exp, idx) => (
                <div key={idx} className="explanation-pill">
                  <span className="bullet-dot" />
                  <span>{exp}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Apply Plan Button */}
          <div style={{ marginTop: '1.5rem', display: 'flex', justifyContent: 'flex-end', gap: '1rem', alignItems: 'center' }}>
            <span style={{ fontSize: '0.82rem', color: '#94a3b8' }}>
              Review recommendations above before updating vehicle routes in database.
            </span>
            <button
              type="button"
              className="btn-primary"
              style={{ background: 'linear-gradient(135deg, #f59e0b, #d97706)', color: '#0f172a', fontWeight: 'bold' }}
              onClick={onApplyPlan}
              disabled={isApplying}
            >
              {isApplying ? 'Applying Assignments...' : '✓ Apply Assignments to Fleet'}
            </button>
          </div>
        </>
      )}
    </div>
  );
}
