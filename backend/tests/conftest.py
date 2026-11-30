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


def staff_login(client: TestClient) -> TestClient:
    """Sign the test client in as staff (default PIN) so doctor/desk routes work."""
    response = client.post("/api/staff/login", json={"pin": "2468"})
    assert response.status_code == 200, response.text
    client.headers["X-Staff-Token"] = response.json()["token"]
    return client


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
