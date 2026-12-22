"""FastAPI application: wires settings, the NVR client, API routers and the SPA."""
from __future__ import annotations

import asyncio
import os
from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import constants as c
from . import events_service, nvr_activity, thumb_prefetch
from .events_cache import create_events_cache
from .ffmpeg_limiter import FfmpegLimiter
from .logging_setup import get_logger, setup_logging
from .providers.factory import create_provider
from .range_window import preset_key
from .routers import cameras, events, health, maintenance, media
from .runtime_status import RuntimeStatus
from .settings import get_settings as load_settings
from .thumb_store import create_thumb_store


async def _forever(
    name: str,
    interval: float,
    step: Callable[[], Awaitable[None]],
    initial_delay: float = 0.0,
    on_error: Callable[[Exception | None], None] | None = None,
) -> None:
    """Repeat `step` for the lifetime of the add-on.

    A background task that raises is gone until the next restart, taking auto-refresh
    or prefetching with it and leaving no clue in the log, so every failure is caught
    and reported. Repeated failures back off to avoid hammering an NVR that is down.
    """
    logger = get_logger(__name__)
    delay = initial_delay
    failures = 0
    while True:
        if delay:
            await asyncio.sleep(delay)
        try:
            await step()
            failures = 0
            if on_error is not None:
                on_error(None)
        except asyncio.CancelledError:
            raise
        except Exception as err:  # noqa: BLE001 - a background loop must outlive any failure
            failures += 1
            if on_error is not None:
                on_error(err)
            logger.warning("%s failed (%d in a row): %s", name, failures, err)
        delay = min(interval * 2**failures, c.LOOP_BACKOFF_MAX_S) if failures else interval


async def _refresh_default_range(app: FastAPI) -> int:
    """Re-scan the NVR for the range the panel opens on, and report how many events it holds."""
    page = await events_service.list_events(
        app.state.provider,
        app.state.settings,
        app.state.events_cache,
        c.WARMUP_RANGE_ID,
        None,
        None,
        None,
        None,
        c.DEFAULT_PAGE,
        c.DEFAULT_PAGE_SIZE,
        app.state.runtime_status,
        True,
    )
    return page.total


async def _prefetch_thumbnails(app: FastAPI) -> None:
    settings = app.state.settings
    peeked = app.state.events_cache.peek(
        preset_key(c.WARMUP_RANGE_ID, settings.stream), touch=False
    )
    if peeked is None:
        return
    _age, cached_events = peeked
    await thumb_prefetch.run(
        app.state.provider,
        app.state.ffmpeg_limiter,
        app.state.thumb_cache,
        cached_events,
    )


async def _maintenance(app: FastAPI) -> None:
    """One NVR pass per cycle, then all remaining work done here rather than on open.

    Events are re-scanned first and awaited so the thumbnails that follow cover anything
    new; splitting these across two timers left a fresh event without an image until the
    next prefetch happened to come round.
    """
    settings = app.state.settings
    if not settings.is_configured or nvr_activity.is_busy():
        return
    if settings.background_event_refresh:
        total = await _refresh_default_range(app)
        if total != getattr(app.state, "event_total", None):
            app.state.event_total = total
            get_logger(__name__).info(
                "range %s now holds %d events", c.WARMUP_RANGE_ID, total
            )
        # Active rolling ranges stay warm too; the default one was just rebuilt.
        app.state.events_cache.refresh_active_rolling(
            skip=preset_key(c.WARMUP_RANGE_ID, settings.stream)
        )
    if settings.background_thumbnail_prefetch:
        await _prefetch_thumbnails(app)


async def _keepalive(app: FastAPI) -> None:
    if not app.state.settings.is_configured:
        return
    reachable = await app.state.provider.keepalive()
    app.state.runtime_status.set_nvr_reachable(reachable)


@asynccontextmanager
async def _lifespan(app: FastAPI):
    settings = load_settings()
    setup_logging(settings.log_level)
    logger = get_logger(__name__)

    app.state.settings = settings
    app.state.provider = create_provider(settings)
    app.state.thumb_cache = create_thumb_store(
        settings.thumb_cache_max_items,
        settings.thumb_cache_max_mb * c.BYTES_PER_MIB,
    )
    app.state.events_cache = create_events_cache()
    app.state.ffmpeg_limiter = FfmpegLimiter(settings.max_parallel_ffmpeg)
    app.state.runtime_status = RuntimeStatus()
    logger.info(
        "background event refresh=%s, thumbnail prefetch=%s, max parallel ffmpeg=%d, "
        "thumbnail cache=%d items/%d MiB",
        settings.background_event_refresh,
        settings.background_thumbnail_prefetch,
        settings.max_parallel_ffmpeg,
        settings.thumb_cache_max_items,
        settings.thumb_cache_max_mb,
    )
    if not settings.is_configured:
        logger.warning("NVR not configured; set host/credentials in the add-on options.")

    tasks = [
        asyncio.create_task(
            _forever(
                "NVR keepalive",
                c.KEEPALIVE_INTERVAL_S,
                lambda: _keepalive(app),
                initial_delay=c.KEEPALIVE_INTERVAL_S,
            )
        )
    ]
    if settings.background_event_refresh or settings.background_thumbnail_prefetch:
        tasks.append(
            asyncio.create_task(
                _forever(
                    "background refresh",
                    c.AUTO_REFRESH_INTERVAL_S,
                    lambda: _maintenance(app),
                    on_error=app.state.runtime_status.set_background_error,
                )
            )
        )
    try:
        yield
    finally:
        for task in tasks:
            task.cancel()
        for task in tasks:
            with suppress(asyncio.CancelledError):
                await task
        await app.state.events_cache.close()
        await app.state.provider.close()


def create_app() -> FastAPI:
    app = FastAPI(title="Reolink Motion Viewer", lifespan=_lifespan)

    for router in (
        health.router,
        cameras.router,
        events.router,
        media.router,
        maintenance.router,
    ):
        app.include_router(router, prefix=c.API_PREFIX)

    settings = load_settings()
    if os.path.isdir(settings.web_dir):
        favicon_path = os.path.join(settings.web_dir, c.FAVICON_FILE)
        if os.path.isfile(favicon_path):

            @app.get(c.ROUTE_FAVICON, include_in_schema=False)
            async def favicon() -> FileResponse:
                return FileResponse(favicon_path, media_type=c.FAVICON_MIME)

        app.mount("/", StaticFiles(directory=settings.web_dir, html=True), name="web")

    return app


app = create_app()
