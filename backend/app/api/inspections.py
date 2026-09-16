from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.detection import Detection
from app.models.inspection import Inspection
from app.schemas.detection import DetectionOut
from app.schemas.inspection import InspectionListItem, InspectionListResponse, InspectionNotesUpdate, InspectionOut

router = APIRouter(prefix="/inspections", tags=["inspections"])


def _to_out(insp: Inspection) -> InspectionOut:
    return InspectionOut(
        id=insp.id,
        created_at=insp.created_at,
        updated_at=insp.updated_at,
        source_type=insp.source_type,
        original_filename=insp.original_filename,
        product_type=insp.product_type,
        model_name=insp.model_name,
        model_version=insp.model_version,
        model_is_demo=insp.model_is_demo,
        decision=insp.decision,
        decision_reason=insp.decision_reason,
        policy_version=insp.policy_version,
        status=insp.status,
        processing_time_ms=insp.processing_time_ms,
        image_width=insp.image_width,
        image_height=insp.image_height,
        frames_processed=insp.frames_processed,
        notes=insp.notes,
        error_message=insp.error_message,
        detections=[DetectionOut.from_orm_detection(d) for d in insp.detections],
        original_image_url=f"/api/inspections/{insp.id}/image/original",
        annotated_image_url=(f"/api/inspections/{insp.id}/image/annotated" if insp.annotated_file_path else None),
    )


@router.get("", response_model=InspectionListResponse)
def list_inspections(
    db: Session = Depends(get_db),
    decision: str | None = None,
    class_name: str | None = None,
    q: str | None = Query(default=None, description="Search by inspection ID"),
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> InspectionListResponse:
    query = db.query(Inspection)

    if decision:
        query = query.filter(Inspection.decision == decision.upper())
    if q:
        query = query.filter(Inspection.id.contains(q))
    if date_from:
        query = query.filter(Inspection.created_at >= date_from)
    if date_to:
        query = query.filter(Inspection.created_at <= date_to)
    if class_name:
        query = query.join(Detection).filter(Detection.class_name == class_name).distinct()

    total = query.with_entities(func.count(func.distinct(Inspection.id))).scalar() or 0

    rows = (
        query.order_by(Inspection.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    items = [
        InspectionListItem(
            id=r.id,
            created_at=r.created_at,
            source_type=r.source_type,
            product_type=r.product_type,
            decision=r.decision,
            status=r.status,
            detection_count=len(r.detections),
            processing_time_ms=r.processing_time_ms,
            model_is_demo=r.model_is_demo,
        )
        for r in rows
    ]
    return InspectionListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/{inspection_id}", response_model=InspectionOut)
def get_inspection(inspection_id: str, db: Session = Depends(get_db)) -> InspectionOut:
    insp = db.get(Inspection, inspection_id)
    if insp is None:
        raise HTTPException(status_code=404, detail="Inspection not found")
    return _to_out(insp)


@router.patch("/{inspection_id}/notes", response_model=InspectionOut)
def update_notes(inspection_id: str, payload: InspectionNotesUpdate, db: Session = Depends(get_db)) -> InspectionOut:
    insp = db.get(Inspection, inspection_id)
    if insp is None:
        raise HTTPException(status_code=404, detail="Inspection not found")
    insp.notes = payload.notes
    db.commit()
    db.refresh(insp)
    return _to_out(insp)


@router.delete("/{inspection_id}", status_code=204)
def delete_inspection(inspection_id: str, db: Session = Depends(get_db)) -> None:
    insp = db.get(Inspection, inspection_id)
    if insp is None:
        raise HTTPException(status_code=404, detail="Inspection not found")

    for path_str in (insp.original_file_path, insp.annotated_file_path):
        if path_str:
            p = Path(path_str)
            if p.exists():
                p.unlink(missing_ok=True)

    db.delete(insp)
    db.commit()


@router.get("/{inspection_id}/image/original")
def get_original_image(inspection_id: str, db: Session = Depends(get_db)):
    insp = db.get(Inspection, inspection_id)
    if insp is None or not Path(insp.original_file_path).exists():
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(insp.original_file_path)


@router.get("/{inspection_id}/image/annotated")
def get_annotated_image(inspection_id: str, db: Session = Depends(get_db)):
    insp = db.get(Inspection, inspection_id)
    if insp is None or not insp.annotated_file_path or not Path(insp.annotated_file_path).exists():
        raise HTTPException(status_code=404, detail="Annotated image not available")
    return FileResponse(insp.annotated_file_path)
