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
from ..clinical import lexicon
from ..providers import rules

_MEDS = {"metformin": ["metformin", "sugar maathirai", "sugar tablet", "சுகர் மாத்திரை", "शुगर की गोली"], "amlodipine": ["amlodipine", "bp tablet", "பிபி மாத்திரை", "बीपी की गोली"]}

def _rule_delta(text: str) -> IntakeDelta:
    d = IntakeDelta()
    for code, languages in lexicon.SYMPTOMS.items():
        if any(lexicon.matches(text, form) for forms in languages.values() for form in forms): d.symptoms.append(code)
    for site, languages in lexicon.BODY_SITES.items():
        if any(lexicon.matches(text, form) for forms in languages.values() for form in forms): d.body_site = site; break
    d.duration_days = rules.parse_duration_days(text)
    n = rules.parse_number(text)
    if any(w in lexicon.normalise(text).split() for w in ("severe", "very", "கடுமை", "romba", "bahut")) and n is None: d.severity_1to5 = 5
    elif n is not None and any(x in lexicon.normalise(text) for x in ("severity", "pain", "vali", "dard", "1", "2", "3", "4", "5")): d.severity_1to5 = max(1, min(5, round(n)))
    d.age = rules.parse_age(text)
    d.age_group = rules.age_group(d.age)  # type: ignore[assignment]
    low = lexicon.normalise(text)
    for med, forms in _MEDS.items():
        if any(lexicon.matches(text, form) for form in forms): d.medicines.append(med)
    if any(x in low for x in ("pregnant", "karpam", "கர்ப்ப", "garbh", "गर्भ")): d.pregnant = True
    if any(x in low for x in ("allergy", "allerg", "ஒவ்வாமை", "एलर्जी")) and not rules.is_no(text):
        d.allergies.append("reported allergy")
    for field in ("duration_days", "age", "severity_1to5"):
        if getattr(d, field) is not None: d.confidence[field] = 1.0
    return d


async def extract(ctx: AgentContext, text: str, lang: Language) -> IntakeDelta:
    sw = ctx.stopwatch(); result = _rule_delta(text); llm = ctx.providers.llm(); provider = "rules"
    if llm:
        try:
            raw = await llm.complete_json("Extract only JSON intake fields; do not diagnose.", text, schema={"type": "object"}, timeout=4)
            allowed = {k: raw[k] for k in IntakeDelta.model_fields if k in raw and k not in {"extra", "confidence", "decided_by"}}
            candidate = IntakeDelta(**allowed)
            for field in ("name", "age", "age_group", "complaint_text", "body_site", "duration_days", "severity_1to5", "pregnant"):
                if getattr(result, field) is None and getattr(candidate, field) is not None: setattr(result, field, getattr(candidate, field))
            for field in ("symptoms", "medicines", "allergies"):
                for item in getattr(candidate, field):
                    if item not in getattr(result, field): getattr(result, field).append(item)
            provider = llm.name; result.decided_by = "rules+llm"
        except Exception:
            pass
    ctx.trace("IntakeAgent", "extract", text[:120], str(result.model_dump(exclude_defaults=True))[:220], provider, result.decided_by, sw.ms)
    return result
