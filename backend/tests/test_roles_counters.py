"""Doctor / desk roles, patient-login-only sessions (except labelled demos), and collision-free
emergency counters with a FIFO waitlist."""

from __future__ import annotations

import asyncio
import threading
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from conftest import DOCTOR_FOR, DOCTOR_PINS, doctor_headers, staff_login
from fastapi.testclient import TestClient

from app import auth, db
from app.config import Settings
from app.main import create_app
from app.orchestrator import engine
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


def emergency(client: TestClient, headers: dict[str, str] | None = None) -> dict:
    """A red flag at the very first answer (no consent needed)."""
    body = {"language": "en"} if headers else {"language": "en", "demo": True}
    sid = client.post("/api/sessions", json=body, headers=headers or {}).json()["id"]
    s = say(client, sid, "I have chest pain")
    assert s["stage"] == "emergency"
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
    for url in ("/api/alerts", "/api/civic/grievances", "/api/trace", "/api/counters"):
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


# --------------------------------------------------------------------------- C. counters


def test_three_counters_then_waitlist_then_release(guest_client: TestClient, desk: dict[str, str]) -> None:
    signed_in = {"X-Patient-Token": patient_token(guest_client)}
    with guest_client.websocket_connect("/ws/hospital") as ws:
        first = emergency(guest_client, signed_in)
        events = []
        while len(events) < 2:
            message = ws.receive_json()
            if message["type"] != "trace":
                events.append(message)
    assert [e["type"] for e in events] == ["redflag.alert", "counter.updated"]
    alert, update = events[0]["data"], events[1]["data"]
    assert alert["counter"] == 1 and alert["emergency_ref"] == first["emergency_ref"]
    assert update["waitlist_count"] == 0 and update["counters"][0]["session_id"] == first["id"]
    assert "mobile_masked" not in str(events) and "transcript_native" not in str(events)

    others = [emergency(guest_client) for _ in range(3)]
    sessions = [first, *others]
    assert [s["emergency_counter"] for s in sessions] == [1, 2, 3, None]
    for s in sessions[:3]:
        assert f"Go to Counter {s['emergency_counter']} now" in s["prompt"]["text_en"]
        assert s["emergency_ref"] in s["prompt"]["text_en"] and s["emergency_wait_position"] is None
    fourth = sessions[3]
    assert fourth["emergency_wait_position"] == 1
    assert fourth["prompt"]["text_en"].startswith("Stay where you are. Emergency staff are coming to you now.")
    assert fourth["emergency_ref"] in fourth["prompt"]["text_en"] and "queue" not in fourth["prompt"]["text_en"]
    assert "Counter" not in fourth["prompt"]["text_en"]
    alerts = guest_client.get("/api/alerts", headers=desk).json()  # the alarm sounds for all four
    assert [a["session_id"] for a in alerts] == [s["id"] for s in reversed(sessions)]
    assert alerts[0]["counter"] is None and alerts[0]["wait_position"] == 1

    board = guest_client.get("/api/counters", headers=desk).json()
    assert [(c["id"], c["status"], c["session_id"]) for c in board["counters"]] == [
        (1, "busy", first["id"]), (2, "busy", others[0]["id"]), (3, "busy", others[1]["id"])]
    c1 = board["counters"][0]
    assert set(c1) == {"id", "status", "session_id", "assigned_at", "emergency_ref", "patient_name", "age",
                       "mobile_masked", "card", "red_flags", "transcript_native"}
    assert c1["mobile_masked"] == "******3210" and c1["patient_name"] == "Kanhaiya"
    assert c1["emergency_ref"] == first["emergency_ref"] and c1["red_flags"][0]["code"] == "chest_pain"
    assert c1["transcript_native"] == ["I have chest pain"] and "Counter 1" in c1["card"]["who"]
    assert board["waitlist"] == [{"position": 1, "session_id": fourth["id"], "emergency_ref": fourth["emergency_ref"],
                                  "patient_name": None, "since_ts": board["waitlist"][0]["since_ts"]}]
    detail = guest_client.get("/api/counters/1", headers=desk).json()
    assert detail["session_id"] == first["id"] and detail["language"] == "en" and detail["ack_at"] is None
    assert guest_client.get("/api/counters/9", headers=desk).status_code == 404

    with guest_client.websocket_connect("/ws/hospital") as ws:
        released = guest_client.post("/api/counters/2/release", headers=desk)
        update = next(m for m in (ws.receive_json() for _ in range(10)) if m["type"] == "counter.updated")["data"]
    assert released.status_code == 200
    body = released.json()
    assert body["id"] == 2 and body["status"] == "busy" and body["session_id"] == fourth["id"]
    assert body["emergency_ref"] == fourth["emergency_ref"] and "Counter 2" in body["card"]["who"]
    assert update["waitlist_count"] == 0 and update["counters"][1]["session_id"] == fourth["id"]

    s4 = guest_client.get(f"/api/sessions/{fourth['id']}").json()
    assert s4["emergency_counter"] == 2 and s4["emergency_wait_position"] is None
    assert s4["prompt"]["text_en"].startswith("Go to Counter 2 now. Show this number")
    assert "do not need to repeat" in s4["prompt"]["text_en"] and fourth["emergency_ref"] in s4["prompt"]["text_native"]
    acked = {a["session_id"]: a for a in guest_client.get("/api/alerts", headers=desk).json()}
    assert acked[others[0]["id"]]["ack_at"] and acked[fourth["id"]]["ack_at"] is None
    assert acked[fourth["id"]]["counter"] == 2
    assert guest_client.get("/api/counters", headers=desk).json()["waitlist"] == []

    # Nobody waiting: a released counter is simply free, and the next emergency takes the lowest.
    free = guest_client.post("/api/counters/1/release", headers=desk).json()
    assert free["status"] == "free" and free["session_id"] is None and free["emergency_ref"] is None
    assert emergency(guest_client)["emergency_counter"] == 1


