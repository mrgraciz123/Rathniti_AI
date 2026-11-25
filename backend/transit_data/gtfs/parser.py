"""
GTFS Temporal & Geospatial Value Parsers.
Handles GTFS service days exceeding 24:00 (e.g. 24:15:00 or 25:30:00).
"""

import re
from datetime import datetime
from typing import Tuple, Optional


def parse_gtfs_time(time_str: str) -> Tuple[int, str]:
    """
    Parses a GTFS time string (HH:MM:SS or H:MM:SS) into seconds from service day midnight.
    Crucially supports and preserves hours >= 24 (e.g., '24:15:00' -> 87300s, '25:30:00' -> 91800s).
    
    Returns:
        (total_seconds, normalized_hh_mm_ss_string)
        
    Raises:
        ValueError if the format is invalid or minutes/seconds exceed 59.
    """
    if not time_str or not isinstance(time_str, str):
        raise ValueError(f"Invalid time value: {time_str}")
        
    parts = time_str.strip().split(":")
    if len(parts) not in (2, 3):
        raise ValueError(f"Time '{time_str}' does not match H:MM or H:MM:SS format.")
        
    try:
        hours = int(parts[0])
        minutes = int(parts[1])
        seconds = int(parts[2]) if len(parts) == 3 else 0
    except ValueError:
        raise ValueError(f"Non-numeric values in time string: '{time_str}'")

    if hours < 0:
        raise ValueError(f"Hours cannot be negative: {hours}")
    if not (0 <= minutes < 60):
        raise ValueError(f"Minutes out of range (0-59): {minutes}")
    if not (0 <= seconds < 60):
        raise ValueError(f"Seconds out of range (0-59): {seconds}")

    total_secs = (hours * 3600) + (minutes * 60) + seconds
    normalized_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    return total_secs, normalized_str


def seconds_to_gtfs_time(seconds: int) -> str:
    """
    Converts total seconds from service day midnight into a GTFS time string.
    Preserves hours >= 24.
    """
    if seconds < 0:
        raise ValueError(f"Seconds cannot be negative: {seconds}")
    hours = seconds // 3600
    rem = seconds % 3600
    minutes = rem // 60
    secs = rem % 60
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def parse_gtfs_date(date_str: str) -> str:
    """
    Parses and validates a GTFS date string in 'YYYYMMDD' format.
    
    Returns:
        Validated date string in 'YYYYMMDD' format.
    Raises:
        ValueError if date format is invalid or represents an invalid calendar day.
    """
    if not date_str or not isinstance(date_str, str):
        raise ValueError(f"Invalid date value: {date_str}")
    cleaned = date_str.strip()
    if not re.match(r"^\d{8}$", cleaned):
        raise ValueError(f"Date '{cleaned}' must be exactly 8 digits in YYYYMMDD format.")
        
    # Validate calendar validity
    try:
        datetime.strptime(cleaned, "%Y%m%d")
    except ValueError as e:
        raise ValueError(f"Date '{cleaned}' is not a valid calendar date: {e}")
        
    return cleaned
