from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.inspection import Inspection
from app.services import reports_service

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/inspections.csv")
def inspections_csv(db: Session = Depends(get_db)) -> Response:
    csv_text = reports_service.inspections_csv(db)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=inspections.csv"},
    )


@router.get("/inspections/{inspection_id}")
def inspection_report(inspection_id: str, db: Session = Depends(get_db)) -> dict:
    insp = db.get(Inspection, inspection_id)
    if insp is None:
        raise HTTPException(status_code=404, detail="Inspection not found")

    return {
        "id": insp.id,
        "created_at": insp.created_at.isoformat(),
        "source_type": insp.source_type,
        "product_type": insp.product_type,
        "model_name": insp.model_name,
        "model_version": insp.model_version,
        "model_is_demo": insp.model_is_demo,
        "decision": insp.decision,
        "decision_reason": insp.decision_reason,
        "policy_version": insp.policy_version,
        "processing_time_ms": insp.processing_time_ms,
        "image_width": insp.image_width,
        "image_height": insp.image_height,
        "notes": insp.notes,
        "detections": [
            {
                "class_name": d.class_name,
                "confidence": d.confidence,
                "bbox": {"x1": d.x1, "y1": d.y1, "x2": d.x2, "y2": d.y2},
                "severity": d.severity,
            }
            for d in insp.detections
        ],
        "original_image_url": f"/api/inspections/{insp.id}/image/original",
        "annotated_image_url": (f"/api/inspections/{insp.id}/image/annotated" if insp.annotated_file_path else None),
    }
