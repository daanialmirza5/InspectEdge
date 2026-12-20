#!/usr/bin/env python
"""Loads a trained checkpoint through the app's own inference engine and runs it.

Proves the weights work inside InspectEdge, not only inside the training
library: the engine must load them as a trained (non-demo) model, read the
class names and training image size from the checkpoint, and return
detections on real test images.

Usage:
    python ml/check_model_in_app.py --weights runs/train/neu_det/weights/best.pt \
        --images data/neu_det/images/test --expect-classes crazing,inclusion,patches,pitted_surface,rolled-in_scale,scratches
"""
import argparse
import os
import shutil
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--weights", required=True, type=Path)
    parser.add_argument("--images", required=True, type=Path, help="Folder of images to run on")
    parser.add_argument("--expect-classes", default="", help="Comma-separated class names the model must have")
    parser.add_argument("--limit", type=int, default=30)
    args = parser.parse_args()

    if not args.weights.exists():
        print(f"ERROR: weights not found: {args.weights}", file=sys.stderr)
        return 1
    images = sorted(p for p in args.images.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp"})[: args.limit]
    if not images:
        print(f"ERROR: no images in {args.images}", file=sys.stderr)
        return 1

    sandbox = Path(tempfile.mkdtemp(prefix="inspectedge_check_"))
    shutil.copy(args.weights, sandbox / "defect_model.pt")
    os.environ["INSPECTEDGE_MODELS_DIR"] = str(sandbox)
    os.environ["INSPECTEDGE_DATA_DIR"] = str(sandbox / "data")
    os.environ["INSPECTEDGE_UPLOADS_DIR"] = str(sandbox / "data" / "original")
    os.environ["INSPECTEDGE_ANNOTATED_DIR"] = str(sandbox / "data" / "annotated")
    sys.path.insert(0, str(PROJECT_ROOT / "backend"))

    import cv2

    from app.services.inference import InspectionEngine

    engine = InspectionEngine()
    info = engine.info
    print(f"loaded={info.loaded} demo={info.is_demo} train_imgsz={info.train_imgsz} classes={info.class_names}")
    failures = []
    if not info.loaded or info.is_demo:
        failures.append(f"engine did not load the weights as a trained model (error: {info.error})")
    expected = [c for c in args.expect_classes.split(",") if c]
    if expected and info.class_names != expected:
        failures.append(f"class names {info.class_names} != expected {expected}")
    if not info.train_imgsz:
        failures.append("training image size was not found in the checkpoint")

    total = 0
    for path in images:
        result = engine.inspect_image(cv2.imread(str(path)), confidence_threshold=0.25, iou_threshold=0.45, image_size=0)
        if not result.model_available:
            failures.append(f"{path.name}: inference failed ({result.error})")
            break
        total += len(result.detections)
    print(f"ran on {len(images)} images, {total} detections, image size used: {info.train_imgsz}")
    if total == 0:
        failures.append("no detections on any test image")

    shutil.rmtree(sandbox, ignore_errors=True)
    for f in failures:
        print(f"FAIL: {f}", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
