"""Import every model here so Alembic can see it."""

from app.models.profile import FoodAllergy, HealthProfile
from app.models.user import User

__all__ = ["FoodAllergy", "HealthProfile", "User"]
