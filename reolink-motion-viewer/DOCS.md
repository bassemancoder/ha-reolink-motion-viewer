# Reolink Motion Viewer

Browse Reolink NVR motion/AI events across all cameras with filters, thumbnail
previews and inline H.264 clip playback. It runs entirely inside Home Assistant
(ingress sidebar panel, behind HA auth), talks directly to the NVR on the LAN, and
**stores nothing** — everything is fetched live and streamed on demand.

## Features

- Event grid across all cameras, newest first, with automatic pagination and a manual
  fallback control.
- Optional, combinable filters: date range, camera, and event type. None selected =
  all events.
- Cameras and event types are discovered from the NVR at runtime — add or remove
  cameras and the UI updates automatically.
- Thumbnails are grabbed from the recording on the fly (ffmpeg first frame).
- Click a card to play the low-res "Fluent" H.264 clip inline, with audio mute and
  playback speeds from 0.25x through 16x.
- Event cards show the clip duration, and the player can download the current clip.
- Failed thumbnails show a retry control instead of a broken image.
- The download button in the event header exports every event matching the current
  filters as CSV, not only cards already loaded by infinite scrolling.
- Filters persist across panel reloads. Rolling presets still advance to the current
  time rather than retaining stale hidden dates.
- A heartbeat button in the header opens the **System status** page. It shows NVR
  reachability, event-scan history and per-camera results, cache freshness, configured
  background modes, active/queued ffmpeg work, and the current thumbnail-cache item
  count and data size. The page is also directly available by adding `#status` to the
  panel URL. Operational warnings stay on this page so the event browser remains
  focused on filters and events.
- System status also provides explicit maintenance actions: run a full reconciliation
  of the default 24-hour range, or clear generated thumbnails after confirmation.
- Dark/light theme that follows your system preference; works in the HA companion app.

## Installation

1. Add this repository to Home Assistant. Go to **Settings → Apps → Install app**
   (**Settings → Add-ons → Add-on Store** in older versions), open the menu in the top
   right, choose **Repositories** and add
   `https://github.com/bassemancoder/ha-reolink-motion-viewer`.
2. Open **Reolink Motion Viewer** and select **Install**. Home Assistant downloads a
   ready-made image for your device.
3. Open the **Configuration** tab, fill in the options (see below), then **Save**.
4. Start the add-on and open the **Motion Viewer** panel from the sidebar.

### Running a modified copy

To test your own changes, copy the `reolink-motion-viewer/` folder into Home Assistant's
`/addons` directory and delete the `image:` line from the copied `config.yaml`. Without
that line, Home Assistant builds the add-on from your files instead of downloading the
published image.

## Configuration

| Option | Description | Default |
| --- | --- | --- |
| `provider` | Recording provider used by this add-on installation. Reolink is currently the only bundled adapter. | `reolink` |
| `nvr_host` | NVR IP address or hostname (e.g. `192.168.1.100`). | — |
| `nvr_port` | NVR API port. **Leave blank to detect it automatically** (recommended). | auto |
| `nvr_use_https` | Connect to the NVR over HTTPS. **Leave blank to detect automatically** (recommended). | auto |
| `nvr_username` | NVR account username. | — |
| `nvr_password` | NVR account password (stored by the supervisor, never in git). | — |
| `timezone` | Timezone used to match recordings on the NVR. **Leave blank to auto-detect from the NVR** (recommended). Set an IANA name (e.g. `America/Toronto`) only to override. | auto |
| `split_seconds` | Event granularity — recordings are split into segments of this length. Smaller = finer events, more segments. | `60` |
| `stream` | Which recorded stream to use: `sub` (low-res H.264, recommended) or `main`. | `sub` |
| `background_event_refresh` | Refresh event metadata every five minutes so recently used ranges stay warm. Disable to fetch and refresh events only while the panel is in use. | `true` |
| `background_thumbnail_prefetch` | Render missing thumbnails proactively in small, low-priority batches. Disable on slow hardware to generate thumbnails only when viewed. | `true` |
| `max_parallel_ffmpeg` | Maximum combined ffmpeg processes for clips, requested thumbnails, and background thumbnails (`1`–`16`). Clips receive highest queue priority; `1` is safest for slow hardware. | `1` |
| `thumb_cache_max_items` | Maximum generated thumbnails retained on disk (`100`–`10000`). | `1000` |
| `thumb_cache_max_mb` | Maximum combined thumbnail cache size in MiB (`10`–`1024`). | `40` |

> Inline playback requires the NVR to record the **sub / "Fluent"** stream. If clips
> do not play, enable sub-stream recording on the NVR, or set `stream` to `main`
> (note: main stream may be H.265/4K and may not play in all browsers).

The provider selector appears first in Home Assistant's add-on Configuration tab.
Existing installations that do not yet have a saved `provider` value continue to use
Reolink automatically, without re-entering connection details. The configuration
schema is static, so provider-specific options will be added when another concrete
adapter requires them rather than stored in an unvalidated generic configuration box.

Provider adapters are expected to expose stable integer camera channels, recorded
event search, normalized event types, health checks, and HTTP(S) recording playback
that ffmpeg can consume. Simultaneous aggregation of multiple NVRs and live-only or
cloud-only camera sources are not supported by this release.

## Notes

- No database: events are fetched live from the NVR and clips are streamed through
  ffmpeg without being stored.
- Thumbnails are the one exception. They are rendered ahead of time in the background
  and cached under `/data/thumbs`, so the panel opens instantly and a restart does not
  throw the work away. The cache is capped (oldest are removed first) and is purely
  derived data, so it is always safe to delete. Background rendering is sequential,
  limited to a small low-priority batch every five minutes, and can be disabled.
  Cache item/size limits are enforced at startup and after every write; changing either
  limit requires the normal add-on restart. Clearing the cache is safe because every
  file is derived.
- Disabling both background options leaves NVR keepalive, panel-triggered event
  refreshes, requested thumbnails, and clip playback enabled. If event refresh is off
  while thumbnail prefetch is on, prefetch uses an event cache created by panel use and
  otherwise has nothing to process.
- The ffmpeg limit is global. A running process finishes normally; when capacity opens,
  queued clips run before requested thumbnails, which run before background prefetch.
- Rolling event refreshes normally query only an overlapping five-minute tail for each
  camera. A full scan runs at least hourly to reconcile delayed recordings and clock
  changes. If one camera fails, successful cameras still update while cached events for
  the affected camera are retained within the selected range and visibly marked stale.
- Health polling reads bounded in-memory status only; it does not create extra NVR
  requests. Diagnostics include scan timing, cache counts, and ffmpeg queue activity,
  without hostnames, credentials, or event identifiers.
- Opening the System status page does not fetch cameras or events. Its data refreshes
  automatically from the same in-memory health snapshot. Only pressing **Run full
  scan** performs NVR work; regular status polling remains zero-I/O.
- The add-on reaches the NVR directly on your LAN; keep `host_network` off.
