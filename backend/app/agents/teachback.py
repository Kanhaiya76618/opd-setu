"""TeachBackAgent (ARCHITECTURE sections 2 and 7): rules only. STUB.

`instructions(ctx, plan, lang) -> (native, en)`: medicine instructions from templates
(`clinical/prompts.py`): dose, morning/noon/night, before/after food, days.
`check(ctx, answer, plan, lang) -> TeachBack`: parse the patient's spoken answer to
"when will you take this tablet?" by rules; pass, or list mismatches so the kiosk
re-explains slowly and the doctor is flagged. Call `ctx.trace(...)` in both.
"""

from __future__ import annotations

from ..models import Language, PlanItem, TeachBack
from ..orchestrator.trace import AgentContext


async def instructions(ctx: AgentContext, plan: list[PlanItem], lang: Language) -> tuple[str, str]:
    raise NotImplementedError("teachback.instructions (ARCHITECTURE section 7)")


async def check(ctx: AgentContext, answer: str, plan: list[PlanItem], lang: Language) -> TeachBack:
    raise NotImplementedError("teachback.check (ARCHITECTURE section 7)")
