"""Provider-neutral records exchanged with the event and media services."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class ProviderCamera:
    """A camera exposed by the configured recording provider."""

    channel: int
    name: str
    model: str | None = None
    online: bool = True
    width: int | None = None
    height: int | None = None


@dataclass(frozen=True)
class ProviderRecording:
    """An event-bearing recording with provider trigger data normalized to type IDs."""

    recording_id: str
    start: datetime
    end: datetime
    types: tuple[str, ...]


@dataclass(frozen=True)
class ResolvedMedia:
    """The playable recording and offsets covering an event."""

    recording_id: str
    stream: str
    detection_offset: int
    event_end_offset: int


@dataclass(frozen=True)
class PlaybackSource:
    """An HTTP source that can be piped into ffmpeg."""

    url: str
    input_format: str
    verify_tls: bool
