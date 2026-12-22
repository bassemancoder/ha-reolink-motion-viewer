"""Runtime settings, loaded from /data/options.json with environment fallbacks.

In production the HA supervisor writes the add-on options to a JSON file. For local
development the same values can be supplied through environment variables so the
backend can run and be tested outside of Home Assistant.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from functools import lru_cache

from . import constants as c


@dataclass(frozen=True)
class Settings:
    provider: str
    nvr_host: str
    nvr_port: int | None
    nvr_use_https: bool | None
    nvr_username: str
    nvr_password: str
    timezone: str
    split_seconds: int
    stream: str
    background_event_refresh: bool
    background_thumbnail_prefetch: bool
    max_parallel_ffmpeg: int
    thumb_cache_max_items: int
    thumb_cache_max_mb: int
    web_dir: str
    log_level: str

    @property
    def is_configured(self) -> bool:
        return bool(self.nvr_host and self.nvr_username)


def _load_options_file(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (FileNotFoundError, ValueError):
        return {}


def _pick(options: dict, option_key: str, env_key: str, default):
    if option_key in options and options[option_key] not in (None, ""):
        return options[option_key]
    env_value = os.environ.get(env_key)
    if env_value not in (None, ""):
        return env_value
    return default


def _as_bool(value) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ("1", "true", "yes", "on")


def _as_config_bool(value, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    normalized = str(value).strip().lower()
    if normalized in ("1", "true", "yes", "on"):
        return True
    if normalized in ("0", "false", "no", "off"):
        return False
    return default


# Left unset, port and HTTPS are decided by reolink_aio probing the NVR.
def _as_optional_int(value) -> int | None:
    try:
        return int(value) or None
    except (TypeError, ValueError):
        return None


def _as_optional_bool(value) -> bool | None:
    if value in (None, ""):
        return None
    return _as_bool(value)


def _as_int(value, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _clamp(value: int, low: int, high: int) -> int:
    return max(low, min(high, value))


def _connection_options(options: dict) -> tuple[int | None, bool | None]:
    port = _as_optional_int(
        _pick(options, c.OPT_NVR_PORT, c.ENV_NVR_PORT, c.DEFAULT_NVR_PORT)
    )
    use_https = _as_optional_bool(
        _pick(options, c.OPT_NVR_USE_HTTPS, c.ENV_NVR_USE_HTTPS, c.DEFAULT_USE_HTTPS)
    )
    if port == c.LEGACY_HTTP_PORT and use_https is False:
        return c.DEFAULT_NVR_PORT, c.DEFAULT_USE_HTTPS
    return port, use_https


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    options = _load_options_file(c.OPTIONS_PATH)
    nvr_port, nvr_use_https = _connection_options(options)

    split = _as_int(
        _pick(options, c.OPT_SPLIT_SECONDS, c.ENV_SPLIT_SECONDS, c.DEFAULT_SPLIT_SECONDS),
        c.DEFAULT_SPLIT_SECONDS,
    )
    max_parallel_ffmpeg = _as_int(
        _pick(
            options,
            c.OPT_MAX_PARALLEL_FFMPEG,
            c.ENV_MAX_PARALLEL_FFMPEG,
            c.DEFAULT_MAX_PARALLEL_FFMPEG,
        ),
        c.DEFAULT_MAX_PARALLEL_FFMPEG,
    )
    thumb_cache_max_items = _as_int(
        _pick(
            options,
            c.OPT_THUMB_CACHE_MAX_ITEMS,
            c.ENV_THUMB_CACHE_MAX_ITEMS,
            c.DEFAULT_THUMB_CACHE_MAX_ITEMS,
        ),
        c.DEFAULT_THUMB_CACHE_MAX_ITEMS,
    )
    thumb_cache_max_mb = _as_int(
        _pick(
            options,
            c.OPT_THUMB_CACHE_MAX_MB,
            c.ENV_THUMB_CACHE_MAX_MB,
            c.DEFAULT_THUMB_CACHE_MAX_MB,
        ),
        c.DEFAULT_THUMB_CACHE_MAX_MB,
    )
    stream = str(_pick(options, c.OPT_STREAM, c.ENV_STREAM, c.DEFAULT_STREAM)).lower()
    if stream not in c.VALID_STREAMS:
        stream = c.DEFAULT_STREAM

    return Settings(
        provider=str(
            _pick(options, c.OPT_PROVIDER, c.ENV_PROVIDER, c.DEFAULT_PROVIDER)
        ).lower(),
        nvr_host=str(_pick(options, c.OPT_NVR_HOST, c.ENV_NVR_HOST, "")),
        nvr_port=nvr_port,
        nvr_use_https=nvr_use_https,
        nvr_username=str(_pick(options, c.OPT_NVR_USERNAME, c.ENV_NVR_USERNAME, "")),
        nvr_password=str(_pick(options, c.OPT_NVR_PASSWORD, c.ENV_NVR_PASSWORD, "")),
        timezone=str(_pick(options, c.OPT_TIMEZONE, c.ENV_TIMEZONE, c.DEFAULT_TIMEZONE))
        or c.DEFAULT_TIMEZONE,
        split_seconds=_clamp(split, c.MIN_SPLIT_SECONDS, c.MAX_SPLIT_SECONDS),
        stream=stream,
        background_event_refresh=_as_config_bool(
            _pick(
                options,
                c.OPT_BACKGROUND_EVENT_REFRESH,
                c.ENV_BACKGROUND_EVENT_REFRESH,
                c.DEFAULT_BACKGROUND_EVENT_REFRESH,
            ),
            c.DEFAULT_BACKGROUND_EVENT_REFRESH,
        ),
        background_thumbnail_prefetch=_as_config_bool(
            _pick(
                options,
                c.OPT_BACKGROUND_THUMBNAIL_PREFETCH,
                c.ENV_BACKGROUND_THUMBNAIL_PREFETCH,
                c.DEFAULT_BACKGROUND_THUMBNAIL_PREFETCH,
            ),
            c.DEFAULT_BACKGROUND_THUMBNAIL_PREFETCH,
        ),
        max_parallel_ffmpeg=_clamp(
            max_parallel_ffmpeg,
            c.MIN_PARALLEL_FFMPEG,
            c.MAX_PARALLEL_FFMPEG,
        ),
        thumb_cache_max_items=_clamp(
            thumb_cache_max_items,
            c.MIN_THUMB_CACHE_MAX_ITEMS,
            c.MAX_THUMB_CACHE_MAX_ITEMS,
        ),
        thumb_cache_max_mb=_clamp(
            thumb_cache_max_mb,
            c.MIN_THUMB_CACHE_MAX_MB,
            c.MAX_THUMB_CACHE_MAX_MB,
        ),
        web_dir=os.environ.get(c.ENV_WEB_DIR, c.WEB_DIR_DEFAULT),
        log_level=os.environ.get(c.ENV_LOG_LEVEL, c.DEFAULT_LOG_LEVEL),
    )
