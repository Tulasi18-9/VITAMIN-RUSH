import uuid

from sqlalchemy import CheckConstraint, String, text, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin
from app.models.profile import HealthProfile


class User(TimestampMixin, Base):
    """Account that owns all personal data."""

    __tablename__ = "users"
    __table_args__ = (CheckConstraint("email = lower(email)", name="email_lowercase"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(120))
    is_active: Mapped[bool] = mapped_column(server_default=true(), default=True)
    # Raising this number cancels every session issued before it.
    token_version: Mapped[int] = mapped_column(server_default=text("0"), default=0)

    profile: Mapped[HealthProfile] = relationship(cascade="all, delete-orphan", single_parent=True)
