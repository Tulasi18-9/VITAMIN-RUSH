import uuid

from sqlalchemy import CheckConstraint, ForeignKey, String, text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin

EMPTY_LIST = text("'{}'")


class HealthProfile(TimestampMixin, Base):
    """One per user, created at registration. Empty answers are NULL, never guessed."""

    __tablename__ = "health_profiles"
    __table_args__ = (
        CheckConstraint("age BETWEEN 13 AND 120", name="age_range"),
        CheckConstraint("gender IN ('female', 'male', 'other')", name="gender_known"),
        CheckConstraint("weight_kg BETWEEN 25 AND 300", name="weight_range"),
        CheckConstraint("height_cm BETWEEN 100 AND 250", name="height_range"),
        CheckConstraint("weekly_budget_inr BETWEEN 100 AND 100000", name="budget_range"),
        CheckConstraint("water_goal_ml BETWEEN 500 AND 5000", name="water_goal_range"),
        CheckConstraint("diet IN ('vegetarian', 'eggetarian', 'vegan', 'non_vegetarian')", name="diet_known"),
        CheckConstraint("activity_level IN ('low', 'light', 'moderate', 'high')", name="activity_known"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    age: Mapped[int | None]
    gender: Mapped[str | None] = mapped_column(String(10))
    weight_kg: Mapped[float | None]
    height_cm: Mapped[int | None]
    diet: Mapped[str | None] = mapped_column(String(20))
    activity_level: Mapped[str | None] = mapped_column(String(20))
    weekly_budget_inr: Mapped[int | None]
    water_goal_ml: Mapped[int | None]  # chosen by the person on the tracking page, never suggested
    restrictions: Mapped[list[str]] = mapped_column(ARRAY(String(40)), server_default=EMPTY_LIST, default=list)
    goals: Mapped[list[str]] = mapped_column(ARRAY(String(40)), server_default=EMPTY_LIST, default=list)

    allergies: Mapped[list["FoodAllergy"]] = relationship(cascade="all, delete-orphan", order_by="FoodAllergy.name")

    @property
    def is_complete(self) -> bool:
        return self.age is not None and self.diet is not None and bool(self.goals)


class FoodAllergy(Base):
    __tablename__ = "food_allergies"
    __table_args__ = (CheckConstraint("name = lower(name)", name="name_lowercase"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("health_profiles.user_id", ondelete="CASCADE"), primary_key=True
    )
    name: Mapped[str] = mapped_column(String(40), primary_key=True)
