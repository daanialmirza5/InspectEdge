import numpy as np

from app.services.preprocessing import (
    assess_quality,
    blur_score,
    decode_image,
    resize,
    to_rgb,
)


def _solid_image(h=100, w=150, value=128):
    return np.full((h, w, 3), value, dtype=np.uint8)


def test_decode_image_valid(sample_image_bytes):
    img = decode_image(sample_image_bytes)
    assert img is not None
    assert img.shape[2] == 3


def test_decode_image_invalid_bytes():
    img = decode_image(b"not an image")
    assert img is None


def test_resize_downscales_large_image():
    img = _solid_image(2000, 3000)
    out = resize(img, max_dim=1000)
    assert max(out.shape[:2]) <= 1000


def test_resize_leaves_small_image_unchanged():
    img = _solid_image(100, 150)
    out = resize(img, max_dim=1000)
    assert out.shape == img.shape


def test_to_rgb_swaps_channels():
    img = np.zeros((10, 10, 3), dtype=np.uint8)
    img[:, :, 0] = 255  # blue channel in BGR
    rgb = to_rgb(img)
    assert rgb[0, 0, 2] == 255  # blue moved to last channel
    assert rgb[0, 0, 0] == 0


def test_blur_score_flat_image_is_low():
    flat = _solid_image(200, 200, value=100)
    assert blur_score(flat) < 1.0


def test_assess_quality_flags_blurry_flat_image():
    flat = _solid_image(200, 200, value=100)
    quality = assess_quality(flat, blur_threshold=10.0)
    assert quality.is_blurry is True
    assert quality.width == 200 and quality.height == 200
