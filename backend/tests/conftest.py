"""Test setup: no network, no keys, a throwaway database. Runs before `app` is imported."""

from __future__ import annotations

import os
import tempfile
from collections.abc import Iterator
from pathlib import Path

os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="opd-setu-test-")
for _var in ("SARVAM_API_KEY", "GEMINI_API_KEY", "OPENAI_API_KEY", "LLM_PROVIDER"):
    os.environ.pop(_var, None)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402
from app.providers.registry import ProviderRegistry  # noqa: E402


DOCTOR_PINS = {"dr-meena": "1111", "dr-arjun": "2222", "dr-farah": "3333", "dr-ravi": "4444",
               "dr-lakshmi": "5555", "dr-sanjay": "6666", "dr-anita": "7777", "dr-priya": "8888"}
DOCTOR_FOR = {"general": "dr-meena", "paeds": "dr-arjun", "ent": "dr-farah", "dental": "dr-ravi",
              "eye": "dr-lakshmi", "derm": "dr-sanjay", "ortho": "dr-anita", "obg": "dr-priya"}


def staff_login(client: TestClient) -> TestClient:
    """Sign the test client in as the desk (default desk PIN, no role) so desk routes work."""
    response = client.post("/api/staff/login", json={"pin": "2468"})
    assert response.status_code == 200, response.text
    client.headers["X-Staff-Token"] = response.json()["token"]
    return client


def doctor_headers(client: TestClient, department: str = "general") -> dict[str, str]:
    """`X-Staff-Token` of that department's seeded demo doctor (overrides the desk token)."""
    doctor_id = DOCTOR_FOR[department]
    response = client.post("/api/staff/login",
                           json={"role": "doctor", "doctor_id": doctor_id, "pin": DOCTOR_PINS[doctor_id]})
    assert response.status_code == 200, response.text
    return {"X-Staff-Token": response.json()["token"]}


def triage_to(session_id: str, department: str = "general") -> None:
    """Give a fresh test session a triage department so a doctor of that department may open it."""
    from app import db
    from app.models import Triage

    session = db.get_session(session_id)
    assert session is not None
    session.triage = Triage(department=department, confidence=1.0, decided_by="rules")  # type: ignore[arg-type]
    db.save_session(session)


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings.from_env({"DATA_DIR": str(tmp_path)})


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    """App with no keys (Piper voices as found on disk)."""
    with TestClient(create_app(settings)) as test_client:
        yield staff_login(test_client)


@pytest.fixture
def bare_client(settings: Settings) -> Iterator[TestClient]:
    """App with no keys AND no Piper: every key-backed service is unavailable."""
    registry = ProviderRegistry(settings, piper_available=False)
    with TestClient(create_app(settings, registry)) as test_client:
        yield staff_login(test_client)


@pytest.fixture
def guest_client(settings: Settings) -> Iterator[TestClient]:
    """No staff token: what a patient's phone or the public board sees."""
    registry = ProviderRegistry(settings, piper_available=False)
    with TestClient(create_app(settings, registry)) as test_client:
        yield test_client
