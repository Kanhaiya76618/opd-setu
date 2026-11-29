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
from ..clinical.followups import CORE_FOLLOWUPS, MAX_FOLLOWUPS, SPECIALTY_FOLLOWUPS
from ..clinical.prompts import render
from ..models import Prompt


async def next_question(
    ctx: AgentContext,
    intake: Intake,
    dept_guess: DepartmentId | None,
    asked: list[str],
) -> Question | None:
    sw = ctx.stopwatch()
    lang = ctx.session.language if ctx.session else "en"
    # Ambiguity must be resolved before another generic prompt or routing.
    complaint = (intake.complaint_text or "").lower()
    ambiguities = (("ambiguous_ghabrahat", "extra.ghabrahat_clarified", "ghabrahat"),
                   ("ambiguous_mayakkam", "extra.mayakkam_clarified", "mayakkam"))
    for qid, field, word in ambiguities:
        if word in complaint and qid not in asked:
            q = Question(id=qid, field=field, prompt=Prompt(text_native=render(qid, lang), text_en=render(qid, "en"), expects="yes_no"))
            ctx.trace("FollowUpPlanner", "next_question", "ambiguous " + word, qid, "rules", "rules", sw.ms)
            return q
    if len(asked) >= MAX_FOLLOWUPS:
        ctx.trace("FollowUpPlanner", "next_question", "max", "none", "rules", "rules", sw.ms); return None
    for spec in CORE_FOLLOWUPS:
        value = getattr(intake, spec.field)
        if spec.id not in asked and (value is None or value == []):
            q = Question(id=spec.id, field=spec.field, prompt=Prompt(text_native=render(spec.id, lang), text_en=render(spec.id, "en"), expects=spec.expects))
            ctx.trace("FollowUpPlanner", "next_question", "core", spec.id, "rules", "rules", sw.ms); return q
    for spec in SPECIALTY_FOLLOWUPS:
        if dept_guess in spec.departments and spec.id not in asked and spec.field[6:] not in intake.extra:
            q = Question(id=spec.id, field=spec.field, prompt=Prompt(text_native=render(spec.id, lang), text_en=render(spec.id, "en"), expects=spec.expects))
            ctx.trace("FollowUpPlanner", "next_question", str(dept_guess), spec.id, "rules", "rules", sw.ms); return q
    ctx.trace("FollowUpPlanner", "next_question", "complete", "none", "rules", "rules", sw.ms)
    return None
