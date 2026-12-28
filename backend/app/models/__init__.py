"""Import every model here so Alembic can see it."""

from app.models.food import FoodItem, FoodNutrient
from app.models.profile import FoodAllergy, HealthProfile
from app.models.user import User

__all__ = ["FoodAllergy", "FoodItem", "FoodNutrient", "HealthProfile", "User"]
