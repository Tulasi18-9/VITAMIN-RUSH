import uuid
from datetime import date, datetime, timedelta
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from app.schemas.common import CleanText
from app.schemas.food import FoodSummary

Slot = Literal["breakfast", "lunch", "snack", "dinner"]
Day = Annotated[int, Field(ge=0, le=6)]
RowId = Annotated[int, Field(ge=1, le=2_147_483_647)]


def _monday(value: date) -> date:
    if value.weekday() != 0:
        raise ValueError("A week must start on a Monday")
    if abs(value - date.today()) > timedelta(days=60):
        raise ValueError("Choose a week within two months of today")
    return value


WeekStart = Annotated[date, AfterValidator(_monday)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class GenerateRequest(StrictModel):
    week_start: WeekStart
    # A checked report the plan should follow
    report_id: uuid.UUID | None = None


class ReplaceRequest(StrictModel):
    plan_id: uuid.UUID
    day: Day
    slot: Slot


class ChangeFood(StrictModel):
    food_id: RowId


class AddFood(StrictModel):
    week_start: WeekStart
    day: Day
    slot: Slot
    food_id: RowId


class GroceryAdd(StrictModel):
    plan_id: uuid.UUID
    name: Annotated[CleanText, Field(min_length=1, max_length=80)]


class GroceryTick(StrictModel):
    bought: bool


class PlanItem(BaseModel):
    id: int
    food_id: int
    grams: float


class Meal(BaseModel):
    slot: Slot
    items: list[PlanItem]


class DayTotal(BaseModel):
    nutrient: str
    # null when no food that day has a value for it
    amount: float | None
    # partial: some foods have no value. high: some values are probably too high for India.
    partial: bool
    high: bool


class PlanDay(BaseModel):
    day: int
    date: date
    meals: list[Meal]
    totals: list[DayTotal]


class GroceryRead(BaseModel):
    id: int
    section: str
    name: str
    portions: int | None
    grams: float | None
    bought: bool


class PlanReport(BaseModel):
    id: uuid.UUID
    created_at: datetime
    collected_on: date | None
    aims: list[str]


class PlanRead(BaseModel):
    id: uuid.UUID
    week_start: date
    # The report this plan follows, or null
    report: PlanReport | None
    days: list[PlanDay]
    foods: list[FoodSummary]
    grocery: list[GroceryRead]
    notes: list[str]


class WeekRead(BaseModel):
    plan: PlanRead | None
