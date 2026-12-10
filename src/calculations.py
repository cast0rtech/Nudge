"""
Calculations module for ZeitTrack / Nudge.
Handles work hours calculation, lunch breaks, 9:00 morning break rules, and weekly aggregations.
"""

from datetime import datetime, date, timedelta
from typing import Dict, Any, Tuple, List, Optional

from src.i18n import tr

MORNING_BREAK_MINUTES = 30  # Fixed 30 minutes (media hora fija)

def parse_iso_datetime(dt_str: Optional[str]) -> Optional[datetime]:
    if not dt_str:
        return None
    try:
        # Handle formats like 2026-11-17T08:00:00 or with microseconds/Z
        clean_str = dt_str.replace("Z", "").split(".")[0]
        return datetime.fromisoformat(clean_str)
    except Exception:
        return None

def calculate_entry_durations(entry: Dict[str, Any]) -> Dict[str, Any]:
    """
    Given a time entry dict, calculates:
    - gross_minutes
    - lunch_break_minutes (customizable per person / per record, default 60 min)
    - morning_break_minutes (fixed 30 min if enabled, else 0 min)
    - total_break_minutes
    - net_minutes
    - formatted strings
    """
    dt_in = parse_iso_datetime(entry.get("clock_in"))
    dt_out = parse_iso_datetime(entry.get("clock_out"))

    lunch_break = int(entry.get("lunch_break_minutes") if entry.get("lunch_break_minutes") is not None else 60)
    morning_enabled = bool(entry.get("morning_break_enabled", 0))
    morning_break = MORNING_BREAK_MINUTES if morning_enabled else 0

    if not dt_in:
        return {
            "gross_minutes": 0,
            "lunch_break_minutes": lunch_break,
            "morning_break_minutes": morning_break,
            "morning_break_enabled": morning_enabled,
            "total_break_minutes": lunch_break + morning_break,
            "net_minutes": 0,
            "gross_str": "—",
            "net_str": "—",
            "net_hours_float": 0.0,
            "is_open": True
        }

    now = datetime.now()
    target_out = dt_out if dt_out else now
    gross_seconds = max(0, int((target_out - dt_in).total_seconds()))
    gross_minutes = gross_seconds // 60

    total_break = lunch_break + morning_break

    # If currently open and less time elapsed than total break, don't show negative
    # When completed, net is max(0, gross - total_break)
    net_minutes = max(0, gross_minutes - total_break) if gross_minutes >= total_break else 0

    return {
        "dt_in": dt_in,
        "dt_out": dt_out,
        "is_open": dt_out is None,
        "gross_minutes": gross_minutes,
        "lunch_break_minutes": lunch_break,
        "morning_break_minutes": morning_break,
        "morning_break_enabled": morning_enabled,
        "total_break_minutes": total_break,
        "net_minutes": net_minutes,
        "gross_str": format_minutes_hhmm(gross_minutes),
        "net_str": format_minutes_hhmm(net_minutes) if dt_out else f"{format_minutes_hhmm(net_minutes)} {tr('in_progress_suffix')}",
        "net_hours_float": round(net_minutes / 60.0, 2)
    }

def format_minutes_hhmm(minutes: int) -> str:
    h = minutes // 60
    m = minutes % 60
    return f"{h}h {m:02d}m"

def get_week_bounds(target_date: date) -> Tuple[date, date, int, int]:
    """
    Returns (monday_date, sunday_date, iso_year, iso_week) for a given date.
    """
    iso_year, iso_week, iso_day = target_date.isocalendar()
    monday = target_date - timedelta(days=iso_day - 1)
    sunday = monday + timedelta(days=6)
    return monday, sunday, iso_year, iso_week

def group_entries_by_employee_and_week(entries: List[Dict[str, Any]]) -> Dict[Tuple[int, int, int], List[Dict[str, Any]]]:
    """
    Groups entries by (employee_id, iso_year, iso_week).
    """
    grouped = {}
    for entry in entries:
        dt_in = parse_iso_datetime(entry.get("clock_in"))
        if not dt_in:
            continue
        emp_id = entry.get("employee_id")
        iso_year, iso_week, _ = dt_in.isocalendar()
        key = (emp_id, iso_year, iso_week)
        if key not in grouped:
            grouped[key] = []
        grouped[key].append(entry)
    return grouped
