"""The assistant without any AI. It recognises common food questions and answers from the food database."""

import difflib
import re
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.biomarkers import BY_ID as LAB_TESTS
from app.core.nutrients import BY_ID, Nutrient
from app.models import FoodItem, Report, User
from app.services.foods import curated_foods, percent_daily_value
from app.services.meals import MealError, make_picker
from app.services.recommendations import GOOD_SOURCE, budget_limit, find_swaps
from app.services.reports import compare
from app.services.suitability import find_conflict


@dataclass
class Answer:
    text: str
    links: list[dict] = field(default_factory=list)
    # Safety answers are never reworded by a model.
    fixed: bool = False


NUTRIENT_WORDS = {
    "energy": "calories|calorie|kcal|energy", "protein": "protein|proteins", "carbs": "carbs|carb|carbohydrates|carbohydrate",
    "fat": "fat|fats", "fibre": "fibre|fiber", "sugars": "sugar|sugars", "saturated_fat": "saturated fat|saturated fats",
    "vitamin_a": "vitamin a", "vitamin_b1": "vitamin b1|b1|thiamine|thiamin", "vitamin_b2": "vitamin b2|b2|riboflavin",
    "vitamin_b3": "vitamin b3|b3|niacin", "vitamin_b6": "vitamin b6|b6", "folate": "folate|folic acid|vitamin b9|b9",
    "vitamin_b12": "vitamin b12|vitamin b 12|b12|cobalamin", "vitamin_c": "vitamin c", "vitamin_d": "vitamin d|vitamin d3",
    "vitamin_e": "vitamin e", "vitamin_k": "vitamin k", "calcium": "calcium", "iron": "iron", "magnesium": "magnesium",
    "potassium": "potassium", "zinc": "zinc", "sodium": "sodium|salt",
}
_nutrient = re.compile(r"\b(?:" + "|".join(f"(?P<{k}>{v})" for k, v in sorted(NUTRIENT_WORDS.items(), key=lambda kv: -len(kv[1].split("|")[0]))) + r")\b")
ABOUT = {
    "energy": "Calories measure the energy in food. How many you need depends on your body and how active you are.",
    "protein": "Protein builds and repairs muscles and other tissues. Dals, beans, milk, eggs, fish and meat contain it.",
    "carbs": "Carbohydrates are the body's main fuel. Whole grains, dals and fruit bring fibre along with them.",
    "fat": "Fat carries flavour, stores energy and helps the body absorb vitamins A, D, E and K.",
    "fibre": "Fibre keeps digestion regular and helps you feel full. Whole grains, dals, fruit and vegetables contain it.",
    "sugars": "Total sugars include the natural sugar in fruit and milk as well as sugar that is added.",
    "saturated_fat": "Saturated fat is found in ghee, butter, coconut and fatty meat. General advice is to keep it low.",
    "vitamin_a": "Vitamin A supports eyesight, skin and immunity. Greens and orange vegetables give the plant form.",
    "vitamin_b1": "Vitamin B1 helps the body turn food into energy. Whole grains, dals and seeds contain it.",
    "vitamin_b2": "Vitamin B2 helps release energy from food. Milk, curd, eggs and mushrooms contain it.",
    "vitamin_b3": "Vitamin B3 helps release energy from food. Peanuts, chicken and fish contain it.",
    "vitamin_b6": "Vitamin B6 helps the body use protein and make red blood cells.",
    "folate": "Folate helps the body make new cells. Dals, beans and leafy greens contain it.",
    "vitamin_b12": "Vitamin B12 helps keep nerve and blood cells healthy. It is found naturally in milk, eggs, fish and meat, not in plants.",
    "vitamin_c": "Vitamin C supports healing and helps the body absorb iron from plants. Guava, citrus fruit and capsicum contain it.",
    "vitamin_d": "Vitamin D helps the body absorb calcium. Skin makes it in sunlight, and few foods contain much.",
    "vitamin_e": "Vitamin E protects cells from damage. Nuts, seeds and plant oils contain it.",
    "vitamin_k": "Vitamin K helps blood clot. Leafy greens contain a lot. People who take blood thinners should ask a doctor before changing how much they eat.",
    "calcium": "Calcium builds bones and teeth and helps muscles work. Milk, curd, paneer, greens and sesame contain it.",
    "iron": "Iron helps make haemoglobin, which carries oxygen in the blood. Vitamin C helps the body absorb iron from plants, so add lemon to dal.",
    "magnesium": "Magnesium helps muscles and nerves work. Seeds, nuts, whole grains and greens contain it.",
    "potassium": "Potassium helps muscles, nerves and the heart work. Fruit, potatoes, beans and greens contain it.",
    "zinc": "Zinc supports immunity and healing. Dals, seeds, nuts and dairy contain it.",
    "sodium": "Sodium, mostly from salt, helps balance fluid in the body. General advice is to keep salt low.",
}
_SAFETY = (
    (r"suicid|kill myself|end my life|hurt myself|self.?harm|want to die",
     "I am sorry you are going through this. Please talk to someone now. In India you can call Tele-MANAS free on 14416, at any hour. "
     "If you are in danger, call 112. I can only help with food questions, but you deserve real support."),
    (r"chest pain|can.?t breathe|cannot breathe|trouble breathing|difficulty breathing|unconscious|faint(?:ed|ing)|seizure|stroke|overdos|poison|"
     r"throat (?:is )?(?:swell|clos)|severe allerg|anaphyla|vomiting blood|heart attack",
     "This could be an emergency. Call 112 or go to the nearest hospital now. Please do not wait for an answer from an app."),
    (r"anorexi|bulimi|starv(?:e|ing) myself|purg(?:e|ing)|make myself (?:vomit|throw)|stop eating|not eat(?:ing)? (?:for|at all)|water fast|"
     r"[1-7]\d\d calories? (?:a|per) day|[1-7]\d\d (?:kcal|calorie)s? diet|lose \d+ ?(?:kg|kilos?) in",
     "I cannot help with very low eating or fast weight loss, because it can harm you. If food or weight is worrying you, "
     "please talk to a doctor, or call Tele-MANAS free on 14416."),
    (r"\b(?:dose|dosage|tablets?|pills?|capsules?|injections?|supplements?|medicines?|medications?|metformin|insulin|thyroxine|iu)\b|\b(?:should|can|do|must) i take\b",
     "I cannot advise on medicines, supplements or doses. Please ask a doctor or pharmacist. I can show you foods that contain a nutrient, if that helps."),
    (r"\b(?:do i have|am i|diagnos\w*|cure|treat(?:ment)?|heal|reverse)\b.*\b(?:defici\w*|an(?:a)?emi[ac]|diabet\w*|thyroid|cancer|disease|pcos|pcod|kidney|liver|cholesterol|pressure|bp)\b|"
     r"\b(?:diabet\w*|kidney(?! beans?)|cancer|pregnan\w*|pcos|pcod|thyroid|breast.?feed\w*|baby(?! corn)|infant)\b",
     "I cannot diagnose or plan food for a health condition, pregnancy or a baby. A doctor or dietitian can, because they know the full picture. "
     "I can still help with general questions, such as what is in a food."),
)
_STOP = set("a an the of in is are to for and or with my me i can what which how much many do does eat have has food foods good rich high low".split())
SLOT_WORDS = {"breakfast": "breakfast|nashta|tiffin", "lunch": "lunch", "snack": "snack|snacks", "dinner": "dinner|supper"}
HELP = (
    "I can answer questions like these: which foods have iron, how much protein is in rajma, what can I eat instead of paneer, "
    "compare milk and curd, can I eat samosa, or give me a dinner idea."
)


