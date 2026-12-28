import random
from datetime import date, timedelta

import pytest
from sqlalchemy import func, select

from app.core.meals import BOUGHT_AS_EATEN, PATTERNS, SECTIONS, SHOPPING, SLOTS, STAPLES
from app.models import FoodItem, GroceryItem, MealPlanItem, User
from app.services.meals import EXTRA, MealPicker
from app.services.suitability import find_conflict
from tests.test_auth import register
from tests.test_foods import foods, person  # noqa: F401
from tests.test_profile import FULL

API = "/api/v1"
MONDAY = str(date.today() - timedelta(days=date.today().weekday()))


def setup_person(client, email="asha@example.com", **changes):
    register(client, email=email)
    assert client.put(f"{API}/profile/me", json=FULL | changes).status_code == 200


def make_plan(client):
    response = client.post(f"{API}/meals/generate", json={"week_start": MONDAY})
    assert response.status_code == 200, response.text
    return response.json()


def meal(plan, day, slot):
    names = {f["id"]: f["name"] for f in plan["foods"]}
    return [names[i["food_id"]] for m in plan["days"][day]["meals"] if m["slot"] == slot for i in m["items"]]


def test_every_name_in_the_patterns_exists(foods):  # noqa: F811
    used = {name for patterns in PATTERNS.values() for p in patterns for part in p for name in part}
    assert used | set(SHOPPING) | BOUGHT_AS_EATEN | STAPLES <= set(foods)
    assert {section for rows in SHOPPING.values() for section, _ in rows} <= set(SECTIONS)


@pytest.mark.parametrize("profile", [
    {"diet": "vegan"}, {"diet": "vegetarian", "restrictions": ["jain"]}, {"diet": "vegan", "restrictions": ["gluten_free", "no_onion_garlic"]},
    {"diet": "vegan", "allergies": ["soy", "tree nut", "peanut", "wheat", "sesame"], "budget": 500},
    {"diet": "non_vegetarian", "restrictions": ["halal", "low_salt", "low_sugar"]}, {"diet": "eggetarian", "allergies": ["milk"], "goals": ["more_iron"]},
])
def test_plans_respect_the_profile(foods, profile):  # noqa: F811
    who = person(**profile)
    picker = MealPicker(list(foods.values()), who, random.Random(7))
    most = {None: 3, 500: 1}[profile.get("budget")]
    for slot in SLOTS:
        for _ in range(14):
            chosen = picker.pick(slot)
            assert len(chosen) >= 2 or slot == "snack", (slot, chosen)
            assert len({f.name for f in chosen}) == len(chosen)
            assert all(find_conflict(f, who) is None and f.cost_level <= most for f in chosen)


def test_meals_vary_and_follow_goals(foods):  # noqa: F811
    picker = MealPicker(list(foods.values()), person("vegetarian", ["more_protein"]), random.Random(1))
    mains = [picker.pick("lunch")[1].name for _ in range(7)]
    assert len(set(mains)) >= 5


def test_generate_view_and_replace(client, db):
    setup_person(client)
    assert client.get(f"{API}/meals/weekly", params={"week_start": MONDAY}).json()["plan"] is None
    plan = make_plan(client)
    assert [d["date"] for d in plan["days"]] == [str(date.fromisoformat(MONDAY) + timedelta(days=i)) for i in range(7)]
    assert all(m["items"] for d in plan["days"] for m in d["meals"]) and all(f["conflict"] is None for f in plan["foods"])
    assert client.get(f"{API}/meals/weekly", params={"week_start": MONDAY}).json()["plan"] == plan

    # Totals add up from the foods themselves.
    foods_by_id = {f["id"]: f for f in plan["foods"]}
    items = [i for m in plan["days"][0]["meals"] for i in m["items"]]
    protein = next(t for t in plan["days"][0]["totals"] if t["nutrient"] == "protein")
    assert protein["amount"] == pytest.approx(sum(foods_by_id[i["food_id"]]["per_100g"]["protein"] * i["grams"] / 100 for i in items))

    before = meal(plan, 2, "dinner")
    changed = client.post(f"{API}/meals/replace", json={"plan_id": plan["id"], "day": 2, "slot": "dinner"}).json()
    assert set(meal(changed, 2, "dinner")) != set(before)
    assert all(meal(changed, d, s) == meal(plan, d, s) for d in range(7) for s in SLOTS if (d, s) != (2, "dinner"))

    again = make_plan(client)
    assert again["id"] == plan["id"]
    assert db.scalar(select(func.count()).select_from(MealPlanItem)) == sum(len(m["items"]) for d in again["days"] for m in d["meals"])


def test_choosing_a_food_updates_the_list(client, foods):  # noqa: F811
    setup_person(client)
    plan = make_plan(client)
    item = plan["days"][0]["meals"][1]["items"][0]
    burfi = foods["Dates"]
    changed = client.put(f"{API}/meals/items/{item['id']}", json={"food_id": burfi.id}).json()
    assert "Dates" in meal(changed, 0, "lunch") and "Dates" in [g["name"] for g in changed["grocery"]]
    assert client.put(f"{API}/meals/items/{item['id']}", json={"food_id": 2_000_000_000}).status_code == 404


def test_later_profile_changes_are_flagged(client):
    setup_person(client, diet="vegetarian", allergies=[], restrictions=[])
    make_plan(client)
    client.put(f"{API}/profile/me", json=FULL | {"diet": "vegetarian", "allergies": [], "restrictions": ["gluten_free", "jain", "lactose_free"]})
    plan = client.get(f"{API}/meals/weekly", params={"week_start": MONDAY}).json()["plan"]
    assert any(f["conflict"] for f in plan["foods"])


