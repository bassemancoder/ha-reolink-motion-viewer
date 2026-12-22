"""Bounded, non-sensitive runtime state exposed by the health endpoint."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import UTC, datetime

from . import constants as c


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


@dataclass(frozen=True)
class ChannelScanStatus:
    channel: int
    status: str
    camera: str = ""
    event_count: int = 0
    duration_ms: int = 0
    latest_event_time: str | None = None


@dataclass
class RuntimeStatus:
    nvr_reachable: bool | None = None
    scan_active: bool = False
    last_scan_started: str | None = None
    last_scan_completed: str | None = None
    last_successful_scan: str | None = None
    last_scan_mode: str | None = None
    last_scan_duration_ms: int | None = None
    channels: list[ChannelScanStatus] = field(default_factory=list)
    camera_names: dict[int, str] = field(default_factory=dict)
    camera_last_successful_scan: dict[int, str] = field(default_factory=dict)
    camera_latest_event_time: dict[int, str] = field(default_factory=dict)
    background_error: str | None = None

    def set_nvr_reachable(self, reachable: bool) -> None:
        self.nvr_reachable = reachable

    def scan_started(self, mode: str) -> float:
        self.scan_active = True
        self.last_scan_started = _utc_now()
        self.last_scan_mode = mode
        return time.monotonic()

    def scan_completed(
        self,
        started_at: float,
        channels: list[ChannelScanStatus],
        complete: bool,
    ) -> None:
        completed = _utc_now()
        self.last_scan_completed = completed
        self.last_scan_duration_ms = max(
            0, round((time.monotonic() - started_at) * 1000)
        )
        self.channels = channels
        for channel in channels:
            if channel.camera:
                self.camera_names[channel.channel] = channel.camera
            if channel.status == "ok":
                self.camera_last_successful_scan[channel.channel] = completed
                if channel.latest_event_time is not None:
                    self.camera_latest_event_time[channel.channel] = (
                        channel.latest_event_time
                    )
        self.scan_active = False
        self.nvr_reachable = True
        if complete:
            self.last_successful_scan = completed

    def scan_failed(self, started_at: float) -> None:
        self.last_scan_completed = _utc_now()
        self.last_scan_duration_ms = max(
            0, round((time.monotonic() - started_at) * 1000)
        )
        self.channels = [
            ChannelScanStatus(
                channel=item.channel,
                status=c.CHANNEL_SCAN_FAILED,
                camera=self.camera_names.get(item.channel, item.camera),
            )
            for item in self.channels
        ]
        self.scan_active = False
        self.nvr_reachable = False

    def scan_aborted(self) -> None:
        self.scan_active = False

    def set_background_error(self, error: Exception | None) -> None:
        self.background_error = None if error is None else type(error).__name__

    def snapshot(self) -> dict[str, object]:
        return {
            "nvr_reachable": self.nvr_reachable,
            "last_scan_started": self.last_scan_started,
            "scan_active": self.scan_active,
            "last_scan_completed": self.last_scan_completed,
            "last_successful_scan": self.last_successful_scan,
            "last_scan_mode": self.last_scan_mode,
            "last_scan_duration_ms": self.last_scan_duration_ms,
            "channels": [
                {
                    "channel": item.channel,
                    "camera": self.camera_names.get(item.channel, item.camera),
                    "status": item.status,
                    "event_count": item.event_count,
                    "duration_ms": item.duration_ms,
                    "last_successful_scan": self.camera_last_successful_scan.get(
                        item.channel
                    ),
                    "latest_event_time": self.camera_latest_event_time.get(
                        item.channel
                    ),
                }
                for item in self.channels
            ],
            "background_error": self.background_error,
        }
