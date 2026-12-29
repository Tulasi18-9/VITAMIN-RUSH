"""Builds weekly plans from meal patterns with plain rules. The same rules give the assistant its meal ideas."""

import math
import random
import uuid
from collections import Counter, defaultdict
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.meals import BOUGHT_AS_EATEN, CATEGORY_SECTIONS, OTHER, PATTERNS, SECTIONS, SHOPPING, SLOTS, STAPLES
from app.core.needs import Guide, daily_guide
from app.core.report_foods import SKIPPED, Focus
from app.models import FoodItem, GroceryItem, HealthProfile, MealPlan, MealPlanItem, Report, User
from app.schemas.meal import DayTotal, GroceryRead, Meal, PlanDay, PlanItem, PlanRead, PlanReport
from app.services.foods import curated_foods, percent_daily_value, to_summary
from app.services.recommendations import COST_NOTE, GOALS, GOOD_SOURCE, budget_limit
from app.services.report_foods import PLAN_CHECKS, read_needs
from app.services.suitability import caution_notes, find_conflict

TOTALS = ("energy", "protein", "fibre", "iron", "calcium")
AIM_WEIGHT = 2  # what a report asks for, compared with all of the person's goals together
MOST_FOODS = 8  # in one meal
TRIES = 40  # meals drawn for each slot before keeping the best one
# The largest portion of each food when a day is fitted to the daily guide. The second list is for days that are still short.
SIZED = {"grains": 2, "dishes": 2, "legumes": 2}
EXTRA = {"grains": 3, "dishes": 2.5, "legumes": 2.5, "dairy": 2, "nuts": 2, "eggs": 1.5, "meat": 2, "fish": 2}
STEP, SMALLEST = 0.5, 0.5
TYPICAL_NOTE = "Portions are typical sizes, not a calorie target. Eat more or less to suit your appetite and activity."
SIZED_NOTE = "New plans fit portions to your daily guide where they can. It is an estimate, so eat more or less to suit your appetite."
NOTES = [
    "This is a food idea, not a medical diet. If you have a health condition, check with a doctor or dietitian first.",
]

REPORT_NOTES = [
    "Meals follow your report where our foods allow it. When nothing in a meal fits your results, foods from your usual plan are used.",
    "This is not a treatment. Ask your doctor before changing what you eat if you are pregnant, take medicine for diabetes or to thin your blood, or have a kidney problem.",
]


class MealError(Exception):
    def __init__(self, message: str, status: int = 409) -> None:
        super().__init__(message)
        self.status = status


