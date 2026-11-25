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
import { Users, Bus, Clock, Leaf } from 'lucide-react';
import type { Vehicle, RouteDemand, OptimizationResult } from '../types';
import {
  PageContainer,
  PageHeader,
  ContentGrid,
  SectionHeader,
  MetricCard,
  StatusBadge,
  EmptyState,
} from './ui/LayoutPrimitives';

interface DemandAnalyticsProps {
  vehicles: Vehicle[];
  demandList: RouteDemand[];
  optimizationResult: OptimizationResult | null;
  isProduction?: boolean;
}

export default function DemandAnalytics({
  vehicles,
  demandList,
  optimizationResult,
  isProduction = false,
}: DemandAnalyticsProps) {
  const activeDemandList = isProduction ? [] : demandList;

  const demandChartData = activeDemandList.map((d) => {
    const assignedBuses = vehicles.filter((v) => v.route_id === d.route_id && v.status !== 'IDLE').length;
    const busCount = Math.max(assignedBuses, d.route_id === 'ROUTE-LKO-101' ? 2 : 1);
    return {
      corridor: d.route_id.replace('ROUTE-LKO-', 'C-'),
      demand: d.hourly_passenger_demand,
      capacity: busCount * 65,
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
        subtitle="Corridor throughput, hourly passenger demand, and headway performance"
        actions={<StatusBadge tone={isProduction ? 'gold' : 'teal'}>Source: {sourceLabel}</StatusBadge>}
      />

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