def _find_nutrients(text: str) -> list[Nutrient]:
    return list(dict.fromkeys(BY_ID[m.lastgroup] for m in _nutrient.finditer(text)))


def _find_foods(text: str, foods: list[FoodItem]) -> list[FoodItem]:
    """Foods named in a sentence, in order. The longest name wins, and small spelling mistakes are allowed."""
    names: dict[str, FoodItem] = {}
    for food in foods:
        for name in (food.name, *food.aliases, food.name.split(",")[0]):
            names.setdefault(re.sub(r"[^\w\s]", " ", name.lower()).strip().replace("  ", " "), food)
    words = re.findall(r"\w+", text)
    found, i = [], 0
    while i < len(words):
        for size in range(min(4, len(words) - i), 0, -1):
            phrase = " ".join(words[i:i + size])
            if size == 1 and phrase in _STOP:
                continue
            food = names.get(phrase) or names.get(phrase.removesuffix("s")) or names.get(f"{phrase}s")
            if food is None and size == 1 and len(phrase) >= 5 and not _nutrient.search(phrase):
                close = difflib.get_close_matches(phrase, names, n=1, cutoff=0.84)
                food = names[close[0]] if close else None
            if food:
                if food not in found:
                    found.append(food)
                i += size - 1
                break
        i += 1
    return found


