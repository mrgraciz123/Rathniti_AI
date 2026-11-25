"""
Comprehensive Test Suite for Milestones M1 & M2:
1. Canonical Transit Data Models & Contracts
2. GTFS Static Parser, Validator, and Transactional Importer
3. Overnight Service Handling (>24:00)
4. Transactional Rollback on Malformed Datasets
5. Strict Production vs. Demo Isolation
"""

import os
import io
import zipfile
import pytest
from datetime import datetime

from backend.database import SessionLocal, init_db
from backend.transit_data.constants import (
    DataProvenance,
    TransportMode,
    LocationType,
    TransferType,
)
from backend.transit_data.models import (
    TransitAgencyDB,
    TransitStopDB,
    TransitRouteDB,
    TransitTripDB,
    TransitStopTimeDB,
    ServiceCalendarDB,
    ServiceCalendarDateDB,
    TransitTransferDB,
    TransitShapeDB,
    TransitDatasetDB,
    DatasetImportLogDB,
)
from backend.transit_data.gtfs.parser import (
    parse_gtfs_time,
    seconds_to_gtfs_time,
    parse_gtfs_date,
)
from backend.transit_data.gtfs.validator import (
    GTFSStaticValidator,
    GTFSValidationResult,
)
from backend.transit_data.gtfs.importer import (
    GTFSStaticImporter,
)
from backend.transit_data.dataset_manager import (
    TransitDatasetManager,
    dataset_manager,
)


@pytest.fixture(autouse=True)
def setup_database():
    """Ensure database schema is initialized before each test."""
    init_db()
    yield


# ============================================================================
# 1. Temporal & Geospatial Parser Tests (Overnight >24:00 Handling)
# ============================================================================

def test_gtfs_time_parser_normal():
    """Validates conversion of standard daytime GTFS timestamps."""
    secs, norm = parse_gtfs_time("06:15:00")
    assert secs == 6 * 3600 + 15 * 60
    assert norm == "06:15:00"

    secs_short, norm_short = parse_gtfs_time("8:30")
    assert secs_short == 8 * 3600 + 30 * 60
    assert norm_short == "08:30:00"


def test_gtfs_time_parser_overnight_past_midnight():
    """Validates critical preservation of GTFS service day times exceeding 24:00."""
    # 24:15:00 (15 minutes past midnight on service day)
    secs_24, norm_24 = parse_gtfs_time("24:15:00")
    assert secs_24 == 24 * 3600 + 15 * 60  # 87300 seconds
    assert norm_24 == "24:15:00"

    # 25:30:45 (1:30:45 AM of following calendar day)
    secs_25, norm_25 = parse_gtfs_time("25:30:45")
    assert secs_25 == 25 * 3600 + 30 * 60 + 45  # 91845 seconds
    assert norm_25 == "25:30:45"

    # Round trip conversion
    assert seconds_to_gtfs_time(87300) == "24:15:00"
    assert seconds_to_gtfs_time(91845) == "25:30:45"


def test_gtfs_time_parser_rejects_invalid_values():
    """Verifies that invalid times raise ValueError."""
    with pytest.raises(ValueError):
        parse_gtfs_time("24:65:00")  # Invalid minutes
    with pytest.raises(ValueError):
        parse_gtfs_time("12:00:60")  # Invalid seconds
    with pytest.raises(ValueError):
        parse_gtfs_time("-05:00:00")  # Negative hour
    with pytest.raises(ValueError):
        parse_gtfs_time("invalid_time")
    with pytest.raises(ValueError):
        parse_gtfs_time("")


def test_gtfs_date_parser():
    """Validates GTFS date formatting and calendar validity."""
    assert parse_gtfs_date("20261120") == "20261120"
    assert parse_gtfs_date("20261231") == "20261231"

    with pytest.raises(ValueError):
        parse_gtfs_date("2026-11-20")  # Hyphenated
    with pytest.raises(ValueError):
        parse_gtfs_date("20260230")    # Nonexistent leap day in non-leap year
    with pytest.raises(ValueError):
        parse_gtfs_date("20261301")    # Month 13


