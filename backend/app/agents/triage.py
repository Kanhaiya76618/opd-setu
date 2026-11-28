"""TriageAgent (ARCHITECTURE sections 2 and 7): rules lexicon (+ LLM when a key is set). STUB.

`route(ctx, intake) -> Triage`
One of the 8 departments (`clinical/departments.py`) with confidence (0..1) and reasons.
Low confidence or rules/LLM disagreement -> "general" with `needs_review=True`.
decided_by: "rules" | "llm" | "rules+llm". Never diagnoses. Call `ctx.trace(...)`.
"""

from __future__ import annotations

from ..models import Intake, Triage
from ..orchestrator.trace import AgentContext


async def route(ctx: AgentContext, intake: Intake) -> Triage:
    raise NotImplementedError("triage.route (ARCHITECTURE section 7)")
