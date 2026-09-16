# InspectEdge — Product Requirements Document

## Problem

Manufacturing quality control relies heavily on manual visual inspection,
which is slow, tiring, and inconsistent between inspectors. InspectEdge
provides computer-vision-assisted inspection with visible evidence,
traceability, and metrics computed from real inspection history — not a
manual checklist replacement, and not a certified pass/fail authority.

## Users

- **Quality Inspector** (primary): uploads/captures a product image or
  video, runs an inspection, reviews the annotated evidence and decision,
  adds notes, and browses inspection history.
- **Quality Manager** (secondary): reviews analytics (defect rates, trends,
  most frequent defect classes), filters inspection records, exports
  reports, and checks which model is currently active.
- **Project owner**: configures thresholds/decision policy, installs
  models, and monitors system/model health.

The MVP intentionally does not implement multi-tenant roles, auth, or
permission tiers — it is a single-operator local deployment.

## Primary use case

Upload or capture an image → validate the file → preprocess (OpenCV) → run
YOLO inference → localize detections → evaluate a transparent decision
policy → save the annotated evidence and record → show the result →
appear in history and analytics → exportable as CSV/JSON.

Every step in that chain is real: no step returns a fabricated result.

## MVP feature set (implemented)

| Feature | Status |
|---|---|
| Dashboard (real stats, model/health status, recent inspections, defect chart) | Done |
| Image inspection (upload, validate, preview, annotate, save) | Done |
| Video inspection (bounded frame-sampled batch, representative annotated frame) | Done, documented as offline/batch, not streaming |
| Live camera (single-frame capture per request via server-side OpenCV) | Done, documented as not continuous streaming |
| Inspection result page (all required fields) | Done |
| Inspection history (search/filter/paginate/delete with confirm) | Done |
| Analytics (from real DB aggregates only) | Done |
| Reports (CSV of all inspections, JSON single-inspection report) | Done |
| Settings (thresholds, policy classes, product type, upload limits) | Done, persisted in DB |
| Model status (installed/loaded/demo-vs-real/device/errors) | Done |

## Explicit non-goals for this MVP

- No user accounts / auth / RBAC.
- No continuous multi-camera live video streaming (single-frame capture per
  request instead — see `docs/TDD.md` "Tradeoffs").
- No PDF report generation (CSV + JSON only; see Reports section of TDD).
- No production/factory safety certification of any kind.
- No accuracy claims for the bundled demo model, which is a general-purpose
  COCO object detector, not a trained defect detector.

## Decision policy (demonstration defaults)

- **PASS**: no detection at/above the confidence threshold.
- **REJECT**: a detection's class is in the configured reject-class list at
  or above the reject-confidence threshold.
- **REVIEW**: everything else — including when the model is unavailable,
  when a review-class is matched, or when detections exist but aren't
  mapped to any policy class (the default situation with the demo model).

These thresholds live in Settings and are demonstration defaults, not
validated factory tolerances.
