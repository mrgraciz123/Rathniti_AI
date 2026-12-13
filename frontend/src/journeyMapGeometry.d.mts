import type { MultimodalJourneyLeg } from './types';

export interface JourneyLegDisplay {
  mode: 'BUS' | 'METRO' | 'WALK';
  coords: [number, number][];
  color: string;
  weight: number;
  dashArray: string | null;
  opacity: number;
  isApproximate: boolean;
  tooltip: string;
}

export function buildJourneyLegDisplay(
  leg: MultimodalJourneyLeg | null | undefined
): JourneyLegDisplay | null;