class MealPicker:
    def __init__(self, foods: list[FoodItem], profile: HealthProfile, rng: random.Random | None = None, focuses: list[Focus] = ()) -> None:
        self.rng = rng or random.Random()
        limit = budget_limit(profile)
        self.allowed = {f.name: f for f in foods if (f.cost_level or 3) <= limit and find_conflict(f, profile) is None}
        goals = [g for g in profile.goals if g in GOALS] or ["balanced_meals"]
        self.nutrients = list(dict.fromkeys(n for g in goals for n in GOALS[g][1]))
        self.aims = list(dict.fromkeys(f.nutrient for f in focuses))  # what the report asks for
        self.pools = self._pools([PLAN_CHECKS[f.id] for f in focuses if f.id in PLAN_CHECKS])
        self.used: Counter[str] = Counter()

    def _pools(self, checks: list) -> dict[str, dict[str, FoodItem]]:
        """Foods for each slot. They pass every check, or as many as still leave something to build the meal on."""
        plain = {name: f for name, f in self.allowed.items() if name not in SKIPPED}
        choices = [{n: f for n, f in plain.items() if all(check(f) for check in some)} for some in (checks, *([c] for c in checks))] if checks else []
        return {
            slot: next((c for c in choices if any(name in c for p in patterns for name in p[0])), self.allowed)
            for slot, patterns in PATTERNS.items()
        }

    def _draw(self, slot: str) -> tuple[FoodItem, ...] | None:
        allowed = self.pools[slot]
        patterns = [p for p in PATTERNS[slot] if any(name in allowed for name in p[0])]
        if not patterns:
            return None
        meal: list[FoodItem] = []
        # The first pattern of a slot with only two is the everyday one, so it comes up more often.
        pattern = self.rng.choices(patterns, [3 if len(PATTERNS[slot]) == 2 and p is PATTERNS[slot][0] else 1 for p in patterns])[0]
        for part in pattern:
            options = [allowed[name] for name in part if name in allowed and allowed[name] not in meal]
            if options:
                meal.append(self.rng.choice(options))
        return tuple(meal)

    def _score(self, meal: tuple[FoodItem, ...], same_day: set[str]) -> float:
        def gained(nutrients: list[str]) -> float:
            return sum(min(sum(percent_daily_value(f, n) or 0 for f in meal), 60) / 60 for n in nutrients) / max(len(nutrients), 1)

        repeats = sum(self.used[f.name] * (0.08 if f.name in STAPLES else 0.35) for f in meal)
        again_today = sum(f.name in same_day and f.name not in STAPLES for f in meal)
        return gained(self.nutrients) + AIM_WEIGHT * gained(self.aims) - repeats - again_today + self.rng.random() * 0.15

    def pick(self, slot: str, same_day: set[str] = frozenset(), avoid: set[str] = frozenset()) -> tuple[FoodItem, ...]:
        """Best of many random meals, or an empty meal when nothing suits the person."""
        meals = [m for _ in range(TRIES) if (m := self._draw(slot)) and {f.name for f in m} != avoid]
        if not meals:
            return ()
        best = max(meals, key=lambda m: self._score(m, same_day))
        self.used.update(f.name for f in best)
        return best


def make_picker(db: Session, profile: HealthProfile, rng: random.Random | None = None, report: Report | None = None) -> MealPicker:
    if profile.diet is None:
        raise MealError("Add your diet to your profile first, so we only plan food you eat.")
    needs = read_needs(report) if report else None
    if needs and needs.stopped:
        raise MealError(needs.held[0])
    return MealPicker(curated_foods(db), profile, rng, needs.active if needs else [])


def find_plan(db: Session, user: User, *, week_start: date | None = None, plan_id: uuid.UUID | None = None, lock: bool = False) -> MealPlan | None:
    query = select(MealPlan).where(MealPlan.user_id == user.id)
    query = query.where(MealPlan.id == plan_id) if plan_id else query.where(MealPlan.week_start == week_start)
    return db.scalar(query.with_for_update().execution_options(populate_existing=True) if lock else query)


def _shopping_for(food: FoodItem) -> list[tuple[str, str, float | None]]:
    if food.name in SHOPPING:
        return [(section, name, None) for section, name in SHOPPING[food.name]]
    return [(CATEGORY_SECTIONS.get(food.category, OTHER), food.name.split(",")[0], None)]


def sync_grocery(plan: MealPlan) -> None:
    """Matches the list to the meals. Ticks and things the person added stay."""
    needed: dict[str, dict] = {}
    for item in plan.items:
        for section, name, _ in _shopping_for(item.food):
            row = needed.setdefault(name, {"section": section, "portions": 0, "grams": 0.0})
            row["portions"] += item.grams / item.food.serving_grams
            as_eaten = item.food.name in BOUGHT_AS_EATEN or (item.food.category in ("fruit", "nuts") and item.food.name not in SHOPPING)
            row["grams"] = row["grams"] + item.grams if as_eaten and row["grams"] is not None else None
    existing = {row.name.lower(): row for row in plan.grocery}
    rows = [row for row in plan.grocery if row.portions is None and row.name.lower() not in {n.lower() for n in needed}]
    for name, data in needed.items():
        data["portions"] = math.ceil(round(data["portions"], 2))
        row = existing.get(name.lower()) or GroceryItem(name=name, bought=False)
        for field, value in data.items():
            setattr(row, field, value)
        rows.append(row)
    plan.grocery = rows


