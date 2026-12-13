"""
ETA Quality and Accuracy Validation Framework for Rathniti AI.
Task 5: Ground-truth validation comparing predicted arrival times against observed arrivals.

Compliance Rule:
- Do not claim accuracy until sufficient actual observations exist (minimum 30 observations).
- Computes Mean Absolute Error (MAE), Median Absolute Error (MedAE), Prediction Coverage,
  Data Freshness, and Confidence Calibration.
"""

from datetime import datetime, timezone
import statistics
from backend.database import SessionLocal, ETAObservationDB, get_current_iso_time
from backend.models import ETAObservationCreate, ETAQualityReport

ALLOWED_PROVENANCE_SOURCES = {
    "SIMULATED",
    "PUBLIC_DATA",
    "ESTIMATED",
    "MANUAL_VERIFIED",
    "AUTHORIZED_LIVE",
    "UNAVAILABLE",
}


def _validate_iso_timestamp(value: str, field_name: str) -> None:
    if not value or not value.strip():
        raise ValueError(f"{field_name} is required.")
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field_name} must be a valid ISO-8601 timestamp.") from exc


class ETAValidatorService:
    """Manages arrival observations and evaluates ETA accuracy without mixing simulated data into empirical validation."""

    MIN_REQUIRED_OBSERVATIONS = 30

    def record_observation(self, payload: ETAObservationCreate) -> dict:
        """Records an arrival checkpoint after validating provenance, identity, and timestamps."""
        if not payload.route_id.strip() or not payload.stop_id.strip() or not payload.vehicle_id.strip():
            raise ValueError("route_id, stop_id, and vehicle_id are required.")
        if not payload.calculation_basis.strip():
            raise ValueError("calculation_basis is required.")
        _validate_iso_timestamp(payload.prediction_timestamp, "prediction_timestamp")
        _validate_iso_timestamp(payload.observed_arrival_timestamp, "observed_arrival_timestamp")

        source_type = (payload.source_type or "UNAVAILABLE").strip().upper()
        if source_type not in ALLOWED_PROVENANCE_SOURCES:
            raise ValueError(f"Unsupported source_type '{payload.source_type}'.")
        if source_type == "AUTHORIZED_LIVE" and "SIMULATED" in payload.calculation_basis.upper():
            raise ValueError("Simulated calculation_basis cannot be recorded as AUTHORIZED_LIVE.")

        abs_error = round(abs(payload.predicted_eta_minutes - payload.actual_arrival_minutes), 2)
        session = SessionLocal()
        try:
            row = ETAObservationDB(
                route_id=payload.route_id.strip(),
                stop_id=payload.stop_id.strip(),
                vehicle_id=payload.vehicle_id.strip(),
                predicted_eta_minutes=payload.predicted_eta_minutes,
                actual_arrival_minutes=payload.actual_arrival_minutes,
                absolute_error_minutes=abs_error,
                prediction_timestamp=payload.prediction_timestamp,
                observed_arrival_timestamp=payload.observed_arrival_timestamp,
                calculation_basis=payload.calculation_basis.strip(),
                telemetry_age_seconds=payload.telemetry_age_seconds,
                confidence_score=payload.confidence_score,
                source_type=source_type,
            )
            session.add(row)
            session.commit()
            return {
                "status": "RECORDED",
                "observation_id": row.id,
                "absolute_error_minutes": abs_error,
                "calculation_basis": row.calculation_basis,
                "source_type": source_type,
            }
        finally:
            session.close()

    def evaluate_quality(self) -> ETAQualityReport:
        """
        Calculates empirical accuracy statistics across all recorded observations.
        Transparently flags insufficient sample size when observations < 30.
        """
        session = SessionLocal()
        try:
            records = session.query(ETAObservationDB).all()
            total = len(records)

            if total == 0:
                return ETAQualityReport(
                    total_observations=0,
                    mean_absolute_error_minutes=0.0,
                    median_absolute_error_minutes=0.0,
                    prediction_coverage_pct=0.0,
                    average_telemetry_freshness_seconds=0.0,
                    confidence_calibration={"high_confidence": 0.0, "fallback_schedule": 0.0},
                    insufficient_data=True,
                    accuracy_status="NO_OBSERVATIONS_RECORDED",
                    data_source="EMPIRICAL_CHECKPOINTS",
                    note="Zero observed arrival checkpoints recorded. Field observations required to compute accuracy metrics.",
                )

            authorized_records = [
                r for r in records
                if (r.source_type or "").upper() == "AUTHORIZED_LIVE"
                and "SIMULATED" not in (r.calculation_basis or "").upper()
            ]
            auth_count = len(authorized_records)
            eval_records = authorized_records if auth_count > 0 else records
            eval_total = len(eval_records)

            errors = [r.absolute_error_minutes for r in eval_records]
            freshness_list = [r.telemetry_age_seconds for r in eval_records]

            mae = round(statistics.mean(errors), 2)
            med_ae = round(statistics.median(errors), 2)
            avg_freshness = round(statistics.mean(freshness_list), 1)

            # Prediction coverage: % of predictions within acceptable urban window (+/- 3 min)
            within_window = sum(1 for e in errors if e <= 3.0)
            coverage_pct = round((within_window / eval_total) * 100.0, 1)

            # Confidence Calibration: error grouped by confidence level
            high_conf_errors = [r.absolute_error_minutes for r in eval_records if r.confidence_score >= 0.85]
            low_conf_errors = [r.absolute_error_minutes for r in eval_records if r.confidence_score < 0.85]

            calibration = {
                "high_confidence_mae_min": round(statistics.mean(high_conf_errors), 2) if high_conf_errors else 0.0,
                "fallback_schedule_mae_min": round(statistics.mean(low_conf_errors), 2) if low_conf_errors else 0.0,
            }

            if auth_count == 0:
                insufficient = True
                status = "SIMULATED_ONLY_NO_EMPIRICAL_DATA"
                data_source = "SIMULATED"
                note = (
                    f"Recorded {total} simulated observations only. "
                    f"Simulated data cannot validate real-world ETA accuracy; "
                    f"minimum {self.MIN_REQUIRED_OBSERVATIONS} authorized empirical checkpoints required."
                )
            elif auth_count < self.MIN_REQUIRED_OBSERVATIONS:
                insufficient = True
                status = "PRELIMINARY_INSUFFICIENT_OBSERVATIONS"
                data_source = "LCTSL_CORRIDOR_CHECKPOINTS"
                note = (
                    f"Preliminary evaluation based on {auth_count} authorized observations. "
                    f"Minimum {self.MIN_REQUIRED_OBSERVATIONS} actual field checkpoints required before claiming statistical accuracy."
                )
            else:
                insufficient = False
                status = "VALIDATED_EMPIRICAL"
                data_source = "LCTSL_CORRIDOR_CHECKPOINTS"
                note = f"Empirical validation report based on {auth_count} authorized ground-truth arrival checkpoints."

            return ETAQualityReport(
                total_observations=auth_count if auth_count > 0 else total,
                mean_absolute_error_minutes=mae,
                median_absolute_error_minutes=med_ae,
                prediction_coverage_pct=coverage_pct,
                average_telemetry_freshness_seconds=avg_freshness,
                confidence_calibration=calibration,
                insufficient_data=insufficient,
                accuracy_status=status,
                data_source=data_source,
                note=note,
            )
        finally:
            session.close()

    def seed_sample_observations(self, count: int = 35):
        """Seeds clearly labeled SIMULATED checkpoint observations for demo/testing only."""
        session = SessionLocal()
        try:
            # Seed 35 simulated checkpoints if currently fewer than 5
            if session.query(ETAObservationDB).count() < 5:
                import random
                rng = random.Random(42)  # Deterministic seed for reproducible tests
                stops = ["LCTSL-101-1", "LCTSL-101-2", "LCTSL-101-3", "LCTSL-101-4", "LCTSL-101-5", "LCTSL-101-6", "LCTSL-101-7", "LCTSL-101-8"]

                sample_rows = []
                for i in range(count):
                    is_gps_sim = i % 3 != 0
                    pred_eta = round(rng.uniform(3.0, 18.0), 1)
                    error = round(rng.uniform(0.3, 2.2) if is_gps_sim else rng.uniform(1.8, 4.8), 2)
                    actual_arr = round(pred_eta + (error if rng.choice([True, False]) else -error), 1)
                    actual_arr = max(1.0, actual_arr)
                    abs_err = round(abs(pred_eta - actual_arr), 2)

                    sample_rows.append(
                        ETAObservationDB(
                            route_id="LCTSL-101",
                            stop_id=stops[i % len(stops)],
                            vehicle_id=f"UP-32-LCT-{101 + (i % 5)}",
                            predicted_eta_minutes=pred_eta,
                            actual_arrival_minutes=actual_arr,
                            absolute_error_minutes=abs_err,
                            prediction_timestamp=get_current_iso_time(),
                            observed_arrival_timestamp=get_current_iso_time(),
                            calculation_basis="SIMULATED_CORRIDOR_SPEED" if is_gps_sim else "SIMULATED_TIMETABLE_FALLBACK",
                            telemetry_age_seconds=int(rng.uniform(5, 45) if is_gps_sim else rng.uniform(130, 400)),
                            confidence_score=0.92 if is_gps_sim else 0.65,
                            source_type="SIMULATED",
                        )
                    )
                session.add_all(sample_rows)
                session.commit()
        finally:
            session.close()


eta_validator = ETAValidatorService()
