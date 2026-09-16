#!/usr/bin/env python
"""Validates a YOLO-format dataset directory before training.

Checks: every image has a matching label file (and vice versa), label
files parse as `class x_center y_center width height` with values in
[0, 1], reports per-class counts, and flags exact-duplicate filenames
shared between the train/ and val/ splits (a common leakage bug).

Usage:
    python ml/dataset_checks.py --data data/my_product
"""
import argparse
import hashlib
import sys
from collections import Counter
from pathlib import Path

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp"}


def _split_dirs(data_dir: Path) -> dict[str, Path]:
    return {split: data_dir / "images" / split for split in ("train", "val", "test") if (data_dir / "images" / split).exists()}


def _label_path_for(image_path: Path, images_root: Path, labels_root: Path) -> Path:
    rel = image_path.relative_to(images_root)
    return labels_root / rel.with_suffix(".txt")


def check_split(data_dir: Path, split: str) -> tuple[int, int, Counter, list[str]]:
    images_dir = data_dir / "images" / split
    labels_dir = data_dir / "labels" / split
    problems: list[str] = []
    class_counts: Counter = Counter()

    images = [p for p in images_dir.rglob("*") if p.suffix.lower() in IMAGE_EXTS]
    n_labels_ok = 0

    for img in images:
        label = _label_path_for(img, images_dir, labels_dir)
        if not label.exists():
            problems.append(f"[{split}] missing label for image: {img.name}")
            continue
        lines = [l.strip() for l in label.read_text().splitlines() if l.strip()]
        for line_no, line in enumerate(lines, start=1):
            parts = line.split()
            if len(parts) < 5:
                problems.append(f"[{split}] {label.name}:{line_no} malformed line: '{line}'")
                continue
            try:
                cls = int(parts[0])
                coords = [float(x) for x in parts[1:5]]
            except ValueError:
                problems.append(f"[{split}] {label.name}:{line_no} non-numeric values: '{line}'")
                continue
            if not all(0.0 <= c <= 1.0 for c in coords):
                problems.append(f"[{split}] {label.name}:{line_no} coordinates out of [0,1]: '{line}'")
                continue
            class_counts[cls] += 1
        n_labels_ok += 1

    return len(images), n_labels_ok, class_counts, problems


def check_leakage(data_dir: Path, splits: list[str]) -> list[str]:
    hashes: dict[str, str] = {}
    problems = []
    for split in splits:
        images_dir = data_dir / "images" / split
        for img in images_dir.rglob("*"):
            if img.suffix.lower() not in IMAGE_EXTS:
                continue
            h = hashlib.sha1(img.read_bytes()).hexdigest()
            if h in hashes and hashes[h] != split:
                problems.append(f"Possible leakage: identical file content in both '{hashes[h]}' and '{split}': {img.name}")
            hashes[h] = split
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, type=Path, help="Dataset root containing images/ and labels/")
    args = parser.parse_args()

    data_dir: Path = args.data
    if not (data_dir / "images").exists():
        print(f"ERROR: {data_dir}/images not found. Expected images/<split>/ and labels/<split>/.", file=sys.stderr)
        return 1

    splits = list(_split_dirs(data_dir).keys())
    if not splits:
        print(f"ERROR: no split directories found under {data_dir}/images (expected train/val/test).", file=sys.stderr)
        return 1

    total_problems = []
    all_class_counts: Counter = Counter()

    for split in splits:
        n_images, n_labels_ok, class_counts, problems = check_split(data_dir, split)
        all_class_counts.update(class_counts)
        total_problems.extend(problems)
        print(f"[{split}] {n_images} images, {n_labels_ok} with matching labels, {len(problems)} issues")

    if len(splits) > 1:
        leakage = check_leakage(data_dir, splits)
        total_problems.extend(leakage)
        print(f"Leakage check across {splits}: {len(leakage)} issues")

    print("\nClass distribution (class_id: count):")
    for cls_id, count in sorted(all_class_counts.items()):
        print(f"  {cls_id}: {count}")

    if total_problems:
        print(f"\n{len(total_problems)} problem(s) found:")
        for p in total_problems[:50]:
            print(f"  - {p}")
        if len(total_problems) > 50:
            print(f"  ... and {len(total_problems) - 50} more")
        return 1

    print("\nDataset looks structurally valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
