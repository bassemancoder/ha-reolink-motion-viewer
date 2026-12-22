"""Coordinates NVR event searches with heavy media work.

Searching while the NVR is busy serving video does not fail: it quietly returns only
some of the recordings, or none, and that thin answer would replace a good cached
list. Event scans therefore run exclusively, while thumbnails and clips may share the
NVR when no scan is active or waiting.
"""
from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

_condition = asyncio.Condition()
_active_media = 0
_scan_active = False
_scans_waiting = 0


@asynccontextmanager
async def media_in_flight() -> AsyncIterator[None]:
    global _active_media
    async with _condition:
        await _condition.wait_for(lambda: not _scan_active and _scans_waiting == 0)
        _active_media += 1
    try:
        yield
    finally:
        async with _condition:
            _active_media -= 1
            if _active_media == 0:
                _condition.notify_all()


@asynccontextmanager
async def event_scan() -> AsyncIterator[None]:
    global _scan_active, _scans_waiting
    async with _condition:
        _scans_waiting += 1
        try:
            await _condition.wait_for(lambda: not _scan_active and _active_media == 0)
        finally:
            _scans_waiting -= 1
            _condition.notify_all()
        _scan_active = True
    try:
        yield
    finally:
        async with _condition:
            _scan_active = False
            _condition.notify_all()


def is_busy() -> bool:
    """Return whether media is active; exclusivity is enforced by the contexts above."""
    return _active_media > 0
