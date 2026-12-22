"""Builds the filtered, paginated event list, backed by a stale-while-revalidate cache.

The full (unfiltered) event list for a range is built from the NVR once and cached;
camera / type / pagination filters are then applied in memory, so those changes never
re-hit the NVR. A smaller preset can also be derived from a larger cached preset
(12h ⊆ 24h ⊆ 2d ⊆ 7d) without touching the NVR.
"""
from __future__ import annotations

import time
from collections import Counter
from datetime import datetime, timedelta

from . import constants as c
from . import nvr_activity, nvr_time
from .event_ids import EventRef, encode
from .events_cache import EventBuild, EventsCache, ScanPlan
from .logging_setup import get_logger
from .models import ChannelIssue, Event, EventPage, TypeCount
from .providers.base import RecordingProvider
from .providers.models import ProviderRecording
from .range_window import preset_key, resolve_window
from .runtime_status import ChannelScanStatus, RuntimeStatus
from .settings import Settings

_LOGGER = get_logger(__name__)


def _thumb_url(event_id: str) -> str:
    return f"{c.API_PREFIX.strip('/')}/thumb/{event_id}?v={c.THUMB_URL_VERSION}"


def _video_url(event_id: str) -> str:
    return f"{c.API_PREFIX.strip('/')}/video/{event_id}?v={c.CLIP_URL_VERSION}"


def _parse_int_csv(value: str | None) -> set[int]:
    if not value:
        return set()
    result: set[int] = set()
    for token in value.split(","):
        token = token.strip()
        if token.isdigit():
            result.add(int(token))
    return result


def _parse_str_csv(value: str | None) -> set[str]:
    if not value:
        return set()
    return {token.strip().lower() for token in value.split(",") if token.strip()}


def _count_types(events: list[Event]) -> list[TypeCount]:
    counter: Counter[str] = Counter()
    for event in events:
        counter.update(event.types)
    return [
        TypeCount(id=type_id, count=count)
        for type_id, count in sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))
    ]


def _build_event(
    channel: int, camera_name: str, recording: ProviderRecording
) -> Event:
    start = recording.start
    end = recording.end
    ref = EventRef(
        channel=channel,
        recording_id=recording.recording_id,
        start=start,
        end=end,
    )
    event_id = encode(ref)
    return Event(
        id=event_id,
        channel=channel,
        camera=camera_name,
        start=start.isoformat(),
        end=end.isoformat(),
        types=list(recording.types),
        thumb_url=_thumb_url(event_id),
        video_url=_video_url(event_id),
    )


async def _build_all(
    provider: RecordingProvider,
    settings: Settings,
    plan: ScanPlan,
    runtime: RuntimeStatus,
) -> EventBuild:
    """Fetch every camera's events for the window, unfiltered, newest first."""
    scan_started = runtime.scan_started(plan.mode)
    try:
        all_cameras = await provider.list_cameras()
    except Exception:
        runtime.scan_failed(scan_started)
        raise
    cameras = {camera.channel: camera for camera in all_cameras}

    events: list[Event] = []
    successful: set[int] = set()
    failed_online: set[int] = set()
    offline: set[int] = set()
    channel_statuses: list[ChannelScanStatus] = []
    summaries: list[str] = []
    for channel in sorted(cameras):
        camera = cameras[channel]
        if not camera.online:
            offline.add(channel)
            channel_statuses.append(
                ChannelScanStatus(
                    channel,
                    c.CHANNEL_SCAN_OFFLINE,
                    camera=camera.name,
                )
            )
            summaries.append(f"{channel}:offline")
            continue
        channel_started = time.monotonic()
        try:
            recordings = await provider.search_events(
                channel,
                plan.start_for(channel),
                plan.window_end,
                settings.stream,
            )
        except Exception as err:  # noqa: BLE001 - collect all failures before rejecting the scan
            _LOGGER.warning("VOD search failed for channel %s: %s", channel, err)
            summaries.append(f"{channel}:failed")
            failed_online.add(channel)
            channel_statuses.append(
                ChannelScanStatus(
                    channel,
                    c.CHANNEL_SCAN_FAILED,
                    camera=camera.name,
                    duration_ms=round((time.monotonic() - channel_started) * 1000),
                )
            )
            continue
        accepted = 0
        latest_event_time: str | None = None
        for recording in recordings:
            if not recording.types:
                continue
            event = _build_event(channel, camera.name, recording)
            events.append(event)
            latest_event_time = max(latest_event_time or event.start, event.start)
            accepted += 1
        successful.add(channel)
        channel_statuses.append(
            ChannelScanStatus(
                channel,
                c.CHANNEL_SCAN_OK,
                camera=camera.name,
                event_count=accepted,
                duration_ms=round((time.monotonic() - channel_started) * 1000),
                latest_event_time=latest_event_time,
            )
        )
        summaries.append(
            f"{channel}:{len(recordings)}/{accepted}/{len(recordings) - accepted}"
        )
    complete = not failed_online and not offline
    runtime.scan_completed(scan_started, channel_statuses, complete)
    _LOGGER.info(
        "%s event scan raw/accepted/skipped by channel: %s",
        plan.mode,
        ", ".join(summaries),
    )
    if failed_online and not successful and not plan.has_cached:
        channels = ", ".join(str(channel) for channel in failed_online)
        raise RuntimeError(f"event scan failed for all online channel(s): {channels}")
    events.sort(key=lambda e: e.start, reverse=True)
    return EventBuild(
        events=events,
        plan=plan,
        successful_channels=frozenset(successful),
        failed_channels=frozenset(failed_online),
        offline_channels=frozenset(offline),
    )