# ============================================================================
# Helper: Synthetic In-Memory GTFS Zip Feed Generator
# ============================================================================

def create_mock_gtfs_zip(
    corrupt_stops: bool = False,
    corrupt_foreign_keys: bool = False,
    include_overnight: bool = True,
    missing_file: bool = False,
    inverted_times: bool = False,
) -> bytes:
    """Creates a deterministic in-memory GTFS zip archive for testing."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as z:
        # agency.txt
        z.writestr(
            "agency.txt",
            "agency_id,agency_name,agency_url,agency_timezone,agency_lang\n"
            "UPMRC,Uttar Pradesh Metro Rail Corporation,https://lmrcl.com,Asia/Kolkata,en\n",
        )

        # stops.txt
        if corrupt_stops:
            # Bad coordinate: lat=120.0 (out of range)
            z.writestr(
                "stops.txt",
                "stop_id,stop_name,stop_lat,stop_lon,location_type\n"
                "ST_1,Charbagh Metro,120.5,80.9220,1\n"
                "ST_2,Hazratganj Metro,26.8530,80.9450,1\n",
            )
        elif not missing_file:
            z.writestr(
                "stops.txt",
                "stop_id,stop_name,stop_lat,stop_lon,location_type\n"
                "ST_1,Charbagh Metro,26.8324,80.9220,1\n"
                "ST_2,Hazratganj Metro,26.8530,80.9450,1\n"
                "ST_3,Munshi Pulia Metro,26.8890,80.9980,1\n",
            )

        # routes.txt
        z.writestr(
            "routes.txt",
            "route_id,agency_id,route_short_name,route_long_name,route_type,route_color\n"
            "RED_LINE,UPMRC,Red Line,CCS Airport to Munshi Pulia,1,#dc2626\n",
        )

        # calendar.txt
        z.writestr(
            "calendar.txt",
            "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\n"
            "SRV_DAILY,1,1,1,1,1,1,1,20260101,20261231\n",
        )

        # calendar_dates.txt (exception)
        z.writestr(
            "calendar_dates.txt",
            "service_id,date,exception_type\n"
            "SRV_DAILY,20261002,1\n",
        )

        # trips.txt
        route_ref = "NON_EXISTENT_ROUTE" if corrupt_foreign_keys else "RED_LINE"
        z.writestr(
            "trips.txt",
            f"trip_id,route_id,service_id,trip_headsign,direction_id\n"
            f"TRIP_001,{route_ref},SRV_DAILY,Munshi Pulia,0\n"
            f"TRIP_NIGHT,{route_ref},SRV_DAILY,Munshi Pulia Late Night,0\n",
        )

        # stop_times.txt
        if inverted_times:
            # Arrival time at ST_2 is earlier than ST_1 departure (time travel error)
            z.writestr(
                "stop_times.txt",
                "trip_id,arrival_time,departure_time,stop_id,stop_sequence\n"
                "TRIP_001,08:00:00,08:00:30,ST_1,1\n"
                "TRIP_001,07:45:00,07:45:30,ST_2,2\n",
            )
        else:
            night_times = (
                "TRIP_NIGHT,24:10:00,24:10:30,ST_1,1\n"
                "TRIP_NIGHT,24:25:00,24:25:30,ST_2,2\n"
                "TRIP_NIGHT,24:45:00,24:45:30,ST_3,3\n"
                if include_overnight
                else ""
            )
            z.writestr(
                "stop_times.txt",
                "trip_id,arrival_time,departure_time,stop_id,stop_sequence\n"
                "TRIP_001,08:00:00,08:00:30,ST_1,1\n"
                "TRIP_001,08:15:00,08:15:30,ST_2,2\n"
                "TRIP_001,08:35:00,08:35:30,ST_3,3\n"
                + night_times,
            )

        # transfers.txt
        z.writestr(
            "transfers.txt",
            "from_stop_id,to_stop_id,transfer_type,min_transfer_time\n"
            "ST_1,ST_2,2,300\n",
        )

    buf.seek(0)
    return buf.getvalue()


# ============================================================================
# 2. GTFS Static Validation Tests
# ============================================================================

def test_validator_accepts_valid_feed():
    """Ensures a compliant GTFS feed passes all validation checks."""
    importer = GTFSStaticImporter(enforce_lucknow_bounds=True)
    zip_bytes = create_mock_gtfs_zip()
    tables = importer.read_feed_source(zip_bytes)
    result = importer.validator.validate_feed(tables)

    assert result.is_valid is True
    assert len(result.errors) == 0
    assert result.record_counts["stops.txt"] == 3
    assert result.record_counts["routes.txt"] == 1


def test_validator_rejects_missing_required_file():
    """Ensures missing required file (e.g. stops.txt) causes validation rejection."""
    importer = GTFSStaticImporter()
    zip_bytes = create_mock_gtfs_zip(missing_file=True)
    tables = importer.read_feed_source(zip_bytes)
    result = importer.validator.validate_feed(tables)

    assert result.is_valid is False
    assert any("Missing required GTFS file: 'stops.txt'" in e for e in result.errors)


def test_validator_rejects_invalid_coordinates():
    """Ensures out-of-range coordinates (e.g. lat=120.5) trigger validation errors."""
    importer = GTFSStaticImporter()
    zip_bytes = create_mock_gtfs_zip(corrupt_stops=True)
    tables = importer.read_feed_source(zip_bytes)
    result = importer.validator.validate_feed(tables)

    assert result.is_valid is False
    assert any("Latitude 120.5 out of range" in e for e in result.errors)


def test_validator_rejects_broken_foreign_keys():
    """Ensures referential integrity failures (trip -> invalid route) are caught."""
    importer = GTFSStaticImporter()
    zip_bytes = create_mock_gtfs_zip(corrupt_foreign_keys=True)
    tables = importer.read_feed_source(zip_bytes)
    result = importer.validator.validate_feed(tables)

    assert result.is_valid is False
    assert any("Foreign key violation - route_id 'NON_EXISTENT_ROUTE'" in e for e in result.errors)


def test_validator_rejects_inverted_timeline():
    """Ensures time inversion (arrival earlier than prior departure) triggers validation errors."""
    importer = GTFSStaticImporter()
    zip_bytes = create_mock_gtfs_zip(inverted_times=True)
    tables = importer.read_feed_source(zip_bytes)
    result = importer.validator.validate_feed(tables)

    assert result.is_valid is False
    assert any("time travel" in e.lower() for e in result.errors)


# ============================================================================
# 3. Transactional Ingestion & Rollback Tests
# ============================================================================

def test_transactional_import_success():
    """Tests successful transactional ingestion of valid GTFS feed with overnight schedule."""
    importer = GTFSStaticImporter()
    zip_bytes = create_mock_gtfs_zip(include_overnight=True)

    dataset_id = "TEST-UPMRC-V1"
    success, log, val_res = importer.import_feed(
        source=zip_bytes,
        dataset_id=dataset_id,
        agency_id="UPMRC",
        dataset_name="UPMRC Lucknow Metro Red Line Test Feed",
        source_name="UPMRC_OFFICIAL_PORTAL",
        source_type=DataProvenance.OFFICIAL_STATIC.value,
        verification_status="VERIFIED",
        is_simulated=False,
    )

    assert success is True
    assert log.status in ("SUCCESS", "WARNING")
    assert log.records_imported > 0
    assert log.records_rejected == 0

    # Verify database persistence
    db = SessionLocal()
    try:
        dataset = db.query(TransitDatasetDB).filter(TransitDatasetDB.dataset_id == dataset_id).first()
        assert dataset is not None
        assert dataset.agency_id == "UPMRC"
        assert dataset.verification_status == "VERIFIED"
        assert dataset.is_simulated is False

        # Verify Overnight Trip was preserved
        night_st = (
            db.query(TransitStopTimeDB)
            .filter(TransitStopTimeDB.dataset_id == dataset_id, TransitStopTimeDB.trip_id == "TRIP_NIGHT")
            .all()
        )
        assert len(night_st) == 3
        # Check arrival_time_secs > 86400 (midnight = 86400s)
        assert night_st[0].arrival_time_secs == 24 * 3600 + 10 * 60  # 87000s
        assert night_st[0].arrival_time == "24:10:00"
    finally:
        db.close()


def test_transactional_rollback_preserves_clean_state():
    """
    Critical Safety Check:
    A malformed feed must be completely rejected without partially inserting records
    or corrupting any pre-existing valid dataset.
    """
    importer = GTFSStaticImporter()

    # 1. First import a valid dataset
    valid_zip = create_mock_gtfs_zip()
    good_id = "VALID-STABLE-DATASET"
    s1, _, _ = importer.import_feed(
        source=valid_zip,
        dataset_id=good_id,
        agency_id="UPMRC",
        dataset_name="Stable Dataset",
        source_name="UPMRC_PORTAL",
        source_type=DataProvenance.OFFICIAL_STATIC.value,
        verification_status="VERIFIED",
        is_simulated=False,
    )
    assert s1 is True

    db = SessionLocal()
    pre_count_stops = db.query(TransitStopDB).filter(TransitStopDB.dataset_id == good_id).count()
    db.close()
    assert pre_count_stops == 3

    # 2. Attempt to import an invalid feed with corrupt foreign keys
    bad_zip = create_mock_gtfs_zip(corrupt_foreign_keys=True)
    bad_id = "BAD-CORRUPT-FEED"
    s2, log2, val2 = importer.import_feed(
        source=bad_zip,
        dataset_id=bad_id,
        agency_id="UPMRC",
        dataset_name="Corrupt Dataset",
        source_name="BAD_SOURCE",
        strict_validation=True,
    )
    assert s2 is False
    assert log2.status == "FAILED"
    assert val2.is_valid is False

    # 3. Verify that bad dataset inserted ZERO rows
    db = SessionLocal()
    try:
        bad_stops = db.query(TransitStopDB).filter(TransitStopDB.dataset_id == bad_id).count()
        bad_trips = db.query(TransitTripDB).filter(TransitTripDB.dataset_id == bad_id).count()
        assert bad_stops == 0
        assert bad_trips == 0

        # Verify that original good dataset remains 100% intact
        post_count_stops = db.query(TransitStopDB).filter(TransitStopDB.dataset_id == good_id).count()
        assert post_count_stops == pre_count_stops
    finally:
        db.close()


# ============================================================================
# 4. Strict Production vs. Demo Isolation Tests
# ============================================================================

def test_production_vs_demo_dataset_isolation():
    """
    Non-negotiable requirement:
    Production queries must ONLY use verified official data.
    Simulated demo datasets and unverified datasets must be strictly excluded.
    """
    mgr = TransitDatasetManager()
    db = SessionLocal()
    try:
        # Create 3 distinct datasets
        prod_ds = TransitDatasetDB(
            dataset_id="DS-PROD-OFFICIAL",
            agency_id="LCTSL",
            dataset_name="Official LCTSL Static Feed",
            source_name="LCTSL_PORTAL",
            source_type=DataProvenance.OFFICIAL_STATIC.value,
            verification_status="VERIFIED",
            is_simulated=False,
            total_routes=1,
            total_stops=8,
            total_trips=10,
        )
        sim_ds = TransitDatasetDB(
            dataset_id="DS-DEMO-SIMULATED",
            agency_id="RATHNITI_DEMO",
            dataset_name="Prototype Simulated Fleet RTH-101..105",
            source_name="SYNTHETIC_TICKER",
            source_type=DataProvenance.SIMULATED.value,
            verification_status="DEMO_ONLY",
            is_simulated=True,
            total_routes=3,
            total_stops=14,
            total_trips=5,
        )
        unverified_ds = TransitDatasetDB(
            dataset_id="DS-UNVERIFIED-DRAFT",
            agency_id="THIRD_PARTY",
            dataset_name="Unverified Third Party Transit Feed",
            source_name="UNCONFIRMED_API",
            source_type=DataProvenance.OFFICIAL_STATIC.value,
            verification_status="UNVERIFIED",
            is_simulated=False,
            total_routes=2,
            total_stops=6,
            total_trips=4,
        )

        db.merge(prod_ds)
        db.merge(sim_ds)
        db.merge(unverified_ds)

        # Attach a route to each dataset
        db.merge(
            TransitRouteDB(
                route_id="R-PROD-101",
                agency_id="LCTSL",
                route_short_name="101",
                route_name="Charbagh to BBD",
                transport_mode=TransportMode.BUS.value,
                is_simulated=False,
                source_type=DataProvenance.OFFICIAL_STATIC.value,
                dataset_id="DS-PROD-OFFICIAL",
            )
        )
        db.merge(
            TransitRouteDB(
                route_id="R-SIM-101",
                agency_id="RATHNITI_DEMO",
                route_short_name="SIM-1",
                route_name="Corridor 1 Demo",
                transport_mode=TransportMode.BUS.value,
                is_simulated=True,
                source_type=DataProvenance.SIMULATED.value,
                dataset_id="DS-DEMO-SIMULATED",
            )
        )
        db.merge(
            TransitRouteDB(
                route_id="R-UNV-200",
                agency_id="THIRD_PARTY",
                route_short_name="UNV",
                route_name="Unverified Route",
                transport_mode=TransportMode.BUS.value,
                is_simulated=False,
                source_type=DataProvenance.OFFICIAL_STATIC.value,
                dataset_id="DS-UNVERIFIED-DRAFT",
            )
        )
        db.commit()

        # 1. Eligibility Check
        assert mgr.is_production_eligible(prod_ds) is True
        assert mgr.is_production_eligible(sim_ds) is False
        assert mgr.is_production_eligible(unverified_ds) is False

        # 2. Production Dataset Scoping
        prod_eligible_ids = mgr.get_eligible_dataset_ids(mode="PRODUCTION")
        assert "DS-PROD-OFFICIAL" in prod_eligible_ids
        assert "DS-DEMO-SIMULATED" not in prod_eligible_ids
        assert "DS-UNVERIFIED-DRAFT" not in prod_eligible_ids

        # 3. Route Filtering
        prod_routes = mgr.get_routes(mode="PRODUCTION")
        prod_route_ids = [r.route_id for r in prod_routes]
        assert "R-PROD-101" in prod_route_ids
        assert "R-SIM-101" not in prod_route_ids
        assert "R-UNV-200" not in prod_route_ids

        # 4. Demo Scoping allows demo datasets
        demo_eligible_ids = mgr.get_eligible_dataset_ids(mode="DEMO")
        assert "DS-DEMO-SIMULATED" in demo_eligible_ids

    finally:
        db.close()


def test_no_fallback_to_demo_when_production_empty():
    """
    Verifies that when no production datasets exist, the dataset manager
    returns an empty list rather than falling back to simulated data.
    """
    mgr = TransitDatasetManager()
    db = SessionLocal()
    try:
        # Delete any production eligible datasets
        db.query(TransitDatasetDB).filter(
            TransitDatasetDB.is_simulated.is_(False),
            TransitDatasetDB.verification_status == "VERIFIED",
        ).delete()
        db.commit()

        # Query production routes
        prod_routes = mgr.get_routes(mode="PRODUCTION")
        # Must be completely empty, NEVER falling back to simulated demo routes
        assert len(prod_routes) == 0
        assert not any(r.is_simulated for r in prod_routes)
    finally:
        db.close()
