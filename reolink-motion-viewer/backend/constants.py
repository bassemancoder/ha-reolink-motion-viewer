"""Central location for every literal used by the backend.

Rule for this project: no magic numbers or bare strings scattered across modules.
Anything configurable, any key, route, header, default or ffmpeg argument lives here.
"""

# --- Option keys (as written in /data/options.json by the HA supervisor) ---
OPTIONS_PATH = "/data/options.json"
OPT_PROVIDER = "provider"
OPT_NVR_HOST = "nvr_host"
OPT_NVR_PORT = "nvr_port"
OPT_NVR_USE_HTTPS = "nvr_use_https"
OPT_NVR_USERNAME = "nvr_username"
OPT_NVR_PASSWORD = "nvr_password"
OPT_TIMEZONE = "timezone"
OPT_SPLIT_SECONDS = "split_seconds"
OPT_STREAM = "stream"
OPT_BACKGROUND_EVENT_REFRESH = "background_event_refresh"
OPT_BACKGROUND_THUMBNAIL_PREFETCH = "background_thumbnail_prefetch"
OPT_MAX_PARALLEL_FFMPEG = "max_parallel_ffmpeg"
OPT_THUMB_CACHE_MAX_ITEMS = "thumb_cache_max_items"
OPT_THUMB_CACHE_MAX_MB = "thumb_cache_max_mb"

# --- Environment fallbacks (used for local dev outside HA) ---
ENV_PROVIDER = "NVR_PROVIDER"
ENV_NVR_HOST = "NVR_HOST"
ENV_NVR_PORT = "NVR_PORT"
ENV_NVR_USE_HTTPS = "NVR_USE_HTTPS"
ENV_NVR_USERNAME = "NVR_USER"
ENV_NVR_PASSWORD = "NVR_PASS"
ENV_TIMEZONE = "NVR_TIMEZONE"
ENV_SPLIT_SECONDS = "SPLIT_SECONDS"
ENV_STREAM = "STREAM"
ENV_BACKGROUND_EVENT_REFRESH = "BACKGROUND_EVENT_REFRESH"
ENV_BACKGROUND_THUMBNAIL_PREFETCH = "BACKGROUND_THUMBNAIL_PREFETCH"
ENV_MAX_PARALLEL_FFMPEG = "MAX_PARALLEL_FFMPEG"
ENV_THUMB_CACHE_MAX_ITEMS = "THUMB_CACHE_MAX_ITEMS"
ENV_THUMB_CACHE_MAX_MB = "THUMB_CACHE_MAX_MB"
ENV_WEB_DIR = "WEB_DIR"
ENV_LOG_LEVEL = "LOG_LEVEL"

# --- Defaults ---
PROVIDER_REOLINK = "reolink"
DEFAULT_PROVIDER = PROVIDER_REOLINK
# Port and HTTPS default to "unset" so reolink_aio probes for the working endpoint.
# Reolink NVRs commonly redirect plain HTTP to HTTPS, which otherwise surfaces as a
# 302 error and a slower fallback login on every start.
DEFAULT_NVR_PORT = None
DEFAULT_USE_HTTPS = None
LEGACY_HTTP_PORT = 80
# Blank timezone means "auto": use the timezone the NVR reports. An explicit IANA
# name (e.g. "America/Toronto") overrides it.
DEFAULT_TIMEZONE = ""
TZ_AUTO_VALUE = "auto"
DEFAULT_SPLIT_SECONDS = 60
MIN_SPLIT_SECONDS = 10
MAX_SPLIT_SECONDS = 3600
DEFAULT_BACKGROUND_EVENT_REFRESH = True
DEFAULT_BACKGROUND_THUMBNAIL_PREFETCH = True
DEFAULT_MAX_PARALLEL_FFMPEG = 1
MIN_PARALLEL_FFMPEG = 1
MAX_PARALLEL_FFMPEG = 16
DEFAULT_THUMB_CACHE_MAX_ITEMS = 1000
MIN_THUMB_CACHE_MAX_ITEMS = 100
MAX_THUMB_CACHE_MAX_ITEMS = 10000
DEFAULT_THUMB_CACHE_MAX_MB = 40
MIN_THUMB_CACHE_MAX_MB = 10
MAX_THUMB_CACHE_MAX_MB = 1024
BYTES_PER_MIB = 1024 * 1024
DEFAULT_LOG_LEVEL = "INFO"

# --- Stream selection ---
STREAM_SUB = "sub"
STREAM_MAIN = "main"
DEFAULT_STREAM = STREAM_SUB
VALID_STREAMS = (STREAM_SUB, STREAM_MAIN)

