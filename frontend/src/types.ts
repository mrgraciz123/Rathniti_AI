export interface Vehicle {
  vehicle_id: string;
  route_id: string;
  status: 'IN_TRANSIT' | 'STOPPED' | 'IDLE' | 'MAINTENANCE';
  latitude: number;
  longitude: number;
  speed_kmph: number;
  capacity: number;
  data_source: string;
  last_updated: string;
}

export interface FleetResponse {
  total: number;
  data_source: string;
  vehicles: Vehicle[];
}

export interface Stop {
  stop_id: string;
  route_id: string;
  name: string;
  sequence: number;
  latitude: number;
  longitude: number;
}

export interface Route {
  route_id: string;
  name: string;
  origin: string;
  destination: string;
  distance_km: number;
  base_cycle_time_min: number;
  color: string;
  stops: Stop[];
}

export interface RouteListResponse {
  total: number;
  data_source: string;
  routes: Route[];
}

export interface RouteDemand {
  route_id: string;
  hourly_passenger_demand: number;
  is_peak: boolean;
  underutilized: boolean;
  overcrowded: boolean;
  data_source: string;
  last_updated: string;
}

export interface DemandResponse {
  total_hourly_demand: number;
  routes_demand: RouteDemand[];
  data_source: string;
}

export interface AllocationPlan {
  route_id: string;
  assigned_vehicle_ids: string[];
  current_headway_min: number;
  optimized_headway_min: number;
  passenger_demand: number;
  unallocated_demand: number;
  expected_utilization_pct: number;
  estimated_waiting_time_min: number;
}

export interface OptimizationResult {
  before_avg_waiting_time_min: number;
  after_avg_waiting_time_min: number;
  improvement_pct: number;
  total_emissions_saved_kg: number;
  allocations: AllocationPlan[];
  explanations: string[];
  data_source: string;
  timestamp: string;
}

export interface ChaloStatus {
  provider: 'MOCK' | 'OFFICIAL_API';
  status: string;
  message: string;
  data_source: string;
  auth_configured: boolean;
  last_sync: string;
  vehicles_synced: number;
}

export interface HealthResponse {
  status: string;
  service: string;
  mode: string;
  version: string;
  persistence?: string;
}
