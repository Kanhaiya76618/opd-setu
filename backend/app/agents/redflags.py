"""RedFlagGate (ARCHITECTURE sections 2 and 7): RULES ONLY. STUB.

`check(ctx, text, intake) -> list[RedFlag]`
Safety-critical: chest pain, breathlessness, unconsciousness, heavy bleeding, stroke signs,
seizure, pregnancy bleeding, child danger signs (`clinical/redflags_data.py`, ta/hi/en incl.
romanised). Never calls an LLM. Any flag -> emergency screen ("go to Counter 1 now") and
`redflag.alert` to the desk; the patient is never routed to an OPD queue.
Call `ctx.trace("RedFlagGate", "check", ..., provider="rules", decided_by="rules")`.
"""

from __future__ import annotations

from ..models import Intake, RedFlag
from ..orchestrator.trace import AgentContext
from ..clinical.lexicon import matches
from ..clinical.redflags_data import RED_FLAG_RULES


async def check(ctx: AgentContext, text: str, intake: Intake) -> list[RedFlag]:
    sw = ctx.stopwatch()
    found: list[RedFlag] = []
    for rule in RED_FLAG_RULES:
        if "pregnant" in rule.requires and not intake.pregnant:
            continue
        if "child" in rule.requires and intake.age_group != "child":
            continue
        phrase = next((p for forms in rule.patterns.values() for p in forms if matches(text, p)), None)
        if phrase:
            found.append(RedFlag(code=rule.code, label_en=rule.label_en,
                                 label_native=rule.labels_native.get(getattr(ctx.session, "language", "en"), rule.label_en),
                                 matched=phrase))
    ctx.trace("RedFlagGate", "check", text[:120], ", ".join(x.code for x in found) or "none", "rules", "rules", sw.ms)
    return found
