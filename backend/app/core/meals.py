"""Hand-written meal patterns and shopping names for the planner. Every food is named exactly as in data/food_selection.psv.

A pattern is a list of parts, and each part lists foods that can fill it. The first part is required, the rest are used when possible.
"""

SLOTS = ("breakfast", "lunch", "snack", "dinner")

_MILK = ("Milk, whole", "Soy milk, unsweetened")
_CURD = ("Curd, plain", "Buttermilk")
_FRUIT = (
    "Banana", "Apple", "Orange", "Guava", "Papaya", "Mango", "Watermelon", "Pineapple", "Pomegranate", "Grapes", "Sapota",
    "Custard apple", "Lychee", "Kiwi", "Strawberries",
)
_NUTS = ("Peanuts", "Almonds", "Cashews", "Walnuts", "Pistachios", "Pumpkin seeds", "Sunflower seeds")
_EVERYDAY_GRAINS = ("White rice, cooked", "Roti (chapati)", "Brown rice, cooked")
# Listed twice so rice and roti are drawn more often than the others.
_GRAINS = (*_EVERYDAY_GRAINS, *_EVERYDAY_GRAINS, "Millet, cooked", "Amaranth grain, cooked", "Quinoa, cooked")
_MAINS = (
    "Dal", "Sambar", "Lentil curry", "Masoor dal, boiled", "Toor dal, boiled", "Moong, boiled", "Chickpeas, boiled", "Rajma, boiled",
    "Lobia, boiled", "Moth beans, boiled", "Soybeans, cooked", "Tofu, firm", "Paneer", "Palak paneer", "Egg, boiled",
    "Chicken curry", "Fish curry", "Chicken breast, roasted", "Mackerel, cooked", "Carp, cooked", "Prawns, boiled",
)
_VEGETABLES = (
    "Spinach, cooked", "Amaranth leaves, cooked", "Drumstick leaves, cooked", "Mustard greens, cooked", "Cauliflower, cooked",
    "Cabbage, cooked", "Beetroot, boiled", "Okra, cooked", "Brinjal, cooked", "Bitter gourd, cooked", "Bottle gourd, cooked",
    "Ridge gourd, cooked", "Drumstick pods, cooked", "Pumpkin, cooked", "Green peas, cooked", "French beans, cooked",
    "Mushrooms, cooked", "Broccoli, cooked", "White radish, cooked",
)
_SIDES = ("Curd, plain", "Buttermilk", "Cucumber, raw", "Tomato, raw", "Carrot, raw", "Green capsicum, raw")
_BIG_MEALS = (
    (_GRAINS, _MAINS, _VEGETABLES, _SIDES),
    (("Vegetable biryani", "Chicken biryani"), _CURD, ("Cucumber, raw", "Tomato, raw", "Carrot, raw")),
)
PATTERNS = {
    "breakfast": (
        (("Idli", "Dosa, plain"), ("Sambar", "Toor dal, boiled", "Moong, boiled"), _FRUIT),
        (("Upma",), _CURD, _FRUIT),
        (("Masala dosa",), _CURD),
        (("Paratha",), _CURD, ("Tomato, raw", "Cucumber, raw")),
        (("Oats, cooked in water",), _MILK, _FRUIT),
        (("Broken wheat, cooked",), _MILK, _NUTS),
        (("Whole wheat bread",), ("Egg omelette", "Egg, boiled", "Peanut butter", "Paneer", "Tofu, firm"), _FRUIT),
        (("Millet, cooked", "Amaranth grain, cooked", "Quinoa, cooked"), _MILK, _FRUIT),
        (("Moong sprouts, cooked",), ("Sweet potato, boiled", "Potato, boiled"), _FRUIT),
    ),
    "lunch": _BIG_MEALS,
    "snack": (
        (_FRUIT, _NUTS),
        (("Sweet corn, cooked", "Moong sprouts, cooked", "Sweet potato, boiled"), ("Buttermilk", "Coconut water")),
        (("Egg, boiled",), _FRUIT),
        (("Dates", "Raisins"), _NUTS),
        (("Popcorn, plain",), _FRUIT),
    ),
    "dinner": _BIG_MEALS,
}
# Foods people are happy to eat most days. Repeating these costs less.
STAPLES = {*_EVERYDAY_GRAINS, *_SIDES, *_MILK}

