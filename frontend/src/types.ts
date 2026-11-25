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
  source_type?: 'OFFICIAL_STATIC' | 'AUTHORIZED_LIVE' | 'MANUAL_VERIFIED' | 'SIMULATED';
  source_name?: string;
  fetched_at?: string;
  observed_at?: string;
  data_quality?: 'HIGH' | 'MEDIUM' | 'LOW' | 'DEGRADED';
  is_simulated?: boolean;
  provenance?: ProvenanceMetadata | null;
}

export interface ProvenanceMetadata {
  source_id: string | null;
  source_type: string | null;
  provider_name: string | null;
  recorded_at: string | null;
  received_at: string | null;
  processed_at: string | null;
  verification_status: 'VERIFIED' | 'UNVERIFIED' | 'REJECTED' | 'UNKNOWN';
  data_quality_status: 'VALID' | 'DEGRADED' | 'INVALID' | 'UNKNOWN';
  geographic_coverage: string | null;
  record_identifier: string | null;
  freshness: 'LIVE' | 'DELAYED' | 'STALE' | 'UNAVAILABLE' | 'UNKNOWN';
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
  source_type?: string;
  source_name?: string;
  is_simulated?: boolean;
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
  source_type?: string;
  source_name?: string;
  is_simulated?: boolean;
  depot?: string;
  frequency_min?: number;
  operating_hours?: string;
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
  mode: 'development' | 'testing' | 'production';
  data_availability: 'LIVE' | 'DELAYED' | 'STALE' | 'UNAVAILABLE' | 'UNKNOWN';
  provider_connected: boolean;
  version: string;
  persistence?: string;
}

// ================= PASSENGER TYPES =================

export interface NearbyStop {
  stop_id: string;
  name: string;
  route_id: string;
  distance_m: number;
  walking_time_min: number;
  latitude: number;
  longitude: number;
}

export interface NearbyBus {
  vehicle_id: string;
  route_id: string;
  route_name: string;
  status: string;
  speed_kmph: number;
  distance_m: number;
  eta_min: number;
  occupancy: 'LOW' | 'MODERATE' | 'HIGH';
}

export interface NearbyResponse {
  user_lat: number;
  user_lon: number;
  nearby_stops: NearbyStop[];
  nearby_buses: NearbyBus[];
  data_source: string;
}

export interface JourneyLeg {
  route_id: string;
  route_name: string;
  from_stop: string;
  to_stop: string;
  stops_count: number;
  duration_min: number;
  color: string;
}

export interface JourneyOption {
  journey_id: string;
  origin: string;
  destination: string;
  total_duration_min: number;
  transfers: number;
  legs: JourneyLeg[];
  walking_distance_m: number;
  fare_inr: number;
  crowd_level: 'LOW' | 'MODERATE' | 'HIGH';
  badge?: string | null;
}

export interface JourneyPlanResponse {
  origin: string;
  destination: string;
  options: JourneyOption[];
  data_source: string;
  availability: 'LIVE' | 'DELAYED' | 'STALE' | 'UNAVAILABLE' | 'UNKNOWN';
  freshness: 'LIVE' | 'DELAYED' | 'STALE' | 'UNAVAILABLE' | 'UNKNOWN';
  source_name: string | null;
  last_updated: string | null;
  message: string | null;
}

export interface UpcomingStopETA {
  stop_id: string;
  name: string;
  sequence: number;
  eta_min: number;
}

export interface BusDetailResponse {
  vehicle_id: string;
  route_id: string;
  route_name: string;
  status: string;
  speed_kmph: number;
  latitude: number;
  longitude: number;
  capacity: number;
  current_occupancy: number;
  available_seats: number;
  crowd_level: 'LOW' | 'MODERATE' | 'HIGH';
  next_stop: string;
  next_stop_eta_min: number;
  upcoming_stops: UpcomingStopETA[];
  alternative_recommendation?: string | null;
  data_source: string;
}

export interface OccupancyInfo {
  vehicle_id: string;
  route_id: string;
  capacity: number;
  occupied_seats: number;
  available_seats: number;
  occupancy_pct: number;
  crowd_level: 'LOW' | 'MODERATE' | 'HIGH';
  alternative_bus_id?: string | null;
}

export interface OccupancyResponse {
  vehicles: OccupancyInfo[];
  data_source: string;
}

export interface ServiceAlert {
  alert_id: string;
  title: string;
  description: string;
  severity: 'INFO' | 'WARNING' | 'SUCCESS';
  corridor: string;
  timestamp: string;
}

export interface AlertsResponse {
  alerts: ServiceAlert[];
  data_source: string;
}

export interface UserSavedData {
  savedRoutes: string[];
  recentSearches: string[];
  preferredNotifyMin: number;
  preferDirectOnly: boolean;
}

// ================= REAL-WORLD DATA & PROVENANCE TYPES =================

export interface TimetableEntry {
  departure_time: string;
  trip_id: string;
  origin: string;
  destination: string;
  depot: string;
  frequency_min: number;
  is_peak: boolean;
}

export interface RouteTimetableResponse {
  route_id: string;
  route_name: string;
  origin: string;
  destination: string;
  depot: string;
  frequency_min: number;
  operating_hours: string;
  total_daily_trips: number;
  source_type: string;
  source_name: string;
  is_simulated: boolean;
  departures: TimetableEntry[];
}

export interface ETAResponse {
  route_id: string;
  stop_id: string;
  stop_name: string;
  vehicle_id?: string | null;
  eta_minutes?: number | null;
  confidence_score: number;
  calculation_basis: 'LIVE_GPS_CORRIDOR_SPEED' | 'OFFICIAL_TIMETABLE_FALLBACK' | 'NO_ACTIVE_SCHEDULE';
  telemetry_age_seconds?: number | null;
  is_live: boolean;
  status_message: string;
  source_type: string;
  source_name: string;
  is_simulated: boolean;
  timestamp: string;
}

export interface ProvenanceAuditRecord {
  entity_type: string;
  total_records: number;
  simulated_count: number;
  official_static_count: number;
  authorized_live_count: number;
  manual_verified_count: number;
  compliance_status: string;
}

export interface ProvenanceAuditResponse {
  timestamp: string;
  entities: ProvenanceAuditRecord[];
  all_simulated_labeled: boolean;
}
