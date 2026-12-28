from pydantic import BaseModel

from app.schemas.food import FoodSummary


class Guess(BaseModel):
    label: str
    # The model's own score from 0 to 1. It is not the chance of being right.
    confidence: float
    # False when our food is only the closest one we have.
    exact: bool
    # Empty when we have no nutrition data for this dish.
    foods: list[FoodSummary]


class ScanResult(BaseModel):
    guesses: list[Guess]
    sure: bool
