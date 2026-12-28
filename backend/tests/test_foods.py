import json

import pytest
from sqlalchemy import func, select

from app.core.config import ROOT_DIR
from app.core.nutrients import BY_ID, NUTRIENTS
from app.models import FoodAllergy, FoodItem, FoodNutrient, HealthProfile
from app.seed import seed_foods
from app.services import open_food_facts as off
from app.services.recommendations import find_swaps, recommend
from app.services.suitability import KNOWN_ALLERGENS, find_conflict
from tests.test_auth import register
from tests.test_profile import FULL

API = "/api/v1"


@pytest.fixture
def foods(db):
    return {f.name: f for f in db.scalars(select(FoodItem))}


def person(diet="non_vegetarian", goals=(), allergies=(), restrictions=(), budget=None):
    return HealthProfile(
        diet=diet, goals=list(goals), restrictions=list(restrictions), weekly_budget_inr=budget,
        allergies=[FoodAllergy(name=a) for a in allergies],
    )


def search(client, **params):
    return client.get(f"{API}/foods", params=params).json()


# --- data ---

def test_food_file_is_consistent():
    rows = json.loads((ROOT_DIR / "data/foods.json").read_text(encoding="utf8"))
    assert len(rows) == len({r["source_id"] for r in rows}) == len({r["name"] for r in rows}) > 100
    for row in rows:
        assert set(row["allergens"]) <= KNOWN_ALLERGENS, row["name"]
        assert set(row["nutrients"]) <= set(BY_ID), row["name"]
        assert set(row["fortified"]) <= set(row["nutrients"]), row["name"]
        assert not (row["diet"] == "vegan" and "milk" in row["allergens"]), row["name"]


def test_seeding_twice_updates_instead_of_duplicating(db, foods):
    count = db.scalar(select(func.count()).select_from(FoodNutrient))
    foods["Banana"].name = "Wrong"
    db.commit()
    seed_foods(db)
    assert db.scalar(select(func.count()).select_from(FoodNutrient)) == count
    assert db.scalar(select(FoodItem.name).where(FoodItem.source_id == "2709224")) == "Banana"


# --- search ---

@pytest.mark.parametrize(("q", "first"), [("palak", "Spinach, cooked"), ("DAL", "Dal"), ("  chole ", "Chickpeas, boiled"), ("red cap", "Red capsicum, raw")])
def test_search_by_indian_and_english_names(client, q, first):
    assert search(client, q=q)["items"][0]["name"] == first


def test_search_fixes_spelling_and_handles_nonsense(client):
    fixed = search(client, q="palk")
    assert fixed["corrected_to"] == "palak" and fixed["total"] >= 2
    for q in ("zzzzzz", "%", "_", "' OR 1=1"):
        assert search(client, q=q)["total"] == 0


def test_filters_and_pages(client):
    vegan = search(client, diet="vegan", page_size=60)
    assert vegan["total"] > 60 and {i["diet"] for i in vegan["items"]} == {"vegan"}
    second = search(client, diet="vegan", page_size=60, page=2)
    assert not {i["id"] for i in vegan["items"]} & {i["id"] for i in second["items"]}
    iron = search(client, nutrient="iron", category="legumes")["items"]
    amounts = [i["per_100g"]["iron"] for i in iron]
    assert amounts == sorted(amounts, reverse=True) and all(amounts)


def test_missing_values_are_null_not_zero(client, foods):
    item = client.get(f"{API}/foods/{foods['Moth beans, boiled'].id}").json()
    assert item["per_100g"]["fibre"] is None
    assert set(item["per_100g"]) == {n.id for n in NUTRIENTS}
    assert client.get(f"{API}/foods/{foods['Banana'].id}").json()["per_100g"]["vitamin_b12"] == 0


def test_detail_names_its_source(client, foods):
    item = client.get(f"{API}/foods/{foods['Idli'].id}").json()
    assert item["source_url"] == "https://fdc.nal.usda.gov/food-details/2708346/nutrients"
    assert "US recipe" in item["source_note"]


@pytest.mark.parametrize("path", ["foods/999999", "foods/0", "foods/99999999999", "foods/abc", "foods?page=0", "foods?nutrient=x"])
def test_bad_requests(client, path):
    assert client.get(f"{API}/{path}").status_code in (404, 422)