def _subset_by_hours(events: list[Event], hours: int) -> list[Event]:
    """Slice a newest-first event list down to the last `hours` (events sorted desc)."""
    if not events:
        return []
    tz = datetime.fromisoformat(events[0].start).tzinfo
    cutoff = datetime.now(tz) - timedelta(hours=hours)
    result: list[Event] = []
    for event in events:
        if datetime.fromisoformat(event.start) >= cutoff:
            result.append(event)
        else:
            break
    return result


def _reuse_superset(
    cache: EventsCache, stream: str, range_id: str
) -> tuple[list[Event], dict[int, str]] | None:
    """Derive a preset from a larger, recently-cached preset instead of the NVR."""
    target_hours = c.PRESET_HOURS[range_id]
    for other_id, hours in sorted(c.PRESET_HOURS.items(), key=lambda kv: kv[1]):
        if hours <= target_hours:
            continue
        peeked = cache.peek(preset_key(other_id, stream))
        if peeked is None:
            continue
        age, events = peeked
        if age <= c.EVENTS_CACHE_REUSE_MAX_AGE_S:
            _LOGGER.info("derived %s from cached %s (%d events)", range_id, other_id, len(events))
            return _subset_by_hours(events, target_hours), cache.degraded_channels(
                preset_key(other_id, stream)
            )
    return None


async def list_events(
    provider: RecordingProvider,
    settings: Settings,
    cache: EventsCache,
    range_id: str | None,
    from_value: str | None,
    to_value: str | None,
    cameras: str | None,
    types: str | None,
    page: int,
    page_size: int,
    runtime: RuntimeStatus,
    force_fresh: bool = False,
    wait_for_fresh: bool = False,
) -> EventPage:
    window = resolve_window(range_id, from_value, to_value, settings.stream)

    async def current_window():
        timezone = (
            nvr_time.configured_timezone(settings)
            or await provider.provider_timezone()
        )
        now = datetime.now(timezone).replace(tzinfo=None)
        return resolve_window(range_id, from_value, to_value, settings.stream, now=now)

    if range_id not in c.PRESET_HOURS:
        # Custom ranges are NVR wall-clock values. Classify a range ending "today"
        # against that same clock, not the HA container's usually-UTC clock.
        window = await current_window()

    async def builder() -> EventBuild:
        # Recompute the window so a rolling range advances on each (background) rebuild.
        fresh = await current_window()
        plan = cache.scan_plan(
            window.key, fresh.start, fresh.end, fresh.is_rolling
        )
        async with nvr_activity.event_scan():
            try:
                return await _build_all(provider, settings, plan, runtime)
            finally:
                if runtime.scan_active:
                    runtime.scan_aborted()

    degraded_channels: dict[int, str]
    if force_fresh and (wait_for_fresh or not nvr_activity.is_busy()):
        all_events = await cache.rebuild(window.key, builder, window.is_rolling)
        degraded_channels = cache.degraded_channels(window.key)
    else:
        all_events = None
        if range_id in c.PRESET_HOURS and cache.peek(window.key) is None:
            reused = _reuse_superset(cache, settings.stream, range_id)
            if reused is not None:
                all_events, degraded_channels = reused
                # Warm this range's own entry so the next request stops deriving it.
                cache.schedule(window.key, builder, window.is_rolling)
        if all_events is None:
            all_events = await cache.get_or_build(window.key, window.is_rolling, builder)
            degraded_channels = cache.degraded_channels(window.key)

    wanted_channels = _parse_int_csv(cameras)
    wanted_types = _parse_str_csv(types)

    camera_events = [
        event for event in all_events
        if not wanted_channels or event.channel in wanted_channels
    ]
    available_types = _count_types(camera_events)

    filtered = [
        event for event in camera_events
        if not wanted_types or (wanted_types & set(event.types))
    ]

    total = len(filtered)
    page = max(page, c.DEFAULT_PAGE)
    page_size = max(1, min(page_size, c.MAX_PAGE_SIZE))
    offset = (page - 1) * page_size
    page_events = filtered[offset : offset + page_size]

    return EventPage(
        events=page_events,
        page=page,
        page_size=page_size,
        total=total,
        has_more=offset + page_size < total,
        available_types=available_types,
        degraded_channels=[
            ChannelIssue(channel=channel, status=status)
            for channel, status in sorted(degraded_channels.items())
        ],
    )

