"""Food, water and habit logs, and the weekly numbers made from them. Nothing here is estimated or filled in."""

from collections import Counter, defaultdict
from collections.abc import Iterable
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.meals import SLOTS
from app.models import FoodItem, HabitLog, MealLog, User, WaterLog
from app.schemas.tracking import (
    Average, DayRead, EatenFood, FoodEaten, LoggedFood, Streak, WaterEntry, WeekDay, WeeklyAnalytics,
)
from app.services.foods import to_summary
from app.services.meals import nutrient_total

TRACKED = ("energy", "protein", "carbs", "fat", "fibre", "iron", "calcium")
MAX_FOODS, MAX_WATER_ML = 60, 10_000  # for one day
TOP_FOODS = 8


class TrackingError(Exception):
    def __init__(self, message: str, status: int = 409) -> None:
        super().__init__(message)
        self.status = status


def _lock(db: Session, user: User) -> None:
    db.scalar(select(User.id).where(User.id == user.id).with_for_update())  # two quick taps cannot pass a daily limit


def _logs(db: Session, model: type, user: User, start: date, end: date) -> list:
    order = (model.habit,) if model is HabitLog else (model.id,)
    return list(db.scalars(select(model).where(model.user_id == user.id, model.log_date.between(start, end)).order_by(*order)))


def _totals(items: list[MealLog]) -> list:
    return [nutrient_total(n, items) for n in TRACKED] if items else []


def read_day(db: Session, user: User, day: date) -> DayRead:
    items, water, habits = (_logs(db, model, user, day, day) for model in (MealLog, WaterLog, HabitLog))
    return DayRead(
        date=day, items=[LoggedFood(id=i.id, slot=i.slot, food_id=i.food_id, grams=i.grams) for i in items],
        foods=[to_summary(f, user.profile) for f in {i.food_id: i.food for i in items}.values()], totals=_totals(items),
        water=[WaterEntry(id=w.id, ml=w.ml) for w in water], water_ml=sum(w.ml for w in water),
        water_goal_ml=user.profile.water_goal_ml, habits=[h.habit for h in habits],
    )


def log_meal(db: Session, user: User, day: date, slot: str, eaten: list[FoodEaten]) -> DayRead:
    wanted = {e.food_id for e in eaten}
    if set(db.scalars(select(FoodItem.id).where(FoodItem.id.in_(wanted)))) != wanted:
        raise TrackingError("We could not find that food.", 404)
    _lock(db, user)
    count = db.scalar(select(func.count()).select_from(MealLog).where(MealLog.user_id == user.id, MealLog.log_date == day))
    if count + len(eaten) > MAX_FOODS:
        raise TrackingError(f"You can log up to {MAX_FOODS} foods in a day.")
    db.add_all(MealLog(user_id=user.id, log_date=day, slot=slot, food_id=e.food_id, grams=e.grams) for e in eaten)
    db.commit()
    return read_day(db, user, day)


def log_water(db: Session, user: User, day: date, ml: int) -> DayRead:
    _lock(db, user)
    so_far = db.scalar(select(func.sum(WaterLog.ml)).where(WaterLog.user_id == user.id, WaterLog.log_date == day)) or 0
    if so_far + ml > MAX_WATER_ML:
        raise TrackingError(f"You can log up to {MAX_WATER_ML // 1000} litres in a day.")
    db.add(WaterLog(user_id=user.id, log_date=day, ml=ml))
    db.commit()
    return read_day(db, user, day)


def tick_habit(db: Session, user: User, day: date, habit: str, done: bool) -> DayRead:
    _lock(db, user)
    row = db.get(HabitLog, (user.id, day, habit))
    if done and row is None:
        db.add(HabitLog(user_id=user.id, log_date=day, habit=habit))
    elif not done and row is not None:
        db.delete(row)
    db.commit()
    return read_day(db, user, day)


def streak(days: Iterable[date], today: date) -> tuple[int, int]:
    """Days in a row up to now, and the longest run. Today only counts once done, and does not break a run before that."""
    done = {d for d in days if d <= today}
    best = run = 0
    for day in sorted(done):
        run = run + 1 if day - timedelta(days=1) in done else 1
        best = max(best, run)
    current, day = 0, today if today in done else today - timedelta(days=1)
    while day in done:
        current, day = current + 1, day - timedelta(days=1)
    return current, best


def _streaks(db: Session, user: User, today: date) -> list[Streak]:
    done: dict[str, Iterable[date]] = {"food": db.scalars(select(MealLog.log_date).where(MealLog.user_id == user.id).distinct()).all()}
    if goal := user.profile.water_goal_ml:
        reached = select(WaterLog.log_date).where(WaterLog.user_id == user.id).group_by(WaterLog.log_date).having(func.sum(WaterLog.ml) >= goal)
        done["water"] = db.scalars(reached).all()
    habits = defaultdict(list)
    for habit, day in db.execute(select(HabitLog.habit, HabitLog.log_date).where(HabitLog.user_id == user.id).order_by(HabitLog.habit)):
        habits[habit].append(day)
    results = []
    for name, days in (done | habits).items():
        current, best = streak(days, today)
        if best:
            results.append(Streak(id=name, current=current, best=best))
    return results


def _average(nutrient: str, days: list[WeekDay]) -> Average | None:
    known = [t for d in days for t in d.totals if t.nutrient == nutrient and t.amount is not None]
    if not known:
        return None
    return Average(
        nutrient=nutrient, amount=sum(t.amount for t in known) / len(known), days=len(known),
        partial=any(t.partial for t in known), high=any(t.high for t in known),
    )


def weekly(db: Session, user: User, start: date, today: date) -> WeeklyAnalytics:
    grouped: dict[type, dict[date, list]] = {}
    for model in (MealLog, WaterLog, HabitLog):
        grouped[model] = defaultdict(list)
        for row in _logs(db, model, user, start, start + timedelta(days=6)):
            grouped[model][row.log_date].append(row)
    days = []
    for day in (start + timedelta(days=i) for i in range(7)):
        items, water = grouped[MealLog][day], grouped[WaterLog][day]
        logged = {i.slot for i in items}
        days.append(WeekDay(
            date=day, slots=[s for s in SLOTS if s in logged], totals=_totals(items),
            water_ml=sum(w.ml for w in water) if water else None, habits=[h.habit for h in grouped[HabitLog][day]],
        ))
    eaten = [i for items in grouped[MealLog].values() for i in items]
    names, times, grams = {i.food_id: i.food.name for i in eaten}, Counter(i.food_id for i in eaten), Counter()
    for item in eaten:
        grams[item.food_id] += item.grams
    top = sorted(times, key=lambda f: (-times[f], names[f]))[:TOP_FOODS]
    water_days = [d.water_ml for d in days if d.water_ml is not None]
    return WeeklyAnalytics(
        week_start=start, days=days, averages=[a for n in TRACKED if (a := _average(n, days))],
        water_average_ml=sum(water_days) / len(water_days) if water_days else None, water_days=len(water_days),
        water_goal_ml=user.profile.water_goal_ml, streaks=_streaks(db, user, today),
        foods=[EatenFood(food_id=f, name=names[f], times=times[f], grams=grams[f]) for f in top],
    )
