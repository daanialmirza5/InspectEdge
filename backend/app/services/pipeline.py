"""Glues preprocessing -> inference -> decision engine -> persistence
together for a single image (upload or camera-captured frame). Used by both
the image and camera inspection endpoints so they behave identically.
"""
import cv2
from sqlalchemy.orm import Session

from app.config import settings as app_settings
from app.models.detection import Detection
from app.models.inspection import Inspection
from app.services import decision_engine, settings_service
from app.services.inference import engine
from app.services.preprocessing import decode_image, preprocess
from app.utils.files import save_bytes


class InvalidImageError(Exception):
    pass


def run_image_pipeline(
    db: Session,
    *,
    original_bytes: bytes,
    original_ext: str,
    original_filename: str,
    source_type: str,
    product_type: str,
) -> Inspection:
    image = decode_image(original_bytes)
    if image is None:
        raise InvalidImageError("File could not be decoded as an image. It may be corrupt or an unsupported format.")

    cfg = settings_service.get_all(db)
    pre = preprocess(image)

    result = engine.inspect_image(
        pre,
        confidence_threshold=cfg["confidence_threshold"],
        iou_threshold=cfg["iou_threshold"],
        image_size=cfg["image_size"],
    )

    decision = decision_engine.evaluate(
        [decision_engine.Detection(d.class_name, d.confidence) for d in result.detections],
        confidence_threshold=cfg["confidence_threshold"],
        reject_classes=cfg["reject_classes"],
        review_classes=cfg["review_classes"],
        reject_min_confidence=cfg["reject_min_confidence"],
        model_available=result.model_available,
    )

    original_path = save_bytes(original_bytes, app_settings.uploads_dir, original_ext)

    annotated_rel_path = None
    if result.model_available:
        ok, buf = cv2.imencode(".jpg", result.annotated_image)
        if ok:
            annotated_path = save_bytes(buf.tobytes(), app_settings.annotated_dir, ".jpg")
            annotated_rel_path = str(annotated_path)

    inspection = Inspection(
        source_type=source_type,
        original_filename=original_filename,
        original_file_path=str(original_path),
        annotated_file_path=annotated_rel_path,
        product_type=product_type or cfg["product_type_default"],
        model_name=engine.info.name or "none",
        model_version=engine.info.version or "unknown",
        model_is_demo=engine.info.is_demo,
        decision=decision.decision,
        decision_reason=decision.reason,
        policy_version=decision.policy_version,
        status="completed",
        processing_time_ms=result.processing_time_ms,
        image_width=result.width,
        image_height=result.height,
        error_message=result.error,
    )
    db.add(inspection)
    db.flush()

    for d in result.detections:
        db.add(
            Detection(
                inspection_id=inspection.id,
                class_id=d.class_id,
                class_name=d.class_name,
                confidence=d.confidence,
                x1=d.x1,
                y1=d.y1,
                x2=d.x2,
                y2=d.y2,
                severity=d.severity,
            )
        )

    db.commit()
    db.refresh(inspection)
    return inspection
