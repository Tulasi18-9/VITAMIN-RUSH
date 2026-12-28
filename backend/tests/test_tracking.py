from datetime import date, timedelta

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from app.models import FoodItem, HabitLog, MealLog, User, WaterLog
from app.services.tracking import streak
from tests.test_foods import foods  # noqa: F401
from tests.test_meals import setup_person
from tests.test_profile import FULL

API = "/api/v1"
TODAY = date.today()
MONDAY = TODAY - timedelta(days=TODAY.weekday())
LAST_MONDAY = MONDAY - timedelta(days=7)


def eat(client, *items, day=TODAY, slot="lunch"):
    return client.post(f"{API}/tracking/meals", json={"date": str(day), "slot": slot, "items": [{"food_id": f.id, "grams": g} for f, g in items]})


def drink(client, ml, day=TODAY):
    return client.post(f"{API}/tracking/water", json={"date": str(day), "ml": ml})


def tick(client, habit, day=TODAY, done=True):
    return client.put(f"{API}/tracking/habits", json={"date": str(day), "habit": habit, "done": done})


def read(client, day=TODAY):
    return client.get(f"{API}/tracking/day", params={"date": str(day)}).json()


def week(client, start=MONDAY):
    response = client.get(f"{API}/analytics/weekly", params={"week_start": str(start), "today": str(TODAY)})
    assert response.status_code == 200, response.text
    return response.json()


def totals(day):
    return {t["nutrient"]: t for t in day["totals"]}


def test_tracking_needs_login(client):
    assert client.get(f"{API}/tracking/day", params={"date": str(TODAY)}).status_code == 401
    assert client.get(f"{API}/analytics/weekly", params={"week_start": str(MONDAY)}).status_code == 401
    assert drink(client, 250).status_code == 401


def test_an_empty_day_and_week_show_nothing_not_zero(client):
    setup_person(client)
    day = read(client)
    assert (day["items"], day["totals"], day["water"], day["habits"], day["water_goal_ml"]) == ([], [], [], [], None)
    data = week(client)
    assert len(data["days"]) == 7 and all(d["totals"] == [] and d["water_ml"] is None for d in data["days"])
    assert (data["averages"], data["water_average_ml"], data["foods"], data["streaks"]) == ([], None, [], [])


def test_meals_are_logged_corrected_and_removed(client, foods):  # noqa: F811
    setup_person(client)
    dal, rice = foods["Dal"], foods["White rice, cooked"]
    response = eat(client, (dal, 200), (rice, 150))
    assert response.status_code == 201
    day = response.json()
    assert [(i["slot"], i["food_id"], i["grams"]) for i in day["items"]] == [("lunch", dal.id, 200), ("lunch", rice.id, 150)]
    expected = dal.per_100g["energy"] * 2 + rice.per_100g["energy"] * 1.5
    assert totals(day)["energy"]["amount"] == pytest.approx(expected)
    assert read(client) == day
    first, second = (i["id"] for i in day["items"])
    day = client.patch(f"{API}/tracking/meals/{first}", json={"grams": 100}).json()
    assert totals(day)["energy"]["amount"] == pytest.approx(expected - dal.per_100g["energy"])
    assert len(client.delete(f"{API}/tracking/meals/{second}").json()["items"]) == 1
    assert client.delete(f"{API}/tracking/meals/{second}").status_code == 404


def test_missing_values_are_marked_not_counted_as_zero(client, db, foods):  # noqa: F811
    setup_person(client)
    dal, rice = foods["Dal"], foods["White rice, cooked"]
    rice.nutrients = [n for n in rice.nutrients if n.nutrient not in ("iron", "calcium")]
    dal.nutrients = [n for n in dal.nutrients if n.nutrient != "calcium"]
    db.commit()
    day = totals(eat(client, (dal, 100), (rice, 100)).json())
    assert day["iron"]["partial"] and day["iron"]["amount"] == pytest.approx(dal.per_100g["iron"])
    assert day["calcium"]["amount"] is None
    assert "calcium" not in {a["nutrient"] for a in week(client)["averages"]}


def test_water_adds_up_and_can_be_undone(client):
    setup_person(client)
    drink(client, 250)
    day = drink(client, 500).json()
    assert day["water_ml"] == 750
    assert client.delete(f"{API}/tracking/water/{day['water'][-1]['id']}").json()["water_ml"] == 250
    for _ in range(4):
        drink(client, 2000)
    assert drink(client, 2000).status_code == 409
    assert read(client)["water_ml"] == 8250


def test_water_goal_is_personal_and_survives_a_profile_save(client):
    setup_person(client)
    assert client.put(f"{API}/tracking/goals", json={"water_ml": 1500}).status_code == 204
    assert client.put(f"{API}/profile/me", json=FULL).status_code == 200
    assert read(client)["water_goal_ml"] == 1500
    drink(client, 1000)
    assert week(client)["streaks"] == []
    drink(client, 500)
    assert week(client)["streaks"] == [{"id": "water", "current": 1, "best": 1}]
    client.put(f"{API}/tracking/goals", json={"water_ml": None})
    assert week(client)["streaks"] == []
    for bad in (0, 499, 5001):
        assert client.put(f"{API}/tracking/goals", json={"water_ml": bad}).status_code == 422


