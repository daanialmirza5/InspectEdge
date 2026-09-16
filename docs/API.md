# API Reference

Base URL: `http://localhost:8000/api` (or whatever port you run the backend
on). Full interactive docs (OpenAPI/Swagger) are always available at
`/docs` while the backend is running.

## Health & model

| Method | Path | Description |
|---|---|---|
| GET | `/health` | `{status, database, timestamp, version}` |
| GET | `/model/status` | Installed/loaded model info; `is_demo` flags the COCO demo model |
| POST | `/model/reload` | Re-scans `models/` and reloads |
| GET | `/model/camera/status?index=0` | Whether a server-side camera is available |

## Inference (runs the pipeline AND persists the inspection)

| Method | Path | Body | Description |
|---|---|---|---|
| POST | `/inspect/image` | multipart: `file`, `product_type` | Runs image inspection, returns `InspectionOut` |
| POST | `/inspect/video` | multipart: `file`, `product_type` | Samples frames, batch-processes, returns `InspectionOut` with `frames_processed` set |
| POST | `/inspect/camera` | form: `camera_index`, `product_type` | Captures one server-side camera frame and inspects it |

## Inspections

| Method | Path | Description |
|---|---|---|
| GET | `/inspections` | Paginated list; query params: `decision`, `class_name`, `q` (ID search), `date_from`, `date_to`, `page`, `page_size` |
| GET | `/inspections/{id}` | Full detail incl. detections |
| PATCH | `/inspections/{id}/notes` | Body `{notes}` |
| DELETE | `/inspections/{id}` | Deletes the row and its evidence files |
| GET | `/inspections/{id}/image/original` | Original image/video file |
| GET | `/inspections/{id}/image/annotated` | Annotated image/video file (404 if the model was unavailable) |

## Analytics (computed from stored inspections — never fabricated)

| Method | Path | Description |
|---|---|---|
| GET | `/analytics/summary` | Totals, pass/review/reject/error counts, defect rate, avg processing time |
| GET | `/analytics/defects` | Detection counts grouped by class |
| GET | `/analytics/trends?days=30` | Daily totals for days that had activity |

## Settings

| Method | Path | Description |
|---|---|---|
| GET | `/settings` | Current decision-policy/inference settings |
| PATCH | `/settings` | Partial update; validated (e.g. thresholds in `[0,1]`) |

## Reports

| Method | Path | Description |
|---|---|---|
| GET | `/reports/inspections.csv` | CSV export of all inspections |
| GET | `/reports/inspections/{id}` | JSON single-inspection report |

## Error format

Non-2xx responses return `{"detail": "human-readable message"}`. Unhandled
server errors return a generic 500 with no stack trace (logged
server-side only).
