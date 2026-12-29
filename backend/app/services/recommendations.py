"""Rule-based food suggestions and swaps. Every number comes from the food database."""

from collections import Counter

from app.core.nutrients import BY_ID, POSITIVE
from app.models import FoodItem, HealthProfile
from app.schemas.food import (
    FoodSuggestion, Highlight, Recommendation, RecommendationGroup, RecommendationResult, Swap, SwapMatch, SwapResult,
)
from app.services.foods import percent_daily_value, reliable_amount, to_summary
from app.services.suitability import caution_notes, find_conflict

GOOD_SOURCE = 10  # percent of the daily value in a portion, the FDA's "good source" level
MIN_SWAP_SHARE = 0.5  # a swap must give at least half of the original's focus nutrients
PER_GROUP = 6
NOT_SUGGESTED = {"fats", "sweets", "packaged"}
# Foods that play a similar part in a meal.
ROLES = (
    {"legumes", "dairy", "eggs", "meat", "fish", "nuts"}, {"grains"}, {"vegetables", "greens"}, {"fruit"}, {"dishes"},
    {"drinks", "dairy"}, {"fats"}, {"sweets", "fruit"},
)
GOALS = {
    "more_protein": ("More protein", ("protein",), "Spread protein through the day by adding one of these to each meal."),
    "more_iron": ("More iron", ("iron",), "The body absorbs plant iron better with vitamin C, so add lemon, guava or tomato."),
    "more_calcium": ("More calcium", ("calcium",), "Curd, paneer, greens and sesame all add up over a day."),
    "more_fibre": ("More fibre", ("fibre",), "Increase fibre slowly and drink enough water with it."),
    "more_vegetables": ("More vegetables", ("vitamin_a", "vitamin_c", "folate", "fibre"), "Try one cooked and one raw vegetable each day."),
    "balanced_meals": ("Balanced meals", ("protein", "fibre", "iron", "calcium"), "Fill half your plate with vegetables, then add a grain and a protein."),
}
COST_NOTE = "Cost levels are our rough guess for India, not live prices."
SWAP_NOTE = "Swaps have similar amounts of the nutrients shown. They are not equal in every way and are not medical advice."


def budget_limit(profile: HealthProfile | None) -> int:
    """Highest cost level to suggest. These cut-offs are app rules, not price data."""
    budget = profile.weekly_budget_inr if profile else None
    return 3 if budget is None or budget >= 2500 else 2 if budget >= 1000 else 1


def _amount(value: float) -> str:
    return f"{value:.0f}" if value >= 10 else f"{round(value, 1):g}"


def _score(food: FoodItem, nutrients: tuple[str, ...]) -> float:
    shares = [min(percent_daily_value(food, n) or 0, 100) for n in nutrients]
    # Lose points for a portion heavy in saturated fat or sodium.
    excess = sum(max((percent_daily_value(food, n) or 0) - 20, 0) for n in ("saturated_fat", "sodium"))
    return sum(shares) / len(shares) - excess / 2


def _highlights(food: FoodItem, first: tuple[str, ...] = ()) -> list[Highlight]:
    values = {n: p for n in POSITIVE if (p := percent_daily_value(food, n)) and p >= GOOD_SOURCE}
    ordered = sorted(values, key=lambda n: (n not in first, -values[n]))[:3]
    return [
        Highlight(nutrient=n, amount=food.per_100g[n] * food.serving_grams / 100, percent_daily_value=round(values[n]))
        for n in ordered
    ]


def suitable_foods(foods: list[FoodItem], profile: HealthProfile) -> tuple[list[FoodItem], list[FoodItem]]:
    """Foods that fit the person, and those among them worth suggesting within the budget."""
    limit = budget_limit(profile)
    safe = [f for f in foods if find_conflict(f, profile) is None]
    return safe, [f for f in safe if f.category not in NOT_SUGGESTED and (f.cost_level or 3) <= limit]


