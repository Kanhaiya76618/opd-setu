"""RedFlagGate (ARCHITECTURE sections 2 and 7): RULES ONLY.

`check(ctx, text, intake) -> list[RedFlag]`
Safety-critical table in `clinical/redflags_data.py` (AIIMS Triage Protocol adult flags, ICMR
pregnancy flags, WHO IMCI/ETAT child danger signs, specialty overrides; ta/hi/en incl.
romanised). Runs on every utterance, including at consent, and on the whole transcript before
a token. Also raises a flag when a clarifying follow-up was answered "yes" (e.g. ghabrahat
with chest pain, mayakkam with fainting) via `Intake.extra`.
Never calls an LLM: an LLM can never clear or suppress a flag.
"""

from __future__ import annotations

from ..clinical.departments import PAEDS_AGE_CUTOFF
from ..clinical.lexicon import matches, normalise
from ..clinical.redflags_data import RED_FLAG_RULES, RULES_VERSION, matches_pattern, negated
from ..models import Intake, RedFlag
from ..orchestrator.trace import AgentContext
from ..providers import rules


_PREGNANT_WORDS = ["pregnant", "pregnancy", "karpam", "karppam", "கர்ப்ப", "garbh", "गर्भ", "pet se"]
_CHILD_WORDS = ["child", "baby", "my son", "my daughter", "kuzhandhai", "kuzhanthai", "குழந்தை", "bachcha",
                "bachchi", "बच्चा", "बच्ची", "बच्चे", "navjaat"]


def _context(text: str, intake: Intake) -> tuple[bool, bool]:
    """Pregnancy / child context from the intake OR the same utterance (the gate runs before
    extraction, so "I am pregnant and bleeding" must be caught in one turn)."""
    pregnant = intake.pregnant is True or (intake.pregnant is None and any(
        matches(text, w) and not negated(text, w) for w in _PREGNANT_WORDS))
    age = intake.age if intake.age is not None else rules.parse_age(normalise(text))
    child = intake.age_group == "child" or (age is not None and age < PAEDS_AGE_CUTOFF) or (
        intake.age is None and intake.age_group is None and any(matches(text, w) for w in _CHILD_WORDS))
    return pregnant, child


def _eligible(rule, pregnant: bool, child: bool) -> bool:
    if "pregnant" in rule.requires and not pregnant:
        return False
    if "child" in rule.requires and not child:
        return False
    return True


def evaluate(text: str, intake: Intake, lang: str = "en") -> list[RedFlag]:
    """Pure rules evaluation (shared by `check` and tests)."""
    found: list[RedFlag] = []
    extra = intake.extra or {}
    pregnant, child = _context(text, intake)
    for rule in RED_FLAG_RULES:
        if not _eligible(rule, pregnant, child):
            continue
        matched = next((p for forms in rule.patterns.values() for p in forms if matches_pattern(text, p)), None)
        if matched is None:
            key = next((k for k in rule.answers if extra.get(k) is True), None)
            if key is not None:
                matched = f"answered yes: {key}"
        if matched is not None:
            found.append(RedFlag(code=rule.code, label_en=rule.label_en,
                                 label_native=rule.labels_native.get(lang, rule.label_en),  # type: ignore[arg-type]
                                 matched=matched))
    return found


async def check(ctx: AgentContext, text: str, intake: Intake) -> list[RedFlag]:
    sw = ctx.stopwatch()
    lang = getattr(ctx.session, "language", "en") if ctx.session else "en"
    found = evaluate(text or "", intake, lang)
    ctx.trace("RedFlagGate", "check", (text or "")[:120],
              (", ".join(f"{x.code} ({x.matched})" for x in found) or "none") + f" [rules v{RULES_VERSION}]",
              "rules", "rules", sw.ms)
    return found