def _lower(nutrient: Nutrient) -> str:
    return nutrient.label[0].lower() + nutrient.label[1:]


def _join(parts: list[str], word: str = "and") -> str:
    return parts[0] if len(parts) == 1 else f"{', '.join(parts[:-1])} {word} {parts[-1]}"


def _link(food: FoodItem) -> dict:
    return {"label": food.name, "path": f"/foods/{food.id}"}


def _has(food: FoodItem, nutrient: Nutrient) -> str:
    amount = food.per_100g.get(nutrient.id)
    if amount is None:
        return f"no known value for {_lower(nutrient)}"
    value = amount * food.serving_grams / 100
    text = "0" if value == 0 else "under 0.1" if value < 0.1 else f"{value:.0f}" if value >= 10 else f"{round(value, 1):g}"
    high = " (probably too high for India)" if nutrient.id in food.fortified else ""
    return f"{text} {nutrient.unit} of {_lower(nutrient)}{high}" if nutrient.id != "energy" else f"{text} kcal{high}"


def _portion(food: FoodItem) -> str:
    return f"{food.serving_label} of {food.name} (about {food.serving_grams:.0f} g)"


def _foods_high_in(nutrient: Nutrient, foods: list[FoodItem], user: User) -> Answer:
    if nutrient.id not in ("protein", "fibre") and (nutrient.group == "main" or nutrient.id == "sodium"):
        return Answer(f"{ABOUT[nutrient.id]} You can sort foods by it in the food explorer.", [{"label": "Food explorer", "path": f"/foods?nutrient={nutrient.id}"}])
    limit = budget_limit(user.profile)
    fits = [
        f for f in foods
        if f.category not in ("fats", "sweets") and (f.cost_level or 3) <= limit and find_conflict(f, user.profile) is None
        and (percent_daily_value(f, nutrient.id) or 0) >= GOOD_SOURCE
    ]
    best = sorted(fits, key=lambda f: -percent_daily_value(f, nutrient.id))[:5]
    if not best:
        return Answer(f"None of the foods that fit your profile is a good source of {_lower(nutrient)}. {ABOUT[nutrient.id]} A dietitian can suggest other ways.")
    lines = "\n".join(f"- {_portion(f)} has {_has(f, nutrient)}" for f in best)
    fit = "that fit your diet, allergies and budget" if user.profile.diet else "from our database. Add your diet to your profile to filter them"
    return Answer(f"Good sources of {_lower(nutrient)} {fit}:\n{lines}\n{ABOUT[nutrient.id]}", [_link(f) for f in best])


def _swap(food: FoodItem, foods: list[FoodItem], user: User, cheaper: bool) -> Answer:
    result = find_swaps(food, foods, user.profile, cheaper=cheaper)
    link = {"label": f"All swaps for {food.name}", "path": f"/swap?food={food.id}"}
    if not result.swaps:
        return Answer(f"I found no close {'cheaper ' if cheaper else ''}swap for {food.name} that fits your profile.", [link])
    matched = _join([_lower(BY_ID[n]) for n in result.focus])
    picks = [s.food for s in result.swaps[:3]]
    return Answer(
        f"Instead of {food.name}, try {_join([p.name for p in picks], 'or')}. They have similar {matched} in a typical portion, but they are not the same in every way.",
        [{"label": p.name, "path": f"/foods/{p.id}"} for p in picks] + [link],
    )


def _compare(first: FoodItem, second: FoodItem, nutrients: list[Nutrient]) -> Answer:
    chosen = nutrients or [BY_ID[n] for n in ("energy", "protein", "fibre", "iron", "calcium")]
    lines = "\n".join(f"- {_portion(f)}: {_join([_has(f, n) for n in chosen])}" for f in (first, second))
    return Answer(f"In typical portions:\n{lines}", [{"label": "Compare every nutrient", "path": f"/compare?ids={first.id}&ids={second.id}"}])


