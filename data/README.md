# Data directory

Two unrelated things live under `data/`:

## `uploads/` — runtime storage (auto-created, not a dataset)

Written to automatically by the running backend:

- `uploads/original/` — every uploaded/captured image and video, saved
  under a generated UUID filename (never the client-supplied name, to
  avoid path traversal).
- `uploads/annotated/` — annotated output images, including the
  representative annotated frame saved for each video inspection (see
  `docs/TDD.md` "Tradeoffs" for why video inspection saves a frame rather
  than a re-encoded output video).

These are inspection evidence, not sample/demo data. They're excluded from
git via `.gitignore`.

## Training datasets (you provide these)

For training a real defect model with `ml/train.py`, lay out your own
labeled dataset here (or anywhere — the path is a CLI flag) in the
standard YOLO layout:

```text
data/<product_name>/
├── images/
│   ├── train/
│   ├── val/
│   └── test/
├── labels/
│   ├── train/
│   ├── val/
│   └── test/
└── dataset.yaml
```

See `docs/DATASET_GUIDE.md` for annotation format, public dataset options
(MVTec AD, MVTec LOCO AD), licensing notes, and how to avoid train/val
leakage. Run `python ml/dataset_checks.py --data data/<product_name>`
before training.

No dataset is bundled with the app, and none is required to run it — the
demo COCO model (or the model-unavailable state) lets you exercise the full
pipeline without any data of your own.
