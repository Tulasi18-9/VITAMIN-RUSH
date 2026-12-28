import difflib

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.nutrients import BY_ID, NUTRIENTS
from app.models import FoodItem, HealthProfile
from app.schemas.food import FoodDetail, FoodPage, FoodSuggestion, FoodSummary
from app.services.suitability import DIET_ORDER, find_conflict

PACKAGED = "open_food_facts"
SOURCE_NAMES = {
    "usda_survey": "USDA FoodData Central (Survey Foods)",
    "usda_sr": "USDA FoodData Central (SR Legacy)",
    PACKAGED: "Open Food Facts",
}
SOURCE_NOTES = {
    "usda_survey": "Based on a typical US recipe. Homemade versions differ, and US flour and milk often have added vitamins and iron.",
    "usda_sr": "Laboratory and reference values from the US. Local varieties can differ.",
    PACKAGED: "Entered by volunteers from the pack, under the Open Database License. Check it against your pack.",
}


def curated_foods(db: Session) -> list[FoodItem]:
    return list(db.scalars(select(FoodItem).where(FoodItem.source != PACKAGED).order_by(FoodItem.name)))


def to_summary(food: FoodItem, profile: HealthProfile | None = None) -> FoodSummary:
    return FoodSummary(**_fields(food, profile))


def _fields(food: FoodItem, profile: HealthProfile | None) -> dict:
    amounts = food.per_100g
    names = ("id", "name", "aliases", "category", "diet", "cost_level", "serving_grams", "serving_label", "image_url", "fortified")
    return {name: getattr(food, name) for name in names} | {
        "source_name": SOURCE_NAMES[food.source],
        "per_100g": {n.id: amounts.get(n.id) for n in NUTRIENTS},
        "conflict": find_conflict(food, profile),
    }


def to_detail(food: FoodItem, profile: HealthProfile | None) -> FoodDetail:
    packaged = food.source == PACKAGED
    url = "https://world.openfoodfacts.org/product/" if packaged else "https://fdc.nal.usda.gov/food-details/"
    return FoodDetail(
        **_fields(food, profile),
        description=food.description,
        source_url=f"{url}{food.source_id}{'' if packaged else '/nutrients'}",
        source_note=SOURCE_NOTES[food.source],
        allergens=food.allergens,
        allergen_note="This list may be incomplete. Trust the pack." if packaged
        else "Our own list, based on what this food usually contains. Recipes vary.",
    )


def _score(food: FoodItem, query: str) -> tuple[int, str] | None:
    """Lower is better. Every typed word must start a word in one of the food's names."""
    best = None
    for rank, name in enumerate([food.name, *food.aliases]):
        lowered = name.lower()
        words = lowered.replace("(", " ").replace(",", " ").replace("-", " ").split()
        if not all(any(word.startswith(part) for word in words) for part in query.split()):
            continue
        score = (0 if lowered == query else 1 if lowered.startswith(query) else 2) * 2 + (rank > 0)
        if best is None or score < best[0]:
            best = (score, name)
    return best


def _search(foods: list[FoodItem], query: str) -> list[tuple[FoodItem, str]]:
    found = [(score, food) for food in foods if (score := _score(food, query))]
    found.sort(key=lambda pair: (pair[0][0], pair[1].name))
    return [(food, score[1]) for score, food in found]


def _correct(foods: list[FoodItem], query: str) -> str | None:
    names = {name.lower() for food in foods for name in [food.name, *food.aliases]}
    words = names | {word.strip("(),") for name in names for word in name.split()}
    return next(iter(difflib.get_close_matches(query, sorted(words), n=1, cutoff=0.72)), None)


def list_foods(
    db: Session, profile: HealthProfile | None, *, q: str, category: str | None, diet: str | None,
    nutrient: str | None, suits_me: bool, page: int, page_size: int,
) -> FoodPage:
    if category == "packaged":
        foods = list(db.scalars(select(FoodItem).where(FoodItem.source == PACKAGED).order_by(FoodItem.name).limit(500)))
    else:
        foods = curated_foods(db)
    query, corrected = " ".join(q.lower().split()), None
    if query:
        found = _search(foods, query)
        if not found and (corrected := _correct(foods, query)):
            found = _search(foods, corrected)
        foods = [food for food, _ in found]
    if category:
        foods = [f for f in foods if f.category == category]
    if diet:
        foods = [f for f in foods if f.diet and DIET_ORDER.index(f.diet) <= DIET_ORDER.index(diet)]
    if suits_me:
        foods = [f for f in foods if find_conflict(f, profile) is None]
    if nutrient:
        foods = [f for f in foods if f.per_100g.get(nutrient)]
        # Values that are probably too high go last, so they never top the list.
        foods.sort(key=lambda f: (nutrient in f.fortified, -f.per_100g[nutrient]))
    start = (page - 1) * page_size
    return FoodPage(
        items=[to_summary(f, profile) for f in foods[start : start + page_size]],
        total=len(foods), page=page, page_size=page_size, corrected_to=corrected,
    )


def suggest_foods(db: Session, q: str) -> list[FoodSuggestion]:
    query = " ".join(q.lower().split())
    found = _search(curated_foods(db), query)[:8] if query else []
    return [FoodSuggestion(id=food.id, name=food.name, matched=name) for food, name in found]


def reliable_amount(food: FoodItem, nutrient: str) -> float | None:
    """Amount per 100 g that suggestions may use. Values that are probably too high count as unknown."""
    return None if nutrient in food.fortified else food.per_100g.get(nutrient)


def percent_daily_value(food: FoodItem, nutrient: str) -> float | None:
    """Share of the general daily value in one typical portion, or None when unknown."""
    amount, daily = reliable_amount(food, nutrient), BY_ID[nutrient].daily_value
    return None if amount is None or not daily else amount * food.serving_grams / daily
