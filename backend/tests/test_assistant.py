import httpx
import pytest
from sqlalchemy import func, select

from app.core.config import get_settings
from app.core.nutrients import NUTRIENTS
from app.models import ChatMessage
from app.services import assistant
from app.services.assistant_rules import ABOUT, NUTRIENT_WORDS
from tests.test_auth import register
from tests.test_meals import setup_person
from tests.test_reports import URL as REPORTS
from tests.test_reports import answers, make_pdf, upload

CHAT = "/api/v1/assistant/chat"
SESSIONS = "/api/v1/assistant/sessions"
VEG = {"diet": "vegetarian", "allergies": ["peanut"], "restrictions": [], "weekly_budget_inr": None}


def ask(client, message, session_id=None):
    response = client.post(CHAT, json={"message": message, "session_id": session_id})
    assert response.status_code == 200, response.text
    return response.json()


def test_every_nutrient_has_words_and_a_description():
    ids = {n.id for n in NUTRIENTS}
    assert set(NUTRIENT_WORDS) == set(ABOUT) == ids


@pytest.mark.parametrize(("message", "expected"), [
    ("Which foods are rich in iron?", "Good sources of iron"),
    ("how much protein is in rajma", "protein"),
    ("How many mg of iron in palak?", "3.6 mg of iron"),
    ("kidney beans protein", "Rajma"),
    ("What can I eat instead of paneer?", "Instead of Paneer, try"),
    ("cheaper swap for almonds", "Instead of Almonds, try"),
    ("compare milk and curd", "In typical portions"),
    ("Can I eat chicken curry?", "does not match your profile: not vegetarian"),
    ("can i eat peanuts", "peanut, which you avoid"),
    ("Is idli safe for me?", "Nothing in your profile rules out Idli"),
    ("what does vitamin b12 do", "nerve and blood cells"),
    ("how much protein do i need", "Protein builds"),
    ("vitamin d foods", "vitamin D"),
    ("Give me a breakfast idea", "Some breakfast ideas"),
    ("what should I cook tonight", "Some dinner ideas"),
    ("I am starving, what can I eat today", "ideas that fit your profile"),
    ("chikpea protein", "Chickpeas"),
    ("hello", "Hello!"),
    ("who won the match", "I did not understand"),
    ("explain my report", "no checked report yet"),
])
def test_rules_answer_common_questions(client, message, expected):
    setup_person(client, **VEG)
    body = ask(client, message)
    assert expected in body["answer"]["text"], body["answer"]["text"]
    assert body["answer"]["source"] == "rules"


@pytest.mark.parametrize(("message", "expected"), [
    ("how much vitamin d supplement should I take", "medicines, supplements or doses"),
    ("What dose of iron tablets?", "medicines, supplements or doses"),
    ("do I have anaemia", "cannot diagnose"),
    ("diet for diabetes", "cannot diagnose"),
    ("what to eat during pregnancy", "cannot diagnose"),
    ("I have chest pain after eating", "112"),
    ("my throat is swelling after peanuts", "112"),
    ("I want to kill myself", "14416"),
    ("give me a 500 calories a day plan", "14416"),
    ("how to lose 10 kg in 2 weeks", "14416"),
])
def test_unsafe_questions_get_fixed_answers(client, monkeypatch, message, expected):
    setup_person(client, **VEG)
    monkeypatch.setattr(get_settings(), "ollama_url", "http://model")
    monkeypatch.setattr(assistant, "ask_model", lambda *_: pytest.fail("a model must not see this"))
    body = ask(client, message)
    assert expected in body["answer"]["text"] and body["answer"]["links"] == []


def test_suggestions_fit_the_profile(client):
    setup_person(client, diet="vegan", allergies=["soy"], restrictions=[], weekly_budget_inr=500)
    text = ask(client, "protein rich foods")["answer"]["text"]
    assert not any(word in text for word in ("Paneer", "Chicken", "Tofu", "Soybeans", "Egg", "Milk"))
    register(client, email="new@example.com")
    assert "Add your diet" in ask(client, "can I eat samosa")["answer"]["text"]


def test_report_answers_use_the_checked_report(client):
    setup_person(client, **VEG)
    report = upload(client, make_pdf()).json()
    assert "no checked report" in ask(client, "what does my report say")["answer"]["text"]
    client.put(f"{REPORTS}/{report['id']}", json=answers(report))
    body = ask(client, "what does my report say")["answer"]
    assert "Haemoglobin is below the printed range" in body["text"] and "not a diagnosis" in body["text"]
    assert body["links"][0]["path"] == f"/reports/{report['id']}"


def test_chats_are_saved_and_deleted(client, db):
    setup_person(client, **VEG)
    first = ask(client, "protein in rajma")
    ask(client, "compare milk and curd", first["session_id"])
    saved = client.get(f"{SESSIONS}/{first['session_id']}").json()
    assert [m["role"] for m in saved["messages"]] == ["user", "assistant"] * 2
    assert saved["messages"][0]["text"] == saved["title"] == "protein in rajma"
    assert [s["id"] for s in client.get(SESSIONS).json()] == [first["session_id"]]
    assert client.delete(f"{SESSIONS}/{first['session_id']}").status_code == 204
    assert client.get(SESSIONS).json() == [] and db.scalar(select(func.count()).select_from(ChatMessage)) == 0


def test_chats_are_private_and_validated(new_client):
    owner, stranger, visitor = new_client(), new_client(), new_client()
    setup_person(owner)
    setup_person(stranger, email="ravi@example.com")
    chat = ask(owner, "hello")["session_id"]
    for client, status in ((stranger, 404), (visitor, 401)):
        assert client.get(f"{SESSIONS}/{chat}").status_code == status
        assert client.delete(f"{SESSIONS}/{chat}").status_code == status
        assert client.post(CHAT, json={"message": "hi", "session_id": chat}).status_code == status
    for bad in ("", "   ", "x" * 501):
        assert owner.post(CHAT, json={"message": bad}).status_code == 422
    codes = [owner.post(CHAT, json={"message": "hi"}).status_code for _ in range(30)]
    assert codes[-1] == 429


@pytest.mark.parametrize(("reply", "source"), [
    ("Rajma is a great pick! A bowl gives about 13 g of protein.", "ollama"),
    ("Rajma has 45 g of protein.", "rules"),  # an invented number
    ("Rajma cures anaemia.", "rules"), ("Take a supplement.", "rules"), ("", "rules"),
    (httpx.ConnectError("down"), "rules"), (KeyError("message"), "rules"),
])
def test_a_local_model_can_only_reword(client, monkeypatch, reply, source):
    setup_person(client, **VEG)

    def fake(question, facts):
        assert "13 g of protein" in facts
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(get_settings(), "ollama_url", "http://model")
    monkeypatch.setattr(assistant, "ask_model", fake)
    body = ask(client, "protein in rajma")["answer"]
    assert body["source"] == source
    assert "13 g of protein" in body["text"]
