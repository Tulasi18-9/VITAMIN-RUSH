from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin

EMPTY_LIST = text("'{}'")


class FoodItem(TimestampMixin, Base):
    __tablename__ = "food_items"
    __table_args__ = (
        UniqueConstraint("source", "source_id"),
        Index("ix_food_items_category", "category"),
        CheckConstraint("source IN ('usda_survey', 'usda_sr', 'open_food_facts')", name="source_known"),
        CheckConstraint("diet IN ('vegan', 'vegetarian', 'eggetarian', 'non_vegetarian')", name="diet_known"),
        CheckConstraint("cost_level BETWEEN 1 AND 3", name="cost_range"),
        CheckConstraint("serving_grams > 0", name="serving_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(20))
    source_id: Mapped[str] = mapped_column(String(20))
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    aliases: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=EMPTY_LIST, default=list)
    category: Mapped[str] = mapped_column(String(20))
    # The strictest diet that can eat this. NULL means unknown.
    diet: Mapped[str | None] = mapped_column(String(20))
    allergens: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=EMPTY_LIST, default=list)
    # Profile restriction ids this food does not suit, such as gluten_free.
    conflicts: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=EMPTY_LIST, default=list)
    ingredients: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=EMPTY_LIST, default=list)
    # Nutrients whose amount probably includes US fortification, so it may be too high for India.
    fortified: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=EMPTY_LIST, default=list)
    cost_level: Mapped[int | None]
    serving_grams: Mapped[float]
    serving_label: Mapped[str] = mapped_column(String(80))
    image_url: Mapped[str | None] = mapped_column(Text)

    nutrients: Mapped[list["FoodNutrient"]] = relationship(cascade="all, delete-orphan", lazy="selectin")

    @property
    def per_100g(self) -> dict[str, float]:
        """Known amounts only. A nutrient that is absent here is unknown, not zero."""
        return {row.nutrient: row.amount for row in self.nutrients}


class FoodNutrient(Base):
    __tablename__ = "food_nutrients"
    __table_args__ = (CheckConstraint("amount >= 0", name="amount_not_negative"),)

    food_id: Mapped[int] = mapped_column(ForeignKey("food_items.id", ondelete="CASCADE"), primary_key=True)
    nutrient: Mapped[str] = mapped_column(String(20), primary_key=True)
    amount: Mapped[float]
