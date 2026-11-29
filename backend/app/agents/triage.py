"""TriageAgent (ARCHITECTURE sections 2 and 7): rules lexicon (+ LLM when a key is set). STUB.

`route(ctx, intake) -> Triage`
One of the 8 departments (`clinical/departments.py`) with confidence (0..1) and reasons.
Low confidence or rules/LLM disagreement -> "general" with `needs_review=True`.
decided_by: "rules" | "llm" | "rules+llm". Never diagnoses. Call `ctx.trace(...)`.
"""

from __future__ import annotations

from ..models import Intake, Triage
from ..orchestrator.trace import AgentContext
from ..clinical.departments import PAEDS_AGE_CUTOFF
from ..clinical.lexicon import SYMPTOM_DEPARTMENTS
from ..models import Triage


async def route(ctx: AgentContext, intake: Intake) -> Triage:
    sw = ctx.stopwatch()
    # This agent is pure; engine owns the emergency transition after its independent gate.
    if intake.pregnant or any(x in {"pregnancy", "period_pain", "missed_period", "vaginal_discharge"} for x in intake.symptoms):
        dept, conf, reasons = "obg", .96, ["pregnancy / women's-health words"]
    elif intake.age is not None and intake.age < PAEDS_AGE_CUTOFF and not any(x in {"toothache", "gum_swelling", "eye_pain", "red_eye", "ear_pain", "sore_throat"} for x in intake.symptoms):
        dept, conf, reasons = "paeds", .92, [f"age {intake.age} is below {PAEDS_AGE_CUTOFF}"]
    else:
        scores: dict[str, float] = {}
        words: dict[str, list[str]] = {}
        for symptom in intake.symptoms:
            for candidate, weight in SYMPTOM_DEPARTMENTS.get(symptom, {}).items():
                scores[candidate] = scores.get(candidate, 0) + weight; words.setdefault(candidate, []).append(symptom.replace("_", " "))
        if scores:
            dept = max(scores, key=scores.get); conf = min(.98, scores[dept] / max(1, len(words[dept]))); reasons = ["matched: " + ", ".join(words[dept])]
        else: dept, conf, reasons = "general", .50, ["no specific specialty word"]
    needs = conf < .55
    if needs: dept, reasons = "general", reasons + ["low confidence: staff review"]
    result = Triage(department=dept, confidence=conf, reasons=reasons, decided_by="rules", needs_review=needs)
    ctx.trace("TriageAgent", "route", ", ".join(intake.symptoms) or "no symptoms", f"{dept} {conf:.2f}", "rules", "rules", sw.ms)
    return result
