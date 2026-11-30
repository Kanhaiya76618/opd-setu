"""Aadhaar numbers and OTPs a patient volunteers must never be stored, summarised or traced."""

from __future__ import annotations

import json

from conftest import doctor_headers
from fastapi.testclient import TestClient

from app.privacy import scrub

SECRET = "my aadhaar is 1234 5678 9012 and OTP 482913"
LEAKS = ("1234 5678 9012", "123456789012", "1234-5678-9012", "482913")

ANSWERS = {
    "consent": "yes",
    "name": "My name is Ravi, I am 40 years old.",
    "complaint": f"Fever for three days. {SECRET}",
    "followups": "No.",
    "readback": "yes",
}


def _assert_clean(blob: str, where: str) -> None:
    for leak in LEAKS:
        assert leak not in blob, f"{leak!r} leaked into {where}"


def test_scrub_replaces_aadhaar_and_otp() -> None:
    out = scrub(SECRET)
    _assert_clean(out, "scrub output")
    assert "[ID number removed]" in out
    assert "[OTP removed]" in out
    assert scrub("fever for 3 days, call 9876543210") == "fever for 3 days, call 9876543210"


def test_intake_never_stores_aadhaar_or_otp(client: TestClient) -> None:
    session = client.post("/api/sessions", json={"demo": True, "language": "en", "channel": "kiosk"}).json()
    sid = session["id"]

    turns = 0
    while session["stage"] in ANSWERS and session.get("token") is None and turns < 15:
        res = client.post(f"/api/sessions/{sid}/utterance",
                          json={"text": ANSWERS[session["stage"]], "source": "typed"})
        assert res.status_code == 200, res.text
        body = res.json()
        _assert_clean(json.dumps(body, ensure_ascii=False), "turn result")
        session = body["session"]
        turns += 1

    assert session.get("token") is not None, f"no token after {turns} turns: {session['stage']}"

    stored = client.get(f"/api/sessions/{sid}").json()
    blob = json.dumps(stored, ensure_ascii=False)
    _assert_clean(blob, "stored session")
    assert "[ID number removed]" in blob

    summary = client.get(f"/api/patients/{sid}/summary",
                         headers=doctor_headers(client, session["token"]["department"]))
    assert summary.status_code == 200, summary.text
    _assert_clean(summary.text, "doctor summary")

    trace = client.get("/api/trace", params={"session_id": sid})
    assert trace.status_code == 200
    assert trace.json(), "expected trace events for the session"
    _assert_clean(trace.text, "agent trace")
