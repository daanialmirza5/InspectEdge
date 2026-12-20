#!/usr/bin/env python
"""Evaluates a trained checkpoint on a held-out split and writes metrics.

Reports precision, recall, mAP50, mAP50-95, and per-class breakdown using
ultralytics' own validation loop (never fabricated). Writes a JSON summary
alongside ultralytics' plots/confusion matrix in `runs/validate/<name>/`.

Usage:
    python ml/validate.py --weights runs/detect/my_run/weights/best.pt --data data/my_product/dataset.yaml
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("--weights", required=True, type=Path)
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--imgsz", type=int, default=0, help="0 = the size the model was trained at (recommended)")
    parser.add_argument("--split", default="val", choices=["val", "test"])
    parser.add_argument("--name", default="inspectedge_validate")
    args = parser.parse_args()

    if not args.weights.exists():
        print(f"ERROR: weights not found: {args.weights}", file=sys.stderr)
        return 1
    if not args.data.exists():
        print(f"ERROR: dataset config not found: {args.data}", file=sys.stderr)
        return 1

    try:
        from ultralytics import YOLO
    except ImportError:
        print("ERROR: ultralytics is not installed.", file=sys.stderr)
        return 1

    model = YOLO(str(args.weights))
    imgsz = args.imgsz
    if imgsz <= 0:
        train_args = (getattr(model, "ckpt", None) or {}).get("train_args") or {}
        imgsz = int(train_args.get("imgsz") or 640)
    metrics = model.val(data=str(args.data), imgsz=imgsz, split=args.split, name=args.name)

    summary = {
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "weights": str(args.weights),
        "dataset": str(args.data),
        "split": args.split,
        "imgsz": imgsz,
        "precision_mean": float(metrics.box.mp),
        "recall_mean": float(metrics.box.mr),
        "map50": float(metrics.box.map50),
        "map50_95": float(metrics.box.map),
        "per_class": {
            name: {
                "precision": float(metrics.box.p[i]) if i < len(metrics.box.p) else None,
                "recall": float(metrics.box.r[i]) if i < len(metrics.box.r) else None,
                "ap50": float(metrics.box.ap50[i]) if i < len(metrics.box.ap50) else None,
            }
            for i, name in metrics.names.items()
        },
    }

    out_path = Path("runs") / "validate" / f"{args.name}_metrics.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2))

    print(json.dumps(summary, indent=2))
    print(f"\nWritten to {out_path}")
    print(
        "Record this file's path, date, and dataset alongside the model before deploying it - "
        "the app does not display or claim any accuracy numbers on its own."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
