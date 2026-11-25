"""Open-Meteo public model weather adapter, gated to acknowledged dev use."""

from datetime import datetime, timedelta, timezone
import os
from time import monotonic

import httpx

from backend.provenance import classify_freshness
from backend.runtime_config import get_runtime_environment

PROVIDER_NAME = "Open-Meteo"
SOURCE_URL = "https://api.open-meteo.com/v1/forecast"
ATTRIBUTION = "Weather data by Open-Meteo.com"
CACHE_SECONDS = 600


class WeatherUnavailableError(RuntimeError):
    pass


class OpenMeteoAdapter:
    """Fetch current model conditions and forecasts; never describe them as observations."""

    def __init__(self):
        self._cache: dict | None = None
        self._cache_until = 0.0

    @staticmethod
    def _enabled() -> bool:
        return (
            get_runtime_environment() == "development"
            and os.getenv("RATHNITI_OPEN_METEO_NONCOMMERCIAL_ENABLED", "").lower() == "true"
        )

    def get_lucknow(self) -> dict:
        if not self._enabled():
            raise WeatherUnavailableError(
                "Open-Meteo is disabled. Enable it only for non-commercial development use."
            )
        if self._cache is not None and monotonic() < self._cache_until:
            return self._with_freshness(self._cache)

        params = {
            "latitude": 26.8467,
            "longitude": 80.9462,
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "timezone": "Asia/Kolkata",
            "forecast_days": 3,
        }
        received_at = datetime.now(timezone.utc).isoformat()
        try:
            response = httpx.get(SOURCE_URL, params=params, timeout=10.0)
            response.raise_for_status()
            payload = response.json()
            current = payload["current"]
            daily = payload["daily"]
            timezone_name = payload["timezone"]
            utc_offset_seconds = int(payload["utc_offset_seconds"])
            current_fields = (
                "temperature_2m", "relative_humidity_2m", "apparent_temperature",
                "precipitation", "weather_code", "wind_speed_10m", "time",
            )
            daily_fields = (
                "time", "temperature_2m_max", "temperature_2m_min",
                "precipitation_probability_max",
            )
            if any(current.get(key) is None for key in current_fields):
                raise ValueError("Open-Meteo current model response is incomplete.")
            lengths = {len(daily[key]) for key in daily_fields}
            if len(lengths) != 1 or not lengths or 0 in lengths:
                raise ValueError("Open-Meteo forecast response is incomplete.")
            if any(value is None for key in daily_fields for value in daily[key]):
                raise ValueError("Open-Meteo forecast response contains missing values.")
            source_time = datetime.fromisoformat(current["time"])
            if source_time.tzinfo is None:
                source_time = source_time.replace(tzinfo=timezone(timedelta(seconds=utc_offset_seconds)))
            normalized_recorded_at = source_time.astimezone(timezone.utc).isoformat()
            forecast_rows = []
            count = len(daily["time"])
            for index in range(count):
                forecast_rows.append({
                    "date": daily["time"][index],
                    "temperature_max_c": daily["temperature_2m_max"][index],
                    "temperature_min_c": daily["temperature_2m_min"][index],
                    "precipitation_probability_max_pct": daily["precipitation_probability_max"][index],
                })
            data = {
                "availability": "UNKNOWN",
                "freshness": "UNKNOWN",
                "source": PROVIDER_NAME,
                "source_url": SOURCE_URL,
                "attribution": ATTRIBUTION,
                "data_kind": "CURRENT_MODEL_AND_FORECAST",
                "current_model": {
                    "temperature_c": current["temperature_2m"],
                    "relative_humidity_pct": current["relative_humidity_2m"],
                    "apparent_temperature_c": current["apparent_temperature"],
                    "precipitation_mm": current["precipitation"],
                    "weather_code": current["weather_code"],
                    "wind_speed_kmh": current["wind_speed_10m"],
                    "provider_timestamp": current["time"],
                    "timezone": timezone_name,
                },
                "forecast": forecast_rows,
                "recorded_at": normalized_recorded_at,
                "received_at": received_at,
                "verification_status": "SOURCE_RESPONSE_VALIDATED",
                "data_quality_status": "VALID",
            }
        except (httpx.HTTPError, ValueError, KeyError, TypeError, OverflowError) as exc:
            raise WeatherUnavailableError("Open-Meteo response unavailable or invalid.") from exc

        self._cache = data
        self._cache_until = monotonic() + CACHE_SECONDS
        return self._with_freshness(data)

    @staticmethod
    def _with_freshness(data: dict) -> dict:
        result = dict(data)
        state = classify_freshness(
            result["recorded_at"],
            provider_name=PROVIDER_NAME,
            data_type="weather_model",
            connected=True,
            verified=True,
            provider_known=True,
        ).value
        result["availability"] = state
        result["freshness"] = state
        return result


open_meteo_adapter = OpenMeteoAdapter()
