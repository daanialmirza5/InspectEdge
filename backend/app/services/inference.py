"""Computer-vision inference engine.

Wraps Ultralytics YOLO behind a small, stable interface (`InspectionEngine`)
so the rest of the app never talks to the model library directly. Supports
image, single-frame (camera), and sampled-frame video inspection.

Model resolution order, checked in `models/`:
  1. `defect_model.pt`  -> a real, user-trained defect-detection checkpoint.
  2. `yolov8n.pt`       -> a general-purpose COCO-pretrained demo model, used
                            ONLY to exercise the pipeline end-to-end. Its
                            detections are general objects, not defects, and
                            the API/UI must label it as such.
  3. neither present     -> `installed=False`; inspections return an explicit
                            "model unavailable" state (see decision_engine).

If no local checkpoint is found, we make ONE attempt to fetch the small
COCO-pretrained yolov8n.pt via ultralytics (which downloads it from
Ultralytics' release assets) and cache it into `models/`. This requires
network access; if it fails (offline, blocked), the engine simply reports
`installed=False` rather than raising.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

from app.config import settings

SEVERITY_COLORS = {
    "high": (0, 0, 220),      # red (BGR)
    "medium": (0, 165, 255),  # orange
    "low": (0, 200, 0),       # green
}

FALLBACK_IMAGE_SIZE = 640


def resolve_image_size(requested: int | None, train_imgsz: int | None) -> int:
    """Picks the inference size.

    A positive setting is used as given. 0 (the default) means "automatic":
    run at the size the active model was trained at, because a model sees
    defects at the wrong scale when the input is resized differently from
    training. Models that do not record their training size fall back to 640.
    """
    if requested and requested > 0:
        return int(requested)
    if train_imgsz and train_imgsz > 0:
        return int(train_imgsz)
    return FALLBACK_IMAGE_SIZE


def _train_imgsz(model) -> int | None:
    """Reads the training image size stored in an Ultralytics checkpoint, if any."""
    ckpt = getattr(model, "ckpt", None)
    args = ckpt.get("train_args") if isinstance(ckpt, dict) else None
    value = args.get("imgsz") if isinstance(args, dict) else None
    if isinstance(value, (list, tuple)) and value:
        value = max(value)
    try:
        return int(value) if value else None
    except (TypeError, ValueError):
        return None


@dataclass
class RawDetection:
    class_id: int
    class_name: str
    confidence: float
    x1: float
    y1: float
    x2: float
    y2: float
    severity: str


@dataclass
class InferenceResult:
    detections: list[RawDetection]
    annotated_image: np.ndarray
    width: int
    height: int
    processing_time_ms: float
    warnings: list[str] = field(default_factory=list)
    image_size_used: int | None = None
    model_available: bool = True
    error: str | None = None


@dataclass
class ModelInfo:
    installed: bool = False
    is_demo: bool = False
    name: str | None = None
    filename: str | None = None
    path: str | None = None
    format: str | None = None
    task: str | None = None
    version: str | None = None
    device: str = "cpu"
    backend: str = "ultralytics"
    loaded: bool = False
    error: str | None = None
    class_names: list[str] = field(default_factory=list)
    train_imgsz: int | None = None


def _severity_for(confidence: float) -> str:
    if confidence >= 0.85:
        return "high"
    if confidence >= 0.6:
        return "medium"
    return "low"


class InspectionEngine:
    def __init__(self) -> None:
        self._model = None
        self.info = ModelInfo()
        self.load()

    # ---- model lifecycle -------------------------------------------------
    def _resolve_local_path(self) -> tuple[Path | None, bool]:
        active = settings.models_dir / settings.active_model_filename
        if active.exists():
            return active, False
        demo = settings.models_dir / settings.demo_model_filename
        if demo.exists():
            return demo, True
        return None, False

    def _try_fetch_demo_model(self) -> Path | None:
        dest = settings.models_dir / settings.demo_model_filename
        try:
            from ultralytics import YOLO

            YOLO(str(dest))  # downloads the asset directly to `dest` if missing locally
            return dest if dest.exists() else None
        except Exception:
            return None

    def load(self) -> None:
        path, is_demo = self._resolve_local_path()
        if path is None:
            path = self._try_fetch_demo_model()
            is_demo = True

        if path is None or not path.exists():
            self.info = ModelInfo(
                installed=False,
                loaded=False,
                error=(
                    "No model found. Place a trained defect-detection checkpoint at "
                    f"'{settings.models_dir / settings.active_model_filename}', or allow network access once so "
                    "the demo COCO model can be downloaded. See models/README.md."
                ),
            )
            self._model = None
            return

        try:
            from ultralytics import YOLO

            model = YOLO(str(path))
            task = getattr(model, "task", "detect")
            names = list(model.names.values()) if hasattr(model, "names") else []
            self._model = model
            self.info = ModelInfo(
                installed=True,
                is_demo=is_demo,
                name=("Demo COCO Object Detector" if is_demo else "InspectEdge Defect Model"),
                filename=path.name,
                path=str(path),
                format=path.suffix.lstrip("."),
                task=task,
                version=("pretrained-coco" if is_demo else "custom"),
                device="cpu",
                backend="ultralytics",
                loaded=True,
                error=None,
                class_names=names,
                train_imgsz=_train_imgsz(model),
            )
        except Exception as exc:  # model file present but failed to load
            self._model = None
            self.info = ModelInfo(
                installed=True,
                is_demo=is_demo,
                filename=path.name,
                path=str(path),
                loaded=False,
                error=f"Model file found but failed to load: {exc}",
            )

    def reload(self) -> ModelInfo:
        self.load()
        return self.info

    @property
    def available(self) -> bool:
        return self._model is not None and self.info.loaded

    # ---- inference ----------------------------------------------------
    def _run(self, image: np.ndarray, *, confidence_threshold: float, iou_threshold: float, image_size: int) -> InferenceResult:
        h, w = image.shape[:2]
        start = time.perf_counter()

        if not self.available:
            return InferenceResult(
                detections=[],
                annotated_image=image.copy(),
                width=w,
                height=h,
                processing_time_ms=(time.perf_counter() - start) * 1000,
                warnings=["Model unavailable; inference did not run."],
                model_available=False,
                error=self.info.error,
            )

        imgsz = resolve_image_size(image_size, self.info.train_imgsz)
        try:
            results = self._model.predict(
                source=image,
                conf=confidence_threshold,
                iou=iou_threshold,
                imgsz=imgsz,
                verbose=False,
            )
        except Exception as exc:
            return InferenceResult(
                detections=[],
                annotated_image=image.copy(),
                width=w,
                height=h,
                processing_time_ms=(time.perf_counter() - start) * 1000,
                warnings=[f"Inference failed: {exc}"],
                model_available=False,
                error=str(exc),
            )

        detections: list[RawDetection] = []
        result = results[0]
        annotated = image.copy()

        boxes = getattr(result, "boxes", None)
        if boxes is not None:
            for box in boxes:
                cls_id = int(box.cls[0].item())
                conf = float(box.conf[0].item())
                x1, y1, x2, y2 = [float(v) for v in box.xyxy[0].tolist()]
                name = result.names.get(cls_id, str(cls_id)) if hasattr(result, "names") else str(cls_id)
                sev = _severity_for(conf)
                detections.append(RawDetection(cls_id, name, conf, x1, y1, x2, y2, sev))

                color = SEVERITY_COLORS.get(sev, (0, 200, 0))
                cv2.rectangle(annotated, (int(x1), int(y1)), (int(x2), int(y2)), color, 2)
                label = f"{name} {conf:.2f}"
                (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
                cv2.rectangle(annotated, (int(x1), int(y1) - th - 8), (int(x1) + tw + 4, int(y1)), color, -1)
                cv2.putText(annotated, label, (int(x1) + 2, int(y1) - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

        elapsed_ms = (time.perf_counter() - start) * 1000
        return InferenceResult(
            detections=detections,
            annotated_image=annotated,
            width=w,
            height=h,
            processing_time_ms=elapsed_ms,
            warnings=[],
            model_available=True,
            image_size_used=imgsz,
        )

    def inspect_image(self, image: np.ndarray, **kwargs) -> InferenceResult:
        return self._run(image, **kwargs)

    def inspect_frame(self, frame: np.ndarray, **kwargs) -> InferenceResult:
        return self._run(frame, **kwargs)

    def inspect_video(
        self,
        video_path: str,
        *,
        confidence_threshold: float,
        iou_threshold: float,
        image_size: int,
        max_sampled_frames: int,
    ) -> tuple[list[InferenceResult], int, int, float]:
        """Samples frames evenly across the video and runs inference on each.

        Returns (per_sampled_frame_results, total_frame_count, sampled_count,
        fps). Deliberately does NOT write an annotated output video: this
        environment's OpenCV/FFmpeg build has no licensed H.264 encoder
        available (only MPEG-4 "mp4v", which browsers refuse to play back
        in an HTML5 <video> tag - verified against a real Chromium
        instance during development, see docs/TDD.md "Tradeoffs"). The
        caller picks a representative annotated frame from the results
        instead, which is honest and actually renders.
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError("Could not open video file (unsupported codec or corrupt file).")

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0

        sample_count = min(max_sampled_frames, total_frames) if total_frames > 0 else max_sampled_frames
        sample_count = max(sample_count, 1)
        indices = (
            sorted(set(int(i * total_frames / sample_count) for i in range(sample_count)))
            if total_frames > 0
            else list(range(sample_count))
        )

        results: list[InferenceResult] = []
        frame_idx = 0
        target_set = set(indices)
        next_target = iter(indices)
        current_target = next(next_target, None)

        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if current_target is not None and frame_idx == current_target:
                res = self._run(frame, confidence_threshold=confidence_threshold, iou_threshold=iou_threshold, image_size=image_size)
                results.append(res)
                current_target = next(next_target, None)
            frame_idx += 1
            if current_target is None and frame_idx > max(target_set, default=0):
                break

        cap.release()
        return results, total_frames, len(results), fps


engine = InspectionEngine()
