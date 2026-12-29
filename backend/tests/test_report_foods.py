import random
from uuid import uuid4

import pytest

from app.core.meals import SLOTS
from app.core.report_foods import FOCUSES, MAX_SATURATED_FAT, MAX_SATURATED_FAT_IN_PLAN, SKIPPED
from app.models import Biomarker, Report
from app.services.meals import MealPicker
from app.services.report_foods import food_ideas
from app.services.suitability import find_conflict
from tests.test_auth import register
from tests.test_foods import foods, person  # noqa: F401
from tests.test_meals import API, MONDAY, make_plan, meal, setup_person
from tests.test_profile import FULL
from tests.test_reports import URL, add_report, make_pdf, upload

# value, low, high
LOW, OK, HIGH, NO_RANGE = (1, 2, 3), (2.5, 2, 3), (4, 2, 3), (4, None, None)


def ideas(foods, who=None, **results):  # noqa: F811
    rows = [Biomarker(test=t, value=v, ref_low=low, ref_high=high) for t, (v, low, high) in results.items()]
    return food_ideas(Report(checked=True, biomarkers=rows), list(foods.values()), who or person("vegetarian"))


def names(result):
    return {g.id: [i.food.name for i in g.items] for g in result.groups}


def portion(food, nutrient):
    return food.per_100g[nutrient] * food.serving_grams / 100


def test_low_iron_gives_iron_foods_that_fit_the_person(foods):  # noqa: F811
    who = person("vegan", allergies=["soy"], budget=500)
    result = ideas(foods, who, haemoglobin=LOW, ferritin=LOW, vitamin_b12=OK)
    assert [g.id for g in result.groups] == ["iron"]  # two results, one group
    assert result.groups[0].because == ["Haemoglobin is below the printed range", "Ferritin is below the printed range"]
    assert len(result.groups[0].items) >= 4
    for item in result.groups[0].items:
        food = foods[item.food.name]
        assert find_conflict(food, who) is None and food.cost_level == 1 and "iron" not in food.fortified
        assert portion(food, "iron") >= 1.8 and "of iron" in item.reason


def test_high_sugar_and_cholesterol_limit_every_group(foods):  # noqa: F811
    sugar = ideas(foods, person(), hba1c=HIGH)
    chosen = names(sugar)["blood_sugar"]
    assert len(chosen) >= 5 and not SKIPPED & set(chosen) and "White rice, cooked" not in chosen
    both = ideas(foods, person(), fasting_glucose=HIGH, ldl=HIGH, vitamin_b12=LOW, haemoglobin=LOW)
    assert list(names(both)) == ["iron", "vitamin_b12", "blood_sugar", "blood_fats"]
    for group in both.groups:
        assert group.items, group.id
        for item in group.items:
            food = foods[item.food.name]
            assert portion(food, "saturated_fat") <= MAX_SATURATED_FAT, food.name
            assert portion(food, "carbs") <= max(15, 10 * food.per_100g.get("fibre", 0) * food.serving_grams / 100), food.name


@pytest.mark.parametrize("high", ["ferritin", "transferrin_saturation", "iron"])
def test_no_iron_foods_when_an_iron_result_is_high(foods, high):  # noqa: F811
    result = ideas(foods, haemoglobin=LOW, folate=LOW, **{high: HIGH})
    assert list(names(result)) == ["folate"]
    assert len(result.held) == 1 and "eat more iron" in result.held[0]


def test_no_foods_at_all_when_potassium_or_phosphorus_is_high(foods):  # noqa: F811
    for test in ("potassium", "phosphorus"):
        result = ideas(foods, haemoglobin=LOW, hba1c=HIGH, **{test: HIGH})
        assert result.groups == [] and result.no_ideas == [] and "Ask your doctor what is safe" in result.held[0]


def test_results_without_ideas_are_listed(foods):  # noqa: F811
    result = ideas(foods, sodium=LOW, uric_acid=HIGH, hdl=LOW, hba1c=NO_RANGE, zinc=OK, fasting_glucose=LOW)
    assert result.groups == [] and result.held == [] and result.no_range == ["HbA1c"]
    assert result.no_ideas == ["Sodium", "Uric acid", "HDL cholesterol", "Fasting glucose"]


