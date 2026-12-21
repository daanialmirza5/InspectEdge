#!/usr/bin/env python
"""Builds the data files for the in-browser demo (demo/ in this repository).

1. Checks the published weights against their SHA-256 and exports them to ONNX.
2. Scores the ONNX model and the PyTorch model on the held-out test split with
   the same Ultralytics validation loop, so the page can show both numbers.
3. Picks sample test images by a fixed rule (the first N file names of each
   class, sorted), runs the PyTorch model on them, and stores its boxes and the
   ground-truth boxes. The browser test later checks that the page finds the
   same boxes as Python. The images themselves are not copied: the page loads
   them from the pinned Hugging Face revision.

Usage (after ml/download_model.py and ml/fetch_neu_det.py):
    python ml/build_demo.py --weights models/defect_model.pt --data data/neu_det --out _site
"""
import argparse
import hashlib
import json
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from download_model import RELEASE_TAG, SHA256
from fetch_neu_det import CLASSES, REPO_ID, REVISION

IMGSZ = 224
CONF = 0.25
IOU = 0.7
OPSET = 18  # the lowest opset the PyTorch 2.16 exporter writes
PARITY_MIN_IOU = 0.9
PARITY_MAX_SCORE_GAP = 0.02


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def boxes_of(result) -> list[dict]:
    b = result.boxes
    out = []
    for xyxy, cls, conf in zip(b.xyxy.tolist(), b.cls.tolist(), b.conf.tolist()):
        x1, y1, x2, y2 = (round(v, 2) for v in xyxy)
        out.append({"cls": int(cls), "score": round(float(conf), 4), "x1": x1, "y1": y1, "x2": x2, "y2": y2})
    return out


def iou(a: dict, b: dict) -> float:
    ix = max(0.0, min(a["x2"], b["x2"]) - max(a["x1"], b["x1"]))
    iy = max(0.0, min(a["y2"], b["y2"]) - max(a["y1"], b["y1"]))
    inter = ix * iy
    union = (a["x2"] - a["x1"]) * (a["y2"] - a["y1"]) + (b["x2"] - b["x1"]) * (b["y2"] - b["y1"]) - inter
    return inter / union if union > 0 else 0.0


def compare(got: list[dict], want: list[dict]) -> dict:
    """Greedy one-to-one match by class and IoU; the same rule as demo/detect.js."""
    used: set[int] = set()
    worst_iou, worst_gap, unmatched = 1.0, 0.0, []
    for g in sorted(got, key=lambda d: -d["score"]):
        best, best_iou = -1, PARITY_MIN_IOU
        for j, w in enumerate(want):
            if j not in used and w["cls"] == g["cls"] and iou(g, w) >= best_iou:
                best, best_iou = j, iou(g, w)
        if best < 0:
            unmatched.append(g)
            continue
        used.add(best)
        worst_iou = min(worst_iou, best_iou)
        worst_gap = max(worst_gap, abs(g["score"] - want[best]["score"]))
    unmatched += [w for j, w in enumerate(want) if j not in used]
    # A box that sits right at the threshold may appear in one run and not the other.
    hard = [d for d in unmatched if d["score"] > CONF + PARITY_MAX_SCORE_GAP]
    return {"worst_iou": round(worst_iou, 4), "worst_score_gap": round(worst_gap, 4),
            "unmatched": len(unmatched), "unmatched_above_margin": len(hard)}


def pick_samples(test_dir: Path, per_class: int) -> list[Path]:
    picked = []
    for name in CLASSES:
        files = sorted(test_dir.glob(f"{name}_*.jpg"), key=lambda p: int(p.stem.rsplit("_", 1)[1]))
        picked += files[:per_class]
    return picked


def score(model, data_yaml: Path, label: str) -> dict:
    m = model.val(data=str(data_yaml), imgsz=IMGSZ, split="test", batch=1, plots=False, name=f"demo_{label}")
    return {
        "precision": round(float(m.box.mp), 4),
        "recall": round(float(m.box.mr), 4),
        "map50": round(float(m.box.map50), 4),
        "map50_95": round(float(m.box.map), 4),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--weights", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True, help="NEU-DET root written by fetch_neu_det.py")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--per-class", type=int, default=2)
    args = parser.parse_args()

    digest = sha256_file(args.weights)
    if digest != SHA256:
        print(f"ERROR: {args.weights} is not the published model (sha256 {digest})", file=sys.stderr)
        return 1

    import ultralytics
    from ultralytics import YOLO

    args.out.mkdir(parents=True, exist_ok=True)
    pt = YOLO(str(args.weights))
    onnx_path = Path(pt.export(format="onnx", imgsz=IMGSZ, opset=OPSET, simplify=True, dynamic=False))
    model_out = args.out / "model.onnx"
    shutil.copyfile(onnx_path, model_out)
    onnx = YOLO(str(onnx_path), task="detect")

    data_yaml = args.data / "dataset.yaml"
    metrics = {"pytorch": score(pt, data_yaml, "pt"), "onnx": score(onnx, data_yaml, "onnx")}

    items, parity = [], []
    for path in pick_samples(args.data / "images" / "test", args.per_class):
        kw = {"imgsz": IMGSZ, "conf": CONF, "iou": IOU, "verbose": False}
        r_pt = pt.predict(str(path), **kw)[0]
        r_onnx = onnx.predict(str(path), **kw)[0]
        h, w = r_pt.orig_shape
        expected = boxes_of(r_pt)
        truth = []
        label_file = args.data / "labels" / "test" / f"{path.stem}.txt"
        for line in label_file.read_text().splitlines():
            if line.strip():
                c, cx, cy, bw, bh = (float(v) for v in line.split())
                truth.append({"cls": int(c), "x1": round((cx - bw / 2) * w, 2), "y1": round((cy - bh / 2) * h, 2),
                              "x2": round((cx + bw / 2) * w, 2), "y2": round((cy + bh / 2) * h, 2)})
        items.append({"name": path.stem, "image": f"images/test/{path.name}", "width": w, "height": h,
                      "truth": truth, "expected": expected})
        parity.append({"name": path.stem, **compare(boxes_of(r_onnx), expected)})

    failed = [p for p in parity if p["unmatched_above_margin"] or p["worst_iou"] < PARITY_MIN_IOU
              or p["worst_score_gap"] > PARITY_MAX_SCORE_GAP]
    samples = {
        "source": f"https://huggingface.co/datasets/{REPO_ID}",
        "image_base": f"https://huggingface.co/datasets/{REPO_ID}/resolve/{REVISION}/",
        "revision": REVISION,
        "classes": CLASSES,
        "conf": CONF,
        "iou": IOU,
        "rule": f"first {args.per_class} test images of each class, sorted by number",
        "items": items,
    }
    meta = {
        "built_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "weights_release": RELEASE_TAG,
        "weights_sha256": SHA256,
        "onnx_sha256": sha256_file(model_out),
        "onnx_bytes": model_out.stat().st_size,
        "opset": OPSET,
        "imgsz": IMGSZ,
        "ultralytics": ultralytics.__version__,
        "test_split": metrics,
        "parity_onnx_vs_pytorch": {"images": len(parity), "failed": len(failed), "per_image": parity},
    }
    (args.out / "samples.json").write_text(json.dumps(samples, indent=1))
    (args.out / "meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps({k: v for k, v in meta.items() if k != "parity_onnx_vs_pytorch"}, indent=1))
    print(f"parity: {len(parity) - len(failed)}/{len(parity)} sample images match")
    if failed:
        print(f"ERROR: the ONNX model disagrees with PyTorch on {failed}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
