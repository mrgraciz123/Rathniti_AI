"""Weather fixtures are test-local and never configured as providers."""

from datetime import datetime, timedelta, timezone

import pytest
import httpx

from backend.weather_service import OpenMeteoAdapter, WeatherUnavailableError


class FakeResponse:
    def raise_for_status(self):
        return None

    def json(self):
        india_offset = timezone(timedelta(seconds=19800))
        now = datetime.now(india_offset).replace(second=0, microsecond=0).isoformat(timespec="minutes")
        return {
            "timezone": "Asia/Kolkata",
            "utc_offset_seconds": 19800,
            "current": {
                "time": now,
                "temperature_2m": 24.0,
                "relative_humidity_2m": 55,
                "apparent_temperature": 24.5,
                "precipitation": 0,
                "weather_code": 1,
                "wind_speed_10m": 8.0,
            },
            "daily": {
                "time": ["2026-11-23"],
                "temperature_2m_max": [28.0],
                "temperature_2m_min": [17.0],
                "precipitation_probability_max": [0],
            },
        }


def test_weather_requires_noncommercial_development_acknowledgement(monkeypatch):
    monkeypatch.setenv("RATHNITI_ENV", "development")
    monkeypatch.delenv("RATHNITI_OPEN_METEO_NONCOMMERCIAL_ENABLED", raising=False)
    with pytest.raises(WeatherUnavailableError):
        OpenMeteoAdapter().get_lucknow()


def test_weather_adapter_labels_model_timestamp_and_forecast(monkeypatch):
    import backend.weather_service as service

    monkeypatch.setenv("RATHNITI_ENV", "development")
    monkeypatch.setenv("RATHNITI_OPEN_METEO_NONCOMMERCIAL_ENABLED", "true")
    monkeypatch.setattr(service.httpx, "get", lambda *args, **kwargs: FakeResponse())
    data = OpenMeteoAdapter().get_lucknow()
    assert data["data_kind"] == "CURRENT_MODEL_AND_FORECAST"
    assert data["current_model"]["provider_timestamp"]
    assert data["recorded_at"].endswith("+00:00")
    assert data["received_at"]
    assert data["forecast"][0]["temperature_max_c"] == 28.0
    assert data["source"] == "Open-Meteo"


def test_weather_is_not_enabled_in_production(monkeypatch):
    monkeypatch.setenv("RATHNITI_ENV", "production")
    monkeypatch.setenv("RATHNITI_OPEN_METEO_NONCOMMERCIAL_ENABLED", "true")
    with pytest.raises(WeatherUnavailableError):
        OpenMeteoAdapter().get_lucknow()


def test_weather_provider_outage_is_unavailable_without_cached_fallback(monkeypatch):
    import backend.weather_service as service

    monkeypatch.setenv("RATHNITI_ENV", "development")
    monkeypatch.setenv("RATHNITI_OPEN_METEO_NONCOMMERCIAL_ENABLED", "true")
    def disconnected(*args, **kwargs):
        raise httpx.ConnectError("offline")
    monkeypatch.setattr(service.httpx, "get", disconnected)
    with pytest.raises(WeatherUnavailableError):
        OpenMeteoAdapter().get_lucknow()
