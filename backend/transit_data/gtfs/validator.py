"""
GTFS Static Dataset Validation Engine.
Performs comprehensive structural, referential, geographic, and temporal integrity checks.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Set, Any, Optional
from backend.transit_data.constants import LUCKNOW_BOUNDS
from backend.transit_data.gtfs.parser import parse_gtfs_time, parse_gtfs_date


@dataclass
class GTFSValidationResult:
    is_valid: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    record_counts: Dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "record_counts": self.record_counts,
        }


class GTFSStaticValidator:
    """
    Validates in-memory parsed GTFS feeds before staging or committing to SQLite.
    Adheres strictly to the official GTFS specification and Lucknow geographic bounds.
    """

    REQUIRED_FILES = {
        "agency.txt",
        "stops.txt",
        "routes.txt",
        "trips.txt",
        "stop_times.txt",
    }

    REQUIRED_COLUMNS = {
        "agency.txt": {"agency_id", "agency_name", "agency_url", "agency_timezone"},
        "stops.txt": {"stop_id", "stop_name", "stop_lat", "stop_lon"},
        "routes.txt": {"route_id", "route_short_name", "route_long_name", "route_type"},
        "trips.txt": {"trip_id", "route_id", "service_id"},
        "stop_times.txt": {"trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"},
    }

    def __init__(self, enforce_lucknow_bounds: bool = False):
        self.enforce_lucknow_bounds = enforce_lucknow_bounds

    def validate_feed(self, tables: Dict[str, List[Dict[str, str]]]) -> GTFSValidationResult:
        """
        Validates all tables in the feed.
        tables is a dict mapping filename (e.g. 'stops.txt') to list of row dicts.
        """
        errors: List[str] = []
        warnings: List[str] = []
        counts: Dict[str, int] = {k: len(v) for k, v in tables.items()}

        # 1. Required Files Presence
        for req_file in self.REQUIRED_FILES:
            if req_file not in tables or len(tables[req_file]) == 0:
                errors.append(f"Missing required GTFS file: '{req_file}' or file is empty.")

        # At least one of calendar.txt or calendar_dates.txt must exist
        has_calendar = "calendar.txt" in tables and len(tables["calendar.txt"]) > 0
        has_calendar_dates = "calendar_dates.txt" in tables and len(tables["calendar_dates.txt"]) > 0
        if not has_calendar and not has_calendar_dates:
            errors.append("GTFS feed must provide at least one of 'calendar.txt' or 'calendar_dates.txt'.")

        if errors:
            return GTFSValidationResult(is_valid=False, errors=errors, warnings=warnings, record_counts=counts)

        # 2. Required Columns Validation
        for filename, req_cols in self.REQUIRED_COLUMNS.items():
            if filename in tables and len(tables[filename]) > 0:
                sample_row = tables[filename][0]
                missing_cols = req_cols - set(sample_row.keys())
                if missing_cols:
                    errors.append(f"File '{filename}' missing required columns: {sorted(list(missing_cols))}")

        if errors:
            return GTFSValidationResult(is_valid=False, errors=errors, warnings=warnings, record_counts=counts)

        # 3. Agency Table & Duplicate Keys
        agency_ids: Set[str] = set()
        for idx, row in enumerate(tables["agency.txt"]):
            a_id = row.get("agency_id", "").strip()
            if not a_id:
                errors.append(f"agency.txt row {idx+1}: agency_id cannot be blank.")
            elif a_id in agency_ids:
                errors.append(f"agency.txt: Duplicate agency_id '{a_id}' at row {idx+1}.")
            else:
                agency_ids.add(a_id)

        # 4. Stops Table (Coordinates, Primary Keys, Parent Stations)
        stop_ids: Set[str] = set()
        for idx, row in enumerate(tables["stops.txt"]):
            s_id = row.get("stop_id", "").strip()
            if not s_id:
                errors.append(f"stops.txt row {idx+1}: stop_id cannot be blank.")
            elif s_id in stop_ids:
                errors.append(f"stops.txt: Duplicate stop_id '{s_id}' at row {idx+1}.")
            else:
                stop_ids.add(s_id)

            # Coordinates validation
            try:
                lat = float(row.get("stop_lat", "nan"))
                lon = float(row.get("stop_lon", "nan"))
            except ValueError:
                errors.append(f"stops.txt row {idx+1} ('{s_id}'): Coordinates must be valid floating point numbers.")
                continue

            if not (-90.0 <= lat <= 90.0):
                errors.append(f"stops.txt row {idx+1} ('{s_id}'): Latitude {lat} out of range [-90.0, 90.0].")
            if not (-180.0 <= lon <= 180.0):
                errors.append(f"stops.txt row {idx+1} ('{s_id}'): Longitude {lon} out of range [-180.0, 180.0].")

            # Lucknow geographic boundary check
            in_bounds = (
                LUCKNOW_BOUNDS["min_lat"] <= lat <= LUCKNOW_BOUNDS["max_lat"]
                and LUCKNOW_BOUNDS["min_lon"] <= lon <= LUCKNOW_BOUNDS["max_lon"]
            )
            if not in_bounds:
                msg = f"Stop '{s_id}' coordinates ({lat}, {lon}) are outside the official Lucknow metropolitan bounds."
                if self.enforce_lucknow_bounds:
                    errors.append(msg)
                else:
                    warnings.append(msg)

        # Validate parent stations if present
        for idx, row in enumerate(tables["stops.txt"]):
            parent = row.get("parent_station", "").strip()
            if parent and parent not in stop_ids:
                errors.append(f"stops.txt row {idx+1}: parent_station '{parent}' does not exist in stops.txt.")

        # 5. Routes Table & Agency Foreign Key
        route_ids: Set[str] = set()
        for idx, row in enumerate(tables["routes.txt"]):
            r_id = row.get("route_id", "").strip()
            if not r_id:
                errors.append(f"routes.txt row {idx+1}: route_id cannot be blank.")
            elif r_id in route_ids:
                errors.append(f"routes.txt: Duplicate route_id '{r_id}' at row {idx+1}.")
            else:
                route_ids.add(r_id)

            a_id = row.get("agency_id", "").strip()
            # If agency_id omitted in routes.txt, allowed only if exactly one agency in agency.txt
            if not a_id and len(agency_ids) == 1:
                pass
            elif a_id not in agency_ids:
                errors.append(f"routes.txt row {idx+1} ('{r_id}'): Foreign key violation - agency_id '{a_id}' does not exist.")

        # 6. Service Calendars & Calendar Dates
        service_ids: Set[str] = set()
        if "calendar.txt" in tables:
            for idx, row in enumerate(tables["calendar.txt"]):
                s_id = row.get("service_id", "").strip()
                if not s_id:
                    errors.append(f"calendar.txt row {idx+1}: service_id cannot be blank.")
                elif s_id in service_ids:
                    errors.append(f"calendar.txt: Duplicate service_id '{s_id}' at row {idx+1}.")
                else:
                    service_ids.add(s_id)

                # Validate start_date and end_date
                try:
                    s_date = parse_gtfs_date(row.get("start_date", ""))
                    e_date = parse_gtfs_date(row.get("end_date", ""))
                    if int(s_date) > int(e_date):
                        errors.append(f"calendar.txt row {idx+1} ('{s_id}'): start_date '{s_date}' is after end_date '{e_date}'.")
                except ValueError as e:
                    errors.append(f"calendar.txt row {idx+1} ('{s_id}'): Date parsing error: {e}")

        if "calendar_dates.txt" in tables:
            for idx, row in enumerate(tables["calendar_dates.txt"]):
                s_id = row.get("service_id", "").strip()
                if not s_id:
                    errors.append(f"calendar_dates.txt row {idx+1}: service_id cannot be blank.")
                service_ids.add(s_id)

                try:
                    parse_gtfs_date(row.get("date", ""))
                except ValueError as e:
                    errors.append(f"calendar_dates.txt row {idx+1}: {e}")

                ex_type = row.get("exception_type", "").strip()
                if ex_type not in ("1", "2"):
                    errors.append(f"calendar_dates.txt row {idx+1}: exception_type must be 1 (added) or 2 (removed), got '{ex_type}'.")

        # 7. Trips Table (Route & Service Foreign Keys)
        trip_ids: Set[str] = set()
        for idx, row in enumerate(tables["trips.txt"]):
            t_id = row.get("trip_id", "").strip()
            if not t_id:
                errors.append(f"trips.txt row {idx+1}: trip_id cannot be blank.")
            elif t_id in trip_ids:
                errors.append(f"trips.txt: Duplicate trip_id '{t_id}' at row {idx+1}.")
            else:
                trip_ids.add(t_id)

            r_id = row.get("route_id", "").strip()
            if r_id not in route_ids:
                errors.append(f"trips.txt row {idx+1} ('{t_id}'): Foreign key violation - route_id '{r_id}' does not exist in routes.txt.")

            srv_id = row.get("service_id", "").strip()
            if srv_id not in service_ids:
                errors.append(f"trips.txt row {idx+1} ('{t_id}'): Foreign key violation - service_id '{srv_id}' does not exist in calendar or calendar_dates.")

        # 8. Stop Times Table (Temporal validation, sequence monotonicity, stop references)
        trip_stop_sequences: Dict[str, List[Dict[str, Any]]] = {}
        for idx, row in enumerate(tables["stop_times.txt"]):
            t_id = row.get("trip_id", "").strip()
            s_id = row.get("stop_id", "").strip()

            if t_id not in trip_ids:
                errors.append(f"stop_times.txt row {idx+1}: Foreign key violation - trip_id '{t_id}' not found in trips.txt.")
            if s_id not in stop_ids:
                errors.append(f"stop_times.txt row {idx+1}: Foreign key violation - stop_id '{s_id}' not found in stops.txt.")

            try:
                seq = int(row.get("stop_sequence", "-1"))
                if seq < 0:
                    errors.append(f"stop_times.txt row {idx+1}: stop_sequence must be non-negative integer, got {seq}.")
            except ValueError:
                errors.append(f"stop_times.txt row {idx+1}: Non-integer stop_sequence.")
                seq = -1

            arr_str = row.get("arrival_time", "").strip()
            dep_str = row.get("departure_time", "").strip()

            try:
                arr_secs, norm_arr = parse_gtfs_time(arr_str)
                dep_secs, norm_dep = parse_gtfs_time(dep_str)

                if dep_secs < arr_secs:
                    errors.append(f"stop_times.txt row {idx+1} (trip '{t_id}'): departure_time ({dep_str}) is earlier than arrival_time ({arr_str}).")
            except ValueError as e:
                errors.append(f"stop_times.txt row {idx+1} (trip '{t_id}'): Invalid time format: {e}")
                arr_secs, dep_secs = 0, 0

            if t_id not in trip_stop_sequences:
                trip_stop_sequences[t_id] = []
            trip_stop_sequences[t_id].append({
                "row_idx": idx + 1,
                "sequence": seq,
                "arr_secs": arr_secs,
                "dep_secs": dep_secs,
                "stop_id": s_id,
            })

        # Check sequence monotonicity and time progression per trip
        for t_id, st_list in trip_stop_sequences.items():
            st_list.sort(key=lambda x: x["sequence"])
            seen_seqs = set()
            last_dep = -1

            for item in st_list:
                s = item["sequence"]
                if s in seen_seqs:
                    errors.append(f"trip '{t_id}': Duplicate stop_sequence {s} found.")
                seen_seqs.add(s)

                if item["arr_secs"] < last_dep:
                    errors.append(
                        f"trip '{t_id}': Arrival time {item['arr_secs']}s at sequence {s} "
                        f"is earlier than previous stop departure time {last_dep}s (time travel)."
                    )
                last_dep = item["dep_secs"]

        # 9. Transfers Table (if present)
        if "transfers.txt" in tables:
            for idx, row in enumerate(tables["transfers.txt"]):
                from_id = row.get("from_stop_id", "").strip()
                to_id = row.get("to_stop_id", "").strip()
                if from_id not in stop_ids:
                    errors.append(f"transfers.txt row {idx+1}: from_stop_id '{from_id}' not found in stops.txt.")
                if to_id not in stop_ids:
                    errors.append(f"transfers.txt row {idx+1}: to_stop_id '{to_id}' not found in stops.txt.")

        is_valid = len(errors) == 0
        return GTFSValidationResult(
            is_valid=is_valid,
            errors=errors,
            warnings=warnings,
            record_counts=counts,
        )
