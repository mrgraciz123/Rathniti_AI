import { Leaf, Footprints, Bus, Award } from 'lucide-react';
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
import {
  PageContainer,
  PageHeader,
  ContentGrid,
  SectionHeader,
  MetricCard,
  StatusBadge,
} from '../ui/LayoutPrimitives';

const SIMULATED_WEEKLY_SERIES = [
  { day: 'Mon', co2SavedKg: 0.4, walkKm: 0.9 },
  { day: 'Tue', co2SavedKg: 0.5, walkKm: 1.2 },
  { day: 'Wed', co2SavedKg: 0.3, walkKm: 0.7 },
  { day: 'Thu', co2SavedKg: 0.6, walkKm: 1.4 },
  { day: 'Fri', co2SavedKg: 0.6, walkKm: 1.1 },
];

export default function HaritSafar() {
  return (
    <PageContainer>
      <PageHeader
        title="Harit Safar — Green Mobility"
        subtitle="Personal sustainability insights and active walking impact across Lucknow"
        actions={<StatusBadge tone="gold">SIMULATED ESTIMATES ONLY</StatusBadge>}
      />

      <div className="alert alert--info" role="status">
        <div>
          <strong>Provenance Notice:</strong> All CO₂ savings, journey counts, and walking step metrics below are{' '}
          <strong>SIMULATED prototype estimates</strong> (assuming 120 g CO₂/km private car baseline). They do not represent verified individual emissions.
        </div>
      </div>

      {/* Row 1: 3 Equal-Height Metric Cards */}
      <ContentGrid>
        <div className="col-span-4">
          <MetricCard
            label="Estimated CO₂ Avoided"
            value="2.4 kg"
            sub="SIMULATED · Weekly vs. private car"
            icon={<Leaf size={16} />}
            accentColor="var(--nawabi-green)"
            mono
          />
        </div>
        <div className="col-span-4">
          <MetricCard
            label="Public Transit Trips"
            value="7 trips"
            sub="SIMULATED · Bus + Metro corridors"
            icon={<Bus size={16} />}
            accentColor="var(--muted-teal)"
            mono
          />
        </div>
        <div className="col-span-4">
          <MetricCard
            label="Walking Connections"
            value="5.3 km"
            sub="SIMULATED · First & last mile"
            icon={<Footprints size={16} />}
            accentColor="var(--saffron)"
            mono
          />
        </div>
      </ContentGrid>

      {/* Row 2: Sustainability Progress Chart (7 cols) + Walking Challenges (5 cols) */}
      <ContentGrid>
        <div className="col-span-7">
          <div className="ui-card">
            <SectionHeader
              title="Weekly Sustainability Progress"
              subtitle="Daily CO₂ avoided (kg) vs. walking distance (km) · Mon–Fri"
              action={<StatusBadge tone="gold">SIMULATED</StatusBadge>}
            />
            <div style={{ width: '100%', height: 260 }}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={SIMULATED_WEEKLY_SERIES}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2DACB" />
                  <XAxis dataKey="day" stroke="#5C6B63" fontSize={12} />
                  <YAxis stroke="#5C6B63" fontSize={12} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#FFFCF5',
                      borderColor: '#E2DACB',
                      borderRadius: 8,
                      fontSize: 12,
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Bar dataKey="co2SavedKg" name="CO₂ Avoided (kg)" fill="#315B46" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="walkKm" name="Walking (km)" fill="#E58A27" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        <div className="col-span-5">
          <div className="ui-card">
            <SectionHeader
              title="Walking Challenges"
              subtitle="First-mile & last-mile goals (SIMULATED)"
              action={<Award size={16} style={{ color: 'var(--saffron)' }} />}
            />
            <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              {[
                { label: 'Walk to 5 different Lucknow stops', pct: 60, note: '3 / 5 stops' },
                { label: 'Complete 3 bus-to-metro walks', pct: 33, note: '1 / 3 transfers' },
                { label: 'Reach 10 km monthly active walk', pct: 53, note: '5.3 / 10 km' },
              ].map((item) => (
                <div key={item.label}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.82rem', marginBottom: 6 }}>
                    <span style={{ fontWeight: 600 }}>{item.label}</span>
                    <span className="mono" style={{ color: 'var(--nawabi-green)', fontWeight: 700 }}>{item.note}</span>
                  </div>
                  <div className="progress-bar">
                    <div className="progress-bar__fill" style={{ width: `${item.pct}%` }} />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </ContentGrid>

      {/* Row 3: Recommendations (6 cols) + Environmental Learning (6 cols) */}
      <ContentGrid>
        <div className="col-span-6">
          <div className="ui-card">
            <SectionHeader
              title="Green Mobility Recommendations"
              subtitle="Actionable corridor choices for Lucknow commuters"
            />
            <ul style={{ paddingLeft: 18, display: 'flex', flexDirection: 'column', gap: 8, fontSize: '0.84rem', color: 'var(--text-secondary)' }}>
              <li>Prefer the Charbagh ↔ Hazratganj transit corridor during morning peak hours to avoid arterial congestion.</li>
              <li>Use UPMRC North–South Metro interchanges for zero-tailpipe urban trunk travel.</li>
              <li>Walk short stop-access legs under 600 m instead of single-occupancy motorized rides.</li>
            </ul>
          </div>
        </div>

        <div className="col-span-6">
          <div className="ui-card">
            <SectionHeader
              title="Methodology & Learning"
              subtitle="How Rathniti estimates modal-shift emissions"
            />
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8, fontSize: '0.84rem', color: 'var(--text-secondary)' }}>
              <p>
                <strong>Baseline Factor:</strong> Private car trips in Indian urban traffic average ~120–145 g CO₂/passenger-km, whereas shared diesel/electric city buses reduce per-passenger emissions by 65–85% at moderate load factors.
              </p>
              <p>
                <strong>Walking Graph:</strong> Last-mile pedestrian distances are computed from OpenStreetMap (OSM) walkway topologies when imported into the local walking service.
              </p>
            </div>
          </div>
        </div>
      </ContentGrid>
    </PageContainer>
  );
}

