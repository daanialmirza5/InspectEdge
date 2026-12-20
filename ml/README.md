# InspectEdge ML pipeline

Standalone scripts for training, validating, and exporting a YOLO-based
defect-detection model to drop into `models/defect_model.pt`. These are
independent of the FastAPI backend — they read/write plain files (a dataset
YAML, a checkpoint, a metrics JSON) so you can run them on a separate
machine (e.g. one with a GPU) and copy the result over.

No training is run automatically by the application. You must have a
labeled dataset before any of this produces a real model — see
`../docs/DATASET_GUIDE.md`.

## Scripts

- `dataset_checks.py` — validates a YOLO-format dataset directory (images
  exist, labels are well-formed, no missing pairs, reports class balance and
  a basic train/val leakage check by filename hash) before you spend time
  training on it.
- `train.py` — thin, explicit wrapper around `ultralytics.YOLO(...).train(...)`.
  Every hyperparameter is a CLI flag with a documented default; nothing is
  hidden in a config file you have to go find.
- `validate.py` — runs `ultralytics.YOLO(...).val(...)` on a held-out split
  and writes precision/recall/mAP50/mAP50-95/per-class metrics plus a
  confusion matrix to `runs/validate/`.
- `export.py` — copies/exports a trained checkpoint into `../models/defect_model.pt`
  (optionally via ONNX) so the backend can pick it up.
- `fetch_neu_det.py` — downloads the NEU-DET steel defect dataset at a pinned revision and
  writes its `dataset.yaml`.
- `check_model_in_app.py` — loads a checkpoint through the app's own `InspectionEngine` and
  fails unless it detects defects on test images; the training workflow runs it last.
- `download_model.py` — installs the published NEU-DET model after checking its SHA-256.

The **Train defect model** workflow (`.github/workflows/train.yml`) runs fetch → checks →
train → validate (test and val) → in-app check on a GitHub CPU runner and uploads the
weights, metrics and plots. Its result is documented in `../docs/MODEL_CARD.md`.

## Example workflow

```bash
python ml/dataset_checks.py --data data/my_product

python ml/train.py \
  --data data/my_product/dataset.yaml \
  --model yolov8n.pt \
  --epochs 100 \
  --imgsz 640 \
  --batch 16 \
  --name my_product_v1

python ml/validate.py --weights runs/detect/my_product_v1/weights/best.pt --data data/my_product/dataset.yaml

python ml/export.py --weights runs/detect/my_product_v1/weights/best.pt
```

## Honesty requirements (do not skip)

- Never copy a checkpoint into `models/defect_model.pt` without having run
  `validate.py` against a held-out test split first, and record the
  resulting metrics (dataset, date, config) somewhere durable — the UI's
  "Model Status" panel does not display unvalidated accuracy claims, and
  neither should you.
- If you don't have a GPU or a labeled dataset yet, do not fabricate a
  training run. Leave `models/defect_model.pt` absent; the app's
  model-unavailable state is honest, a fake checkpoint is not.
