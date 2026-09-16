# Deployment

## Local development (the supported path for this MVP)

### Prerequisites

- Python 3.11–3.12 (3.13+ may not yet have compatible `torch` wheels at
  time of writing — this project was built and tested against 3.12.14).
- Node.js 20+ and npm.
- ~500 MB free disk for the Python venv (torch + ultralytics + opencv).

### Backend

```bash
cd backend
python -m venv .venv              # or: uv venv --python 3.12 .venv
.venv\Scripts\activate             # Windows; source .venv/bin/activate on macOS/Linux
pip install -r requirements.txt    # or: uv pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

On first run, if no model is present in `models/`, InspectEdge attempts a
one-time download of the small COCO-pretrained `yolov8n.pt` demo model
(~6 MB, from Ultralytics' public GitHub release assets) into `models/`.
If you're offline, this fails silently and the app runs with
`installed: false` — every inspection returns an explicit REVIEW pending
manual check rather than a fabricated result. See `models/README.md`.

The SQLite database (`backend/inspectedge.db`) and upload directories
(`data/uploads/...`) are created automatically on startup.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Visit the printed local URL (typically `http://localhost:5173`). The dev
server proxies `/api/*` to `http://127.0.0.1:8000` by default (see
`frontend/vite.config.ts`); override with the `VITE_API_PROXY_TARGET` env
var if your backend runs on a different port:

```bash
VITE_API_PROXY_TARGET=http://127.0.0.1:8001 npm run dev   # macOS/Linux
$env:VITE_API_PROXY_TARGET="http://127.0.0.1:8001"; npm run dev  # PowerShell
```

### Production-style build (still local)

```bash
cd frontend
npm run build       # outputs frontend/dist — a static build
npm run preview      # serves it locally to sanity-check the build
```

Serving `frontend/dist` behind a real reverse proxy that forwards `/api/*`
to the backend would be the next step for anything beyond local use — not
implemented/tested here.

## Model installation

See `models/README.md` and `docs/DATASET_GUIDE.md`. Short version: drop a
trained `defect_model.pt` (Ultralytics YOLO checkpoint) into `models/`,
then call `POST /api/model/reload` or restart the backend.

## CPU vs. GPU

Inference runs on CPU by default (`device: "cpu"` is hardcoded in
`app/services/inference.py` for predictability in a demo/dev environment).
Ultralytics will use a CUDA GPU automatically if you modify that to pass
`device=0` (or similar) and a compatible `torch`+CUDA build is installed —
not wired up as a setting in this MVP since it depends on the host's
hardware/driver situation.

## Storage & configuration

Everything is file/env based — no external services required:

- `INSPECTEDGE_DATABASE_URL` — defaults to a local SQLite file; point it
  at a `postgresql+psycopg2://...` URL for a future Postgres deployment
  (SQLAlchemy handles the rest; no code changes needed for basic CRUD, but
  this has not been tested against Postgres in this sprint).
- `INSPECTEDGE_*` env vars override any field in `backend/app/config.py`
  (copy `.env.example` to `backend/.env`).
- Decision-policy/inference settings (thresholds, reject/review classes,
  upload size limit) are stored in the `settings` DB table and editable
  live via the Settings page / `PATCH /api/settings` — no restart needed.

## Docker

Not included in this sprint. The app has no hard dependency on
containerization — `uvicorn` + a static frontend build are enough to run
it anywhere Python 3.12 and Node are available. A `docker-compose.yml`
wrapping the same two `pip install` / `npm run build` steps would be a
reasonable follow-up if you need reproducible deployment images.

## Troubleshooting

- **"Address already in use" on port 8000/5173** — another process is
  bound to it (common on shared dev machines); pass `--port` to `uvicorn`
  or let Vite pick the next free port automatically (it does).
- **Model status shows `installed: false`** — no network access on first
  run (demo model download failed) and no `defect_model.pt` present. Drop
  a model in `models/` or restore network access and call
  `POST /api/model/reload`.
- **Video inspection is slow/times out** — it's a synchronous batch job
  bounded by `video_max_sampled_frames` (default 30); keep test clips
  short, or lower that setting in `backend/app/config.py`.
- **Camera capture fails** — another application may be holding the
  camera, or no camera exists at the given index; check
  `GET /api/model/camera/status`.
