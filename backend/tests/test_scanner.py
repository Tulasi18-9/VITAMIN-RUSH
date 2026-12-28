import csv
import io

import pytest
from PIL import Image

from app.services import scanner
from tests.test_auth import register
from tests.test_foods import foods  # noqa: F401
from tests.test_meals import setup_person

URL = "/api/v1/scanner/analyze"


def photo(kind="JPEG", size=(640, 480), colour="orange") -> bytes:
    out = io.BytesIO()
    Image.new("RGB", size, colour).save(out, kind)
    return out.getvalue()


def test_every_mapped_dish_and_food_exists(foods):  # noqa: F811
    with open(scanner.MODEL / "labels.csv", encoding="utf8", newline="") as file:
        labels = {row["name"].strip('"') for row in csv.DictReader(file)}
    assert set(scanner.SAME) | set(scanner.CLOSEST) <= labels and not set(scanner.SAME) & set(scanner.CLOSEST)
    assert {f for names in (*scanner.SAME.values(), *scanner.CLOSEST.values()) for f in names} <= set(foods)


@pytest.mark.parametrize("kind", ["JPEG", "PNG", "WEBP"])
def test_the_real_model_runs(client, kind):
    register(client)
    response = client.post(URL, content=photo(kind))
    assert response.status_code == 200, response.text
    assert all(0 <= g["confidence"] <= 1 for g in response.json()["guesses"])


def test_guesses_link_to_foods(client, monkeypatch):
    setup_person(client, diet="vegan")
    monkeypatch.setattr(scanner, "run_worker", lambda *_, **__: {
        "guesses": [["Hyderabadi biryani", 0.6], ["Gulab jamun", 0.2], ["Rajma", 0.1], ["Idli", 0.01]], "background": 0.02,
    })
    body = client.post(URL, content=photo()).json()
    assert body["sure"] is True
    assert [(g["label"], g["exact"], [f["name"] for f in g["foods"]]) for g in body["guesses"]] == [
        ("Hyderabadi biryani", True, ["Chicken biryani", "Vegetable biryani"]), ("Gulab jamun", False, []), ("Rajma", False, ["Rajma, boiled"]),
    ]
    assert body["guesses"][0]["foods"][0]["conflict"]


def test_bad_photos_are_refused(client, monkeypatch):
    assert client.post(URL, content=photo()).status_code == 401
    register(client)
    for data, status in ((b"", 415), (b"%PDF-1.7", 415), (b"\xff\xd8\xff broken", 422), (b"\xff\xd8\xff" + b"0" * scanner.MAX_BYTES, 413)):
        assert client.post(URL, content=data).status_code == status
    monkeypatch.setattr(scanner, "MODEL", scanner.MODEL / "missing")
    response = client.post(URL, content=photo())
    assert response.status_code == 503 and "by name" in response.json()["error"]["message"]
