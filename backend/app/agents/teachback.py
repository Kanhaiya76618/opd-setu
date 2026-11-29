"""TeachBackAgent (ARCHITECTURE sections 2 and 7): rules only.

`instructions(ctx, plan, lang) -> (native, en)`: fixed templates per language from the
doctor's structured entry (research §6.10; never free machine translation), e.g.
ta "Metformin 500 mg மாத்திரை: காலை, இரவு, சாப்பாட்டுக்கு அப்புறம், 30 நாள்."
`check(ctx, answer, plan, lang) -> TeachBack`: parse the spoken answer for times of day
(kaalai/madhiyam/iravu, subah/dopahar/raat) and food timing (munnaadi/appuram,
pehle/baad); pass, or concrete mismatches ("said night only, plan is morning + night").
The engine counts attempts (returns attempts=1) and re-explains / flags the doctor.
"""

from __future__ import annotations

from ..clinical import lexicon
from ..clinical.prompts import INSTRUCTION_WORDS
from ..models import Language, PlanItem, TeachBack
from ..orchestrator.trace import AgentContext

_TIMES = ("morning", "noon", "night")


def _times(item: PlanItem) -> list[str]:
    return [t for t in _TIMES if getattr(item, t)]


def instruction_line(item: PlanItem, lang: Language) -> str:
    w = INSTRUCTION_WORDS[lang]
    times = _times(item)
    when = w["and"].join(w[t] for t in times) if times else w["as_directed"]
    parts = [when]
    if item.food != "any":
        parts.append(w[item.food])
    parts.append(w["days"].format(n=item.days))
    head = f"{item.medicine} {item.dose}".strip()
    if lang != "en":
        head += f" {w['tablet']}"
    sep = ", "
    return f"{head}: {sep.join(parts)}."


async def instructions(ctx: AgentContext, plan: list[PlanItem], lang: Language) -> tuple[str, str]:
    sw = ctx.stopwatch()
    native = " ".join(instruction_line(item, lang) for item in plan)
    english = " ".join(instruction_line(item, "en") for item in plan)
    ctx.trace("TeachBackAgent", "instructions", f"{len(plan)} item(s), {lang}", native[:200], "rules", "rules", sw.ms)
    return native, english


def heard(answer: str) -> tuple[set[str], str | None]:
    """Times of day and food timing in a spoken answer."""
    said = {t for t in _TIMES if lexicon.find_any(answer, lexicon.TIME_WORDS[t])}
    if lexicon.find_any(answer, lexicon.ALL_TIMES_WORDS):
        said = set(_TIMES)
    food = None
    before = lexicon.find_any(answer, lexicon.FOOD_WORDS["before"])
    after = lexicon.find_any(answer, lexicon.FOOD_WORDS["after"])
    if before and not after:
        food = "before"
    elif after and not before:
        food = "after"
    elif before and after:
        food = "both"
    return said, food


def _fmt(times: set[str] | list[str]) -> str:
    ordered = [t for t in _TIMES if t in times]
    return " + ".join(ordered) if ordered else "no time"


def compare(answer: str, plan: list[PlanItem]) -> list[str]:
    said, food = heard(answer)
    mismatches: list[str] = []
    expected: set[str] = set()
    for item in plan:
        expected |= set(_times(item))
    if expected and said != expected:
        only = " only" if said and said < expected else ""
        mismatches.append(f"said {_fmt(said)}{only}, plan is {_fmt(expected)}")
    foods = {item.food for item in plan if item.food != "any"}
    if len(foods) == 1:
        want = next(iter(foods))
        if food is None:
            mismatches.append(f"did not say before/after food, plan is {want} food")
        elif food == "both":
            mismatches.append(f"said both before and after food, plan is {want} food")
        elif food != want:
            mismatches.append(f"said {food} food, plan is {want} food")
    return mismatches


async def check(ctx: AgentContext, answer: str, plan: list[PlanItem], lang: Language) -> TeachBack:
    sw = ctx.stopwatch()
    mismatches = compare(answer or "", plan)
    result = TeachBack(passed=not mismatches, attempts=1, mismatches=mismatches)
    ctx.trace("TeachBackAgent", "check", (answer or "")[:120], "pass" if result.passed else "; ".join(mismatches), "rules", "rules", sw.ms)
    return result
