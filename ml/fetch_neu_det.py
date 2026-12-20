#!/usr/bin/env python
"""Downloads the NEU-DET steel surface defect dataset and prepares it for training.

Source: NEU-DET-corrected on Hugging Face (DOI 10.57967/hf/10536), pinned to
one revision so every run trains and tests on exactly the same files. It is
the NEU Surface Defect Database (Song & Yan, Northeastern University) with
1,797 of the 1,800 original images kept byte-for-byte, 3 duplicate images and
3 duplicate boxes removed, YOLO labels, and a seeded, class-stratified
80/10/10 train/val/test split.

The images are not stored in this repository. The original authors state no
licence and share the data for research use with a request to cite their
papers (see docs/MODEL_CARD.md). Check their terms before any commercial use.

Usage:
    pip install -r ml/requirements.txt
    python ml/fetch_neu_det.py                  # -> data/neu_det/
    python ml/dataset_checks.py --data data/neu_det
"""
import argparse
import sys
from pathlib import Path

REPO_ID = "KeenForgeAI/NEU-DET-corrected"
REVISION = "cbb799e5e5b8198d6228d94778f835082e42883c"
CLASSES = ["crazing", "inclusion", "patches", "pitted_surface", "rolled-in_scale", "scratches"]
SPLITS = ("train", "val", "test")
EXPECTED_IMAGES = 1797

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def write_dataset_yaml(root: Path) -> Path:
    """Writes a YOLO dataset file with an absolute path, so it works from any directory."""
    lines = [
        "# NEU-DET-corrected, written by ml/fetch_neu_det.py",
        f"# Source: https://huggingface.co/datasets/{REPO_ID} (revision {REVISION})",
        f"path: {root.resolve().as_posix()}",
        "train: images/train",
        "val: images/val",
        "test: images/test",
        f"nc: {len(CLASSES)}",
        "names:",
        *[f"  {i}: {name}" for i, name in enumerate(CLASSES)],
    ]
    out = root / "dataset.yaml"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def verify(root: Path) -> list[str]:
    """Checks the download is complete: every split present, every image labelled, nothing missing."""
    problems: list[str] = []
    total = 0
    for split in SPLITS:
        images = sorted((root / "images" / split).glob("*.jpg"))
        total += len(images)
        if not images:
            problems.append(f"no images in images/{split}")
        for img in images:
            if not (root / "labels" / split / f"{img.stem}.txt").exists():
                problems.append(f"missing label for {split}/{img.name}")
    if total != EXPECTED_IMAGES:
        problems.append(f"expected {EXPECTED_IMAGES} images, found {total}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=PROJECT_ROOT / "data" / "neu_det", help="Where to put the dataset")
    args = parser.parse_args()

    try:
        from huggingface_hub import snapshot_download
    except ImportError:
        print("ERROR: huggingface_hub is not installed. Run `pip install -r ml/requirements.txt`.", file=sys.stderr)
        return 1

    args.out.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {REPO_ID} @ {REVISION[:12]} to {args.out} ...")
    snapshot_download(
        REPO_ID,
        repo_type="dataset",
        revision=REVISION,
        local_dir=str(args.out),
        allow_patterns=["images/**", "labels/**", "LICENSE", "README.md"],
    )

    problems = verify(args.out)
    if problems:
        print(f"ERROR: the download is incomplete ({len(problems)} problems):", file=sys.stderr)
        for p in problems[:20]:
            print(f"  - {p}", file=sys.stderr)
        return 1

    yaml_path = write_dataset_yaml(args.out)
    counts = {s: len(list((args.out / "images" / s).glob("*.jpg"))) for s in SPLITS}
    print(f"OK: {sum(counts.values())} images ({', '.join(f'{k} {v}' for k, v in counts.items())})")
    print(f"Dataset file: {yaml_path}")
    print(f"Next: python ml/dataset_checks.py --data {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