def _items(day: int, slot: str, foods: tuple[FoodItem, ...]) -> list[MealPlanItem]:
    return [MealPlanItem(day=day, slot=slot, food=f, food_id=f.id, grams=f.serving_grams) for f in foods]


def _calories(items: list[MealPlanItem]) -> float:
    return sum(i.food.per_100g.get("energy", 0) * i.grams / 100 for i in items)


def fit_portions(items: list[MealPlanItem], guide: Guide | None, already: float = 0) -> None:
    """Sizes items in half portions until the day, including `already` planned calories, is inside the guide or no step helps."""
    total = already + _calories(items)
    if guide is None or guide.energy_low <= total <= guide.energy_high:
        return
    up, middle = total < guide.energy_low, (guide.energy_low + guide.energy_high) / 2
    largest = SIZED
    while total < middle if up else total > middle:
        steps = []
        for item in items:
            size = item.grams / item.food.serving_grams
            change = item.food.per_100g.get("energy", 0) * item.food.serving_grams / 100 * STEP
            allowed = size + STEP <= largest.get(item.food.category, 0) and total + change <= guide.energy_high if up else size - STEP >= SMALLEST and total - change >= guide.energy_low
            if item.food.category in largest and change and allowed:
                steps.append((size if up else -size, -change, item.food.name, item.day, item.slot, item, change))
        if not steps:
            if up and largest is SIZED and total < guide.energy_low:
                largest = EXTRA
                continue
            return
        *_, item, change = min(steps, key=lambda s: s[:5])  # spread the change over the day, biggest foods first
        item.grams += item.food.serving_grams * (STEP if up else -STEP)
        total += change if up else -change


def generate(db: Session, user: User, week_start: date, rng: random.Random | None = None, report: Report | None = None) -> PlanRead:
    if report and not report.checked:
        raise MealError("Check the numbers on the report first.")
    picker = make_picker(db, user.profile, rng, report)
    if report and not read_needs(report).active:
        raise MealError("Nothing on this report changes which foods we suggest. Make a plan without it.")
    guide, _ = daily_guide(user.profile)
    items = []
    for day in range(7):
        planned: list[MealPlanItem] = []
        today: set[str] = set()
        for slot in SLOTS:
            meal = picker.pick(slot, today)
            today |= {f.name for f in meal}
            planned += _items(day, slot, meal)
        fit_portions(planned, guide)
        items += planned
    if not items:
        raise MealError("None of our foods fit your diet, allergies and restrictions, so we could not make a plan.")
    db.scalar(select(User.id).where(User.id == user.id).with_for_update())  # two clicks at once make one plan
    plan = find_plan(db, user, week_start=week_start)
    if plan is None:
        plan = MealPlan(user_id=user.id, week_start=week_start, items=[], grocery=[])
        db.add(plan)
    plan.items, plan.report = items, report
    for row in plan.grocery:
        row.bought = False  # a new plan means a new shopping trip
    sync_grocery(plan)
    db.commit()
    return to_read(plan, user.profile)


def replace_meal(db: Session, user: User, plan: MealPlan, day: int, slot: str, rng: random.Random | None = None) -> PlanRead:
    picker = make_picker(db, user.profile, rng, plan.report)
    old = [i for i in plan.items if i.day == day and i.slot == slot]
    others = [i for i in plan.items if i not in old]
    picker.used.update(i.food.name for i in others)
    current = {i.food.name for i in old}
    picker.used.update(current)
    meal = picker.pick(slot, {i.food.name for i in others if i.day == day}, avoid=current)
    if not meal:
        raise MealError("We have no other meal that fits your diet, allergies and budget here.")
    new = _items(day, slot, meal)
    fit_portions(new, daily_guide(user.profile)[0], _calories([i for i in others if i.day == day]))
    plan.items = others + new
    sync_grocery(plan)
    db.commit()
    return to_read(plan, user.profile)


