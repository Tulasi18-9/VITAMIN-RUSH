"""Turns checked lab results into food ideas with plain rules. Nothing here is a diagnosis or a treatment."""

from app.core.biomarkers import BY_ID as LAB_TESTS
from app.core.report_foods import CARBS_PER_FIBRE, FOCUSES, HOLDS, MAX_SATURATED_FAT, SKIPPED, SMALL_CARBS, STOPS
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


def _low_saturated_fat(food: FoodItem) -> bool:
    amount = _portion(food, "saturated_fat")
    return amount is not None and amount <= MAX_SATURATED_FAT


# Every suggested food must pass the check of each active focus, so an idea for one result does not work against another.
CHECKS = {"blood_sugar": _steady_sugar, "blood_fats": _low_saturated_fat}


def food_ideas(report: Report, foods: list[FoodItem], profile: HealthProfile) -> ReportFoods:
    sides = {row.test: compare(row) for row in report.biomarkers}

    def labels(tests, side: str) -> list[str]:
        return [LAB_TESTS[t].label for t in tests if sides.get(t) == side]

    active = [f for f in FOCUSES if labels(f.tests, f.side)]
    covered = {t for f in active for t in f.tests if sides.get(t) == f.side}
    held = []
    if stopped := labels(STOPS, "above"):
        held.append(
            f"{_join(stopped)} is above the printed range. Many healthy foods, such as dals, greens, nuts and fruit, are rich in potassium "
            "and phosphorus, so we suggest no foods for this report. Ask your doctor what is safe to eat."
        )
        active, covered = [], set(sides)
    for focus in list(active):
        if high := labels(HOLDS.get(focus.id, ()), "above"):
            held.append(
                f"{_join(labels(focus.tests, focus.side))} is below the printed range, but {_join(high)} is above it. "
                f"Ask your doctor before you eat more {focus.title.removeprefix('Foods with ')}, so we show no foods for it."
            )
            active.remove(focus)
    result = ReportFoods(
        needs_diet=profile.diet is None, held=held, notes=[],
        no_range=labels(sides, "no_range"),
        no_ideas=[LAB_TESTS[t].label for t, side in sides.items() if side in ("below", "above") and t not in covered],
        groups=[],
    )
    if not active:
        return result
    checks = [CHECKS[f.id] for f in active if f.id in CHECKS]
    safe, affordable = suitable_foods(foods, profile)
    safe, affordable = ([f for f in some if f.name not in SKIPPED and all(check(f) for check in checks)] for some in (safe, affordable))
    for focus in active:
        result.groups.append(FoodGroup(
            id=focus.id, title=focus.title, nutrient=focus.nutrient if focus.side == "below" else None,
            because=[f"{label} is {focus.side} the printed range" for label in labels(focus.tests, focus.side)],
            tips=list(focus.tips), source=Source(name=focus.source[0], url=focus.source[1]),
            items=[] if profile.diet is None else pick_foods(affordable, safe, profile, (focus.nutrient,)),
        ))
    result.notes = NOTES + caution_notes(profile) + [COST_NOTE]
    return result
