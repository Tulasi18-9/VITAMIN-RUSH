import pytest
from sqlalchemy import func, select, text

from app.core.needs import daily_guide
from app.models import FoodAllergy, HealthProfile, User
from tests.test_auth import register

FULL = {
    "full_name": "Asha R",
    "age": 29,
    "gender": "female",
    "weight_kg": 55.5,
    "height_cm": 158,
    "diet": "vegetarian",
    "activity_level": "moderate",
    "weekly_budget_inr": 1500,
    "allergies": ["peanut", " Kiwi  Fruit ", "PEANUT"],
    "restrictions": ["no_onion_garlic"],
    "goals": ["more_iron", "more_protein"],
}
URL = "/api/v1/profile/me"


@pytest.mark.parametrize("method", ["GET", "PUT"])
def test_profile_needs_login(client, method):
    response = client.request(method, URL, json=FULL if method == "PUT" else None)
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Please log in to continue."


def test_new_profile_is_empty_not_guessed(client):
    register(client)
    response = client.get(URL)
    body = response.json()
    assert body["age"] is body["diet"] is body["weekly_budget_inr"] is None
    assert body["allergies"] == body["goals"] == []
    assert body["is_complete"] is False
    assert response.headers["cache-control"] == "no-store"


def test_save_edit_and_clear(client, db):
    register(client)
    saved = client.put(URL, json=FULL)
    assert saved.status_code == 200
    assert saved.json()["allergies"] == ["kiwi fruit", "peanut"]
    assert saved.json()["is_complete"] is True
    assert client.get(URL).json() == saved.json()
    assert client.get("/api/v1/auth/session").json()["user"]["full_name"] == "Asha R"

    edited = client.put(URL, json=FULL | {"allergies": ["peanut", "milk"], "age": None}).json()
    assert edited["allergies"] == ["milk", "peanut"]
    assert edited["is_complete"] is False
    assert db.scalar(select(func.count()).select_from(FoodAllergy)) == 2


@pytest.mark.parametrize(
    "change",
    [
        {"age": 12}, {"age": 121}, {"gender": "x"}, {"weight_kg": 24}, {"weight_kg": 301}, {"weight_kg": "NaN"}, {"height_cm": 99}, {"height_cm": 5.2}, {"diet": "carnivore"}, {"weekly_budget_inr": 5}, {"goals": ["cure_disease"]},
        {"allergies": ["x"]}, {"allergies": ["a\x00b"]}, {"allergies": [f"food {i}" for i in range(26)]},
        {"full_name": ""}, {"is_active": False},
    ],
)
def test_invalid_profiles_change_nothing(client, change):
    register(client)
    assert client.put(URL, json=FULL | change).status_code == 422
    assert client.get(URL).json()["age"] is None


def test_missing_field_is_an_error_not_a_silent_wipe(client):
    register(client)
    assert client.put(URL, json={k: v for k, v in FULL.items() if k != "allergies"}).status_code == 422


def test_people_only_see_their_own_profile(new_client):
    asha, ravi = new_client(), new_client()
    register(asha)
    register(ravi, email="ravi@example.com", full_name="Ravi")
    asha.put(URL, json=FULL)
    assert ravi.get(URL).json()["full_name"] == "Ravi"
    assert ravi.get(URL).json()["allergies"] == []


def test_deleting_a_user_deletes_their_health_data(client, db):
    register(client)
    client.put(URL, json=FULL)
    db.execute(text("DELETE FROM users"))
    for model in (User, HealthProfile, FoodAllergy):
        assert db.scalar(select(func.count()).select_from(model)) == 0


def body(**changes):
    return HealthProfile(**{"age": 30, "gender": "male", "weight_kg": 65, "height_cm": 170, "activity_level": "low"} | changes)


def test_daily_guide_matches_the_published_numbers():
    # Resting energy 650 + 1062.5 - 150 + 5 = 1567.5, times 1.4 = 2194.5, give or take 10%.
    assert daily_guide(body())[0] == (2000, 2400, 54, 1000, 19)
    # ICMR-NIN 2020 gives 2110 for a 65 kg man and 1660 for a 55 kg woman who mostly sit.
    man, woman = daily_guide(body())[0], daily_guide(body(gender="female", weight_kg=55, height_cm=157))[0]
    assert man.energy_low <= 2110 <= man.energy_high and woman.energy_low <= 1660 <= woman.energy_high
    assert (woman.protein, woman.iron) == (46, 29)
    assert daily_guide(body(gender="female", age=51))[0].iron is None
    either = daily_guide(body(gender="other"))[0]
    assert either.energy_low < man.energy_low and either.energy_high == man.energy_high and either.iron is None


@pytest.mark.parametrize(("changes", "reason"), [
    ({"weight_kg": None}, "Add your weight to see"), ({"weight_kg": None, "gender": None, "height_cm": None}, "gender, weight and height"),
    ({"age": 18}, "ages 19 to 78"), ({"age": 79}, "ages 19 to 78"),
    ({"gender": "female", "age": 75, "weight_kg": 38, "height_cm": 145}, "unusually low"),
])
def test_no_guide_is_given_when_it_would_not_be_safe(changes, reason):
    guide, note = daily_guide(body(**changes))
    assert guide is None and reason in note


def test_the_guide_never_shows_less_than_1200():
    guide, _ = daily_guide(body(gender="female", age=70, weight_kg=45, height_cm=150))
    assert guide is None or guide.energy_low >= 1200


def test_profile_returns_the_guide(client):
    register(client)
    assert client.get(URL).json()["guide"] is None
    saved = client.put(URL, json=FULL).json()
    assert saved["weight_kg"] == 55.5 and saved["guide"]["protein"] == 46 and "pregnancy" in saved["guide_note"]
