"""
Universal GTFS Static Importer with Transactional Integrity & Rollback.
Preserves GTFS service days exceeding 24:00.
Strictly isolates SIMULATED/UNVERIFIED datasets.
"""

import os
import csv
import json
import uuid
import zipfile
import io
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple, Union
from datetime import datetime, timezone

from backend.database import SessionLocal, get_current_iso_time
from backend.transit_data.constants import (
    DataProvenance,
    TransportMode,
    LocationType,
    TransferType,
    WheelchairAccessibility,
)
from backend.transit_data.models import (
    TransitAgencyDB,
    TransitStopDB,
    TransitRouteDB,
    ServiceCalendarDB,
    ServiceCalendarDateDB,
    TransitTripDB,
    TransitStopTimeDB,
    TransitTransferDB,
    TransitShapeDB,
    TransitDatasetDB,
    DatasetImportLogDB,
)
from backend.transit_data.gtfs.parser import (
    parse_gtfs_time,
    parse_gtfs_date,
    seconds_to_gtfs_time,
)
from backend.transit_data.gtfs.validator import (
    GTFSStaticValidator,
    GTFSValidationResult,
)


class GTFSStaticImporter:
    """
    Parses, validates, and transactionally imports standard GTFS Static feeds.
    Guarantees atomic rollback on validation failure.
    """

    def __init__(self, enforce_lucknow_bounds: bool = False):
        self.validator = GTFSStaticValidator(enforce_lucknow_bounds=enforce_lucknow_bounds)

    def read_feed_source(self, source: Union[str, Path, bytes]) -> Dict[str, List[Dict[str, str]]]:
        """
        Reads CSV files from either:
        1. A folder path
        2. A zip archive file path
        3. Raw zip bytes in memory
        Returns a dictionary of filename -> list of row dicts.
        """
        tables: Dict[str, List[Dict[str, str]]] = {}

        if isinstance(source, bytes) or (isinstance(source, (str, Path)) and str(source).lower().endswith(".zip")):
            # Read from zip
            zip_obj = zipfile.ZipFile(io.BytesIO(source) if isinstance(source, bytes) else source)
            try:
                for file_info in zip_obj.infolist():
                    name = Path(file_info.filename).name
                    if name.endswith(".txt"):
                        with zip_obj.open(file_info) as f:
                            text = io.TextIOWrapper(f, encoding="utf-8-sig")
                            reader = csv.DictReader(text)
                            tables[name] = [
                                {k.strip(): (v.strip() if v else "") for k, v in row.items() if k is not None}
                                for row in reader
                            ]
            finally:
                zip_obj.close()
        elif isinstance(source, (str, Path)) and Path(source).is_dir():
            # Read from directory
            dir_path = Path(source)
            for path in dir_path.glob("*.txt"):
                name = path.name
                with open(path, mode="r", encoding="utf-8-sig") as f:
                    reader = csv.DictReader(f)
                    tables[name] = [
                        {k.strip(): (v.strip() if v else "") for k, v in row.items() if k is not None}
                        for row in reader
                    ]
        else:
            raise ValueError(f"Unsupported feed source: {source}. Must be directory path, .zip path, or bytes.")

        return tables

    def import_feed(
        self,
        source: Union[str, Path, bytes],
        dataset_id: str,
        agency_id: str,
        dataset_name: str,
        source_name: str,
        source_type: str = DataProvenance.OFFICIAL_STATIC.value,
        verification_status: str = "VERIFIED",
        is_simulated: bool = False,
        version: str = "1.0.0",
        valid_from: Optional[str] = None,
        valid_until: Optional[str] = None,
        strict_validation: bool = True,
    ) -> Tuple[bool, DatasetImportLogDB, GTFSValidationResult]:
        """
        Main transactional ingestion routine.
        If validation fails, rolls back completely without altering existing tables.
        """
        import_id = f"IMP-{uuid.uuid4().hex[:12].upper()}"
        started_at = get_current_iso_time()

        # 1. Read files into memory
        try:
            tables = self.read_feed_source(source)
        except Exception as e:
            failed_log = DatasetImportLogDB(
                import_id=import_id,
                dataset_id=dataset_id,
                status="FAILED",
                started_at=started_at,
                completed_at=get_current_iso_time(),
                records_imported=0,
                records_rejected=0,
                summary_json=json.dumps({"error": f"Failed reading feed: {str(e)}"}),
            )
            val_res = GTFSValidationResult(is_valid=False, errors=[str(e)])
            return False, failed_log, val_res

        # 2. Run Comprehensive Validation
        val_result = self.validator.validate_feed(tables)

        if not val_result.is_valid and strict_validation:
            total_records = sum(len(rows) for rows in tables.values())
            summary = {
                "errors": val_result.errors,
                "warnings": val_result.warnings,
                "record_counts": val_result.record_counts,
            }
            failed_log = DatasetImportLogDB(
                import_id=import_id,
                dataset_id=dataset_id,
                status="FAILED",
                started_at=started_at,
                completed_at=get_current_iso_time(),
                records_imported=0,
                records_rejected=total_records,
                summary_json=json.dumps(summary),
            )
            # Store log in DB for auditing
            db = SessionLocal()
            try:
                db.add(failed_log)
                db.commit()
                db.refresh(failed_log)
                db.expunge(failed_log)
            except Exception:
                db.rollback()
            finally:
                db.close()

            return False, failed_log, val_result

        # 3. Transactional Database Insertion
        db = SessionLocal()
        records_imported_count = 0
        try:
            # Atomic Purge of existing records for this specific dataset_id
            db.query(TransitStopTimeDB).filter(TransitStopTimeDB.dataset_id == dataset_id).delete()
            db.query(TransitTripDB).filter(TransitTripDB.dataset_id == dataset_id).delete()
            db.query(TransitRouteDB).filter(TransitRouteDB.dataset_id == dataset_id).delete()
            db.query(TransitStopDB).filter(TransitStopDB.dataset_id == dataset_id).delete()
            db.query(TransitAgencyDB).filter(TransitAgencyDB.dataset_id == dataset_id).delete()
            db.query(ServiceCalendarDB).filter(ServiceCalendarDB.dataset_id == dataset_id).delete()
            db.query(ServiceCalendarDateDB).filter(ServiceCalendarDateDB.dataset_id == dataset_id).delete()
            db.query(TransitTransferDB).filter(TransitTransferDB.dataset_id == dataset_id).delete()
            db.query(TransitShapeDB).filter(TransitShapeDB.dataset_id == dataset_id).delete()

            # Insert Agencies
            if "agency.txt" in tables:
                for row in tables["agency.txt"]:
                    db.add(
                        TransitAgencyDB(
                            agency_id=row["agency_id"],
                            agency_name=row["agency_name"],
                            agency_url=row["agency_url"],
                            agency_type=row.get("agency_type", "BUS"),
                            agency_timezone=row.get("agency_timezone", "Asia/Kolkata"),
                            agency_lang=row.get("agency_lang", "en"),
                            agency_phone=row.get("agency_phone"),
                            agency_fare_url=row.get("agency_fare_url"),
                            source_type=source_type,
                            dataset_id=dataset_id,
                        )
                    )
                    records_imported_count += 1

            # Insert Stops
            if "stops.txt" in tables:
                for row in tables["stops.txt"]:
                    loc_type = int(row.get("location_type", "0") or "0")
                    wheelchair = int(row.get("wheelchair_boarding", "0") or "0")
                    db.add(
                        TransitStopDB(
                            stop_id=row["stop_id"],
                            agency_id=agency_id,
                            stop_code=row.get("stop_code"),
                            stop_name=row["stop_name"],
                            stop_desc=row.get("stop_desc"),
                            latitude=float(row["stop_lat"]),
                            longitude=float(row["stop_lon"]),
                            zone_id=row.get("zone_id"),
                            stop_url=row.get("stop_url"),
                            stop_type=loc_type,
                            parent_station=row.get("parent_station") or None,
                            wheelchair_boarding=wheelchair,
                            platform_code=row.get("platform_code"),
                            verification_status=verification_status,
                            is_simulated=is_simulated,
                            source_type=source_type,
                            dataset_id=dataset_id,
                        )
                    )
                    records_imported_count += 1

            # Insert Routes
            if "routes.txt" in tables:
                for row in tables["routes.txt"]:
                    r_type = int(row.get("route_type", "3") or "3")
                    db.add(
                        TransitRouteDB(
                            route_id=row["route_id"],
                            agency_id=row.get("agency_id") or agency_id,
                            route_short_name=row["route_short_name"],
                            route_name=row["route_long_name"],
                            route_desc=row.get("route_desc"),
                            transport_mode=r_type,
                            route_url=row.get("route_url"),
                            route_color=row.get("route_color", "#3b82f6"),
                            route_text_color=row.get("route_text_color", "#ffffff"),
                            is_simulated=is_simulated,
                            source_type=source_type,
                            dataset_id=dataset_id,
                        )
                    )
                    records_imported_count += 1

            # Insert Calendars
            if "calendar.txt" in tables:
                for row in tables["calendar.txt"]:
                    db.add(
                        ServiceCalendarDB(
                            service_id=row["service_id"],
                            monday=int(row.get("monday", "1") or "1"),
                            tuesday=int(row.get("tuesday", "1") or "1"),
                            wednesday=int(row.get("wednesday", "1") or "1"),
                            thursday=int(row.get("thursday", "1") or "1"),
                            friday=int(row.get("friday", "1") or "1"),
                            saturday=int(row.get("saturday", "1") or "1"),
                            sunday=int(row.get("sunday", "1") or "1"),
                            start_date=row["start_date"],
                            end_date=row["end_date"],
                            dataset_id=dataset_id,
                        )
                    )
                    records_imported_count += 1

            # Insert Calendar Dates
            if "calendar_dates.txt" in tables:
                for row in tables["calendar_dates.txt"]:
                    db.add(
                        ServiceCalendarDateDB(
                            service_id=row["service_id"],
                            date=row["date"],
                            exception_type=int(row["exception_type"]),
                            dataset_id=dataset_id,
                        )
                    )
                    records_imported_count += 1

            # Insert Trips
            if "trips.txt" in tables:
                for row in tables["trips.txt"]:
                    dir_id = int(row.get("direction_id", "0") or "0")
                    wheelchair = int(row.get("wheelchair_accessible", "0") or "0")
                    db.add(
                        TransitTripDB(
                            trip_id=row["trip_id"],
                            route_id=row["route_id"],
                            service_id=row["service_id"],
                            trip_headsign=row.get("trip_headsign"),
                            trip_short_name=row.get("trip_short_name"),
                            direction_id=dir_id,
                            block_id=row.get("block_id"),
                            shape_id=row.get("shape_id"),
                            wheelchair_accessible=wheelchair,
                            is_simulated=is_simulated,
                            source_type=source_type,
                            dataset_id=dataset_id,
                        )
                    )
                    records_imported_count += 1

            # Insert Stop Times (Preserving >24:00 times)
            if "stop_times.txt" in tables:
                for row in tables["stop_times.txt"]:
                    arr_secs, norm_arr = parse_gtfs_time(row["arrival_time"])
                    dep_secs, norm_dep = parse_gtfs_time(row["departure_time"])
                    db.add(
                        TransitStopTimeDB(
                            trip_id=row["trip_id"],
                            stop_id=row["stop_id"],
                            stop_sequence=int(row["stop_sequence"]),
                            arrival_time_secs=arr_secs,
                            departure_time_secs=dep_secs,
                            arrival_time=norm_arr,
                            departure_time=norm_dep,
                            stop_headsign=row.get("stop_headsign"),
                            pickup_type=int(row.get("pickup_type", "0") or "0"),
                            drop_off_type=int(row.get("drop_off_type", "0") or "0"),
                            shape_dist_traveled=float(row["shape_dist_traveled"]) if row.get("shape_dist_traveled") else None,
                            timepoint=int(row.get("timepoint", "1") or "1"),
                            dataset_id=dataset_id,
                        )
                    )
                    records_imported_count += 1

            # Insert Transfers
            if "transfers.txt" in tables:
                for row in tables["transfers.txt"]:
                    t_type = int(row.get("transfer_type", "2") or "2")
                    min_time = int(row.get("min_transfer_time", "120") or "120")
                    walk_m = float(row.get("walking_distance_m", "100.0") or "100.0")
                    db.add(
                        TransitTransferDB(
                            from_stop_id=row["from_stop_id"],
                            to_stop_id=row["to_stop_id"],
                            transfer_type=t_type,
                            minimum_transfer_time=min_time,
                            walking_distance_m=walk_m,
                            dataset_id=dataset_id,
                        )
                    )
                    records_imported_count += 1

            # Insert Shapes
            if "shapes.txt" in tables:
                for row in tables["shapes.txt"]:
                    db.add(
                        TransitShapeDB(
                            shape_id=row["shape_id"],
                            shape_pt_lat=float(row["shape_pt_lat"]),
                            shape_pt_lon=float(row["shape_pt_lon"]),
                            shape_pt_sequence=int(row["shape_pt_sequence"]),
                            shape_dist_traveled=float(row["shape_dist_traveled"]) if row.get("shape_dist_traveled") else None,
                            dataset_id=dataset_id,
                        )
                    )
                    records_imported_count += 1

            # Upsert Dataset Metadata
            total_routes = len(tables.get("routes.txt", []))
            total_stops = len(tables.get("stops.txt", []))
            total_trips = len(tables.get("trips.txt", []))

            dataset_row = db.query(TransitDatasetDB).filter(TransitDatasetDB.dataset_id == dataset_id).first()
            if not dataset_row:
                dataset_row = TransitDatasetDB(dataset_id=dataset_id)
                db.add(dataset_row)

            dataset_row.agency_id = agency_id
            dataset_row.dataset_name = dataset_name
            dataset_row.source_name = source_name
            dataset_row.source_type = source_type
            dataset_row.version = version
            dataset_row.valid_from = valid_from
            dataset_row.valid_until = valid_until
            dataset_row.verification_status = verification_status
            dataset_row.is_simulated = is_simulated
            dataset_row.imported_at = get_current_iso_time()
            dataset_row.total_routes = total_routes
            dataset_row.total_stops = total_stops
            dataset_row.total_trips = total_trips

            # Log Record
            status = "WARNING" if val_result.warnings else "SUCCESS"
            summary_dict = {
                "records_imported": records_imported_count,
                "routes": total_routes,
                "stops": total_stops,
                "trips": total_trips,
                "warnings": val_result.warnings,
            }
            log_record = DatasetImportLogDB(
                import_id=import_id,
                dataset_id=dataset_id,
                status=status,
                started_at=started_at,
                completed_at=get_current_iso_time(),
                records_imported=records_imported_count,
                records_rejected=0,
                summary_json=json.dumps(summary_dict),
            )
            db.add(log_record)

            db.commit()
            db.refresh(log_record)
            db.expunge(log_record)
            return True, log_record, val_result

        except Exception as e:
            db.rollback()
            summary_dict = {"exception": str(e), "rollback": True}
            failed_log = DatasetImportLogDB(
                import_id=import_id,
                dataset_id=dataset_id,
                status="FAILED",
                started_at=started_at,
                completed_at=get_current_iso_time(),
                records_imported=0,
                records_rejected=records_imported_count,
                summary_json=json.dumps(summary_dict),
            )
            try:
                db.add(failed_log)
                db.commit()
                db.refresh(failed_log)
                db.expunge(failed_log)
            except Exception:
                db.rollback()

            val_res = GTFSValidationResult(is_valid=False, errors=[str(e)])
            return False, failed_log, val_res
        finally:
            db.close()
