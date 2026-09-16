# InspectEdge — Technical Design Document

## Architecture

```
frontend/  React + TypeScript + Vite, fetch-based API client, React Router,
           Recharts. Talks only to /api/* (proxied to the backend in dev).

backend/   FastAPI + SQLAlchemy + SQLite.
  app/api/        HTTP routing only — no business logic.
  app/services/    preprocessing.py   OpenCV image ops (composable, opt-in)
                    inference.py       InspectionEngine (YOLO wrapper)
                    decision_engine.py transparent PASS/REVIEW/REJECT rules
                    pipeline.py        glues the above + persistence for one image
                    settings_service.py DB-backed typed settings
                    analytics_service.py real DB aggregates
                    reports_service.py  CSV/JSON export
  app/models/      SQLAlchemy ORM: Inspection, Detection, Setting
  app/schemas/     Pydantic request/response contracts

ml/        Standalone train/validate/export scripts (ultralytics), decoupled
           from the running app — output lands in models/defect_model.pt.

models/    Model files (gitignored; downloaded or trained, never committed).
data/      uploads/ (runtime evidence) + your own training datasets.
```

### Why this split

`app/services/inference.py` is the only file that imports `ultralytics`.
Every other layer works against its `InferenceResult`/`ModelInfo`
dataclasses, so swapping the inference backend (a different YOLO version, a
non-YOLO detector, an ONNX runtime) touches one file. Similarly,
`decision_engine.py` has zero I/O — it's a pure function of detections +
policy, which is what makes it unit-testable without a model or a database
(see `backend/tests/test_decision_engine.py`).

## Data flow (image inspection)

```
POST /api/inspect/image (multipart)
  -> utils/files.read_upload         validate extension + size
  -> preprocessing.decode_image       cv2.imdecode, reject corrupt files (422)
  -> preprocessing.preprocess         resize (+ optional CLAHE/denoise)
  -> inference.engine.inspect_image   YOLO predict, draw annotations
  -> decision_engine.evaluate         PASS / REVIEW / REJECT + reason
  -> save original + annotated JPEG   data/uploads/{original,annotated}/<uuid>.jpg
  -> INSERT Inspection + Detection*   SQLite, one transaction
  -> InspectionOut                    returned to the frontend, which
                                       navigates to /inspections/{id}
```

Video inspection follows the same per-frame pipeline but samples up to
`video_max_sampled_frames` frames evenly across the clip and aggregates
their detections into one decision. The saved "annotated evidence" is a
single representative frame (the sampled frame with the strongest
detection, JPEG) rather than a re-muxed output video — see "Tradeoffs"
below for why. It is a **bounded, synchronous batch job**, not a stream —
documented as such in the UI.

Camera inspection opens the server-side camera (`cv2.VideoCapture(index)`),
grabs exactly one frame, releases the device immediately, and reuses the
image pipeline. Repeated calls approximate "live" capture without holding
the device open indefinitely.

## Database

SQLite for local dev (`backend/inspectedge.db`); `DATABASE_URL` is the only
thing that changes to point at Postgres later (SQLAlchemy handles the
dialect). Schema (see `app/models/`):

- **inspections**: one row per inspection; decision, reason, policy
  version, model identity (name/version/is_demo), timing, image
  dimensions, evidence file paths, notes. Indexed on `created_at` and
  `(decision, created_at)`.
- **detections**: one row per detection, FK to inspection with
  `ondelete=CASCADE`; class, confidence, bbox, heuristic severity.
- **settings**: key/value/value_type rows so new tunables don't need a
  migration.

Files are never referenced by a client-supplied path — every upload is
written under a server-generated UUID filename in a fixed directory
(`utils/files.py`), and images are served back through
`/api/inspections/{id}/image/{original|annotated}`, which looks the path
up from the DB row rather than trusting a client-supplied path (path
traversal prevention).

## Decision engine (policy "v1")

Pure function, no I/O, documented in `app/services/decision_engine.py`:

1. Model unavailable → **REVIEW** (never a fabricated PASS/REJECT).
2. Detections below `confidence_threshold` are discarded.
3. A reject-class detection at/above `reject_min_confidence` → **REJECT**.
4. A review-class detection → **REVIEW**.
5. No detections left → **PASS**.
6. Detections exist but aren't mapped to a reject/review class (the
   default situation while running the demo COCO model) → **REVIEW**, with
   the reason spelled out rather than silently guessing.

## Model management

`InspectionEngine` (app/services/inference.py) resolves, in order:
`models/defect_model.pt` (a real trained model) → `models/yolov8n.pt` (demo
COCO model, downloaded once from Ultralytics' public release assets if
missing and network is available) → neither found, `installed=False`.
`POST /api/model/reload` re-scans without restarting the process — useful
right after running `ml/export.py`.

## Tradeoffs (explicit MVP scope decisions)

- **Video is batch, not streaming.** True low-latency streaming inference
  needs a persistent worker/queue (Celery/RQ + websockets or SSE) that is
  out of scope for a single-process FastAPI MVP. The interface
  (`InspectionEngine.inspect_video`) is already frame-based, so wiring a
  streaming path later means adding a queue/consumer, not redesigning
  inference.
- **Video evidence is a representative frame, not a re-encoded video.**
  We tried writing an annotated output video with `cv2.VideoWriter` and
  serving it back in an HTML5 `<video>` tag; it did not work. This
  environment's `opencv-python-headless` build has no licensed H.264
  encoder (OpenH264 fails to load), so the only writable codec is MPEG-4
  ("mp4v"), which Chromium refuses to decode in-browser
  (`MEDIA_ERR_SRC_NOT_SUPPORTED`, confirmed with a real headless-Chromium
  test during development). Rather than ship evidence that silently fails
  to render, `POST /api/inspect/video` instead saves the sampled frame
  with the strongest detection as a JPEG — the same evidence format as
  image inspection, and something that reliably works. The original
  uploaded video is still served as-is and plays back fine for real
  camera/phone footage (which is virtually always H.264 already); a
  from-scratch OpenCV-written video is the part that doesn't. Getting
  actual H.264 output working would mean bundling a real OpenH264 runtime
  DLL or shelling out to a system `ffmpeg` — a reasonable follow-up, not
  done here.
- **Camera is single-frame-per-request.** A real live feed from a
  *browser's* webcam would need WebRTC; a continuous *server-side* feed
  would need a persistent capture loop + a push channel to the frontend.
  Both are reasonable follow-ups; single-frame capture is the honest,
  working subset for this sprint.
- **CSV + JSON reports, no PDF.** A PDF renderer (WeasyPrint/ReportLab) is
  a real dependency with real layout work; CSV/JSON cover the "exportable
  record" requirement without a half-implemented PDF button.
- **No auth.** Single-operator local tool; adding real auth without a real
  deployment target would be security theater.
- **Demo model is COCO, not defects.** Documented extensively in
  `models/README.md`, `docs/DATASET_GUIDE.md`, and directly in the UI
  (banners on Dashboard and the inspection result page) rather than
  silently mislabeling general object detections as manufacturing defects.

## Security notes

- Extension allow-list + size limit enforced server-side before decode.
- Corrupt/unreadable images return 422, not a silent fake result.
- All storage paths are server-generated UUIDs; client filenames are
  stored only as metadata (`original_filename`), never used as a path.
- A global exception handler returns a generic 500 body — no stack traces
  leak to clients (server-side logging still captures them).
- CORS is restricted to the Vite dev origins in `app/config.py`.
