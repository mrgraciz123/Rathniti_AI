"""
Fleet management service and SQLite persistence layer.
Provides five clearly labeled simulated vehicles for Lucknow operations.
"""

from datetime import datetime, timezone
from backend.models import Vehicle, FleetResponse, VehicleCreateUpdate
from backend.database import init_db, SessionLocal, VehicleDB, get_current_iso_time
from backend.provenance import ProvenanceMetadata, VerificationStatus, DataQualityStatus
from backend.data_availability import Availability

# Plausible demo locations within Lucknow, Uttar Pradesh (Charbagh, Hazratganj, Gomti Nagar, Alambagh, Munshi Pulia)
# Clearly labeled SIMULATED: synthetic demo records only, no live transit feeds.
INITIAL_SIMULATED_FLEET: list[dict] = [
    {
        "vehicle_id": "RTH-101",
        "route_id": "ROUTE-LKO-101",
        "status": "IN_TRANSIT",
        "latitude": 26.8324,
        "longitude": 80.9220,
        "speed_kmph": 32.5,
        "capacity": 45,
        "data_source": "SIMULATED",
        "last_updated": get_current_iso_time(),
    },
    {
        "vehicle_id": "RTH-102",
        "route_id": "ROUTE-LKO-101",
        "status": "STOPPED",
        "latitude": 26.8530,
        "longitude": 80.9450,
        "speed_kmph": 0.0,
        "capacity": 45,
        "data_source": "SIMULATED",
        "last_updated": get_current_iso_time(),
    },
    {
        "vehicle_id": "RTH-103",
        "route_id": "ROUTE-LKO-204",
        "status": "IN_TRANSIT",
        "latitude": 26.8500,
        "longitude": 81.0000,
        "speed_kmph": 38.0,
        "capacity": 50,
        "data_source": "SIMULATED",
        "last_updated": get_current_iso_time(),
    },
    {
        "vehicle_id": "RTH-104",
        "route_id": "ROUTE-LKO-308",
        "status": "IDLE",
        "latitude": 26.8150,
        "longitude": 80.9000,
        "speed_kmph": 0.0,
        "capacity": 45,
        "data_source": "SIMULATED",
        "last_updated": get_current_iso_time(),
    },
    {
        "vehicle_id": "RTH-105",
        "route_id": "ROUTE-LKO-308",
        "status": "IN_TRANSIT",
        "latitude": 26.8850,
        "longitude": 80.9950,
        "speed_kmph": 27.5,
        "capacity": 40,
        "data_source": "SIMULATED",
        "last_updated": get_current_iso_time(),
    },
]


class FleetService:
    """Manages simulated vehicle state backed by SQLite persistence."""

    def __init__(self):
        init_db()

    def _to_pydantic(self, row: VehicleDB) -> Vehicle:
        return Vehicle(
            vehicle_id=row.vehicle_id,
            route_id=row.route_id,
            status=row.status,
            latitude=row.latitude,
            longitude=row.longitude,
            speed_kmph=row.speed_kmph,
            capacity=row.capacity,
            data_source=getattr(row, "data_source", "SIMULATED"),
            last_updated=row.last_updated,
            source_type=getattr(row, "source_type", "SIMULATED"),
            source_name=getattr(row, "source_name", "SYNTHETIC_PROTOTYPE_TICKER"),
            fetched_at=getattr(row, "fetched_at", row.last_updated),
            observed_at=getattr(row, "observed_at", row.last_updated),
            data_quality=getattr(row, "data_quality", "ESTIMATED"),
            is_simulated=getattr(row, "is_simulated", True),
            provenance=ProvenanceMetadata(
                source_type=getattr(row, "source_type", None),
                recorded_at=getattr(row, "observed_at", None),
                received_at=getattr(row, "fetched_at", None),
                processed_at=None,
                verification_status=VerificationStatus.UNVERIFIED.value,
                data_quality_status=DataQualityStatus.UNKNOWN.value,
                freshness=Availability.UNKNOWN.value,
            ).as_dict(),
        )

    def list_vehicles(self) -> FleetResponse:
        """Returns all simulated vehicles with metadata envelope."""
        session = SessionLocal()
        try:
            records = (
                session.query(VehicleDB)
                .filter(VehicleDB.vehicle_id.like("RTH-%"))
                .order_by(VehicleDB.vehicle_id)
                .all()
            )
            if not records:
                # Re-seed if accidentally cleared
                init_db()
                records = (
                    session.query(VehicleDB)
                    .filter(VehicleDB.vehicle_id.like("RTH-%"))
                    .order_by(VehicleDB.vehicle_id)
                    .all()
                )
            vehicles = [self._to_pydantic(r) for r in records]
            return FleetResponse(
                total=len(vehicles),
                data_source="SIMULATED",
                vehicles=vehicles,
            )
        finally:
            session.close()

    def get_vehicle(self, vehicle_id: str) -> Vehicle | None:
        """Retrieves a single vehicle by vehicle_id."""
        session = SessionLocal()
        try:
            row = session.query(VehicleDB).filter(VehicleDB.vehicle_id == vehicle_id).first()
            if row:
                return self._to_pydantic(row)
            return None
        finally:
            session.close()

    def update_vehicle(self, vehicle_id: str, updates: VehicleCreateUpdate) -> Vehicle | None:
        """Updates route, status, coordinates, speed, or capacity of a vehicle."""
        session = SessionLocal()
        try:
            row = session.query(VehicleDB).filter(VehicleDB.vehicle_id == vehicle_id).first()
            if not row:
                return None
            row.route_id = updates.route_id
            row.status = updates.status
            row.latitude = updates.latitude
            row.longitude = updates.longitude
            row.speed_kmph = updates.speed_kmph
            row.capacity = updates.capacity
            row.last_updated = get_current_iso_time()
            session.commit()
            session.refresh(row)
            return self._to_pydantic(row)
        finally:
            session.close()

    def update_telemetry(self, vehicle_id: str, lat: float, lon: float, speed: float, status: str | None = None) -> Vehicle | None:
        """Updates simulated GPS and speed telemetry."""
        session = SessionLocal()
        try:
            row = session.query(VehicleDB).filter(VehicleDB.vehicle_id == vehicle_id).first()
            if not row:
                return None
            row.latitude = lat
            row.longitude = lon
            row.speed_kmph = speed
            if status:
                row.status = status
            row.last_updated = get_current_iso_time()
            session.commit()
            session.refresh(row)
            return self._to_pydantic(row)
        finally:
            session.close()

    def reset_fleet(self) -> FleetResponse:
        """Resets the fleet to the default 5 demo vehicles."""
        session = SessionLocal()
        try:
            session.query(VehicleDB).delete()
            for v_data in INITIAL_SIMULATED_FLEET:
                session.add(VehicleDB(**v_data))
            session.commit()
        finally:
            session.close()
        return self.list_vehicles()


fleet_service = FleetService()
