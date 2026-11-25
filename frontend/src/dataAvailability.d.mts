export type DataAvailability = 'LIVE' | 'DELAYED' | 'STALE' | 'UNAVAILABLE' | 'UNKNOWN';
export function availabilityMessage(status: DataAvailability): string;
