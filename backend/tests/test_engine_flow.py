"""Engine + API flow with small fake clinical agents (works whether or not the real
agents have landed): kiosk session to a token, read-back correction, red-flag path,
per-day token numbers, doctor call, plan -> teach-back, evidence clips, consent rules,
WebSocket broadcasts and the rehearsed sample scripts."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from conftest import doctor_headers
from fastapi.testclient import TestClient

from app.agents import followup, intake, redflags, summary, teachback, triage
from app.models import (
    DoctorSummary,
    IntakeDelta,
    Prompt,
    Question,
    RedFlag,
    TeachBack,
    Triage,
)

# --------------------------------------------------------------------------- fakes


async def fake_check(ctx, text, intake_):
    ctx.trace("RedFlagGate", "check", text[:20], "fake")
    low = text.lower()
    if "chest pain" in low or "நெஞ்சு வலி" in text:
        return [RedFlag(code="chest_pain", label_en="Chest pain", label_native="நெஞ்சு வலி",
                        matched="chest pain")]
    return []


async def fake_extract(ctx, text, lang):
    delta = IntakeDelta()
    low = text.lower()
    if "fever" in low or "காய்ச்சல்" in text:
        delta.symptoms.append("fever")
    if "tooth" in low or "दाँत" in text:
        delta.symptoms.append("toothache")
    if "metformin" in low:
        delta.medicines.append("metformin")
    ctx.trace("IntakeAgent", "extract", text[:20], delta.model_dump(exclude_defaults=True))
    return delta


ORDER = [("duration", "duration_days"), ("severity", "severity_1to5"),
         ("medicines", "medicines"), ("allergies", "allergies")]


async def fake_next_question(ctx, intake_, dept, asked):
    for qid, field in ORDER:
        if qid in asked or (field == "duration_days" and intake_.duration_days is not None):
            continue
        return Question(id=qid, field=field, prompt=Prompt(text_native=f"q:{qid}", text_en=f"q:{qid}"))
    return None


async def fake_route(ctx, intake_):
    dept = "dental" if "toothache" in intake_.symptoms else "general"
    ctx.trace("TriageAgent", "route", "", dept)
    return Triage(department=dept, confidence=0.9, reasons=["fake rule"], decided_by="rules")


async def fake_summary(ctx, session):
    return DoctorSummary(session_id=session.id, token=session.token.token if session.token else "",
                         department=session.token.department if session.token else "general",
                         summary_en=f"fake summary for {session.intake.name}", fields=session.intake,
                         transcript_native=session.intake.transcript_native)


async def fake_instructions(ctx, plan, lang):
    return ("native: take in the morning and at night", "Take in the morning and at night after food.")


async def fake_teachback(ctx, answer, plan, lang):
    passed = "morning" in answer.lower() and "night" in answer.lower()
    return TeachBack(passed=passed, attempts=1, mismatches=[] if passed else ["timing"])


@pytest.fixture
def fakes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(redflags, "check", fake_check)
    monkeypatch.setattr(intake, "extract", fake_extract)
    monkeypatch.setattr(followup, "next_question", fake_next_question)
    monkeypatch.setattr(triage, "route", fake_route)
    monkeypatch.setattr(summary, "doctor_summary", fake_summary)
    monkeypatch.setattr(teachback, "instructions", fake_instructions)
    monkeypatch.setattr(teachback, "check", fake_teachback)


@pytest.fixture
def app_client(fakes: None, bare_client: TestClient) -> Iterator[TestClient]:
    yield bare_client


def say(client: TestClient, sid: str, text: str, source: str = "typed") -> dict[str, Any]:
    response = client.post(f"/api/sessions/{sid}/utterance", json={"text": text, "source": source})
    assert response.status_code == 200, response.text
    return response.json()


def new_session(client: TestClient, language: str = "en") -> str:
    response = client.post("/api/sessions", json={"demo": True, "language": language, "channel": "kiosk"})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["stage"] == "consent" and body["prompt"]["expects"] == "yes_no"
    return body["id"]


def run_to_token(client: TestClient, complaint: str = "I have fever") -> dict[str, Any]:
    sid = new_session(client)
    assert say(client, sid, "yes")["session"]["stage"] == "name"
    s = say(client, sid, "My name is Asha, 72 years")["session"]
    assert (s["stage"], s["intake"]["name"], s["intake"]["age"]) == ("complaint", "Asha", 72)
    s = say(client, sid, complaint)["session"]
    while s["stage"] == "followups":
        qid = s["intake"]["extra"]["current_question"]["id"]
        answer = {"duration": "two days", "severity": "three", "medicines": "metformin",
                  "allergies": "no"}[qid]
        s = say(client, sid, answer)["session"]
    assert s["stage"] == "readback"
    turn = say(client, sid, "yes")
    assert turn["trace"], "every turn returns its trace events"
    return turn["session"]


# --------------------------------------------------------------------------- tests


def test_kiosk_session_reaches_token(app_client: TestClient) -> None:
    sid = new_session(app_client)
    say(app_client, sid, "yes")
    say(app_client, sid, "My name is Asha, 72 years")
    s = say(app_client, sid, "I have fever")["session"]
    asked = []
    while s["stage"] == "followups":
        qid = s["intake"]["extra"]["current_question"]["id"]
        asked.append(qid)
        s = say(app_client, sid, {"duration": "two days", "severity": "three",
                                  "medicines": "metformin", "allergies": "no"}[qid])["session"]
    assert asked == ["duration", "severity", "medicines", "allergies"]
    intake_ = s["intake"]
    assert (intake_["duration_days"], intake_["severity_1to5"]) == (2, 3)
    assert intake_["medicines"] == ["metformin"]
    assert "allergies" in intake_["extra"]["none_fields"]
    assert s["stage"] == "readback" and "no allergies" in s["prompt"]["text_en"]

    # Voice correction at read-back: "no, four days"
    s = say(app_client, sid, "no, four days")["session"]
    assert s["stage"] == "readback" and s["intake"]["duration_days"] == 4
    assert s["prompt"]["text_en"].startswith("OK, I have corrected it.")
    assert s["intake"]["extra"]["corrections"][0]["field"] == "duration_days"

    s = say(app_client, sid, "yes")["session"]
    assert s["stage"] == "token"
    assert s["token"]["token"] == "GM-001" and s["token"]["room"] == "Room 1"
    queue = app_client.get("/api/queue").json()
    assert [(q["token"], q["session_id"], q["summary_en"]) for q in queue] == [
        ("GM-001", sid, "fake summary for Asha")
    ]
    assert app_client.get(f"/api/sessions/{sid}").json()["stage"] == "token"
    trace = app_client.get("/api/trace", params={"session_id": sid}).json()
    agents = {e["agent"] for e in trace}
    assert {"Orchestrator", "RedFlagGate", "IntakeAgent", "TriageAgent"} <= agents
    assert all(e["latency_ms"] >= 0 for e in trace)


def test_token_numbers_per_department(app_client: TestClient) -> None:
    assert run_to_token(app_client)["token"]["token"] == "GM-001"
    assert run_to_token(app_client, "my tooth hurts")["token"]["token"] == "DN-001"
    assert run_to_token(app_client)["token"]["token"] == "GM-002"
    dental = app_client.get("/api/queue", params={"department": "dental"}).json()
    assert [q["token"] for q in dental] == ["DN-001"]


def test_red_flag_goes_to_emergency_not_queue(app_client: TestClient) -> None:
    sid = new_session(app_client)
    say(app_client, sid, "yes")
    say(app_client, sid, "I am Ravi, 58 years")
    with app_client.websocket_connect("/ws/hospital") as ws:
        s = say(app_client, sid, "I have chest pain since morning")["session"]
        alert = next(m for m in (ws.receive_json() for _ in range(30)) if m["type"] == "redflag.alert")
    assert s["stage"] == "emergency" and s["prompt"]["expects"] == "none"
    assert "Counter 1" in s["prompt"]["text_en"]
    assert s["triage"]["red_flags"][0]["code"] == "chest_pain"
    assert s["token"] is None and app_client.get("/api/queue").json() == []
    card = alert["data"]["card"]
    assert set(card) == {"what", "since", "who"}
    assert "Chest pain" in card["what"] and "Ravi" in card["who"] and "58" in card["who"]
    alerts = app_client.get("/api/alerts").json()
    assert alerts[0]["session_id"] == sid and alerts[0]["card"] == card
    # Further utterances keep the emergency screen.
    assert say(app_client, sid, "ok")["session"]["stage"] == "emergency"


def test_red_flag_at_consent_needs_no_consent(app_client: TestClient) -> None:
    sid = new_session(app_client, "ta")
    s = say(app_client, sid, "நெஞ்சு வலி")["session"]
    assert s["stage"] == "emergency"


def test_red_flag_fallback_when_gate_agent_crashes(bare_client: TestClient, monkeypatch) -> None:
    async def broken(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(redflags, "check", broken)
    sid = new_session(bare_client, "ta")
    s = say(bare_client, sid, "நெஞ்சு வலிக்குது")["session"]
    assert s["stage"] == "emergency"
    trace = bare_client.get("/api/trace", params={"session_id": sid}).json()
    assert any(e["action"] == "check_failed" for e in trace)


def test_consent_buttons_and_decline(app_client: TestClient) -> None:
    for lang, yes in (("ta", "சரி"), ("hi", "हाँ"), ("en", "yes")):
        sid = new_session(app_client, lang)
        assert say(app_client, sid, yes)["session"]["stage"] == "name"
    sid = new_session(app_client, "hi")
    s = say(app_client, sid, "नहीं")["session"]
    assert s["stage"] == "done" and s["intake"]["transcript_native"] == []
    sid = new_session(app_client, "ta")
    s = say(app_client, sid, "ம்ம்")["session"]
    assert s["stage"] == "consent" and s["prompt"]["text_en"].startswith("Sorry")


def test_stop_withdraws_and_deletes(app_client: TestClient) -> None:
    sid = new_session(app_client)
    say(app_client, sid, "yes")
    say(app_client, sid, "My name is Asha")
    s = say(app_client, sid, "stop")["session"]
    assert s["stage"] == "done" and s["intake"]["name"] is None
    assert s["intake"]["transcript_native"] == []


def test_call_token_plan_and_teachback(app_client: TestClient) -> None:
    s = run_to_token(app_client)
    sid, token = s["id"], s["token"]["token"]
    doc = doctor_headers(app_client, s["token"]["department"])
    assert app_client.post(f"/api/queue/{token}/call").json()["error"] == "doctor_only"  # desk token
    with app_client.websocket_connect("/ws/hospital") as ws:
        called = app_client.post(f"/api/queue/{token}/call", headers=doc)
        msg = next(m for m in (ws.receive_json() for _ in range(30)) if m["type"] == "token.called")
    assert called.status_code == 200 and called.json()["status"] == "called"
    assert msg["data"]["token"] == token and set(msg["data"]["announcements"]) == {"ta", "hi", "en"}
    assert "G M 1" in msg["data"]["announcements"]["en"]
    s = app_client.get(f"/api/sessions/{sid}").json()
    assert s["stage"] == "consult" and s["token"]["status"] == "called"

    summary_ = app_client.get(f"/api/patients/{sid}/summary", headers=doc).json()
    assert summary_["summary_en"] == "fake summary for Asha"

    plan = {"items": [{"medicine": "Paracetamol", "dose": "500 mg", "morning": True,
                       "night": True, "food": "after", "days": 3}]}
    response = app_client.post(f"/api/consult/{sid}/plan", json=plan, headers=doc)
    assert response.status_code == 200
    assert response.json()["approved_by"] == {"id": "dr-meena", "name": "Dr. Meena Raman"}
    assert response.json()["instructions_en"].startswith("Take in the morning")
    s = app_client.get(f"/api/sessions/{sid}").json()
    assert s["stage"] == "teachback" and s["instructions_native"]
    assert s["approved_by"] == {"id": "dr-meena", "name": "Dr. Meena Raman"}
    assert app_client.get("/api/queue").json()[0]["status"] == "done"

    s = say(app_client, sid, "only at night")["session"]
    assert s["stage"] == "teachback" and s["teachback"] == {"passed": False, "attempts": 1,
                                                           "mismatches": ["timing"]}
    assert app_client.get("/api/queue").json()[0]["needs_review"] is True
    s = say(app_client, sid, "morning and night after food")["session"]
    assert s["stage"] == "done" and s["teachback"]["passed"] is True
    assert s["teachback"]["attempts"] == 2


def test_evidence_clips_need_consent_and_map_to_fields(app_client: TestClient) -> None:
    sid = new_session(app_client)
    audio = {"file": ("turn.webm", b"\x1aE\xdf\xa3fake-webm", "audio/webm")}
    refused = app_client.post(f"/api/sessions/{sid}/audio", files=audio, data={"turn": "0"})
    assert refused.status_code == 409 and refused.json()["error"] == "consent_required"
    say(app_client, sid, "yes")
    say(app_client, sid, "My name is Asha")
    s = say(app_client, sid, "I have fever")["session"]           # turn 2
    s = say(app_client, sid, "two days")["session"]               # turn 3: duration
    turn = len(s["intake"]["transcript_native"]) - 1
    clip = app_client.post(f"/api/sessions/{sid}/audio", files=audio, data={"turn": str(turn)})
    assert clip.status_code == 200, clip.text
    clip_id = clip.json()["clip_id"]
    extra = app_client.get(f"/api/sessions/{sid}").json()["intake"]["extra"]
    assert extra["clip_ids"][turn] == clip_id
    assert len(extra["clip_ids"]) == len(s["intake"]["transcript_native"])
    assert extra["clips"]["duration"] == clip_id
    served = app_client.get(f"/api/clips/{clip_id}")
    assert served.status_code == 200 and served.content.startswith(b"\x1aE")
    assert app_client.get("/api/clips/../etc").status_code == 404


def test_websocket_queue_updated_on_token(app_client: TestClient) -> None:
    with app_client.websocket_connect("/ws/hospital") as ws:
        s = run_to_token(app_client)
        types = []
        for _ in range(80):
            msg = ws.receive_json()
            types.append(msg["type"])
            if msg["type"] == "queue.updated":
                break
    assert "trace" in types and msg["data"]["token"] == s["token"]["token"]


def test_samples_are_rehearsed_and_run_to_the_end(app_client: TestClient) -> None:
    samples = {s["id"]: s for s in app_client.get("/api/samples").json()}
    assert set(samples) == {"paati", "toothache_hi", "chestpain_ta"}
    paati = samples["paati"]
    assert paati["language"] == "ta"
    # duration was in the complaint, so the fake planner asks severity, medicines, allergies
    assert paati["utterances"][3:6] == ["மூணு.", "சுகர் மாத்திரை சாப்பிடறேன், மெட்ஃபார்மின்.",
                                         "அலர்ஜி எதுவும் இல்லை."]
    assert "இல்லை, நாலு நாள்." in paati["utterances"]
    sid = new_session(app_client, "ta")
    for text in paati["utterances"]:
        s = say(app_client, sid, text, "sample")["session"]
        if s["stage"] == "token":
            break
    assert s["stage"] == "token" and s["intake"]["age"] == 72
    assert s["intake"]["duration_days"] == 4  # corrected from 2 by "illa, naalu naal"
    assert s["intake"]["name"] == "லட்சுமி"
    chest = samples["chestpain_ta"]["utterances"]
    sid = new_session(app_client, "ta")
    for text in chest:
        s = say(app_client, sid, text, "sample")["session"]
    assert s["stage"] == "emergency" and len(chest) == 3
    tooth = samples["toothache_hi"]["utterances"]
    sid = new_session(app_client, "hi")
    for text in tooth:
        s = say(app_client, sid, text, "sample")["session"]
        if s["stage"] == "token":
            break
    assert s["token"]["token"].startswith("DN-")


def test_unknown_session_and_empty_text(app_client: TestClient) -> None:
    assert app_client.get("/api/sessions/nope").status_code == 404
    sid = new_session(app_client)
    bad = app_client.post(f"/api/sessions/{sid}/utterance", json={"text": "  ", "source": "typed"})
    assert bad.status_code == 400 and bad.json()["error"] == "empty_utterance"
