#!/usr/bin/env python
"""Trains a YOLO detection/segmentation model on a labeled dataset.

Thin, explicit wrapper around ultralytics so every hyperparameter that
matters is a visible CLI flag with a documented default, instead of being
buried in a YAML file you have to go find. Writes results (weights, curves,
logs) to `runs/detect/<name>/` via ultralytics' own run tracking.

Requires a real labeled dataset (run `dataset_checks.py` first) and,
practically, a GPU for anything beyond a tiny smoke run - training on CPU
with a full-size dataset will be very slow. Nothing here fabricates a
result: if training fails or the dataset is missing, the script exits
non-zero rather than pretending to have produced a model.

Usage:
    python ml/train.py --data data/my_product/dataset.yaml --model yolov8n.pt --epochs 100
"""
import argparse
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("--data", required=True, type=Path, help="Path to a YOLO dataset.yaml (train/val paths + class names)")
    parser.add_argument("--model", default="yolov8n.pt", help="Base checkpoint to fine-tune from (or a .yaml to train from scratch)")
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--device", default=None, help="e.g. 'cpu', '0', '0,1'. Default: ultralytics auto-detects.")
    parser.add_argument("--name", default="inspectedge_run", help="Run name under runs/detect/")
    parser.add_argument("--patience", type=int, default=50, help="Early-stopping patience (epochs with no val improvement)")
    parser.add_argument("--seed", type=int, default=0, help="Random seed for reproducibility")
    parser.add_argument("--workers", type=int, default=8, help="Data-loading worker processes (lower this on small machines)")
    parser.add_argument("--cache", default=None, choices=[None, "ram", "disk"], help="Cache decoded images to speed up epochs")
    parser.add_argument("--project", default=None, help="Parent folder for run outputs (default: ultralytics' runs/detect)")
    args = parser.parse_args()

    if not args.data.exists():
        print(f"ERROR: dataset config not found: {args.data}", file=sys.stderr)
        return 1

    try:
        from ultralytics import YOLO
    except ImportError:
        print("ERROR: ultralytics is not installed. Run `pip install -r backend/requirements.txt` first.", file=sys.stderr)
        return 1

    model = YOLO(args.model)
    results = model.train(
        data=str(args.data),
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        device=args.device,
        name=args.name,
        patience=args.patience,
        seed=args.seed,
        deterministic=True,
        workers=args.workers,
        cache=args.cache or False,
        project=args.project,
    )
    print(f"\nTraining complete. Best weights: {model.trainer.best}")
    print("Next: python ml/validate.py --weights <best.pt> --data", args.data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
