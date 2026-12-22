"""API response models."""
from __future__ import annotations

from pydantic import BaseModel


class Camera(BaseModel):
    channel: int
    name: str
    model: str | None = None
    online: bool = True
    width: int | None = None
    height: int | None = None


class EventType(BaseModel):
    id: str
    label: str


class Event(BaseModel):
    id: str
    channel: int
    camera: str
    start: str  # ISO-8601
    end: str  # ISO-8601
    types: list[str]
    thumb_url: str
    video_url: str


class TypeCount(BaseModel):
    id: str
    count: int


class ChannelIssue(BaseModel):
    channel: int
    status: str


class EventPage(BaseModel):
    events: list[Event]
    page: int
    page_size: int
    total: int
    has_more: bool
    available_types: list[TypeCount] = []
    degraded_channels: list[ChannelIssue] = []


class ChannelScanHealth(BaseModel):
    channel: int
    camera: str = ""
    status: str
    event_count: int = 0
    duration_ms: int = 0
    last_successful_scan: str | None = None
    latest_event_time: str | None = None


class CacheRangeHealth(BaseModel):
    range_key: str
    age_seconds: int
    event_count: int
    active: bool
    degraded_channels: list[ChannelIssue] = []


class FfmpegHealth(BaseModel):
    limit: int
    active: int
    queued: int


class ThumbnailCacheHealth(BaseModel):
    item_count: int
    total_bytes: int
    max_items: int
    max_bytes: int


class OperationalHealth(BaseModel):
    background_event_refresh: bool
    background_thumbnail_prefetch: bool
    scan_active: bool = False
    last_scan_started: str | None = None
    last_scan_completed: str | None = None
    last_successful_scan: str | None = None
    last_scan_mode: str | None = None
    last_scan_duration_ms: int | None = None
    channels: list[ChannelScanHealth] = []
    background_error: str | None = None
    cache: list[CacheRangeHealth] = []
    ffmpeg: FfmpegHealth
    thumbnails: ThumbnailCacheHealth


class HealthStatus(BaseModel):
    status: str
    configured: bool
    nvr_reachable: bool | None
    detail: str | None = None
    version: str = ""
    operational: OperationalHealth | None = None


class ThumbnailClearResult(BaseModel):
    removed_items: int
    removed_bytes: int
    item_count: int
    total_bytes: int


class RescanResult(BaseModel):
    total: int
    degraded_channels: list[ChannelIssue] = []
