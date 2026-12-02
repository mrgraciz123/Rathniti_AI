"""
Day 7 — FastAPI Router for ML Passenger Demand Prediction (Inference-Only).
"""

from __future__ import annotations

from datetime import datetime
from functools import lru_cache
from typing import Any, Literal

import pandas as pd
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.ml.models.demand_predictor import (
    FeatureValidationError,
    ModelLoadError,
    ml_demand_predictor,
)
from backend.ml.preprocessing.prepare_features import FEATURE_COLUMNS
from backend.ml.training.train_demand import ML_DIR, TEST_CSV_V2

ml_router = APIRouter(prefix="/ml", tags=["ML Demand Prediction"])


@lru_cache(maxsize=1)
def _load_demo_replay_table() -> tuple[pd.DataFrame, dict[str, str]]:
    """Load historical simulated evaluation split & stop names in-memory (no paths exposed)."""
    df = pd.read_csv(TEST_CSV_V2)
    stops_path = ML_DIR / "data" / "gtfs_dev_fixture" / "stops.txt"
    stop_names: dict[str, str] = {}
    if stops_path.exists():
        stops_df = pd.read_csv(stops_path, dtype=str)
        stop_names = dict(zip(stops_df["stop_id"], stops_df["stop_name"]))
    return df, stop_names


class MLPredictDemandRequest(BaseModel):
    """Request schema for POST /ml/predict-demand (simulated features only)."""

    model_config = ConfigDict(extra="forbid")

    stop_id: str = Field(..., min_length=1, description="GTFS stop identifier")
    route_id: str = Field(..., min_length=1, description="GTFS route identifier")
    prediction_timestamp: str = Field(
        ..., min_length=1, description="ISO-8601 prediction origin timestamp"
    )
    features: dict[str, Any] = Field(
        ...,
        description="Exact 21-feature vector matching train_features_v2.csv schema",
    )

    @field_validator("stop_id", "route_id")
    @classmethod
    def _strip_non_empty(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Identifier must not be blank.")
        return stripped

    @field_validator("prediction_timestamp")
    @classmethod
    def _validate_iso_timestamp(cls, v: str) -> str:
        try:
            datetime.fromisoformat(v.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError(
                f"prediction_timestamp must be a valid ISO-8601 timestamp, got {v!r}"
            ) from exc
        return v


class MLPredictDemandResponse(BaseModel):
    """Response schema for POST /ml/predict-demand."""

    stop_id: str
    route_id: str
    prediction_timestamp: str
    prediction_15m: float = Field(..., ge=0.0)
    prediction_30m: float = Field(..., ge=0.0)
    prediction_60m: float = Field(..., ge=0.0)
    model_version: str
    target_interval_semantics: str
    source_provenance: Literal["SIMULATED"]


@ml_router.post("/predict-demand", response_model=MLPredictDemandResponse)
def predict_demand(payload: MLPredictDemandRequest) -> MLPredictDemandResponse:
    """Predict simulated passenger arrivals for t+15m, t+30m, and t+60m."""
    try:
        result = ml_demand_predictor.predict(payload.features)
    except ModelLoadError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except FeatureValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return MLPredictDemandResponse(
        stop_id=payload.stop_id,
        route_id=payload.route_id,
        prediction_timestamp=payload.prediction_timestamp,
        **result,
    )


class MLDemoForecastRequest(BaseModel):
    """User-friendly request for historical simulated replay forecasting (no 21-feature input)."""

    model_config = ConfigDict(extra="forbid")

    route_id: str = Field(..., min_length=1)
    stop_id: str = Field(..., min_length=1)
    timestamp: str = Field(..., min_length=1)


class MLDemoForecastResponse(BaseModel):
    """Response for historical simulated replay forecasting."""

    route_id: str
    stop_id: str
    stop_name: str
    prediction_timestamp: str
    observed_arrivals_at_t: int
    rolling_mean_1h: float
    prediction_15m: float = Field(..., ge=0.0)
    prediction_30m: float = Field(..., ge=0.0)
    prediction_60m: float = Field(..., ge=0.0)
    model_version: str
    target_interval_semantics: str
    source_provenance: Literal["SIMULATED"]
    replay_mode: Literal["HISTORICAL_SIMULATED_REPLAY"]


@ml_router.get("/demo-catalog")
def get_demo_catalog() -> dict[str, Any]:
    """Return available simulated routes, stops, and historical replay timestamps."""
    try:
        df, stop_names = _load_demo_replay_table()
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Historical simulated replay catalog is currently unavailable.",
        ) from exc

    routes_out: list[dict[str, Any]] = []
    for route_id, grp in df.groupby("route_id"):
        stops_out = [
            {
                "stop_id": str(sid),
                "stop_name": stop_names.get(str(sid), str(sid)),
            }
            for sid in sorted(grp["stop_id"].unique().tolist())
        ]
        routes_out.append({"route_id": str(route_id), "stops": stops_out})

    # Curated representative timestamps across all 7 simulated test days (morning, midday, evening)
    all_ts = sorted(df["timestamp"].unique().tolist())
    featured_ts = [
        ts for ts in all_ts if ts.endswith(("08:00:00", "13:00:00", "18:00:00"))
    ]
    return {
        "provenance": "SIMULATED",
        "replay_mode": "HISTORICAL_SIMULATED_REPLAY",
        "date_range": [str(df["service_date"].min()), str(df["service_date"].max())],
        "replay_notice": "Historical simulated replay (2026-09-24 to 2026-09-30). Not live passenger data.",
        "routes": routes_out,
        "timestamps": featured_ts if featured_ts else all_ts[:24],
    }


@ml_router.post("/demo-forecast", response_model=MLDemoForecastResponse)
def demo_forecast(payload: MLDemoForecastRequest) -> MLDemoForecastResponse:
    """Server-side feature lookup + v2 Random Forest prediction for simulated replay."""
    try:
        df, stop_names = _load_demo_replay_table()
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Historical simulated replay data is currently unavailable.",
        ) from exc

    match = df[
        (df["route_id"] == payload.route_id.strip())
        & (df["stop_id"] == payload.stop_id.strip())
        & (df["timestamp"] == payload.timestamp.strip())
    ]
    if match.empty:
        raise HTTPException(
            status_code=404,
            detail="No historical simulated observation found for the selected route, stop, and timestamp.",
        )

    row = match.iloc[0]
    features = {col: float(row[col]) for col in FEATURE_COLUMNS}
    try:
        result = ml_demand_predictor.predict(features)
    except ModelLoadError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except FeatureValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return MLDemoForecastResponse(
        route_id=payload.route_id.strip(),
        stop_id=payload.stop_id.strip(),
        stop_name=stop_names.get(payload.stop_id.strip(), payload.stop_id.strip()),
        prediction_timestamp=payload.timestamp.strip(),
        observed_arrivals_at_t=int(row["arrivals_t"]),
        rolling_mean_1h=round(float(row["rolling_mean_1h"]), 2),
        replay_mode="HISTORICAL_SIMULATED_REPLAY",
        **result,
    )
