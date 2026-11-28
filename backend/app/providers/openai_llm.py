"""OpenAI provider: LLM + translation (ARCHITECTURE section 3). STUB.

Use the REST API over `httpx` (no SDK dependency), JSON output for `complete_json`,
`timeout` on every call, and raise `ProviderError` on failure so callers fall back to rules.
"""

from __future__ import annotations

from typing import Any

from ..config import LLM_TIMEOUT_S
from ..models import Language


class OpenAIProvider:
    """Implements LLMProvider and TranslateProvider."""

    name = "openai"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    async def complete_json(
        self,
        system: str,
        user: str,
        *,
        schema: dict[str, Any] | None = None,
        timeout: float = LLM_TIMEOUT_S,
    ) -> dict[str, Any]:
        raise NotImplementedError("OpenAIProvider.complete_json (ARCHITECTURE section 3)")

    async def complete_text(self, system: str, user: str, *, timeout: float = LLM_TIMEOUT_S) -> str:
        raise NotImplementedError("OpenAIProvider.complete_text (ARCHITECTURE section 3)")

    async def translate(
        self, text: str, src: Language, tgt: Language, *, timeout: float = LLM_TIMEOUT_S
    ) -> str:
        raise NotImplementedError("OpenAIProvider.translate (ARCHITECTURE section 3)")
