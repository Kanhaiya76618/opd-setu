"""No-key behaviour: status says rules/browser, key-backed endpoints answer 503 key_not_set."""

from __future__ import annotations

from conftest import doctor_headers, triage_to
from fastapi.testclient import TestClient


def test_status_reports_no_keys(bare_client: TestClient) -> None:
    body = bare_client.get("/api/status").json()
    assert body["keys"] == {"sarvam": False, "gemini": False, "openai": False}
    assert body["providers"] == {"stt": "browser", "tts": "browser", "translate": "none",
                                 "llm": "rules"}


def test_stt_without_key_is_503(bare_client: TestClient) -> None:
    response = bare_client.post("/api/stt", files={"file": ("a.webm", b"xx", "audio/webm")},
                                data={"language": "ta"})
    assert response.status_code == 503
    assert response.json()["error"] == "key_not_set" and response.json()["service"] == "stt"


def test_tts_without_any_voice_is_503(bare_client: TestClient) -> None:
    response = bare_client.post("/api/tts", json={"text": "வணக்கம்", "language": "ta"})
    assert response.status_code == 503 and response.json()["service"] == "tts"


def test_interpret_without_key_is_503(bare_client: TestClient) -> None:
    sid = bare_client.post("/api/sessions", json={"demo": True, "language": "ta"}).json()["id"]
    triage_to(sid, "general")
    response = bare_client.post(f"/api/consult/{sid}/interpret", headers=doctor_headers(bare_client),
                                json={"text": "Take one tablet", "from_lang": "en", "to_lang": "ta"})
    assert response.status_code == 503
    assert response.json() == {"error": "key_not_set", "service": "translate",
                               "message": response.json()["message"]}
    trace = bare_client.get("/api/trace", params={"session_id": sid}).json()
    assert trace[-1]["agent"] == "InterpreterAgent" and trace[-1]["output_summary"] == "key not set"


def test_interpret_same_language_needs_no_key(bare_client: TestClient) -> None:
    sid = bare_client.post("/api/sessions", json={"demo": True, "language": "en"}).json()["id"]
    triage_to(sid, "general")
    response = bare_client.post(f"/api/consult/{sid}/interpret", headers=doctor_headers(bare_client),
                                json={"text": "Hello", "from_lang": "en", "to_lang": "en"})
    assert response.status_code == 200 and response.json()["text"] == "Hello"


def test_no_key_kiosk_flow_works_with_stub_or_real_agents(bare_client: TestClient) -> None:
    """Whatever state the clinical agents are in, the Paati sample reaches a token."""
    paati = next(s for s in bare_client.get("/api/samples").json() if s["id"] == "paati")
    sid = bare_client.post("/api/sessions", json={"demo": True, "language": "ta"}).json()["id"]
    stage = "consent"
    for text in paati["utterances"]:
        r = bare_client.post(f"/api/sessions/{sid}/utterance", json={"text": text, "source": "sample"})
        assert r.status_code == 200, r.text
        stage = r.json()["session"]["stage"]
        if stage in ("token", "emergency"):
            break
    assert stage == "token"
