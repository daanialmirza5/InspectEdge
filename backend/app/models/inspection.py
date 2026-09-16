import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _uuid() -> str:
    return uuid.uuid4().hex


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Inspection(Base):
    __tablename__ = "inspections"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)

    source_type: Mapped[str] = mapped_column(String(16))  # image | video | camera
    original_filename: Mapped[str] = mapped_column(String(255))
    original_file_path: Mapped[str] = mapped_column(String(512))
    annotated_file_path: Mapped[str | None] = mapped_column(String(512), nullable=True)

    product_type: Mapped[str] = mapped_column(String(64), default="generic")

    model_name: Mapped[str] = mapped_column(String(128))
    model_version: Mapped[str] = mapped_column(String(64))
    model_is_demo: Mapped[bool] = mapped_column(default=False)

    decision: Mapped[str] = mapped_column(String(16), index=True)  # PASS | REVIEW | REJECT | ERROR
    decision_reason: Mapped[str] = mapped_column(Text, default="")
    policy_version: Mapped[str] = mapped_column(String(32), default="v1")

    status: Mapped[str] = mapped_column(String(16), default="completed")  # completed | failed
    processing_time_ms: Mapped[float] = mapped_column(Float, default=0.0)
    image_width: Mapped[int] = mapped_column(Integer, default=0)
    image_height: Mapped[int] = mapped_column(Integer, default=0)

    frames_processed: Mapped[int | None] = mapped_column(Integer, nullable=True)

    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    detections: Mapped[list["Detection"]] = relationship(
        back_populates="inspection", cascade="all, delete-orphan", lazy="selectin"
    )

    __table_args__ = (
        Index("ix_inspections_created_at", "created_at"),
        Index("ix_inspections_decision_created_at", "decision", "created_at"),
    )
