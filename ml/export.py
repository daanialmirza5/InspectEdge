#!/usr/bin/env python
"""Installs a trained checkpoint into the running app.

Copies (or ONNX-exports) a trained weights file to
`models/defect_model.pt`, where the backend's InspectionEngine picks it up
as the active model on next load/reload (see app/services/inference.py and
models/README.md). Refuses to overwrite an existing active model unless
--force is passed, since that's the file the running app depends on.

Usage:
    python ml/export.py --weights runs/detect/my_run/weights/best.pt
    python ml/export.py --weights runs/detect/my_run/weights/best.pt --format onnx
"""
import argparse
import shutil
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = PROJECT_ROOT / "models"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("--weights", required=True, type=Path)
    parser.add_argument("--format", default="pt", choices=["pt", "onnx"])
    parser.add_argument("--force", action="store_true", help="Overwrite an existing models/defect_model.pt")
    args = parser.parse_args()

    if not args.weights.exists():
        print(f"ERROR: weights not found: {args.weights}", file=sys.stderr)
        return 1

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    dest = MODELS_DIR / "defect_model.pt"

    if dest.exists() and not args.force:
        print(f"ERROR: {dest} already exists. Pass --force to overwrite.", file=sys.stderr)
        return 1

    if args.format == "pt":
        shutil.copy(args.weights, dest)
        print(f"Copied {args.weights} -> {dest}")
    else:
        try:
            from ultralytics import YOLO
        except ImportError:
            print("ERROR: ultralytics is not installed.", file=sys.stderr)
            return 1
        model = YOLO(str(args.weights))
        onnx_path = model.export(format="onnx")
        print(f"Exported ONNX to {onnx_path}.")
        print("NOTE: the current InspectionEngine loads .pt checkpoints via ultralytics; ONNX inference is not wired up in this MVP.")
        return 0

    print("\nCall POST /api/model/reload (or restart the backend) to load it.")
    print("Remember to map its class names to reject/review classes in Settings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
