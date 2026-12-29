"""Turns checked lab results into food ideas with plain rules. Nothing here is a diagnosis or a treatment."""

from collections.abc import Callable
from typing import NamedTuple

from app.core.biomarkers import BY_ID as LAB_TESTS
from app.core.report_foods import CARBS_PER_FIBRE, FOCUSES, HOLDS, MAX_SATURATED_FAT, MAX_SATURATED_FAT_IN_PLAN, SKIPPED, SMALL_CARBS, STOPS, Focus
from app.models import FoodItem, HealthProfile, Report
from app.schemas.report import FoodGroup, ReportFoods, Source
from app.services.foods import reliable_amount
from app.services.recommendations import COST_NOTE, pick_foods, suitable_foods
from app.services.reports import compare
from app.services.suitability import caution_notes

NOTES = [
    "These are general food ideas, not a treatment. Do not stop or change any medicine because of them.",
    "Ask your doctor before changing what you eat if you are pregnant, take medicine for diabetes or to thin your blood, or have a kidney problem.",
    "Foods are chosen with the diet, allergies and budget in your profile. If this report belongs to someone else, they may not suit that person.",
]


def _join(names: list[str]) -> str:
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def _portion(food: FoodItem, nutrient: str) -> float | None:
    amount = reliable_amount(food, nutrient)
    return None if amount is None else amount * food.serving_grams / 100


def _steady_sugar(food: FoodItem) -> bool:
    carbs, fibre = _portion(food, "carbs"), _portion(food, "fibre")
    return carbs is not None and (carbs <= SMALL_CARBS or (fibre is not None and carbs <= fibre * CARBS_PER_FIBRE))


def _low_saturated_fat(most: float) -> Callable[[FoodItem], bool]:
    def check(food: FoodItem) -> bool:
        amount = _portion(food, "saturated_fat")
        return amount is not None and amount <= most

    return check


# Every suggested food must pass the check of each active focus, so an idea for one result does not work against another.
CHECKS = {"blood_sugar": _steady_sugar, "blood_fats": _low_saturated_fat(MAX_SATURATED_FAT)}
PLAN_CHECKS = CHECKS | {"blood_fats": _low_saturated_fat(MAX_SATURATED_FAT_IN_PLAN)}


class Needs(NamedTuple):
    """What a checked report asks of food."""

    active: list[Focus]
    held: list[str]
    stopped: bool  # no food may be suggested because of this report
    no_ideas: list[str]


def _labels(sides: dict[str, str], tests, side: str) -> list[str]:
    return [LAB_TESTS[t].label for t in tests if sides.get(t) == side]


def read_needs(report: Report) -> Needs:
    sides = {row.test: compare(row) for row in report.biomarkers}

    active = [f for f in FOCUSES if _labels(sides, f.tests, f.side)]
    covered = {t for f in active for t in f.tests if sides.get(t) == f.side}
    held = []
    if stopped := _labels(sides, STOPS, "above"):
        held.append(
            f"{_join(stopped)} is above the printed range. Many healthy foods, such as dals, greens, nuts and fruit, are rich in potassium "
            "and phosphorus, so we suggest no foods for this report. Ask your doctor what is safe to eat."
        )
        active, covered = [], set(sides)
    for focus in list(active):
        if high := _labels(sides, HOLDS.get(focus.id, ()), "above"):
            held.append(
                f"{_join(_labels(sides, focus.tests, focus.side))} is below the printed range, but {_join(high)} is above it. "
                f"Ask your doctor before you eat more {focus.title.removeprefix('Foods with ')}, so we show no foods for it."
            )
            active.remove(focus)
    no_ideas = [LAB_TESTS[t].label for t, side in sides.items() if side in ("below", "above") and t not in covered]
    return Needs(active, held, bool(stopped), no_ideas)


def food_ideas(report: Report, foods: list[FoodItem], profile: HealthProfile) -> ReportFoods:
    sides = {row.test: compare(row) for row in report.biomarkers}
    active, held, _, no_ideas = read_needs(report)
    result = ReportFoods(
        needs_diet=profile.diet is None, can_plan=bool(active) and profile.diet is not None, held=held, notes=[],
        no_range=_labels(sides, sides, "no_range"), no_ideas=no_ideas, groups=[],
    )
    if not active:
        return result
    checks = [CHECKS[f.id] for f in active if f.id in CHECKS]
    safe, affordable = suitable_foods(foods, profile)
    safe, affordable = ([f for f in some if f.name not in SKIPPED and all(check(f) for check in checks)] for some in (safe, affordable))
    for focus in active:
        result.groups.append(FoodGroup(
            id=focus.id, title=focus.title, nutrient=focus.nutrient if focus.side == "below" else None,
            because=[f"{label} is {focus.side} the printed range" for label in _labels(sides, focus.tests, focus.side)],
            tips=list(focus.tips), source=Source(name=focus.source[0], url=focus.source[1]),
            items=[] if profile.diet is None else pick_foods(affordable, safe, profile, (focus.nutrient,)),
        ))
    result.notes = NOTES + caution_notes(profile) + [COST_NOTE]
    return result
