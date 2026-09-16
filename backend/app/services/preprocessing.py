"""OpenCV-based preprocessing utilities.

Every function here is opt-in and side-effect-free (returns a new array),
so the inference service can compose only the steps it needs instead of
running a fixed, possibly feature-destroying pipeline by default.
"""
from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class ImageQuality:
    blur_score: float
    is_blurry: bool
    width: int
    height: int


def decode_image(data: bytes) -> np.ndarray | None:
    arr = np.frombuffer(data, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    return img


def resize(image: np.ndarray, max_dim: int = 1280) -> np.ndarray:
    h, w = image.shape[:2]
    scale = min(1.0, max_dim / max(h, w))
    if scale >= 1.0:
        return image
    return cv2.resize(image, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)


def to_rgb(image: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)


def apply_clahe(image: np.ndarray) -> np.ndarray:
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l2 = clahe.apply(l)
    merged = cv2.merge((l2, a, b))
    return cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)


def denoise(image: np.ndarray) -> np.ndarray:
    return cv2.fastNlMeansDenoisingColored(image, None, 5, 5, 7, 21)


def blur_score(image: np.ndarray) -> float:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def assess_quality(image: np.ndarray, blur_threshold: float = 60.0) -> ImageQuality:
    h, w = image.shape[:2]
    score = blur_score(image)
    return ImageQuality(blur_score=score, is_blurry=score < blur_threshold, width=w, height=h)


def preprocess(
    image: np.ndarray,
    *,
    max_dim: int = 1280,
    use_clahe: bool = False,
    use_denoise: bool = False,
) -> np.ndarray:
    """Composable default preprocessing pipeline used before inference."""
    out = resize(image, max_dim=max_dim)
    if use_clahe:
        out = apply_clahe(out)
    if use_denoise:
        out = denoise(out)
    return out
