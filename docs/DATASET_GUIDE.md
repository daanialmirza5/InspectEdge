# Dataset Guide

InspectEdge ships without any training dataset. This guide covers where to
get one, how to format it, and how to validate it before spending time on
training.

## Public industrial datasets

### NEU-DET (used for the published model)

1,797 grayscale 200 × 200 images of hot-rolled steel strip with bounding boxes for six
defect types. `python ml/fetch_neu_det.py --out data/neu_det` downloads the corrected
version (`KeenForgeAI/NEU-DET-corrected`, pinned revision) in YOLO format and writes the
dataset YAML. The corrections are CC BY 4.0; the original images have no stated licence and
are shared for research, so cite the authors (see `docs/MODEL_CARD.md`) and check terms
before commercial use.

### MVTec AD

Widely used industrial anomaly-detection benchmark (bottle, cable,
capsule, carpet, etc. categories, each with normal + several defect
types). Useful for research and benchmarking anomaly-detection approaches.

- Download from the official MVTec site; read and accept their license
  before any commercial use — it is **not** a permissive open-source
  license.
- MVTec AD ships pixel-level anomaly masks, not YOLO bounding boxes. Do
  not assume a 1:1 conversion — if you want to train a YOLO detector on
  it, you must derive bounding boxes from the masks yourself (e.g.
  `cv2.boundingRect` over connected components) and manually sanity-check
  a sample, since mask→box conversion can produce boxes that don't match
  human-drawn ones.

### MVTec LOCO AD

Companion dataset focused on *logical* anomalies (missing/misplaced
components, wrong quantity) rather than purely local texture defects.
Same licensing caveat as MVTec AD. Useful if your real defect classes
include structural/completeness issues rather than only surface marks.

## Your own dataset (recommended for a real defect model)

YOLO detection format:

```text
data/<product_name>/
├── images/
│   ├── train/*.jpg
│   ├── val/*.jpg
│   └── test/*.jpg
├── labels/
│   ├── train/*.txt   # same basename as the matching image
│   ├── val/*.txt
│   └── test/*.txt
└── dataset.yaml
```

Each label file has one line per object:

```text
<class_id> <x_center> <y_center> <width> <height>
```

All four coordinates are normalized to `[0, 1]` relative to image
width/height. `dataset.yaml` looks like:

```yaml
path: data/my_product
train: images/train
val: images/val
test: images/test
names:
  0: scratch
  1: dent
  2: crack
```

Class names here should match what you plan to put in the InspectEdge
Settings `reject_classes` / `review_classes` lists.

## Train / validation / test split

- Split by **physical unit/photo session**, not randomly by individual
  frame, if multiple images come from the same part or video — otherwise
  near-duplicate frames leak across splits and inflate validation metrics.
- A reasonable starting split for a small dataset is 70/15/15
  (train/val/test); keep test genuinely held out until final evaluation.
- Run `python ml/dataset_checks.py --data data/my_product` before
  training — it checks for missing label files, malformed lines,
  out-of-range coordinates, and exact-duplicate images shared across
  splits (the most common leakage bug).

## Class definitions

Write down, in plain language, what each class label means and include 2-3
example crops per class in your team's documentation (not necessarily in
this repo) — "scratch" vs. "scuff" vs. "dent" is a judgment call that
different labelers will make inconsistently without a shared definition.

## Image quality requirements

- Consistent lighting and camera distance across images in a class
  improve YOLO's ability to learn the defect rather than the lighting.
- Avoid heavy compression artifacts — `preprocessing.assess_quality()` in
  the backend can flag very blurry images (Laplacian-variance based) if
  you wire it into your capture pipeline; it is not yet wired into the
  default inspection flow in this MVP.
- Include a reasonable number of "normal / no defect" images so the model
  learns what PASS looks like, not just what each defect looks like.

## Adding a custom product

1. Collect and label images per the format above under `data/<product>/`.
2. `python ml/dataset_checks.py --data data/<product>`
3. `python ml/train.py --data data/<product>/dataset.yaml --model yolov8n.pt --epochs 100`
4. `python ml/validate.py --weights runs/detect/<run>/weights/best.pt --data data/<product>/dataset.yaml`
   — read the resulting precision/recall/mAP before trusting the model at
   all.
5. `python ml/export.py --weights runs/detect/<run>/weights/best.pt`
6. In the InspectEdge UI, go to Settings and set `reject_classes` /
   `review_classes` to your trained class names, then `POST
   /api/model/reload` (button in Settings).
