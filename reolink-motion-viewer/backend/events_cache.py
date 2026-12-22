"""Ephemeral stale-while-revalidate cache for unfiltered event lists (no disk).

A range's full event list is built from the NVR once and cached. Rolling ranges are
served immediately even when slightly stale while a background task rebuilds them, and
a periodic task keeps recently-viewed rolling ranges warm so the panel is never stale.
"""
from __future__ import annotations

import asyncio
import time
from collections import Counter, OrderedDict
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from . import constants as c
from .logging_setup import get_logger
from .models import Event

_LOGGER = get_logger(__name__)


@dataclass(frozen=True)
class ScanPlan:
    mode: str
    window_start: datetime
    window_end: datetime
    channel_starts: dict[int, datetime]
    has_cached: bool

    def start_for(self, channel: int) -> datetime:
        return self.channel_starts.get(channel, self.window_start)


@dataclass(frozen=True)
class EventBuild:
    events: list[Event]
    plan: ScanPlan
    successful_channels: frozenset[int]
    failed_channels: frozenset[int]
    offline_channels: frozenset[int]


Builder = Callable[[], Awaitable[EventBuild]]


@dataclass
class _Entry:
    stamp: float  # last (re)build time
    events: list[Event]
    builder: Builder
    is_rolling: bool
    accessed: float  # last time a request read this entry
    scanned_through: dict[int, datetime]
    degraded_channels: dict[int, str]
    last_full_build: float


