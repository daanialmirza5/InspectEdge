# Model card: NEU-DET steel surface defect detector

`neu_det_yolov8n.pt`, release [`v1.0.0-neu-det`](https://github.com/daanialmirza5/InspectEdge/releases/tag/v1.0.0-neu-det).
SHA-256 `9754a806fd980248a4bd3effbc97bc07123eaf0b91e6eefcd5678dde0be4fbf2`.

## What it is

A YOLOv8-nano detector fine-tuned from the COCO-pretrained `yolov8n.pt` to find six kinds of
surface defect on hot-rolled steel strip: crazing, inclusion, patches, pitted surface,
rolled-in scale and scratches. It was trained on the free CPU runners of GitHub Actions,
so anyone can re-run it: [training run 50679540147](https://github.com/daanialmirza5/InspectEdge/actions/runs/50679540147), commit `36c9830`.

## Data

- **NEU surface defect database** (NEU-DET), 1,797 grayscale 200 × 200 images with box
  labels, in the corrected version `KeenForgeAI/NEU-DET-corrected` on Hugging Face, pinned
  to a fixed revision in `ml/fetch_neu_det.py` (dataset DOI 10.57967/hf/10536).
- Splits as shipped by that dataset: train 1437, val 180, test 180. The test split is used only for the numbers
  below, never for choosing the checkpoint.
- **Licence:** the corrections are CC BY 4.0. The original NEU images carry no stated
  licence and are shared for research. For that reason no dataset image is stored in this
  repository, and these weights are offered for research and evaluation.
- Please cite K. Song and Y. Yan, *Applied Surface Science* 285 (2013), DOI
  10.1016/j.apsusc.2013.08.123, and Y. He et al., *IEEE Transactions on Instrumentation and
  Measurement* 69(4) (2020), DOI 10.1109/TIM.2019.2915404.

## Training

| Setting | Value |
|---|---|
| Base weights | `yolov8n.pt` (COCO) |
| Image size | 224 px (images are 200 px; the app runs the model at this size automatically) |
| Epochs | 100 run of 100 planned, early-stop patience 50 |
| Best epoch (kept as `best.pt`) | 100 |
| Batch | 32 |
| Optimizer | auto (Ultralytics picks one), lr0 0.01 |
| Seed | 0, deterministic = true |
| Hardware | GitHub Actions, 4 vCPU AMD EPYC 9V45 96-Core Processor, no GPU |
| Training time | 58 minutes |
| Software | ultralytics 8.3.55, torch 2.16.0+cpu |

## Results

Box metrics from `ml/validate.py` at 224 px. Precision and recall are at the
confidence that maximises F1; mAP is threshold-free.

| Split | Precision | Recall | mAP50 | mAP50-95 |
|---|---:|---:|---:|---:|
| **Test (held out, 180 images, 420 boxes)** | 0.646 | 0.694 | 0.715 | 0.417 |
| Validation (180 images, 441 boxes) | 0.616 | 0.746 | 0.721 | 0.409 |

Per class, test split:

| Class | Precision | Recall | AP50 |
|---|---:|---:|---:|
| crazing | 0.435 | 0.181 | 0.304 |
| inclusion | 0.599 | 0.807 | 0.781 |
| patches | 0.680 | 0.914 | 0.902 |
| pitted_surface | 0.845 | 0.705 | 0.777 |
| rolled-in_scale | 0.526 | 0.633 | 0.567 |
| scratches | 0.790 | 0.923 | 0.958 |

Plots below come from the validation split at the end of training (no dataset images).

| Training curves | Precision-recall (val) | Confusion matrix (val, normalised) |
|---|---|---|
| ![training curves](model/training_curves.png) | ![PR curve](model/pr_curve_val.png) | ![confusion matrix](model/confusion_matrix_val.png) |

## Using it in InspectEdge

```bash
python ml/download_model.py          # checks the SHA-256, writes models/defect_model.pt
curl -X POST http://localhost:8000/api/model/reload
```

The app then reports `model_is_demo: false`. It ships with empty reject and review lists, so
every detection is sent to REVIEW as "not mapped" until you decide what each class means for
your line. An **example** policy, not a recommendation:

```bash
curl -X PATCH http://localhost:8000/api/settings -H "Content-Type: application/json" \
  -d '{"reject_classes": ["inclusion", "pitted_surface", "scratches"], "review_classes": ["crazing", "patches", "rolled-in_scale"]}'
```

## Limits

- One material and one camera set-up: small grayscale crops of hot-rolled steel. Expect it
  to fail on other surfaces, colours, lighting or resolutions without retraining.
- 1,797 images is small, and the test split has 420 boxes, so treat differences of a few
  points as noise.
- The two texture-like classes are weak: crazing has AP50 0.30 and finds only 18% of its
  boxes; rolled-in scale has AP50 0.57. Send these to human review rather than trusting them.
- The best checkpoint was the last epoch (100 of 100), so the model had probably not finished
  improving. A longer run or a larger image size is the obvious next experiment.
- Not calibrated and not safety-certified. InspectEdge is a decision-support tool; keep a
  person in the loop.
