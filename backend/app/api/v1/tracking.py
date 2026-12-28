from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query

from app.api.deps import CurrentUser, DbSession
from app.models import MealLog, User, WaterLog
from app.schemas.tracking import (
    ChangePortion, DayRead, LogMeal, LogWater, PastWeek, ReadDate, SetGoals, TickHabit, Today, WeeklyAnalytics,
)
from app.services import tracking as service

router = APIRouter(tags=["tracking"])
RowId = Annotated[int, Path(ge=1, le=2_147_483_647)]


def _owned(db: DbSession, user: User, model: type, row_id: int) -> MealLog | WaterLog:
    row = db.get(model, row_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(404, "We could not find that in your log.")
    return row


def _remove(db: DbSession, user: User, model: type, row_id: int) -> DayRead:
    row = _owned(db, user, model, row_id)
    day = row.log_date
    db.delete(row)
    db.commit()
    return service.read_day(db, user, day)


@router.get("/tracking/day", summary="Everything logged on one day")
def day(db: DbSession, user: CurrentUser, date: Annotated[ReadDate, Query()]) -> DayRead:
    return service.read_day(db, user, date)


@router.post("/tracking/meals", status_code=201, summary="Log foods you ate")
def log_meal(db: DbSession, user: CurrentUser, data: LogMeal) -> DayRead:
    try:
        return service.log_meal(db, user, data.date, data.slot, data.items)
    except service.TrackingError as error:
        raise HTTPException(error.status, str(error)) from None


@router.patch("/tracking/meals/{log_id}", summary="Correct a portion")
def change_portion(db: DbSession, user: CurrentUser, log_id: RowId, data: ChangePortion) -> DayRead:
    row = _owned(db, user, MealLog, log_id)
    row.grams = data.grams
    db.commit()
    return service.read_day(db, user, row.log_date)


@router.delete("/tracking/meals/{log_id}")
def delete_meal(db: DbSession, user: CurrentUser, log_id: RowId) -> DayRead:
    return _remove(db, user, MealLog, log_id)


@router.post("/tracking/water", status_code=201, summary="Log a drink of water")
def log_water(db: DbSession, user: CurrentUser, data: LogWater) -> DayRead:
    try:
        return service.log_water(db, user, data.date, data.ml)
    except service.TrackingError as error:
        raise HTTPException(error.status, str(error)) from None


@router.delete("/tracking/water/{log_id}")
def delete_water(db: DbSession, user: CurrentUser, log_id: RowId) -> DayRead:
    return _remove(db, user, WaterLog, log_id)


@router.put("/tracking/habits", summary="Tick or untick a habit")
def tick_habit(db: DbSession, user: CurrentUser, data: TickHabit) -> DayRead:
    return service.tick_habit(db, user, data.date, data.habit, data.done)


@router.put("/tracking/goals", status_code=204, summary="Set your own water goal, or null for none")
def set_goals(db: DbSession, user: CurrentUser, data: SetGoals) -> None:
    user.profile.water_goal_ml = data.water_ml
    db.commit()


@router.get("/analytics/weekly", summary="A week of real logs, with averages and streaks")
def weekly(
    db: DbSession, user: CurrentUser, week_start: Annotated[PastWeek, Query()], today: Annotated[Today | None, Query()] = None,
) -> WeeklyAnalytics:
    return service.weekly(db, user, week_start, today or date.today())
