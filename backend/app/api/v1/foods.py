from typing import Annotated, Literal, get_args

from fastapi import APIRouter, HTTPException, Path, Query
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession, OptionalUser
from app.core.nutrients import NUTRIENTS
from app.core.rate_limit import AttemptLimiter
from app.models import FoodItem, User
from app.schemas.food import (
    Category, FoodDetail, FoodMeta, FoodPage, FoodSuggestion, FoodSummary, NutrientInfo, RecommendationResult, SwapResult,
)
from app.schemas.profile import Diet
from app.services import foods as service
from app.services.open_food_facts import LookupUnavailableError, ProductNotFoundError, find_product
from app.services.recommendations import find_swaps, recommend

router = APIRouter(tags=["foods"])
NutrientId = Literal[tuple(n.id for n in NUTRIENTS)]
FoodId = Annotated[int, Path(ge=1, le=2_147_483_647)]
# Open Food Facts asks for no more than 100 product lookups a minute.
all_lookups = AttemptLimiter(limit=80, window_seconds=60)
user_lookups = AttemptLimiter(limit=15, window_seconds=60)


def _profile(user: User | None):
    return user.profile if user else None


def _get_food(db: DbSession, food_id: int) -> FoodItem:
    food = db.get(FoodItem, food_id)
    if food is None:
        raise HTTPException(404, "We could not find that food.")
    return food


@router.get("/foods", summary="Search and filter foods")
def list_foods(
    db: DbSession,
    user: OptionalUser,
    q: Annotated[str, Query(max_length=60)] = "",
    category: Category | None = None,
    diet: Diet | None = None,
    nutrient: Annotated[NutrientId | None, Query(description="Only foods with a known amount, highest first")] = None,
    suits_me: bool = False,
    page: Annotated[int, Query(ge=1, le=1000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=60)] = 24,
) -> FoodPage:
    if suits_me and user is None:
        raise HTTPException(401, "Please log in to continue.")
    return service.list_foods(
        db, _profile(user), q=q, category=category, diet=diet, nutrient=nutrient, suits_me=suits_me, page=page, page_size=page_size
    )


@router.get("/foods/meta", summary="Nutrient names, units and food categories")
def food_meta() -> FoodMeta:
    return FoodMeta(
        nutrients=[NutrientInfo(**{f: getattr(n, f) for f in NutrientInfo.model_fields}) for n in NUTRIENTS],
        categories=list(get_args(Category)),
        daily_value_note="Percentages use US FDA Daily Values for adults. They are a general guide, not your personal needs.",
    )


@router.get("/foods/suggestions", summary="Names that match while typing")
def suggestions(db: DbSession, q: Annotated[str, Query(max_length=60)]) -> list[FoodSuggestion]:
    return service.suggest_foods(db, q)


@router.get("/foods/compare", summary="Two to four foods, in the order given")
def compare(db: DbSession, user: OptionalUser, ids: Annotated[list[int], Query(min_length=2, max_length=4)]) -> list[FoodSummary]:
    if len(set(ids)) != len(ids):
        raise HTTPException(422, "Choose different foods to compare.")
    found = {f.id: f for f in db.scalars(select(FoodItem).where(FoodItem.id.in_([i for i in ids if 0 < i < 2**31])))}
    if len(found) != len(ids):
        raise HTTPException(404, "We could not find one of those foods.")
    return [service.to_summary(found[i], _profile(user)) for i in ids]


@router.get("/foods/barcode/{code}", summary="Find a packaged product on Open Food Facts")
def barcode(db: DbSession, user: CurrentUser, code: Annotated[str, Path(pattern=r"^[0-9]{8,14}$")]) -> FoodDetail:
    if wait := user_lookups.hit(str(user.id)) or all_lookups.hit("all"):
        raise HTTPException(429, f"Too many lookups. Try again in {wait} seconds.", headers={"Retry-After": str(wait)})
    try:
        return service.to_detail(find_product(db, code), user.profile)
    except ProductNotFoundError:
        raise HTTPException(404, "Open Food Facts has no product with this barcode.") from None
    except LookupUnavailableError:
        raise HTTPException(502, "Open Food Facts is not answering right now. Please try again later.") from None


@router.get("/foods/{food_id}")
def food_detail(db: DbSession, user: OptionalUser, food_id: FoodId) -> FoodDetail:
    return service.to_detail(_get_food(db, food_id), _profile(user))


@router.get("/foods/{food_id}/swaps", summary="Nutrition Swap Engine")
def swaps(
    db: DbSession, user: OptionalUser, food_id: FoodId, focus: NutrientId | None = None, cheaper: bool = False
) -> SwapResult:
    return find_swaps(_get_food(db, food_id), service.curated_foods(db), _profile(user), focus=focus, cheaper=cheaper)


@router.get("/recommendations")
def recommendations(db: DbSession, user: CurrentUser) -> RecommendationResult:
    return recommend(service.curated_foods(db), user.profile)
