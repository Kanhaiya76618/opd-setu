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
from ..clinical.lexicon import normalise

_TIME = {"morning": ["morning", "kaalai", "காலை", "subah", "सुबह"], "noon": ["noon", "madhiyam", "மதியம்", "dopahar", "दोपहर"], "night": ["night", "iravu", "இரவு", "raat", "रात"]}
_FOOD = {"before": ["before food", "munnaadi", "முன்னாடி", "pehle", "पहले"], "after": ["after food", "appuram", "அப்புறம்", "baad", "बाद"]}

def _has(answer: str, phrases: list[str]) -> bool: return any(p in normalise(answer) for p in phrases)


async def instructions(ctx: AgentContext, plan: list[PlanItem], lang: Language) -> tuple[str, str]:
    sw = ctx.stopwatch(); native_lines = []; english_lines = []
    names = {"ta": {"morning": "காலை", "noon": "மதியம்", "night": "இரவு", "before": "சாப்பாட்டுக்கு முன்னாடி", "after": "சாப்பாட்டுக்கு அப்புறம்"}, "hi": {"morning": "सुबह", "noon": "दोपहर", "night": "रात", "before": "खाने से पहले", "after": "खाने के बाद"}}
    for item in plan:
        times = [x for x, val in (("morning", item.morning), ("noon", item.noon), ("night", item.night)) if val]
        en_time = " and ".join(times) or "as directed"; en_food = f" {item.food} food" if item.food != "any" else ""
        english_lines.append(f"{item.medicine} {item.dose}: {en_time}{en_food}, for {item.days} days.")
        if lang == "en": native_lines.append(english_lines[-1])
        else:
            d = names[lang]; native_lines.append(f"{item.medicine} {item.dose}: " + " மற்றும் ".join(d[t] for t in times) + (f", {d[item.food]}" if item.food != "any" else "") + f", {item.days} நாள்.")
    out = (" ".join(native_lines), " ".join(english_lines)); ctx.trace("TeachBackAgent", "instructions", f"{len(plan)} item(s)", "templates", "rules", "rules", sw.ms); return out


async def check(ctx: AgentContext, answer: str, plan: list[PlanItem], lang: Language) -> TeachBack:
    sw = ctx.stopwatch(); mismatches: list[str] = []
    for item in plan:
        for when, expected in (("morning", item.morning), ("noon", item.noon), ("night", item.night)):
            said = _has(answer, _TIME[when])
            if expected and not said: mismatches.append(f"said no {when}, plan is {when}")
            if said and not expected: mismatches.append(f"said {when}, not in plan")
        if item.food != "any" and not _has(answer, _FOOD[item.food]): mismatches.append(f"food timing missing: plan is {item.food} food")
    result = TeachBack(passed=not mismatches, attempts=1, mismatches=mismatches)
    ctx.trace("TeachBackAgent", "check", answer[:120], "pass" if result.passed else "; ".join(mismatches), "rules", "rules", sw.ms); return result
