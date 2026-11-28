"""FollowUpPlanner (ARCHITECTURE sections 2 and 7): deterministic, rules only. STUB.

`next_question(ctx, intake, dept_guess, asked) -> Question | None`
Up to 5 questions in a fixed order: duration, severity, medicines, allergies, then one
specialty-specific question for `dept_guess` (`clinical/followups.py`). Skip anything the
intake already answers; return None when done (or after 5 asked). Prompts come from
`clinical/prompts.py` in the session language. Call `ctx.trace(...)`.
"""

from __future__ import annotations

from ..models import DepartmentId, Intake, Question
from ..orchestrator.trace import AgentContext


async def next_question(
    ctx: AgentContext,
    intake: Intake,
    dept_guess: DepartmentId | None,
    asked: list[str],
) -> Question | None:
    raise NotImplementedError("followup.next_question (ARCHITECTURE section 7)")
