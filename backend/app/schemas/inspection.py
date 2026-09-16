from datetime import datetime

from pydantic import BaseModel

from app.schemas.detection import DetectionOut


class InspectionListItem(BaseModel):
    id: str
    created_at: datetime
    source_type: str
    product_type: str
    decision: str
    status: str
    detection_count: int
    processing_time_ms: float
    model_is_demo: bool

    model_config = {"from_attributes": True}


class InspectionListResponse(BaseModel):
    items: list[InspectionListItem]
    total: int
    page: int
    page_size: int


class InspectionOut(BaseModel):
    id: str
    created_at: datetime
    updated_at: datetime
    source_type: str
    original_filename: str
    product_type: str
    model_name: str
    model_version: str
    model_is_demo: bool
    decision: str
    decision_reason: str
    policy_version: str
    status: str
    processing_time_ms: float
    image_width: int
    image_height: int
    frames_processed: int | None
    notes: str | None
    error_message: str | None
    detections: list[DetectionOut]
    original_image_url: str
    annotated_image_url: str | None

    model_config = {"from_attributes": True}


class InspectionNotesUpdate(BaseModel):
    notes: str
