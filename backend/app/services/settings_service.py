"""DB-backed application settings with typed defaults.

Settings are stored as key/value/value_type rows so they can be edited at
runtime via the API without a schema migration for every new tunable.
"""
from sqlalchemy.orm import Session

from app.models.setting import Setting

DEFAULTS: dict[str, tuple[str, str]] = {
    # key: (default_value, value_type)
    "confidence_threshold": ("0.40", "float"),
    "iou_threshold": ("0.45", "float"),
    # 0 = automatic: the size the active model was trained at (see inference.resolve_image_size)
    "image_size": ("0", "int"),
    "reject_classes": ("", "list"),
    "review_classes": ("", "list"),
    "reject_min_confidence": ("0.60", "float"),
    "product_type_default": ("generic", "str"),
    "max_upload_size_mb": ("15", "int"),
    "data_retention_days": ("0", "int"),
}


def _coerce(value: str, value_type: str):
    if value_type == "float":
        return float(value)
    if value_type == "int":
        return int(value)
    if value_type == "list":
        return [v for v in (x.strip() for x in value.split(",")) if v]
    return value


def _encode(value, value_type: str) -> str:
    if value_type == "list":
        return ",".join(value)
    return str(value)


def ensure_defaults(db: Session) -> None:
    existing = {s.key for s in db.query(Setting).all()}
    for key, (default_value, value_type) in DEFAULTS.items():
        if key not in existing:
            db.add(Setting(key=key, value=default_value, value_type=value_type))
    db.commit()


def get_all(db: Session) -> dict:
    ensure_defaults(db)
    rows = {s.key: s for s in db.query(Setting).all()}
    return {key: _coerce(rows[key].value, rows[key].value_type) for key in DEFAULTS if key in rows}


def update(db: Session, updates: dict) -> dict:
    ensure_defaults(db)
    rows = {s.key: s for s in db.query(Setting).all()}
    for key, value in updates.items():
        if value is None or key not in DEFAULTS:
            continue
        _, value_type = DEFAULTS[key]
        row = rows.get(key)
        encoded = _encode(value, value_type)
        if row is None:
            row = Setting(key=key, value=encoded, value_type=value_type)
            db.add(row)
        else:
            row.value = encoded
    db.commit()
    return get_all(db)
