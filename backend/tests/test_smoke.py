"""Smoke tests: the app starts with no keys and serves health, status and the SPA."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"ok": True}


def test_status_without_keys(client: TestClient) -> None:
    response = client.get("/api/status")
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"providers", "keys", "version"}
    assert body["keys"] == {"sarvam": False, "gemini": False, "openai": False}
    providers = body["providers"]
    assert providers["stt"] == "browser"
    assert providers["tts"] in ("piper", "browser")  # piper when the image bundles voices
    assert providers["translate"] == "none"
    assert providers["llm"] == "rules"
    assert isinstance(body["version"], str) and body["version"]


def test_status_without_piper(bare_client: TestClient) -> None:
    assert bare_client.get("/api/status").json()["providers"]["tts"] == "browser"


def test_spa_routes_return_html(client: TestClient) -> None:
    for path in ("/", "/kiosk", "/doctor", "/desk", "/board"):
        response = client.get(path)
        assert response.status_code == 200, path
        assert response.headers["content-type"].startswith("text/html"), path
        assert "OPD Setu" in response.text, path


def test_unknown_api_path_is_json_404(client: TestClient) -> None:
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert response.json()["error"] == "not_found"


def test_missing_key_is_503_key_not_set(bare_client: TestClient) -> None:
    response = bare_client.post("/api/tts", json={"text": "vanakkam", "language": "ta"})
    assert response.status_code == 503
    body = response.json()
    assert body["error"] == "key_not_set"
    assert body["service"] == "tts"


def test_validation_error_shape(client: TestClient) -> None:
    response = client.post("/api/sessions", json={"language": "fr"})
    assert response.status_code == 422
    assert response.json()["error"] == "validation_error"
