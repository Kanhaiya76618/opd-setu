"""IntakeAgent (ARCHITECTURE section 7): rules lexicon always, plus LLM when available. STUB.

`extract(ctx, text, lang) -> IntakeDelta`
- Always run the rules lexicon (`clinical/lexicon.py`): symptoms, body site, duration,
  severity, medicines, allergies, age, pregnancy, in ta/hi/en incl. romanised.
- If `ctx.providers.llm()` is not None, ask it for JSON (timeout 4 s) and merge:
  rules win on conflicts for numbers parsed with high confidence (`IntakeDelta.confidence`).
- Any LLM failure -> rules-only result. Call `ctx.trace(...)` with decided_by
  "rules" | "llm" | "rules+llm".
"""

from __future__ import annotations

from ..models import IntakeDelta, Language
from ..orchestrator.trace import AgentContext


async def extract(ctx: AgentContext, text: str, lang: Language) -> IntakeDelta:
    raise NotImplementedError("intake.extract (ARCHITECTURE section 7)")
