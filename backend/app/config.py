"""Central configuration for InspectEdge backend.

All values here are demonstration defaults for local development, not
validated factory safety thresholds. Runtime-editable values (thresholds,
model path, decision policy) are duplicated into the `settings` DB table on
first boot and can be changed via the Settings API/UI from then on; this
module only controls values that require a process restart.
"""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="INSPECTEDGE_", env_file=".env")

    app_name: str = "InspectEdge"
    environment: str = "development"

    database_url: str = f"sqlite:///{(BACKEND_DIR / 'inspectedge.db').as_posix()}"

    data_dir: Path = PROJECT_ROOT / "data"
    uploads_dir: Path = PROJECT_ROOT / "data" / "uploads" / "original"
    annotated_dir: Path = PROJECT_ROOT / "data" / "uploads" / "annotated"
    models_dir: Path = PROJECT_ROOT / "models"

    # Demo model: a general-purpose COCO-pretrained YOLOv8n checkpoint used only
    # to exercise the full pipeline end-to-end when no trained defect model is
    # installed. It is NOT a defect detector — see docs/DATASET_GUIDE.md.
    demo_model_filename: str = "yolov8n.pt"
    active_model_filename: str = "defect_model.pt"

    max_upload_size_mb: int = 15
    allowed_image_extensions: tuple[str, ...] = (".jpg", ".jpeg", ".png", ".bmp")
    allowed_video_extensions: tuple[str, ...] = (".mp4", ".avi", ".mov", ".mkv")

    cors_origins: tuple[str, ...] = (
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    )

    # Video inspection sampling: how many frames (max) to run inference on per
    # uploaded video, to keep the synchronous request bounded in the MVP.
    video_max_sampled_frames: int = 30

    def __init__(self, **data):
        super().__init__(**data)
        for d in (self.data_dir, self.uploads_dir, self.annotated_dir, self.models_dir):
            d.mkdir(parents=True, exist_ok=True)


settings = Settings()