def test_compare(client, foods):
    ids = [foods["Paneer"].id, foods["Tofu, firm"].id]
    assert [f["name"] for f in client.get(f"{API}/foods/compare", params={"ids": ids}).json()] == ["Paneer", "Tofu, firm"]
    for bad, status in ((ids[:1], 422), ([ids[0]] * 2, 422), ([ids[0], 999999], 404), ([ids[0], 2**40], 404), (range(1, 7), 422)):
        assert client.get(f"{API}/foods/compare", params={"ids": list(bad)}).status_code == status


def test_suggestions(client):
    names = client.get(f"{API}/foods/suggestions", params={"q": "aloo"}).json()
    assert names[0]["name"] == "Potato, boiled" and names[0]["matched"] == "aloo"
    assert client.get(f"{API}/foods/suggestions", params={"q": " "}).json() == []


# --- safety ---

@pytest.mark.parametrize(
    ("who", "food", "blocked"),
    [
        ({"allergies": ["milk"]}, "Paneer", True), ({"allergies": ["dairy"]}, "Dal", True),
        ({"allergies": ["milk"]}, "Soy milk, unsweetened", False), ({"allergies": ["egg"]}, "Brinjal, cooked", False),
        ({"allergies": ["mustard"]}, "Dosa, plain", True), ({"allergies": ["shellfish"]}, "Fish curry", True),
        ({"allergies": ["prawns"]}, "Prawns, boiled", True), ({"allergies": ["nuts"]}, "Peanuts", True),
        ({"allergies": ["kiwi"]}, "Kiwi", True), ({"allergies": ["tomatoes"]}, "Sambar", True),
        ({"allergies": ["kiwi"]}, "Banana", False), ({"diet": "vegan"}, "Honey", True),
        ({"diet": "vegetarian"}, "Egg, boiled", True), ({"diet": "eggetarian"}, "Egg, boiled", False),
        ({"diet": "vegetarian"}, "Fish curry", True), ({"restrictions": ["jain"]}, "Potato, boiled", True),
        ({"restrictions": ["jain"]}, "Idli", False), ({"restrictions": ["gluten_free"]}, "Roti (chapati)", True),
        ({"restrictions": ["low_sugar"]}, "Honey", True), ({"restrictions": ["low_salt"]}, "Cheddar cheese", True),
        ({"restrictions": ["no_onion_garlic"]}, "Sambar", True), ({}, "Fish curry", False),
    ],
)
def test_conflicts(foods, who, food, blocked):
    assert bool(find_conflict(foods[food], person(**who))) is blocked


def test_unknown_data_is_treated_as_unsafe():
    mystery = FoodItem(source="open_food_facts", name="Mystery bar", description="", aliases=[], ingredients=[], allergens=[], conflicts=[], category="packaged")
    assert find_conflict(mystery, person(diet="vegan"))
    assert find_conflict(mystery, person(diet=None, allergies=["milk"]))
    assert find_conflict(mystery, person(diet=None, restrictions=["low_salt"]))
    assert find_conflict(mystery, person(diet=None)) is None


def test_suits_me(client):
    assert client.get(f"{API}/foods", params={"suits_me": True}).status_code == 401
    register(client)
    client.put(f"{API}/profile/me", json=FULL)
    everything, mine = search(client), search(client, suits_me=True, page_size=60)
    assert 0 < mine["total"] < everything["total"]
    assert all(i["conflict"] is None for i in mine["items"])


# --- recommendations ---

ALL_GOALS = ["more_protein", "more_iron", "more_calcium", "more_fibre", "more_vegetables", "balanced_meals"]


@pytest.mark.parametrize("diet", ["vegan", "vegetarian", "eggetarian", "non_vegetarian"])
def test_recommendations_are_always_safe(foods, diet):
    profile = person(diet, ALL_GOALS, ["peanut", "milk"], ["gluten_free"], 900)
    result = recommend(list(foods.values()), profile)
    assert [g.goal for g in result.groups] == ALL_GOALS
    by_id = {f.id: f for f in foods.values()}
    for group in result.groups:
        assert group.items, group.goal
        for item in group.items:
            assert item.food.cost_level == 1
            for food_id in [item.food.id, *(a.id for a in item.alternatives)]:
                assert find_conflict(by_id[food_id], profile) is None
            assert all(h.percent_daily_value >= 10 for h in item.highlights)


def test_us_fortified_iron_does_not_drive_suggestions(foods, client):
    names = [i.food.name for i in recommend(list(foods.values()), person("vegetarian", ["more_iron"])).groups[0].items]
    assert "Dal" in names and "Upma" not in names
    upma = client.get(f"{API}/foods/{foods['Upma'].id}").json()
    assert "iron" in upma["fortified"] and upma["per_100g"]["iron"] > 0


