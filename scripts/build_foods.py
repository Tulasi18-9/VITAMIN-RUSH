"""Rebuilds data/foods.json from USDA FoodData Central. Only needed when food_selection.psv changes.

1. Download and unzip into one folder (public domain, about 280 MB unzipped):
   https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_survey_food_json_2024-10-31.zip
   https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_sr_legacy_food_json_2018-04.zip
2. node scripts/run-python.mjs ../scripts/build_foods.py <that folder>
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.nutrients import NUTRIENTS  # noqa: E402

SOURCES = {
    "usda_survey": "surveyDownload.json",
    "usda_sr": "FoodData_Central_sr_legacy_food_json_2018-04.json",
}
CONFLICTS = {
    "gluten": "gluten_free", "lactose": "lactose_free", "onion_garlic": "no_onion_garlic", "jain": "jain",
    "beef": "no_beef", "pork": "no_pork", "meat": "check_halal",
}

GRAIN = ["iron", "folate", "vitamin_b1", "vitamin_b2", "vitamin_b3"]
FORTIFIED = {
    "grain": GRAIN, "calcium": ["calcium"], "milk": ["vitamin_a", "vitamin_d"],
    "whey": ["energy", "carbs", "sugars", "vitamin_b1", "vitamin_b2", "vitamin_b3", "vitamin_b6", "vitamin_b12", "magnesium", "potassium"],
    "soymilk": ["calcium", "vitamin_a", "vitamin_d", "vitamin_b12", "vitamin_b2"],
}


def split(text: str) -> list[str]:
    return [part.strip() for part in text.split(",") if part.strip()]


def main(folder: Path) -> None:
    usda = {}
    for source, filename in SOURCES.items():
        data = json.loads((folder / filename).read_text(encoding="utf8"))
        usda |= {food["fdcId"]: (source, food) for food in next(iter(data.values()))}

    foods = []
    for line in (ROOT / "data/food_selection.psv").read_text(encoding="utf8").splitlines():
        if not line or line.startswith("#"):
            continue
        fdc_id, name, aliases, category, diet, allergens, flags, cost, grams, portion, fortified = line.split("|")
        source, food = usda[int(fdc_id)]
        amounts = {row["nutrient"]["number"]: row.get("amount") for row in food["foodNutrients"]}
        foods.append({
            "source": source,
            "source_id": fdc_id,
            "name": name,
            "description": food["description"],
            "aliases": split(aliases),
            "category": category,
            "diet": diet,
            "allergens": split(allergens),
            "conflicts": [CONFLICTS[flag] for flag in split(flags)],
            "fortified": [nutrient for tag in split(fortified) for nutrient in FORTIFIED[tag]],
            "ingredients": [
                item.get("foodDescription") or item["ingredientDescription"] for item in food.get("inputFoods", [])
            ],
            "cost_level": int(cost),
            "serving_grams": int(grams),
            "serving_label": portion,
            # A nutrient USDA does not list stays out of the file. It must never become zero.
            "nutrients": {n.id: amounts[n.usda] for n in NUTRIENTS if amounts.get(n.usda) is not None},
        })
    rows = ",\n".join(json.dumps(food, ensure_ascii=False) for food in foods)
    (ROOT / "data/foods.json").write_text(f"[\n{rows}\n]\n", encoding="utf8", newline="\n")
    print(f"Wrote {len(foods)} foods")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
