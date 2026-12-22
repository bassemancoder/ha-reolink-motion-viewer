// Central location for every literal used by the frontend: routes, labels, sizes, colors.
// Keep components free of magic strings/numbers by importing from here.

import type { RangePreset } from "./types";

// --- API (relative paths keep everything working behind HA ingress) ---
export const API_BASE = "api";
export const API_HEALTH = `${API_BASE}/health`;
export const API_CAMERAS = `${API_BASE}/cameras`;
export const API_EVENTS = `${API_BASE}/events`;
export const API_MAINTENANCE_RESCAN = `${API_BASE}/maintenance/rescan`;
export const API_MAINTENANCE_THUMBNAILS = `${API_BASE}/maintenance/thumbnails`;
export const STATUS_PAGE_HASH = "#status";

// --- Query parameter names (must match the backend) ---
export const QP = {
  from: "from",
  to: "to",
  range: "range",
  cameras: "cameras",
  types: "types",
  page: "page",
  pageSize: "page_size",
  fresh: "fresh",
} as const;
export const THUMB_RETRY_QUERY_PARAM = "retry";

// --- Pagination ---
export const PAGE_SIZE = 60;
export const EXPORT_PAGE_SIZE = 200;
export const FIRST_PAGE = 1;
export const INFINITE_SCROLL_ROOT_MARGIN = "600px 0px";

// --- Browser storage ---
export const FILTER_STORAGE_KEY = "reolink-motion-viewer:filters";
export const FILTER_STORAGE_VERSION = 1;
export const ISO_DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/;
export const BYTES_PER_SIZE_UNIT = 1024;
export const DATA_SIZE_UNITS = ["B", "KiB", "MiB", "GiB"] as const;
export const CSV_COLUMNS = ["Camera", "Start", "End", "Duration", "Event types"] as const;
export const CSV_FILE_PREFIX = "motion-events";
export const CSV_MIME_TYPE = "text/csv;charset=utf-8";
export const DOWNLOAD_URL_REVOKE_DELAY_MS = 1000;

// --- Date range presets (custom is handled separately) ---
export const RANGE_PRESETS: ReadonlyArray<{ value: RangePreset; label: string; hours: number }> = [
  { value: "12h", label: "12h", hours: 12 },
  { value: "24h", label: "24h", hours: 24 },
  { value: "2d", label: "2d", hours: 24 * 2 },
  { value: "7d", label: "7d", hours: 24 * 7 },
];
export const CUSTOM_PRESET: RangePreset = "custom";
export const DEFAULT_PRESET: RangePreset = "24h";

// Event types selected on first load (empty = all). "Clear" resets to all types.
export const DEFAULT_TYPES: string[] = ["person", "vehicle"];