# --- HTTP server / static assets ---
SERVER_HOST = "0.0.0.0"
SERVER_PORT = 8099
WEB_DIR_DEFAULT = "/app/web"
INDEX_FILE = "index.html"
STATIC_MOUNT = "/assets"
ASSETS_DIRNAME = "assets"
FAVICON_FILE = "favicon.svg"
FAVICON_MIME = "image/svg+xml"

# --- App metadata ---
# The add-on version lives in config.yaml (single source of truth). The backend reads
# it from there at runtime and exposes it via the health endpoint for the UI.
CONFIG_YAML_NAME = "config.yaml"
CONFIG_VERSION_PATTERN = r'^version:\s*"?([^"\s]+)"?'
APP_VERSION_FALLBACK = "dev"

# --- API routes ---
API_PREFIX = "/api"
ROUTE_HEALTH = "/health"
ROUTE_CAMERAS = "/cameras"
ROUTE_EVENTS = "/events"
ROUTE_THUMB = "/thumb/{event_id}"
ROUTE_VIDEO = "/video/{event_id}"
ROUTE_MAINTENANCE_RESCAN = "/maintenance/rescan"
ROUTE_MAINTENANCE_THUMBNAILS = "/maintenance/thumbnails"
ROUTE_FAVICON = "/favicon.ico"

# --- Query parameter names ---
QP_FROM = "from"
QP_TO = "to"
QP_RANGE = "range"
QP_CAMERAS = "cameras"
QP_TYPES = "types"
QP_PAGE = "page"
QP_PAGE_SIZE = "page_size"
QP_FRESH = "fresh"

# --- Date-range presets (mirrors the frontend). Preset -> hours back from now. ---
RANGE_CUSTOM = "custom"
DEFAULT_RANGE = "24h"
PRESET_HOURS = {"12h": 12, "24h": 24, "2d": 48, "7d": 24 * 7}

# --- Events cache (ephemeral, stale-while-revalidate) ---
# Unfiltered events for a range are cached once; camera/type/pagination are applied
# in memory so filter changes never re-hit the NVR. Rolling ranges are refreshed in
# the background so a range stays warm without blocking the user.
EVENTS_CACHE_FRESH_TTL_S = 20
EVENTS_CACHE_MAX_ENTRIES = 24
ROLLING_THRESHOLD_S = 120
# A larger cached preset can serve a smaller one if it is at most this old (keeps the
# derived window contained in the cached window).
EVENTS_CACHE_REUSE_MAX_AGE_S = 600
# Periodically rebuild rolling ranges so the panel is never stale on open.
AUTO_REFRESH_INTERVAL_S = 300  # 5 minutes
# Only auto-refresh ranges viewed within this window (avoids refreshing abandoned ones).
CACHE_ACTIVE_WINDOW_S = 1800  # 30 minutes
# A rebuild returning less than this fraction of the cached events is treated as the
# NVR answering while busy, and is ignored unless it keeps saying so for this long.
SUSPECT_SHRINK_RATIO = 0.5
SUSPECT_SHRINK_MAX_AGE_S = 900  # 15 minutes
# Rolling refreshes replace an overlapping tail per camera, then periodically re-scan
# the whole range to recover delayed recordings or NVR clock discontinuities.
EVENT_SCAN_INCREMENTAL_OVERLAP_S = 300  # 5 minutes
EVENT_SCAN_FULL_RECONCILE_S = 3600  # 1 hour
EVENT_SCAN_MODE_FULL = "full"
EVENT_SCAN_MODE_INCREMENTAL = "incremental"
CHANNEL_SCAN_OK = "ok"
CHANNEL_SCAN_FAILED = "failed"
CHANNEL_SCAN_OFFLINE = "offline"
CHANNEL_SCAN_SUSPECT = "suspect"
# Preset built in the background at startup so the first page open is already warm.
# Matches the frontend's default range.
WARMUP_RANGE_ID = "24h"

# --- Camera list cache ---
# Cameras change rarely, but re-reading host data on every request costs an extra NVR
# round trip; a short TTL keeps the list dynamic while making repeat calls free.
CAMERAS_CACHE_TTL_S = 300  # 5 minutes

# --- Connection keep-alive (avoids cold re-login after idle token expiry) ---
KEEPALIVE_INTERVAL_S = 240
NVR_HEALTH_COMMAND = "GetTime"
# Ceiling for the exponential backoff a failing background loop applies.
LOOP_BACKOFF_MAX_S = 1800  # 30 minutes

