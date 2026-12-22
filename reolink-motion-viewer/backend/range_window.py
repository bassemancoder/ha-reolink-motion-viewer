"""Resolves a requested range (preset or custom) into a search window + cache key.

Presets ("24h" etc.) are computed relative to *now* so their window slides over
time, but they map to a *stable* cache key so repeated requests reuse the cached
events. Custom ranges key by their exact bounds; a custom range fully in the past is
immutable and never needs refreshing.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from . import constants as c
from .time_range import resolve_range


@dataclass(frozen=True)
class Window:
    start: datetime
    end: datetime
    key: str
    is_rolling: bool


def preset_key(range_id: str, stream: str) -> str:
    return f"preset:{range_id}:{stream}"


def resolve_window(
    range_id: str | None,
    from_value: str | None,
    to_value: str | None,
    stream: str,
    now: datetime | None = None,
) -> Window:
    current = now or datetime.now()
    if range_id in c.PRESET_HOURS:
        end = current
        start = end - timedelta(hours=c.PRESET_HOURS[range_id])
        return Window(start, end, key=preset_key(range_id, stream), is_rolling=True)

    start, end = resolve_range(from_value, to_value)
    is_rolling = end >= current - timedelta(seconds=c.ROLLING_THRESHOLD_S)
    return Window(start, end, key=f"custom:{from_value}:{to_value}:{stream}", is_rolling=is_rolling)
