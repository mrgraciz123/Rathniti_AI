import { useEffect, useState } from 'react';
import { Leaf, Fuel, ShieldAlert, CarFront, TrainFront } from 'lucide-react';
import { API_BASE_URL } from '../../apiConfig';
import type { NetworkSustainabilityOverview, OptimizationResult, Vehicle } from '../../types';
import {
  PageContainer,
  PageHeader,
  ContentGrid,
  SectionHeader,
  MetricCard,
  StatusBadge,
  DataTable,
} from '../ui/LayoutPrimitives';

interface SustainabilityProps {
  optimizationResult: OptimizationResult | null;
  vehicles: Vehicle[];
  isProduction?: boolean;
}

export default function Sustainability({
  optimizationResult,
  vehicles,
  isProduction = false,
}: SustainabilityProps) {
  const [overview, setOverview] = useState<NetworkSustainabilityOverview | null>(null);

  useEffect(() => {
    if (isProduction) return;
    let active = true;
    void (async () => {
      await Promise.resolve();
      if (!active) return;
      try {
        const res = await fetch(`${API_BASE_URL}/api/sustainability/overview?is_peak=true`);
        if (!res.ok) return;
        const data: NetworkSustainabilityOverview = await res.json();
        if (active) setOverview(data);
      } catch {
        // Leave overview null on network error
      }
    })();
    return () => {
      active = false;
    };
  }, [isProduction]);

  const activeOverview = isProduction ? null : overview;
  const savedKgHr = activeOverview?.total_co2_saved_kg_hr ?? optimizationResult?.total_emissions_saved_kg ?? null;

  return (
    <PageContainer>
      <PageHeader
        title="Fleet Sustainability & Emissions"
        subtitle="Advisory multimodal carbon abatement & estimated private-vehicle trip avoidance"
        actions={
          <StatusBadge tone={isProduction ? 'neutral' : 'gold'}>
            {isProduction ? 'UNAVAILABLE' : 'ESTIMATED · SIMULATED MODEL'}
          </StatusBadge>
        }
      />

      <ContentGrid>
        <div className="col-span-3">
          <MetricCard
            label="Est. Network CO₂e Avoided"
            value={savedKgHr !== null && !isProduction ? `${savedKgHr} kg/hr` : 'Unavailable'}
            sub={
              activeOverview && !isProduction
                ? `Public ${activeOverview.total_public_co2_kg_hr} vs Car ${activeOverview.total_baseline_co2_kg_hr} kg/hr`
                : 'Run optimization or load overview'
            }
            icon={<Leaf size={16} />}
            accentColor="var(--nawabi-green)"
            mono
          />
        </div>
        <div className="col-span-3">
          <MetricCard
            label="Bus + Metro Demand"
            value={
              activeOverview && !isProduction
                ? `${activeOverview.bus_passenger_trips_hr + activeOverview.metro_passenger_trips_hr} pax/hr`
                : 'Unavailable'
            }
            sub={
              activeOverview && !isProduction
                ? `Bus ${activeOverview.mode_distribution.BUS_PCT ?? 0}% · Metro ${activeOverview.mode_distribution.METRO_PCT ?? 0}%`
                : 'SIMULATED mode split'
            }
            icon={<TrainFront size={16} />}
            accentColor="var(--muted-teal)"
            mono
          />
        </div>
        <div className="col-span-3">
          <MetricCard
            label="Est. Car Trips Avoided"
            value={
              activeOverview?.estimated_private_trips_avoided_hr != null && !isProduction
                ? `${activeOverview.estimated_private_trips_avoided_hr}/hr`
                : 'Unavailable'
            }
            sub={
              activeOverview?.estimated_vkt_avoided_km_hr != null && !isProduction
                ? `~${activeOverview.estimated_vkt_avoided_km_hr} VKT/hr · Walk ${activeOverview.walking_contribution_km_hr} km/hr`
                : 'Assumes 1.3 pax/private car'
            }
            icon={<CarFront size={16} />}
            accentColor="var(--saffron)"
            mono
          />
        </div>
        <div className="col-span-3">
          <MetricCard
            label="Fuel / Idle Telemetry"
            value="Unavailable"
            sub={`Monitored fleet: ${isProduction ? '0' : vehicles.length} units (OBD absent)`}
            icon={<Fuel size={16} />}
            accentColor="var(--antique-gold)"
            mono
          />
        </div>
      </ContentGrid>

      {activeOverview && !isProduction && (
        <div className="alert alert--info" role="status">
          <div>
            <strong>How Hourly CO₂e Avoided Is Derived (Not Measured Citywide):</strong>{' '}
            Summed across simulated Bus + Metro corridors as{' '}
            <span className="mono">hourly_pax × avg_trip_km × (142 − mode_factor) / 1000</span>{' '}
            (TTW for Bus/Car, Scope-2 grid for Metro). This represents simulated corridor potential, not measured traffic or citywide tailpipe reductions.
          </div>
        </div>
      )}

      {activeOverview && activeOverview.route_comparisons.length > 0 && (
        <ContentGrid>
          <div className="col-span-12">
            <div className="ui-card">
              <SectionHeader
                title="Route-Level Environmental Comparison (ESTIMATED · SIMULATED)"
                subtitle="Corridor public-transport CO₂e compared against equivalent private-car baseline"
                action={<StatusBadge tone="gold">{activeOverview.provenance}</StatusBadge>}
              />
              <DataTable>
                <thead>
                  <tr>
                    <th>Corridor</th>
                    <th>Mode</th>
                    <th>Pax / hr</th>
                    <th>Avg Trip (km)</th>
                    <th>Public CO₂e (kg/hr)</th>
                    <th>Car Baseline (kg/hr)</th>
                    <th>CO₂e Saved (kg/hr)</th>
                    <th>Car Trips Avoided</th>
                  </tr>
                </thead>
                <tbody>
                  {activeOverview.route_comparisons.map((rc) => (
                    <tr key={rc.route_id}>
                      <td>
                        <strong>{rc.route_id}</strong>
                        <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>{rc.route_name}</div>
                      </td>
                      <td>
                        <StatusBadge tone={rc.mode === 'METRO' ? 'saffron' : 'green'}>{rc.mode}</StatusBadge>
                      </td>
                      <td className="mono">{rc.hourly_passengers}</td>
                      <td className="mono">{rc.avg_trip_km}</td>
                      <td className="mono">{rc.public_co2_kg_hr}</td>
                      <td className="mono">{rc.baseline_private_co2_kg_hr}</td>
                      <td className="mono" style={{ color: 'var(--nawabi-green)', fontWeight: 700 }}>{rc.co2_saved_kg_hr}</td>
                      <td className="mono">{rc.estimated_private_trips_avoided_hr}</td>
                    </tr>
                  ))}
                </tbody>
              </DataTable>
            </div>
          </div>
        </ContentGrid>
      )}

      <ContentGrid>
        <div className="col-span-12">
          <div className="ui-card">
            <SectionHeader
              title="Traceable Calculation Assumptions & Disclaimers"
              subtitle="All sustainability outputs are advisory estimates and require verified fuel/odometer telemetry for compliance reporting"
              action={<ShieldAlert size={16} style={{ color: 'var(--saffron)' }} />}
            />
            <DataTable>
              <thead>
                <tr>
                  <th>Parameter</th>
                  <th>Assumed Value</th>
                  <th>Basis / Scope</th>
                  <th>Verification Status</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>Bus / Metro Emission Factors</td>
                  <td className="mono">68 g / 28 g CO₂e/pkm</td>
                  <td>Urban bus (30 pax) vs electric metro traction (180 pax)</td>
                  <td><StatusBadge tone="gold">ESTIMATED</StatusBadge></td>
                </tr>
                <tr>
                  <td>Private Car Baseline & Occupancy</td>
                  <td className="mono">142 g CO₂e/pkm @ 1.3 pax</td>
                  <td>Used for baseline CO₂e and avoided vehicle-trip estimates; not measured traffic counts</td>
                  <td><StatusBadge tone="gold">ESTIMATED</StatusBadge></td>
                </tr>
                <tr>
                  <td>Diesel Fuel & Idle Telemetry</td>
                  <td className="mono">Unavailable</td>
                  <td>No verified onboard fuel flow or odometer telemetry connected</td>
                  <td><StatusBadge tone="neutral">UNAVAILABLE</StatusBadge></td>
                </tr>
              </tbody>
            </DataTable>
          </div>
        </div>
      </ContentGrid>
    </PageContainer>
  );
}
