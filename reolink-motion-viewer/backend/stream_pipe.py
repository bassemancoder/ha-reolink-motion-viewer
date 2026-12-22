"""Pipes a provider's HTTP playback stream into ffmpeg's stdin.

The provider controls its TLS policy while credentials remain out of ffmpeg arguments.
"""
from __future__ import annotations

import asyncio
from contextlib import suppress

import aiohttp

from . import constants as c
from .logging_setup import get_logger
from .providers.models import PlaybackSource

_LOGGER = get_logger(__name__)


async def _pump(source: PlaybackSource, proc: asyncio.subprocess.Process) -> None:
    timeout = aiohttp.ClientTimeout(total=None, sock_connect=c.HTTP_STREAM_TIMEOUT_S,
                                    sock_read=c.HTTP_STREAM_TIMEOUT_S)
    try:
        async with (
            aiohttp.ClientSession(timeout=timeout) as session,
            session.get(source.url, ssl=source.verify_tls) as resp,
        ):
            async for chunk in resp.content.iter_chunked(c.HTTP_STREAM_CHUNK):
                if proc.stdin is None:
                    break
                proc.stdin.write(chunk)
                await proc.stdin.drain()
    except (ConnectionResetError, BrokenPipeError, asyncio.CancelledError):
        pass
    except Exception as err:  # noqa: BLE001 - streaming errors end the pump quietly
        _LOGGER.debug("stream pump ended: %s", err)
    finally:
        if proc.stdin is not None:
            with suppress(Exception):
                proc.stdin.close()


async def spawn(
    source: PlaybackSource, ff_args: list[str]
) -> tuple[asyncio.subprocess.Process, asyncio.Task, asyncio.Task[bytes]]:
    proc = await asyncio.create_subprocess_exec(
        *ff_args,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    pump_task = asyncio.create_task(_pump(source, proc))
    stderr_task = asyncio.create_task(proc.stderr.read())
    return proc, pump_task, stderr_task


async def terminate(
    proc: asyncio.subprocess.Process,
    pump_task: asyncio.Task,
    stderr_task: asyncio.Task[bytes],
) -> None:
    """Stop ffmpeg and release the NVR playback connection.

    A browser dropping a clip cancels the caller, so every await here would otherwise
    raise CancelledError and skip the rest of the teardown, leaving the connection to
    the NVR open. The NVR serves only a few at once, so leaked sessions make the next
    clip crawl. ffmpeg is killed first to unblock the pump, and the waits are shielded
    so cancellation cannot cut the cleanup short.
    """
    if proc.returncode is None:
        with suppress(ProcessLookupError):
            proc.kill()
    pump_task.cancel()
    for pending in (pump_task, stderr_task, asyncio.ensure_future(proc.wait())):
        with suppress(asyncio.CancelledError, Exception):
            await asyncio.shield(pending)
