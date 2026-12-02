// Centralized API base configuration.
// Vite embeds VITE_API_BASE_URL at build time. Production builds never fall back to localhost.
const configuredApiBase = (import.meta.env.VITE_API_BASE_URL || '').trim().replace(/\/+$/, '');
export const API_BASE_URL =
  configuredApiBase || (import.meta.env.DEV ? 'http://127.0.0.1:8000' : '');

