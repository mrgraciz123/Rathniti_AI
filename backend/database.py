"""
Database initialization and SQLAlchemy ORM models for Rathniti AI.
Phase 2: Source-Aware Ingestion System & LCTSL Official Route Persistence.
"""

from pathlib import Path
from datetime import datetime, timezone
import os
from sqlalchemy.engine import make_url
from sqlalchemy import create_engine, Column, String, Float, Integer, Boolean, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool
from backend.runtime_config import get_runtime_environment

_BACKEND_DIR = Path(__file__).resolve().parent
_RUNTIME_ENV = get_runtime_environment()
_DEFAULT_DATABASES = {
    "development": f"sqlite:///{_BACKEND_DIR / 'rathniti.db'}",
    "testing": f"sqlite:///{_BACKEND_DIR / 'rathniti-test.db'}",
    "demo": f"sqlite:///{_BACKEND_DIR / 'rathniti-demo.db'}",
    "production": f"sqlite:///{_BACKEND_DIR / 'rathniti-production.db'}",
}
DATABASE_URL = os.getenv("RATHNITI_DATABASE_URL", _DEFAULT_DATABASES[_RUNTIME_ENV])
_DATABASE_URL_OBJECT = make_url(DATABASE_URL)
if _RUNTIME_ENV == "production" and _DATABASE_URL_OBJECT.get_backend_name() == "sqlite":
    _production_db = Path(_DATABASE_URL_OBJECT.database or "").resolve()
    _demo_db = (_BACKEND_DIR / "rathniti.db").resolve()
    if _production_db == _demo_db:
        raise RuntimeError("Production database must not use the development/demo SQLite file.")

DB_PATH = (
    Path(_DATABASE_URL_OBJECT.database).resolve()
    if _DATABASE_URL_OBJECT.get_backend_name() == "sqlite" and _DATABASE_URL_OBJECT.database
    else None
)
_ENGINE_OPTIONS = {}
if _DATABASE_URL_OBJECT.get_backend_name() == "sqlite":
    _ENGINE_OPTIONS["connect_args"] = {"check_same_thread": False}
if _RUNTIME_ENV == "testing" and _DATABASE_URL_OBJECT.database in (None, "", ":memory:"):
    _ENGINE_OPTIONS["poolclass"] = StaticPool

engine = create_engine(DATABASE_URL, **_ENGINE_OPTIONS)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_current_iso_time() -> str:
    """Helper returning current UTC timestamp in ISO 8601 format."""
    return datetime.now(timezone.utc).isoformat()


