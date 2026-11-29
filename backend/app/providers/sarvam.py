"""Sarvam AI provider: STT, TTS, translate, LLM (ARCHITECTURE section 3).

Endpoints (verified 28 Nov 2026; docs/research/voice_stack_apis.md s.1-3):
- Base URL https://api.sarvam.ai, header `api-subscription-key: <SARVAM_API_KEY>` (only that
  header: Sarvam warns against also sending `Authorization`).
- STT       POST /speech-to-text       multipart `file`, `model`=saaras:v4, `language_code`; <=30 s
- TTS       POST /text-to-speech       JSON `text` (<=2,500 chars, chunked here), `language_code`
                                       (NOT target_language_code), `speaker`, `model`=bulbul:v3;
                                       returns {"audios": [base64 wav]}
- Translate POST /translate            `input` (<=1,000 chars, chunked here), `source_language_code`,
                                       `target_language_code`, `model`=mayura:v1, `mode`
- LLM       POST /v1/chat/completions  OpenAI-compatible, model sarvam-105b-conversations,
                                       `reasoning_effort` sent explicitly (null = off, the voice
                                       setting; the docs disagree on the default). JSON is parsed
                                       from the reply text: `response_format` support for this
                                       model is undocumented, and unsupported fields return 400.
Speakers (bulbul:v3): `ishita` is the documented female voice demoed in all 11 languages (used
for Tamil and English); `ritu` for Hindi. bulbul:v4-flash has only male Tamil personas.
"""

from __future__ import annotations

import base64
import binascii
from typing import Any

from ..config import LLM_TIMEOUT_S
from ..models import Language
from .base import (
    ProviderError,
    concat_wavs,
    extract_json,
    json_instruction,
    request_json,
    split_text,
    strip_reasoning,
)

BASE_URL = "https://api.sarvam.ai"
LANGUAGE_CODES: dict[str, str] = {"ta": "ta-IN", "hi": "hi-IN", "en": "en-IN"}

STT_MODEL = "saaras:v4"
TTS_MODEL = "bulbul:v3"
TTS_SPEAKERS: dict[str, str] = {"ta": "ishita", "hi": "ritu", "en": "ishita"}
TTS_MAX_CHARS = 2500
TRANSLATE_MODEL = "mayura:v1"
TRANSLATE_MAX_CHARS = 1000
LLM_MODEL = "sarvam-105b-conversations"
LLM_REASONING_EFFORT: str | None = None  # explicit: no reasoning (latency); see module doc
LLM_MAX_TOKENS = 1024


class SarvamProvider:
    """Implements STTProvider, TTSProvider, TranslateProvider and LLMProvider."""

    name = "sarvam"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    def _headers(self) -> dict[str, str]:
        return {"api-subscription-key": self.api_key}

    async def transcribe(
        self,
        audio: bytes,
        language: Language,
        *,
        filename: str = "audio.webm",
        content_type: str = "audio/webm",
        timeout: float = LLM_TIMEOUT_S,
    ) -> str:
        body = await request_json(
            self.name, "POST", f"{BASE_URL}/speech-to-text",
            headers=self._headers(), timeout=timeout,
            files={"file": (filename, audio, content_type.split(";")[0] or "audio/webm")},
            data={"model": STT_MODEL, "language_code": LANGUAGE_CODES[language]},
        )
        transcript = body.get("transcript") if isinstance(body, dict) else None
        if not isinstance(transcript, str):
            raise ProviderError(self.name, "no transcript in response")
        return transcript.strip()

    async def synthesize(self, text: str, language: Language, *, timeout: float = 10.0) -> bytes:
        parts: list[bytes] = []
        for chunk in split_text(text, TTS_MAX_CHARS):
            body = await request_json(
                self.name, "POST", f"{BASE_URL}/text-to-speech",
                headers=self._headers(), timeout=timeout,
                json_body={
                    "text": chunk,
                    "language_code": LANGUAGE_CODES[language],
                    "speaker": TTS_SPEAKERS[language],
                    "model": TTS_MODEL,
                    "output_audio_codec": "wav",
                },
            )
            audios = body.get("audios") if isinstance(body, dict) else None
            if not audios:
                raise ProviderError(self.name, "no audio in response")
            try:
                parts.append(base64.b64decode(audios[0]))
            except (binascii.Error, TypeError) as exc:
                raise ProviderError(self.name, "audio was not valid base64") from exc
        if not parts:
            raise ProviderError(self.name, "nothing to synthesize")
        try:
            return concat_wavs(parts)
        except Exception as exc:
            raise ProviderError(self.name, "could not join audio chunks") from exc

    async def translate(
        self, text: str, src: Language, tgt: Language, *, timeout: float = LLM_TIMEOUT_S
    ) -> str:
        if src == tgt:
            return text
        out: list[str] = []
        for chunk in split_text(text, TRANSLATE_MAX_CHARS):
            body = await request_json(
                self.name, "POST", f"{BASE_URL}/translate",
                headers=self._headers(), timeout=timeout,
                json_body={
                    "input": chunk,
                    "source_language_code": LANGUAGE_CODES[src],
                    "target_language_code": LANGUAGE_CODES[tgt],
                    "model": TRANSLATE_MODEL,
                    "mode": "formal" if tgt == "en" else "modern-colloquial",
                },
            )
            translated = body.get("translated_text") if isinstance(body, dict) else None
            if not isinstance(translated, str):
                raise ProviderError(self.name, "no translated_text in response")
            out.append(translated.strip())
        return " ".join(out)

    async def _chat(self, system: str, user: str, timeout: float) -> str:
        body = await request_json(
            self.name, "POST", f"{BASE_URL}/v1/chat/completions",
            headers=self._headers(), timeout=timeout,
            json_body={
                "model": LLM_MODEL,
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": user}],
                "temperature": 0.2,
                "max_tokens": LLM_MAX_TOKENS,
                "reasoning_effort": LLM_REASONING_EFFORT,
            },
        )
        try:
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(self.name, "unexpected chat response shape") from exc
        if not isinstance(content, str) or not content.strip():
            raise ProviderError(self.name, "empty chat reply")
        return strip_reasoning(content)

    async def complete_json(
        self,
        system: str,
        user: str,
        *,
        schema: dict[str, Any] | None = None,
        timeout: float = LLM_TIMEOUT_S,
    ) -> dict[str, Any]:
        reply = await self._chat(f"{system}\n\n{json_instruction(schema)}", user, timeout)
        return extract_json(reply, self.name, schema)

    async def complete_text(self, system: str, user: str, *, timeout: float = LLM_TIMEOUT_S) -> str:
        return await self._chat(system, user, timeout)
