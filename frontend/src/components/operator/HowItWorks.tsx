import { Database, BrainCircuit, Sliders, Activity, ShieldCheck, CheckCircle2 } from 'lucide-react';
import {
  PageContainer,
  PageHeader,
  ContentGrid,
  SectionHeader,
  StatusBadge,
  DataTable,
} from '../ui/LayoutPrimitives';

const MATRIX_ROWS = [
  { area: 'FastAPI Backend & Health API', status: 'WORKING', note: 'Isolated demo/dev/prod runtime gates; SQLite persistence' },
  { area: 'Demand Forecast (Random Forest v2)', status: 'WORKING', note: 'Server-side 21-feature historical replay for +15m, +30m, +60m' },
  { area: 'Simulated Fleet & Waypoint Ticker', status: 'PARTIALLY WORKING', note: '5 simulated RTH-* buses along 4 corridors (not live GPS)' },
  { area: 'Fleet Optimisation', status: 'PARTIALLY WORKING', note: 'Prototype rule-based heuristic (OR-Tools solver planned)' },
  { area: 'Lucknow Static Schedule & GTFS Data', status: 'WORKING (OFFLINE)', note: '22 LCTSL timetable routes + 32 community GTFS reconciled offline' },
  { area: 'Passenger Observation Pipeline', status: 'WORKING (OFFLINE)', note: 'Privacy-preserving CSV ingestion, quarantine & review workflow' },
  { area: 'Multimodal RAPTOR Journey Planner', status: 'WORKING', note: 'Round-based Bus + simulated Metro + Walk search with opportunistic reranking' },
  { area: 'Live Provider GPS Feeds', status: 'NOT IMPLEMENTED', note: 'Awaiting authorized LCTSL/Chalo partner credentials & canonical network sign-off' },
];

export default function HowItWorks() {
  return (
    <PageContainer>
      <PageHeader
        title="How Rathniti Works"
        subtitle="Plain-language architecture, data provenance, and current prototype boundaries"
        actions={<StatusBadge tone="gold">REVIEWER GUIDE · SIMULATED DEMO</StatusBadge>}
      />

      <ContentGrid>
        <div className="col-span-6">
          <div className="ui-card" style={{ height: '100%' }}>
            <SectionHeader
              title="1. How Transport Data Enters Rathniti"
              subtitle="Strict separation between official static, unverified community, and simulated data"
              action={<Database size={16} />}
            />
            <p style={{ fontSize: 13.5, lineHeight: 1.6, opacity: 0.88 }}>
              Rathniti separates every record by its origin. Published LCTSL timetables (22 routes) are tagged{' '}
              <strong>OFFICIAL_STATIC</strong>, community GTFS feeds (32 routes, 707 stops) remain{' '}
              <strong>UNVERIFIED</strong> pending license and direction sign-off, and the 4-corridor / 5-bus demo
              environment is explicitly labelled <strong>SIMULATED</strong>. No mock coordinates are ever presented as
              live vehicle telemetry.
            </p>
          </div>
        </div>

        <div className="col-span-6">
          <div className="ui-card" style={{ height: '100%' }}>
            <SectionHeader
              title="2. How Passenger Demand Is Predicted"
              subtitle="Random Forest v2 models across 15, 30, and 60-minute horizons"
              action={<BrainCircuit size={16} />}
            />
            <p style={{ fontSize: 13.5, lineHeight: 1.6, opacity: 0.88 }}>
              When you select a route, stop, and historical simulation timestamp in <em>Route Analytics</em>,
              the FastAPI backend assembles 21 point-in-time features server-side (time-of-day, lags, 1h rolling mean/std,
              previous-day slot, and strictly prior stop history) and runs three Random Forest v2 models to forecast
              arrivals in a single future 15-minute interval at <strong>t+15m</strong>, <strong>t+30m</strong>, and{' '}
              <strong>t+60m</strong>.
            </p>
          </div>
        </div>

        <div className="col-span-6">
          <div className="ui-card" style={{ height: '100%' }}>
            <SectionHeader
              title="3. How Fleet Allocation Decisions Are Calculated"
              subtitle="Prototype heuristic today; OR-Tools constraint solver next"
              action={<Sliders size={16} />}
            />
            <p style={{ fontSize: 13.5, lineHeight: 1.6, opacity: 0.88 }}>
              The <em>Optimisation</em> tab currently executes a transparent <strong>prototype rule-based heuristic</strong>{' '}
              that reallocates the 5 simulated buses across corridors and compares projected average wait times under Peak
              vs Off-Peak demand. Full OR-Tools constrained optimization is planned once canonical routes and real
              observations are promoted.
            </p>
          </div>
        </div>

        <div className="col-span-6">
          <div className="ui-card" style={{ height: '100%' }}>
            <SectionHeader
              title="4. How Simulations Evaluate Operational Scenarios"
              subtitle="Step-by-step waypoint simulation & read-only demo protection"
              action={<Activity size={16} />}
            />
            <p style={{ fontSize: 13.5, lineHeight: 1.6, opacity: 0.88 }}>
              The simulation ticker advances the 5 <code>SIMULATED</code> buses (<code>RTH-101</code> through{' '}
              <code>RTH-105</code>) along corridor waypoints so evaluators can inspect route coverage, utilization, and
              headway effects. In public Demo mode, database mutations are blocked to preserve a clean, reproducible
              evaluation state.
            </p>
          </div>
        </div>

        <div className="col-span-12">
          <div className="ui-card">
            <SectionHeader
              title="5. What Is Simulated vs Verified (Feature Completion Matrix)"
              subtitle="Honest status of implemented vs planned capabilities"
              action={<ShieldCheck size={16} />}
            />
            <DataTable>
              <thead>
                <tr>
                  <th>Capability</th>
                  <th>Status</th>
                  <th>Details</th>
                </tr>
              </thead>
              <tbody>
                {MATRIX_ROWS.map((r) => (
                  <tr key={r.area}>
                    <td style={{ fontWeight: 600 }}>{r.area}</td>
                    <td>
                      <StatusBadge
                        tone={
                          r.status === 'WORKING'
                            ? 'teal'
                            : r.status.startsWith('PARTIAL') || r.status.includes('OFFLINE')
                              ? 'gold'
                              : 'neutral'
                        }
                      >
                        <CheckCircle2 size={11} style={{ marginRight: 4 }} />
                        {r.status}
                      </StatusBadge>
                    </td>
                    <td style={{ color: 'var(--text-secondary)' }}>{r.note}</td>
                  </tr>
                ))}
              </tbody>
            </DataTable>
          </div>
        </div>
      </ContentGrid>
    </PageContainer>
  );
}