def test_undrained_whey_does_not_make_paneer_a_sugary_food(foods):
    paneer, low_sugar = foods["Paneer"], person("vegetarian", ["more_protein"])
    low_sugar.restrictions = ["low_sugar"]
    assert {"sugars", "carbs", "energy"} <= set(paneer.fortified) and "protein" not in paneer.fortified
    assert find_conflict(paneer, low_sugar) == "We do not know how much sugar this has"
    names = [i.food.name for i in recommend(list(foods.values()), person("vegetarian", ["more_protein"])).groups[0].items]
    assert "Paneer" in names


def test_recommendations_need_login_and_diet(client):
    assert client.get(f"{API}/recommendations").status_code == 401
    register(client)
    assert client.get(f"{API}/recommendations").json() == {"needs_diet": True, "groups": [], "notes": []}
    client.put(f"{API}/profile/me", json=FULL | {"goals": [], "allergies": ["kiwi"]})
    body = client.get(f"{API}/recommendations").json()
    assert [g["goal"] for g in body["groups"]] == ["balanced_meals"]
    assert any("only match kiwi by name" in n for n in body["notes"])


# --- swaps ---

def test_swaps_are_affordable_similar_and_honest(foods):
    result = find_swaps(foods["Almonds"], list(foods.values()), None, focus="vitamin_e", cheaper=True)
    assert result.swaps[0].food.name == "Sunflower seeds"
    for swap in result.swaps:
        assert swap.costs_less and swap.food.cost_level < 3
        assert swap.matches[0].swap >= swap.matches[0].original * 0.5
    assert "not medical advice" in " ".join(result.notes)


def test_swaps_respect_the_profile_and_can_be_empty(foods, client):
    vegan = find_swaps(foods["Milk, whole"], list(foods.values()), person("vegan"), focus="calcium")
    assert {s.food.diet for s in vegan.swaps} <= {"vegan"}
    paneer = [s.food.name for s in find_swaps(foods["Paneer"], list(foods.values()), None, focus="protein").swaps]
    assert {"Chickpeas, boiled", "Egg, boiled"} <= set(paneer)
    assert client.get(f"{API}/foods/{foods['Ghee'].id}/swaps").json()["swaps"] == []


# --- barcode ---

PRODUCT = {
    "product_name": "Crunchy bar", "brands": "Acme", "allergens_tags": ["en:milk"], "traces_tags": ["en:nuts"],
    "ingredients_analysis_tags": ["en:vegetarian"], "image_front_small_url": "https://images.openfoodfacts.org/a.jpg",
    "nutriments": {"energy-kcal_100g": 450, "proteins_100g": 8, "iron_100g": 0.0037, "vitamin-d_100g": 0.000005, "fat_100g": 500, "sugars_100g": "12"},
}
CODE = f"{API}/foods/barcode/8901058851298"


def test_barcode_lookup_converts_units_and_is_saved(client, monkeypatch):
    calls = []
    monkeypatch.setattr(off, "fetch_product", lambda code: calls.append(code) or PRODUCT)
    assert client.get(CODE).status_code == 401
    register(client)
    body = client.get(CODE).json()
    assert body["per_100g"]["iron"] == pytest.approx(3.7) and body["per_100g"]["vitamin_d"] == pytest.approx(5)
    assert body["per_100g"]["fat"] is None and body["per_100g"]["sugars"] is None
    assert body["allergens"] == ["milk", "tree nut"] and body["diet"] == "eggetarian"
    assert client.get(CODE).json()["id"] == body["id"] and len(calls) == 1
    assert search(client, category="packaged")["total"] == 1
    assert search(client, q="crunchy")["total"] == 0


def test_barcode_problems_are_explained(client, monkeypatch):
    register(client)
    for error, status in ((off.ProductNotFoundError, 404), (off.LookupUnavailableError, 502)):
        def fail(code, error=error):
            raise error
        monkeypatch.setattr(off, "fetch_product", fail)
        assert client.get(CODE).status_code == status
    monkeypatch.setattr(off, "fetch_product", lambda code: PRODUCT | {"product_name": ""})
    assert client.get(CODE).status_code == 404
    assert client.get(f"{API}/foods/barcode/12ab").status_code == 422
    codes = [client.get(CODE).status_code for _ in range(20)]
    assert codes[-1] == 429
