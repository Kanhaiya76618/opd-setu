"""Google Gemini provider: LLM + translation (ARCHITECTURE section 3).

REST `generateContent` over httpx (no SDK): `POST .../v1beta/models/{model}:generateContent`
with the key in the `x-goog-api-key` header (never in the URL, so it cannot leak into logs),
`systemInstruction` + `contents`, and `generationConfig.responseMimeType = application/json`
for `complete_json`. Model `gemini-3.5-flash-lite`: stable, fast, thinking defaults to minimal
(checked 29 Nov 2026; gemini-2.5-flash is deprecated). No `thinkingConfig` is sent: setting it
on the wrong model generation is an error. Every call has a timeout and raises
`ProviderError` so callers fall back to rules.
"""

from __future__ import annotations

from typing import Any

from ..config import LLM_TIMEOUT_S
from ..models import Language
from .base import (
    LANGUAGE_NAMES,
    ProviderError,
    extract_json,
    json_instruction,
    request_json,
)

BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
MODEL = "gemini-3.5-flash-lite"

TRANSLATE_SYSTEM = (
    "Translate the user's text from {src} to {tgt} exactly, sentence by sentence. Add nothing, "
    "remove nothing, do not summarise or answer it. Output only the translation."
)


class GeminiProvider:
    """Implements LLMProvider and TranslateProvider."""

    name = "gemini"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    async def _generate(self, system: str, user: str, *, json_mode: bool, timeout: float) -> str:
        config: dict[str, Any] = {"temperature": 0.2}
        if json_mode:
            config["responseMimeType"] = "application/json"
        body = await request_json(
            self.name, "POST", f"{BASE_URL}/models/{MODEL}:generateContent",
            headers={"x-goog-api-key": self.api_key}, timeout=timeout,
            json_body={
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": user}]}],
                "generationConfig": config,
            },
        )
        if not isinstance(body, dict):
            raise ProviderError(self.name, "unexpected response")
        block = (body.get("promptFeedback") or {}).get("blockReason")
        if block:
            raise ProviderError(self.name, f"prompt blocked ({block})")
        try:
            parts = body["candidates"][0]["content"]["parts"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(self.name, "no candidates in response") from exc
        text = "".join(p.get("text", "") for p in parts if isinstance(p, dict) and not p.get("thought"))
        if not text.strip():
            raise ProviderError(self.name, "empty reply")
        return text.strip()

    async def complete_json(
        self,
        system: str,
        user: str,
        *,
        schema: dict[str, Any] | None = None,
        timeout: float = LLM_TIMEOUT_S,
    ) -> dict[str, Any]:
        reply = await self._generate(f"{system}\n\n{json_instruction(schema)}", user,
                                     json_mode=True, timeout=timeout)
        return extract_json(reply, self.name, schema)

    async def complete_text(self, system: str, user: str, *, timeout: float = LLM_TIMEOUT_S) -> str:
        return await self._generate(system, user, json_mode=False, timeout=timeout)

    async def translate(
        self, text: str, src: Language, tgt: Language, *, timeout: float = LLM_TIMEOUT_S
    ) -> str:
        if src == tgt:
            return text
        system = TRANSLATE_SYSTEM.format(src=LANGUAGE_NAMES[src], tgt=LANGUAGE_NAMES[tgt])
        return await self.complete_text(system, text, timeout=timeout)
