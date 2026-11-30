"""Patient login (mobile, no OTP), visit history, desk PIN, role-gated staff routes, emergency
refs, alert acknowledgement and persistent-storage migrations."""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pytest
from conftest import doctor_headers, triage_to
from fastapi.testclient import TestClient

from app import db

DOCTOR_ONLY = [
    ("get", "/api/patients/{sid}/summary", None),
    ("post", "/api/consult/{sid}/interpret", {"text": "hello", "from_lang": "en", "to_lang": "en"}),
    ("post", "/api/consult/{sid}/plan", {"items": []}),
    ("post", "/api/queue/GM-001/call", None),
]
DESK_ONLY = [
    ("get", "/api/alerts", None),
    ("post", "/api/alerts/{sid}/ack", None),
    ("get", "/api/civic/grievances", None),
    ("get", "/api/trace", None),
    ("get", "/api/counters", None),
    ("get", "/api/counters/1", None),
    ("post", "/api/counters/1/release", None),
]
DEMO = {"demo": True, "language": "en"}


def login(client: TestClient, mobile: str = "9876543210", name: str = "Kanhaiya") -> dict:
    response = client.post("/api/patients/login", json={"mobile": mobile, "name": name})
    assert response.status_code == 200, response.text
    return response.json()


def staff(client: TestClient) -> dict[str, str]:
    return {"X-Staff-Token": client.post("/api/staff/login", json={"pin": "2468"}).json()["token"]}


def say(client: TestClient, sid: str, text: str) -> dict:
    return client.post(f"/api/sessions/{sid}/utterance", json={"text": text, "source": "typed"}).json()["session"]


# --------------------------------------------------------------------------- patients


@pytest.mark.parametrize("mobile", ["9876543210", "+919876543210", "+91 98765 43210", "09876543210", "919876543210"])
def test_login_accepts_indian_mobiles_and_masks(guest_client: TestClient, mobile: str) -> None:
    body = login(guest_client, mobile)
    assert body["patient"]["mobile_masked"] == "******3210"
    assert body["patient"]["name"] == "Kanhaiya" and body["patient"]["id"] and body["patient"]["created_at"]
    assert len(body["token"]) >= 43 and re.fullmatch(r"[A-Za-z0-9_-]+", body["token"])
    assert "9876543210" not in str(body)


@pytest.mark.parametrize("mobile", ["12345", "5876543210", "98765432101", "abcdefghij", ""])
def test_login_rejects_bad_mobiles(guest_client: TestClient, mobile: str) -> None:
    response = guest_client.post("/api/patients/login", json={"mobile": mobile, "name": "X"})
    assert response.status_code == 422 and response.json()["error"] == "invalid_mobile"


def test_same_mobile_is_same_patient_and_number_is_stored_for_callback(guest_client: TestClient) -> None:
    a = login(guest_client, "9876543210", "Kanhaiya")
    b = login(guest_client, "+91 9876543210", "Kanhaiya Mehta")
    assert a["patient"]["id"] == b["patient"]["id"] and a["token"] != b["token"]
    row = db.get_patient(a["patient"]["id"])
    assert row["mobile"] == "9876543210" and row["name"] == "Kanhaiya Mehta"


def test_me_and_logout(guest_client: TestClient) -> None:
    assert guest_client.get("/api/patients/me").status_code == 401
    assert guest_client.get("/api/patients/me", headers={"X-Patient-Token": "nope"}).status_code == 401
    token = login(guest_client)["token"]
    me = guest_client.get("/api/patients/me", headers={"X-Patient-Token": token})
    assert me.status_code == 200 and me.json()["visits"] == []
    out = guest_client.post("/api/patients/logout", headers={"X-Patient-Token": token})
    assert out.status_code == 200 and out.json() == {"ok": True}
    assert guest_client.get("/api/patients/me", headers={"X-Patient-Token": token}).status_code == 401


def test_signed_in_session_skips_name_and_appears_in_history(guest_client: TestClient) -> None:
    token = login(guest_client, name="Kanhaiya")["token"]
    h = {"X-Patient-Token": token}
    sid = guest_client.post("/api/sessions", json={"language": "en"}, headers=h).json()["id"]
    s = say(guest_client, sid, "yes")
    assert s["stage"] == "complaint" and s["intake"]["name"] == "Kanhaiya"
    for text in ("I have a tooth pain", "3 days", "4", "none", "none"):
        s = say(guest_client, sid, text)
    while s["stage"] == "followups":
        s = say(guest_client, sid, "no")
    s = say(guest_client, sid, "yes")
    assert s["stage"] == "token"
    second = guest_client.post("/api/sessions", json={"language": "hi"}, headers=h).json()["id"]
    visits = guest_client.get("/api/patients/me", headers=h).json()["visits"]
    assert [v["session_id"] for v in visits] == [second, sid]  # newest first
    v = visits[1]
    assert v["token"] == s["token"]["token"] and v["department"] == "dental" and v["room"]
    assert v["summary_en"] and v["red_flags"] == [] and v["emergency_ref"] is None
    assert set(v) == {"session_id", "created_at", "stage", "department", "token", "room", "red_flags",
                      "emergency_ref", "summary_en", "instructions_native", "instructions_en",
                      "teachback_passed", "approved_by_name"}


