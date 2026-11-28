"""InterpreterAgent (ARCHITECTURE sections 2 and 7): free-form translation, KEY REQUIRED. STUB.

`translate(ctx, text, src, tgt) -> str`
Uses `ctx.providers.translator()` (sarvam > gemini > openai). When it is None, raise
`KeyNotSet("translate")` (the API returns HTTP 503 `key_not_set`; the doctor console then
offers template phrases). Call `ctx.trace(...)` with the provider name.
"""

from __future__ import annotations

from ..errors import KeyNotSet  # noqa: F401 - raised by the implementation
from ..models import Language
from ..orchestrator.trace import AgentContext


async def translate(ctx: AgentContext, text: str, src: Language, tgt: Language) -> str:
    raise NotImplementedError("interpreter.translate (ARCHITECTURE section 7)")
