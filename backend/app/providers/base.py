"""Provider interfaces (ARCHITECTURE section 3: "Providers: Sarvam, Gemini, OpenAI, Rules").

Concrete providers live in sarvam.py, gemini.py, openai_llm.py, piper.py and rules.py;
`registry.py` decides at runtime which one serves each capability.

Rules for implementers:
- Every network call uses `timeout` (default `config.LLM_TIMEOUT_S` = 4 s) and raises
  `ProviderError` on failure so the caller can fall back to rules/templates.
- A missing key raises `KeyNotSet(service)` (re-exported here) -> HTTP 503 `key_not_set`.
- Never log API keys or full patient transcripts.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from ..config import LLM_TIMEOUT_S
from ..errors import KeyNotSet
from ..models import Language

__all__ = [
    "KeyNotSet",
    "LLMProvider",
    "ProviderError",
    "STTProvider",
    "TTSProvider",
    "TranslateProvider",
]


class ProviderError(Exception):
    """A provider call failed (network, timeout, bad response). Callers fall back."""

    def __init__(self, provider: str, message: str) -> None:
        super().__init__(f"{provider}: {message}")
        self.provider = provider


@runtime_checkable
class STTProvider(Protocol):
    name: str

    async def transcribe(
        self,
        audio: bytes,
        language: Language,
        *,
        filename: str = "audio.webm",
        content_type: str = "audio/webm",
        timeout: float = LLM_TIMEOUT_S,
    ) -> str:
        """Speech -> text in `language` (native script)."""
        ...


@runtime_checkable
class TTSProvider(Protocol):
    name: str

    async def synthesize(self, text: str, language: Language, *, timeout: float = 10.0) -> bytes:
        """Text -> WAV bytes (`audio/wav`)."""
        ...


@runtime_checkable
class TranslateProvider(Protocol):
    name: str

    async def translate(
        self, text: str, src: Language, tgt: Language, *, timeout: float = LLM_TIMEOUT_S
    ) -> str:
        ...


@runtime_checkable
class LLMProvider(Protocol):
    name: str

    async def complete_json(
        self,
        system: str,
        user: str,
        *,
        schema: dict[str, Any] | None = None,
        timeout: float = LLM_TIMEOUT_S,
    ) -> dict[str, Any]:
        """Return a parsed JSON object (validated against `schema` when given)."""
        ...

    async def complete_text(self, system: str, user: str, *, timeout: float = LLM_TIMEOUT_S) -> str:
        ...