def test_demo_session_keeps_the_name_stage(guest_client: TestClient) -> None:
    created = guest_client.post("/api/sessions", json=DEMO).json()
    assert created["intake"]["extra"]["demo"] is True
    assert say(guest_client, created["id"], "yes")["stage"] == "name"
    bad = guest_client.post("/api/sessions", json=DEMO, headers={"X-Patient-Token": "x"}).json()
    assert say(guest_client, bad["id"], "yes")["stage"] == "name"


# --------------------------------------------------------------------------- staff


def test_staff_login(guest_client: TestClient) -> None:
    wrong = guest_client.post("/api/staff/login", json={"pin": "0000"})
    assert wrong.status_code == 401 and wrong.json()["error"] == "invalid_pin"
    ok = guest_client.post("/api/staff/login", json={"pin": "2468"})  # no role = desk (old clients)
    assert ok.status_code == 200 and ok.json()["token"] and ok.json()["expires_at"].endswith("Z")
    assert ok.json()["role"] == "desk" and ok.json()["doctor"] is None
    desk = guest_client.post("/api/staff/login", json={"role": "desk", "pin": "2468"}).json()
    me = guest_client.get("/api/staff/me", headers={"X-Staff-Token": desk["token"]}).json()
    assert me == {"role": "desk", "doctor": None}
    assert guest_client.get("/api/staff/me").json()["error"] == "staff_login_required"


@pytest.mark.parametrize(("method", "path", "body"), DOCTOR_ONLY + DESK_ONLY)
def test_staff_routes_need_the_right_role(guest_client: TestClient, method: str, path: str, body: dict | None) -> None:
    sid = guest_client.post("/api/sessions", json=DEMO).json()["id"]
    triage_to(sid, "general")
    url = path.format(sid=sid)
    kwargs = {"json": body} if body is not None else {}
    for headers in ({}, {"X-Staff-Token": "forged"}):
        response = getattr(guest_client, method)(url, headers=headers, **kwargs)
        assert response.status_code == 401 and response.json()["error"] == "staff_login_required", url
    doctor_route = (method, path, body) in DOCTOR_ONLY
    right, wrong = (doctor_headers(guest_client), staff(guest_client))
    if not doctor_route:
        right, wrong = wrong, right
    response = getattr(guest_client, method)(url, headers=wrong, **kwargs)
    assert response.status_code == 403, url
    assert response.json()["error"] == ("doctor_only" if doctor_route else "desk_only"), url
    response = getattr(guest_client, method)(url, headers=right, **kwargs)
    assert response.status_code not in (401, 403), (url, response.text)


def test_patient_session_needs_login_unless_demo(guest_client: TestClient) -> None:
    for headers in ({}, {"X-Patient-Token": "forged"}):
        response = guest_client.post("/api/sessions", json={"language": "en"}, headers=headers)
        assert response.status_code == 401 and response.json()["error"] == "patient_login_required"
    token = login(guest_client)["token"]
    ok = guest_client.post("/api/sessions", json={"language": "en"}, headers={"X-Patient-Token": token})
    assert ok.status_code == 200 and "demo" not in ok.json()["intake"]["extra"]
    demo = guest_client.post("/api/sessions", json={"language": "ta", "demo": True})
    assert demo.status_code == 200 and demo.json()["intake"]["extra"]["demo"] is True
    sample = next(s for s in guest_client.get("/api/samples").json() if s["id"] == "paati")
    s = demo.json()
    for text in sample["utterances"]:
        s = guest_client.post(f"/api/sessions/{s['id']}/utterance", json={"text": text, "source": "sample"}).json()["session"]
    assert s["stage"] == "token"


def test_open_routes_stay_open(guest_client: TestClient) -> None:
    sid = guest_client.post("/api/sessions", json=DEMO).json()["id"]
    for url in ("/api/health", "/api/status", "/api/samples", f"/api/sessions/{sid}", "/api/queue",
                f"/api/trace?session_id={sid}"):
        assert guest_client.get(url).status_code == 200, url
    assert guest_client.post("/api/civic/eligibility", json={"answers": {}}).status_code == 200


