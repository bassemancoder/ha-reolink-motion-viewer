"""Parsing of the requested date range into NVR search bounds.

The NVR searches in its own local wall-clock time, so range bounds are treated as
naive local datetimes. A single search spans the whole range (reolink_aio handles
multi-day internally), so no per-day splitting is needed.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from . import constants as c


def _start_of_day(value: datetime) -> datetime:
    return value.replace(hour=0, minute=0, second=0, microsecond=0)


def _parse(value: str | None, fallback: datetime) -> datetime:
    if not value:
        return fallback
    text = value.strip().replace("Z", "")
    for parser in (datetime.fromisoformat, lambda v: datetime.strptime(v, c.ISO_DATE_FORMAT)):
        try:
            parsed = parser(text)
            return parsed.replace(tzinfo=None)
        except (ValueError, TypeError):
            continue
    return fallback


def _is_date_only(value: str | None) -> bool:
    if not value:
        return False
    try:
        datetime.strptime(value.strip(), c.ISO_DATE_FORMAT)
        return True
    except ValueError:
        return False


def resolve_range(from_value: str | None, to_value: str | None) -> tuple[datetime, datetime]:
    """Return (start, end) naive local datetimes, defaulting to the current day.

    A date-only `to` is treated as the whole inclusive day (end = next midnight).
    """
    now = datetime.now()
    start = _parse(from_value, _start_of_day(now))

    end = _parse(to_value, now)
    start_is_date = _is_date_only(from_value)
    end_is_date = _is_date_only(to_value)

    if end < start:
        start, end = end, start
        start_is_date, end_is_date = end_is_date, start_is_date
    if start_is_date:
        start = _start_of_day(start)
    if end_is_date:
        end = _start_of_day(end) + timedelta(days=1)
    max_end = start + timedelta(days=c.MAX_RANGE_DAYS)
    if end > max_end:
        end = max_end
    return start, end
