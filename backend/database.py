"""
Database initialization and SQLAlchemy ORM models for Rathniti AI.
Milestone: SQLite persistence for vehicles, routes, stops, and demand.
"""

from pathlib import Path
from datetime import datetime, timezone
from sqlalchemy import create_engine, Column, String, Float, Integer, Boolean, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

DB_PATH = Path(__file__).resolve().parent / "rathniti.db"
DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)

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


class RouteDB(Base):
    __tablename__ = "routes"

    route_id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    origin = Column(String, nullable=False)
    destination = Column(String, nullable=False)
    distance_km = Column(Float, nullable=False)
    base_cycle_time_min = Column(Integer, default=45, nullable=False)
    color = Column(String, default="#3b82f6", nullable=False)


class StopDB(Base):
    __tablename__ = "stops"

    stop_id = Column(String, primary_key=True, index=True)
    route_id = Column(String, ForeignKey("routes.route_id"), nullable=False)
    name = Column(String, nullable=False)
    sequence = Column(Integer, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)


class DemandDB(Base):
    __tablename__ = "route_demand"

    route_id = Column(String, primary_key=True, index=True)
    hourly_passenger_demand = Column(Integer, default=120, nullable=False)
    is_peak = Column(Boolean, default=True, nullable=False)
    underutilized = Column(Boolean, default=False, nullable=False)
    overcrowded = Column(Boolean, default=False, nullable=False)
    data_source = Column(String, default="SIMULATED", nullable=False)
    last_updated = Column(String, default=get_current_iso_time, nullable=False)


def init_db():
    """Initializes tables and seeds initial Lucknow data if empty."""
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        # Seed Routes
        if session.query(RouteDB).count() == 0:
            routes_data = [
                RouteDB(
                    route_id="ROUTE-LKO-101",
                    name="Corridor 1: Charbagh to Munshi Pulia",
                    origin="Charbagh Railway Station",
                    destination="Munshi Pulia Metro Hub",
                    distance_km=14.2,
                    base_cycle_time_min=45,
                    color="#f59e0b",
                ),
                RouteDB(
                    route_id="ROUTE-LKO-204",
                    name="Corridor 2: Hazratganj to Gomti Nagar Ext",
                    origin="Hazratganj Square",
                    destination="Gomti Nagar Extension",
                    distance_km=11.8,
                    base_cycle_time_min=40,
                    color="#38bdf8",
                ),
                RouteDB(
                    route_id="ROUTE-LKO-308",
                    name="Corridor 3: Alambagh to Engineering College",
                    origin="Alambagh Bus Terminal",
                    destination="Engineering College Chauraha",
                    distance_km=18.5,
                    base_cycle_time_min=60,
                    color="#a855f7",
                ),
            ]
            session.add_all(routes_data)
            session.commit()

        # Seed Stops
        if session.query(StopDB).count() == 0:
            stops_data = [
                # Route 101 stops
                StopDB(stop_id="ST-101-1", route_id="ROUTE-LKO-101", name="Charbagh Station", sequence=1, latitude=26.8324, longitude=80.9220),
                StopDB(stop_id="ST-101-2", route_id="ROUTE-LKO-101", name="Hussainganj", sequence=2, latitude=26.8420, longitude=80.9330),
                StopDB(stop_id="ST-101-3", route_id="ROUTE-LKO-101", name="Hazratganj Metro", sequence=3, latitude=26.8530, longitude=80.9450),
                StopDB(stop_id="ST-101-4", route_id="ROUTE-LKO-101", name="IT Chauraha", sequence=4, latitude=26.8710, longitude=80.9460),
                StopDB(stop_id="ST-101-5", route_id="ROUTE-LKO-101", name="Badshahnagar", sequence=5, latitude=26.8780, longitude=80.9680),
                StopDB(stop_id="ST-101-6", route_id="ROUTE-LKO-101", name="Munshi Pulia", sequence=6, latitude=26.8890, longitude=80.9980),
                # Route 204 stops
                StopDB(stop_id="ST-204-1", route_id="ROUTE-LKO-204", name="Hazratganj Square", sequence=1, latitude=26.8500, longitude=80.9480),
                StopDB(stop_id="ST-204-2", route_id="ROUTE-LKO-204", name="Lohia Hospital", sequence=2, latitude=26.8520, longitude=80.9780),
                StopDB(stop_id="ST-204-3", route_id="ROUTE-LKO-204", name="Patrakarpuram", sequence=3, latitude=26.8500, longitude=81.0000),
                StopDB(stop_id="ST-204-4", route_id="ROUTE-LKO-204", name="Ekana Stadium", sequence=4, latitude=26.8090, longitude=81.0150),
                # Route 308 stops
                StopDB(stop_id="ST-308-1", route_id="ROUTE-LKO-308", name="Alambagh Terminal", sequence=1, latitude=26.8150, longitude=80.9000),
                StopDB(stop_id="ST-308-2", route_id="ROUTE-LKO-308", name="Mawaiya", sequence=2, latitude=26.8280, longitude=80.9100),
                StopDB(stop_id="ST-308-3", route_id="ROUTE-LKO-308", name="Polytechnic Chauraha", sequence=3, latitude=26.8740, longitude=80.9850),
                StopDB(stop_id="ST-308-4", route_id="ROUTE-LKO-308", name="Engineering College", sequence=4, latitude=26.9150, longitude=80.9420),
            ]
            session.add_all(stops_data)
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
                ),
            ]
            session.add_all(vehicles_data)
            session.commit()

        # Seed Demand
        if session.query(DemandDB).count() == 0:
            demand_data = [
                DemandDB(
                    route_id="ROUTE-LKO-101",
                    hourly_passenger_demand=240,
                    is_peak=True,
                    underutilized=False,
                    overcrowded=True,
                    data_source="SIMULATED",
                    last_updated=get_current_iso_time(),
                ),
                DemandDB(
                    route_id="ROUTE-LKO-204",
                    hourly_passenger_demand=130,
                    is_peak=True,
                    underutilized=False,
                    overcrowded=False,
                    data_source="SIMULATED",
                    last_updated=get_current_iso_time(),
                ),
                DemandDB(
                    route_id="ROUTE-LKO-308",
                    hourly_passenger_demand=60,
                    is_peak=False,
                    underutilized=True,
                    overcrowded=False,
                    data_source="SIMULATED",
                    last_updated=get_current_iso_time(),
                ),
            ]
            session.add_all(demand_data)
            session.commit()

    finally:
        session.close()