def test_grocery_list(client, db):
    setup_person(client)
    plan = make_plan(client)
    assert len({g["name"] for g in plan["grocery"]}) == len(plan["grocery"]) and all(g["portions"] > 0 for g in plan["grocery"])
    rice = [g for g in plan["grocery"] if g["name"] in ("White rice", "Toor dal", "Wheat flour (atta)")]
    assert all(g["grams"] is None for g in rice)  # a cooked weight is not a shopping weight

    first = plan["grocery"][0]
    assert client.patch(f"{API}/grocery/{first['id']}", json={"bought": True}).status_code == 204
    added = client.post(f"{API}/grocery", json={"plan_id": plan["id"], "name": "  Dish   soap "})
    assert added.status_code == 201
    soap = next(g for g in added.json()["grocery"] if g["name"] == "Dish soap")
    assert soap["portions"] is None
    assert client.post(f"{API}/grocery", json={"plan_id": plan["id"], "name": "dish soap"}).status_code == 409
    for name in ("", "   ", "x" * 81):
        assert client.post(f"{API}/grocery", json={"plan_id": plan["id"], "name": name}).status_code == 422
    # Changing a meal keeps ticks and own additions.
    changed = client.post(f"{API}/meals/replace", json={"plan_id": plan["id"], "day": 6, "slot": "snack"}).json()
    kept = {g["name"]: g for g in changed["grocery"]}
    assert "Dish soap" in kept and (first["name"] not in kept or kept[first["name"]]["bought"])
    assert client.delete(f"{API}/grocery/{first['id']}").status_code == 409
    assert client.delete(f"{API}/grocery/{soap['id']}").status_code == 204
    assert "Dish soap" not in db.scalars(select(GroceryItem.name)).all()


def test_plans_need_a_diet_and_a_real_week(client):
    register(client)
    assert client.post(f"{API}/meals/generate", json={"week_start": MONDAY}).status_code == 409
    tuesday, far = str(date.fromisoformat(MONDAY) + timedelta(days=1)), str(date.fromisoformat(MONDAY) + timedelta(days=700))
    for bad in (tuesday, far, "soon"):
        assert client.post(f"{API}/meals/generate", json={"week_start": bad}).status_code == 422
        assert client.get(f"{API}/meals/weekly", params={"week_start": bad}).status_code == 422


def test_plans_are_private(new_client, db):
    owner, stranger, visitor = new_client(), new_client(), new_client()
    setup_person(owner)
    setup_person(stranger, email="ravi@example.com")
    plan = make_plan(owner)
    item, grocery = plan["days"][0]["meals"][0]["items"][0], plan["grocery"][0]
    for client, status in ((stranger, 404), (visitor, 401)):
        assert client.post(f"{API}/meals/replace", json={"plan_id": plan["id"], "day": 0, "slot": "lunch"}).status_code == status
        assert client.put(f"{API}/meals/items/{item['id']}", json={"food_id": item["food_id"]}).status_code == status
        assert client.post(f"{API}/grocery", json={"plan_id": plan["id"], "name": "Soap"}).status_code == status
        assert client.patch(f"{API}/grocery/{grocery['id']}", json={"bought": True}).status_code == status
        assert client.delete(f"{API}/grocery/{grocery['id']}").status_code == status
    assert stranger.get(f"{API}/meals/weekly", params={"week_start": MONDAY}).json()["plan"] is None
    db.delete(db.scalar(select(User).where(User.email == "asha@example.com")))
    db.flush()
    assert db.scalar(select(func.count()).select_from(MealPlanItem)) == 0
    assert db.scalar(select(func.count()).select_from(FoodItem)) >= 129


def energy(plan):
    return [next(t["amount"] for t in d["totals"] if t["nutrient"] == "energy") for d in plan["days"]]


@pytest.mark.parametrize("who", [
    {"gender": "female", "age": 60, "weight_kg": 48, "height_cm": 150, "activity_level": "light"},
    {"gender": "female", "activity_level": "low"},
    {"gender": "male", "age": 25, "weight_kg": 72, "height_cm": 175, "activity_level": "moderate"},
])
def test_portions_follow_the_daily_guide(client, who):
    setup_person(client, **who)
    guide = client.get(f"{API}/profile/me").json()["guide"]
    plan = make_plan(client)
    portions = {f["id"]: (f["serving_grams"], f["category"]) for f in plan["foods"]}
    for item in (i for d in plan["days"] for m in d["meals"] for i in m["items"]):
        typical, category = portions[item["food_id"]]
        assert item["grams"] / typical in (0.5, 1, 1.5, 2, 2.5, 3)
        assert item["grams"] == typical or category in EXTRA
    fits = [guide["energy_low"] <= e <= guide["energy_high"] for e in energy(plan)]
    assert sum(fits) >= 5, (guide, energy(plan))
    assert "daily guide" in plan["notes"][0] and all(isinstance(g["portions"], int) for g in plan["grocery"])


def test_portions_stay_typical_without_a_guide(client):
    setup_person(client, weight_kg=None)
    plan = make_plan(client)
    typical = {f["id"]: f["serving_grams"] for f in plan["foods"]}
    assert all(i["grams"] == typical[i["food_id"]] for d in plan["days"] for m in d["meals"] for i in m["items"])
    assert "not a calorie target" in plan["notes"][0]
