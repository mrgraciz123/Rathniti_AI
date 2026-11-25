import { Leaf, Fuel, ShieldAlert } from 'lucide-react';
import type { OptimizationResult, Vehicle } from '../../types';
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
  const savedKgHr = optimizationResult ? optimizationResult.total_emissions_saved_kg : null;

  return (
    <PageContainer>
      <PageHeader
        title="Fleet Sustainability & Emissions"
        subtitle="Advisory carbon abatement modeling with traceable calculation assumptions"
        actions={<StatusBadge tone="gold">{isProduction ? 'UNAVAILABLE' : 'SIMULATED MODEL'}</StatusBadge>}
      />

      <ContentGrid>
        <div className="col-span-4">
          <MetricCard
            label="Estimated Hourly Abatement"
            value={savedKgHr !== null && !isProduction ? `${savedKgHr} kg CO₂/hr` : '—'}
            sub="Advisory optimization estimate"
            icon={<Leaf size={16} />}
            accentColor="var(--nawabi-green)"
            mono
          />
        </div>
        <div className="col-span-4">
          <MetricCard
            label="Baseline Car Emission Factor"
            value="120 g/km"
            sub="Reference urban passenger-km baseline"
            icon={<Fuel size={16} />}
            accentColor="var(--muted-teal)"
            mono
          />
        </div>
        <div className="col-span-4">
          <MetricCard
            label="Monitored Fleet Units"
            value={isProduction ? '—' : vehicles.length}
            sub={isProduction ? 'Provider disconnected' : 'SIMULATED fleet scope'}
            icon={<ShieldAlert size={16} />}
            accentColor="var(--saffron)"
            mono
          />
        </div>
      </ContentGrid>

      <ContentGrid>
        <div className="col-span-12">
          <div className="ui-card">
            <SectionHeader
              title="Traceable Calculation Assumptions"
              subtitle="All sustainability outputs are advisory estimates and require verified fuel/odometer telemetry for compliance reporting"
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
                  <td>Modal Shift Baseline</td>
                  <td className="mono">120 g CO₂ / pax-km</td>
                  <td>Urban two-wheeler / private car displacement heuristic</td>
                  <td><StatusBadge tone="gold">ADVISORY ESTIMATE</StatusBadge></td>
                </tr>
                <tr>
                  <td>Headway Idle Reduction</td>
                  <td className="mono">2.4 L/hr diesel equiv.</td>
                  <td>Reduced depot/terminal staging via proportional headway</td>
                  <td><StatusBadge tone="gold">SIMULATED</StatusBadge></td>
                </tr>
                <tr>
                  <td>Walk-Access Zero Emission</td>
                  <td className="mono">0 g CO₂ / km</td>
                  <td>OSM pedestrian walking network connectivity</td>
                  <td><StatusBadge tone="teal">OSM_DERIVED</StatusBadge></td>
                </tr>
              </tbody>
            </DataTable>
          </div>
        </div>
      </ContentGrid>
    </PageContainer>
  );
}

