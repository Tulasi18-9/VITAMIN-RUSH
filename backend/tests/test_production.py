import pytest
from fastapi.testclient import TestClient

from app import web
from app.core.config import get_settings
from app.main import create_app


@pytest.fixture
def site(tmp_path, monkeypatch):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<title>Vitamin Rush</title>")
    (tmp_path / "assets/app-1a2b.js").write_text("console.log(1)")
    monkeypatch.setattr(web, "DIST", tmp_path)
    monkeypatch.setattr(get_settings(), "environment", "production")
    return TestClient(create_app(), base_url="https://testserver")


def test_pages_and_files_are_served(site):
    for path in ("/", "/tracking", "/foods/12", "/reports/some.thing"):
        response = site.get(path)
        assert response.status_code == 200 and "Vitamin Rush" in response.text
        assert response.headers["cache-control"] == "no-cache"
    script = site.get("/assets/app-1a2b.js")
    assert script.status_code == 200 and "immutable" in script.headers["cache-control"]


def test_unknown_api_and_file_addresses_are_not_pages(site):
    for path in ("/api/v1/nope", "/api", "/assets/old.js"):
        response = site.get(path)
        assert response.status_code == 404 and response.json()["error"]["code"] == "http_404"
        assert "immutable" not in response.headers.get("cache-control", "")
    assert site.get("/api/v1/health").json()["status"] == "ok"


def test_files_outside_the_website_stay_private(site):
    for path in ("/../backend/app/main.py", "/%2e%2e/%2e%2e/.env", "/..%5c..%5c.env"):
        assert "Vitamin Rush</title>" in site.get(path).text


def test_security_headers_are_on_every_answer(site):
    for path in ("/", "/api/v1/health", "/api/v1/nope"):
        headers = site.get(path).headers
        assert "frame-ancestors 'none'" in headers["content-security-policy"]
        assert headers["x-content-type-options"] == "nosniff"
        assert "max-age" in headers["strict-transport-security"]


def test_api_docs_are_hidden_online(site):
    assert "Vitamin Rush</title>" in site.get("/docs").text and site.get("/openapi.json").text.startswith("<title>")


def test_api_docs_are_shown_in_development(client):
    assert "swagger" in client.get("/docs").text.lower()
    assert "content-security-policy" not in client.get("/api/v1/health").headers
