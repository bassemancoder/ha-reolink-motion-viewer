# ha-reolink-motion-viewer

A custom Home Assistant add-on that lists Reolink NVR motion/AI events across all
cameras with combinable filters (camera / event type / date), thumbnail previews, and
inline H.264 clip playback. It runs inside Home Assistant behind ingress, talks
directly to the NVR on the LAN, and **stores nothing**.

The backend uses a recording-provider interface for camera discovery, normalized
events, health checks, and recorded media. Reolink is the only bundled provider in
this release, and one provider is configured per add-on installation.

The add-on lives in [`reolink-motion-viewer/`](reolink-motion-viewer/). See
[`reolink-motion-viewer/DOCS.md`](reolink-motion-viewer/DOCS.md) for installation and
configuration.

## Repository layout

```
reolink-motion-viewer/
  config.yaml        # HA add-on manifest (ingress, options, schema)
  build.yaml         # aarch64 base image
  Dockerfile         # installs ffmpeg + Python deps, copies backend + web
  run.sh             # uvicorn entrypoint
  requirements.txt   # fastapi, uvicorn, reolink-aio
  backend/           # FastAPI app (small modules split by domain)
    providers/       # provider contract, factory, and Reolink adapter
  frontend/          # React + Vite + TS source (build into web/)
  web/               # pre-built frontend bundle (committed)
```

## Backend REST API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Configuration + NVR reachability. |
| GET | `/api/cameras` | Cameras discovered from the NVR (dynamic). |
| GET | `/api/events` | Filtered, paginated events (`from`, `to`, `cameras`, `types`, `page`, `page_size`). |
| GET | `/api/thumb/{id}` | JPEG thumbnail for an event (streamed). |
| GET | `/api/video/{id}` | H.264 clip for an event (streamed MP4). |

## Developing the frontend

```sh
cd reolink-motion-viewer/frontend
npm install
npm run dev      # dev server, proxies /api to http://127.0.0.1:8099
npm run build    # outputs the production bundle into ../web
npm run lint     # ESLint (TypeScript + React hooks rules)
```

## Linting

Both sides are checked separately; neither tool ships in the add-on image.

```sh
cd reolink-motion-viewer
pip install -r requirements-dev.txt
ruff check .              # backend; add --fix to apply the safe fixes

cd frontend && npm run lint   # frontend
```

## License

[MIT](LICENSE)
