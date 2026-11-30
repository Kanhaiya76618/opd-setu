"""Doctor / desk roles and patient-login-only sessions (except labelled demos)."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import DOCTOR_FOR, DOCTOR_PINS, doctor_headers
from fastapi.testclient import TestClient

from app import db
from app.config import Settings
from app.main import create_app
from app.providers.registry import ProviderRegistry

SEEDED = {
    "dr-meena": ("Dr. Meena Raman", "general"), "dr-arjun": ("Dr. Arjun Pillai", "paeds"),
    "dr-farah": ("Dr. Farah Khan", "ent"), "dr-ravi": ("Dr. Ravi Kumar", "dental"),
    "dr-lakshmi": ("Dr. Lakshmi Iyer", "eye"), "dr-sanjay": ("Dr. Sanjay Gupta", "derm"),
    "dr-anita": ("Dr. Anita Das", "ortho"), "dr-priya": ("Dr. Priya Nair", "obg"),
}


@pytest.fixture
def desk(guest_client: TestClient) -> dict[str, str]:
    return {"X-Staff-Token": guest_client.post("/api/staff/login", json={"role": "desk", "pin": "2468"}).json()["token"]}


def say(client: TestClient, sid: str, text: str) -> dict:
    response = client.post(f"/api/sessions/{sid}/utterance", json={"text": text, "source": "typed"})
    assert response.status_code == 200, response.text
    return response.json()["session"]


def patient_token(client: TestClient, mobile: str = "9876543210", name: str = "Kanhaiya") -> str:
    return client.post("/api/patients/login", json={"mobile": mobile, "name": name}).json()["token"]


def to_token(client: TestClient, complaint: str, name: str, headers: dict[str, str] | None = None) -> dict:
    """Run a session to its OPD token (demo session unless patient headers are given)."""
    body = {"language": "en"} if headers else {"language": "en", "demo": True}
    sid = client.post("/api/sessions", json=body, headers=headers or {}).json()["id"]
    s = say(client, sid, "yes")
    if s["stage"] == "name":
        s = say(client, sid, f"My name is {name}, 40 years")
    s = say(client, sid, complaint)
    answers = {"duration_days": "3 days", "severity_1to5": "3", "medicines": "none", "allergies": "none"}
    while s["stage"] == "followups":
        field = s["intake"]["extra"]["current_question"]["field"]
        s = say(client, sid, answers.get(field, "no"))
    s = say(client, sid, "yes")
    assert s["stage"] == "token", s["stage"]
    return s



# --------------------------------------------------------------------------- A. roles


def test_doctors_list_is_open_and_has_no_pin(guest_client: TestClient) -> None:
    doctors = guest_client.get("/api/staff/doctors").json()
    assert {d["id"]: (d["name"], d["department"]) for d in doctors} == SEEDED
    for d in doctors:
        assert set(d) == {"id", "name", "department", "department_name", "room"}
    assert next(d for d in doctors if d["id"] == "dr-ravi")["department_name"] == "Dental"
    assert next(d for d in doctors if d["id"] == "dr-ravi")["room"] == "Room 4"
    text = guest_client.get("/api/staff/doctors").text.lower()
    assert "pin" not in text and "hash" not in text and "salt" not in text
    rows = [db.get_doctor(doctor_id) for doctor_id in SEEDED]  # stored as salted hashes only
    assert all(r["pin_hash"] not in DOCTOR_PINS.values() and len(r["pin_hash"]) == 64 for r in rows)
    assert len({r["pin_salt"] for r in rows}) == len(rows)


@pytest.mark.parametrize("doctor_id", list(SEEDED))
def test_each_seeded_doctor_logs_in_and_a_wrong_pin_is_401(guest_client: TestClient, doctor_id: str) -> None:
    wrong = guest_client.post("/api/staff/login", json={"role": "doctor", "doctor_id": doctor_id, "pin": "0000"})
    assert wrong.status_code == 401 and wrong.json()["error"] == "invalid_pin"
    other = next(pin for d, pin in DOCTOR_PINS.items() if d != doctor_id)  # someone else's PIN
    assert guest_client.post("/api/staff/login", json={"role": "doctor", "doctor_id": doctor_id,
                                                       "pin": other}).status_code == 401
    ok = guest_client.post("/api/staff/login",
                           json={"role": "doctor", "doctor_id": doctor_id, "pin": DOCTOR_PINS[doctor_id]})
    assert ok.status_code == 200, ok.text
    body = ok.json()
    name, department = SEEDED[doctor_id]
    assert body["role"] == "doctor" and body["expires_at"].endswith("Z")
    assert body["doctor"]["id"] == doctor_id and body["doctor"]["name"] == name
    assert body["doctor"]["department"] == department and body["doctor"]["room"].startswith("Room ")
    me = guest_client.get("/api/staff/me", headers={"X-Staff-Token": body["token"]}).json()
    assert me == {"role": "doctor", "doctor": body["doctor"]}


def test_unknown_doctor_and_desk_pin_as_doctor_are_401(guest_client: TestClient) -> None:
    for body in ({"role": "doctor", "doctor_id": "dr-nobody", "pin": "1111"},
                 {"role": "doctor", "pin": "1111"},
                 {"role": "doctor", "doctor_id": "dr-meena", "pin": "2468"},
                 {"role": "desk", "pin": "1111"}):
        response = guest_client.post("/api/staff/login", json=body)
        assert response.status_code == 401 and response.json()["error"] == "invalid_pin", body
    assert guest_client.post("/api/staff/login", json={"pin": "2468"}).json()["role"] == "desk"


def test_pin_env_overrides(tmp_path: Path) -> None:
    assert Settings.from_env({}).desk_pin == "2468"
    assert Settings.from_env({"STAFF_PIN": "1357"}).desk_pin == "1357"  # backward compatible
    assert Settings.from_env({"STAFF_PIN": "1357", "DESK_PIN": "9753"}).desk_pin == "9753"
    assert Settings.from_env({"DOCTOR_PINS": "dr-meena:1234, dr-ravi:9999,bad,x:"}).doctor_pins == {
        "dr-meena": "1234", "dr-ravi": "9999"}
    settings = Settings.from_env({"DATA_DIR": str(tmp_path), "DOCTOR_PINS": "dr-ravi:9999", "DESK_PIN": "1212"})
    app = create_app(settings, ProviderRegistry(settings, piper_available=False))
    with TestClient(app) as c:
        def login(body: dict) -> int:
            return c.post("/api/staff/login", json=body).status_code

        assert login({"role": "doctor", "doctor_id": "dr-ravi", "pin": "9999"}) == 200
        assert login({"role": "doctor", "doctor_id": "dr-ravi", "pin": "4444"}) == 401
        assert login({"role": "doctor", "doctor_id": "dr-meena", "pin": "1111"}) == 200
        assert login({"role": "desk", "pin": "1212"}) == 200
        assert login({"pin": "2468"}) == 401
    # An existing database keeps its doctors; a new override still applies on restart.
    settings = Settings.from_env({"DATA_DIR": str(tmp_path), "DOCTOR_PINS": "dr-ravi:4321"})
    with TestClient(create_app(settings, ProviderRegistry(settings, piper_available=False))) as c:
        assert c.post("/api/staff/login", json={"role": "doctor", "doctor_id": "dr-ravi",
                                                "pin": "4321"}).status_code == 200
        assert len(c.get("/api/staff/doctors").json()) == 8


def test_dental_doctor_sees_and_calls_only_dental(guest_client: TestClient, desk: dict[str, str]) -> None:
    h = {"X-Patient-Token": patient_token(guest_client, name="Asha Devi")}
    dental = to_token(guest_client, "I have a tooth pain", "Asha Devi", headers=h)
    general = to_token(guest_client, "I have fever and body ache", "Ravi Shankar")
    assert dental["token"]["department"] == "dental" and general["token"]["department"] == "general"
    ravi = doctor_headers(guest_client, "dental")

    queue = guest_client.get("/api/queue", headers=ravi).json()
    assert [q["token"] for q in queue] == [dental["token"]["token"]]
    assert queue[0]["patient_name"] == "Asha Devi" and queue[0]["summary_en"]
    # Asking for another department still returns only the doctor's own.
    assert guest_client.get("/api/queue?department=general", headers=ravi).json() == queue

    assert guest_client.get(f"/api/patients/{dental['id']}/summary", headers=ravi).status_code == 200
    called = guest_client.post(f"/api/queue/{dental['token']['token']}/call", headers=ravi)
    assert called.status_code == 200 and called.json()["status"] == "called"

    for method, url, body in (
        ("post", f"/api/queue/{general['token']['token']}/call", None),
        ("get", f"/api/patients/{general['id']}/summary", None),
        ("post", f"/api/consult/{general['id']}/interpret", {"text": "hi", "from_lang": "en", "to_lang": "en"}),
        ("post", f"/api/consult/{general['id']}/plan", {"items": [{"medicine": "X", "dose": "1", "days": 1}]}),
    ):
        response = getattr(guest_client, method)(url, headers=ravi, **({"json": body} if body else {}))
        assert response.status_code == 403 and response.json()["error"] == "wrong_department", url
    assert guest_client.get(f"/api/sessions/{general['id']}").json()["stage"] == "token"  # untouched

    # Desk on a doctor route, doctor on a desk route.
    response = guest_client.post(f"/api/queue/{general['token']['token']}/call", headers=desk)
    assert response.status_code == 403 and response.json()["error"] == "doctor_only"
    response = guest_client.get(f"/api/patients/{dental['id']}/summary", headers=desk)
    assert response.status_code == 403 and response.json()["error"] == "doctor_only"
    for url in ("/api/alerts", "/api/civic/grievances", "/api/trace"):
        response = guest_client.get(url, headers=ravi)
        assert response.status_code == 403 and response.json()["error"] == "desk_only", url

    # The plan records which (human) doctor approved it, on the session and in the visit history.
    plan = {"items": [{"medicine": "Paracetamol", "dose": "500 mg", "morning": True, "night": True,
                       "food": "after", "days": 3}]}
    response = guest_client.post(f"/api/consult/{dental['id']}/plan", json=plan, headers=ravi)
    assert response.status_code == 200 and response.json()["approved_by"] == {"id": "dr-ravi", "name": "Dr. Ravi Kumar"}
    s = guest_client.get(f"/api/sessions/{dental['id']}").json()
    assert s["approved_by"] == {"id": "dr-ravi", "name": "Dr. Ravi Kumar"} and s["stage"] == "teachback"
    visit = guest_client.get("/api/patients/me", headers=h).json()["visits"][0]
    assert visit["session_id"] == dental["id"] and visit["approved_by_name"] == "Dr. Ravi Kumar"


def test_queue_view_per_role(guest_client: TestClient, desk: dict[str, str]) -> None:
    dental = to_token(guest_client, "I have a tooth pain", "Asha Devi")
    general = to_token(guest_client, "I have fever and body ache", "Ravi Shankar")
    public = guest_client.get("/api/queue").json()
    assert {q["patient_name"] for q in public} == {"A. D.", "R. S."}
    assert all(q["summary_en"] is None for q in public)
    full = guest_client.get("/api/queue", headers=desk).json()
    assert {q["patient_name"] for q in full} == {"Asha Devi", "Ravi Shankar"} and all(q["summary_en"] for q in full)
    assert [q["token"] for q in guest_client.get("/api/queue?department=dental", headers=desk).json()] == [
        dental["token"]["token"]]
    meena = guest_client.get("/api/queue", headers=doctor_headers(guest_client, "general")).json()
    assert [q["token"] for q in meena] == [general["token"]["token"]] and meena[0]["patient_name"] == "Ravi Shankar"
    assert guest_client.get("/api/queue", headers=doctor_headers(guest_client, "eye")).json() == []
    assert guest_client.get("/api/queue", headers={"X-Staff-Token": "forged"}).json() == public


# --------------------------------------------------------------------------- B. patient login


def test_sessions_need_a_patient_token_unless_demo(guest_client: TestClient) -> None:
    response = guest_client.post("/api/sessions", json={"language": "hi"})
    assert response.status_code == 401 and response.json()["error"] == "patient_login_required"
    token = patient_token(guest_client)
    ok = guest_client.post("/api/sessions", json={"language": "hi"}, headers={"X-Patient-Token": token})
    assert ok.status_code == 200 and ok.json()["intake"]["name"] == "Kanhaiya"
    demo = guest_client.post("/api/sessions", json={"language": "hi", "demo": True})
    assert demo.status_code == 200 and demo.json()["intake"]["extra"]["demo"] is True
    assert demo.json()["intake"]["name"] is None  # never linked, even with a token
    linked = guest_client.post("/api/sessions", json={"language": "hi", "demo": True},
                               headers={"X-Patient-Token": token}).json()
    assert "patient_id" not in linked["intake"]["extra"]
    visits = guest_client.get("/api/patients/me", headers={"X-Patient-Token": token}).json()["visits"]
    assert [v["session_id"] for v in visits] == [ok.json()["id"]]


def test_doctor_ids_cover_every_department() -> None:
    assert sorted(DOCTOR_FOR) == sorted(d for _, d in SEEDED.values())