// --- UI text ---
export const TEXT = {
  appTitle: "Motion Viewer",
  systemStatus: "System status",
  backToEvents: "Back to events",
  loadingStatus: "Loading system status",
  overallStatus: "Overall status",
  statusHealthy: "Healthy",
  statusUnavailable: "Unavailable",
  statusConnecting: "Connecting",
  statusUnconfigured: "Not configured",
  eventScanning: "Event scanning",
  scanState: "Current state",
  scanRunning: "Running",
  scanIdle: "Idle",
  scanMode: "Last scan mode",
  scanDuration: "Last duration",
  lastCompletedScan: "Last attempt",
  lastCompleteScan: "Last complete scan",
  backgroundError: "Background error",
  backgroundEventRefresh: "Periodic event refresh",
  backgroundThumbnailPrefetch: "Thumbnail prefetch",
  enabled: "Enabled",
  disabled: "Disabled",
  cameraResults: "Latest camera results",
  lastSuccessfulScan: "Last successful scan",
  latestKnownEvent: "Latest known event",
  noScanResults: "No event scan has completed yet.",
  eventCache: "Event cache",
  noCachedRanges: "No event ranges are cached.",
  mediaProcessing: "Media processing",
  activeJobs: "Active",
  queuedJobs: "Queued",
  processLimit: "Process limit",
  generatedThumbnails: "Generated thumbnails",
  thumbnailDataSize: "Thumbnail data",
  thumbnailItemLimit: "Thumbnail limit",
  thumbnailDataLimit: "Data limit",
  runFullScan: "Run full scan",
  fullScanRunning: "Running full scan",
  clearThumbnailCache: "Clear thumbnail cache",
  clearingThumbnailCache: "Clearing cache",
  clearThumbnailCacheConfirm:
    "Delete all generated thumbnails? They will be regenerated as events are viewed or prefetched.",
  cancel: "Cancel",
  notAvailable: "Not available",
  none: "None",
  milliseconds: (duration: number) => `${duration} ms`,
  channelResult: (events: number, duration: number) => `${events} events · ${duration} ms`,
  statusRange: (range: string, stream: string) => `${range} · ${stream}`,
  degradedChannelCount: (count: number) =>
    `${count} degraded channel${count === 1 ? "" : "s"}`,
  eventTotal: (count: number) => `${count} event${count === 1 ? "" : "s"}`,
  secondsOld: (seconds: number) => `${seconds}s old`,
  fullScanComplete: (events: number, degraded: number) =>
    `Full scan completed with ${events} events${
      degraded ? ` and ${degraded} degraded camera${degraded === 1 ? "" : "s"}` : ""
    }.`,
  thumbnailCacheCleared: (items: number, size: string) =>
    `Removed ${items} thumbnail${items === 1 ? "" : "s"} (${size}).`,
  filtersTitle: "Filters",
  camerasLabel: "Cameras",
  typesLabel: "Event types",
  rangeLabel: "Range",
  custom: "Custom",
  fromLabel: "From",
  toLabel: "To",
  clear: "Clear",
  apply: "Apply",
  refresh: "Refresh",
  download: "Download",
  exportEvents: "Export filtered events",
  fullscreen: "Fullscreen",
  allCameras: "All cameras",
  allTypes: "All types",
  loadMore: "Load more",
  loading: "Loading…",
  noEvents: "No events for these filters.",
  errorTitle: "Something went wrong",
  retry: "Retry",
  retryThumbnail: "Retry thumbnail",
  play: "Play clip",
  close: "Close",
  unconfigured: "The NVR is not configured. Set host and credentials in the add-on configuration.",
  unreachable: "Cannot reach the NVR. Check the add-on configuration and network.",
  eventsUnavailable: "Events could not be loaded.",
  eventsCount: (n: number) => `${n} event${n === 1 ? "" : "s"}`,
  checkingForNew: "Checking for new events…",
  channel: (channel: number) => `Channel ${channel}`,
  videoFailed: "This clip could not be played. The NVR may be busy — try again in a moment.",
  skipBack: "Back 10 seconds",
  skipForward: "Forward 10 seconds",
  previousEvent: "Previous event",
  nextEvent: "Next event",
  resume: "Play",
  pause: "Pause",
  mute: "Mute audio",
  unmute: "Unmute audio",
  playbackSpeed: "Playback speed",
  version: (v: string) => `v${v}`,
} as const;

export const CHANNEL_STATUS_LABELS: Record<string, string> = {
  ok: "Healthy",
  failed: "scan failed",
  offline: "offline",
  suspect: "incomplete response",
};

// --- Known type labels (fallback is a title-cased id, so new types still render) ---
export const TYPE_LABELS: Record<string, string> = {
  motion: "Motion",
  person: "Person",
  vehicle: "Vehicle",
  animal: "Animal",
  pet: "Pet",
  package: "Package",
  doorbell: "Doorbell",
  face: "Face",
  crying: "Crying",
  crossline: "Cross-line",
  intrusion: "Intrusion",
  linger: "Linger",
  forgotten_item: "Forgotten item",
  taken_item: "Taken item",
  io: "I/O",
};

// --- Chip colors per type (MUI palette keys); fallback "default" ---
export const TYPE_COLORS: Record<
  string,
  "default" | "primary" | "secondary" | "error" | "info" | "success" | "warning"
> = {
  person: "error",
  vehicle: "warning",
  animal: "success",
  pet: "success",
  motion: "info",
  package: "secondary",
  doorbell: "primary",
};

// --- Layout ---
export const GRID_MIN_CARD_WIDTH = 260;
// Every card uses this shape so the grid stays aligned whatever the camera records.
export const CARD_ASPECT = 16 / 9;
export const HEALTH_POLL_MS = 30000;
export const HEALTH_STARTING_POLL_MS = 3000;
export const CAMERA_POLL_MS = 300000;
export const DAY_HEADER_TOP = 48; // sticky offset so day headers pin under the app bar
// Dragging the native scrubber is fiddly on a phone, so playback also moves in fixed steps.
export const SKIP_SECONDS = 10;
export const DEFAULT_PLAYBACK_SPEED = 1;
export const PLAYBACK_SPEEDS = [0.25, 0.5, 1, 2, 4, 8, 16] as const;
export const REVALIDATE_THROTTLE_MS = 30000; // min gap between tab-focus revalidations
