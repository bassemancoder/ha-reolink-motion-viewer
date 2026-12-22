"""ffmpeg-backed thumbnail and clip generation. Streams bytes, writes nothing to disk."""
from __future__ import annotations

import asyncio
import os
from collections.abc import AsyncIterator, Awaitable, Callable

from . import constants as c
from . import nvr_activity, stream_pipe
from .event_ids import EventRef
from .ffmpeg_limiter import FfmpegLimiter
from .providers.base import RecordingProvider


def _input_args(input_format: str, decode_threads: str | None = None) -> list[str]:
    args = [
        c.FFMPEG_BIN, "-hide_banner", "-loglevel", c.FF_LOGLEVEL,
        "-probesize", c.FF_PROBESIZE, "-analyzeduration", c.FF_ANALYZEDURATION,
    ]
    if decode_threads is not None:
        args.extend(("-threads", decode_threads))
    args.extend(("-f", input_format, "-i", c.FF_PIPE_IN))
    return args


def _thumb_args(input_format: str, background: bool = False) -> list[str]:
    args = [
        *_input_args(input_format, c.FF_BACKGROUND_THREADS if background else None),
        "-frames:v", "1",
        "-vf", f"scale={c.THUMB_WIDTH}:-1",
        "-q:v", c.THUMB_QSCALE,
        "-f", "image2pipe", "-vcodec", "mjpeg",
        c.FF_PIPE_OUT,
    ]
    if background and os.name == c.POSIX_OS_NAME:
        return [
            c.PROCESS_NICE_BIN,
            c.PROCESS_NICE_LEVEL_ARG,
            c.THUMB_PREFETCH_NICE_LEVEL,
            *args,
        ]
    return args


def _clip_args(input_format: str, duration: int) -> list[str]:
    return [
        *_input_args(input_format),
        "-t", str(duration),
        "-c", "copy",
        "-movflags", "frag_keyframe+empty_moov+default_base_moof",
        "-f", "mp4",
        c.FF_PIPE_OUT,
    ]


async def thumbnail(
    provider: RecordingProvider,
    ffmpeg_limiter: FfmpegLimiter,
    ref: EventRef,
    *,
    background: bool = False,
) -> bytes:
    priority = (
        c.FFMPEG_PRIORITY_BACKGROUND if background else c.FFMPEG_PRIORITY_THUMBNAIL
    )
    async with ffmpeg_limiter.slot(priority), nvr_activity.media_in_flight():
        media = await provider.resolve_media(ref)
        source = await provider.playback_source(
            ref.channel,
            media.recording_id,
            media.stream,
            media.detection_offset,
        )
        proc, pump_task, stderr_task = await stream_pipe.spawn(
            source, _thumb_args(source.input_format, background)
        )
        try:
            stdout, stderr = await asyncio.wait_for(
                asyncio.gather(proc.stdout.read(), stderr_task),
                c.FFMPEG_THUMB_TIMEOUT_S,
            )
        except TimeoutError as err:
            raise RuntimeError("thumbnail generation timed out") from err
        finally:
            await stream_pipe.terminate(proc, pump_task, stderr_task)
    if not stdout:
        raise RuntimeError(f"ffmpeg produced no thumbnail: {stderr.decode(errors='ignore')[:200]}")
    return stdout


async def clip(
    provider: RecordingProvider,
    ffmpeg_limiter: FfmpegLimiter,
    ref: EventRef,
    is_disconnected: Callable[[], Awaitable[bool]] | None = None,
) -> AsyncIterator[bytes]:
    async with (
        ffmpeg_limiter.slot(c.FFMPEG_PRIORITY_CLIP),
        nvr_activity.media_in_flight(),
    ):
        media = await provider.resolve_media(ref)
        start_offset = max(0, media.detection_offset - c.CLIP_LEAD_SECONDS)
        duration = max(
            1,
            min(
                media.event_end_offset - start_offset + c.CLIP_PAD_SECONDS,
                c.CLIP_MAX_SECONDS,
            ),
        )
        source = await provider.playback_source(
            ref.channel,
            media.recording_id,
            media.stream,
            start_offset,
        )
        proc, pump_task, stderr_task = await stream_pipe.spawn(
            source, _clip_args(source.input_format, duration)
        )
        try:
            while True:
                if is_disconnected is not None and await is_disconnected():
                    break
                chunk = await proc.stdout.read(c.FF_STDOUT_CHUNK)
                if not chunk:
                    break
                yield chunk
        finally:
            await stream_pipe.terminate(proc, pump_task, stderr_task)
