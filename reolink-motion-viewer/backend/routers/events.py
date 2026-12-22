"""Events endpoint. All filters optional and AND-combined; none selected = all."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from .. import constants as c
from ..dependencies import get_events_cache, get_provider, get_runtime_status, get_settings
from ..events_cache import EventsCache
from ..events_service import list_events
from ..models import EventPage
from ..providers.base import RecordingProvider
from ..runtime_status import RuntimeStatus
from ..settings import Settings

router = APIRouter()


@router.get(c.ROUTE_EVENTS, response_model=EventPage)
async def events(
    range_id: str | None = Query(default=c.DEFAULT_RANGE, alias=c.QP_RANGE),
    from_value: str | None = Query(default=None, alias=c.QP_FROM),
    to_value: str | None = Query(default=None, alias=c.QP_TO),
    cameras: str | None = Query(default=None, alias=c.QP_CAMERAS),
    types: str | None = Query(default=None, alias=c.QP_TYPES),
    page: int = Query(default=c.DEFAULT_PAGE, ge=1, alias=c.QP_PAGE),
    page_size: int = Query(
        default=c.DEFAULT_PAGE_SIZE, ge=1, le=c.MAX_PAGE_SIZE, alias=c.QP_PAGE_SIZE
    ),
    fresh: bool = Query(default=False, alias=c.QP_FRESH),
    provider: RecordingProvider = Depends(get_provider),
    settings: Settings = Depends(get_settings),
    cache: EventsCache = Depends(get_events_cache),
    runtime: RuntimeStatus = Depends(get_runtime_status),
) -> EventPage:
    if not settings.is_configured:
        return EventPage(
            events=[],
            page=page,
            page_size=page_size,
            total=0,
            has_more=False,
            available_types=[],
            degraded_channels=[],
        )
    try:
        return await list_events(
            provider, settings, cache, range_id, from_value, to_value,
            cameras, types, page, page_size, runtime, fresh,
        )
    except Exception as err:
        raise HTTPException(status_code=502, detail=f"NVR error: {err}") from err
