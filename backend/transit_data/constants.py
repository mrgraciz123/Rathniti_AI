"""
Constants and Enums for the Lucknow Transport Data Exchange (LTDE).
"""

from enum import Enum, IntEnum
from typing import Dict, Any

# Lucknow Metropolitan Bounding Box for Coordinate Validation
LUCKNOW_BOUNDS: Dict[str, float] = {
    "min_lat": 26.60,
    "max_lat": 27.20,
    "min_lon": 80.70,
    "max_lon": 81.30,
}


class TransportMode(IntEnum):
    """GTFS Standard Route Types (extended for Indian urban mobility context)."""
    TRAM = 0
    METRO = 1       # Subway / Metro (e.g. UPMRC Red Line)
    RAIL = 2        # Intercity / Commuter Rail (e.g. Northern Railway)
    BUS = 3         # City bus (e.g. LCTSL / Chalo)
    FERRY = 4
    CABLE_TRAM = 5
    AERIAL_LIFT = 6
    FUNICULAR = 7
    TROLLEYBUS = 11
    MONORAIL = 12


class LocationType(IntEnum):
    """GTFS location_type values."""
    STOP = 0            # Platform / roadside stop
    STATION = 1         # Physical station complex (contains platforms/entrances)
    ENTRANCE_EXIT = 2   # Passenger access entrance / exit
    GENERIC_NODE = 3    # Pathway node
    BOARDING_AREA = 4   # Specific boarding berth


class TransferType(IntEnum):
    """GTFS transfers.txt transfer_type values."""
    RECOMMENDED = 0     # Recommended transfer point
    TIMED = 1           # Timed transfer (departing vehicle waits)
    MIN_TIME = 2        # Requires minimum transfer time
    NOT_POSSIBLE = 3    # Transfer not possible between these stops


class WheelchairAccessibility(IntEnum):
    """GTFS accessibility status."""
    NO_INFO = 0
    ACCESSIBLE = 1
    NOT_ACCESSIBLE = 2


class DataProvenance(str, Enum):
    """Strict data classification for all imported transit entities."""
    OFFICIAL_STATIC = "OFFICIAL_STATIC"      # Published official timetables (e.g. UPMRC portal, LCTSL)
    AUTHORIZED_LIVE = "AUTHORIZED_LIVE"      # Authorized Chalo/LCTSL live GPS telemetry stream
    MANUAL_VERIFIED = "MANUAL_VERIFIED"      # Field-surveyed / manually verified ground truth
    SIMULATED = "SIMULATED"                  # Synthetic demo fleet (e.g. RTH-101 to RTH-105)
