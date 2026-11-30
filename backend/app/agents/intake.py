"""IntakeAgent (ARCHITECTURE section 7): rules lexicon always, plus LLM when available.

`extract(ctx, text, lang) -> IntakeDelta`
- Rules (`clinical/lexicon.py`): symptoms (phrases + "body site + pain word"), body site,
  duration, severity, medicines, allergies (negation-aware), pregnancy, age/age group, and the
  name when the stage asks for it. Corrections such as "illa, naalu naal" give duration 4;
  the engine strips the "illa" and applies the delta.
- If `ctx.providers.llm()` exists, ask for the same fields as strict JSON (4 s timeout) and
  merge: rules win on confidently parsed numbers; rule-found symptoms are never dropped; the
  LLM may only add symptom codes from the lexicon. Any LLM failure -> rules-only result.
- decided_by: "rules" | "llm" | "rules+llm". The LLM never sees or touches red flags.
"""

from __future__ import annotations

import re

from ..clinical import lexicon
from ..models import IntakeDelta, Language
from ..orchestrator.trace import AgentContext
from ..providers import rules

_PREGNANT = ["pregnant", "pregnancy", "karpam", "karppam", "கர்ப்ப", "garbh", "गर्भ", "pet se", "पेट से", "maasama irukken"]
_NOT_PREGNANT = ["not pregnant", "karpam illa", "karppam illa", "கர்ப்பம் இல்லை", "pregnant nahi", "garbhvati nahi", "गर्भवती नहीं"]
# Only words that clearly mean "a child" (not "beta"/"ponnu", which are also said to adults).
# "my son/daughter" alone says nothing about age: it counts only with a stated age
# (`rules.parse_relation_age`). A child is never inferred from a stray number.
_CHILD_WORDS = ["kuzhandhai", "kuzhanthai", "குழந்தை", "bachcha", "bachchi", "बच्चा", "बच्ची", "child", "baby"]
_NAME_PATTERNS = [
    r"(?:my name is|i am|name is|this is)\s+([A-Za-z][A-Za-z.]+(?:\s+[A-Za-z][A-Za-z.]+)?)",
    r"(?:mera naam|naam)\s+([A-Za-z]+)",
    r"(?:मेरा नाम|नाम)\s+([ऀ-ॿ]+(?:\s+[ऀ-ॿ]+)?)",
    r"(?:en peyar|en per|en pēr|peyar|per)\s+([A-Za-z]+)",
    r"(?:என் பெயர்|என் பேர்|பெயர்|பேரு|பேர்)\s+([஀-௿]+)",
]
_NAME_STOP = {"hai", "है", "irukku", "age", "vayasu", "umar", "என்ன", "उम्र", "और", "मेरी", "मेरा", "हूँ", "हूं"}
_NUMBER_SCALE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:/|out of|में से|il)\s*(5|10)\b")
_AGE_MARKERS = (
    "age", "aged", "year", "yr", "vayas", "vayasu", "vayadh", "வயச", "வயது",
    "saal", "sal", "साल", "वर्ष", "baras", "बरस", "umar", "umr", "उम्र",
)


def _masked(text: str) -> str:
    """Hide words that the duration parser would misread ("மாத்திரை" is not "மாதம்")."""
    return " ".join(w for w in text.split() if not lexicon.normalise(w).startswith(lexicon.NOT_DURATION_PREFIXES))


def _duration(text: str) -> float | None:
    """Parse a duration while removing an age expression from the same utterance.

    ``providers.rules.parse_duration_days`` deliberately understands years; without this
    guard, "72 years old, fever for two days" returns 26,280 days and hides the actual
    two-day duration. The engine asks age and complaint independently, but patients often
    naturally say both together.
    """
    tokens = rules.tokens(_masked(lexicon.normalise(text)))
    omit: set[int] = set()
    for index, token in enumerate(tokens):
        if not token.startswith(_AGE_MARKERS):
            continue
        omit.add(index)
        # Age number can appear before ("72 years") or after ("age 72") the marker.
        for nearby in range(max(0, index - 2), min(len(tokens), index + 3)):
            if rules.parse_number(tokens[nearby]) is not None:
                omit.add(nearby)
    return rules.parse_duration_days(" ".join(token for index, token in enumerate(tokens) if index not in omit))


