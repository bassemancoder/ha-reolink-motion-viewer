"""Stateless event-id encoding.

An event id round-trips everything needed to serve its thumbnail and clip without
any server-side storage: channel, provider recording id, and the segment window.
"""
from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass
from datetime import UTC, datetime

from . import constants as c


@dataclass(frozen=True)
class EventRef:
    channel: int
    recording_id: str
    start: datetime
    end: datetime


def encode(ref: EventRef) -> str:
    raw = c.EVENT_ID_SEP.join(
        [
            str(ref.channel),
            ref.recording_id,
            str(int(ref.start.timestamp())),
            str(int(ref.end.timestamp())),
        ]
    )
    return base64.urlsafe_b64encode(raw.encode("utf-8")).decode("ascii")


def decode(event_id: str) -> EventRef:
    try:
        raw = base64.urlsafe_b64decode(event_id.encode("ascii")).decode("utf-8")
    except (binascii.Error, ValueError, UnicodeDecodeError) as err:
        raise ValueError("malformed event id") from err

    parts = raw.split(c.EVENT_ID_SEP)
    if len(parts) != c.EVENT_ID_FIELDS:
        raise ValueError("unexpected event id shape")

    channel_str, recording_id, start_str, end_str = parts
    try:
        return EventRef(
            channel=int(channel_str),
            recording_id=recording_id,
            start=datetime.fromtimestamp(int(start_str), tz=UTC),
            end=datetime.fromtimestamp(int(end_str), tz=UTC),
        )
    except (TypeError, ValueError) as err:
        raise ValueError("invalid event id fields") from err