def test_waitlist_moves_up_in_fifo_order(guest_client: TestClient, desk: dict[str, str]) -> None:
    sessions = [emergency(guest_client) for _ in range(6)]
    assert [s["emergency_counter"] for s in sessions] == [1, 2, 3, None, None, None]
    assert [s["emergency_wait_position"] for s in sessions[3:]] == [1, 2, 3]
    guest_client.post("/api/counters/3/release", headers=desk)
    guest_client.post("/api/counters/1/release", headers=desk)
    got = [guest_client.get(f"/api/sessions/{s['id']}").json() for s in sessions[3:]]
    assert [(g["emergency_counter"], g["emergency_wait_position"]) for g in got] == [(3, None), (1, None), (None, 1)]
    stored = db.get_session(sessions[5]["id"])
    assert stored is not None and stored.emergency_wait_position == 1  # saved, not just reconciled


def _check_no_double_assignment(client: TestClient, desk: dict[str, str], sids: list[str]) -> None:
    board = client.get("/api/counters", headers=desk).json()
    busy = [c["session_id"] for c in board["counters"] if c["status"] == "busy"]
    assert len(busy) == 3 and len(set(busy)) == 3 and set(busy) <= set(sids)
    waiting = board["waitlist"]
    assert [w["position"] for w in waiting] == [1, 2, 3]
    assert set(busy).isdisjoint(w["session_id"] for w in waiting)
    assert set(busy) | {w["session_id"] for w in waiting} == set(sids)
    sessions = {sid: client.get(f"/api/sessions/{sid}").json() for sid in sids}
    assert sorted(s["emergency_counter"] for s in sessions.values() if s["emergency_counter"]) == [1, 2, 3]
    refs = [s["emergency_ref"] for s in sessions.values()]
    assert len(set(refs)) == 6
    # FIFO: references are handed out in the same transaction as the counter, so the waitlist
    # order follows the reference order and every waiting patient came after every seated one.
    waiting_refs = [w["emergency_ref"] for w in waiting]
    assert waiting_refs == sorted(waiting_refs)
    assert min(waiting_refs) > max(sessions[sid]["emergency_ref"] for sid in busy)
    for w in waiting:
        assert sessions[w["session_id"]]["emergency_wait_position"] == w["position"]


def test_concurrent_emergencies_over_http_threads(guest_client: TestClient, desk: dict[str, str]) -> None:
    sids = [guest_client.post("/api/sessions", json={"language": "en", "demo": True}).json()["id"] for _ in range(6)]
    barrier = threading.Barrier(len(sids))

    def fire(sid: str) -> dict:
        barrier.wait()
        return guest_client.post(f"/api/sessions/{sid}/utterance",
                                 json={"text": "chest pain, I can't breathe", "source": "typed"}).json()["session"]

    with ThreadPoolExecutor(max_workers=len(sids)) as pool:
        results = list(pool.map(fire, sids))
    assert all(r["stage"] == "emergency" for r in results)
    _check_no_double_assignment(guest_client, desk, sids)


