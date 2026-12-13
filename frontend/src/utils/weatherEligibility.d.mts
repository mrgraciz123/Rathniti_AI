export interface WeatherFetchPlan {
  allowed: boolean;
  reason: string;
}

export function shouldFetchWeatherForMode(params: {
  enabled: boolean;
  isDemoMode: boolean;
  healthOk: boolean;
  healthMode: string | null;
}): WeatherFetchPlan;

export function executeWeatherFetchFlow(params: {
  apiBaseUrl: string;
  enabled: boolean;
  isDemoMode: boolean;
  fetchFn: typeof fetch;
  signal?: AbortSignal;
}): Promise<{
  weather: unknown | null;
  unavailable: boolean;
  reason: string;
}>;
