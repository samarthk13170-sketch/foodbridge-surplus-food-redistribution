"""India Standard Time (IST) and UTC conversion helpers.

User-entered wall-clock times are India Standard Time (Asia/Kolkata).
Timestamps are stored in UTC and displayed in IST.
"""

from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def to_utc(value: datetime) -> datetime:
    """Convert a datetime to timezone-aware UTC.

    A naive datetime is treated as IST wall-clock time.
    An aware datetime is converted unchanged in meaning.
    """
    if value.tzinfo is None:
        value = value.replace(tzinfo=IST)
    return value.astimezone(timezone.utc)


def to_ist_naive(value: datetime | None) -> datetime | None:
    """Convert a stored UTC datetime to a naive IST datetime for form inputs."""
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(IST).replace(tzinfo=None)


def format_ist(value: datetime | None) -> str:
    """Format a stored UTC datetime in IST for display."""
    if value is None:
        return "-"
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(IST).strftime("%d %b %Y, %I:%M %p")


def to_24_hour(hour: int, ampm: str) -> int:
    """Convert a 12-hour clock hour (1-12) with AM/PM to a 24-hour hour."""
    if ampm == "AM":
        return 0 if hour == 12 else hour
    return 12 if hour == 12 else hour + 12
