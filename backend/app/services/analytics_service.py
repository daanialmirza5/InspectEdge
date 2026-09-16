from collections import Counter

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.detection import Detection
from app.models.inspection import Inspection


def summary(db: Session, model_installed: bool) -> dict:
    total = db.query(func.count(Inspection.id)).scalar() or 0
    counts = dict(db.query(Inspection.decision, func.count(Inspection.id)).group_by(Inspection.decision).all())
    total_detections = db.query(func.count(Detection.id)).scalar() or 0
    avg_time = db.query(func.avg(Inspection.processing_time_ms)).scalar() or 0.0
    reject_count = counts.get("REJECT", 0)

    return {
        "total_inspections": total,
        "pass_count": counts.get("PASS", 0),
        "review_count": counts.get("REVIEW", 0),
        "reject_count": reject_count,
        "error_count": counts.get("ERROR", 0),
        "total_detections": total_detections,
        "defect_rate": (reject_count / total) if total else 0.0,
        "avg_processing_time_ms": float(avg_time),
        "model_installed": model_installed,
    }


def defects_by_class(db: Session) -> list[dict]:
    rows = (
        db.query(Detection.class_name, func.count(Detection.id))
        .group_by(Detection.class_name)
        .order_by(func.count(Detection.id).desc())
        .all()
    )
    return [{"class_name": name, "count": count} for name, count in rows]


def trends(db: Session, days: int = 30) -> list[dict]:
    rows = db.query(Inspection.created_at, Inspection.decision).all()
    buckets: dict[str, Counter] = {}
    for created_at, decision in rows:
        day = created_at.strftime("%Y-%m-%d")
        buckets.setdefault(day, Counter())[decision] += 1

    points = []
    for day in sorted(buckets.keys())[-days:]:
        c = buckets[day]
        points.append(
            {
                "date": day,
                "total": sum(c.values()),
                "pass_count": c.get("PASS", 0),
                "review_count": c.get("REVIEW", 0),
                "reject_count": c.get("REJECT", 0),
            }
        )
    return points
