"""Translate Reolink trigger flags to provider-neutral event type IDs."""
from __future__ import annotations

from reolink_aio.typings import VOD_trigger

from . import constants as c


def _flag_to_id(flag: VOD_trigger) -> str:
    return flag.name.lower()


def decode(bitmask: int | None) -> tuple[str, ...]:
    """Decode a Reolink bitmask into stable event type IDs."""
    if not bitmask:
        return ()
    excluded = {name.lower() for name in c.TRIGGER_EXCLUDE}
    type_ids = {
        _flag_to_id(flag)
        for flag in VOD_trigger
        if int(bitmask) & int(flag.value) and _flag_to_id(flag) not in excluded
    }
    return tuple(sorted(type_ids))
