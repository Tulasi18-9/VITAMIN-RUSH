"""Which food ideas go with which lab results.

Only results outside the range printed on the report lead to ideas. The tips are general advice, and each focus links to a
public health page. They never name a medicine or a supplement dose.
"""

from typing import NamedTuple


class Focus(NamedTuple):
    id: str
    title: str
    nutrient: str  # suggested foods are ranked by this
    side: str  # the side of the printed range that starts it: "below" or "above"
    tests: tuple[str, ...]
    tips: tuple[str, ...]
    source: tuple[str, str]  # name and address

    @property
    def aim(self) -> str:
        return self.title.replace("Foods with ", "more ").removeprefix("Eating for ")


_NHS = "https://www.nhs.uk/conditions/vitamins-and-minerals/"
FOCUSES = (
    Focus("iron", "Foods with iron", "iron", "below", ("haemoglobin", "ferritin", "iron"), (
        "Add lemon, guava or tomato to the meal. Vitamin C helps the body take in iron from plants.",
        "Have tea and coffee between meals, because they make iron harder to absorb.",
        "Low haemoglobin or iron can have causes other than food. A doctor can check which one it is.",
    ), ("NHS: Iron deficiency anaemia", "https://www.nhs.uk/conditions/iron-deficiency-anaemia/")),
    Focus("vitamin_b12", "Foods with vitamin B12", "vitamin_b12", "below", ("vitamin_b12",), (
        "Vitamin B12 is found naturally in milk, curd, eggs, fish and meat, and hardly at all in plants.",
        "If you eat no animal foods, or few, ask your doctor how to get enough.",
    ), ("NHS: B vitamins", f"{_NHS}vitamin-b/")),
    Focus("folate", "Foods with folate", "folate", "below", ("folate",), (
        "Dals, beans and leafy greens are good everyday choices.",
        "Steam greens or cook them for a short time, because long boiling washes folate out.",
    ), ("NHS: B vitamins", f"{_NHS}vitamin-b/")),
    Focus("vitamin_d", "Foods with vitamin D", "vitamin_d", "below", ("vitamin_d",), (
        "Few foods contain much vitamin D, and most of it comes from sunlight on skin. Food alone is often not enough.",
        "Oily fish and eggs are the main natural food sources. Some milk and oil has it added, so look for it on the pack.",
        "Ask your doctor what you need.",
    ), ("NHS: Vitamin D", f"{_NHS}vitamin-d/")),
    Focus("magnesium", "Foods with magnesium", "magnesium", "below", ("magnesium",), (
        "Nuts, seeds, whole grains and leafy greens all add up over a day.",
    ), ("NHS: Other vitamins and minerals", f"{_NHS}others/")),
    Focus("zinc", "Foods with zinc", "zinc", "below", ("zinc",), (
        "Dals, seeds, nuts and dairy all add up over a day.",
    ), ("NHS: Other vitamins and minerals", f"{_NHS}others/")),
    Focus("blood_sugar", "Eating for steadier blood sugar", "fibre", "above", ("hba1c", "fasting_glucose"), (
        "Choose whole grains, dals and vegetables more often than white rice, maida and sweets. Fibre slows digestion.",
        "Drink water or plain buttermilk instead of soft drinks, juice and sweet tea.",
        "Portions of rice and roti matter too, so fill about half the plate with vegetables.",
    ), ("CDC: Fiber and diabetes", "https://www.cdc.gov/diabetes/healthy-eating/fiber-helps-diabetes.html")),
    Focus("blood_fats", "Eating for healthier blood fats", "fibre", "above", ("total_cholesterol", "ldl", "triglycerides"), (
        "Have less ghee, butter, cream, coconut oil and fried food. They are high in saturated fat.",
        "Dals, beans, oats and vegetables contain soluble fibre, which helps keep cholesterol from being absorbed.",
        "Less alcohol, sugar and sweets can help with triglycerides.",
    ), ("MedlinePlus: How to lower cholesterol with diet", "https://medlineplus.gov/howtolowercholesterolwithdiet.html")),
)

# A result above its range that makes more of a nutrient a bad idea until a doctor has looked.
HOLDS = {
    "iron": ("iron", "ferritin", "transferrin_saturation", "haemoglobin", "haematocrit"),
    "vitamin_d": ("calcium",),
}
# These can mean that the kidneys need care. Dals, greens, nuts and fruit are rich in both, so no food is suggested at all.
STOPS = ("potassium", "phosphorus")

# While blood sugar is high, a food with more than a little carbohydrate must have at least 1 g of fibre for every 10 g.
SMALL_CARBS, CARBS_PER_FIBRE = 15, 10
# Never suggested after a report, whatever their nutrients: deep fried, sweetened, or made mostly from white rice, semolina or white flour.
SKIPPED = {"Vada", "Pakora", "Samosa", "Puri", "Tea with milk", "Idli", "Dosa, plain", "Masala dosa", "Upma", "Naan"}
# While blood fats are high, a portion may have at most this much saturated fat: 10% of the general daily value.
MAX_SATURATED_FAT = 2
# A whole week needs everyday foods too, so meal plans allow a little more. This keeps roti made with some oil.
MAX_SATURATED_FAT_IN_PLAN = 3