def test_concurrent_emergencies_with_asyncio_gather(guest_client: TestClient, desk: dict[str, str]) -> None:
    sids = [guest_client.post("/api/sessions", json={"language": "hi", "demo": True}).json()["id"] for _ in range(6)]
    registry = guest_client.app.state.registry  # type: ignore[attr-defined]

    async def fire_all() -> list:
        return await asyncio.gather(*(engine.handle_utterance(sid, "मुझे सीने में दर्द है", "typed", registry=registry)
                                      for sid in sids))

    results = asyncio.run(fire_all())
    assert all(r.session.stage == "emergency" for r in results)
    _check_no_double_assignment(guest_client, desk, sids)


def test_allocation_is_atomic_across_os_threads(guest_client: TestClient) -> None:
    """24 threads allocate at once straight against SQLite: 3 seats, 21 in FIFO order."""
    n = 24
    barrier = threading.Barrier(n)
    results: dict[str, tuple] = {}

    def grab(i: int) -> None:
        barrier.wait()
        results[f"t{i:02d}"] = db.allocate_emergency(f"t{i:02d}", None, auth.now_iso())

    threads = [threading.Thread(target=grab, args=(i,)) for i in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    seated = {sid: r[1] for sid, r in results.items() if r[1] is not None}
    assert sorted(seated.values()) == [1, 2, 3]
    positions = sorted(r[2] for r in results.values() if r[1] is None)
    assert positions == list(range(1, n - 2))
    assert len({r[0] for r in results.values()}) == n  # unique references
    order = [w["session_id"] for w in db.list_waitlist()]
    assert [results[sid][0] for sid in order] == sorted(results[sid][0] for sid in order)
    assert db.allocate_emergency("t00", None, auth.now_iso())[1:] == results["t00"][1:]  # idempotent
    with db.connection() as conn:
        dupes = conn.execute("SELECT session_id, COUNT(*) FROM counters WHERE session_id IS NOT NULL"
                             " GROUP BY session_id HAVING COUNT(*) > 1").fetchall()
    assert dupes == []


@pytest.fixture
def five_counter_client(tmp_path: Path) -> Iterator[TestClient]:
    settings = Settings.from_env({"DATA_DIR": str(tmp_path), "EMERGENCY_COUNTERS": "5"})
    with TestClient(create_app(settings, ProviderRegistry(settings, piper_available=False))) as c:
        yield staff_login(c)


def test_emergency_counters_env(five_counter_client: TestClient) -> None:
    assert [c["id"] for c in five_counter_client.get("/api/counters").json()["counters"]] == [1, 2, 3, 4, 5]
    assert [emergency(five_counter_client)["emergency_counter"] for _ in range(6)] == [1, 2, 3, 4, 5, None]
    assert Settings.from_env({"EMERGENCY_COUNTERS": "x"}).emergency_counters == 3
    assert Settings.from_env({}).emergency_counters == 3


def test_counters_need_the_desk(guest_client: TestClient) -> None:
    assert guest_client.get("/api/counters").json()["error"] == "staff_login_required"
    doc = doctor_headers(guest_client, "general")
    for method, url in (("get", "/api/counters"), ("get", "/api/counters/1"), ("post", "/api/counters/1/release")):
        response = getattr(guest_client, method)(url, headers=doc)
        assert response.status_code == 403 and response.json()["error"] == "desk_only"


def test_old_counters_table_becomes_sequences(tmp_path: Path) -> None:
    import sqlite3

    path = tmp_path / db.DB_FILENAME
    conn = sqlite3.connect(path)
    conn.executescript("CREATE TABLE counters (day TEXT NOT NULL, name TEXT NOT NULL, value INTEGER NOT NULL,"
                       " PRIMARY KEY (day, name));")
    conn.execute("INSERT INTO counters VALUES (?, 'emergency', 41)", (db.today(),))
    conn.commit()
    conn.close()
    try:
        db.init_db(tmp_path)
        assert db.next_emergency_ref().endswith("-042")  # today's numbering continues
        assert [c["id"] for c in db.list_counters()] == [1, 2, 3]
    finally:
        db.close_db()


def test_doctor_ids_cover_every_department() -> None:
    assert sorted(DOCTOR_FOR) == sorted(d for _, d in SEEDED.values())
