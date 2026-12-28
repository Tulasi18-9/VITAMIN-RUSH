"""Import every model here so Alembic can see it."""

from app.models.chat import ChatMessage, ChatSession
from app.models.food import FoodItem, FoodNutrient
from app.models.meal import GroceryItem, MealPlan, MealPlanItem
from app.models.profile import FoodAllergy, HealthProfile
from app.models.report import Biomarker, Report
from app.models.tracking import HabitLog, MealLog, WaterLog
from app.models.user import User

__all__ = [
    "Biomarker", "ChatMessage", "ChatSession", "FoodAllergy", "FoodItem", "FoodNutrient", "GroceryItem", "HabitLog", "HealthProfile",
    "MealLog", "MealPlan", "MealPlanItem", "Report", "User", "WaterLog",
]