def _symptoms(text: str) -> tuple[list[str], str | None]:
    found = [code for code, langs in lexicon.SYMPTOMS.items()
             if any(lexicon.matches(text, form) for forms in langs.values() for form in forms)]
    site = next((s for s, langs in lexicon.BODY_SITES.items()
                 if any(lexicon.matches(text, form) for forms in langs.values() for form in forms)), None)
    if site and lexicon.find_any(text, lexicon.PAIN_WORDS):
        combo = lexicon.SITE_PAIN_SYMPTOM.get(site)
        if combo and combo not in found:
            found.append(combo)
    # a more specific code wins over the generic one it contains
    if "knee_pain" in found and "joint_pain" in found and not lexicon.find_any(text, ["mootu", "moottu", "jod", "joint", "மூட்டு"]):
        found.remove("joint_pain")
    return found, site


def _severity(text: str, asked_severity: bool) -> int | None:
    low = lexicon.normalise(text)
    scale = _NUMBER_SCALE.search(low)
    if scale:
        n, top = float(scale.group(1)), int(scale.group(2))
        return max(1, min(5, round(n if top == 5 else n / 2)))
    if not asked_severity:
        return 5 if lexicon.find_any(text, lexicon.SEVERITY_WORDS[5]) else None
    n = rules.parse_number(low)
    if n is not None and 0 <= n <= 10:
        return max(1, min(5, round(n if n <= 5 else n / 2)))
    for level in (5, 1, 4, 3, 2):  # longest / most specific phrases first
        if lexicon.find_any(text, lexicon.SEVERITY_WORDS[level]):
            return level
    return None


def _name(text: str) -> str | None:
    for pattern in _NAME_PATTERNS:
        m = re.search(pattern, text, flags=re.IGNORECASE)
        if m:
            words = m.group(1).strip(" .,।").split()
            kept = []
            for word in words:
                if word.lower() in _NAME_STOP:
                    break
                kept.append(word)
            name = " ".join(kept)
            if name and name.lower() not in _NAME_STOP:
                return name[:1].upper() + name[1:] if name.isascii() else name
    return None


def _current_question(ctx: AgentContext) -> str | None:
    s = ctx.session
    if not s or s.stage != "followups":
        return None
    return (s.intake.extra.get("current_question") or {}).get("id")


def rule_delta(text: str, stage: str | None = None, question: str | None = None) -> IntakeDelta:
    d = IntakeDelta()
    d.symptoms, d.body_site = _symptoms(text)
    negated = lexicon.has_negation(text)

    d.age = rules.parse_age(lexicon.normalise(text), asked=stage == "name")
    if d.age is None:
        d.age = rules.parse_relation_age(lexicon.normalise(text))
    d.duration_days = _duration(text)
    d.severity_1to5 = _severity(text, question == "severity")
    if d.age is not None:
        d.age_group = rules.age_group(d.age)  # type: ignore[assignment]
    elif lexicon.find_any(text, _CHILD_WORDS) and stage in (None, "name", "complaint"):
        d.age_group = "child"

    if "headache" in d.symptoms and lexicon.find_any(text, lexicon.SCREEN_LOOKING_WORDS):
        d.extra["headache_screen_related"] = True

    for med, forms in lexicon.MEDICINES.items():
        if lexicon.find_any(text, forms):
            d.medicines.append(med)

    allergy_context = question == "allergies" or lexicon.find_any(text, lexicon.ALLERGY_WORDS)
    if allergy_context and not negated:
        named = [name for name, forms in lexicon.ALLERGENS.items() if lexicon.find_any(text, forms)]
        if named:
            d.allergies.extend(named)
        elif lexicon.find_any(text, lexicon.ALLERGY_WORDS):
            d.allergies.append("allergy reported (details not clear)")

    if lexicon.find_any(text, _NOT_PREGNANT):
        d.pregnant = False
    elif lexicon.find_any(text, _PREGNANT):
        d.pregnant = not negated

    if question == "gm_chronic":
        found = [c for c, forms in lexicon.CHRONIC_CONDITIONS.items() if lexicon.find_any(text, forms)]
        if found:
            d.extra["chronic_illness"] = ", ".join(found)
        elif not negated:
            bare_yes = rules.is_yes(text) and len(rules.tokens(text)) <= 3
            d.extra["chronic_illness"] = "yes (not specified; please ask)" if bare_yes else text.strip()[:120]
    elif question == "eye_one_or_both":
        both = lexicon.find_any(text, ["both", "rendu", "ரெண்டு", "dono", "दोनों", "donon"])
        d.extra["eye_one_or_both"] = "both eyes" if both else text.strip()[:60]

    if stage in ("name", "readback"):
        d.name = _name(text)

    for f in ("duration_days", "age", "severity_1to5"):
        if getattr(d, f) is not None:
            d.confidence[f] = 0.95
    if d.symptoms:
        d.confidence["symptoms"] = 0.9
    return d