def test_skipped_foods_are_never_suggested(foods):  # noqa: F811
    assert SKIPPED <= set(foods)
    for diet in ("vegan", "vegetarian"):
        result = ideas(foods, person(diet), haemoglobin=LOW, folate=LOW, vitamin_b12=LOW)
        assert not SKIPPED & {n for group in names(result).values() for n in group}


def test_empty_groups_are_honest(foods):  # noqa: F811
    result = ideas(foods, person("vegan"), vitamin_b12=LOW, vitamin_d=LOW)
    assert names(result) == {"vitamin_b12": [], "vitamin_d": []} and all(g.tips for g in result.groups)


def test_tips_never_mention_doses_or_supplements(foods):  # noqa: F811
    result = ideas(foods, haemoglobin=LOW, vitamin_b12=LOW, folate=LOW, vitamin_d=LOW, magnesium=LOW, zinc=LOW, hba1c=HIGH, ldl=HIGH)
    assert len(result.groups) == 8
    for group in result.groups:
        text = " ".join(group.tips).lower()
        assert not any(word in text for word in ("supplement", "tablet", "capsule", "mg", "µg", "dose")), group.id


def test_report_foods_endpoint(new_client):
    owner, stranger = new_client(), new_client()
    register(owner)
    register(stranger, email="ravi@example.com")
    waiting = upload(owner, make_pdf()).json()["id"]
    assert owner.get(f"{URL}/{waiting}/foods").status_code == 409
    done = add_report(owner, "2026-03-12", {"test": "iron", "value": 45, "unit": "µg/dL", "ref_low": 50, "ref_high": 170})
    body = owner.get(f"{URL}/{done}/foods").json()
    assert body["needs_diet"] is True and body["groups"][0]["items"] == [] and body["groups"][0]["tips"]
    assert owner.put(f"{API}/profile/me", json=FULL | {"diet": "vegan", "allergies": []}).status_code == 200
    body = owner.get(f"{URL}/{done}/foods").json()
    assert body["needs_diet"] is False and body["groups"][0]["items"] and body["groups"][0]["nutrient"] == "iron"
    assert stranger.get(f"{URL}/{done}/foods").status_code == 404
    assert new_client().get(f"{URL}/{done}/foods").status_code == 401


def test_adding_a_food_to_the_plan(new_client, foods):  # noqa: F811
    client = new_client()
    setup_person(client, allergies=["peanut"])
    new = {"week_start": MONDAY, "day": 3, "slot": "lunch", "food_id": foods["Guava"].id}
    missing = client.post(f"{API}/meals/items", json=new)
    assert missing.status_code == 404 and "no meal plan" in missing.json()["error"]["message"]
    plan = make_plan(client)
    before = meal(plan, 3, "lunch")
    changed = client.post(f"{API}/meals/items", json=new)
    assert changed.status_code == 201, changed.text
    body = changed.json()
    assert meal(body, 3, "lunch") == [*before, "Guava"] and "Guava" in [g["name"] for g in body["grocery"]]
    assert client.get(f"{API}/meals/weekly", params={"week_start": MONDAY}).json()["plan"] == body
    assert client.post(f"{API}/meals/items", json=new).status_code == 409  # already there
    refused = client.post(f"{API}/meals/items", json=new | {"food_id": foods["Peanuts"].id})
    assert refused.status_code == 409 and "peanut" in refused.json()["error"]["message"]
    assert client.post(f"{API}/meals/items", json=new | {"food_id": 2_000_000_000}).status_code == 404
    assert client.post(f"{API}/meals/items", json=new | {"day": 7}).status_code == 422
    assert new_client().post(f"{API}/meals/items", json=new).status_code == 401


def planned(foods, who, *ids):  # noqa: F811
    """Two weeks of meals that follow the named focuses."""
    picker = MealPicker(list(foods.values()), who, random.Random(5), [f for f in FOCUSES if f.id in ids])
    return [picker.pick(slot) for _ in range(14) for slot in SLOTS]


