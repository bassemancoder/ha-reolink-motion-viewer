"""Explicit maintenance actions initiated from the System status page."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from .. import constants as c
from .. import events_service, nvr_activity
from ..dependencies import (
    get_events_cache,
    get_provider,
    get_runtime_status,
    get_settings,
    get_thumb_cache,
)
from ..events_cache import EventsCache
from ..models import RescanResult, ThumbnailClearResult
from ..providers.base import RecordingProvider
from ..range_window import preset_key
from ..runtime_status import RuntimeStatus
from ..settings import Settings
from ..thumb_store import ThumbStore

router = APIRouter()


@router.post(
    c.ROUTE_MAINTENANCE_THUMBNAILS,
    response_model=ThumbnailClearResult,
)
async def clear_thumbnails(
    cache: ThumbStore = Depends(get_thumb_cache),
) -> ThumbnailClearResult:
    return ThumbnailClearResult(**await cache.clear())


@router.post(c.ROUTE_MAINTENANCE_RESCAN, response_model=RescanResult)
async def rescan(
    provider: RecordingProvider = Depends(get_provider),
    settings: Settings = Depends(get_settings),
    cache: EventsCache = Depends(get_events_cache),
    runtime: RuntimeStatus = Depends(get_runtime_status),
) -> RescanResult:
    if not settings.is_configured:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Configure the NVR before starting a scan.",
        )
    key = preset_key(c.WARMUP_RANGE_ID, settings.stream)
    if runtime.scan_active or cache.is_building() or nvr_activity.is_busy():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The NVR is busy. Try the full scan again shortly.",
        )
    cache.force_full_next(key)
    page = await events_service.list_events(
        provider,
        settings,
        cache,
        c.WARMUP_RANGE_ID,
        None,
        None,
        None,
        None,
        c.DEFAULT_PAGE,
        c.DEFAULT_PAGE_SIZE,
        runtime,
        force_fresh=True,
        wait_for_fresh=True,
    )
    return RescanResult(total=page.total, degraded_channels=page.degraded_channels)
