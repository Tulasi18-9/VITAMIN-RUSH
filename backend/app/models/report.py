import uuid
from datetime import date

from sqlalchemy import CheckConstraint, ForeignKey, String, Text, UniqueConstraint, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin


class Report(TimestampMixin, Base):
    """Values read from a lab report. The uploaded file, its name and its full text are never stored."""

    __tablename__ = "reports"
    __table_args__ = (CheckConstraint("read_by IN ('text', 'ocr')", name="read_by_known"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    collected_on: Mapped[date | None]
    read_by: Mapped[str] = mapped_column(String(10))
    # Nothing is explained until the person has checked the numbers against their report.
    checked: Mapped[bool] = mapped_column(server_default=false(), default=False)

    biomarkers: Mapped[list["Biomarker"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="Biomarker.id"
    )


class Biomarker(Base):
    __tablename__ = "biomarkers"
    __table_args__ = (
        UniqueConstraint("report_id", "test"),
        CheckConstraint("value >= 0", name="value_not_negative"),
        CheckConstraint("ref_low <= ref_high", name="range_ordered"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("reports.id", ondelete="CASCADE"))
    test: Mapped[str] = mapped_column(String(30))
    # NULL means it could not be read or was not printed. It is never guessed.
    value: Mapped[float | None]
    unit: Mapped[str | None] = mapped_column(String(10))
    ref_low: Mapped[float | None]
    ref_high: Mapped[float | None]
    source_line: Mapped[str | None] = mapped_column(Text)
    unclear: Mapped[bool] = mapped_column(server_default=false(), default=False)
