"""InterpreterAgent (ARCHITECTURE sections 2 and 7): free-form translation, KEY REQUIRED.

`translate(ctx, text, src, tgt) -> str`
Translates sentence by sentence, exactly: never summarises, never adds advice, never
completes a half sentence (omission is the commonest interpreter error, 52% in Flores 2003;
see docs/research/clinical_civic_evidence.md s.2.3 and s.6.9).

Provider order: `ctx.providers.translator()` (sarvam mayura:v1 > gemini > openai); an LLM
translator gets the exact-translation prompt plus a small medical glossary. If the first
provider fails, the other configured ones are tried. No provider at all ->
`KeyNotSet("translate")` (HTTP 503 `key_not_set`; the doctor console offers template phrases).
Every attempt is traced with the provider name; transcripts are never logged.
"""

from __future__ import annotations

import re

from ..errors import ApiError, KeyNotSet
from ..models import Language
from ..orchestrator.trace import AgentContext, Stopwatch
from ..providers.base import LANGUAGE_NAMES, ProviderError

AGENT = "InterpreterAgent"

GLOSSARY = """\
Glossary (lay word -> meaning; keep medicine names and numbers exactly as spoken):
- Tamil "sugar" / "சுகர்", Hindi "sugar" / "शुगर" = diabetes (keep as "sugar (diabetes)")
- "BP" / "பிபி" / "बीपी" = blood pressure
- Tamil "மாத்திரை" (maathirai), Hindi "गोली" (goli) = tablet
- Tamil "காய்ச்சல்" (kaaichal), Hindi "बुखार" (bukhaar) = fever
- Tamil "வலி" (vali), Hindi "दर्द" (dard) = pain
- Tamil "தலை சுத்தல்" / "மயக்கம்" (mayakkam), Hindi "चक्कर" (chakkar) = giddiness/dizziness
  (mayakkam can also mean fainting: keep the ambiguity, do not choose)
- Hindi "घबराहट" (ghabrahat) = uneasiness/anxiety/palpitations: translate as "ghabrahat (uneasiness)"
- Tamil "சாப்பாட்டுக்கு முன்" / Hindi "खाने से पहले" = before food;
  Tamil "சாப்பாட்டுக்குப் பின்" / Hindi "खाने के बाद" = after food
- morning / noon / night = காலை / மதியம் / இரவு = सुबह / दोपहर / रात"""

SYSTEM_PROMPT = """\
You are a medical interpreter between a doctor and a patient in an Indian government hospital.
Translate the user's message from {src} to {tgt}.
Rules:
- Translate exactly, sentence by sentence. Add nothing, remove nothing, never summarise.
- Never give advice, never answer the message, never complete a half sentence: if the input
  stops mid-sentence, the translation stops at the same point.
- Keep medicine names, doses, numbers and times exactly. Use simple spoken words for the patient.
- If a word is unclear or ambiguous, keep the original word in brackets instead of guessing.
- Output only the translation, in {tgt} script, with no notes or quotes.
{glossary}"""

_SENTENCE_RE = re.compile(r"(?<=[.!?।])\s+")


def system_prompt(src: Language, tgt: Language) -> str:
    return SYSTEM_PROMPT.format(src=LANGUAGE_NAMES[src], tgt=LANGUAGE_NAMES[tgt], glossary=GLOSSARY)


def sentences(text: str) -> list[str]:
    return [s for s in _SENTENCE_RE.split(" ".join(text.split())) if s]


async def _with(provider: object, text: str, src: Language, tgt: Language) -> str:
    name = getattr(provider, "name", "?")
    if name == "sarvam":
        # Machine translation, one sentence per call so nothing is merged or dropped.
        parts = [await provider.translate(s, src, tgt) for s in sentences(text)]  # type: ignore[attr-defined]
        return " ".join(p.strip() for p in parts if p.strip())
    numbered = "\n".join(sentences(text))
    out = await provider.complete_text(system_prompt(src, tgt), numbered)  # type: ignore[attr-defined]
    return " ".join(out.split())


async def translate(ctx: AgentContext, text: str, src: Language, tgt: Language) -> str:
    text = " ".join((text or "").split())
    if not text or src == tgt:
        return text
    registry = ctx.providers
    first = registry.translator()
    if first is None:
        ctx.trace(AGENT, "translate", f"{src}->{tgt}, {len(text)} chars", "key not set",
                  "none", "rules", 0.0)
        raise KeyNotSet("translate", "No translation key set (SARVAM_API_KEY, GEMINI_API_KEY or "
                        "OPENAI_API_KEY). Use the template phrases.")
    chain = [first]
    for name in ("sarvam", "gemini", "openai"):
        if registry.keys.get(name) and name != first.name:
            chain.append(registry.provider(name))
    last_error = ""
    for provider in chain:
        sw = Stopwatch()
        try:
            result = await _with(provider, text, src, tgt)
            if not result:
                raise ProviderError(provider.name, "empty translation")
            ctx.trace(AGENT, "translate", f"{src}->{tgt}, {len(sentences(text))} sentence(s)",
                      f"{len(result)} chars", provider.name, "llm", sw.ms)
            return result
        except ProviderError as exc:
            last_error = str(exc)
            ctx.trace(AGENT, "translate_failed", f"{src}->{tgt}", last_error[:120],
                      provider.name, "llm", sw.ms)
    raise ApiError(502, "translate_failed", f"Translation failed: {last_error}")