def change_food(db: Session, user: User, plan: MealPlan, item: MealPlanItem, food: FoodItem) -> PlanRead:
    item.food, item.food_id, item.grams = food, food.id, food.serving_grams
    sync_grocery(plan)
    db.commit()
    return to_read(plan, user.profile)


def add_food(db: Session, user: User, plan: MealPlan, day: int, slot: str, food: FoodItem) -> PlanRead:
    meal = [i for i in plan.items if i.day == day and i.slot == slot]
    if reason := find_conflict(food, user.profile):
        raise MealError(f"{food.name} does not fit your profile: {reason[0].lower()}{reason[1:]}.")
    if any(i.food_id == food.id for i in meal):
        raise MealError(f"{food.name} is already in that meal.")
    if len(meal) >= MOST_FOODS:
        raise MealError(f"That meal already has {MOST_FOODS} foods. Choose another one.")
    plan.items.extend(_items(day, slot, (food,)))
    sync_grocery(plan)
    db.commit()
    return to_read(plan, user.profile)


def add_grocery(db: Session, plan: MealPlan, name: str) -> None:
    if any(row.name.lower() == name.lower() for row in plan.grocery):
        raise MealError("That is already on your list.")
    if sum(row.portions is None for row in plan.grocery) >= 50:
        raise MealError("You can add up to 50 things of your own.")
    plan.grocery.append(GroceryItem(section=OTHER, name=name, bought=False))
    db.commit()


def nutrient_total(nutrient: str, items: list) -> DayTotal:
    """Adds up one nutrient. Items need a food and grams, so planned and logged foods both work."""
    known = [i for i in items if nutrient in i.food.per_100g]
    return DayTotal(
        nutrient=nutrient, amount=sum(i.food.per_100g[nutrient] * i.grams / 100 for i in known) if known else None,
        partial=len(known) < len(items), high=any(nutrient in i.food.fortified for i in known),
    )


def _aims(plan: MealPlan) -> list[str]:
    """What the plan does for its report. A nutrient counts only when some planned food is a good source of it."""
    foods = {i.food_id: i.food for i in plan.items}.values()
    return [
        f.aim for f in read_needs(plan.report).active
        if f.side == "above" or any((percent_daily_value(food, f.nutrient) or 0) >= GOOD_SOURCE for food in foods)
    ]


def to_read(plan: MealPlan, profile: HealthProfile) -> PlanRead:
    grouped = defaultdict(list)
    for item in plan.items:
        grouped[item.day, item.slot].append(item)
    days = []
    for day in range(7):
        meals = [Meal(slot=s, items=[PlanItem(id=i.id, food_id=i.food_id, grams=i.grams) for i in grouped[day, s]]) for s in SLOTS]
        eaten = [i for s in SLOTS for i in grouped[day, s]]
        days.append(PlanDay(day=day, date=plan.week_start + timedelta(days=day), meals=meals, totals=[nutrient_total(n, eaten) for n in TOTALS]))
    order = {name: i for i, name in enumerate(SECTIONS)}
    grocery = sorted(plan.grocery, key=lambda r: (order.get(r.section, 99), r.name))
    report = plan.report and PlanReport(
        id=plan.report.id, created_at=plan.report.created_at, collected_on=plan.report.collected_on,
        aims=_aims(plan),
    )
    return PlanRead(
        id=plan.id, week_start=plan.week_start, report=report, days=days,
        foods=[to_summary(f, profile) for f in {i.food_id: i.food for i in plan.items}.values()],
        grocery=[GroceryRead(**{f: getattr(r, f) for f in GroceryRead.model_fields}) for r in grocery],
        notes=(REPORT_NOTES if report else []) + [SIZED_NOTE if daily_guide(profile)[0] else TYPICAL_NOTE] + NOTES + [COST_NOTE] + caution_notes(profile),
    )