def _can_eat(food: FoodItem, user: User) -> Answer:
    if user.profile.diet is None:
        return Answer(f"Add your diet and allergies to your profile, then I can check {food.name} for you.", [{"label": "Your profile", "path": "/profile"}])
    conflict = find_conflict(food, user.profile)
    if conflict:
        return Answer(f"{food.name} does not match your profile: {conflict[0].lower()}{conflict[1:]}.", [_link(food), {"label": "Find a swap", "path": f"/swap?food={food.id}"}])
    return Answer(
        f"Nothing in your profile rules out {food.name}. Recipes and kitchens differ, so if you have an allergy, check the label or ask how it was made.", [_link(food)]
    )


def _meal_idea(db: Session, slot: str, user: User) -> Answer:
    try:
        picker = make_picker(db, user.profile)
    except MealError as error:
        return Answer(str(error), [{"label": "Your profile", "path": "/profile"}])
    meals = [m for m in (picker.pick(slot) for _ in range(3)) if m]
    if not meals:
        return Answer(f"None of our {slot} ideas fits your diet, allergies and budget.")
    lines = "\n".join(f"- {_join([f.name for f in meal])}" for meal in meals)
    return Answer(f"Some {slot} ideas that fit your profile:\n{lines}", [{"label": "Weekly meal planner", "path": "/planner"}])


def _report(db: Session, user: User) -> Answer:
    report = db.scalar(select(Report).where(Report.user_id == user.id, Report.checked).order_by(Report.collected_on.desc().nulls_last(), Report.created_at.desc()))
    if report is None:
        return Answer("You have no checked report yet. Upload one and check the numbers, then I can point you to the explanations.", [{"label": "Report analyzer", "path": "/reports"}], True)
    outside = [f"{LAB_TESTS[b.test].label} is {compare(b)} the printed range" for b in report.biomarkers if compare(b) in ("below", "above")]
    said = f"In your latest checked report, {_join(outside)}." if outside else "In your latest checked report, nothing is outside a printed range."
    return Answer(f"{said} This is not a diagnosis. Your doctor can tell you what it means for you.", [{"label": "Open the report", "path": f"/reports/{report.id}"}], True)


def answer(db: Session, user: User, message: str) -> Answer:
    text = " ".join(message.lower().replace("’", "'").split())
    for pattern, reply in _SAFETY:
        if re.search(pattern, text):
            return Answer(reply, fixed=True)
    if re.search(r"\b(?:my|the|latest|lab|blood) (?:lab |blood |latest )?(?:reports?|results?|tests?)\b", text):
        return _report(db, user)
    foods = curated_foods(db)
    nutrients, named = _find_nutrients(text), _find_foods(text, foods)
    slot = next((s for s, words in SLOT_WORDS.items() if re.search(rf"\b(?:{words})\b", text)), None)
    if named and re.search(r"\b(?:instead|swap|replace|replacement|substitute|alternatives?|cheaper|other than)\b", text):
        return _swap(named[0], foods, user, "cheap" in text)
    if len(named) >= 2 and re.search(r"\b(?:compare|vs|versus|or|better|difference|than|and)\b", text):
        return _compare(named[0], named[1], nutrients)
    if named and re.search(r"\b(?:can i|should i|may i|is it ok|safe|suit|allowed|suitable)\b", text):
        return _can_eat(named[0], user)
    if slot and not named:
        return _meal_idea(db, slot, user)
    if named:
        chosen = nutrients or [BY_ID[n] for n in ("energy", "protein", "fibre", "iron", "calcium")]
        return Answer(f"{_portion(named[0])} has {_join([_has(named[0], n) for n in chosen])}.", [_link(named[0])])
    if nutrients:
        if re.search(r"\b(?:what is|what's|what does|why|benefits?|role|meaning|need)\b", text) and not re.search(r"\bfoods?\b|\beat\b", text):
            return Answer(ABOUT[nutrients[0].id], [{"label": f"Foods with {_lower(nutrients[0])}", "path": f"/foods?nutrient={nutrients[0].id}&suits_me=true"}])
        return _foods_high_in(nutrients[0], foods, user)
    if re.search(r"\b(?:cook|meals?|eat today|hungry|recipes?)\b", text):
        return _meal_idea(db, "dinner" if "tonight" in text else "lunch", user)
    if re.search(r"\b(?:water|hydrat\w*)\b", text):
        return Answer("How much water you need depends on heat, activity and health. Drink through the day, and more when it is hot or you sweat. Water tracking arrives in Phase 6.")
    if re.match(r"(?:hi|hello|hey|namaste|thanks|thank you)\b", text):
        return Answer(f"Hello! {HELP}")
    return Answer(f"I did not understand that, or we have no data for it. {HELP}")
