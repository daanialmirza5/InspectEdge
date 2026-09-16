from pydantic import BaseModel


class BoundingBox(BaseModel):
    x1: float
    y1: float
    x2: float
    y2: float


class DetectionOut(BaseModel):
    id: int
    class_id: int
    class_name: str
    confidence: float
    bbox: BoundingBox
    severity: str
    mask: str | None = None

    model_config = {"from_attributes": True}

    @classmethod
    def from_orm_detection(cls, d) -> "DetectionOut":
        return cls(
            id=d.id,
            class_id=d.class_id,
            class_name=d.class_name,
            confidence=d.confidence,
            bbox=BoundingBox(x1=d.x1, y1=d.y1, x2=d.x2, y2=d.y2),
            severity=d.severity,
            mask=d.mask_path,
        )