_LLM_SYSTEM = (
    "You extract structured intake fields from one patient utterance (Tamil, Hindi or English, possibly romanised). "
    "Return only JSON with keys: symptoms (list of codes from: {codes}), body_site, duration_days (number), "
    "severity_1to5 (int), medicines (list), allergies (list), pregnant (bool or null), age (int or null). "
    "Do not diagnose. Do not judge urgency. Use null when not stated."
)
_LLM_SCHEMA = {
    "type": "object",
    "properties": {
        "symptoms": {"type": "array", "items": {"type": "string"}},
        "body_site": {"type": ["string", "null"]},
        "duration_days": {"type": ["number", "null"]},
        "severity_1to5": {"type": ["integer", "null"]},
        "medicines": {"type": "array", "items": {"type": "string"}},
        "allergies": {"type": "array", "items": {"type": "string"}},
        "pregnant": {"type": ["boolean", "null"]},
        "age": {"type": ["integer", "null"]},
    },
    "additionalProperties": False,
}


def _has_rule_evidence(delta: IntakeDelta) -> bool:
    """Whether deterministic extraction supplied any clinical field before an LLM runs."""
    return any((
        delta.name is not None, delta.age is not None, delta.age_group is not None,
        delta.complaint_text is not None, bool(delta.symptoms), delta.body_site is not None,
        delta.duration_days is not None, delta.severity_1to5 is not None,
        bool(delta.medicines), bool(delta.allergies), delta.pregnant is not None,
    ))


async def extract(ctx: AgentContext, text: str, lang: Language) -> IntakeDelta:
    sw = ctx.stopwatch()
    stage = ctx.session.stage if ctx.session else None
    result = rule_delta(text, stage, _current_question(ctx))
    rules_found = _has_rule_evidence(result)
    provider = "rules"
    llm = ctx.providers.llm() if ctx.providers else None
    if llm is not None:
        try:
            raw = await llm.complete_json(_LLM_SYSTEM.format(codes=", ".join(lexicon.SYMPTOMS)), text,
                                          schema=_LLM_SCHEMA, timeout=4)
            if not isinstance(raw, dict):
                raise ValueError("LLM did not return an object")
            added = False
            for f in ("age", "duration_days", "severity_1to5"):
                value = raw.get(f)
                if value is None:
                    continue
                if getattr(result, f) is None or result.confidence.get(f, 0) < 0.9:  # rules win when confident
                    if f == "severity_1to5":
                        value = max(1, min(5, int(value)))
                    setattr(result, f, int(value) if f != "duration_days" else float(value))
                    result.confidence[f] = 0.6
                    added = True
            if result.body_site is None and isinstance(raw.get("body_site"), str):
                result.body_site, added = raw["body_site"][:40], True
            if result.pregnant is None and isinstance(raw.get("pregnant"), bool):
                result.pregnant, added = raw["pregnant"], True
            for code in raw.get("symptoms") or []:
                if code in lexicon.SYMPTOMS and code not in result.symptoms:  # add, never drop
                    result.symptoms.append(code)
                    added = True
            for f in ("medicines", "allergies"):
                for item in raw.get(f) or []:
                    if isinstance(item, str) and item and item not in getattr(result, f):
                        getattr(result, f).append(item[:60])
                        added = True
            if result.age is not None and result.age_group is None:
                result.age_group = rules.age_group(result.age)  # type: ignore[assignment]
            provider = llm.name
            if added:
                result.decided_by = "rules+llm" if rules_found else "llm"
        except Exception as exc:  # noqa: BLE001 - any LLM failure -> rules only
            ctx.trace("IntakeAgent", "llm_fallback", text[:60], f"{type(exc).__name__}: rules only", getattr(llm, "name", "llm"), "rules", sw.ms)
            result.decided_by = "rules"
    ctx.trace("IntakeAgent", "extract", text[:120], str(result.model_dump(exclude_defaults=True, exclude={"confidence"}))[:220],
              provider, result.decided_by, sw.ms)
    return result
