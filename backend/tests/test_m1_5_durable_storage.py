"""Durability and fault-injection coverage; all provider records are test-only."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import sqlite3
import threading
import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker
from fastapi.testclient import TestClient

from backend.database import (
    Base, ChaloVehicleMappingDB, GPSProviderEventDB, StopDB, VehicleDB,
    VehicleLocationHistoryDB,
)
from backend.gps_service import GPSService, DuplicateProviderEventError, StorageUnavailableError
from backend.models import GPSLocationPayload
from backend.provider_registry import ProviderState, provider_registry
from backend.main import app, gps_service
from backend.storage_maintenance import (
    backup_sqlite_database, restore_sqlite_backup, sqlite_integrity_check,
)


def make_storage(tmp_path, *, session_class=Session):
    path = tmp_path / f"gps-{uuid.uuid4().hex}.sqlite"
    engine = create_engine(f"sqlite:///{path}", connect_args={"check_same_thread": False, "timeout": 20})
    tables = [VehicleDB.__table__, StopDB.__table__, VehicleLocationHistoryDB.__table__,
              GPSProviderEventDB.__table__, ChaloVehicleMappingDB.__table__]
    Base.metadata.create_all(engine, tables=tables)
    factory = sessionmaker(bind=engine, class_=session_class, expire_on_commit=False)
    with factory.begin() as session:
        session.add(ChaloVehicleMappingDB(
            external_vehicle_id="FIXTURE-EXT-1", internal_vehicle_id="FIXTURE-BUS-1",
            assigned_route_id="TEST-ROUTE", data_classification="DEMONSTRATION_DATA",
        ))
        session.add(VehicleDB(
            vehicle_id="FIXTURE-BUS-1", route_id="TEST-ROUTE", status="STOPPED",
            latitude=26.84, longitude=80.94, speed_kmph=0, capacity=40,
            data_source="SIMULATED", source_type="SIMULATED", source_name="TEST_ONLY",
            fetched_at=datetime.now(timezone.utc).isoformat(), observed_at="2000-01-01T00:00:00+00:00",
            data_quality="UNKNOWN", is_simulated=True,
        ))
    return path, engine, factory


def make_payload(event_id="fixture-event-1", *, recorded_at=None, provider_id="fixture-provider"):
    return GPSLocationPayload(
        vehicle_id="FIXTURE-EXT-1", route_id="TEST-ROUTE", latitude=26.851,
        longitude=80.951, speed_kmph=12, timestamp=recorded_at or datetime.now(timezone.utc).isoformat(),
        source_type="AUTHORIZED_LIVE", source_name="test-only", source_id=provider_id,
        record_identifier=event_id, accuracy_meters=4.25,
    )


def test_gps_persists_full_provenance_across_service_restart_and_dedupes(tmp_path):
    _, engine, factory = make_storage(tmp_path)
    source_timestamp = (datetime.now(timezone.utc) - timedelta(seconds=10)).astimezone(
        timezone(timedelta(hours=5, minutes=30))).isoformat(timespec="microseconds")
    first = GPSService(factory)
    result = first.ingest_telemetry(make_payload(recorded_at=source_timestamp), provider_verified=True,
                                    provider_name="Test fixture provider")
    restarted_service = GPSService(factory)
    history = restarted_service.get_vehicle_history("FIXTURE-BUS-1")
    record = next(item for item in history if item["record_identifier"] == "fixture-event-1")
    assert result.status == "ACCEPTED"
    assert record["recorded_at"] == source_timestamp
    assert record["source_id"] == "fixture-provider"
    assert record["accuracy_meters"] == 4.25
    assert record["received_at"] and record["processed_at"]
    assert record["verification_status"] == "VERIFIED"
    assert record["freshness"] in {"LIVE", "DELAYED", "STALE"}
    assert record["data_quality_status"] == "VALID"
    with pytest.raises(DuplicateProviderEventError):
        restarted_service.ingest_telemetry(make_payload(recorded_at=source_timestamp), provider_verified=True,
                                           provider_name="Test fixture provider")
    assert len([row for row in restarted_service.get_vehicle_history("FIXTURE-BUS-1")
                if row.get("record_identifier") == "fixture-event-1"]) == 1
    engine.dispose()


def test_same_event_id_is_provider_scoped(tmp_path):
    _, engine, factory = make_storage(tmp_path)
    service = GPSService(factory)
    service.ingest_telemetry(make_payload("shared-event", provider_id="provider-a"), provider_verified=True)
    service.ingest_telemetry(make_payload("shared-event", provider_id="provider-b"), provider_verified=True)
    assert factory().query(GPSProviderEventDB).count() == 2
    engine.dispose()


def test_out_of_order_record_is_appended_without_regressing_current_position(tmp_path):
    _, engine, factory = make_storage(tmp_path)
    service = GPSService(factory)
    newest = (datetime.now(timezone.utc) - timedelta(seconds=20)).isoformat()
    older = (datetime.now(timezone.utc) - timedelta(minutes=8)).isoformat()
    service.ingest_telemetry(make_payload("newer", recorded_at=newest), provider_verified=True)
    before = factory().query(VehicleDB).filter_by(vehicle_id="FIXTURE-BUS-1").one()
    latest_latitude = before.latitude
    result = service.ingest_telemetry(make_payload("older", recorded_at=older), provider_verified=True)
    after = factory().query(VehicleDB).filter_by(vehicle_id="FIXTURE-BUS-1").one()
    assert result.status == "OUT_OF_ORDER_RECORDED"
    assert after.latitude == latest_latitude
    assert factory().query(GPSProviderEventDB).count() == 2
    engine.dispose()


def test_failed_database_commit_rolls_back_history_and_active_vehicle(tmp_path):
    class FailingCommitSession(Session):
        def commit(self):
            raise OperationalError("commit", None, RuntimeError("injected test failure"))

    _, engine, factory = make_storage(tmp_path, session_class=FailingCommitSession)
    with pytest.raises(StorageUnavailableError):
        GPSService(factory).ingest_telemetry(make_payload(), provider_verified=True)
    good_session = sessionmaker(bind=engine)()
    assert good_session.query(GPSProviderEventDB).count() == 0
    current = good_session.query(VehicleDB).filter_by(vehicle_id="FIXTURE-BUS-1").one()
    assert current.latitude == 26.84
    good_session.close()
    engine.dispose()


def test_database_connection_failure_is_fail_closed():
    def unavailable_factory():
        raise OperationalError("connect", None, RuntimeError("injected connection failure"))
    with pytest.raises(StorageUnavailableError):
        GPSService(unavailable_factory).ingest_telemetry(make_payload(), provider_verified=True)


def test_backup_integrity_and_restore_are_verified_without_overwrite(tmp_path):
    original, engine, factory = make_storage(tmp_path)
    GPSService(factory).ingest_telemetry(make_payload("backup-event"), provider_verified=True,
                                         provider_name="Test fixture provider")
    backup = backup_sqlite_database(original, tmp_path / "backups" / "snapshot.sqlite")
    assert sqlite_integrity_check(backup) == "ok"
    restored = restore_sqlite_backup(backup, tmp_path / "restored.sqlite")
    with sqlite3.connect(restored) as connection:
        assert connection.execute("SELECT provider_event_id FROM gps_provider_events").fetchone()[0] == "backup-event"
    with pytest.raises(FileExistsError):
        backup_sqlite_database(original, backup)
    engine.dispose()


def test_concurrent_same_event_submission_accepts_exactly_once():
    event_id = f"parallel-{uuid.uuid4().hex}"
    barrier = threading.Barrier(2)
    payload = {
        "vehicle_id": "UP-32-LCT-101", "route_id": "LCTSL-101",
        "latitude": 26.851, "longitude": 80.951, "speed_kmph": 11,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source_id": "test-provider-gps", "record_identifier": event_id,
    }

    def submit():
        barrier.wait()
        with TestClient(app) as client:
            return client.post("/api/gps/telemetry", json=payload,
                headers={"X-Provider-API-Key": "test-only-gps-api-key"})

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: submit(), range(2)))
    assert sorted(response.status_code for response in responses) == [200, 409]


def test_arbitrary_certificate_headers_cannot_assert_mtls_identity():
    payload = {
        "vehicle_id": "UP-32-LCT-101", "route_id": "LCTSL-101",
        "latitude": 26.851, "longitude": 80.951, "speed_kmph": 11,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source_id": "test-mtls-provider", "record_identifier": f"mtls-spoof-{uuid.uuid4().hex}",
    }
    with TestClient(app) as client:
        response = client.post("/api/gps/telemetry", json=payload, headers={
            "X-Client-Cert": "forged-certificate", "X-SSL-Client-Verify": "SUCCESS",
        })
    assert response.status_code == 401


def test_revocation_waits_for_inflight_transaction_then_blocks_next_ingestion(monkeypatch):
    from backend import main as main_module

    provider_id = "test-provider-gps"
    event_id = f"revoke-race-{uuid.uuid4().hex}"
    payload = {
        "vehicle_id": "UP-32-LCT-101", "route_id": "LCTSL-101",
        "latitude": 26.851, "longitude": 80.951, "speed_kmph": 11,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source_id": provider_id, "record_identifier": event_id,
    }
    entered = threading.Event()
    release = threading.Event()
    revoke_started = threading.Event()
    revoke_finished = threading.Event()
    original_ingest = gps_service.ingest_telemetry

    def delayed_ingest(*args, **kwargs):
        entered.set()
        assert release.wait(5)
        return original_ingest(*args, **kwargs)

    monkeypatch.setattr(gps_service, "ingest_telemetry", delayed_ingest)

    def submit():
        with TestClient(app) as client:
            return client.post("/api/gps/telemetry", json=payload,
                headers={"X-Provider-API-Key": "test-only-gps-api-key"})

    def revoke():
        revoke_started.set()
        provider_registry.set_state(provider_id, ProviderState.REVOKED)
        revoke_finished.set()

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            request_future = pool.submit(submit)
            assert entered.wait(5)
            revoke_future = pool.submit(revoke)
            assert revoke_started.wait(5)
            assert not revoke_finished.wait(0.1)
            release.set()
            response = request_future.result(timeout=5)
            revoke_future.result(timeout=5)
        assert response.status_code == 200
        assert provider_registry.get(provider_id).state == ProviderState.REVOKED
        with TestClient(app) as client:
            denied = client.post("/api/gps/telemetry", json={**payload, "record_identifier": f"after-{event_id}"},
                headers={"X-Provider-API-Key": "test-only-gps-api-key"})
        assert denied.status_code == 403
    finally:
        release.set()
        provider_registry.set_state(provider_id, ProviderState.AUTHORIZED)
