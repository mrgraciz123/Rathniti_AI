import { useState, useEffect, useCallback } from 'react';
import './App.css';

interface HealthResponse {
  status: string;
  service: string;
  mode: string;
  version: string;
}

type ConnectionState = 'checking' | 'connected' | 'disconnected';

export default function App() {
  const [connectionState, setConnectionState] = useState<ConnectionState>('checking');
  const [healthData, setHealthData] = useState<HealthResponse | null>(null);
  const [lastChecked, setLastChecked] = useState<string>('Never');
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const checkHealth = useCallback(async () => {
    setConnectionState('checking');
    setErrorMessage(null);

    const backendUrl = 'http://localhost:8000/health';

    try {
      const response = await fetch(backendUrl);
      if (!response.ok) {
        throw new Error(`Server returned HTTP status ${response.status}`);
      }
      const data: HealthResponse = await response.json();
      setHealthData(data);
      setConnectionState('connected');
      setLastChecked(new Date().toLocaleTimeString());
    } catch (err: unknown) {
      setConnectionState('disconnected');
      setHealthData(null);
      setLastChecked(new Date().toLocaleTimeString());
      if (err instanceof Error) {
        setErrorMessage(err.message);
      } else {
        setErrorMessage('Failed to connect to backend server');
      }
    }
  }, []);

  useEffect(() => {
    checkHealth();
  }, [checkHealth]);

  return (
    <div className="app-container">
      {/* Top Application Header */}
      <header className="app-header">
        <div className="brand-section">
          <div className="brand-icon">R</div>
          <div>
            <h1 className="brand-title">Rathniti AI — Fleet Operations</h1>
            <p className="brand-subtitle">Local simulation-first fleet management prototype</p>
          </div>
        </div>
        <div className="header-meta">
          <span className="tag-badge">MILESTONE 1</span>
          <span className="clock-display">Local Dev: localhost</span>
        </div>
      </header>

      {/* Persistent Safety Notice */}
      <div className="simulation-banner" role="alert">
        <span className="banner-pill">SIMULATED DATA ONLY</span>
        <span className="banner-text">
          All vehicle locations, telemetry, schedules, and occupancy metrics are synthetic mock data for development.
          This software has zero live vehicle controls, zero emergency service integration, and zero paid APIs.
        </span>
      </div>

      {/* Main Dashboard Layout */}
      <main className="main-content">
        <div className="grid-two-column">
          {/* Card 1: Backend Connection Status */}
          <section className="card">
            <div className="card-header">
              <h2 className="card-title">
                Backend Health Status
              </h2>
              <div
                className={`status-pill ${
                  connectionState === 'connected'
                    ? 'status-online'
                    : connectionState === 'disconnected'
                    ? 'status-offline'
                    : 'status-checking'
                }`}
              >
                <span className="status-indicator-dot" />
                {connectionState === 'connected' && 'Online'}
                {connectionState === 'disconnected' && 'Offline'}
                {connectionState === 'checking' && 'Checking...'}
              </div>
            </div>

            <div className="kv-list">
              <div className="kv-item">
                <span className="kv-label">Endpoint</span>
                <span className="kv-value">http://localhost:8000/health</span>
              </div>
              <div className="kv-item">
                <span className="kv-label">Service</span>
                <span className="kv-value">{healthData?.service || 'rathniti-ai-api'}</span>
              </div>
              <div className="kv-item">
                <span className="kv-label">Data Mode</span>
                <span className="kv-value">{healthData?.mode || 'SIMULATED'}</span>
              </div>
              <div className="kv-item">
                <span className="kv-label">Version</span>
                <span className="kv-value">{healthData?.version || '0.1.0'}</span>
              </div>
              <div className="kv-item">
                <span className="kv-label">Last Ping</span>
                <span className="kv-value">{lastChecked}</span>
              </div>
            </div>

            {errorMessage && (
              <div style={{ color: '#fb7185', fontSize: '0.85rem', lineHeight: '1.4' }}>
                <strong>Troubleshooting:</strong> {errorMessage}. Make sure the FastAPI backend is running via{' '}
                <code>.venv\Scripts\uvicorn backend.main:app --reload</code> in PowerShell.
              </div>
            )}

            <button
              type="button"
              className="btn-primary"
              onClick={checkHealth}
              disabled={connectionState === 'checking'}
            >
              {connectionState === 'checking' ? 'Pinging API...' : 'Recheck Backend Connection'}
            </button>
          </section>

          {/* Card 2: Architecture & Constraints Overview */}
          <section className="card">
            <div className="card-header">
              <h2 className="card-title">Prototype Architecture</h2>
              <span className="tag-badge">ZERO BUDGET ₹0</span>
            </div>

            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', lineHeight: '1.5' }}>
              Rathniti AI is engineered to run 100% locally on your computer with free tools.
              Every decision strictly adheres to the project rules.
            </p>

            <ul className="roadmap-list">
              <li className="roadmap-item active">
                <span className="roadmap-step-badge">M-1</span>
                <div>
                  <strong>Skeleton & Health Check</strong>
                  <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem', marginTop: '0.2rem' }}>
                    FastAPI server + React/TypeScript shell connected over local CORS.
                  </p>
                </div>
              </li>
              <li className="roadmap-item">
                <span className="roadmap-step-badge">M-2</span>
                <div>
                  <strong>Simulated Fleet (Next)</strong>
                  <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem', marginTop: '0.2rem' }}>
                    Five mock vehicles with route labels, coordinates, and data validation.
                  </p>
                </div>
              </li>
              <li className="roadmap-item">
                <span className="roadmap-step-badge">M-3</span>
                <div>
                  <strong>Leaflet Map & Telemetry</strong>
                  <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem', marginTop: '0.2rem' }}>
                    Free OpenStreetMap tiles and animated simulated vehicle markers.
                  </p>
                </div>
              </li>
            </ul>
          </section>
        </div>
      </main>

      {/* Footer */}
      <footer className="app-footer">
        Rathniti AI — Fleet Visibility and Decision Support Prototype &bull; Local-First &bull; Advisory Only
      </footer>
    </div>
  );
}