class VehicleDB(Base):
    __tablename__ = "vehicles"

    vehicle_id = Column(String, primary_key=True, index=True)
    route_id = Column(String, nullable=False)
    status = Column(String, default="IN_TRANSIT", nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    speed_kmph = Column(Float, nullable=False)
    capacity = Column(Integer, default=45, nullable=False)
    data_source = Column(String, default="SIMULATED", nullable=False)
    last_updated = Column(String, default=get_current_iso_time, nullable=False)

    # Source-Aware Ingestion & Data Provenance (Phase 2)
    source_type = Column(String, default="SIMULATED", nullable=False)  # OFFICIAL_STATIC, AUTHORIZED_LIVE, MANUAL_VERIFIED, SIMULATED
    source_name = Column(String, default="SYNTHETIC_PROTOTYPE_TICKER", nullable=False)
    fetched_at = Column(String, default=get_current_iso_time, nullable=False)
    observed_at = Column(String, default=get_current_iso_time, nullable=False)
    data_quality = Column(String, default="ESTIMATED", nullable=False)  # VERIFIED, PROVISIONAL, ESTIMATED, DEGRADED
    is_simulated = Column(Boolean, default=True, nullable=False)


class RouteDB(Base):
    __tablename__ = "routes"

    route_id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    origin = Column(String, nullable=False)
    destination = Column(String, nullable=False)
    distance_km = Column(Float, nullable=False)
    base_cycle_time_min = Column(Integer, default=45, nullable=False)
    color = Column(String, default="#3b82f6", nullable=False)

    # Source-Aware Provenance
    source_type = Column(String, default="SIMULATED", nullable=False)
    source_name = Column(String, default="RATHNITI_CORRIDOR_SPEC", nullable=False)
    depot_name = Column(String, default="Gomti Nagar Depot", nullable=False)
    operating_hours = Column(String, default="06:15 - 20:00", nullable=False)
    scheduled_frequency_min = Column(Integer, default=9, nullable=False)
    is_simulated = Column(Boolean, default=True, nullable=False)


class StopDB(Base):
    __tablename__ = "stops"

    stop_id = Column(String, primary_key=True, index=True)
    route_id = Column(String, ForeignKey("routes.route_id"), nullable=False)
    name = Column(String, nullable=False)
    sequence = Column(Integer, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)

    # Source-Aware Provenance
    source_type = Column(String, default="SIMULATED", nullable=False)
    source_name = Column(String, default="RATHNITI_STOP_SPEC", nullable=False)
    is_simulated = Column(Boolean, default=True, nullable=False)


class DemandDB(Base):
    __tablename__ = "route_demand"

    route_id = Column(String, primary_key=True, index=True)
    hourly_passenger_demand = Column(Integer, default=120, nullable=False)
    is_peak = Column(Boolean, default=True, nullable=False)
    underutilized = Column(Boolean, default=False, nullable=False)
    overcrowded = Column(Boolean, default=False, nullable=False)
    data_source = Column(String, default="SIMULATED", nullable=False)
    last_updated = Column(String, default=get_current_iso_time, nullable=False)

    source_type = Column(String, default="SIMULATED", nullable=False)
    source_name = Column(String, default="SYNTHETIC_PEAK_MODEL", nullable=False)
    is_simulated = Column(Boolean, default=True, nullable=False)


class TimetableDB(Base):
    """Stores official published departure timetables (Phase 3)."""
    __tablename__ = "timetables"

    id = Column(Integer, primary_key=True, autoincrement=True)
    route_id = Column(String, index=True, nullable=False)
    direction = Column(String, default="UP", nullable=False)  # UP (to BBD), DOWN (to Charbagh)
    departure_time = Column(String, nullable=False)  # HH:MM format
    origin = Column(String, nullable=False)
    destination = Column(String, nullable=False)
    frequency_min = Column(Integer, default=9, nullable=False)
    source_type = Column(String, default="OFFICIAL_STATIC", nullable=False)
    source_name = Column(String, default="LCTSL_CITYBUS_PORTAL", nullable=False)


class VehicleLocationHistoryDB(Base):
    """Stores historical GPS tracking breadcrumbs for telemetry analysis (Phase 4)."""
    __tablename__ = "vehicle_location_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    vehicle_id = Column(String, index=True, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    speed_kmph = Column(Float, nullable=False)
    recorded_at = Column(String, default=get_current_iso_time, nullable=False)
    source_type = Column(String, default="SIMULATED", nullable=False)
    source_name = Column(String, default="GPS_INGESTION_SERVICE", nullable=False)


class GPSProviderEventDB(Base):
    """Append-only, provenance-complete provider GPS history with durable deduplication."""
    __tablename__ = "gps_provider_events"
    __table_args__ = (
        UniqueConstraint("provider_id", "provider_event_id", name="uq_gps_provider_event"),
        Index("ix_gps_provider_events_vehicle_recorded", "vehicle_id", "provider_recorded_at"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    vehicle_id = Column(String, nullable=False)
    provider_id = Column(String, nullable=False)
    provider_name = Column(String, nullable=True)
    provider_event_id = Column(String, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    accuracy_meters = Column(Float, nullable=True)
    speed_kmph = Column(Float, nullable=False)
    provider_recorded_at = Column(String, nullable=False)
    server_received_at = Column(String, nullable=False)
    processed_at = Column(String, nullable=False)
    verification_status = Column(String, nullable=False)
    freshness_status = Column(String, nullable=False)
    data_quality_status = Column(String, nullable=False)
    geographic_coverage = Column(String, nullable=True)


class DemandSurveyDB(Base):
    """Privacy-conscious passenger boarding records without personal data (Phase 6)."""
    __tablename__ = "demand_surveys"

    id = Column(Integer, primary_key=True, autoincrement=True)
    route_id = Column(String, index=True, nullable=False)
    stop_id = Column(String, nullable=False)
    time_window = Column(String, nullable=False)  # e.g., "08:00-09:00"
    boardings_count = Column(Integer, default=0, nullable=False)
    alightings_count = Column(Integer, default=0, nullable=False)
    survey_method = Column(String, default="MANUAL_TALLY", nullable=False)  # MANUAL_TALLY, TICKETING_RECORDS, APC
    recorded_at = Column(String, default=get_current_iso_time, nullable=False)
    data_quality = Column(String, default="VERIFIED", nullable=False)
    source_type = Column(String, default="MANUAL_VERIFIED", nullable=False)


class ETAObservationDB(Base):
    """Ground truth ETA validation observation record for empirical accuracy analysis."""
    __tablename__ = "eta_observations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    route_id = Column(String, nullable=False, index=True)
    stop_id = Column(String, nullable=False, index=True)
    vehicle_id = Column(String, nullable=False, index=True)
    predicted_eta_minutes = Column(Float, nullable=False)
    actual_arrival_minutes = Column(Float, nullable=False)
    absolute_error_minutes = Column(Float, nullable=False)
    prediction_timestamp = Column(String, nullable=False)
    observed_arrival_timestamp = Column(String, nullable=False)
    calculation_basis = Column(String, default="LIVE_GPS_CORRIDOR_SPEED", nullable=False)
    telemetry_age_seconds = Column(Integer, default=0, nullable=False)
    confidence_score = Column(Float, default=0.90, nullable=False)
    source_type = Column(String, default="AUTHORIZED_LIVE", nullable=False)


class ChaloVehicleMappingDB(Base):
    """External Chalo AVL identifier to internal Rathniti fleet asset mapping registry."""
    __tablename__ = "chalo_vehicle_mappings"

    external_vehicle_id = Column(String, primary_key=True)
    internal_vehicle_id = Column(String, nullable=False, unique=True)
    registration_number = Column(String, nullable=True)
    assigned_route_id = Column(String, default="LCTSL-101", nullable=False)
    device_imei = Column(String, nullable=True)
    depot_name = Column(String, default="Gomti Nagar Depot", nullable=False)
    status = Column(String, default="ACTIVE", nullable=False)
    data_classification = Column(String, default="DEMONSTRATION_DATA", nullable=False)
    created_at = Column(String, default=get_current_iso_time, nullable=False)


def _migrate_tables():
    """Adds missing columns dynamically to existing SQLite tables."""
    import sqlite3
    if DB_PATH is None or not DB_PATH.exists():
        return
    conn = sqlite3.connect(DB_PATH)
    try:
        tables_cols = {
            "chalo_vehicle_mappings": [
                ("data_classification", "TEXT DEFAULT 'DEMONSTRATION_DATA'"),
            ],
            "routes": [
                ("source_type", "TEXT DEFAULT 'SIMULATED'"),
                ("source_name", "TEXT DEFAULT 'RATHNITI_CORRIDOR_SPEC'"),
                ("depot_name", "TEXT DEFAULT 'Gomti Nagar Depot'"),
                ("operating_hours", "TEXT DEFAULT '06:15 - 20:00'"),
                ("scheduled_frequency_min", "INTEGER DEFAULT 9"),
                ("is_simulated", "BOOLEAN DEFAULT 1"),
            ],
            "vehicles": [
                ("source_type", "TEXT DEFAULT 'SIMULATED'"),
                ("source_name", "TEXT DEFAULT 'SYNTHETIC_PROTOTYPE_TICKER'"),
                ("fetched_at", "TEXT"),
                ("observed_at", "TEXT"),
                ("data_quality", "TEXT DEFAULT 'ESTIMATED'"),
                ("is_simulated", "BOOLEAN DEFAULT 1"),
            ],
            "stops": [
                ("source_type", "TEXT DEFAULT 'SIMULATED'"),
                ("source_name", "TEXT DEFAULT 'RATHNITI_STOP_SPEC'"),
                ("is_simulated", "BOOLEAN DEFAULT 1"),
            ],
            "route_demand": [
                ("source_type", "TEXT DEFAULT 'SIMULATED'"),
                ("source_name", "TEXT DEFAULT 'SYNTHETIC_PEAK_MODEL'"),
                ("is_simulated", "BOOLEAN DEFAULT 1"),
            ],
        }

        cursor = conn.cursor()
        for table, cols in tables_cols.items():
            cursor.execute(f"PRAGMA table_info({table})")
            existing_cols = {row[1] for row in cursor.fetchall()}
            for col_name, col_type in cols:
                if col_name not in existing_cols:
                    cursor.execute(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_type}")
        conn.commit()
    except Exception as e:
        print(f"Migration warning: {e}")
    finally:
        conn.close()


def init_db():
    """Create schemas; only explicit dev/test environments may seed demo records."""
    if _RUNTIME_ENV != "production":
        _migrate_tables()
    # Register LTDE Canonical Transit Data Models on Base metadata
    import backend.transit_data.models  # noqa: F401
    # Register M3 Walking Network Models on Base metadata
    import backend.walking.models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    if _RUNTIME_ENV == "production":
        # Production begins empty. A provider adapter must explicitly ingest verified data.
        return
    session = SessionLocal()
    try:
        # Seed Routes (including official LCTSL Route 101)
        if session.query(RouteDB).count() == 0 or not session.query(RouteDB).filter(RouteDB.route_id == "LCTSL-101").first():
            if not session.query(RouteDB).filter(RouteDB.route_id == "LCTSL-101").first():
                session.add(
                    RouteDB(
                        route_id="LCTSL-101",
                        name="LCTSL Route 101: Charbagh to Dayal Institute / BBD",
                        origin="Charbagh Bus Station",
                        destination="Dayal Institute / BBD",
                        distance_km=16.8,
                        base_cycle_time_min=54,
                        color="#f59e0b",
                        source_type="OFFICIAL_STATIC",
                        source_name="LCTSL_CITYBUS_UPGOV_PORTAL",
                        depot_name="Gomti Nagar Depot",
                        operating_hours="06:15 - 20:00",
                        scheduled_frequency_min=9,
                        is_simulated=False,
                    )
                )
                session.commit()

            # Stops for LCTSL-101
            if session.query(StopDB).filter(StopDB.route_id == "LCTSL-101").count() == 0:
                lctsl_stops = [
                    StopDB(stop_id="LCTSL-101-1", route_id="LCTSL-101", name="Charbagh Bus Station", sequence=1, latitude=26.8324, longitude=80.9220, source_type="OFFICIAL_STATIC", source_name="LCTSL_CITYBUS_PORTAL", is_simulated=False),
                    StopDB(stop_id="LCTSL-101-2", route_id="LCTSL-101", name="Hussainganj Chauraha", sequence=2, latitude=26.8420, longitude=80.9330, source_type="OFFICIAL_STATIC", source_name="LCTSL_CITYBUS_PORTAL", is_simulated=False),
                    StopDB(stop_id="LCTSL-101-3", route_id="LCTSL-101", name="Balu Adda", sequence=3, latitude=26.8475, longitude=80.9420, source_type="OFFICIAL_STATIC", source_name="LCTSL_CITYBUS_PORTAL", is_simulated=False),
                    StopDB(stop_id="LCTSL-101-4", route_id="LCTSL-101", name="Hazratganj Chauraha", sequence=4, latitude=26.8530, longitude=80.9450, source_type="OFFICIAL_STATIC", source_name="LCTSL_CITYBUS_PORTAL", is_simulated=False),
                    StopDB(stop_id="LCTSL-101-5", route_id="LCTSL-101", name="Lohia Hospital", sequence=5, latitude=26.8520, longitude=80.9780, source_type="OFFICIAL_STATIC", source_name="LCTSL_CITYBUS_PORTAL", is_simulated=False),
                    StopDB(stop_id="LCTSL-101-6", route_id="LCTSL-101", name="Patrakar Puram", sequence=6, latitude=26.8500, longitude=81.0000, source_type="OFFICIAL_STATIC", source_name="LCTSL_CITYBUS_PORTAL", is_simulated=False),
                    StopDB(stop_id="LCTSL-101-7", route_id="LCTSL-101", name="Manoj Pandey Chauraha", sequence=7, latitude=26.8550, longitude=81.0150, source_type="OFFICIAL_STATIC", source_name="LCTSL_CITYBUS_PORTAL", is_simulated=False),
                    StopDB(stop_id="LCTSL-101-8", route_id="LCTSL-101", name="Dayal Institute / BBD", sequence=8, latitude=26.8850, longitude=81.0580, source_type="OFFICIAL_STATIC", source_name="LCTSL_CITYBUS_PORTAL", is_simulated=False),
                ]
                session.add_all(lctsl_stops)
                session.commit()

        if not session.query(RouteDB).filter(RouteDB.route_id == "ROUTE-LKO-101").first():
            routes_data = [
                # Official LCTSL Route 101 (Verified Public Data)
                RouteDB(
                    route_id="LCTSL-101",
                    name="LCTSL Route 101: Charbagh to Dayal Institute / BBD",
                    origin="Charbagh Bus Station",
                    destination="Dayal Institute / BBD",
                    distance_km=16.8,
                    base_cycle_time_min=54,
                    color="#f59e0b",
                    source_type="OFFICIAL_STATIC",
                    source_name="LCTSL_CITYBUS_UPGOV_PORTAL",
                    depot_name="Gomti Nagar Depot",
                    operating_hours="06:15 - 20:00",
                    scheduled_frequency_min=9,
                    is_simulated=False,
                ),
                # Corridor 101 (Prototype link)
                RouteDB(
                    route_id="ROUTE-LKO-101",
                    name="Corridor 1: Charbagh to Munshi Pulia",
                    origin="Charbagh Railway Station",
                    destination="Munshi Pulia Metro Hub",
                    distance_km=14.2,
                    base_cycle_time_min=45,
                    color="#f59e0b",
                    source_type="SIMULATED",
                    source_name="RATHNITI_PROTOTYPE_SPEC",
                    depot_name="Gomti Nagar Depot",
                    operating_hours="06:00 - 21:00",
                    scheduled_frequency_min=15,
                    is_simulated=True,
                ),
                RouteDB(
                    route_id="ROUTE-LKO-204",
                    name="Corridor 2: Hazratganj to Gomti Nagar Ext",
                    origin="Hazratganj Square",
                    destination="Gomti Nagar Extension",
                    distance_km=11.8,
                    base_cycle_time_min=40,
                    color="#38bdf8",
                    source_type="SIMULATED",
                    source_name="RATHNITI_PROTOTYPE_SPEC",
                    depot_name="Gomti Nagar Depot",
                    operating_hours="06:30 - 21:00",
                    scheduled_frequency_min=20,
                    is_simulated=True,
                ),
                RouteDB(
                    route_id="ROUTE-LKO-308",
                    name="Corridor 3: Alambagh to Engineering College",
                    origin="Alambagh Bus Terminal",
                    destination="Engineering College Chauraha",
                    distance_km=18.5,
                    base_cycle_time_min=60,
                    color="#a855f7",
                    source_type="SIMULATED",
                    source_name="RATHNITI_PROTOTYPE_SPEC",
                    depot_name="Dubagga Depot",
                    operating_hours="06:00 - 20:30",
                    scheduled_frequency_min=30,
                    is_simulated=True,
                ),
            ]
            session.add_all(
                route for route in routes_data
                if not session.query(RouteDB).filter(RouteDB.route_id == route.route_id).first()
            )
            session.commit()

        # Seed Stops (including Official LCTSL Route 101 stops)
        if not session.query(StopDB).filter(StopDB.stop_id == "ST-101-1").first():
            stops_data = [
                # Verified LCTSL Route 101 stops
                StopDB(stop_id="LCTSL-101-1", route_id="LCTSL-101", name="Charbagh Bus Station", sequence=1, latitude=26.8324, longitude=80.9220, source_type="OFFICIAL_STATIC", source_name="LCTSL_CITYBUS_PORTAL", is_simulated=False),
                StopDB(stop_id="LCTSL-101-2", route_id="LCTSL-101", name="Hussainganj Chauraha", sequence=2, latitude=26.8420, longitude=80.9330, source_type="OFFICIAL_STATIC", source_name="LCTSL_CITYBUS_PORTAL", is_simulated=False),
                StopDB(stop_id="LCTSL-101-3", route_id="LCTSL-101", name="Balu Adda", sequence=3, latitude=26.8475, longitude=80.9420, source_type="OFFICIAL_STATIC", source_name="LCTSL_CITYBUS_PORTAL", is_simulated=False),
                StopDB(stop_id="LCTSL-101-4", route_id="LCTSL-101", name="Hazratganj Chauraha", sequence=4, latitude=26.8530, longitude=80.9450, source_type="OFFICIAL_STATIC", source_name="LCTSL_CITYBUS_PORTAL", is_simulated=False),
                StopDB(stop_id="LCTSL-101-5", route_id="LCTSL-101", name="Lohia Hospital", sequence=5, latitude=26.8520, longitude=80.9780, source_type="OFFICIAL_STATIC", source_name="LCTSL_CITYBUS_PORTAL", is_simulated=False),
                StopDB(stop_id="LCTSL-101-6", route_id="LCTSL-101", name="Patrakar Puram", sequence=6, latitude=26.8500, longitude=81.0000, source_type="OFFICIAL_STATIC", source_name="LCTSL_CITYBUS_PORTAL", is_simulated=False),
                StopDB(stop_id="LCTSL-101-7", route_id="LCTSL-101", name="Manoj Pandey Chauraha", sequence=7, latitude=26.8550, longitude=81.0150, source_type="OFFICIAL_STATIC", source_name="LCTSL_CITYBUS_PORTAL", is_simulated=False),
                StopDB(stop_id="LCTSL-101-8", route_id="LCTSL-101", name="Dayal Institute / BBD", sequence=8, latitude=26.8850, longitude=81.0580, source_type="OFFICIAL_STATIC", source_name="LCTSL_CITYBUS_PORTAL", is_simulated=False),

                # Prototype Route 101 stops
                StopDB(stop_id="ST-101-1", route_id="ROUTE-LKO-101", name="Charbagh Station", sequence=1, latitude=26.8324, longitude=80.9220),
                StopDB(stop_id="ST-101-2", route_id="ROUTE-LKO-101", name="Hussainganj", sequence=2, latitude=26.8420, longitude=80.9330),
                StopDB(stop_id="ST-101-3", route_id="ROUTE-LKO-101", name="Hazratganj Metro", sequence=3, latitude=26.8530, longitude=80.9450),
                StopDB(stop_id="ST-101-4", route_id="ROUTE-LKO-101", name="IT Chauraha", sequence=4, latitude=26.8710, longitude=80.9460),
                StopDB(stop_id="ST-101-5", route_id="ROUTE-LKO-101", name="Badshahnagar", sequence=5, latitude=26.8780, longitude=80.9680),
                StopDB(stop_id="ST-101-6", route_id="ROUTE-LKO-101", name="Munshi Pulia", sequence=6, latitude=26.8890, longitude=80.9980),

                # Prototype Route 204 stops
                StopDB(stop_id="ST-204-1", route_id="ROUTE-LKO-204", name="Hazratganj Square", sequence=1, latitude=26.8500, longitude=80.9480),
                StopDB(stop_id="ST-204-2", route_id="ROUTE-LKO-204", name="Lohia Hospital", sequence=2, latitude=26.8520, longitude=80.9780),
                StopDB(stop_id="ST-204-3", route_id="ROUTE-LKO-204", name="Patrakarpuram", sequence=3, latitude=26.8500, longitude=81.0000),
                StopDB(stop_id="ST-204-4", route_id="ROUTE-LKO-204", name="Ekana Stadium", sequence=4, latitude=26.8090, longitude=81.0150),

                # Prototype Route 308 stops
                StopDB(stop_id="ST-308-1", route_id="ROUTE-LKO-308", name="Alambagh Terminal", sequence=1, latitude=26.8150, longitude=80.9000),
                StopDB(stop_id="ST-308-2", route_id="ROUTE-LKO-308", name="Mawaiya", sequence=2, latitude=26.8280, longitude=80.9100),
                StopDB(stop_id="ST-308-3", route_id="ROUTE-LKO-308", name="Polytechnic Chauraha", sequence=3, latitude=26.8740, longitude=80.9850),
                StopDB(stop_id="ST-308-4", route_id="ROUTE-LKO-308", name="Engineering College", sequence=4, latitude=26.9150, longitude=80.9420),
            ]
            session.add_all(
                stop for stop in stops_data
                if not session.query(StopDB).filter(StopDB.stop_id == stop.stop_id).first()
            )
            session.commit()

        # Seed Vehicles (RTH-101 to RTH-105)
        if session.query(VehicleDB).count() == 0:
            vehicles_data = [
                VehicleDB(
                    vehicle_id="RTH-101",
                    route_id="ROUTE-LKO-101",
                    status="IN_TRANSIT",
                    latitude=26.8324,
                    longitude=80.9220,
                    speed_kmph=32.5,
                    capacity=45,
                    data_source="SIMULATED",
                    last_updated=get_current_iso_time(),
                    source_type="SIMULATED",
                    source_name="SYNTHETIC_PROTOTYPE_TICKER",
                    is_simulated=True,
                ),
                VehicleDB(
                    vehicle_id="RTH-102",
                    route_id="ROUTE-LKO-101",
                    status="STOPPED",
                    latitude=26.8530,
                    longitude=80.9450,
                    speed_kmph=0.0,
                    capacity=45,
                    data_source="SIMULATED",
                    last_updated=get_current_iso_time(),
                    source_type="SIMULATED",
                    source_name="SYNTHETIC_PROTOTYPE_TICKER",
                    is_simulated=True,
                ),
                VehicleDB(
                    vehicle_id="RTH-103",
                    route_id="ROUTE-LKO-204",
                    status="IN_TRANSIT",
                    latitude=26.8500,
                    longitude=81.0000,
                    speed_kmph=38.0,
                    capacity=50,
                    data_source="SIMULATED",
                    last_updated=get_current_iso_time(),
                    source_type="SIMULATED",
                    source_name="SYNTHETIC_PROTOTYPE_TICKER",
                    is_simulated=True,
                ),
                VehicleDB(
                    vehicle_id="RTH-104",
                    route_id="ROUTE-LKO-308",
                    status="IDLE",
                    latitude=26.8150,
                    longitude=80.9000,
                    speed_kmph=0.0,
                    capacity=45,
                    data_source="SIMULATED",
                    last_updated=get_current_iso_time(),
                    source_type="SIMULATED",
                    source_name="SYNTHETIC_PROTOTYPE_TICKER",
                    is_simulated=True,
                ),
                VehicleDB(
                    vehicle_id="RTH-105",
                    route_id="ROUTE-LKO-308",
                    status="IN_TRANSIT",
                    latitude=26.8850,
                    longitude=80.9950,
                    speed_kmph=27.5,
                    capacity=40,
                    data_source="SIMULATED",
                    last_updated=get_current_iso_time(),
                    source_type="SIMULATED",
                    source_name="SYNTHETIC_PROTOTYPE_TICKER",
                    is_simulated=True,
                ),
            ]
            session.add_all(vehicles_data)
            session.commit()

        # Seed Official Timetable for LCTSL Route 101 (Frequency: 9 mins, 06:15 to 20:00)
        if session.query(TimetableDB).count() == 0:
            times = []
            # Generate 9-min intervals between 06:15 and 20:00
            start_hour, start_min = 6, 15
            end_hour, end_min = 20, 0
            cur_min = start_hour * 60 + start_min
            max_min = end_hour * 60 + end_min

            while cur_min <= max_min:
                hh = cur_min // 60
                mm = cur_min % 60
                time_str = f"{hh:02d}:{mm:02d}"
                times.append(
                    TimetableDB(
                        route_id="LCTSL-101",
                        direction="UP",
                        departure_time=time_str,
                        origin="Charbagh Bus Station",
                        destination="Dayal Institute / BBD",
                        frequency_min=9,
                        source_type="OFFICIAL_STATIC",
                        source_name="LCTSL_CITYBUS_PORTAL",
                    )
                )
                cur_min += 9

            session.add_all(times)
            session.commit()

        # Seed Demand
        if session.query(DemandDB).count() == 0:
            demand_data = [
                DemandDB(
                    route_id="LCTSL-101",
                    hourly_passenger_demand=320,
                    is_peak=True,
                    underutilized=False,
                    overcrowded=True,
                    data_source="SIMULATED",
                    source_type="MANUAL_VERIFIED",
                    source_name="LCTSL_SAMPLE_SURVEY",
                    is_simulated=False,
                    last_updated=get_current_iso_time(),
                ),
                DemandDB(
                    route_id="ROUTE-LKO-101",
                    hourly_passenger_demand=240,
                    is_peak=True,
                    underutilized=False,
                    overcrowded=True,
                    data_source="SIMULATED",
                    source_type="SIMULATED",
                    source_name="SYNTHETIC_PEAK_MODEL",
                    is_simulated=True,
                    last_updated=get_current_iso_time(),
                ),
                DemandDB(
                    route_id="ROUTE-LKO-204",
                    hourly_passenger_demand=130,
                    is_peak=True,
                    underutilized=False,
                    overcrowded=False,
                    data_source="SIMULATED",
                    source_type="SIMULATED",
                    source_name="SYNTHETIC_PEAK_MODEL",
                    is_simulated=True,
                    last_updated=get_current_iso_time(),
                ),
                DemandDB(
                    route_id="ROUTE-LKO-308",
                    hourly_passenger_demand=60,
                    is_peak=False,
                    underutilized=True,
                    overcrowded=False,
                    data_source="SIMULATED",
                    source_type="SIMULATED",
                    source_name="SYNTHETIC_PEAK_MODEL",
                    is_simulated=True,
                    last_updated=get_current_iso_time(),
                ),
            ]
            session.add_all(demand_data)
            session.commit()

        # Seed Chalo vehicle mappings if empty (Explicitly classified as DEMONSTRATION_DATA)
        if session.query(ChaloVehicleMappingDB).count() == 0:
            mappings = [
                ChaloVehicleMappingDB(
                    external_vehicle_id="CHALO-UP32-101",
                    internal_vehicle_id="UP-32-LCT-101",
                    registration_number="UP-32-LN-1001",
                    assigned_route_id="LCTSL-101",
                    depot_name="Gomti Nagar Depot",
                    data_classification="DEMONSTRATION_DATA",
                ),
                ChaloVehicleMappingDB(
                    external_vehicle_id="CHALO-UP32-102",
                    internal_vehicle_id="UP-32-LCT-102",
                    registration_number="UP-32-LN-1002",
                    assigned_route_id="LCTSL-101",
                    depot_name="Gomti Nagar Depot",
                    data_classification="DEMONSTRATION_DATA",
                ),
                ChaloVehicleMappingDB(
                    external_vehicle_id="CHALO-UP32-103",
                    internal_vehicle_id="UP-32-LCT-103",
                    registration_number="UP-32-LN-1003",
                    assigned_route_id="LCTSL-101",
                    depot_name="Gomti Nagar Depot",
                    data_classification="DEMONSTRATION_DATA",
                ),
                ChaloVehicleMappingDB(
                    external_vehicle_id="CHALO-UP32-104",
                    internal_vehicle_id="UP-32-LCT-104",
                    registration_number="UP-32-LN-1004",
                    assigned_route_id="LCTSL-101",
                    depot_name="Gomti Nagar Depot",
                    data_classification="DEMONSTRATION_DATA",
                ),
                ChaloVehicleMappingDB(
                    external_vehicle_id="CHALO-UP32-105",
                    internal_vehicle_id="UP-32-LCT-105",
                    registration_number="UP-32-LN-1005",
                    assigned_route_id="LCTSL-101",
                    depot_name="Gomti Nagar Depot",
                    data_classification="DEMONSTRATION_DATA",
                ),
            ]
            session.add_all(mappings)
            session.commit()

    finally:
        session.close()