# --- Pagination / range limits ---
DEFAULT_PAGE = 1
DEFAULT_PAGE_SIZE = 60
MAX_PAGE_SIZE = 200
MAX_RANGE_DAYS = 31

# --- Event id encoding (stateless; no DB) ---
EVENT_ID_SEP = "|"
EVENT_ID_FIELDS = 4  # channel, file_name, start_epoch, end_epoch

# --- Ingress ---
HEADER_INGRESS_PATH = "X-Ingress-Path"

# --- Trigger handling ---
# --- Datetime formats ---
ISO_DATE_FORMAT = "%Y-%m-%d"

# --- ffmpeg ---
# The NVR only serves the FLV playback stream over HTTPS with a self-signed cert.
# We fetch it in Python (TLS verification off) and pipe it into ffmpeg's stdin, which
# behaves identically on the Windows dev box and the Alpine add-on.
FFMPEG_BIN = "ffmpeg"
FFMPEG_PRIORITY_CLIP = 0
FFMPEG_PRIORITY_THUMBNAIL = 1
FFMPEG_PRIORITY_BACKGROUND = 2
FF_LOGLEVEL = "error"
FF_PROBESIZE = "5M"
FF_ANALYZEDURATION = "5M"
FF_BACKGROUND_THREADS = "1"
FF_PIPE_IN = "pipe:0"
FF_PIPE_OUT = "pipe:1"
FF_STDOUT_CHUNK = 65536
PROCESS_NICE_BIN = "nice"
PROCESS_NICE_LEVEL_ARG = "-n"
THUMB_PREFETCH_NICE_LEVEL = "10"
POSIX_OS_NAME = "posix"
THUMB_WIDTH = 480
THUMB_QSCALE = "4"
# Fine split (seconds) used to pinpoint the actual detection moment for the thumbnail.
# Kept at 1s: coarser windows (e.g. 5s) start several seconds before the subject
# actually appears, so the thumbnail lands on an empty pre-motion frame. A 1s window
# localizes the first trigger tightly; the NVR's keyframe seek then drifts ~2s forward,
# landing right on the subject.
THUMB_REFINE_SPLIT_S = 1
# Bump when thumbnail generation changes so cached (immutable) thumbnails are refetched.
THUMB_URL_VERSION = "5"
THUMB_MIME = "image/jpeg"
VIDEO_MIME = "video/mp4"
CLIP_PAD_SECONDS = 2
CLIP_MAX_SECONDS = 300
# Seconds of lead-in before the detected motion where clip playback begins, so the
# viewer sees the subject arrive instead of starting at the (up to a minute earlier)
# event-window boundary. Set slightly above the target ~5s because the NVR's keyframe
# seek snaps ~2-3s forward, which would otherwise shorten the visible lead-in.
CLIP_LEAD_SECONDS = 7
# Bump when clip generation changes so cached (immutable) clips are refetched.
CLIP_URL_VERSION = "3"
FFMPEG_THUMB_TIMEOUT_S = 30

# --- NVR stream fetch ---
HTTP_STREAM_CHUNK = 65536
HTTP_STREAM_TIMEOUT_S = 30

# --- Thumbnail cache (on disk, survives restarts) ---
# Thumbnails are expensive to produce and never change, so they are kept on disk under
# the add-on's data volume rather than in RAM, which is the scarce resource on a Pi.
# The directory is versioned so bumping THUMB_URL_VERSION invalidates old images.
THUMB_DIR = "/data/thumbs"
THUMB_DIR_FALLBACK = "/tmp/reolink-thumbs"
THUMB_FILE_SUFFIX = ".jpg"
THUMB_TEMP_SUFFIX = ".part"
THUMB_CACHE_CONTROL = "public, max-age=604800, immutable"

# --- Thumbnail prefetch ---
# The add-on runs all the time, so thumbnails for events that already happened are
# rendered in the background instead of when the panel is opened. Keep prefetch
# sequential and paused even when foreground work may use a higher ffmpeg limit.
THUMB_PREFETCH_MAX_ITEMS = 60
THUMB_PREFETCH_FAIR_ITEMS = THUMB_PREFETCH_MAX_ITEMS // 2
# Keep a cache rebuild from holding a Pi core for minutes. Missing work rolls into the
# next five-minute maintenance cycle; foreground thumbnail and clip requests are exempt.
THUMB_PREFETCH_BATCH_SIZE = 4
THUMB_PREFETCH_PAUSE_S = 2.0

VIDEO_CACHE_CONTROL = "public, max-age=604800, immutable"
HEADER_CACHE_CONTROL = "Cache-Control"
HEADER_ETAG = "ETag"
HEADER_IF_NONE_MATCH = "if-none-match"
