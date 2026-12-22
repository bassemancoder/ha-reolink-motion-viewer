# Changelog

## 0.1.45

- Installs and updates now download a ready-made image instead of building one on the
  Home Assistant device, which is faster and easier on SD cards.
- Added support for 64-bit Intel/AMD systems (`amd64`) alongside `aarch64`.

## 0.1.44

- Added audio mute/unmute and playback-speed controls to the video dialog, with
  selectable speeds from 0.25x through 16x and a mobile-friendly two-row layout.

## 0.1.43

- Added a recording-provider abstraction for camera discovery, normalized events,
  health checks, and recorded media while retaining the existing REST API and UI.
- Moved Reolink-specific Baichuan triggers, recording offsets, H.265 stream fallback,
  FLV seeking, connection lifecycle, and TLS policy into the Reolink adapter.
- Added a provider selector to the Home Assistant Configuration tab. Reolink remains
  the default and only bundled adapter, including for existing saved configurations.

## 0.1.42

- Removed the Camera intelligence dashboard introduced in 0.1.41 after evaluation,
  keeping the add-on focused on event browsing and the dedicated System status page.
- Retained the 0.1.40 maintenance tools, thumbnail controls, camera freshness, failed
  thumbnail retry, and filtered CSV export.

## 0.1.40

- Added configurable thumbnail cache ceilings for item count and data size, preserving
  the existing defaults of 1,000 thumbnails and 40 MiB.
- Added confirmed thumbnail-cache clearing and a manual full 24-hour event scan to
  System status. Actions show progress, report results, and refresh status immediately.
- System status now shows camera names, each camera's last successful scan, and latest
  known event while preserving those timestamps through transient scan failures.
- Added retry controls for failed thumbnail images and CSV export for the complete
  filtered event result, including camera, start/end time, duration, and event types.

## 0.1.39

- System status now shows the number of generated thumbnails currently stored on
  disk and their combined data size. Totals are measured at startup and maintained
  through writes and eviction without scanning the filesystem on every health poll.

## 0.1.38

- Added an always-accessible System status page from the heartbeat button in the
  event viewer header. It shows NVR reachability, scan history and per-camera results,
  active cache ranges, background modes and errors, and ffmpeg usage.
- The status page uses the zero-I/O health snapshot without mounting camera or event
  requests. Its `#status` URL works directly through Home Assistant ingress, and the
  back button returns to event browsing.
- Removed operational and degraded-camera banners from the event browser. System
  health now lives exclusively on the dedicated status page, keeping the grid clean.

## 0.1.37

- Added operational status for event scans, active caches, background failures, and
  ffmpeg usage without adding NVR traffic to the health poll.
- Event refreshes now preserve available camera results when another camera is
  offline, fails, or returns a suspiciously incomplete response. The panel identifies
  affected cameras instead of silently presenting stale data as current.
- Rolling ranges now refresh an overlapping five-minute tail per camera and perform
  an hourly full reconciliation, reducing routine NVR work while recovering delayed
  recordings safely.
- Camera, event-type, and range filters persist across reloads. Event cards show clip
  duration with improved keyboard focus and accessible labels.
- Event pages load automatically near the end of the grid while retaining the Load
  more button as an accessible fallback. The existing clip download action remains
  available in the player.

## 0.1.36

- Added independent options for periodic event refresh and background thumbnail
  prefetch. Both remain enabled by default, but either can be disabled on constrained
  Home Assistant hardware without disabling keepalive or user-requested work.
- Added a global `max_parallel_ffmpeg` option from 1 to 16, defaulting to 1. Clips,
  requested thumbnails, and background thumbnails share the limit, with clips given
  queue priority and background prefetch remaining sequential and lowest priority.

## 0.1.35

- Added a browser favicon and a compatibility response for `/favicon.ico`, removing
  the harmless 404 from local and ingress browser sessions.
- Legacy saved `nvr_port: 80` and `nvr_use_https: false` options now use endpoint
  auto-detection, avoiding the initial HTTP redirect warning before HTTPS login.

## 0.1.34

- Prevented ffmpeg from stalling when its stderr pipe fills during thumbnail or
  clip generation. Media teardown now drains all subprocess pipes and releases
  its NVR activity lease reliably.
- Fixed stale event requests mixing old pages, errors, and loading state into a
  newer camera, type, or range selection.
- Fixed current-day custom ranges being cached as immutable under a UTC Home
  Assistant clock, and fixed reversed date-only ranges dropping their last day.
- Failed NVR connections are now logged out before replacement, and health checks
  actively probe the cached connection instead of treating its presence as healthy.
- Selected zero-count event types remain visible and deselectable. Camera discovery
  refreshes every five minutes, preserves the last good list on failure, and reports
  errors in the panel.
- Event-cache build tasks are cancelled and awaited during application shutdown.

## 0.1.33

- Fixed directly attached cameras showing no events when the NVR reports an empty
  camera UID. Their precise Baichuan alarm search now uses that valid empty value
  instead of being rejected by the client library and falling back to recordings
  with no trigger metadata.
- Fixed thumbnails and clips for precise alarm events by resolving the recording
  file that actually covers the alarm time. The alarm index's filename is not always
  a playable recording, which previously produced empty FLV streams and 502 errors.
- Cameras configured for an H.265 main stream now use their H.264 sub stream for
  thumbnails and clips, because the NVR's FLV playback endpoint cannot carry H.265.
  Main-stream event discovery and H.264 main-stream media remain unchanged.

## 0.1.32

