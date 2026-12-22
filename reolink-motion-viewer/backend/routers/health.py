"""Health endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from .. import constants as c
from ..dependencies import (
    get_events_cache,
    get_ffmpeg_limiter,
    get_runtime_status,
    get_settings,
    get_thumb_cache,
)
from ..events_cache import EventsCache
from ..ffmpeg_limiter import FfmpegLimiter
from ..models import HealthStatus, OperationalHealth
from ..runtime_status import RuntimeStatus
from ..settings import Settings
from ..thumb_store import ThumbStore
from ..version import get_app_version

router = APIRouter()


@router.get(c.ROUTE_HEALTH, response_model=HealthStatus)
async def health(
    settings: Settings = Depends(get_settings),
    cache: EventsCache = Depends(get_events_cache),
    limiter: FfmpegLimiter = Depends(get_ffmpeg_limiter),
    runtime: RuntimeStatus = Depends(get_runtime_status),
    thumbnails: ThumbStore = Depends(get_thumb_cache),
) -> HealthStatus:
    version = get_app_version()
    snapshot = runtime.snapshot()
    reachable = snapshot.pop("nvr_reachable")
    operational = OperationalHealth(
        **snapshot,
        background_event_refresh=settings.background_event_refresh,
        background_thumbnail_prefetch=settings.background_thumbnail_prefetch,
        cache=cache.snapshot(),
        ffmpeg=limiter.snapshot(),
        thumbnails=thumbnails.snapshot(),
    )
    if not settings.is_configured:
        return HealthStatus(
            status="unconfigured",
            configured=False,
            nvr_reachable=False,
            detail="Set the NVR host and credentials in the add-on configuration.",
            version=version,
            operational=operational,
        )
    return HealthStatus(
        status="starting" if reachable is None else "ok" if reachable else "error",
        configured=True,
        nvr_reachable=reachable,
        detail="Could not reach the NVR." if reachable is False else None,
        version=version,
        operational=operational,
    )
