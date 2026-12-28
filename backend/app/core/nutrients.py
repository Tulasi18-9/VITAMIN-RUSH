"""Every nutrient the app knows. Amounts are stored per 100 g in the unit given here.

daily_value is the US FDA Daily Value for adults, a general label reference. It is not a personal target.
https://www.fda.gov/food/nutrition-facts-label/daily-value-nutrition-and-supplement-facts-labels
"""

from typing import NamedTuple


class Nutrient(NamedTuple):
    id: str
    label: str
    unit: str
    daily_value: float | None
    group: str
    usda: str  # USDA nutrient number
    off: str  # Open Food Facts name, whose amounts are in grams (energy in kcal)


NUTRIENTS = (
    Nutrient("energy", "Calories", "kcal", None, "main", "208", "energy-kcal"),
    Nutrient("protein", "Protein", "g", 50, "main", "203", "proteins"),
    Nutrient("carbs", "Carbohydrates", "g", 275, "main", "205", "carbohydrates"),
    Nutrient("fat", "Fat", "g", 78, "main", "204", "fat"),
    Nutrient("fibre", "Fibre", "g", 28, "main", "291", "fiber"),
    Nutrient("sugars", "Total sugars", "g", None, "main", "269", "sugars"),
    Nutrient("saturated_fat", "Saturated fat", "g", 20, "main", "606", "saturated-fat"),
    Nutrient("vitamin_a", "Vitamin A", "µg", 900, "vitamin", "320", "vitamin-a"),
    Nutrient("vitamin_b1", "Vitamin B1", "mg", 1.2, "vitamin", "404", "vitamin-b1"),
    Nutrient("vitamin_b2", "Vitamin B2", "mg", 1.3, "vitamin", "405", "vitamin-b2"),
    Nutrient("vitamin_b3", "Vitamin B3", "mg", 16, "vitamin", "406", "vitamin-pp"),
    Nutrient("vitamin_b6", "Vitamin B6", "mg", 1.7, "vitamin", "415", "vitamin-b6"),
    Nutrient("folate", "Folate (B9)", "µg", 400, "vitamin", "435", "vitamin-b9"),
    Nutrient("vitamin_b12", "Vitamin B12", "µg", 2.4, "vitamin", "418", "vitamin-b12"),
    Nutrient("vitamin_c", "Vitamin C", "mg", 90, "vitamin", "401", "vitamin-c"),
    Nutrient("vitamin_d", "Vitamin D", "µg", 20, "vitamin", "328", "vitamin-d"),
    Nutrient("vitamin_e", "Vitamin E", "mg", 15, "vitamin", "323", "vitamin-e"),
    Nutrient("vitamin_k", "Vitamin K", "µg", 120, "vitamin", "430", "vitamin-k"),
    Nutrient("calcium", "Calcium", "mg", 1300, "mineral", "301", "calcium"),
    Nutrient("iron", "Iron", "mg", 18, "mineral", "303", "iron"),
    Nutrient("magnesium", "Magnesium", "mg", 420, "mineral", "304", "magnesium"),
    Nutrient("potassium", "Potassium", "mg", 4700, "mineral", "306", "potassium"),
    Nutrient("zinc", "Zinc", "mg", 11, "mineral", "309", "zinc"),
    Nutrient("sodium", "Sodium", "mg", 2300, "mineral", "307", "sodium"),
)
BY_ID = {n.id: n for n in NUTRIENTS}
# Nutrients people usually look for more of. The rest are shown but never praised.
POSITIVE = tuple(n.id for n in NUTRIENTS if n.group != "main" and n.id != "sodium") + ("protein", "fibre")
