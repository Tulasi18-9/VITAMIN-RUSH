from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from app.schemas.auth import FullName
from app.schemas.common import clean_text

Gender = Literal["female", "male", "other"]
Diet = Literal["vegetarian", "eggetarian", "vegan", "non_vegetarian"]
ActivityLevel = Literal["low", "light", "moderate", "high"]
Restriction = Literal[
    "gluten_free", "lactose_free", "no_onion_garlic", "jain", "halal", "no_beef", "no_pork", "low_salt", "low_sugar"
]
Goal = Literal[
    "balanced_meals", "more_protein", "more_iron", "more_calcium", "more_fibre", "more_vegetables", "drink_more_water"
]


def _allergy(value: str) -> str:
    value = clean_text(value).lower()
    if not 2 <= len(value) <= 40:
        raise ValueError("Use 2 to 40 characters for each allergy")
    return value


def _unique(values: list) -> list:
    return list(dict.fromkeys(values))


Unique = AfterValidator(_unique)


class ProfileUpdate(BaseModel):
    """PUT replaces the whole profile, so every field must be sent. Use null for no answer."""

    model_config = ConfigDict(extra="forbid")

    full_name: FullName
    age: Annotated[int, Field(ge=13, le=120)] | None
    gender: Gender | None
    weight_kg: Annotated[float, Field(ge=25, le=300)] | None
    height_cm: Annotated[int, Field(ge=100, le=250)] | None
    diet: Diet | None
    activity_level: ActivityLevel | None
    weekly_budget_inr: Annotated[int, Field(ge=100, le=100_000)] | None
    allergies: Annotated[list[Annotated[str, AfterValidator(_allergy)]], Field(max_length=25), Unique]
    restrictions: Annotated[list[Restriction], Field(max_length=20), Unique]
    goals: Annotated[list[Goal], Field(max_length=20), Unique]


class DailyGuide(BaseModel):
    """An estimate for healthy adults, see app/core/needs.py."""

    energy_low: int
    energy_high: int
    protein: int
    calcium: int
    iron: int | None


class ProfileRead(BaseModel):
    full_name: str
    email: str
    age: int | None
    gender: Gender | None
    weight_kg: float | None
    height_cm: int | None
    diet: Diet | None
    activity_level: ActivityLevel | None
    weekly_budget_inr: int | None
    allergies: list[str]
    restrictions: list[Restriction]
    goals: list[Goal]
    is_complete: bool
    guide: DailyGuide | None
    # what the guide does not cover, or why there is none
    guide_note: str
