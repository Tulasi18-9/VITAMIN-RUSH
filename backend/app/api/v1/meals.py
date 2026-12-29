import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query

from app.api.deps import CurrentUser, DbSession
from app.models import FoodItem, GroceryItem, MealPlan, MealPlanItem, User
from app.schemas.meal import AddFood, ChangeFood, GenerateRequest, GroceryAdd, GroceryTick, PlanRead, ReplaceRequest, WeekRead, WeekStart
from app.services import meals as service
from app.services.reports import get_report

router = APIRouter(tags=["meals"])
RowId = Annotated[int, Path(ge=1, le=2_147_483_647)]


def _plan(db: DbSession, user: User, plan_id: uuid.UUID) -> MealPlan:
    plan = service.find_plan(db, user, plan_id=plan_id, lock=True)
    if plan is None:
        raise HTTPException(404, "We could not find that meal plan.")
    return plan


def _owned_row(db: DbSession, user: User, model: type, row_id: int) -> tuple[MealPlan, MealPlanItem | GroceryItem]:
    row = db.get(model, row_id)
    plan = service.find_plan(db, user, plan_id=row.plan_id, lock=True) if row else None
    row = next((r for r in (*plan.items, *plan.grocery) if isinstance(r, model) and r.id == row_id), None) if plan else None
    if row is None:
        raise HTTPException(404, "We could not find that on your plan.")
    return plan, row


@router.post("/meals/generate", summary="Make a 7-day plan, replacing any plan for that week")
def generate(db: DbSession, user: CurrentUser, data: GenerateRequest) -> PlanRead:
    report = get_report(db, user, data.report_id) if data.report_id else None
    if data.report_id and report is None:
        raise HTTPException(404, "We could not find that report.")
    try:
        return service.generate(db, user, data.week_start, report=report)
    except service.MealError as error:
        raise HTTPException(error.status, str(error)) from None


@router.get("/meals/weekly", summary="The saved plan for a week, or plan: null")
def weekly(db: DbSession, user: CurrentUser, week_start: Annotated[WeekStart, Query()]) -> WeekRead:
    plan = service.find_plan(db, user, week_start=week_start)
    return WeekRead(plan=service.to_read(plan, user.profile) if plan else None)


@router.post("/meals/replace", summary="Suggest a different meal")
def replace(db: DbSession, user: CurrentUser, data: ReplaceRequest) -> PlanRead:
    try:
        return service.replace_meal(db, user, _plan(db, user, data.plan_id), data.day, data.slot)
    except service.MealError as error:
        raise HTTPException(error.status, str(error)) from None


@router.post("/meals/items", status_code=201, summary="Add a food to a meal in a saved plan")
def add_food(db: DbSession, user: CurrentUser, data: AddFood) -> PlanRead:
    plan = service.find_plan(db, user, week_start=data.week_start, lock=True)
    if plan is None:
        raise HTTPException(404, "You have no meal plan for that week yet. Make one first, then add this food.")
    food = db.get(FoodItem, data.food_id)
    if food is None:
        raise HTTPException(404, "We could not find that food.")
    try:
        return service.add_food(db, user, plan, data.day, data.slot, food)
    except service.MealError as error:
        raise HTTPException(error.status, str(error)) from None


@router.put("/meals/items/{item_id}", summary="Put a food you choose in a meal")
def change_food(db: DbSession, user: CurrentUser, item_id: RowId, data: ChangeFood) -> PlanRead:
    plan, item = _owned_row(db, user, MealPlanItem, item_id)
    food = db.get(FoodItem, data.food_id)
    if food is None:
        raise HTTPException(404, "We could not find that food.")
    return service.change_food(db, user, plan, item, food)


@router.post("/grocery", status_code=201, summary="Add your own thing to the grocery list")
def add_grocery(db: DbSession, user: CurrentUser, data: GroceryAdd) -> PlanRead:
    plan = _plan(db, user, data.plan_id)
    try:
        service.add_grocery(db, plan, data.name)
    except service.MealError as error:
        raise HTTPException(error.status, str(error)) from None
    return service.to_read(plan, user.profile)


@router.patch("/grocery/{item_id}", status_code=204)
def tick_grocery(db: DbSession, user: CurrentUser, item_id: RowId, data: GroceryTick) -> None:
    _, row = _owned_row(db, user, GroceryItem, item_id)
    row.bought = data.bought
    db.commit()


@router.delete("/grocery/{item_id}", status_code=204, summary="Remove something you added")
def delete_grocery(db: DbSession, user: CurrentUser, item_id: RowId) -> None:
    plan, row = _owned_row(db, user, GroceryItem, item_id)
    if row.portions is not None:
        raise HTTPException(409, "This comes from your meals. Change the meal to remove it.")
    plan.grocery.remove(row)
    db.commit()
