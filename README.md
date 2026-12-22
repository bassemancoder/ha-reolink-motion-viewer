<div align="center">

<img src="reolink-motion-viewer/icon.png" alt="" width="96">

# Reolink Motion Viewer

**Every person, car, pet and package your Reolink cameras caught, in one Home Assistant panel.**

[![Build](https://github.com/bassemancoder/ha-reolink-motion-viewer/actions/workflows/build.yaml/badge.svg?branch=main)](https://github.com/bassemancoder/ha-reolink-motion-viewer/actions/workflows/build.yaml)
![Home Assistant add-on](https://img.shields.io/badge/Home%20Assistant-add--on-41BDF5?logo=homeassistant&logoColor=white)
![Architectures: aarch64 and amd64](https://img.shields.io/badge/arch-aarch64%20%7C%20amd64-555)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

[![Add this repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fbassemancoder%2Fha-reolink-motion-viewer)

[Features](#features) · [Install](#install) · [Configure](#configure) · [How it works](#how-it-works) · [Development](#development)

<img src="docs/images/events.png" alt="Event grid with thumbnails, camera names, times and detection types" width="900">

</div>

Finding one moment on an NVR usually means picking a camera, picking a day and dragging
through a timeline. This add-on turns those recordings into a grid of thumbnails you can
filter, click and watch, on your phone or your desktop, without leaving Home Assistant.

- **Local.** The add-on talks straight to your NVR over your own network. No cloud
  account and no subscription.
- **Private.** It sits behind your Home Assistant login and opens no extra ports.
- **Light.** There is no database and no second copy of your recordings. It runs on a
  Raspberry Pi 4.

> Screenshots show the real interface with made-up cameras and illustrated footage.

## Features

### Find the moment

- **All cameras in one grid**, newest first, grouped by day. Day headers stay in view as
  you scroll, and you can collapse the days you don't need.
- **Combine filters** for time range, cameras and event types. Pick 12 hours, 24 hours,
  2 days or 7 days, or set your own dates (up to 31 days at a time).
- **Counts next to each event type**, so you can see what happened before you filter.
- **Detection types come from your NVR**: person, vehicle, animal, pet, package,
  doorbell, face, line crossing, intrusion, loitering and more.
- **Cameras are discovered automatically.** Add or remove one and the panel follows.
- **Your filters are remembered** the next time you open the panel.
- **Export to CSV**: camera, start, end, duration and types for every event that matches
  your filters, not only the ones on screen.

### See it at a glance

- **Thumbnails show the detection**, not the empty scene a few seconds before it.
- **The whole frame is visible**, including the wide picture from dual-lens cameras.
- **Clip length and color-coded type labels** on every card.
- **Ready when you open it.** Events and thumbnails are prepared in the background.

### Watch it

<img src="docs/images/player.png" alt="Clip player with skip, speed, mute, download and fullscreen controls" width="900">

- **Clips play right in the panel** and start a few seconds before the detection, so you
  see what led up to it.
- **Go from event to event** without closing the player.
- **Speeds from 0.25x to 16x**, 10-second skips, mute and fullscreen.
- **Download any clip** as an MP4.
- **Keyboard shortcuts:**

  | Key | Action |
  | --- | --- |
  | <kbd>Space</kbd> | Play or pause |
  | <kbd>←</kbd> <kbd>→</kbd> | Back or forward 10 seconds |
  | <kbd>↑</kbd> <kbd>↓</kbd> | Previous or next event |

### Use it anywhere

<img src="docs/images/mobile.png" alt="The panel on a phone in light mode" width="260" align="right">

- **Made for phones too**, with large touch controls and a full-screen player. It works in
  the Home Assistant companion app.
- **Light and dark themes** that follow your device.
- **Available remotely** wherever you already reach Home Assistant.

### Keep it healthy

- **System status page** with NVR connection, scan results for each camera, cache use and
  video processing load.
- **One camera failing doesn't hide the rest.** The others keep updating, and the status
  page shows which one needs attention.
- **Tune it to your hardware.** Limit parallel video jobs, cap the thumbnail cache, or
  turn background work off.
- **Maintenance buttons** to run a full scan or clear the thumbnail cache.

<br clear="right">

<details>
<summary><b>See the System status page</b></summary>
<br>
<img src="docs/images/status.png" alt="System status page with scan details and per-camera results" width="900">
</details>

## Install

**You need** Home Assistant OS (or another install that supports add-ons) on a 64-bit ARM
or Intel/AMD device, and a Reolink NVR it can reach on your network.

1. Click the button to add this repository to Home Assistant:

   [![Add this repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fbassemancoder%2Fha-reolink-motion-viewer)

2. Open **Reolink Motion Viewer** in the store and select **Install**.
3. On the **Configuration** tab, enter your NVR's address, username and password, then
   save.
4. Start the add-on and open **Motion Viewer** from the sidebar.

<details>
<summary>Add the repository by hand</summary>

Go to **Settings → Apps → Install app** (**Settings → Add-ons → Add-on Store** in older
versions), open the menu in the top right, choose **Repositories** and add:

```text
https://github.com/bassemancoder/ha-reolink-motion-viewer
```

</details>

## Configure

Most people only need the first three options.

| Option | What it does | Default |
| --- | --- | --- |
| `nvr_host` | IP address or hostname of your NVR | required |
| `nvr_username` | NVR username | required |
| `nvr_password` | NVR password | required |
| `stream` | `sub` plays in every browser; `main` has more detail but may not play everywhere | `sub` |
| `background_event_refresh` | Look for new events every five minutes | `true` |
| `background_thumbnail_prefetch` | Prepare thumbnails before you open the panel | `true` |
| `max_parallel_ffmpeg` | Video jobs that may run at once (1 to 16) | `1` |
| `thumb_cache_max_mb` | Disk space for thumbnails, in MiB | `40` |

The port, HTTPS and timezone are detected automatically. See
[the documentation](reolink-motion-viewer/DOCS.md) for every option and detail.

> [!TIP]
> If clips don't play, check that your NVR records the **sub ("Fluent") stream**.

## How it works

```mermaid
flowchart LR
    You["Browser or<br>companion app"] -->|Home Assistant login| HA["Home Assistant"]
    HA -->|ingress| Addon["Motion Viewer<br>FastAPI + React"]
    Addon -->|events and recordings<br>over your network| NVR["Reolink NVR"]
```

- Events are read from the NVR and kept in memory.
- Clips are repackaged for the browser as they stream, without re-encoding or saving them.
- Only generated thumbnails are written to disk. The cache has a size limit and is always
  safe to clear.
- NVR access sits behind a provider interface. Reolink is the only provider today, with
  one NVR per installation.

Built on [reolink_aio](https://github.com/starkillerOG/reolink_aio), the library behind
Home Assistant's own Reolink integration.

## Development

```text
.github/workflows/     builds, tests and publishes the add-on image
reolink-motion-viewer/
  config.yaml          add-on manifest: version, options, image
  Dockerfile           base image, ffmpeg and Python dependencies
  backend/             FastAPI app
    providers/         provider interface and the Reolink adapter
  frontend/            React + TypeScript source
  web/                 built frontend (committed)
```

```sh
cd reolink-motion-viewer
pip install -r requirements-dev.txt
ruff check .             # lint the backend

cd frontend
npm install
npm run dev              # dev server, proxies /api to http://127.0.0.1:8099
npm run lint
npm run build            # writes the production bundle to ../web
```

<details>
<summary><b>REST API</b></summary>

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Configuration, NVR connection and runtime status |
| GET | `/api/cameras` | Cameras found on the NVR |
| GET | `/api/events` | Filtered, paginated events (`from`, `to`, `range`, `cameras`, `types`, `page`, `page_size`) |
| GET | `/api/thumb/{id}` | JPEG thumbnail for an event |
| GET | `/api/video/{id}` | MP4 clip for an event |
| POST | `/api/maintenance/rescan` | Scan the default range again |
| POST | `/api/maintenance/thumbnails` | Clear generated thumbnails |

</details>

### Releasing

1. Raise `version` in `config.yaml` and add an entry to
   [`CHANGELOG.md`](reolink-motion-viewer/CHANGELOG.md).
2. Open a pull request. GitHub Actions lints the code, then builds and starts the image on
   both architectures.
3. Merge it. The image is published to the GitHub Container Registry, and Home Assistant
   offers the update.

A published version is never overwritten, so changes only reach users with a new version
number.

## License

[MIT](LICENSE). This is an independent project, not affiliated with or endorsed by Reolink
or Home Assistant.