class EventsCache:
    def __init__(self, fresh_ttl: float, max_entries: int) -> None:
        self._fresh_ttl = fresh_ttl
        self._max_entries = max_entries
        self._store: OrderedDict[str, _Entry] = OrderedDict()
        self._build_lock = asyncio.Lock()
        self._builds: dict[str, asyncio.Task[list[Event]]] = {}
        self._tasks: set[asyncio.Task] = set()

    def _get(self, key: str) -> _Entry | None:
        entry = self._store.get(key)
        if entry is not None:
            self._store.move_to_end(key)
            entry.accessed = time.monotonic()
        return entry

    def peek(self, key: str, touch: bool = True) -> tuple[float, list[Event]] | None:
        """Return (age_seconds, events) if present, else None.

        Pass `touch=False` for background reads: marking a range as used from a timer
        would keep it eligible for auto-refresh forever and poll the NVR around the
        clock even when nobody is looking at the panel.
        """
        entry = self._get(key) if touch else self._store.get(key)
        if entry is None:
            return None
        return (time.monotonic() - entry.stamp, entry.events)

    def snapshot(self) -> list[dict[str, object]]:
        """Return bounded cache metadata without touching entry recency."""
        now = time.monotonic()
        return [
            {
                "range_key": key,
                "age_seconds": max(0, round(now - entry.stamp)),
                "event_count": len(entry.events),
                "active": now - entry.accessed < c.CACHE_ACTIVE_WINDOW_S,
                "degraded_channels": [
                    {"channel": channel, "status": status}
                    for channel, status in sorted(entry.degraded_channels.items())
                ],
            }
            for key, entry in self._store.items()
        ]

    def scan_plan(
        self,
        key: str,
        window_start: datetime,
        window_end: datetime,
        is_rolling: bool,
    ) -> ScanPlan:
        entry = self._store.get(key)
        clock_moved_backward = entry is not None and any(
            scanned_through > window_end
            for scanned_through in entry.scanned_through.values()
        )
        full = (
            entry is None
            or not is_rolling
            or clock_moved_backward
            or time.monotonic() - entry.last_full_build
            >= c.EVENT_SCAN_FULL_RECONCILE_S
        )
        channel_starts: dict[int, datetime] = {}
        if not full and entry is not None:
            overlap = timedelta(seconds=c.EVENT_SCAN_INCREMENTAL_OVERLAP_S)
            channel_starts = {
                channel: max(window_start, scanned_through - overlap)
                for channel, scanned_through in entry.scanned_through.items()
            }
        return ScanPlan(
            mode=c.EVENT_SCAN_MODE_FULL if full else c.EVENT_SCAN_MODE_INCREMENTAL,
            window_start=window_start,
            window_end=window_end,
            channel_starts=channel_starts,
            has_cached=entry is not None,
        )

    def degraded_channels(self, key: str) -> dict[int, str]:
        entry = self._store.get(key)
        return dict(entry.degraded_channels) if entry is not None else {}

    def is_building(self, key: str | None = None) -> bool:
        return bool(self._builds) if key is None else key in self._builds

    def force_full_next(self, key: str) -> None:
        entry = self._store.get(key)
        if entry is not None:
            entry.last_full_build = float("-inf")

    def _suspect_shrinks(
        self, previous: _Entry, build: EventBuild
    ) -> dict[int, tuple[int, int]]:
        """A search that ran while the NVR was busy comes back with only part of it.

        The total can still look plausible when one camera disappears completely, so
        compare every previously-populated channel. The drop could also be real, hence
        the kept copy is accepted once it has had long enough to be re-confirmed.
        """
        if (
            not previous.events
            or time.monotonic() - previous.stamp >= c.SUSPECT_SHRINK_MAX_AGE_S
        ):
            return {}
        previous_counts = Counter(
            event.channel
            for event in previous.events
            if event.channel in build.successful_channels
            and self._event_time(event) >= build.plan.start_for(event.channel)
        )
        new_counts = Counter(event.channel for event in build.events)
        return {
            channel: (previous_count, new_counts[channel])
            for channel, previous_count in previous_counts.items()
            if new_counts[channel] < previous_count * c.SUSPECT_SHRINK_RATIO
        }

    @staticmethod
    def _event_time(event: Event) -> datetime:
        return datetime.fromisoformat(event.start).replace(tzinfo=None)

    def _set(self, key: str, build: EventBuild, builder: Builder, is_rolling: bool) -> None:
        previous = self._store.get(key)
        suspect = self._suspect_shrinks(previous, build) if previous is not None else {}
        suspect_channels = set(suspect) & set(build.successful_channels)
        if suspect_channels:
            details = ", ".join(
                f"channel {channel}: {old_count}->{new_count}"
                for channel, (old_count, new_count) in sorted(suspect.items())
                if channel in suspect_channels
            )
            _LOGGER.warning(
                "keeping cached channel data for %s; suspect shrink (%s)", key, details
            )

        accepted_channels = set(build.successful_channels) - suspect_channels
        retained = [] if previous is None else list(previous.events)
        current_channels = (
            set(build.successful_channels)
            | set(build.failed_channels)
            | set(build.offline_channels)
        )
        retained = [event for event in retained if event.channel in current_channels]
        for channel in accepted_channels:
            search_start = build.plan.start_for(channel)
            retained = [
                event
                for event in retained
                if event.channel != channel or self._event_time(event) < search_start
            ]
        retained.extend(
            event for event in build.events if event.channel in accepted_channels
        )
        by_id = {event.id: event for event in retained}
        events = [
            event
            for event in by_id.values()
            if build.plan.window_start
            <= self._event_time(event)
            <= build.plan.window_end
        ]
        events.sort(key=lambda event: event.start, reverse=True)

        accessed = previous.accessed if previous is not None else time.monotonic()
        scanned_through = {} if previous is None else dict(previous.scanned_through)
        for channel in accepted_channels:
            scanned_through[channel] = build.plan.window_end
        degraded_channels = {
            channel: c.CHANNEL_SCAN_FAILED for channel in build.failed_channels
        }
        degraded_channels.update(
            {channel: c.CHANNEL_SCAN_OFFLINE for channel in build.offline_channels}
        )
        degraded_channels.update(
            {channel: c.CHANNEL_SCAN_SUSPECT for channel in suspect_channels}
        )
        now = time.monotonic()
        stamp = previous.stamp if previous is not None and suspect_channels else now
        if previous is not None and suspect_channels:
            last_full_build = previous.last_full_build
        elif build.plan.mode == c.EVENT_SCAN_MODE_FULL:
            last_full_build = now
        else:
            last_full_build = previous.last_full_build if previous is not None else now
        self._store[key] = _Entry(
            stamp,
            events,
            builder,
            is_rolling,
            accessed,
            scanned_through,
            degraded_channels,
            last_full_build,
        )
        self._store.move_to_end(key)
        while len(self._store) > self._max_entries:
            self._store.popitem(last=False)

    async def _build(
        self, key: str, builder: Builder, is_rolling: bool
    ) -> list[Event]:
        """Run one NVR scan at a time and store its result if it is complete."""
        async with self._build_lock:
            build = await builder()
            self._set(key, build, builder, is_rolling)
            stored = self._store.get(key)
            return stored.events if stored is not None else build.events

    def _build_done(self, key: str, task: asyncio.Task[list[Event]]) -> None:
        self._tasks.discard(task)
        if self._builds.get(key) is task:
            del self._builds[key]
        if task.cancelled():
            return
        if err := task.exception():
            _LOGGER.warning("events cache refresh failed for %s: %s", key, err)

    def _start_build(
        self, key: str, builder: Builder, is_rolling: bool
    ) -> asyncio.Task[list[Event]]:
        """Start or join the single in-flight build for a cache key."""
        task = self._builds.get(key)
        if task is not None:
            return task
        task = asyncio.create_task(self._build(key, builder, is_rolling))
        self._builds[key] = task
        self._tasks.add(task)
        task.add_done_callback(lambda completed: self._build_done(key, completed))
        return task

    async def get_or_build(self, key: str, is_rolling: bool, builder: Builder) -> list[Event]:
        entry = self._get(key)
        if entry is not None:
            age = time.monotonic() - entry.stamp
            if not is_rolling or age < self._fresh_ttl:
                return entry.events
            self.schedule(key, builder, is_rolling)  # stale: serve now, refresh in background
            return entry.events

        # Cold: share one task so concurrent requests don't duplicate the NVR scan.
        return await asyncio.shield(self._start_build(key, builder, is_rolling))

    def schedule(self, key: str, builder: Builder, is_rolling: bool) -> None:
        """Build a key in the background (single-flight), storing the result."""
        self._start_build(key, builder, is_rolling)

    async def rebuild(self, key: str, builder: Builder, is_rolling: bool) -> list[Event]:
        """Force a fresh build now (bypassing any cached copy) and store it."""
        try:
            return await asyncio.shield(self._start_build(key, builder, is_rolling))
        except Exception:
            entry = self._get(key)
            if entry is not None:
                return entry.events
            raise

    def refresh_active_rolling(self, skip: str | None = None) -> None:
        """Schedule a background rebuild of every recently-viewed rolling range."""
        now = time.monotonic()
        for key, entry in list(self._store.items()):
            if key == skip:
                continue
            if entry.is_rolling and (now - entry.accessed) < c.CACHE_ACTIVE_WINDOW_S:
                self.schedule(key, entry.builder, entry.is_rolling)

    async def close(self) -> None:
        """Cancel cache-owned builds before the shared NVR client is closed."""
        tasks = list(self._tasks)
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        self._builds.clear()
        self._tasks.clear()


def create_events_cache() -> EventsCache:
    return EventsCache(c.EVENTS_CACHE_FRESH_TTL_S, c.EVENTS_CACHE_MAX_ENTRIES)
