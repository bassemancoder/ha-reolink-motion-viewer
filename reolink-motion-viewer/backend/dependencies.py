"""FastAPI dependencies for accessing shared settings and the NVR client."""
from __future__ import annotations

from fastapi import Request

from .events_cache import EventsCache
from .ffmpeg_limiter import FfmpegLimiter
from .providers.base import RecordingProvider
from .runtime_status import RuntimeStatus
from .settings import Settings
from .thumb_store import ThumbStore


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_provider(request: Request) -> RecordingProvider:
    return request.app.state.provider


def get_thumb_cache(request: Request) -> ThumbStore:
    return request.app.state.thumb_cache


def get_events_cache(request: Request) -> EventsCache:
    return request.app.state.events_cache


def get_ffmpeg_limiter(request: Request) -> FfmpegLimiter:
    return request.app.state.ffmpeg_limiter


def get_runtime_status(request: Request) -> RuntimeStatus:
    return request.app.state.runtime_status
