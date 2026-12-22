"""Contract implemented by NVR-like recording providers."""
from __future__ import annotations

from datetime import datetime, tzinfo
from typing import Protocol, runtime_checkable

from ..event_ids import EventRef
from .models import PlaybackSource, ProviderCamera, ProviderRecording, ResolvedMedia


@runtime_checkable
class RecordingProvider(Protocol):
    """One configured source of cameras, recorded events, and playable media."""

    provider_id: str

    async def list_cameras(self) -> list[ProviderCamera]: ...

    async def search_events(
        self,
        channel: int,
        start: datetime,
        end: datetime,
        stream: str,
    ) -> list[ProviderRecording]: ...

    async def resolve_media(self, ref: EventRef) -> ResolvedMedia: ...

    async def playback_source(
        self,
        channel: int,
        recording_id: str,
        stream: str,
        offset: int,
    ) -> PlaybackSource: ...

    async def provider_timezone(self) -> tzinfo | None: ...

    async def is_reachable(self) -> bool: ...

    async def keepalive(self) -> bool: ...

    async def close(self) -> None: ...
