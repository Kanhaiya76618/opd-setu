"""TriageAgent (ARCHITECTURE sections 2 and 7): rules lexicon (+ LLM when a key is set).

`route(ctx, intake) -> Triage` — pure (called twice by the engine: department guess after the
complaint, and at confirmation). Routing order, research §1b:
  1. red flag -> no OPD (the engine's RedFlagGate runs first and shows Emergency)
  2. pregnant / pregnancy-related complaint -> obg
  3. age < PAEDS_AGE_CUTOFF -> paeds, unless the complaint is clearly dental, eye or ear
  4. specialty keyword match -> that OPD (single best score)
  5. otherwise general
  Then: unresolved ambiguous word (ghabrahat / mayakkam), confidence < 0.55, or LLM
  disagreement -> general with needs_review=True. Reasons name the rule and matched words.
The LLM may only add a second opinion; it never clears a flag or silently overrides a rule.
"""

from __future__ import annotations

from ..clinical import lexicon
from ..clinical.departments import DEPARTMENTS, PAEDS_AGE_CUTOFF
from ..clinical.followups import CLARIFYING_FOLLOWUPS
from ..models import DepartmentId, Intake, Triage
from ..orchestrator.trace import AgentContext
from .followup import ambiguous_words

REVIEW_THRESHOLD = 0.55


def _label(code: str) -> str:
    return lexicon.SYMPTOMS.get(code, {}).get("en", [code.replace("_", " ")])[0]


def rule_route(intake: Intake) -> tuple[DepartmentId, float, list[str], bool]:
    symptoms = list(dict.fromkeys(intake.symptoms))
    child = (intake.age is not None and intake.age < PAEDS_AGE_CUTOFF) or (intake.age is None and intake.age_group == "child")
    obg_hits = [s for s in symptoms if s in lexicon.OBG_SYMPTOMS]
    review = False

    if intake.pregnant or obg_hits:
        why = "pregnant" if intake.pregnant else ", ".join(_label(s) for s in obg_hits)
        return "obg", .96, [f"R2 pregnancy-related: {why}"], review

    scores: dict[DepartmentId, float] = {}
    words: dict[DepartmentId, list[str]] = {}
    for s in symptoms:
        for dept, weight in lexicon.SYMPTOM_DEPARTMENTS.get(s, {}).items():
            scores[dept] = scores.get(dept, 0) + weight
            words.setdefault(dept, []).append(_label(s))

    if child:
        clear = [s for s in symptoms if s in lexicon.CHILD_SPECIALTY_SYMPTOMS]
        if clear:
            dept = max((d for d in ("dental", "eye", "ent") if d in scores), key=lambda d: scores[d])
            return dept, .9, [f"R3 child under {PAEDS_AGE_CUTOFF} but clearly {DEPARTMENTS[dept].name_en}: {', '.join(words[dept])}"], review
        age = f"age {intake.age}" if intake.age is not None else "child"
        return "paeds", .92, [f"R3 {age} is below {PAEDS_AGE_CUTOFF} -> Paediatrics"], review

    specialty = {d: v for d, v in scores.items() if d != "general"}
    if specialty:
        ranked = sorted(specialty.items(), key=lambda kv: kv[1], reverse=True)
        dept, top = ranked[0]
        conf = min(.97, top / len(words[dept]))
        reasons = [f"R4 specialty words -> {DEPARTMENTS[dept].name_en}: {', '.join(words[dept])}"]
        if len(ranked) > 1 and ranked[1][1] >= top * .8:
            other = ranked[1][0]
            conf = min(conf, .5)
            reasons.append(f"also matched {DEPARTMENTS[other].name_en}: {', '.join(words[other])} (multiple systems)")
        return dept, conf, reasons, review
    if scores:
        reasons = [f"R5 general complaints: {', '.join(words['general'])}"]
        if "headache" in symptoms and intake.extra.get("headache_screen_related"):
            reasons.append(f"Eye: {lexicon.SCREEN_HEADACHE_NOTE}")
        return "general", .75, reasons, review
    return "general", .4, ["R5 no specialty words recognised"], review


async def _llm_department(ctx: AgentContext, intake: Intake) -> tuple[DepartmentId | None, str]:
    llm = ctx.providers.llm() if ctx.providers else None
    if llm is None:
        return None, "rules"
    try:
        raw = await llm.complete_json(
            "Pick the single outpatient department for this patient-reported complaint. "
            f"Answer JSON {{\"department\": one of {list(DEPARTMENTS)} }}. Do not diagnose.",
            f"complaint: {intake.complaint_text}; symptoms: {intake.symptoms}; age: {intake.age}; pregnant: {intake.pregnant}",
            schema={"type": "object"}, timeout=4)
        dept = raw.get("department") if isinstance(raw, dict) else None
        return (dept if dept in DEPARTMENTS else None), llm.name
    except Exception:  # noqa: BLE001 - LLM failure -> rules only
        return None, llm.name


async def route(ctx: AgentContext, intake: Intake) -> Triage:
    sw = ctx.stopwatch()
    dept, conf, reasons, needs = rule_route(intake)
    decided_by = "rules"

    for word in ambiguous_words(intake):
        key = CLARIFYING_FOLLOWUPS[word].field[6:]
        if key not in intake.extra:
            needs = True
            reasons.append(f"'{word}' is ambiguous and not yet clarified: staff check")

    llm_dept, provider = await _llm_department(ctx, intake)
    if llm_dept is not None:
        decided_by = "rules+llm"
        if llm_dept != dept:
            needs = True
            reasons.append(f"LLM suggested {DEPARTMENTS[llm_dept].name_en}; rules said {DEPARTMENTS[dept].name_en}")
        else:
            reasons.append("LLM agrees")

    if conf < REVIEW_THRESHOLD:
        needs = True
        reasons.append(f"low confidence {conf:.2f}")
    if needs and dept != "general":
        reasons.append(f"sent to General Medicine for staff review (rules first said {DEPARTMENTS[dept].name_en})")
        dept = "general"

    result = Triage(department=dept, confidence=round(conf, 2), reasons=reasons, decided_by=decided_by, needs_review=needs)
    ctx.trace("TriageAgent", "route", ", ".join(intake.symptoms) or "no symptoms",
              f"{dept} {conf:.2f}" + (" [needs review]" if needs else "") + f" | {reasons[0]}", provider, decided_by, sw.ms)
    return result
