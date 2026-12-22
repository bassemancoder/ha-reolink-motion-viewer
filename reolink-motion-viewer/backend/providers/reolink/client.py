"""Reolink implementation of the recording-provider contract."""
from __future__ import annotations

import asyncio
import time
from datetime import datetime, timedelta

from reolink_aio.api import Host
from reolink_aio.const import UNKNOWN
from reolink_aio.enums import VodRequestType
from reolink_aio.exceptions import ReolinkError
from reolink_aio.typings import VOD_trigger

from ... import constants as shared
from ... import nvr_time
from ...event_ids import EventRef
from ...logging_setup import get_logger
from ...settings import Settings
from ..models import PlaybackSource, ProviderCamera, ProviderRecording, ResolvedMedia
from . import constants as c
from .events import decode
from .media import seek_offset_at, with_seek

_LOGGER = get_logger(__name__)


class ReolinkProvider:
    provider_id = c.PROVIDER_ID

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._host: Host | None = None
        self._connect_lock = asyncio.Lock()
        self._state_lock = asyncio.Lock()
        self._cameras_lock = asyncio.Lock()
        self._cameras: list[ProviderCamera] | None = None
        self._cameras_stamp = 0.0

    async def _connect(self) -> Host:
        host = Host(
            self._settings.nvr_host,
            self._settings.nvr_username,
            self._settings.nvr_password,
            port=self._settings.nvr_port,
            use_https=self._settings.nvr_use_https,
        )
        try:
            await host.get_host_data()
            await host.get_states()
        except Exception:
            await self._logout(host)
            raise
        _LOGGER.info("Connected to NVR %s (%s)", self._settings.nvr_host, host.model)
        return host

    async def _logout(self, host: Host) -> None:
        try:
            await host.logout()
        except Exception as err:  # noqa: BLE001 - preserve the original failure
            _LOGGER.debug("NVR logout failed during cleanup: %s", err)

    async def _discard(self, host: Host) -> None:
        async with self._connect_lock:
            if self._host is host:
                self._host = None
        await self._logout(host)

    async def _ensure(self) -> Host:
        if self._host is not None:
            return self._host
        async with self._connect_lock:
            if self._host is None:
                self._host = await self._connect()
            return self._host

    def _stream_size(self, host: Host, channel: int) -> tuple[int | None, int | None]:
        settings = getattr(host, "_enc_settings", {}) or {}
        stream_key = f"{self._settings.stream}{c.ENCODING_STREAM_SUFFIX}"
        stream = settings.get(channel, {}).get(stream_key, {})
        width = stream.get(c.ENCODING_WIDTH_KEY)
        height = stream.get(c.ENCODING_HEIGHT_KEY)
        if isinstance(width, int) and isinstance(height, int) and width > 0 and height > 0:
            return width, height
        return None, None

    async def _media_stream(self, channel: int, requested_stream: str) -> str:
        if requested_stream != shared.STREAM_MAIN:
            return requested_stream
        host = await self._ensure()
        settings = getattr(host, "_enc_settings", {}) or {}
        codec = settings.get(channel, {}).get(c.ENCODING_MAIN_STREAM, {}).get(
            c.ENCODING_CODEC_KEY
        )
        if str(codec).lower() == c.CODEC_H265:
            return shared.STREAM_SUB
        return requested_stream

    async def list_cameras(self) -> list[ProviderCamera]:
        async with self._cameras_lock:
            if (
                self._cameras is not None
                and time.monotonic() - self._cameras_stamp
                < shared.CAMERAS_CACHE_TTL_S
            ):
                return self._cameras

            host = await self._ensure()
            await host.get_host_data()
            cameras: list[ProviderCamera] = []
            for channel in host.channels:
                width, height = self._stream_size(host, channel)
                cameras.append(
                    ProviderCamera(
                        channel=channel,
                        name=host.camera_name(channel) or f"Camera {channel}",
                        model=host.camera_model(channel),
                        online=bool(host.camera_online(channel)),
                        width=width,
                        height=height,
                    )
                )
            self._cameras = cameras
            self._cameras_stamp = time.monotonic()
            return cameras

    async def _search(
        self,
        channel: int,
        start: datetime,
        end: datetime,
        split_seconds: int,
        stream: str,
    ) -> list:
        host = await self._ensure()
        _statuses, files = await host.request_vod_files(
            channel,
            start,
            end,
            stream=stream,
            split_time=timedelta(seconds=split_seconds),
        )
        return files

    def _recording(self, vod_file) -> ProviderRecording:
        return ProviderRecording(
            recording_id=vod_file.file_name,
            start=vod_file.start_time,
            end=vod_file.end_time,
            types=decode(getattr(vod_file, "triggers", 0)),
        )

    async def search_events(
        self,
        channel: int,
        start: datetime,
        end: datetime,
        stream: str,
    ) -> list[ProviderRecording]:
        host = await self._ensure()
        if host.camera_uid(channel) == UNKNOWN:
            host._uid[channel] = c.BAICHUAN_UIDLESS_CAMERA
        try:
            _trigger_map, files_by_trigger = await host.baichuan.search_vod_type(
                channel=channel,
                start=start,
                end=end,
                stream=stream,
            )
        except ReolinkError as err:
            _LOGGER.debug(
                "precise event search unavailable for channel %s: %s", channel, err
            )
            files = await self._search(
                channel, start, end, self._settings.split_seconds, stream
            )
            return [self._recording(vod_file) for vod_file in files]

        unique: dict[tuple[str, datetime, datetime], object] = {}
        timezone = host.timezone()
        for trigger, trigger_files in files_by_trigger.items():
            if trigger in (VOD_trigger.NONE, VOD_trigger.TIMER):
                continue
            for vod_file in trigger_files:
                vod_file.tzinfo = timezone
                key = (vod_file.file_name, vod_file.start_time, vod_file.end_time)
                existing = unique.get(key)
                if existing is None:
                    unique[key] = vod_file
                    continue
                existing.bc_triggers = (
                    (existing.bc_triggers or VOD_trigger.NONE)
                    | (vod_file.bc_triggers or trigger)
                )
        files = sorted(unique.values(), key=lambda vod_file: vod_file.start_time)
        return [self._recording(vod_file) for vod_file in files]

    async def resolve_media(self, ref: EventRef) -> ResolvedMedia:
        stream = self._settings.stream
        try:
            stream = await self._media_stream(ref.channel, self._settings.stream)
            timezone = (
                nvr_time.configured_timezone(self._settings)
                or await self.provider_timezone()
            )
            start_local = nvr_time.to_nvr_naive(ref.start, timezone)
            end_local = nvr_time.to_nvr_naive(ref.end, timezone)
            files = await self._search(
                ref.channel,
                start_local,
                end_local,
                shared.THUMB_REFINE_SPLIT_S,
                stream,
            )
            recording_id = files[0].file_name if files else ref.recording_id
            detection_time = ref.start
            for vod_file in files:
                if decode(getattr(vod_file, "triggers", 0)):
                    recording_id = vod_file.file_name
                    detection_time = vod_file.start_time
                    break
            return ResolvedMedia(
                recording_id=recording_id,
                stream=stream,
                detection_offset=seek_offset_at(recording_id, detection_time),
                event_end_offset=seek_offset_at(recording_id, ref.end),
            )
        except Exception as err:  # noqa: BLE001 - preserve the current media fallback
            _LOGGER.debug("thumbnail refine failed: %s", err)
        return ResolvedMedia(
            recording_id=ref.recording_id,
            stream=stream,
            detection_offset=seek_offset_at(ref.recording_id, ref.start),
            event_end_offset=seek_offset_at(ref.recording_id, ref.end),
        )

    async def playback_source(
        self,
        channel: int,
        recording_id: str,
        stream: str,
        offset: int,
    ) -> PlaybackSource:
        host = await self._ensure()
        _mime, source_url = await host.get_vod_source(
            channel,
            recording_id,
            stream=stream,
            request_type=VodRequestType.FLV,
        )
        return PlaybackSource(
            url=with_seek(source_url, offset),
            input_format=c.FFMPEG_INPUT_FORMAT,
            verify_tls=c.TLS_VERIFY,
        )

    async def provider_timezone(self):
        host = await self._ensure()
        return host.timezone()

    async def is_reachable(self) -> bool:
        host: Host | None = None
        try:
            async with self._state_lock:
                host = await self._ensure()
                await host.get_state(shared.NVR_HEALTH_COMMAND)
            return True
        except Exception as err:  # noqa: BLE001 - health reports any provider failure
            _LOGGER.warning("NVR not reachable: %s", err)
            if host is not None:
                await self._discard(host)
            return False

    async def keepalive(self) -> bool:
        host: Host | None = None
        try:
            async with self._state_lock:
                host = await self._ensure()
                await host.get_states()
            return True
        except Exception as err:  # noqa: BLE001 - keepalive failures are non-fatal
            _LOGGER.warning("NVR keepalive failed: %s", err)
            if host is not None:
                await self._discard(host)
            return False

    async def close(self) -> None:
        async with self._connect_lock:
            host = self._host
            if host is not None:
                self._host = None
        if host is not None:
            await self._logout(host)
