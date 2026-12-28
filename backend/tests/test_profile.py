import pytest
from sqlalchemy import func, select, text

from app.models import FoodAllergy, HealthProfile, User
from tests.test_auth import register

FULL = {
    "full_name": "Asha R",
    "age": 29,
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
        {"age": 12}, {"age": 121}, {"diet": "carnivore"}, {"weekly_budget_inr": 5}, {"goals": ["cure_disease"]},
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