- Prevented background thumbnail generation from competing with Home Assistant for
  a Raspberry Pi's CPU. Each five-minute pass now prepares at most four missing
  thumbnails, pauses between them, and runs its single-threaded ffmpeg decoder at
  low OS priority. Thumbnails requested from the open panel remain full priority.

## 0.1.31

- Fixed cameras still showing no events when their alarm timestamps did not exactly
  match the NVR's continuous-recording segment boundaries. Event listing now uses the
  NVR's precise alarm windows directly instead of relying on that fragile merge.
- Fixed rolling ranges being searched with the Home Assistant container's UTC clock.
  Presets now use the NVR's own local wall clock, matching what its VOD API expects.

## 0.1.30

- Fixed individual cameras disappearing from the event list when the NVR returned an
  incomplete but successful search response. Cache replacements are now checked per
  camera instead of only by their overall event count.
- Event refreshes are single-flight and run separately from thumbnail or clip work,
  preventing overlapping NVR activity from producing partial camera results.
- Thumbnail prefetching now reserves part of its existing 60-item budget for fair
  coverage across cameras, so a busy camera cannot crowd out every quiet camera.
- Fixed the toolbar and filter controls widening the page beyond a phone viewport.
- An unconfigured add-on now returns empty camera and event responses without trying
  to connect to an invalid NVR URL or filling logs with connection tracebacks.

## 0.1.29

- Fixed the panel opening with far too few events, where pressing refresh a moment
  later showed many more. Preparing thumbnails keeps the NVR busy for a few minutes
  after a restart, and a search running in that window came back with only part of
  the recordings, which was then stored as if it were the full list.
- Searching now waits for thumbnail work to finish, and a result that comes back
  much shorter than the one already held is ignored and logged rather than replacing
  it. A drop that keeps repeating is still accepted, so a genuine change is not
  hidden.

## 0.1.28

- Every card is the same size again, so the grid lines up in even rows and columns.
  Cameras that record a different shape are fitted inside the card rather than
  cropped, so the whole frame is still visible.

## 0.1.27

- Skipping between events no longer leaves the NVR busy. The abandoned clip's ffmpeg
  process and NVR connection are now released as soon as the browser moves on,
  instead of lingering until they were eventually collected.
- Searching for events is held back while a clip is playing. A busy NVR answers a
  search with only part of its recordings, or none at all, and that thin answer was
  replacing the good list, which is why the panel could suddenly show far fewer
  events, or none, after skipping through several clips.

## 0.1.26

- The player can step to the previous or next event without closing, either with the
  new arrows beside the transport controls or with the up and down keys. Stepping
  follows the order on screen and stops at each end of the list.

## 0.1.25

- Thumbnails are no longer cropped to a fixed shape. Every card now matches the
  shape its camera actually records, so a dual-lens camera shows its whole
  panorama instead of the middle half, and a 4:3 camera keeps its full height.
  The event someone came to see is no longer cut out of frame.
- The cameras endpoint reports each camera's recorded frame size.

## 0.1.24

- Added linting for both sides (Ruff for the backend, ESLint for the frontend) and
  fixed everything they reported.
- Background cache rebuilds now keep a reference to their task. The event loop only
  held a weak one, so a refresh could be garbage collected part-way through.

## 0.1.23

- Added large skip back / play / skip forward buttons under the clip. Dragging the
  thin native scrubber is awkward on a phone, so playback can now be moved in ten
  second steps by tapping.
- The player fills the screen on phones, and shows the elapsed and total time.
- On a keyboard, left and right arrows skip and space plays or pauses.
- Fixed the clip length showing a far too small value while the clip was still
  downloading.

## 0.1.22

- Keep the default range refreshing every five minutes on purpose, so new events and
  their thumbnails are ready as soon as the panel is opened. Previously this only
  happened as a side effect of the background prefetch marking the range as viewed.
- Look for new events and render their thumbnails in one ordered pass instead of two
  independent timers, so an event and its thumbnail become ready together rather than
  the image trailing by up to another cycle.
- Other ranges (2 days, 7 days) now stop being re-scanned once they have been idle,
  instead of being polled indefinitely.

## 0.1.21

- Background loops (keepalive, event refresh, thumbnail prefetch) now survive a
  failure instead of stopping silently for the rest of the session, and back off
  when the NVR is unavailable.
- A long VOD search no longer blocks health checks, the camera list or thumbnails.
- Playback failures show a message instead of an empty player.
- Day headers can be collapsed with the keyboard.
- Added add-on icon and logo, plus a repository manifest so this can be installed
  as an add-on repository instead of copying files by hand.

## 0.1.20

- Detect the NVR port and scheme automatically. Leaving `nvr_port` and
  `nvr_use_https` blank avoids the 302 error and slow fallback login that plain
  HTTP on port 80 produced at every start.

## 0.1.19

- Thumbnails are rendered ahead of time in the background and cached under `/data`,
  so the panel opens with images already there. They now survive a restart and no
  longer occupy RAM.

## 0.1.18

- Show when the event list is being checked against the NVR, and never let a slower
  cached response overwrite fresher data.

## 0.1.17

- Opening the panel serves cached events immediately and refreshes in the
  background; the default range is built at startup and the camera list is cached.

## 0.1.16

- Use the NVR's own timezone when locating an event, so thumbnails and clips land on
  the motion regardless of the add-on container's clock.

## 0.1.15

- Clips start a few seconds before the detected motion instead of at the beginning
  of the event window.

## 0.1.14

- Show the add-on version next to the title.

## 0.1.13

- Pinpoint the detection moment more precisely so thumbnails show the subject
  instead of the seconds before it appeared.

## 0.1.0

- Initial release: browse Reolink NVR motion and AI events across all cameras with
  filters, thumbnails and inline playback.
