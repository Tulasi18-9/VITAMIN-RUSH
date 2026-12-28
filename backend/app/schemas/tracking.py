import datetime as dt
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field

from app.schemas.food import FoodSummary
from app.schemas.meal import DayTotal, RowId, Slot, StrictModel

WRITE_DAYS, READ_DAYS = 60, 400


def _within(days_back: int):
    def check(value: dt.date) -> dt.date:
        # One day ahead is allowed because the person's calendar can be ahead of the server's.
        if not -days_back <= (value - dt.date.today()).days <= 1:
            raise ValueError(f"Choose a day from the last {days_back} days, not in the future")
        return value
    return AfterValidator(check)


def _monday(value: dt.date) -> dt.date:
    if value.weekday() != 0:
        raise ValueError("A week must start on a Monday")
    return value


LogDate = Annotated[dt.date, _within(WRITE_DAYS)]
ReadDate = Annotated[dt.date, _within(READ_DAYS)]
Today = Annotated[dt.date, _within(1)]
PastWeek = Annotated[dt.date, AfterValidator(_monday), _within(READ_DAYS)]
Grams = Annotated[float, Field(ge=1, le=2000, allow_inf_nan=False)]
Habit = Literal["ate_fruit", "ate_vegetables", "moved_30_minutes", "slept_7_hours", "no_sugary_drinks"]


class FoodEaten(StrictModel):
    food_id: RowId
    grams: Grams


class LogMeal(StrictModel):
    date: LogDate
    slot: Slot
    items: Annotated[list[FoodEaten], Field(min_length=1, max_length=10)]


class ChangePortion(StrictModel):
    grams: Grams


class LogWater(StrictModel):
    date: LogDate
    ml: Annotated[int, Field(ge=50, le=2000)]


class TickHabit(StrictModel):
    date: LogDate
    habit: Habit
    done: bool


class SetGoals(StrictModel):
    water_ml: Annotated[int, Field(ge=500, le=5000)] | None


class LoggedFood(BaseModel):
    id: int
    slot: Slot
    food_id: int
    grams: float


class WaterEntry(BaseModel):
    id: int
    ml: int


class DayRead(BaseModel):
    date: dt.date
    items: list[LoggedFood]
    foods: list[FoodSummary]
    # Empty when nothing was logged, which is not the same as eating nothing.
    totals: list[DayTotal]
    water: list[WaterEntry]
    water_ml: int
    water_goal_ml: int | None
    habits: list[Habit]


class WeekDay(BaseModel):
    date: dt.date
    slots: list[Slot]
    totals: list[DayTotal]
    # null when no water was logged
    water_ml: int | None
    habits: list[Habit]


class Average(BaseModel):
    nutrient: str
    amount: float
    # How many days have a value. Days without one are left out, never counted as zero.
    days: int
    partial: bool
    high: bool


class Streak(BaseModel):
    id: Literal["food", "water"] | Habit
    current: int
    best: int


class EatenFood(BaseModel):
    food_id: int
    name: str
    times: int
    grams: float


class WeeklyAnalytics(BaseModel):
    week_start: dt.date
    days: list[WeekDay]
    averages: list[Average]
    water_average_ml: float | None
    water_days: int
    water_goal_ml: int | None
    foods: list[EatenFood]
    streaks: list[Streak]
