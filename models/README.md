# Model directory

InspectEdge looks here for two possible files, in priority order:

1. `defect_model.pt` — a real, trained industrial defect-detection checkpoint
   (Ultralytics YOLO format: detection or segmentation). If present, this is
   always used and is treated as the "active" model (`model_is_demo=false`
   in the API and UI).
2. `yolov8n.pt` — the standard COCO-pretrained YOLOv8-nano checkpoint. If no
   `defect_model.pt` is present, InspectEdge will try once (on backend
   startup / model reload) to download this file automatically from
   Ultralytics' public release assets. It is used **only** to exercise the
   full inspection pipeline end-to-end — its detections are ordinary COCO
   object classes (person, bottle, laptop, etc.), **not manufacturing
   defects**. The API and UI mark every result produced with it as
   `model_is_demo: true` / "Demo model — general object detector".

If neither file is present and the download fails (e.g. no network access),
`GET /api/model/status` reports `installed: false`, and every inspection
returns an explicit `REVIEW` decision with the reason "No inference model is
installed/loaded" — the app never fabricates a PASS/REJECT result.

## Installing the published NEU-DET model

```bash
python ml/download_model.py
```

Downloads `neu_det_yolov8n.pt` from release `v1.0.0-neu-det`, checks its SHA-256 and saves it here as
`defect_model.pt`. Results and limits: `docs/MODEL_CARD.md`.

## Installing a real defect model

1. Train a YOLO detection or segmentation model on your own labeled defect
   dataset (see `ml/train.py` and `docs/DATASET_GUIDE.md`).
2. Copy the resulting `best.pt` here and rename it to `defect_model.pt`.
3. Call `POST /api/model/reload` (or restart the backend) to load it.
4. In Settings, map the model's class names to the reject/review decision
   policy so results translate into PASS/REVIEW/REJECT correctly.

No claim of accuracy, certification, or production-readiness is made for
any model here unless you have evaluated it yourself against a held-out
test set (see `ml/validate.py`).
