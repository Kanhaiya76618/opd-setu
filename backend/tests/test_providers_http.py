"""Cloud providers against a mocked httpx transport (no network): request shapes, parsing,
failure -> ProviderError, keys never in errors, and the keyed API paths with fallbacks."""

from __future__ import annotations

from conftest import doctor_headers, staff_login, triage_to

import asyncio
import base64
import io
import json
import wave
from collections.abc import Callable, Iterator
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.providers import base, piper
from app.providers.base import ProviderError
from app.providers.gemini import GeminiProvider
from app.providers.openai_llm import OpenAIProvider
from app.providers.registry import ProviderRegistry
from app.providers.sarvam import SarvamProvider

KEY = "test-secret-key-123"


def wav_bytes(frames: int = 800) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(22050)
        w.writeframes(b"\x00\x01" * frames)
    return buf.getvalue()


@pytest.fixture
def mock_http() -> Iterator[Callable[[Callable[[httpx.Request], httpx.Response]], list[httpx.Request]]]:
    def install(handler: Callable[[httpx.Request], httpx.Response]) -> list[httpx.Request]:
        seen: list[httpx.Request] = []

        def wrapped(request: httpx.Request) -> httpx.Response:
            seen.append(request)
            return handler(request)

        base.set_transport(httpx.MockTransport(wrapped))
        return seen

    yield install
    base.set_transport(None)


def run(coro):
    return asyncio.run(coro)


def test_sarvam_stt(mock_http) -> None:
    seen = mock_http(lambda r: httpx.Response(200, json={"transcript": " வணக்கம் "}))
    text = run(SarvamProvider(KEY).transcribe(b"abc", "ta"))
    assert text == "வணக்கம்"
    req = seen[0]
    assert req.url == "https://api.sarvam.ai/speech-to-text"
    assert req.headers["api-subscription-key"] == KEY and "authorization" not in req.headers
    body = req.read()
    assert b"saaras:v4" in body and b"ta-IN" in body


def test_sarvam_tts_uses_language_code_and_ishita(mock_http) -> None:
    audio = base64.b64encode(wav_bytes()).decode()
    seen = mock_http(lambda r: httpx.Response(200, json={"request_id": "x", "audios": [audio]}))
    out = run(SarvamProvider(KEY).synthesize("வணக்கம்", "ta"))
    assert out[:4] == b"RIFF"
    payload = json.loads(seen[0].read())
    assert payload["language_code"] == "ta-IN" and "target_language_code" not in payload
    assert (payload["speaker"], payload["model"]) == ("ishita", "bulbul:v3")


def test_sarvam_tts_chunks_long_text(mock_http) -> None:
    audio = base64.b64encode(wav_bytes(100)).decode()
    seen = mock_http(lambda r: httpx.Response(200, json={"audios": [audio]}))
    out = run(SarvamProvider(KEY).synthesize("இது ஒரு வாக்கியம். " * 300, "ta"))
    assert len(seen) >= 2 and all(len(json.loads(r.read())["text"]) <= 2500 for r in seen)
    with wave.open(io.BytesIO(out)) as w:
        assert w.getnframes() == 100 * len(seen)


def test_sarvam_translate_and_chat(mock_http) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/translate":
            return httpx.Response(200, json={"translated_text": "Take one tablet."})
        return httpx.Response(200, json={"choices": [{"message": {
            "content": "<think>x</think>```json\n{\"department\": \"dental\"}\n```"}}]})

    seen = mock_http(handler)
    sarvam = SarvamProvider(KEY)
    assert run(sarvam.translate("ஒரு மாத்திரை", "ta", "en")) == "Take one tablet."
    assert json.loads(seen[0].read())["model"] == "mayura:v1"
    data = run(sarvam.complete_json("route", "pal vali", schema={"required": ["department"]}))
    assert data == {"department": "dental"}
    chat = json.loads(seen[1].read())
    assert chat["model"] == "sarvam-105b-conversations"
    assert "reasoning_effort" in chat and chat["reasoning_effort"] is None


def test_gemini_generate_content_json(mock_http) -> None:
    seen = mock_http(lambda r: httpx.Response(200, json={"candidates": [{"content": {"parts": [
        {"text": "{\"ok\": true}"}]}}]}))
    assert run(GeminiProvider(KEY).complete_json("sys", "user")) == {"ok": True}
    req = seen[0]
    assert req.url.path.endswith("/models/gemini-3.5-flash-lite:generateContent")
    assert req.headers["x-goog-api-key"] == KEY and KEY not in str(req.url)
    body = json.loads(req.read())
    assert body["generationConfig"]["responseMimeType"] == "application/json"
    assert body["systemInstruction"]["parts"][0]["text"].startswith("sys")


def test_openai_json_mode(mock_http) -> None:
    seen = mock_http(lambda r: httpx.Response(200, json={"choices": [{"message": {
        "content": "{\"a\": 1}"}}]}))
    assert run(OpenAIProvider(KEY).complete_json("sys", "user")) == {"a": 1}
    body = json.loads(seen[0].read())
    assert body["response_format"] == {"type": "json_object"}
    assert body["reasoning_effort"] == "none" and "temperature" not in body
    assert seen[0].headers["authorization"] == f"Bearer {KEY}"