def test_habits_can_be_ticked_twice_and_unticked(client):
    setup_person(client)
    tick(client, "ate_fruit")
    assert tick(client, "ate_fruit").json()["habits"] == ["ate_fruit"]
    assert tick(client, "ate_fruit", done=False).json()["habits"] == []
    assert tick(client, "ate_fruit", done=False).status_code == 200
    assert tick(client, "drank_beer").status_code == 422


def test_streaks():
    def days(*ago):
        return [TODAY - timedelta(days=n) for n in ago]
    assert streak([], TODAY) == (0, 0)
    assert streak(days(0, 1, 2), TODAY) == (3, 3)
    assert streak(days(1, 2), TODAY) == (2, 2)  # today is not over yet
    assert streak(days(2, 3, 4), TODAY) == (0, 3)
    assert streak(days(0, 2, 3, 4), TODAY) == (1, 3)
    assert streak(days(-1, 0), TODAY) == (1, 1)  # a day ahead does not count


def test_week_uses_only_real_logs(client, foods):  # noqa: F811
    setup_person(client)
    dal, rice = foods["Dal"], foods["White rice, cooked"]
    monday, wednesday = LAST_MONDAY, LAST_MONDAY + timedelta(days=2)
    eat(client, (dal, 200), day=monday)
    eat(client, (dal, 100), (rice, 100), day=wednesday, slot="dinner")
    eat(client, (rice, 100), day=wednesday, slot="breakfast")
    eat(client, (rice, 999), day=monday - timedelta(days=1))  # the week before
    drink(client, 1000, day=monday)
    drink(client, 500, day=wednesday)
    tick(client, "ate_fruit", day=wednesday)
    data = week(client, LAST_MONDAY)
    assert [d["slots"] for d in data["days"][:3]] == [["lunch"], [], ["breakfast", "dinner"]]
    assert data["days"][2]["habits"] == ["ate_fruit"]
    energy = next(a for a in data["averages"] if a["nutrient"] == "energy")
    assert energy["days"] == 2  # not divided by seven
    assert energy["amount"] == pytest.approx((dal.per_100g["energy"] * 3 + rice.per_100g["energy"] * 2) / 2)
    assert (data["water_average_ml"], data["water_days"]) == (750, 2)
    assert [(f["name"], f["times"], f["grams"]) for f in data["foods"]] == [("Dal", 2, 300), ("White rice, cooked", 2, 200)]


def test_bad_requests_are_refused(client, foods):  # noqa: F811
    setup_person(client)
    dal = foods["Dal"]
    assert eat(client, (dal, 100), day=TODAY + timedelta(days=2)).status_code == 422
    assert eat(client, (dal, 100), day=TODAY - timedelta(days=61)).status_code == 422
    assert eat(client, (dal, 0)).status_code == 422 and eat(client, (dal, 2001)).status_code == 422 and eat(client).status_code == 422
    assert eat(client, (dal, 100), slot="brunch").status_code == 422
    assert drink(client, 10).status_code == 422
    missing = client.post(f"{API}/tracking/meals", json={"date": str(TODAY), "slot": "lunch", "items": [{"food_id": 2_000_000_000, "grams": 10}]})
    assert missing.status_code == 404
    assert client.get(f"{API}/analytics/weekly", params={"week_start": str(MONDAY + timedelta(days=1))}).status_code == 422
    for _ in range(6):
        assert eat(client, *[(dal, 1)] * 10).status_code == 201
    assert eat(client, (dal, 1)).status_code == 409


def test_logs_are_private_and_go_with_the_account(new_client, db, foods):  # noqa: F811
    asha, ravi = new_client(), new_client()
    setup_person(asha)
    setup_person(ravi, "ravi@example.com")
    food = eat(asha, (foods["Dal"], 100)).json()["items"][0]["id"]
    water = drink(asha, 250).json()["water"][0]["id"]
    tick(asha, "ate_fruit")
    assert read(ravi)["items"] == [] and week(ravi)["foods"] == [] and week(ravi)["streaks"] == []
    assert ravi.patch(f"{API}/tracking/meals/{food}", json={"grams": 5}).status_code == 404
    assert ravi.delete(f"{API}/tracking/meals/{food}").status_code == 404
    assert ravi.delete(f"{API}/tracking/water/{water}").status_code == 404
    db.execute(delete(User).where(User.email == "asha@example.com"))
    assert [db.scalar(select(func.count()).select_from(m)) for m in (MealLog, WaterLog, HabitLog)] == [0, 0, 0]


def test_a_logged_food_cannot_be_deleted(client, db, foods):  # noqa: F811
    setup_person(client)
    eat(client, (foods["Dal"], 100))
    with pytest.raises(IntegrityError):
        db.execute(delete(FoodItem).where(FoodItem.name == "Dal"))
