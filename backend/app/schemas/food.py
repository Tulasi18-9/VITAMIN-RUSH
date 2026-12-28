from typing import Literal

from pydantic import BaseModel

from app.schemas.profile import Diet

Category = Literal[
    "grains", "dishes", "legumes", "dairy", "eggs", "meat", "fish", "greens", "vegetables", "fruit", "nuts", "fats",
    "drinks", "sweets", "packaged",
]


class NutrientInfo(BaseModel):
    id: str
    label: str
    unit: str
    daily_value: float | None
    group: str


class FoodMeta(BaseModel):
    nutrients: list[NutrientInfo]
    categories: list[Category]
    daily_value_note: str


class FoodSummary(BaseModel):
    id: int
    name: str
    aliases: list[str]
    category: Category
    diet: Diet | None
    cost_level: int | None
    serving_grams: float
    serving_label: str
    image_url: str | None
    source_name: str
    # Every nutrient id is present. null means the source has no value, which is not zero.
    per_100g: dict[str, float | None]
    # Nutrients whose source amount is probably too high for India (added in the US, or whey not drained from paneer).
    fortified: list[str]
    # Why this food does not suit the logged-in person, or null.
    conflict: str | None


class FoodDetail(FoodSummary):
    description: str
    source_url: str
    source_note: str
    allergens: list[str]
    allergen_note: str


class FoodPage(BaseModel):
    items: list[FoodSummary]
    total: int
    page: int
    page_size: int
    # Set when nothing matched exactly and similar spellings are shown.
    corrected_to: str | None = None


class FoodSuggestion(BaseModel):
    id: int
    name: str
    matched: str


class SwapMatch(BaseModel):
    nutrient: str
    original: float
    swap: float


class Swap(BaseModel):
    food: FoodSummary
    matches: list[SwapMatch]
    costs_less: bool


class SwapResult(BaseModel):
    food: FoodSummary
    focus: list[str]
    swaps: list[Swap]
    notes: list[str]


class Highlight(BaseModel):
    nutrient: str
    amount: float
    percent_daily_value: int


class Recommendation(BaseModel):
    food: FoodSummary
    reason: str
    highlights: list[Highlight]
    alternatives: list[FoodSuggestion]


class RecommendationGroup(BaseModel):
    goal: str
    title: str
    tip: str
    items: list[Recommendation]


class RecommendationResult(BaseModel):
    needs_diet: bool
    groups: list[RecommendationGroup]
    notes: list[str]