def total(meals, nutrient):
    return sum(portion(f, nutrient) for m in meals for f in m if nutrient in f.per_100g)


@pytest.mark.parametrize("diet", ["vegetarian", "non_vegetarian"])
def test_plans_follow_the_report(foods, diet):  # noqa: F811
    usual = planned(foods, person(diet))
    fats = planned(foods, person(diet), "blood_fats", "blood_sugar")
    assert all(fats) and total(fats, "saturated_fat") < total(usual, "saturated_fat") and total(fats, "fibre") > total(usual, "fibre")
    for food in {f for m in fats for f in m}:
        assert food.name not in SKIPPED and portion(food, "saturated_fat") <= MAX_SATURATED_FAT_IN_PLAN, food.name
        assert portion(food, "carbs") <= max(15, 10 * food.per_100g.get("fibre", 0) * food.serving_grams / 100), food.name
    assert total(planned(foods, person(diet), "iron"), "iron") > total(usual, "iron")
    assert total(planned(foods, person(diet), "vitamin_b12"), "vitamin_b12") > 1.2 * total(usual, "vitamin_b12")


def test_strict_plans_never_leave_a_meal_empty(foods):  # noqa: F811
    who = person("vegan", restrictions=["gluten_free"], budget=500)
    meals = planned(foods, who, "iron", "blood_sugar", "blood_fats")
    assert all(meals) and all(find_conflict(f, who) is None for m in meals for f in m)


def test_plan_from_a_report(new_client):
    client, stranger = new_client(), new_client()
    setup_person(client)
    setup_person(stranger, email="ravi@example.com")
    ldl = {"test": "ldl", "value": 146, "unit": "mg/dL", "ref_high": 100}
    high = add_report(client, "2026-03-12", ldl, {"test": "vitamin_d", "value": 14, "unit": "ng/mL", "ref_low": 30, "ref_high": 100})
    fine = add_report(client, "2026-06-29", ldl | {"value": 90})
    stop = add_report(client, "2026-07-29", ldl, {"test": "potassium", "value": 6, "unit": "mmol/L", "ref_low": 3.5, "ref_high": 5.1})
    waiting = upload(client, make_pdf()).json()["id"]
    url = f"{API}/meals/generate"
    assert [client.get(f"{URL}/{r}/foods").json()["can_plan"] for r in (high, fine, stop)] == [True, False, False]
    for report, status, words in ((fine, 409, "without it"), (stop, 409, "Potassium"), (waiting, 409, "Check the numbers"), (str(uuid4()), 404, "find")):
        refused = client.post(url, json={"week_start": MONDAY, "report_id": report})
        assert refused.status_code == status and words in refused.json()["error"]["message"], refused.text
    assert client.get(f"{API}/meals/weekly", params={"week_start": MONDAY}).json()["plan"] is None
    assert stranger.post(url, json={"week_start": MONDAY, "report_id": high}).status_code == 404

    plan = client.post(url, json={"week_start": MONDAY, "report_id": high}).json()
    # Vitamin D is low too, but no vegetarian food here has much of it, so the plan does not claim to help.
    assert plan["report"]["id"] == high and plan["report"]["aims"] == ["healthier blood fats"] and "treatment" in " ".join(plan["notes"])
    for _ in range(6):  # a different meal follows the report too
        plan = client.post(f"{API}/meals/replace", json={"plan_id": plan["id"], "day": 1, "slot": "breakfast"}).json()
        names = {f["id"]: f for f in plan["foods"]}
        for item in plan["days"][1]["meals"][0]["items"]:
            food = names[item["food_id"]]
            assert food["per_100g"]["saturated_fat"] * food["serving_grams"] / 100 <= MAX_SATURATED_FAT_IN_PLAN
    assert client.delete(f"{URL}/{high}").status_code == 204
    kept = client.get(f"{API}/meals/weekly", params={"week_start": MONDAY}).json()["plan"]
    assert kept["report"] is None and kept["days"] == plan["days"]
    assert make_plan(client)["report"] is None
