export interface Camera {
  channel: number;
  name: string;
  model: string | null;
  online: boolean;
  width: number | null;
  height: number | null;
}

export interface EventItem {
  id: string;
  channel: number;
  camera: string;
  start: string;
  end: string;
  types: string[];
  thumb_url: string;
  video_url: string;
}

export interface EventPage {
  events: EventItem[];
  page: number;
  page_size: number;
  total: number;
  has_more: boolean;
  available_types: TypeCount[];
  degraded_channels: ChannelIssue[];
}

export interface ChannelIssue {
  channel: number;
  status: string;
}

export interface TypeCount {
  id: string;
  count: number;
}

export interface Health {
  status: string;
  configured: boolean;
  nvr_reachable: boolean | null;
  detail: string | null;
  version?: string;
  operational?: OperationalHealth | null;
}

export interface ChannelScanHealth extends ChannelIssue {
  camera: string;
  event_count: number;
  duration_ms: number;
  last_successful_scan: string | null;
  latest_event_time: string | null;
}

export interface CacheRangeHealth {
  range_key: string;
  age_seconds: number;
  event_count: number;
  active: boolean;
  degraded_channels: ChannelIssue[];
}

export interface OperationalHealth {
  background_event_refresh: boolean;
  background_thumbnail_prefetch: boolean;
  scan_active: boolean;
  last_scan_started: string | null;
  last_scan_completed: string | null;
  last_successful_scan: string | null;
  last_scan_mode: string | null;
  last_scan_duration_ms: number | null;
  channels: ChannelScanHealth[];
  background_error: string | null;
  cache: CacheRangeHealth[];
  ffmpeg: {
    limit: number;
    active: number;
    queued: number;
  };
  thumbnails: {
    item_count: number;
    total_bytes: number;
    max_items: number;
    max_bytes: number;
  };
}

export interface ThumbnailClearResult {
  removed_items: number;
  removed_bytes: number;
  item_count: number;
  total_bytes: number;
}

export interface RescanResult {
  total: number;
  degraded_channels: ChannelIssue[];
}

export type RangePreset = "12h" | "24h" | "2d" | "7d" | "custom";

export interface Filters {
  preset: RangePreset;
  from: string;
  to: string;
  cameras: number[];
  types: string[];
}
