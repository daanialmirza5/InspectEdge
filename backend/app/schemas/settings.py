from pydantic import BaseModel, Field


class SettingsOut(BaseModel):
    confidence_threshold: float
    iou_threshold: float
    image_size: int
    reject_classes: list[str]
    review_classes: list[str]
    reject_min_confidence: float
    product_type_default: str
    max_upload_size_mb: int
    data_retention_days: int


class SettingsUpdate(BaseModel):
    confidence_threshold: float | None = Field(default=None, ge=0.0, le=1.0)
    iou_threshold: float | None = Field(default=None, ge=0.0, le=1.0)
    image_size: int | None = Field(default=None, ge=64, le=1920)
    reject_classes: list[str] | None = None
    review_classes: list[str] | None = None
    reject_min_confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    product_type_default: str | None = None
    max_upload_size_mb: int | None = Field(default=None, ge=1, le=200)
    data_retention_days: int | None = Field(default=None, ge=0, le=3650)
