from app.services.inference import FALLBACK_IMAGE_SIZE, _train_imgsz, resolve_image_size


def test_positive_setting_is_used_as_given():
    assert resolve_image_size(320, 224) == 320


def test_zero_uses_the_model_training_size():
    assert resolve_image_size(0, 224) == 224


def test_zero_without_a_recorded_size_falls_back():
    assert resolve_image_size(0, None) == FALLBACK_IMAGE_SIZE
    assert resolve_image_size(None, None) == FALLBACK_IMAGE_SIZE


class _FakeModel:
    def __init__(self, ckpt):
        self.ckpt = ckpt


def test_training_size_is_read_from_the_checkpoint():
    assert _train_imgsz(_FakeModel({"train_args": {"imgsz": 224}})) == 224
    assert _train_imgsz(_FakeModel({"train_args": {"imgsz": [256, 192]}})) == 256


def test_missing_or_odd_checkpoints_give_none():
    assert _train_imgsz(_FakeModel(None)) is None
    assert _train_imgsz(_FakeModel({})) is None
    assert _train_imgsz(_FakeModel({"train_args": {"imgsz": "big"}})) is None


def test_settings_default_to_automatic_size(client):
    assert client.get("/api/settings").json()["image_size"] == 0


def test_settings_reject_sizes_between_one_and_63(client):
    assert client.patch("/api/settings", json={"image_size": 32}).status_code == 422
    assert client.patch("/api/settings", json={"image_size": 0}).json()["image_size"] == 0
    assert client.patch("/api/settings", json={"image_size": 320}).json()["image_size"] == 320