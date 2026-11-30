"""FollowUpPlanner (ARCHITECTURE sections 2 and 7): deterministic, rules only.

`next_question(ctx, intake, dept_guess, asked) -> Question | None`
Max 5 per session (`clinical/followups.py`): clarifying questions for ambiguous words
(ghabrahat, mayakkam/chakkar) first, then duration, severity, medicines, allergies, then the
specialty add-ons for `dept_guess`. Anything already answered (or answered "none") is skipped.
Prompts come from `clinical/prompts.py` in the session language.
"""

from __future__ import annotations

from ..clinical.departments import PAEDS_AGE_CUTOFF
from ..clinical.followups import CLARIFYING_FOLLOWUPS, CORE_FOLLOWUPS, MAX_FOLLOWUPS, SPECIALTY_FOLLOWUPS, FollowUpSpec
from ..clinical.lexicon import AMBIGUOUS_WORDS, find_any
from ..clinical.prompts import render
from ..models import DepartmentId, Intake, Language, Prompt, Question
from ..orchestrator.trace import AgentContext


def ambiguous_words(intake: Intake) -> list[str]:
    """Ambiguous lay words heard in the complaint or transcript (keys of AMBIGUOUS_WORDS)."""
    text = " . ".join([intake.complaint_text or "", *intake.transcript_native])
    return [key for key, forms in AMBIGUOUS_WORDS.items() if find_any(text, forms)]


def is_confident_child(intake: Intake) -> bool:
    """A child only from a confidently parsed age < 12, or the speaker saying "child"."""
    if intake.age is not None:
        return intake.age < PAEDS_AGE_CUTOFF
    return intake.age_group == "child"


def _answered(spec: FollowUpSpec, intake: Intake) -> bool:
    if spec.field.startswith("extra."):
        return spec.field[6:] in intake.extra
    value = getattr(intake, spec.field, None)
    if spec.field in intake.extra.get("none_fields", []):
        return True
    return value not in (None, [], "")


def _question(spec: FollowUpSpec, lang: Language) -> Question:
    return Question(id=spec.id, field=spec.field,
                    prompt=Prompt(text_native=render(spec.id, lang), text_en=render(spec.id, "en"), expects=spec.expects))


def plan(intake: Intake, dept_guess: DepartmentId | None, asked: list[str]) -> FollowUpSpec | None:
    """Pure planner: the next spec, or None."""
    if len(asked) >= MAX_FOLLOWUPS:
        return None
    for word in ambiguous_words(intake):
        spec = CLARIFYING_FOLLOWUPS[word]
        if spec.id not in asked and not _answered(spec, intake):
            return spec
    for spec in CORE_FOLLOWUPS:
        if spec.id not in asked and not _answered(spec, intake):
            return spec
    for spec in SPECIALTY_FOLLOWUPS:
        if dept_guess not in spec.departments or spec.id in asked or _answered(spec, intake):
            continue
        if spec.needs_symptoms and not set(spec.needs_symptoms) & set(intake.symptoms):
            continue
        if spec.child_only and not is_confident_child(intake):
            continue  # never ask a child danger question of an adult (live regression 2026-11-30)
        return spec
    return None


async def next_question(
    ctx: AgentContext,
    intake: Intake,
    dept_guess: DepartmentId | None,
    asked: list[str],
) -> Question | None:
    sw = ctx.stopwatch()
    lang: Language = ctx.session.language if ctx.session else "en"
    spec = plan(intake, dept_guess, asked)
    if spec is None:
        reason = "max 5 asked" if len(asked) >= MAX_FOLLOWUPS else "all answered"
        ctx.trace("FollowUpPlanner", "next_question", f"dept {dept_guess}, asked {len(asked)}", f"none ({reason})", "rules", "rules", sw.ms)
        return None
    kind = "clarify" if spec.id.startswith("ambiguous_") else "core" if spec in CORE_FOLLOWUPS else f"specialty {dept_guess}"
    ctx.trace("FollowUpPlanner", "next_question", f"dept {dept_guess}, asked {len(asked)}", f"{spec.id} ({kind})", "rules", "rules", sw.ms)
    return _question(spec, lang)
