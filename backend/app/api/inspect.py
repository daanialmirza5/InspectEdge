import time

import cv2
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.config import settings as app_settings
from app.database import get_db
from app.models.detection import Detection
from app.models.inspection import Inspection
from app.schemas.inspection import InspectionOut
from app.services import decision_engine, settings_service
from app.services.inference import engine
from app.services.pipeline import InvalidImageError, run_image_pipeline
from app.utils.files import UploadValidationError, read_upload, save_bytes

router = APIRouter(prefix="/inspect", tags=["inspect"])


def _inspection_to_out(insp: Inspection) -> InspectionOut:
    from app.api.inspections import _to_out

    return _to_out(insp)


@router.post("/image", response_model=InspectionOut)
async def inspect_image(
    db: Session = Depends(get_db),
    file: UploadFile = File(...),
    product_type: str = Form(default="generic"),
) -> InspectionOut:
    cfg = settings_service.get_all(db)
    try:
        data, ext = await read_upload(file, app_settings.allowed_image_extensions, cfg["max_upload_size_mb"])
    except UploadValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        inspection = run_image_pipeline(
            db,
            original_bytes=data,
            original_ext=ext,
            original_filename=file.filename or "upload",
            source_type="image",
            product_type=product_type,
        )
    except InvalidImageError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return _inspection_to_out(inspection)


@router.post("/camera", response_model=InspectionOut)
async def inspect_camera(
    db: Session = Depends(get_db),
    camera_index: int = Form(default=0),
    product_type: str = Form(default="generic"),
) -> InspectionOut:
    """Captures ONE frame from a server-side camera and inspects it. There is
    no true continuous video stream in this MVP — repeat this call to get a
    fresh frame each time (a documented, honest scope limitation)."""
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        cap.release()
        raise HTTPException(status_code=503, detail="Could not open camera. Check the device is connected and not in use by another application.")

    ok, frame = cap.read()
    cap.release()
    if not ok or frame is None:
        raise HTTPException(status_code=503, detail="Camera opened but no frame could be captured.")

    ok, buf = cv2.imencode(".jpg", frame)
    if not ok:
        raise HTTPException(status_code=500, detail="Failed to encode captured frame.")

    try:
        inspection = run_image_pipeline(
            db,
            original_bytes=buf.tobytes(),
            original_ext=".jpg",
            original_filename=f"camera_{camera_index}.jpg",
            source_type="camera",
            product_type=product_type,
        )
    except InvalidImageError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return _inspection_to_out(inspection)


@router.post("/video", response_model=InspectionOut)
async def inspect_video(
    db: Session = Depends(get_db),
    file: UploadFile = File(...),
    product_type: str = Form(default="generic"),
) -> InspectionOut:
    """Samples frames from the uploaded video and runs inference on each
    (bounded by `video_max_sampled_frames`). This is a synchronous, offline
    batch process for the MVP, not a live stream. The annotated "evidence"
    saved is a single representative frame (the sampled frame with the
    strongest detection, or the middle frame if none), not a re-muxed
    output video: this environment's OpenCV build has no H.264 encoder, and
    the MPEG-4 fallback it can write is not playable in a browser - see
    docs/TDD.md "Tradeoffs". The original uploaded video is still served
    as-is and will play back if it was encoded in a browser-supported
    codec (true for virtually all camera/phone-recorded video)."""
    cfg = settings_service.get_all(db)
    try:
        data, ext = await read_upload(file, app_settings.allowed_video_extensions, cfg["max_upload_size_mb"] * 10)
    except UploadValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    original_path = save_bytes(data, app_settings.uploads_dir, ext)

    start = time.perf_counter()
    try:
        frame_results, total_frames, sampled, fps = engine.inspect_video(
            str(original_path),
            confidence_threshold=cfg["confidence_threshold"],
            iou_threshold=cfg["iou_threshold"],
            image_size=cfg["image_size"],
            max_sampled_frames=app_settings.video_max_sampled_frames,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    all_detections = [d for r in frame_results for d in r.detections]
    model_available = frame_results[0].model_available if frame_results else engine.available

    decision = decision_engine.evaluate(
        [decision_engine.Detection(d.class_name, d.confidence) for d in all_detections],
        confidence_threshold=cfg["confidence_threshold"],
        reject_classes=cfg["reject_classes"],
        review_classes=cfg["review_classes"],
        reject_min_confidence=cfg["reject_min_confidence"],
        model_available=model_available,
    )

    processing_time_ms = (time.perf_counter() - start) * 1000

    annotated_rel_path = None
    if frame_results:
        best_frame = max(
            frame_results,
            key=lambda r: max((d.confidence for d in r.detections), default=-1.0),
        )
        ok, buf = cv2.imencode(".jpg", best_frame.annotated_image)
        if ok:
            annotated_rel_path = str(save_bytes(buf.tobytes(), app_settings.annotated_dir, ".jpg"))

    inspection = Inspection(
        source_type="video",
        original_filename=file.filename or "video upload",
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
        processing_time_ms=processing_time_ms,
        image_width=frame_results[0].width if frame_results else 0,
        image_height=frame_results[0].height if frame_results else 0,
        frames_processed=sampled,
    )
    db.add(inspection)
    db.flush()

    for d in all_detections:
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

    return _inspection_to_out(inspection)
