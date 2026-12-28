import uuid
from datetime import date

from sqlalchemy import CheckConstraint, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin
from app.models.food import FoodItem


class MealLog(TimestampMixin, Base):
    """One food a person says they ate. Dates are on the person's own calendar."""

    __tablename__ = "meal_logs"
    __table_args__ = (
        Index("ix_meal_logs_user_id_log_date", "user_id", "log_date"),
        CheckConstraint("slot IN ('breakfast', 'lunch', 'snack', 'dinner')", name="slot_known"),
        CheckConstraint("grams > 0", name="grams_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    log_date: Mapped[date]
    slot: Mapped[str] = mapped_column(String(10))
    # RESTRICT: tidying the food list must never erase what someone ate.
    food_id: Mapped[int] = mapped_column(ForeignKey("food_items.id", ondelete="RESTRICT"))
    grams: Mapped[float]

    food: Mapped[FoodItem] = relationship(lazy="selectin")


class WaterLog(TimestampMixin, Base):
    __tablename__ = "water_logs"
    __table_args__ = (Index("ix_water_logs_user_id_log_date", "user_id", "log_date"), CheckConstraint("ml > 0", name="ml_positive"))

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    log_date: Mapped[date]
    ml: Mapped[int]


class HabitLog(Base):
    """A row means the person ticked the habit that day. No row means not ticked."""

    __tablename__ = "habit_logs"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    log_date: Mapped[date] = mapped_column(primary_key=True)
    habit: Mapped[str] = mapped_column(String(30), primary_key=True)
