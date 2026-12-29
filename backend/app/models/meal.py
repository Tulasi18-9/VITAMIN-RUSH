import uuid
from datetime import date

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin
from app.models.food import FoodItem
from app.models.report import Report


class MealPlan(TimestampMixin, Base):
    """One plan for each person and week. Weeks start on Monday."""

    __tablename__ = "meal_plans"
    __table_args__ = (UniqueConstraint("user_id", "week_start"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    week_start: Mapped[date]
    # Set when the plan was made to follow a report. Deleting the report keeps the plan.
    report_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("reports.id", ondelete="SET NULL"), index=True)

    report: Mapped[Report | None] = relationship()
    items: Mapped[list["MealPlanItem"]] = relationship(cascade="all, delete-orphan", lazy="selectin", order_by="MealPlanItem.id")
    grocery: Mapped[list["GroceryItem"]] = relationship(cascade="all, delete-orphan", lazy="selectin", order_by="GroceryItem.id")


class MealPlanItem(Base):
    __tablename__ = "meal_plan_items"
    __table_args__ = (
        CheckConstraint("day BETWEEN 0 AND 6", name="day_range"),
        CheckConstraint("slot IN ('breakfast', 'lunch', 'snack', 'dinner')", name="slot_known"),
        CheckConstraint("grams > 0", name="grams_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    plan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("meal_plans.id", ondelete="CASCADE"), index=True)
    day: Mapped[int]
    slot: Mapped[str] = mapped_column(String(10))
    food_id: Mapped[int] = mapped_column(ForeignKey("food_items.id", ondelete="CASCADE"))
    grams: Mapped[float]

    food: Mapped[FoodItem] = relationship(lazy="selectin")


class GroceryItem(Base):
    __tablename__ = "grocery_items"
    __table_args__ = (UniqueConstraint("plan_id", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    plan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("meal_plans.id", ondelete="CASCADE"))
    section: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(80))
    # Planned meals that use it. NULL for things the person added.
    portions: Mapped[int | None]
    # Only known for foods bought as they are eaten. Cooked weights are not shopping weights.
    grams: Mapped[float | None]
    bought: Mapped[bool] = mapped_column(server_default=false(), default=False)