def test_failures_raise_provider_error_without_key(mock_http) -> None:
    mock_http(lambda r: httpx.Response(401, json={"error": {"message": "Invalid API key"}}))
    with pytest.raises(ProviderError) as info:
        run(SarvamProvider(KEY).translate("x", "ta", "en"))
    assert "401" in str(info.value) and KEY not in str(info.value)

    def timeout(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    mock_http(timeout)
    with pytest.raises(ProviderError, match="timed out"):
        run(GeminiProvider(KEY).complete_text("s", "u", timeout=0.1))
    mock_http(lambda r: httpx.Response(200, json={"choices": [{"message": {"content": "no json"}}]}))
    with pytest.raises(ProviderError, match="JSON"):
        run(OpenAIProvider(KEY).complete_json("s", "u"))


# --------------------------------------------------------------------------- keyed API paths


@pytest.fixture
def sarvam_client(tmp_path: Path) -> Iterator[TestClient]:
    settings = Settings.from_env({"DATA_DIR": str(tmp_path), "SARVAM_API_KEY": KEY})
    with TestClient(create_app(settings, ProviderRegistry(settings, piper_available=False))) as c:
        staff_login(c)
        yield c


def test_keyed_status_stt_tts_interpret(mock_http, sarvam_client: TestClient) -> None:
    audio = base64.b64encode(wav_bytes()).decode()

    def handler(request: httpx.Request) -> httpx.Response:
        return {
            "/speech-to-text": httpx.Response(200, json={"transcript": "பல் வலி"}),
            "/text-to-speech": httpx.Response(200, json={"audios": [audio]}),
            "/translate": httpx.Response(200, json={"translated_text": "ஒரு மாத்திரை."}),
        }[request.url.path]

    mock_http(handler)
    status = sarvam_client.get("/api/status").json()["providers"]
    assert (status["stt"], status["tts"], status["translate"], status["llm"]) == (
        "sarvam", "sarvam", "sarvam", "sarvam")
    stt = sarvam_client.post("/api/stt", files={"file": ("a.webm", b"x" * 10, "audio/webm")},
                             data={"language": "ta"})
    assert stt.json() == {"text": "பல் வலி", "provider": "sarvam"}
    tts = sarvam_client.post("/api/tts", json={"text": "வணக்கம்", "language": "ta"})
    assert tts.status_code == 200 and tts.headers["content-type"] == "audio/wav"
    assert tts.headers["x-tts-provider"] == "sarvam"
    again = sarvam_client.post("/api/tts", json={"text": "வணக்கம்", "language": "ta"})
    assert again.headers["x-tts-cache"] == "hit"
    sid = sarvam_client.post("/api/sessions", json={"demo": True, "language": "ta"}).json()["id"]
    triage_to(sid, "dental")
    out = sarvam_client.post(f"/api/consult/{sid}/interpret", headers=doctor_headers(sarvam_client, "dental"),
                             json={"text": "Take one tablet.", "from_lang": "en", "to_lang": "ta"})
    assert out.json() == {"text": "ஒரு மாத்திரை.", "provider": "sarvam"}


def test_stt_provider_failure_is_502(mock_http, sarvam_client: TestClient) -> None:
    mock_http(lambda r: httpx.Response(500, json={"error": {"message": "down"}}))
    r = sarvam_client.post("/api/stt", files={"file": ("a.webm", b"x", "audio/webm")},
                           data={"language": "hi"})
    assert r.status_code == 502 and r.json()["error"] == "stt_failed"


def test_tts_falls_back_from_sarvam_to_piper(mock_http, tmp_path: Path, monkeypatch) -> None:
    voices = tmp_path / "voices"
    voices.mkdir()
    (voices / "ta_IN-google-medium.onnx").write_bytes(b"model")
    (voices / "ta_IN-google-medium.onnx.json").write_text("{}")
    monkeypatch.setattr(piper, "_synthesize_sync", lambda path, text: wav_bytes())
    mock_http(lambda r: httpx.Response(429, json={"error": {"message": "rate limited"}}))
    settings = Settings(data_dir=tmp_path, sarvam_api_key=KEY, piper_voices_dir=voices)
    registry = ProviderRegistry(settings, piper_available=True)
    with TestClient(create_app(settings, registry)) as client:
        staff_login(client)
        r = client.post("/api/tts", json={"text": "வணக்கம் பாட்டி", "language": "ta"})
        assert r.status_code == 200 and r.headers["x-tts-provider"] == "piper"
        trace = client.get("/api/trace").json()
        assert [e["action"] for e in trace if e["agent"] == "SpeechService"] == ["tts_failed", "tts"]
        hi = client.post("/api/tts", json={"text": "नमस्ते", "language": "hi"})
        assert hi.status_code == 503 and hi.json()["error"] == "tts_unavailable"


def test_piper_only_without_keys(tmp_path: Path, monkeypatch) -> None:
    voices = tmp_path / "v"
    voices.mkdir()
    (voices / "hi_IN-priyamvada-medium.onnx").write_bytes(b"m")
    (voices / "hi_IN-priyamvada-medium.onnx.json").write_text("{}")
    monkeypatch.setattr(piper, "_synthesize_sync", lambda path, text: wav_bytes())
    settings = Settings(data_dir=tmp_path, piper_voices_dir=voices)
    with TestClient(create_app(settings, ProviderRegistry(settings, piper_available=True))) as c:
        staff_login(c)
        assert c.get("/api/status").json()["providers"]["tts"] == "piper"
        r = c.post("/api/tts", json={"text": "नमस्ते", "language": "hi"})
        assert r.status_code == 200 and r.content[:4] == b"RIFF"
        assert c.post("/api/tts", json={"text": "hello", "language": "en"}).status_code == 503
