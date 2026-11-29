"""OpenAI provider: LLM + translation (ARCHITECTURE section 3).

Chat Completions over httpx (no SDK): `POST https://api.openai.com/v1/chat/completions`,
`Authorization: Bearer`, JSON mode (`response_format: {"type": "json_object"}`, which needs
the word "JSON" in the messages) for `complete_json`. Model `gpt-6-luna` (OpenAI's small,
fast model, checked 29 Nov 2026) with `reasoning_effort: "none"` for voice latency; no
`temperature` (reasoning models reject non-default values). Every call has a timeout and
raises `ProviderError` so callers fall back to rules.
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

URL = "https://api.openai.com/v1/chat/completions"
MODEL = "gpt-6-luna"
REASONING_EFFORT = "none"

TRANSLATE_SYSTEM = (
    "Translate the user's text from {src} to {tgt} exactly, sentence by sentence. Add nothing, "
    "remove nothing, do not summarise or answer it. Output only the translation."
)


class OpenAIProvider:
    """Implements LLMProvider and TranslateProvider."""

    name = "openai"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    async def _chat(self, system: str, user: str, *, json_mode: bool, timeout: float) -> str:
        payload: dict[str, Any] = {
            "model": MODEL,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}],
            "reasoning_effort": REASONING_EFFORT,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        body = await request_json(
            self.name, "POST", URL,
            headers={"Authorization": f"Bearer {self.api_key}"}, timeout=timeout,
            json_body=payload,
        )
        try:
            message = body["choices"][0]["message"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(self.name, "unexpected response shape") from exc
        if message.get("refusal"):
            raise ProviderError(self.name, "model refused")
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            raise ProviderError(self.name, "empty reply")
        return content.strip()

    async def complete_json(
        self,
        system: str,
        user: str,
        *,
        schema: dict[str, Any] | None = None,
        timeout: float = LLM_TIMEOUT_S,
    ) -> dict[str, Any]:
        reply = await self._chat(f"{system}\n\n{json_instruction(schema)}", user,
                                 json_mode=True, timeout=timeout)
        return extract_json(reply, self.name, schema)

    async def complete_text(self, system: str, user: str, *, timeout: float = LLM_TIMEOUT_S) -> str:
        return await self._chat(system, user, json_mode=False, timeout=timeout)

    async def translate(
        self, text: str, src: Language, tgt: Language, *, timeout: float = LLM_TIMEOUT_S
    ) -> str:
        if src == tgt:
            return text
        system = TRANSLATE_SYSTEM.format(src=LANGUAGE_NAMES[src], tgt=LANGUAGE_NAMES[tgt])
        return await self.complete_text(system, text, timeout=timeout)