def pick_foods(
    candidates: list[FoodItem], safe: list[FoodItem], profile: HealthProfile, nutrients: tuple[str, ...], most: int = 2
) -> list[Recommendation]:
    """The best sources of the nutrients, at most `most` from each category. Alternatives come from `safe`."""
    items, per_category = [], Counter()
    for food in sorted(candidates, key=lambda f: (-_score(f, nutrients), f.name)):
        best = max(nutrients, key=lambda n: percent_daily_value(food, n) or 0)
        percent = percent_daily_value(food, best) or 0
        if percent < GOOD_SOURCE or _score(food, nutrients) <= 0 or per_category[food.category] >= most:
            continue
        per_category[food.category] += 1
        nutrient = BY_ID[best]
        amount = food.per_100g[best] * food.serving_grams / 100
        swaps = find_swaps(food, safe, profile, focus=best).swaps[:2]
        items.append(Recommendation(
            food=to_summary(food, profile),
            reason=f"{food.serving_label} (about {food.serving_grams:.0f} g) has {_amount(amount)} {nutrient.unit} of "
            f"{nutrient.label[0].lower()}{nutrient.label[1:]}, {percent:.0f}% of the general daily value.",
            highlights=_highlights(food, nutrients),
            alternatives=[FoodSuggestion(id=s.food.id, name=s.food.name, matched=s.food.name) for s in swaps],
        ))
        if len(items) == PER_GROUP:
            break
    return items


def recommend(foods: list[FoodItem], profile: HealthProfile) -> RecommendationResult:
    if profile.diet is None:
        return RecommendationResult(needs_diet=True, groups=[], notes=[])
    safe, pool = suitable_foods(foods, profile)
    groups = []
    for goal in [g for g in profile.goals if g in GOALS] or ["balanced_meals"]:
        title, nutrients, tip = GOALS[goal]
        vegetables = goal == "more_vegetables"
        candidates = [f for f in pool if not vegetables or f.category in ("vegetables", "greens")]
        groups.append(RecommendationGroup(goal=goal, title=title, tip=tip, items=pick_foods(candidates, safe, profile, nutrients, 3 if vegetables else 2)))
    notes = caution_notes(profile) + [COST_NOTE]
    if "drink_more_water" in profile.goals:
        notes.append("Your water goal will be covered by water tracking in Phase 6.")
    return RecommendationResult(needs_diet=False, groups=groups, notes=notes)


def find_swaps(
    food: FoodItem, foods: list[FoodItem], profile: HealthProfile | None, *, focus: str | None = None, cheaper: bool = False
) -> SwapResult:
    chosen = [focus] if focus else [h.nutrient for h in _highlights(food, ("protein",))]
    roles = [role for role in ROLES if food.category in role]
    allowed = set().union(*roles) if roles else None
    swaps = []
    for other in foods:
        if other.id == food.id or (allowed and other.category not in allowed) or find_conflict(other, profile):
            continue
        costs_less = bool(food.cost_level and other.cost_level and other.cost_level < food.cost_level)
        if (cheaper and not costs_less) or (food.cost_level and (other.cost_level or 3) > food.cost_level):
            continue
        matches = []
        for nutrient in chosen:
            mine, theirs = reliable_amount(food, nutrient), reliable_amount(other, nutrient)
            # Unknown amounts cannot support a claim of similarity.
            if mine is None or theirs is None or mine == 0:
                break
            matches.append(SwapMatch(
                nutrient=nutrient, original=mine * food.serving_grams / 100, swap=theirs * other.serving_grams / 100
            ))
        if not matches or len(matches) != len(chosen):
            continue
        share = sum(min(m.swap / m.original, 1) for m in matches) / len(matches)
        if share < MIN_SWAP_SHARE:
            continue
        rank = share + 0.15 * costs_less + 0.1 * (other.category == food.category)
        swaps.append((rank, other.name, Swap(food=to_summary(other, profile), matches=matches, costs_less=costs_less)))
    swaps.sort(key=lambda row: (-row[0], row[1]))
    notes = [SWAP_NOTE, COST_NOTE] + (caution_notes(profile) if profile else [])
    return SwapResult(food=to_summary(food, profile), focus=chosen, swaps=[s for *_, s in swaps[:8]], notes=notes)