PRODUCE, GRAINS, PULSES, DAIRY, PROTEIN, NUTS, OTHER = (
    "Vegetables and fruit", "Rice, flour and grains", "Dals and beans", "Milk and dairy", "Eggs, meat and fish", "Nuts and seeds", "Other",
)
SECTIONS = (PRODUCE, GRAINS, PULSES, DAIRY, PROTEIN, NUTS, OTHER)
# What to buy for foods whose cooked name is not what you shop for. Dishes list their usual main ingredients.
SHOPPING = {
    "White rice, cooked": [(GRAINS, "White rice")], "Brown rice, cooked": [(GRAINS, "Brown rice")],
    "Roti (chapati)": [(GRAINS, "Wheat flour (atta)")], "Paratha": [(GRAINS, "Wheat flour (atta)"), (DAIRY, "Ghee")],
    "Millet, cooked": [(GRAINS, "Millet")], "Amaranth grain, cooked": [(GRAINS, "Amaranth grain")], "Quinoa, cooked": [(GRAINS, "Quinoa")],
    "Oats, cooked in water": [(GRAINS, "Oats")], "Broken wheat, cooked": [(GRAINS, "Broken wheat (dalia)")],
    "Whole wheat bread": [(GRAINS, "Whole wheat bread")], "Popcorn, plain": [(GRAINS, "Popcorn kernels")],
    "Idli": [(GRAINS, "Idli and dosa batter")], "Dosa, plain": [(GRAINS, "Idli and dosa batter")],
    "Masala dosa": [(GRAINS, "Idli and dosa batter"), (PRODUCE, "Potatoes"), (PRODUCE, "Onions")],
    "Upma": [(GRAINS, "Semolina (suji)"), (PRODUCE, "Onions"), (PRODUCE, "Green peas")],
    "Vegetable biryani": [(GRAINS, "Basmati rice"), (PRODUCE, "Mixed vegetables"), (PRODUCE, "Onions"), (DAIRY, "Curd")],
    "Chicken biryani": [(GRAINS, "Basmati rice"), (PROTEIN, "Chicken"), (PRODUCE, "Onions"), (DAIRY, "Curd")],
    "Dal": [(PULSES, "Toor dal"), (PRODUCE, "Onions"), (PRODUCE, "Tomatoes")],
    "Sambar": [(PULSES, "Toor dal"), (PRODUCE, "Mixed vegetables"), (PRODUCE, "Onions"), (OTHER, "Tamarind")],
    "Lentil curry": [(PULSES, "Masoor dal"), (PRODUCE, "Onions"), (PRODUCE, "Tomatoes")],
    "Masoor dal, boiled": [(PULSES, "Masoor dal")], "Toor dal, boiled": [(PULSES, "Toor dal")], "Moong, boiled": [(PULSES, "Moong")],
    "Moong sprouts, cooked": [(PULSES, "Moong")], "Chickpeas, boiled": [(PULSES, "Chickpeas (chana)")], "Rajma, boiled": [(PULSES, "Rajma")],
    "Lobia, boiled": [(PULSES, "Lobia")], "Moth beans, boiled": [(PULSES, "Moth beans")], "Soybeans, cooked": [(PULSES, "Soybeans")],
    "Tofu, firm": [(PULSES, "Tofu")], "Palak paneer": [(DAIRY, "Paneer"), (PRODUCE, "Spinach"), (PRODUCE, "Onions"), (PRODUCE, "Tomatoes")],
    "Milk, whole": [(DAIRY, "Milk")], "Curd, plain": [(DAIRY, "Curd")], "Buttermilk": [(DAIRY, "Buttermilk")],
    "Soy milk, unsweetened": [(OTHER, "Unsweetened soy milk")], "Coconut water": [(OTHER, "Coconut water")],
    "Egg, boiled": [(PROTEIN, "Eggs")], "Egg omelette": [(PROTEIN, "Eggs")],
    "Chicken curry": [(PROTEIN, "Chicken"), (PRODUCE, "Onions"), (PRODUCE, "Tomatoes")],
    "Fish curry": [(PROTEIN, "Fish"), (PRODUCE, "Onions"), (PRODUCE, "Tomatoes")],
    "Chicken breast, roasted": [(PROTEIN, "Chicken breast")], "Mackerel, cooked": [(PROTEIN, "Mackerel")],
    "Carp, cooked": [(PROTEIN, "Carp (rohu or katla)")], "Prawns, boiled": [(PROTEIN, "Prawns")],
    "Potato, boiled": [(PRODUCE, "Potatoes")], "Tomato, raw": [(PRODUCE, "Tomatoes")], "Onion, raw": [(PRODUCE, "Onions")],
    "Green peas, cooked": [(PRODUCE, "Green peas")], "Peanut butter": [(NUTS, "Peanut butter")],
}
# Shopped for as eaten, so the weight on the plan is the weight to buy.
BOUGHT_AS_EATEN = {
    "Whole wheat bread", "Tofu, firm", "Milk, whole", "Curd, plain", "Buttermilk", "Soy milk, unsweetened", "Coconut water", "Paneer",
    "Peanut butter", "Tomato, raw",
}
CATEGORY_SECTIONS = {
    "grains": GRAINS, "legumes": PULSES, "dairy": DAIRY, "eggs": PROTEIN, "meat": PROTEIN, "fish": PROTEIN, "greens": PRODUCE,
    "vegetables": PRODUCE, "fruit": PRODUCE, "nuts": NUTS,
}
