"""Infrastructure tests: provider selection, trace storage, data dir fallback, WebSocket hub."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app import db
from app.config import Settings, clean_key
from app.models import Intake, Prompt, Session
from app.orchestrator.trace import AgentContext
from app.providers.registry import ProviderRegistry, find_piper_voices


def _registry(**env: str) -> ProviderRegistry:
    return ProviderRegistry(Settings.from_env(env), piper_available=False)


def test_registry_no_keys() -> None:
    providers = _registry().status().providers
    assert (providers.stt, providers.tts, providers.translate, providers.llm) == (
        "browser",
        "browser",
        "none",
        "rules",
    )


def test_registry_with_keys() -> None:
    reg = _registry(SARVAM_API_KEY="s-123", GEMINI_API_KEY="g-123")
    providers = reg.status().providers
    assert providers.stt == "sarvam"
    assert providers.tts == "sarvam"
    assert providers.translate == "sarvam"
    assert providers.llm == "gemini"  # auto order: gemini > openai > sarvam
    assert reg.status().keys.model_dump() == {"sarvam": True, "gemini": True, "openai": False}


def test_registry_llm_provider_override() -> None:
    both = _registry(SARVAM_API_KEY="s", GEMINI_API_KEY="g", LLM_PROVIDER="sarvam")
    assert both.llm_name == "sarvam"
    assert _registry(GEMINI_API_KEY="g", LLM_PROVIDER="openai").llm_name == "rules"  # no openai key
    assert _registry(GEMINI_API_KEY="g", LLM_PROVIDER="rules").llm_name == "rules"
    assert _registry(OPENAI_API_KEY="o", LLM_PROVIDER="bogus").llm_name == "openai"  # -> auto
    assert _registry(OPENAI_API_KEY="o").translate_name == "openai"


def test_placeholder_keys_count_as_unset() -> None:
    assert clean_key("your-sarvam-api-key") == ""
    assert clean_key("  ") == ""
    assert clean_key(None) == ""
    assert clean_key(" real-key ") == "real-key"
    assert _registry(SARVAM_API_KEY="your-sarvam-api-key").keys["sarvam"] is False


def test_piper_voice_discovery(tmp_path: Path) -> None:
    (tmp_path / "ta_IN-google-medium.onnx").write_bytes(b"x")
    (tmp_path / "ta_IN-google-medium.onnx.json").write_text("{}")
    (tmp_path / "hi_IN-priyamvada-medium.onnx").write_bytes(b"x")  # no .json -> ignored
    voices = find_piper_voices(tmp_path)
    assert set(voices) == {"ta"}
    reg = ProviderRegistry(Settings(piper_voices_dir=tmp_path), piper_available=True)
    assert reg.tts_name == "piper"
    assert reg.tts_name_for("ta") == "piper"
    assert reg.tts_name_for("hi") == "browser"


def test_trace_is_stored_and_served(client: TestClient) -> None:
    session = Session(
        id="test-session",
        language="ta",
        stage="consent",
        prompt=Prompt(text_native="சரியா?", text_en="Is that OK?", expects="yes_no"),
        intake=Intake(),
    )
    ctx = AgentContext(session=session, providers=_registry())
    event = ctx.trace("RedFlagGate", "check", "pal vali", "no flags", "rules", "rules", 1.234)
    assert event.session_id == "test-session"
    assert event.latency_ms == 1.2
    assert ctx.events == [event]

    AgentContext(session=None, providers=_registry()).trace("Desk", "noop")

    scoped = client.get("/api/trace", params={"session_id": "test-session"}).json()
    assert [e["agent"] for e in scoped] == ["RedFlagGate"]
    assert scoped[0]["input_summary"] == "pal vali"
    everything = client.get("/api/trace").json()
    assert {e["agent"] for e in everything} >= {"RedFlagGate", "Desk"}


def test_data_dir_falls_back_when_not_writable(tmp_path: Path) -> None:
    blocker = tmp_path / "not-a-dir"
    blocker.write_text("file, not a directory")
    chosen = db.resolve_data_dir(blocker / "data")
    assert chosen != blocker / "data"
    assert chosen.is_dir()


def test_websocket_receives_published_events(client: TestClient) -> None:
    from app.api.ws import hub

    with client.websocket_connect("/ws/hospital") as websocket:
        client.portal.call(hub.broadcast, "token.called", {"token": "DN-001"})
        message = websocket.receive_json()
    assert message == {"type": "token.called", "data": {"token": "DN-001"}}
