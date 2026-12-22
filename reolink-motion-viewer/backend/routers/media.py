"""Thumbnail and video endpoints. Both stream bytes; nothing is persisted."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response, StreamingResponse

from .. import constants as c
from .. import media_service
from ..dependencies import get_ffmpeg_limiter, get_provider, get_thumb_cache
from ..event_ids import decode
from ..ffmpeg_limiter import FfmpegLimiter
from ..providers.base import RecordingProvider
from ..thumb_store import ThumbStore

router = APIRouter()


def _decode_or_400(event_id: str):
    try:
        return decode(event_id)
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err


@router.get(c.ROUTE_THUMB)
async def thumb(
    event_id: str,
    provider: RecordingProvider = Depends(get_provider),
    cache: ThumbStore = Depends(get_thumb_cache),
    ffmpeg_limiter: FfmpegLimiter = Depends(get_ffmpeg_limiter),
) -> Response:
    ref = _decode_or_400(event_id)
    data = await cache.get(event_id)
    if data is None:
        try:
            data = await media_service.thumbnail(provider, ffmpeg_limiter, ref)
        except Exception as err:
            raise HTTPException(status_code=502, detail=f"thumbnail error: {err}") from err
        await cache.set(event_id, data)
    return Response(
        content=data,
        media_type=c.THUMB_MIME,
        headers={c.HEADER_CACHE_CONTROL: c.THUMB_CACHE_CONTROL},
    )


@router.get(c.ROUTE_VIDEO)
async def video(
    event_id: str,
    request: Request,
    provider: RecordingProvider = Depends(get_provider),
    ffmpeg_limiter: FfmpegLimiter = Depends(get_ffmpeg_limiter),
) -> StreamingResponse:
    ref = _decode_or_400(event_id)
    # Skipping to another event abandons this response; without the disconnect check
    # the NVR session would stay open until the generator is eventually collected.
    stream = media_service.clip(
        provider, ffmpeg_limiter, ref, request.is_disconnected
    )
    return StreamingResponse(
        stream,
        media_type=c.VIDEO_MIME,
        headers={c.HEADER_CACHE_CONTROL: c.VIDEO_CACHE_CONTROL},
    )