def test_public_queue_shows_initials_only(guest_client: TestClient) -> None:
    sid = guest_client.post("/api/sessions", json=DEMO).json()["id"]
    for text in ("yes", "My name is Asha Devi", "I have a tooth pain", "3 days", "4", "none", "none"):
        s = say(guest_client, sid, text)
    while s["stage"] == "followups":
        s = say(guest_client, sid, "no")
    assert say(guest_client, sid, "yes")["stage"] == "token"
    public = guest_client.get("/api/queue").json()
    assert public[0]["patient_name"] == "A. D." and public[0]["summary_en"] is None
    assert guest_client.get("/api/queue", headers=staff(guest_client)).json()[0]["patient_name"] == "Asha Devi"


# --------------------------------------------------------------------------- emergency handoff


def test_emergency_ref_alert_and_ack(guest_client: TestClient) -> None:
    token = login(guest_client)["token"]
    h = {"X-Patient-Token": token}
    refs = []
    for n in (1, 2):
        sid = guest_client.post("/api/sessions", json={"language": "hi"}, headers=h).json()["id"]
        with guest_client.websocket_connect("/ws/hospital") as ws:
            s = say(guest_client, sid, "मुझे सीने में दर्द है")
            msg = next(m for m in (ws.receive_json() for _ in range(30)) if m["type"] == "redflag.alert")
        assert s["stage"] == "emergency"
        assert re.fullmatch(r"EM-\d{8}-\d{3}", s["emergency_ref"])
        assert s["emergency_ref"] in s["prompt"]["text_native"] and f"Counter {n}" in s["prompt"]["text_en"]
        assert s["emergency_counter"] == n and s["emergency_wait_position"] is None
        assert msg["data"]["counter"] == n
        assert "do not need to repeat" in s["prompt"]["text_en"]
        assert msg["data"]["emergency_ref"] == s["emergency_ref"]
        assert "mobile_masked" not in msg["data"] and "9876543210" not in str(msg)
        refs.append(s["emergency_ref"])
    assert int(refs[1][-3:]) == int(refs[0][-3:]) + 1  # per-day counter

    sh = staff(guest_client)
    alert = guest_client.get("/api/alerts", headers=sh).json()[0]
    assert alert["session_id"] == sid and alert["emergency_ref"] == refs[1]
    assert alert["mobile_masked"] == "******3210" and alert["transcript_native"] == ["मुझे सीने में दर्द है"]
    assert alert["ack_at"] is None
    acked = guest_client.post(f"/api/alerts/{sid}/ack", headers=sh).json()
    assert acked["ack_at"] and guest_client.get("/api/alerts", headers=sh).json()[0]["ack_at"] == acked["ack_at"]
    assert guest_client.post("/api/alerts/nope/ack", headers=sh).status_code == 404

    visits = guest_client.get("/api/patients/me", headers=h).json()["visits"]
    assert visits[0]["emergency_ref"] == refs[1] and visits[0]["red_flags"][0]["code"] == "chest_pain"


# --------------------------------------------------------------------------- storage


def test_old_database_is_migrated_in_place(tmp_path: Path) -> None:
    path = tmp_path / db.DB_FILENAME
    conn = sqlite3.connect(path)
    conn.executescript(
        "CREATE TABLE sessions (id TEXT PRIMARY KEY, data TEXT NOT NULL, created_at TEXT NOT NULL,"
        " updated_at TEXT NOT NULL);"
        "CREATE TABLE alerts (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, session_id TEXT,"
        " data TEXT NOT NULL);"
        "INSERT INTO alerts (ts, session_id, data) VALUES ('t', 's1', '{\"session_id\": \"s1\"}');"
    )
    conn.commit()
    conn.close()
    try:
        assert db.init_db(tmp_path) == path
        db.init_db(tmp_path)  # idempotent
        with db.connection() as c:
            assert "patient_id" in {r[1] for r in c.execute("PRAGMA table_info(sessions)")}
            assert "ack_at" in {r[1] for r in c.execute("PRAGMA table_info(alerts)")}
        assert db.list_alerts()[0]["session_id"] == "s1"  # old rows kept
        assert db.ack_alert("s1", "2026-11-30T00:00:00Z")["ack_at"]
    finally:
        db.close_db()


def test_clips_live_in_the_data_dir(client: TestClient, settings) -> None:
    assert db.data_dir() == Path(settings.data_dir)
