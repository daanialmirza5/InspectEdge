import csv
import io

from sqlalchemy.orm import Session

from app.models.inspection import Inspection


def inspections_csv(db: Session) -> str:
    rows = db.query(Inspection).order_by(Inspection.created_at.desc()).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "id",
            "created_at",
            "source_type",
            "product_type",
            "model_name",
            "model_version",
            "model_is_demo",
            "decision",
            "decision_reason",
            "status",
            "processing_time_ms",
            "detection_count",
            "defect_classes",
            "notes",
        ]
    )
    for insp in rows:
        classes = ";".join(sorted({d.class_name for d in insp.detections}))
        writer.writerow(
            [
                insp.id,
                insp.created_at.isoformat(),
                insp.source_type,
                insp.product_type,
                insp.model_name,
                insp.model_version,
                insp.model_is_demo,
                insp.decision,
                insp.decision_reason,
                insp.status,
                f"{insp.processing_time_ms:.2f}",
                len(insp.detections),
                classes,
                insp.notes or "",
            ]
        )
    return buf.getvalue()
