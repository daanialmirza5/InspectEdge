# Testing

## Backend (pytest)

```bash
cd backend
.venv\Scripts\python.exe -m pytest -v      # Windows
# or: .venv/bin/python -m pytest -v         # macOS/Linux
```

Isolated per-run: `backend/tests/conftest.py` points the DB, upload dirs,
and model dir at a throwaway `backend/tests/_tmp_test_data/` via env vars
before the app is imported, so tests never touch your real dev database or
`models/` directory.

Covers: health/model-status shape, decision-engine rules (unit, no model
needed — model-unavailable never passes/rejects, threshold filtering,
reject/review/unmapped-class paths, case-insensitive class matching),
OpenCV preprocessing functions (resize, color conversion, blur/quality
scoring, decode of valid vs. corrupt bytes), the full upload → inspect →
persist → retrieve → list → filter → notes → delete flow via `TestClient`
(invalid extension, corrupt bytes, oversized file, and a real successful
inspection with assertions that adapt to whether a model is actually
loaded in the test environment), analytics aggregation reflecting a
freshly created inspection, CSV export, and settings validation.

**Actual result at last run: 29 passed, 0 failed** (Python 3.12.14,
Windows). The one test whose model-loaded branch exercises the demo
model's real detections downloaded `models/yolov8n.pt` automatically on
first run against network access — offline, that same test exercises the
model-unavailable branch instead (both are asserted correctly).

## Frontend (Vitest + React Testing Library)

```bash
cd frontend
npm test
```

Covers: `DecisionBadge` renders the right class; `Dashboard` shows a
loading state then real empty-state messaging (no model installed, no
inspections yet) and an error state on a failed API call; `History` shows
an empty state vs. a populated table; `NewInspection` disables submit
until a file is chosen and surfaces an error message on a failed request;
`Settings` loads current values, saves an update, and surfaces a load
error. `services/api.ts` is mocked in every test — these are component
tests, not a live backend integration.

**Actual result at last run: 9 passed, 0 failed** (5 test files).

## Type checking & build

```bash
cd frontend && npm run build   # tsc -b && vite build — 0 type errors at last run
```

## Manual end-to-end verification performed

Both servers were run for real (`uvicorn` on :8001, Vite dev server on
:5174 during development — see `docs/DEPLOYMENT.md` for the standard
ports) and driven with a headless-Chromium Playwright script that uploaded
a real generated JPEG and walked Dashboard → New Inspection → result page
→ History → Analytics → Settings. Result: **0 browser console errors, 0
failed network requests (>=400)**, decision correctly computed as PASS by
the real (downloaded) demo model against a synthetic image with no
COCO-recognizable objects, and the result/history/analytics pages all
reflected that one real inspection consistently.

Image, live-camera, and video inspection were each exercised against the
real running backend (not mocked): a real camera on the dev machine was
captured and inspected successfully; a synthetic test video was uploaded,
sampled at 30 frames, and correctly flagged 7 "sports ball" detections
(COCO's closest class to a plain circle) as REVIEW. This surfaced a real
bug — the annotated output video, written with OpenCV's only available
codec (MPEG-4 "mp4v", no licensed H.264 encoder in this environment), was
not playable in a real headless-Chromium `<video>` tag
(`MEDIA_ERR_SRC_NOT_SUPPORTED`). Fixed by switching video evidence to a
saved representative annotated frame (JPEG) instead of a re-encoded video,
and re-verified in the browser: the annotated frame now loads correctly
(`naturalWidth > 0`) and the original video gracefully falls back to a
"can't play this codec — download instead" message rather than a silently
broken player, with 0 console errors.

## Known gaps / not covered by automated tests

- Video (`/inspect/video`) and camera (`/inspect/camera`) endpoints are
  exercised manually/by code review, not by an automated test, since both
  need either a real video file or a physical camera. The underlying
  per-frame pipeline they call (`decision_engine`, `preprocessing`,
  `pipeline.run_image_pipeline`) *is* covered.
- No automated test drives the video/camera tabs in the browser.
- No load/performance testing was performed; "processing time" shown in
  the UI is measured, real, per-request CPU inference time — not a
  benchmarked throughput claim.
