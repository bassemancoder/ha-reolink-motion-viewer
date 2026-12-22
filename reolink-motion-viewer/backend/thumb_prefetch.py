"""Renders thumbnails for recent events before anyone asks for them.

Producing many thumbnails on demand makes a freshly opened panel wait and can saturate
the NVR. The add-on is running anyway, so the work happens after maintenance instead,
one at a time with a pause and lower priority than user-requested media.
"""
from __future__ import annotations

import asyncio

from . import constants as c
from . import media_service
from .event_ids import decode
from .ffmpeg_limiter import FfmpegLimiter
from .logging_setup import get_logger
from .models import Event
from .providers.base import RecordingProvider
from .thumb_store import ThumbStore

_LOGGER = get_logger(__name__)


def _select_candidates(events: list[Event]) -> list[Event]:
    """Reserve part of the newest-event budget for each active camera."""
    by_channel: dict[int, list[Event]] = {}
    for event in events:
        by_channel.setdefault(event.channel, []).append(event)

    selected: list[Event] = []
    selected_ids: set[str] = set()
    depth = 0
    while len(selected) < c.THUMB_PREFETCH_FAIR_ITEMS:
        added = False
        for camera_events in by_channel.values():
            if depth >= len(camera_events):
                continue
            event = camera_events[depth]
            selected.append(event)
            selected_ids.add(event.id)
            added = True
            if len(selected) == c.THUMB_PREFETCH_FAIR_ITEMS:
                break
        if not added:
            break
        depth += 1

    for event in events:
        if len(selected) == c.THUMB_PREFETCH_MAX_ITEMS:
            break
        if event.id not in selected_ids:
            selected.append(event)
            selected_ids.add(event.id)
    return selected


async def run(
    provider: RecordingProvider,
    ffmpeg_limiter: FfmpegLimiter,
    store: ThumbStore,
    events: list[Event],
) -> int:
    """Generate and cache thumbnails for the newest events that do not have one yet."""
    generated = 0
    attempted = 0
    for event in _select_candidates(events):
        if store.has(event.id):
            continue
        if attempted == c.THUMB_PREFETCH_BATCH_SIZE:
            break
        attempted += 1
        try:
            data = await media_service.thumbnail(
                provider,
                ffmpeg_limiter,
                decode(event.id),
                background=True,
            )
        except Exception as err:  # noqa: BLE001 - prefetching is best effort
            _LOGGER.debug("thumbnail prefetch failed for %s: %s", event.id, err)
        else:
            await store.set(event.id, data)
            generated += 1
        # The media lease is per item, so a waiting event scan runs before the next one.
        await asyncio.sleep(c.THUMB_PREFETCH_PAUSE_S)
    if generated:
        _LOGGER.info("prefetched %d thumbnail(s)", generated)
    return generated
