import cv2
from fastapi import APIRouter

from app.schemas.common import CameraStatusOut, ModelStatusOut
from app.services.inference import engine

router = APIRouter(prefix="/model", tags=["model"])


@router.get("/status", response_model=ModelStatusOut)
def model_status() -> ModelStatusOut:
    info = engine.info
    return ModelStatusOut(
        installed=info.installed,
        is_demo=info.is_demo,
        name=info.name,
        filename=info.filename,
        path=info.path,
        format=info.format,
        task=info.task,
        version=info.version,
        device=info.device,
        backend=info.backend,
        loaded=info.loaded,
        error=info.error,
        class_names=info.class_names,
        train_imgsz=info.train_imgsz,
    )


@router.post("/reload", response_model=ModelStatusOut)
def model_reload() -> ModelStatusOut:
    info = engine.reload()
    return ModelStatusOut(**info.__dict__)


@router.get("/camera/status", response_model=CameraStatusOut)
def camera_status(index: int = 0) -> CameraStatusOut:
    cap = cv2.VideoCapture(index)
    available = cap.isOpened()
    error = None if available else "No camera detected at this index, or it is in use by another application."
    if available:
        cap.release()
    return CameraStatusOut(available=available, index=index, error=error)
