"""Sarvam AI provider: STT, TTS, translate, LLM (ARCHITECTURE section 3). STUB.

Endpoints (verified 28 Nov 2026; details in research_notes voice_stack_apis.md):
- Base URL https://api.sarvam.ai, header `api-subscription-key: <SARVAM_API_KEY>`.
- STT       POST /speech-to-text         model `saaras:v4`, multipart `file`, `language_code`
- TTS       POST /text-to-speech         `text`, `target_language_code`, `speaker` (e.g. `ishita`),
                                         `model` `bulbul:v3`; returns `{"audios": [base64 wav]}`; <= 2,500 chars
- Translate POST /translate              model `mayura:v1`
- LLM       POST /v1/chat/completions    model `sarvam-105b-conversations`; set `reasoning_effort`
Language codes: ta -> "ta-IN", hi -> "hi-IN", en -> "en-IN".
Use `httpx.AsyncClient` with `timeout`; raise `ProviderError` on failure.
"""

from __future__ import annotations

from typing import Any

from ..config import LLM_TIMEOUT_S
from ..models import Language

BASE_URL = "https://api.sarvam.ai"
LANGUAGE_CODES: dict[str, str] = {"ta": "ta-IN", "hi": "hi-IN", "en": "en-IN"}


class SarvamProvider:
    """Implements STTProvider, TTSProvider, TranslateProvider and LLMProvider."""

    name = "sarvam"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    async def transcribe(
        self,
        audio: bytes,
        language: Language,
        *,
        filename: str = "audio.webm",
        content_type: str = "audio/webm",
        timeout: float = LLM_TIMEOUT_S,
    ) -> str:
        raise NotImplementedError("SarvamProvider.transcribe (ARCHITECTURE section 3)")

    async def synthesize(self, text: str, language: Language, *, timeout: float = 10.0) -> bytes:
        raise NotImplementedError("SarvamProvider.synthesize (ARCHITECTURE section 3)")

    async def translate(
        self, text: str, src: Language, tgt: Language, *, timeout: float = LLM_TIMEOUT_S
    ) -> str:
        raise NotImplementedError("SarvamProvider.translate (ARCHITECTURE section 3)")

    async def complete_json(
        self,
        system: str,
        user: str,
        *,
        schema: dict[str, Any] | None = None,
        timeout: float = LLM_TIMEOUT_S,
    ) -> dict[str, Any]:
        raise NotImplementedError("SarvamProvider.complete_json (ARCHITECTURE section 3)")

    async def complete_text(self, system: str, user: str, *, timeout: float = LLM_TIMEOUT_S) -> str:
        raise NotImplementedError("SarvamProvider.complete_text (ARCHITECTURE section 3)")
