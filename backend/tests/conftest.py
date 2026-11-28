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


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings.from_env({"DATA_DIR": str(tmp_path)})


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    """App with no keys (Piper voices as found on disk)."""
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def bare_client(settings: Settings) -> Iterator[TestClient]:
    """App with no keys AND no Piper: every key-backed service is unavailable."""
    registry = ProviderRegistry(settings, piper_available=False)
    with TestClient(create_app(settings, registry)) as test_client:
        yield test_client
