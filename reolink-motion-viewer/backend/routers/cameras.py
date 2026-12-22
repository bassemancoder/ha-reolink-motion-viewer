"""Cameras endpoint. Camera list is discovered from the NVR on each request."""
from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException

from .. import constants as c
from ..dependencies import get_provider, get_runtime_status, get_settings
from ..models import Camera
from ..providers.base import RecordingProvider
from ..runtime_status import RuntimeStatus
from ..settings import Settings

router = APIRouter()


@router.get(c.ROUTE_CAMERAS, response_model=list[Camera])
async def cameras(
    provider: RecordingProvider = Depends(get_provider),
    settings: Settings = Depends(get_settings),
    runtime: RuntimeStatus = Depends(get_runtime_status),
) -> list[Camera]:
    if not settings.is_configured:
        return []
    try:
        found = await provider.list_cameras()
    except Exception as err:
        runtime.set_nvr_reachable(False)
        raise HTTPException(status_code=502, detail=f"NVR error: {err}") from err
    runtime.set_nvr_reachable(True)
    return [Camera(**asdict(camera)) for camera in found]
