"""Resolves the timezone used when talking to the NVR's VOD search.

The NVR matches VOD searches on wall-clock fields, so the UTC times carried by an
event id must be converted to the NVR's *local* time before searching. Resolution
order, most to least specific:

  1. the ``timezone`` add-on option, when set to a valid IANA name (explicit override);
  2. the timezone the NVR itself reports (automatic, needs no configuration);
  3. this container's local clock (last-resort fallback).

Keeping this independent of the container clock is what makes thumbnails and clips
land on the real motion regardless of how the add-on container's timezone is set.
"""
from __future__ import annotations

from datetime import datetime, tzinfo
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from . import constants as c
from .logging_setup import get_logger
from .settings import Settings

_LOGGER = get_logger(__name__)


def configured_timezone(settings: Settings) -> tzinfo | None:
    """The user-configured timezone, or None to fall back to auto-detection."""
    name = (settings.timezone or "").strip()
    if not name or name.lower() == c.TZ_AUTO_VALUE:
        return None
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        _LOGGER.warning(
            "Invalid timezone option %r; using the NVR's own timezone instead. "
            "Use an IANA name such as 'America/Toronto'.",
            name,
        )
        return None


def to_nvr_naive(when: datetime, tz: tzinfo | None) -> datetime:
    """Convert an aware datetime to naive wall-clock time in ``tz``.

    Falls back to the container's local time when ``tz`` is None.
    """
    converted = when.astimezone(tz) if tz is not None else when.astimezone()
    return converted.replace(tzinfo=None)
