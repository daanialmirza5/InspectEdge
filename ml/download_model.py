#!/usr/bin/env python
"""Downloads the published NEU-DET defect model into models/defect_model.pt.

The weights are attached to a GitHub release of this repository rather than
committed to git. The file's SHA-256 is checked before it is installed, so
the app never loads a truncated or altered checkpoint.

Usage:
    python ml/download_model.py            # then POST /api/model/reload or restart the backend
    python ml/download_model.py --force    # replace an existing models/defect_model.pt
"""
import argparse
import hashlib
import sys
import urllib.request
from pathlib import Path

RELEASE_TAG = "v1.0.0-neu-det"
ASSET_NAME = "neu_det_yolov8n.pt"
SHA256 = "9754a806fd980248a4bd3effbc97bc07123eaf0b91e6eefcd5678dde0be4fbf2"
URL = f"https://github.com/daanialmirza5/InspectEdge/releases/download/{RELEASE_TAG}/{ASSET_NAME}"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEST = PROJECT_ROOT / "models" / "defect_model.pt"


def sha256_of(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--force", action="store_true", help="Replace an existing models/defect_model.pt")
    args = parser.parse_args()

    if DEST.exists() and not args.force:
        print(f"ERROR: {DEST} already exists. Pass --force to replace it.", file=sys.stderr)
        return 1

    print(f"Downloading {URL} ...")
    try:
        with urllib.request.urlopen(URL, timeout=120) as resp:
            data = resp.read()
    except OSError as exc:
        print(f"ERROR: download failed: {exc}", file=sys.stderr)
        return 1

    digest = sha256_of(data)
    if digest != SHA256:
        print(f"ERROR: checksum mismatch (expected {SHA256}, got {digest}). Nothing was installed.", file=sys.stderr)
        return 1

    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_bytes(data)
    print(f"Installed {DEST} ({len(data) / 1e6:.1f} MB, sha256 {digest[:12]}...)")
    print("Next: POST /api/model/reload (or restart the backend), then set the decision policy in Settings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
