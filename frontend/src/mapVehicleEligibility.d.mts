import type { Vehicle } from './types';

export type MapVehicleDisplayState = 'SIMULATED' | 'LIVE' | 'DELAYED' | 'STALE' | null;
export function mapVehicleDisplayState(
  vehicle: Vehicle,
  allowSimulation?: boolean,
): MapVehicleDisplayState;
export function escapeMapText(value: unknown): string;
