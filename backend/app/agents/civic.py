"""CivicAgent (ARCHITECTURE sections 2 and 7): rules, optionally helped by an LLM. STUB.

`eligibility(ctx, answers) -> EligibilityResult`: PM-JAY / CMCHIS-style questions and a
mock lookup; `likely_eligible` may be None when the answers are not enough.
`grievance(ctx, text, lang, session) -> Grievance`: voice feedback/grievance with a
completeness checklist (`missing_fields`, `completeness` 0..1) so it cannot be closed for
"insufficient information"; drafts in English and the patient's language. Save with
`db.save_grievance` and publish `grievance.created`. Call `ctx.trace(...)` in both.
"""

from __future__ import annotations

from typing import Any

from ..models import EligibilityResult, Grievance, Language, Session
from ..orchestrator.trace import AgentContext


async def eligibility(ctx: AgentContext, answers: dict[str, Any]) -> EligibilityResult:
    raise NotImplementedError("civic.eligibility (ARCHITECTURE section 7)")


async def grievance(
    ctx: AgentContext, text: str, lang: Language, session: Session | None
) -> Grievance:
    raise NotImplementedError("civic.grievance (ARCHITECTURE section 7)")
