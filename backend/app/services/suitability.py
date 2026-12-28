"""Decides whether a food suits a person. When data is missing, the answer leans towards caution."""

import re

from app.models import FoodItem, HealthProfile

DIET_ORDER = ("vegan", "vegetarian", "eggetarian", "non_vegetarian")
DIET_NAMES = {"vegan": "vegan", "vegetarian": "vegetarian", "eggetarian": "eggetarian"}
KNOWN_ALLERGENS = {
    "milk", "egg", "peanut", "tree nut", "wheat", "soy", "sesame", "mustard", "fish", "shellfish",
}
# Everyday words people may type instead of the standard allergen.
ALLERGY_WORDS = {
    "dairy": ["milk"], "lactose": ["milk"], "curd": ["milk"], "paneer": ["milk"], "cheese": ["milk"], "yogurt": ["milk"],
    "ghee": ["milk"], "butter": ["milk"], "gluten": ["wheat"], "maida": ["wheat"], "atta": ["wheat"], "suji": ["wheat"],
    "nut": ["tree nut", "peanut"], "groundnut": ["peanut"], "almond": ["tree nut"], "cashew": ["tree nut"],
    "walnut": ["tree nut"], "pistachio": ["tree nut"], "badam": ["tree nut"], "kaju": ["tree nut"],
    "soya": ["soy"], "soybean": ["soy"], "til": ["sesame"], "gingelly": ["sesame"], "seafood": ["fish", "shellfish"],
    "prawn": ["shellfish"], "shrimp": ["shellfish"], "crab": ["shellfish"], "lobster": ["shellfish"],
}
RESTRICTION_REASONS = {
    "gluten_free": "Contains or may contain gluten",
    "lactose_free": "Contains or may contain lactose",
    "no_onion_garlic": "Usually made with onion or garlic",
    "jain": "Does not suit a Jain diet",
    "no_beef": "Contains beef",
    "no_pork": "Contains pork",
}
# UK Food Standards Agency "high" limits per 100 g. Drinks use half.
LIMITS = {"low_salt": ("sodium", 600, "salt"), "low_sugar": ("sugars", 22.5, "sugar")}


def _words(text: str) -> set[str]:
    words = set()
    for word in re.findall(r"[^\W\d_]+", text.lower()):
        if word.endswith("ies") and len(word) > 4:
            word = word[:-3] + "y"
        elif word.endswith("oes"):
            word = word[:-2]
        elif word.endswith("s") and not word.endswith("ss") and len(word) > 3:
            word = word[:-1]
        words.add(word)
    return words


def allergy_targets(allergy: str) -> list[str]:
    """Standard allergens an allergy refers to. Empty means it can only be matched by name."""
    if allergy in KNOWN_ALLERGENS:
        return [allergy]
    words = _words(allergy)
    if words == {"tree", "nut"}:
        return ["tree nut"]
    return next((ALLERGY_WORDS[w] for w in words if len(words) == 1 and w in ALLERGY_WORDS), []) or [
        a for a in KNOWN_ALLERGENS if words == {a}
    ]


def name_only_allergies(profile: HealthProfile) -> list[str]:
    return [a.name for a in profile.allergies if not allergy_targets(a.name)]


def find_conflict(food: FoodItem, profile: HealthProfile | None) -> str | None:
    if profile is None:
        return None
    food_words = _words(" ".join([food.name, food.description, *food.aliases, *food.ingredients]))
    for allergy in (a.name for a in profile.allergies):
        targets = allergy_targets(allergy)
        if any(t in food.allergens for t in targets) or (not targets and _words(allergy) <= food_words):
            return f"Contains or may contain {allergy}, which you avoid"
    if food.source == "open_food_facts" and profile.allergies:
        return "Allergens on packaged products are not checked. Read the pack"
    if profile.diet:
        if food.diet is None:
            return "We do not know if this suits your diet"
        if DIET_ORDER.index(food.diet) > DIET_ORDER.index(profile.diet):
            return f"Not {DIET_NAMES[profile.diet]}, or may not be"
    for restriction in profile.restrictions:
        if restriction in food.conflicts:
            return RESTRICTION_REASONS[restriction]
        if restriction in LIMITS:
            nutrient, limit, word = LIMITS[restriction]
            amount = food.per_100g.get(nutrient)
            if amount is None:
                return f"We do not know how much {word} this has"
            if amount > (limit / 2 if food.category == "drinks" else limit):
                if nutrient in food.fortified:  # the source probably overstates it
                    return f"We do not know how much {word} this has"
                return f"High in {word}"
        elif food.source == "open_food_facts":
            return "We cannot check your food restrictions for packaged products"
    return None


def caution_notes(profile: HealthProfile) -> list[str]:
    notes = []
    if profile.allergies:
        notes.append("Allergy checks use typical recipes, and kitchens differ. Always read labels and ask how food was made.")
    if names := name_only_allergies(profile):
        notes.append(f"We could only match {', '.join(names)} by name, so check ingredients for it yourself.")
    if "halal" in profile.restrictions and profile.diet in (None, "non_vegetarian"):
        notes.append("We cannot tell whether meat is halal. Choose certified meat.")
    return notes
