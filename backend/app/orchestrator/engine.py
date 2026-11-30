"""Deterministic stage machine (ARCHITECTURE sections 2, 3 and 6).

Plain code owns the flow; agents only extract, phrase and translate.

    consent -> name -> complaint -> followups (max 5) -> readback -> token -> civic/waiting
                                                                  -> consult -> teachback -> done
    any red flag (rules) at any stage before the token  -> emergency: the lowest free emergency
        counter (or, when all are busy, the FIFO waitlist with staff sent to the patient) is
        allocated atomically, `redflag.alert` + `counter.updated`; never an OPD token, never
        told to wait in a queue, no consent needed

Per utterance (`handle_utterance`):
  1. record the turn (`intake.transcript_native`, `extra.clip_ids`, `extra.turns`);
  2. red-flag gate (`redflags.check`, rules only) on EVERY utterance before the token, even at
     consent (DPDP s.7(f): emergencies proceed without consent); any flag -> emergency;
  3. stage handler: consent / name / complaint (`intake.extract`) / follow-ups
     (`followup.next_question`, max 5) / read-back with voice corrections ("illa, naalu naal")
     / final safety pass + `triage.route` + per-day token + queue entry (`queue.updated`);
  4. save the session and return `TurnResult(trace=ctx.events)`.

Agents are called only through their section 7 signatures. If an agent raises, the failure
is traced and a conservative fallback is used (the red-flag fallback is a tiny keyword
net, so a crash can never silently skip the safety gate).

Engine-owned keys in `Intake.extra` (agents may read them):
    consent            bool, the patient's spoken consent
    asked              follow-up question ids already asked (order kept)
    current_question   {"id", "field"} awaiting an answer
    answers            {question_id: the patient's raw answer}
    none_fields        list fields the patient said "none" to ("medicines", "allergies")
    dept_guess         department guess after the complaint (for the follow-up planner)
    turns              per transcript line: {"stage", "question", "source", "fields"}
    clip_ids           evidence clip id per transcript line (None until uploaded)
    clips              {field: clip_id} for complaint/duration/severity/medicines/allergies
    corrections        [{"field", "old", "new", "text"}] from the read-back
    channel            "kiosk"
    demo               true on a labelled scripted-sample session (no patient login)
"""

from __future__ import annotations

import asyncio
import logging
import re
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, TypeVar

from .. import db
from ..agents import followup, redflags, summary, teachback, triage
from ..agents import intake as intake_agent
from ..clinical.departments import DEPARTMENTS
from ..clinical.followups import DANGER_IDS
from ..errors import ApiError
from ..models import (
    ApprovedBy,
    DepartmentId,
    DoctorSummary,
    Intake,
    IntakeDelta,
    Language,
    PlanItem,
    Prompt,
    Question,
    QueueItem,
    RedFlag,
    Session,
    TeachBack,
    Token,
    Triage,
    TurnResult,
    UtteranceSource,
    utc_now_iso,
)
from ..privacy import scrub
from ..providers import rules
from ..providers.registry import ProviderRegistry, get_registry
from .trace import AgentContext, Stopwatch

log = logging.getLogger(__name__)

AGENT = "Orchestrator"
MAX_FOLLOWUPS = 5
PRE_TOKEN = ("consent", "name", "complaint", "followups", "readback")
INTERACTIVE = (*PRE_TOKEN, "teachback")
SAFETY_COPY_EN = "OPD Setu does not diagnose or prescribe. Research prototype, not a medical device."
ENGINE_KEYS = {
    "consent", "asked", "current_question", "answers", "none_fields", "dept_guess", "turns",
    "clip_ids", "clips", "corrections", "channel", "awaiting_correction", "consent_ts",
    "reasked", "unclear_answers", "patient_id", "demo",
}
# Danger yes/no answers: these words may surround a bare yes/no without changing it.
_YES_NO_FILLER = {"जी", "ji", "है", "hai", "हैं", "hain", "sir", "madam", "सर", "मैडम", "तो", "to",
                  "please", "बिल्कुल", "बिलकुल", "bilkul", "ங்க", "sir.", "है।", "हैं।"}
MIN_STT_CONFIDENCE = 0.6
# Intake field -> evidence-clip key (contract: complaint, duration, severity, medicines, allergies)
CLIP_FIELDS = {
    "complaint_text": "complaint", "symptoms": "complaint", "duration_days": "duration",
    "severity_1to5": "severity", "medicines": "medicines", "allergies": "allergies",
    "name": "name", "age": "age",
}
STOP_WORDS = {"stop", "நிறுத்து", "நிறுத்துங்க", "நிறுத்துங்கள்", "niruthu", "nirutthu",
              "ruko", "roko", "रुको", "रोको", "रुकिए"}

T = TypeVar("T")

# --------------------------------------------------------------------------- templates
# Fallbacks; `clinical/prompts.py` templates with the same id win when they exist.

TEXTS: dict[str, dict[str, str]] = {
    "consent": {
        "ta": "வணக்கம், நான் OPD சேது. சரியான மருத்துவரிடம் செல்ல உதவுகிறேன்; நோயைக் கண்டறியவோ "
        "மருந்து எழுதவோ மாட்டேன். உங்கள் பதில்களை இந்த வருகைக்காக மட்டும், மருத்துவருக்காகப் பதிவு "
        "செய்கிறேன். எப்போது வேண்டுமானாலும் 'நிறுத்து' என்று சொல்லலாம். தொடரலாமா?",
        "hi": "नमस्ते, मैं ओपीडी सेतु हूँ। मैं सही डॉक्टर तक पहुँचने में मदद करती हूँ; मैं बीमारी नहीं "
        "बताती और दवा नहीं लिखती। आपके जवाब सिर्फ़ इस मुलाक़ात के लिए, डॉक्टर के लिए रिकॉर्ड होंगे। "
        "कभी भी 'रुको' बोल सकते हैं। क्या हम आगे बढ़ें?",
        "en": "Hello, I am OPD Setu. I help you reach the right doctor; I do not diagnose or "
        "prescribe. I will record your answers for this visit only, for the doctor. Say 'stop' "
        "at any time. Shall we continue?",
    },
    "ask_name": {
        "ta": "உங்கள் பெயர் என்ன? உங்கள் வயதையும் சொல்லுங்கள்.",
        "hi": "आपका नाम क्या है? अपनी उम्र भी बताइए।",
        "en": "What is your name? Please also tell me your age.",
    },
    "ask_complaint": {
        "ta": "{name}, உங்களுக்கு என்ன பிரச்சனை? உங்கள் வார்த்தைகளில் சொல்லுங்கள்.",
        "hi": "{name} जी, आपको क्या तकलीफ़ है? अपने शब्दों में बताइए।",
        "en": "{name}, what is the problem? Tell me in your own words.",
    },
    "readback": {
        "ta": "சரிபார்க்கிறேன்: {summary}. இது சரியா? சரி என்றால் 'சரி' என்று சொல்லுங்கள், இல்லை "
        "என்றால் எது தவறு என்று சொல்லுங்கள்.",
        "hi": "मैं दोहराती हूँ: {summary}। क्या यह सही है? सही हो तो 'हाँ' कहिए, नहीं तो बताइए क्या ग़लत है।",
        "en": "Let me read that back: {summary}. Is this correct? Say 'yes', or tell me what to change.",
    },
    "readback_what": {
        "ta": "எது தவறு? சரியானதைச் சொல்லுங்கள்.",
        "hi": "क्या ग़लत है? सही बात बताइए।",
        "en": "What should I correct? Please say the right detail.",
    },
    "corrected": {
        "ta": "சரி, திருத்திவிட்டேன்.",
        "hi": "ठीक है, मैंने सुधार दिया।",
        "en": "OK, I have corrected it.",
    },
    "sorry": {
        "ta": "மன்னிக்கவும், புரியவில்லை.",
        "hi": "माफ़ कीजिए, मैं समझ नहीं पाई।",
        "en": "Sorry, I did not understand.",
    },
    "token_issued": {
        "ta": "உங்கள் டோக்கன் {token}. {department}, அறை எண் {room_no}க்குச் சென்று, திரையில் உங்கள் "
        "எண் வரும் வரை காத்திருங்கள். அடுத்த முறை ABHA 'ஸ்கேன் & ஷேர்' QR மூலம் விரைவாக டோக்கன் பெறலாம்.",
        "hi": "आपका टोकन {token} है। {department}, कमरा नंबर {room_no} में जाइए और स्क्रीन पर अपना नंबर "
        "आने तक इंतज़ार कीजिए। अगली बार ABHA 'स्कैन एंड शेयर' QR से जल्दी टोकन ले सकते हैं।",
        "en": "Your token is {token}. Please go to {department}, Room {room_no}, and wait for your "
        "number on the screen. Next time, the ABHA 'Scan & Share' QR code gets you a token faster.",
    },
    "emergency": {
        "ta": "இப்பவே கவுண்டர் {counter}-க்கு போங்க. இந்த எண்ணைக் காட்டுங்க: {ref}. உங்க விவரங்கள் "
        "ஏற்கனவே ஊழியர்களிடம் இருக்கு; எதையும் திரும்ப சொல்ல வேண்டாம்.",
        "hi": "अभी काउंटर {counter} पर जाइए। यह नंबर दिखाइए: {ref}। आपकी जानकारी पहले से स्टाफ़ के पास "
        "है; आपको कुछ भी दोबारा बताने की ज़रूरत नहीं है।",
        "en": "Go to Counter {counter} now. Show this number {ref}. Your details are already with "
        "the staff; you do not need to repeat anything.",
    },
    "emergency_waitlist": {
        "ta": "இருக்கிற இடத்திலேயே இருங்க. அவசர சிகிச்சை ஊழியர்கள் இப்போ உங்ககிட்ட வர்றாங்க. உங்க எண் {ref}.",
        "hi": "जहाँ हैं वहीं रहिए। इमरजेंसी स्टाफ़ अभी आपके पास आ रहा है। आपका नंबर {ref} है।",
        "en": "Stay where you are. Emergency staff are coming to you now. Your number is {ref}.",
    },
    "consent_declined": {
        "ta": "பரவாயில்லை. எதையும் பதிவு செய்யவில்லை. பதிவு கவுண்டரில் ஊழியர்கள் உதவுவார்கள்.",
        "hi": "कोई बात नहीं। कुछ भी रिकॉर्ड नहीं किया गया। रजिस्ट्रेशन काउंटर पर स्टाफ़ मदद करेगा।",
        "en": "That's fine. Nothing has been recorded. Staff at the registration counter will help you.",
    },
    "stopped": {
        "ta": "நிறுத்திவிட்டேன். உங்கள் பதில்கள் நீக்கப்பட்டன. பதிவு கவுண்டரில் ஊழியர்கள் உதவுவார்கள்.",
        "hi": "मैंने रोक दिया। आपके जवाब हटा दिए गए। रजिस्ट्रेशन काउंटर पर स्टाफ़ मदद करेगा।",
        "en": "I have stopped and deleted your answers. Staff at the registration counter will help you.",
    },
    "waiting": {
        "ta": "உங்கள் டோக்கன் {token}. திரையில் உங்கள் எண் அழைக்கப்படும் வரை காத்திருங்கள்.",
        "hi": "आपका टोकन {token} है। स्क्रीन पर आपका नंबर आने तक इंतज़ार कीजिए।",
        "en": "Your token is {token}. Please wait until your number is called on the screen.",
    },
    "token_called": {
        "ta": "உங்கள் டோக்கன் {token} அழைக்கப்பட்டது. {department}, அறை எண் {room_no}க்குச் செல்லுங்கள்.",
        "hi": "आपका टोकन {token} बुलाया गया है। {department}, कमरा नंबर {room_no} में जाइए।",
        "en": "Your token {token} has been called. Please go to {department}, Room {room_no}.",
    },
    "announce_token": {
        "ta": "டோக்கன் எண் {token_spoken}, {department}, அறை எண் {room_no}க்கு வரவும்.",
        "hi": "टोकन नंबर {token_spoken}, कृपया {department}, कमरा नंबर {room_no} में आइए।",
        "en": "Token number {token_spoken}, please come to {department}, Room {room_no}.",
    },
    "teachback_question": {
        "ta": "இந்த மாத்திரைகளை எப்போது, எப்படி சாப்பிடுவீர்கள்? உங்கள் வார்த்தைகளில் சொல்லுங்கள்.",
        "hi": "आप ये दवाइयाँ कब और कैसे लेंगे? अपने शब्दों में बताइए।",
        "en": "When and how will you take these medicines? Tell me in your own words.",
    },
    "teachback_passed": {
        "ta": "சரியாகச் சொன்னீர்கள்! விரைவில் குணமடையுங்கள்.",
        "hi": "बिल्कुल सही! जल्दी ठीक हो जाइए।",
        "en": "That's right! Get well soon.",
    },
    "teachback_doctor": {
        "ta": "பரவாயில்லை. மருத்துவர் அல்லது மருந்தாளர் உங்களுக்கு மீண்டும் விளக்குவார்.",
        "hi": "कोई बात नहीं। डॉक्टर या फार्मासिस्ट आपको फिर से समझाएँगे।",
        "en": "That's alright. The doctor or pharmacist will explain it to you again.",
    },
    "done": {
        "ta": "நன்றி. விரைவில் குணமடையுங்கள்.",
        "hi": "धन्यवाद। जल्दी ठीक हो जाइए।",
        "en": "Thank you. Get well soon.",
    },
    "in_consult": {
        "ta": "மருத்துவர் உங்களைப் பார்க்கிறார்.",
        "hi": "डॉक्टर आपको देख रहे हैं।",
        "en": "The doctor is seeing you now.",
    },
}

# Read-back clause templates per language.
CLAUSES: dict[str, dict[str, str]] = {
    "who": {"ta": "{name}, {age} வயது", "hi": "{name}, उम्र {age}", "en": "{name}, age {age}"},
    "who_noage": {"ta": "{name}", "hi": "{name}", "en": "{name}"},
    "problem": {"ta": "பிரச்சனை: {value}", "hi": "तकलीफ़: {value}", "en": "problem: {value}"},
    "days": {"ta": "{n} நாளாக", "hi": "{n} दिन से", "en": "for {n} days"},
    "day1": {"ta": "1 நாளாக", "hi": "1 दिन से", "en": "for 1 day"},
    "today": {"ta": "இன்று முதல்", "hi": "आज से", "en": "since today"},
    "severity": {"ta": "தீவிரம் {n}/5", "hi": "तकलीफ़ {n}/5", "en": "severity {n} out of 5"},
    "meds": {"ta": "மருந்துகள்: {value}", "hi": "दवाइयाँ: {value}", "en": "medicines: {value}"},
    "no_meds": {"ta": "மருந்து எதுவும் இல்லை", "hi": "कोई दवा नहीं", "en": "no medicines"},
    "allergy": {"ta": "ஒவ்வாமை: {value}", "hi": "एलर्जी: {value}", "en": "allergies: {value}"},
    "no_allergy": {"ta": "ஒவ்வாமை இல்லை", "hi": "कोई एलर्जी नहीं", "en": "no allergies"},
}
_SEP = {"ta": ". ", "hi": "। ", "en": ". "}

# Fail-safe only: used when the RedFlagGate agent itself raises. Substring match.
_FALLBACK_FLAGS: list[tuple[str, str, dict[str, str], tuple[str, ...]]] = [
    ("chest_pain", "Chest pain", {"ta": "நெஞ்சு வலி", "hi": "सीने में दर्द", "en": "Chest pain"},
     ("chest pain", "nenju vali", "நெஞ்சு வலி", "நெஞ்சுவலி", "seene mein dard", "सीने में दर्द",
      "chhati mein dard", "छाती में दर्द")),
    ("breathlessness", "Breathlessness", {"ta": "மூச்சுத் திணறல்", "hi": "सांस फूलना", "en": "Breathlessness"},
     ("breathless", "can't breathe", "moochu vaangu", "மூச்சு வாங்கு", "மூச்சுத் திணறல்",
      "saans phool", "सांस फूल", "साँस फूल", "saans nahi")),
    ("unconscious", "Unconscious / fainted", {"ta": "மயக்கம்", "hi": "बेहोशी", "en": "Unconscious"},
     ("unconscious", "fainted", "மயங்கி விழு", "behosh", "बेहोश")),
    ("seizure", "Seizure / fits", {"ta": "வலிப்பு", "hi": "दौरा / मिर्गी", "en": "Seizure"},
     ("seizure", "fits", "valippu", "வலிப்பு", "mirgi", "मिर्गी", "दौरा पड़")),
    ("stroke_signs", "Stroke signs", {"ta": "பக்கவாத அறிகுறி", "hi": "लकवे के लक्षण", "en": "Stroke signs"},
     ("face drooping", "slurred speech", "paralysis", "lakwa", "लकवा", "பக்கவாதம்")),
    ("heavy_bleeding", "Heavy bleeding", {"ta": "அதிக ரத்தப்போக்கு", "hi": "बहुत खून बहना", "en": "Heavy bleeding"},
     ("heavy bleeding", "ரத்தம் நிறைய", "bahut khoon", "बहुत खून")),
]


class _SafeDict(dict[str, Any]):
    def __missing__(self, key: str) -> str:
        return ""


def text_for(key: str, lang: Language, **values: Any) -> str:
    """Template text: `clinical.prompts.render` when it has `key`, else the fallback above."""
    try:
        from ..clinical import prompts

        rendered = prompts.render(key, lang, **values)
        if isinstance(rendered, str) and rendered.strip():
            return rendered.strip()
    except Exception:  # noqa: BLE001 - template missing/unfinished -> engine fallback
        pass
    template = TEXTS.get(key, {}).get(lang) or TEXTS.get(key, {}).get("en", key)
    return " ".join(template.format_map(_SafeDict(values)).split()).replace(" ,", ",").strip(" ,")


def make_prompt(
    key: str, lang: Language, expects: str = "speech", prefix: str | None = None,
    choices: list[str] | None = None, **values: Any
) -> Prompt:
    native = text_for(key, lang, **values)
    english = text_for(key, "en", **values)
    if prefix:
        native = f"{text_for(prefix, lang)} {native}"
        english = f"{text_for(prefix, 'en')} {english}"
    return Prompt(text_native=native, text_en=english, expects=expects, choices=choices)  # type: ignore[arg-type]


# --------------------------------------------------------------------------- effects


@dataclass
class Effects:
    """Side effects of a turn. `live=False` is a dry run (sample rehearsal): nothing is
    saved, broadcast or allocated."""

    live: bool = True

    def save(self, session: Session) -> None:
        if self.live:
            session.updated_at = utc_now_iso()
            db.save_session(session)

    def publish(self, type_: str, data: Any) -> None:
        if self.live:
            from ..api.ws import publish_event

            publish_event(type_, data)  # type: ignore[arg-type]


_locks: dict[str, asyncio.Lock] = {}


def _lock_for(session_id: str) -> asyncio.Lock:
    lock = _locks.get(session_id)
    if lock is None:
        lock = _locks[session_id] = asyncio.Lock()
    return lock


@lru_cache(maxsize=8)
def _rules_registry_for(settings_json: str) -> ProviderRegistry:
    from ..config import Settings

    settings = Settings.model_validate_json(settings_json).model_copy(update={"llm_provider": "rules"})
    return ProviderRegistry(settings, piper_available=False)


def rules_registry(registry: ProviderRegistry) -> ProviderRegistry:
    """Same settings, no LLM: scripted sample turns stay deterministic."""
    return _rules_registry_for(registry.settings.model_dump_json())


# --------------------------------------------------------------------------- guarded agent calls


async def _guard(
    ctx: AgentContext, agent: str, action: str, call: Callable[[], Awaitable[T]],
    fallback: Callable[[], T], note: str
) -> T:
    sw = Stopwatch()
    try:
        return await call()
    except Exception as exc:  # noqa: BLE001 - an agent failure must never break the kiosk
        log.warning("%s.%s failed: %s", agent, action, type(exc).__name__)
        ctx.trace(agent, f"{action}_failed", type(exc).__name__, f"fallback: {note}",
                  "rules", "rules", sw.ms)
        return fallback()


def _fallback_flags(text: str, lang: Language) -> list[RedFlag]:
    low = (text or "").lower()
    found: list[RedFlag] = []
    for code, label_en, labels, patterns in _FALLBACK_FLAGS:
        for pattern in patterns:
            if pattern.lower() in low:
                found.append(RedFlag(code=code, label_en=label_en,
                                     label_native=labels.get(lang, label_en), matched=pattern))
                break
    return found


async def _check_flags(ctx: AgentContext, s: Session, text: str) -> list[RedFlag]:
    return await _guard(
        ctx, "RedFlagGate", "check",
        lambda: redflags.check(ctx, text, s.intake),
        lambda: _fallback_flags(text, s.language),
        "built-in keyword safety net",
    )


async def _extract(ctx: AgentContext, s: Session, text: str) -> IntakeDelta:
    return await _guard(
        ctx, "IntakeAgent", "extract",
        lambda: intake_agent.extract(ctx, text, s.language),
        IntakeDelta, "engine number/duration rules only",
    )


async def _route(ctx: AgentContext, s: Session) -> Triage:
    return await _guard(
        ctx, "TriageAgent", "route",
        lambda: triage.route(ctx, s.intake),
        lambda: Triage(department="general", confidence=0.0,
                       reasons=["Triage unavailable: default General Medicine for review"],
                       decided_by="rules", needs_review=True),
        "General Medicine + needs_review",
    )


# --------------------------------------------------------------------------- helpers


def _extra(s: Session) -> dict[str, Any]:
    extra = s.intake.extra
    extra.setdefault("asked", [])
    extra.setdefault("answers", {})
    extra.setdefault("none_fields", [])
    extra.setdefault("turns", [])
    extra.setdefault("clip_ids", [])
    extra.setdefault("clips", {})
    extra.setdefault("corrections", [])
    return extra


def _apply(s: Session, delta: IntakeDelta, *, allow_name: bool, allow_complaint: bool) -> None:
    """Merge a delta, protecting engine keys and stage-owned fields."""
    delta = delta.model_copy(deep=True)
    delta.extra = {k: v for k, v in delta.extra.items() if k not in ENGINE_KEYS}
    if not allow_name and s.intake.name:
        delta.name = None
    if not allow_complaint and s.intake.complaint_text:
        delta.complaint_text = None
    extra = s.intake.extra
    merged = delta.apply(s.intake)
    extra.update(merged.extra)
    merged.extra = extra  # keep the same dict: handlers hold references to it
    s.intake = merged
    if s.intake.age is not None and s.intake.age_group is None:
        s.intake.age_group = rules.age_group(s.intake.age)  # type: ignore[assignment]


_NAME_PREFIXES = (
    "என்னுடைய பெயர்", "என் பெயர்", "என் பேரு", "என் பேர்", "என்னோட பேரு", "நான்",
    "en peyar", "en per", "en peru", "ennoda peru", "naan",
    "मेरा नाम", "मैं", "mera naam", "main",
    "my name is", "my name's", "i am", "i'm", "this is", "name is",
)
_NAME_SUFFIXES = ("है", "hai", "हूँ", "हूं", "hoon", "hun", "ஆகும்", "here")


def guess_name(text: str) -> str | None:
    """Rules fallback for the name stage: drop "my name is ...", keep the first phrase."""
    value = " ".join((text or "").split())
    low = value.lower()
    for prefix in _NAME_PREFIXES:
        idx = low.find(prefix)
        after = low[idx + len(prefix): idx + len(prefix) + 1]
        if idx != -1 and idx <= 3 and after in ("", " ", ",", ":", "-"):
            value = value[idx + len(prefix):]
            break
    value = re.split(r"[,.;!?।\n]", value.strip(" ,.:-"), maxsplit=1)[0].strip()
    words = [w for w in value.split() if not any(ch.isdigit() for ch in w)]
    while words and words[-1].lower() in _NAME_SUFFIXES:
        words.pop()
    words = words[:3]
    if not words:
        return None
    name = " ".join(words)
    return name.title() if name.isascii() else name


def _fmt_num(value: float) -> str:
    return str(round(value)) if abs(value - round(value)) < 0.05 else f"{value:g}"


def _symptom_labels(symptoms: list[str], lang: Language) -> list[str]:
    labels: list[str] = []
    table: dict[str, Any] = {}
    try:
        from ..clinical import lexicon

        table = getattr(lexicon, "SYMPTOMS", {}) or {}
    except Exception:  # noqa: BLE001
        table = {}
    for symptom in symptoms:
        forms = (table.get(symptom) or {}).get(lang) if lang != "en" else None
        labels.append(forms[0] if forms else symptom.replace("_", " "))
    return labels


def readback_summary(intake: Intake, lang: Language) -> str:
    """One spoken paragraph of what was understood, in the patient's language."""
    c = lambda key, **v: CLAUSES[key][lang].format(**v)
    none_fields = set(intake.extra.get("none_fields", []))
    parts: list[str] = []
    if intake.name:
        parts.append(c("who", name=intake.name, age=intake.age) if intake.age else c("who_noage", name=intake.name))
    problem = ", ".join(_symptom_labels(intake.symptoms, lang)) if intake.symptoms else intake.complaint_text
    if problem:
        parts.append(c("problem", value=problem.strip().rstrip(".।!?")))
    if intake.duration_days is not None:
        d = intake.duration_days
        parts.append(c("today") if d < 1 else c("day1") if round(d) == 1 else c("days", n=_fmt_num(d)))
    if intake.severity_1to5 is not None:
        parts.append(c("severity", n=intake.severity_1to5))
    if intake.medicines:
        parts.append(c("meds", value=", ".join(intake.medicines)))
    elif "medicines" in none_fields:
        parts.append(c("no_meds"))
    if intake.allergies:
        parts.append(c("allergy", value=", ".join(intake.allergies)))
    elif "allergies" in none_fields:
        parts.append(c("no_allergy"))
    return _SEP[lang].join(parts)


def _readback_prompt(s: Session, prefix: str | None = None) -> Prompt:
    return Prompt(
        text_native=((text_for(prefix, s.language) + " ") if prefix else "")
        + text_for("readback", s.language, summary=readback_summary(s.intake, s.language)),
        text_en=((text_for(prefix, "en") + " ") if prefix else "")
        + text_for("readback", "en", summary=readback_summary(s.intake, "en")),
        expects="yes_no",
    )


def _dept_values(dept_id: DepartmentId, lang: Language) -> dict[str, Any]:
    dept = DEPARTMENTS[dept_id]
    room_no = "".join(ch for ch in dept.room if ch.isdigit())
    return {"department": dept.name(lang), "room": dept.room, "room_no": room_no}


def _token_prompt(s: Session, key: str, expects: str = "none") -> Prompt:
    assert s.token is not None
    values = lambda lang: {"token": s.token.token, **_dept_values(s.token.department, lang)}  # type: ignore[union-attr]
    return Prompt(
        text_native=text_for(key, s.language, **values(s.language)),
        text_en=text_for(key, "en", **values("en")),
        expects=expects,  # type: ignore[arg-type]
    )


def spoken_token(token: str) -> str:
    """"DN-012" -> "D N 12" (clearer for TTS in every language)."""
    letters, _, digits = token.partition("-")
    return f"{' '.join(letters)} {int(digits) if digits.isdigit() else digits}".strip()


def announcements(item: QueueItem) -> dict[str, str]:
    """Board announcement for a called token in ta, hi and en."""
    out: dict[str, str] = {}
    for lang in ("ta", "hi", "en"):
        out[lang] = text_for(
            "announce_token", lang, token=item.token, token_spoken=spoken_token(item.token),
            **_dept_values(item.department, lang),  # type: ignore[arg-type]
        )
    return out


def _snapshot(intake: Intake) -> dict[str, Any]:
    return intake.model_dump(include=set(CLIP_FIELDS))


def _changed_fields(before: dict[str, Any], after: Intake) -> list[str]:
    now = _snapshot(after)
    return [field for field in CLIP_FIELDS if before.get(field) != now.get(field)]


def _new_session_id() -> str:
    return uuid.uuid4().hex[:12]


# --------------------------------------------------------------------------- public API


async def create_session(
    language: Language, channel: str = "kiosk", *, registry: ProviderRegistry | None = None,
    fx: Effects | None = None, patient: dict[str, Any] | None = None, demo: bool = False,
) -> Session:
    """`POST /api/sessions`: new session at stage "consent" with the consent prompt.

    A signed-in `patient` (row from `db.patients`) is linked to the session and their name is
    already known, so consent goes straight to the complaint. A `demo` session (scripted
    sample, no login) is marked `intake.extra.demo` and otherwise behaves as before."""
    fx = fx or Effects()
    extra: dict[str, Any] = {"channel": channel}
    if demo:
        extra["demo"] = True
        patient = None
    if patient:
        extra["patient_id"] = patient["id"]
    session = Session(
        id=_new_session_id(),
        language=language,
        stage="consent",
        prompt=make_prompt("consent", language, expects="yes_no"),
        intake=Intake(name=(patient or {}).get("name") or None, extra=extra),
    )
    ctx = AgentContext(session=session, providers=registry or get_registry(), record=fx.live)
    ctx.trace(AGENT, "create_session", f"lang={language} channel={channel}" + (" demo" if demo else ""),
              "stage=consent", "rules", "rules", 0.0)
    fx.save(session)
    if patient and fx.live:
        db.link_session_patient(session.id, patient["id"])
    return session


def get_session_or_404(session_id: str) -> Session:
    session = db.get_session(session_id)
    if session is None:
        raise ApiError(404, "not_found", f"Session {session_id} does not exist")
    return session


async def handle_utterance(
    session_id: str, text: str, source: UtteranceSource, *,
    registry: ProviderRegistry | None = None, confidence: float | None = None,
) -> TurnResult:
    """`POST /api/sessions/{id}/utterance`: advance the stage machine by one patient turn."""
    text = scrub(" ".join((text or "").split()))
    if not text:
        raise ApiError(400, "empty_utterance", "Say or type something first.")
    if len(text) > 2000:
        raise ApiError(413, "payload_too_large", "Utterance is too long (max 2000 characters).")
    registry = registry or get_registry()
    if source == "sample":
        registry = rules_registry(registry)
    async with _lock_for(session_id):
        session = get_session_or_404(session_id)
        ctx = AgentContext(session=session, providers=registry)
        await run_turn(ctx, session, text, source, Effects(), confidence=confidence)
        return TurnResult(session=session, transcript=text, trace=ctx.events)


async def run_turn(
    ctx: AgentContext, s: Session, text: str, source: UtteranceSource, fx: Effects,
    confidence: float | None = None,
) -> None:
    """One patient turn on an in-memory session (live or dry run)."""
    sw = Stopwatch()
    text = scrub(text)  # Aadhaar numbers and OTPs never reach the transcript, summary or trace.
    extra = _extra(s)
    stage_before = s.stage
    current = extra.get("current_question") if s.stage == "followups" else None
    turn_index = len(s.intake.transcript_native)
    s.intake.transcript_native.append(text)
    extra["clip_ids"].append(None)
    extra["turns"].append({"stage": stage_before, "question": (current or {}).get("id"),
                           "source": source, "fields": [], "confidence": confidence})
    before = _snapshot(s.intake)

    if s.stage in PRE_TOKEN:
        flags = await _check_flags(ctx, s, text)
        if flags:
            await _enter_emergency(ctx, s, flags, fx)
        elif s.stage != "consent" and any(t in STOP_WORDS for t in rules.tokens(text)):
            _withdraw(ctx, s)
        else:
            await _PRE_TOKEN_HANDLERS[s.stage](ctx, s, text, fx)
    else:
        await _post_token(ctx, s, text, fx)

    turns = s.intake.extra.get("turns", [])
    if s.intake.transcript_native and turn_index < len(turns):
        turns[turn_index]["fields"] = _changed_fields(before, s.intake)
    ctx.trace(AGENT, "turn", f"{stage_before} ({source}): {len(text)} chars",
              f"-> {s.stage}", "rules", "rules", sw.ms)
    fx.save(s)


# --------------------------------------------------------------------------- stage handlers


async def _consent(ctx: AgentContext, s: Session, text: str, fx: Effects) -> None:
    extra = s.intake.extra
    if rules.is_yes(text, s.language):
        extra["consent"] = True
        extra["consent_ts"] = utc_now_iso()
        if extra.get("patient_id") and s.intake.name:  # signed in: name already known
            s.stage = "complaint"
            s.prompt = make_prompt("ask_complaint", s.language, name=s.intake.name)
            ctx.trace(AGENT, "consent", "spoken consent", "given -> complaint (signed-in patient)",
                      "rules", "rules", 0.0)
            return
        s.stage = "name"
        s.prompt = make_prompt("ask_name", s.language)
        ctx.trace(AGENT, "consent", "spoken consent", "given -> name", "rules", "rules", 0.0)
    elif rules.is_no(text, s.language):
        extra["consent"] = False
        s.intake.transcript_native.clear()
        for key in ("turns", "clip_ids"):
            extra[key] = []
        s.stage = "done"
        s.prompt = make_prompt("consent_declined", s.language, expects="none")
        ctx.trace(AGENT, "consent", "spoken refusal", "declined -> done (nothing kept)",
                  "rules", "rules", 0.0)
    else:
        s.prompt = make_prompt("consent", s.language, expects="yes_no", prefix="sorry")
        ctx.trace(AGENT, "consent", "unclear answer", "ask again", "rules", "rules", 0.0)


def _withdraw(ctx: AgentContext, s: Session) -> None:
    """'Stop' at any point: consent withdrawn, answers deleted (DPDP s.6(4))."""
    s.intake = Intake(extra={"channel": s.intake.extra.get("channel", "kiosk"), "consent": False,
                             "withdrawn": True})
    s.stage = "done"
    s.prompt = make_prompt("stopped", s.language, expects="none")
    ctx.trace(AGENT, "withdraw", "patient said stop", "answers deleted -> done", "rules", "rules", 0.0)


async def _name(ctx: AgentContext, s: Session, text: str, fx: Effects) -> None:
    delta = await _extract(ctx, s, text)
    if delta.name is None:
        delta.name = guess_name(text)
    if delta.age is None:
        delta.age = rules.parse_age(text, s.language, asked=True)
    _apply(s, delta, allow_name=True, allow_complaint=False)
    if not s.intake.name:
        s.prompt = make_prompt("ask_name", s.language, prefix="sorry")
        return
    s.stage = "complaint"
    s.prompt = make_prompt("ask_complaint", s.language, name=s.intake.name)


async def _complaint(ctx: AgentContext, s: Session, text: str, fx: Effects) -> None:
    delta = await _extract(ctx, s, text)
    if delta.complaint_text is None:
        delta.complaint_text = text
    if delta.duration_days is None:
        delta.duration_days = rules.parse_duration_days(text, s.language)
    _apply(s, delta, allow_name=False, allow_complaint=True)
    guess = await _route(ctx, s)
    s.intake.extra["dept_guess"] = guess.department
    ctx.trace(AGENT, "dept_guess", "complaint", guess.department, "rules", guess.decided_by, 0.0)
    await _ask_next(ctx, s)


async def _followup_answer(ctx: AgentContext, s: Session, text: str, fx: Effects) -> None:
    extra = s.intake.extra
    current = extra.get("current_question") or {}
    qid, field = current.get("id", "?"), current.get("field", "")
    extra["answers"][qid] = text
    if qid in DANGER_IDS and field.startswith("extra."):
        confidence = (extra["turns"][-1] if extra["turns"] else {}).get("confidence")
        await _danger_answer(ctx, s, text, qid, field[6:], confidence, fx)
        return
    delta = await _extract(ctx, s, text)
    no = rules.is_no(text, s.language)
    if field == "duration_days" and delta.duration_days is None:
        delta.duration_days = rules.parse_duration_days(text, s.language)
    elif field == "severity_1to5" and delta.severity_1to5 is None:
        n = rules.parse_number(text, s.language)
        if n is not None:
            delta.severity_1to5 = max(1, min(5, round(n)))
    elif field == "age" and delta.age is None:
        n = rules.parse_number(text, s.language)
        delta.age = int(n) if n is not None and 0 < n < 120 else None
    elif field in ("medicines", "allergies") and not getattr(delta, field):
        if no:
            if field not in extra["none_fields"]:
                extra["none_fields"].append(field)
        else:
            setattr(delta, field, [text[:120]])
    elif field == "pregnant" and delta.pregnant is None:
        delta.pregnant = False if no else True if rules.is_yes(text, s.language) else None
    elif field.startswith("extra.") and field[6:] not in delta.extra:
        delta.extra[field[6:]] = False if no else True if rules.is_yes(text, s.language) else text
    previous = {k: getattr(s.intake, k) for k in ("pregnant", "age", "age_group")}
    _apply(s, delta, allow_name=False, allow_complaint=False)
    # Cross-utterance combinations (e.g. pregnant + bleeding): re-run the gate on everything.
    if any(getattr(s.intake, k) != v for k, v in previous.items()):
        flags = await _check_flags(ctx, s, " . ".join(s.intake.transcript_native))
        if flags:
            await _enter_emergency(ctx, s, flags, fx)
            return
    await _ask_next(ctx, s)


def strict_yes_no(text: str, lang: Language, confidence: float | None = None) -> bool | None:
    """Answer to a danger question: True (yes, danger present), False (no) or None (unclear).

    Only a bare yes or a bare no counts (fillers like "जी" allowed). Anything longer, both
    words, neither word, or a low speech-recognition confidence is unclear: "नहीं पी पा रहा"
    to "Is the child unable to drink?" must not be read as "no danger".
    """
    if confidence is not None and confidence < MIN_STT_CONFIDENCE:
        return None
    rules.is_yes("", lang)  # make sure the lexicon's yes/no words are merged in
    toks = [t.strip(".") for t in rules.tokens(text)]
    if not toks or not _only_yes_no(text):
        return None
    yes = any(t in rules.YES_WORDS and t not in _YES_NO_FILLER for t in toks)
    no = any(t in rules.NO_WORDS for t in toks)
    if yes == no:
        return None
    return yes


def _only_yes_no(text: str) -> bool:
    for tok in rules.tokens(text):
        tok = tok.strip(".")
        if tok and tok not in rules.YES_WORDS and tok not in rules.NO_WORDS and tok not in _YES_NO_FILLER:
            return False
    return True


async def _danger_answer(
    ctx: AgentContext, s: Session, text: str, qid: str, key: str, confidence: float | None,
    fx: Effects,
) -> None:
    """Danger follow-up: a clear yes raises the flag, a clear no clears it, an unclear answer
    is asked again once and then left for staff (needs_review), never flagged automatically."""
    extra = s.intake.extra
    verdict = strict_yes_no(text, s.language, confidence)
    if verdict is None:
        reasked: list[str] = extra.setdefault("reasked", [])
        if qid not in reasked:
            reasked.append(qid)
            s.prompt = Prompt(
                text_native=f"{text_for('sorry', s.language)} {text_for('danger_reask', s.language)} "
                f"{s.prompt.text_native}",
                text_en=f"{text_for('sorry', 'en')} {text_for('danger_reask', 'en')} {s.prompt.text_en}",
                expects="yes_no",
            )
            ctx.trace(AGENT, "danger_unclear", f"{qid}: {text[:60]}", "ask again once", "rules", "rules", 0.0)
            return
        unclear: list[str] = extra.setdefault("unclear_answers", [])
        if qid not in unclear:
            unclear.append(qid)
        ctx.trace(AGENT, "danger_unclear", f"{qid}: {text[:60]}",
                  "still unclear -> no flag, needs staff review", "rules", "rules", 0.0)
        await _ask_next(ctx, s)
        return
    extra[key] = verdict
    ctx.trace(AGENT, "danger_answer", qid, "yes" if verdict else "no", "rules", "rules", 0.0)
    if verdict:
        flags = await _check_flags(ctx, s, " . ".join(s.intake.transcript_native))
        if flags:
            await _enter_emergency(ctx, s, flags, fx)
            return
    await _ask_next(ctx, s)


async def _ask_next(ctx: AgentContext, s: Session) -> None:
    extra = s.intake.extra
    asked: list[str] = extra["asked"]
    question: Question | None = None
    if len(asked) < MAX_FOLLOWUPS:
        question = await _guard(
            ctx, "FollowUpPlanner", "next_question",
            lambda: followup.next_question(ctx, s.intake, extra.get("dept_guess"), list(asked)),
            lambda: None, "skip to read-back",
        )
    if question is not None and question.id in asked:
        question = None  # never loop on the same question
    if question is not None:
        asked.append(question.id)
        extra["current_question"] = {"id": question.id, "field": question.field}
        s.stage = "followups"
        s.prompt = question.prompt
        return
    extra.pop("current_question", None)
    s.stage = "readback"
    s.prompt = _readback_prompt(s)


_CORRECTABLE = ("name", "age", "duration_days", "severity_1to5", "medicines", "allergies",
                "symptoms", "body_site", "pregnant")


async def _readback(ctx: AgentContext, s: Session, text: str, fx: Effects) -> None:
    extra = s.intake.extra
    if rules.is_yes(text, s.language):
        extra.pop("awaiting_correction", None)
        await _confirm(ctx, s, fx)
        return
    said_no = rules.is_no(text, s.language)
    rest = rules.strip_yes_no(text) if said_no else text
    if rest:
        sw = Stopwatch()
        before = {k: getattr(s.intake, k) for k in _CORRECTABLE}
        delta = await _extract(ctx, s, rest)
        if delta.duration_days is None:
            delta.duration_days = rules.parse_duration_days(rest, s.language)
        if delta.age is None:
            delta.age = rules.parse_age(rest, s.language)
        _apply(s, delta, allow_name=True, allow_complaint=False)
        changes = [
            {"field": k, "old": before[k], "new": getattr(s.intake, k), "text": text}
            for k in _CORRECTABLE if getattr(s.intake, k) != before[k]
        ]
        if changes:
            extra["corrections"].extend(changes)
            extra.pop("awaiting_correction", None)
            s.prompt = _readback_prompt(s, prefix="corrected")
            ctx.trace(AGENT, "correction", rest,
                      "; ".join(f"{c['field']}: {c['old']} -> {c['new']}" for c in changes),
                      "rules", "rules", sw.ms)
            return
    if said_no or rest:
        extra["awaiting_correction"] = True
        s.prompt = make_prompt("readback_what", s.language)
        return
    s.prompt = _readback_prompt(s, prefix="sorry")


async def _confirm(ctx: AgentContext, s: Session, fx: Effects) -> None:
    # Final rules pass over the whole transcript before any token is issued.
    flags = await _check_flags(ctx, s, " . ".join(s.intake.transcript_native))
    if flags:
        await _enter_emergency(ctx, s, flags, fx)
        return
    result = await _route(ctx, s)
    if result.red_flags:  # an LLM may add flags, never remove them
        await _enter_emergency(ctx, s, result.red_flags, fx)
        return
    unclear = s.intake.extra.get("unclear_answers") or []
    if unclear:
        result.needs_review = True
        result.reasons.append("Unclear answer to danger question(s): " + ", ".join(unclear)
                              + "; staff please ask again (no flag raised automatically)")
    s.triage = result
    await _issue_token(ctx, s, fx)


async def _issue_token(ctx: AgentContext, s: Session, fx: Effects) -> None:
    assert s.triage is not None
    sw = Stopwatch()
    dept = DEPARTMENTS[s.triage.department]
    item = QueueItem(token="", department=dept.id, room=dept.room, session_id=s.id,
                     patient_name=s.intake.name, needs_review=s.triage.needs_review)
    if fx.live:
        token, _number = db.allocate_token(item, dept.code)
    else:
        token = f"{dept.code}-000"
    item.token = token
    s.token = Token(token=token, department=dept.id, room=dept.room)
    s.stage = "token"
    s.prompt = _token_prompt(s, "token_issued")
    ctx.trace(AGENT, "issue_token",
              f"{dept.id} conf {s.triage.confidence:.2f} ({s.triage.decided_by})",
              f"{token} -> {dept.room}" + (" [needs review]" if s.triage.needs_review else ""),
              "rules", "rules", sw.ms)
    if fx.live:
        doc = await doctor_summary_for(ctx, s)
        item.summary_en = doc.summary_en
        db.upsert_queue_item(item)
        fx.publish("queue.updated", item)


def emergency_destination(s: Session) -> str:
    if s.emergency_counter is not None:
        return f"Counter {s.emergency_counter}"
    if s.emergency_wait_position is not None:
        return f"waitlist #{s.emergency_wait_position}: send staff to the patient"
    return "emergency staff"


def emergency_prompt(s: Session) -> Prompt:
    """Counter n when one is free; otherwise staff come to the patient. Never "wait in a queue"."""
    if s.emergency_counter is not None:
        return make_prompt("emergency", s.language, expects="none", counter=s.emergency_counter,
                           ref=s.emergency_ref or "")
    return make_prompt("emergency_waitlist", s.language, expects="none", ref=s.emergency_ref or "")


async def _enter_emergency(
    ctx: AgentContext, s: Session, flags: list[RedFlag], fx: Effects
) -> None:
    sw = Stopwatch()
    s.stage = "emergency"
    s.intake.extra.pop("current_question", None)
    if fx.live:
        # One SQLite write transaction: reference + lowest free counter, else the waitlist.
        s.emergency_ref, s.emergency_counter, s.emergency_wait_position = db.allocate_emergency(
            s.id, s.emergency_ref, utc_now_iso())
    s.triage = Triage(
        department="general",
        confidence=1.0,
        reasons=[f"Red flag: {f.label_en} (\"{f.matched}\")" for f in flags]
        + [f"Emergency -> {emergency_destination(s)}; not queued"],
        decided_by="rules",
        needs_review=True,
        red_flags=flags,
    )
    s.prompt = emergency_prompt(s)
    alert = redflag_alert(s)
    if fx.live:
        db.add_alert(alert)
        # The open hospital socket gets no phone number and no transcript; the desk loads
        # the full card from GET /api/alerts (desk). The alarm sounds either way.
        fx.publish("redflag.alert", {k: v for k, v in alert.items()
                                     if k not in ("mobile_masked", "transcript_native")})
        fx.publish("counter.updated", counters_event())
    ctx.trace("RedFlagGate", "emergency", ", ".join(f.code for f in flags),
              f"{emergency_destination(s)} + redflag.alert (rules only)", "rules", "rules", sw.ms)


def redflag_alert(s: Session) -> dict[str, Any]:
    """`redflag.alert` payload with the 3-line staff card {what, since, who}."""
    flags = s.triage.red_flags if s.triage else []
    i = s.intake
    if i.duration_days is not None:
        since = "today" if i.duration_days < 1 else f"{_fmt_num(i.duration_days)} day(s)"
    else:
        since = "not stated"
    age = f"{i.age} y" if i.age is not None else (i.age_group or "age unknown")
    lang_name = {"ta": "Tamil", "hi": "Hindi", "en": "English"}[s.language]
    said = "; ".join(f"“{f.matched}”" for f in flags)
    card = {
        "what": ", ".join(f.label_en for f in flags) + (f" (said {said})" if said else ""),
        "since": since,
        "who": f"{i.name or 'Unnamed'}, {age}, speaks {lang_name} -> {emergency_destination(s)}",
    }
    mobile_masked = None
    patient_id = i.extra.get("patient_id")
    if patient_id:
        patient = db.get_patient(patient_id)
        if patient:
            from ..auth import mask_mobile

            mobile_masked = mask_mobile(patient["mobile"])
    return {
        "session_id": s.id,
        "emergency_ref": s.emergency_ref,
        "language": s.language,
        "patient_name": i.name,
        "age": i.age,
        "mobile_masked": mobile_masked,
        "red_flags": [f.model_dump() for f in flags],
        "card": card,
        "counter": s.emergency_counter,
        "wait_position": s.emergency_wait_position,
        "transcript_native": list(i.transcript_native),
        "ts": utc_now_iso(),
        "ack_at": None,
    }


_PRE_TOKEN_HANDLERS: dict[str, Callable[[AgentContext, Session, str, Effects], Awaitable[None]]] = {
    "consent": _consent,
    "name": _name,
    "complaint": _complaint,
    "followups": _followup_answer,
    "readback": _readback,
}


async def _post_token(ctx: AgentContext, s: Session, text: str, fx: Effects) -> None:
    if s.stage == "teachback":
        await _teachback_answer(ctx, s, text, fx)
    elif s.stage in ("token", "civic", "waiting") and s.token:
        s.prompt = _token_prompt(s, "waiting")
    elif s.stage == "consult":
        s.prompt = make_prompt("in_consult", s.language, expects="none")
    # emergency / done: the prompt stays as it is


# --------------------------------------------------------------------------- staff actions


async def doctor_summary_for(ctx: AgentContext, s: Session) -> DoctorSummary:
    return await _guard(
        ctx, "SummaryAgent", "doctor_summary",
        lambda: summary.doctor_summary(ctx, s),
        lambda: fallback_summary(s), "engine template",
    )


def fallback_summary(s: Session) -> DoctorSummary:
    i = s.intake
    none_fields = set(i.extra.get("none_fields", []))
    flags = s.triage.red_flags if s.triage else []
    who = ", ".join(x for x in [i.name or "Patient", f"{i.age} y" if i.age else (i.age_group or "")] if x)
    lines = [
        f"{who}.",
        f"Complaint (patient's words): \"{i.complaint_text.strip().rstrip('.।')}\"" if i.complaint_text else "Complaint: not stated",
        f"Symptoms: {', '.join(x.replace('_', ' ') for x in i.symptoms)}" if i.symptoms else "",
        f"Duration: {_fmt_num(i.duration_days)} day(s)" if i.duration_days is not None else "Duration: not stated",
        f"Severity: {i.severity_1to5}/5" if i.severity_1to5 is not None else "",
        f"Medicines: {', '.join(i.medicines)}" if i.medicines else
        ("Medicines: none" if "medicines" in none_fields else "Medicines: not asked"),
        f"Allergies: {', '.join(i.allergies)}" if i.allergies else
        ("Allergies: none reported" if "allergies" in none_fields else "Allergies: not asked"),
        f"RED FLAGS: {', '.join(f.label_en for f in flags)}" if flags else "Red flags: none",
        "Note (Eye): headache worse with screen use / looking: consider an Eye OPD check"
        if "headache" in i.symptoms and i.extra.get("headache_screen_related") else "",
        SAFETY_COPY_EN,
    ]
    return DoctorSummary(
        session_id=s.id,
        token=s.token.token if s.token else "",
        department=s.token.department if s.token else (s.triage.department if s.triage else "general"),
        summary_en=" ".join(x if x.endswith((".", '."')) else x + "." for x in lines if x),
        fields=i,
        red_flags=flags,
        transcript_native=list(i.transcript_native),
    )


async def doctor_summary(session_id: str, *, registry: ProviderRegistry | None = None) -> DoctorSummary:
    s = get_session_or_404(session_id)
    ctx = AgentContext(session=s, providers=registry or get_registry())
    return await doctor_summary_for(ctx, s)


async def call_token(token: str, *, registry: ProviderRegistry | None = None) -> QueueItem:
    """Doctor calls a token: queue status "called", session -> consult, `token.called`."""
    item = db.get_queue_item(token)
    if item is None:
        raise ApiError(404, "not_found", f"Token {token} is not in today's queue")
    fx = Effects()
    item.status = "called"
    db.upsert_queue_item(item)
    session = db.get_session(item.session_id)
    ctx = AgentContext(session=session, providers=registry or get_registry())
    if session is not None:
        async with _lock_for(session.id):
            session = db.get_session(item.session_id) or session
            if session.token:
                session.token.status = "called"
                if session.stage in ("token", "civic", "waiting", "consult"):
                    session.stage = "consult"
                    session.prompt = _token_prompt(session, "token_called")
            fx.save(session)
    texts = announcements(item)
    ctx.trace("QueueDesk", "call", token, f"called -> {item.room}; announced in ta/hi/en",
              "rules", "rules", 0.0)
    fx.publish("token.called", {**item.model_dump(mode="json"), "announcements": texts})
    fx.publish("queue.updated", item)
    return item


def _fallback_instructions(plan: list[PlanItem], lang: Language) -> tuple[str, str]:
    lines = []
    for p in plan:
        times = [t for t, on in (("morning", p.morning), ("noon", p.noon), ("night", p.night)) if on]
        food = {"before": "before food", "after": "after food", "any": ""}[p.food]
        lines.append(f"{p.medicine} {p.dose}: {', '.join(times) or 'as advised'} {food}, {p.days} days.")
    english = " ".join(" ".join(line.split()) for line in lines)
    return english, english  # no native template available: show English, ask the pharmacist


async def submit_plan(
    session_id: str, items: list[PlanItem], *, registry: ProviderRegistry | None = None,
    approved_by: ApprovedBy | None = None,
) -> tuple[str, str]:
    """Doctor's plan -> instructions in the patient's language; session -> teachback.

    `approved_by` is the signed-in doctor who approved it (kept on the session and the visit)."""
    if not items:
        raise ApiError(400, "empty_plan", "Add at least one medicine to the plan.")
    async with _lock_for(session_id):
        s = get_session_or_404(session_id)
        ctx = AgentContext(session=s, providers=registry or get_registry())
        native, english = await _guard(
            ctx, "TeachBackAgent", "instructions",
            lambda: teachback.instructions(ctx, items, s.language),
            lambda: _fallback_instructions(items, s.language), "English template",
        )
        s.plan = list(items)
        s.approved_by = approved_by
        s.instructions_native = native
        s.teachback = None
        s.stage = "teachback"
        question = make_prompt("teachback_question", s.language)
        s.prompt = Prompt(text_native=f"{native} {question.text_native}",
                          text_en=f"{english} {question.text_en}", expects="speech")
        s.intake.extra["instructions_en"] = english
        ctx.trace(AGENT, "plan", f"{len(items)} item(s)",
                  "instructions -> teachback" + (f"; approved by {approved_by.name}" if approved_by else ""),
                  "rules", "rules", 0.0)
        Effects().save(s)
        item = db.get_queue_item_for_session(s.id)
        if item is not None and item.status != "done":
            item.status = "done"
            db.upsert_queue_item(item)
            Effects().publish("queue.updated", item)
    return native, english


async def _teachback_answer(ctx: AgentContext, s: Session, text: str, fx: Effects) -> None:
    previous = s.teachback.attempts if s.teachback else 0
    result = await _guard(
        ctx, "TeachBackAgent", "check",
        lambda: teachback.check(ctx, text, s.plan, s.language),
        lambda: TeachBack(passed=False, attempts=previous + 1, mismatches=["teach-back unavailable"]),
        "not passed; flag the doctor",
    )
    result.attempts = max(result.attempts, previous + 1)
    s.teachback = result
    if result.passed:
        s.stage = "done"
        s.prompt = make_prompt("teachback_passed", s.language, expects="none")
        return
    _flag_doctor(ctx, s, result, fx)
    if result.attempts < 2:
        # The kiosk re-explains the instructions slowly itself, then asks again.
        s.prompt = make_prompt("teachback_question", s.language)
    else:
        s.stage = "done"
        s.prompt = make_prompt("teachback_doctor", s.language, expects="none")


def _flag_doctor(ctx: AgentContext, s: Session, result: TeachBack, fx: Effects) -> None:
    item = db.get_queue_item_for_session(s.id) if fx.live else None
    if item is not None:
        item.needs_review = True
        db.upsert_queue_item(item)
        fx.publish("queue.updated", item)
    ctx.trace(AGENT, "teachback_flag", f"attempt {result.attempts}",
              "needs pharmacist/doctor: " + (", ".join(result.mismatches) or "mismatch"),
              "rules", "rules", 0.0)


# --------------------------------------------------------------------------- emergency counters

_OCCUPANT_FIELDS = ("emergency_ref", "patient_name", "age", "mobile_masked", "card", "red_flags",
                    "transcript_native")


def counter_view(row: dict[str, Any], *, full: bool = False) -> dict[str, Any]:
    """`GET /api/counters` item: the counter plus its occupant's handoff (from the stored alert)."""
    alert = db.latest_alert(row["session_id"]) if row.get("session_id") else None
    out: dict[str, Any] = {
        "id": row["id"], "status": row["status"], "session_id": row.get("session_id"),
        "assigned_at": row.get("assigned_at"),
    }
    for key in _OCCUPANT_FIELDS:
        out[key] = (alert or {}).get(key, [] if key in ("red_flags", "transcript_native") else None)
    if full:
        for key in ("language", "ts", "ack_at"):
            out[key] = (alert or {}).get(key)
    return out


def waitlist_view() -> list[dict[str, Any]]:
    out = []
    for row in db.list_waitlist():
        s = db.get_session(row["session_id"])
        out.append({"position": row["position"], "session_id": row["session_id"],
                    "emergency_ref": row["emergency_ref"],
                    "patient_name": s.intake.name if s else None, "since_ts": row["since_ts"]})
    return out


def counters_snapshot() -> dict[str, Any]:
    """`GET /api/counters` (desk): {counters, waitlist}."""
    return {"counters": [counter_view(r) for r in db.list_counters()], "waitlist": waitlist_view()}


def counters_event() -> dict[str, Any]:
    """`counter.updated` on the open socket: no phone numbers, no transcripts."""
    counters = [{k: v for k, v in counter_view(r).items() if k not in ("mobile_masked", "transcript_native")}
                for r in db.list_counters()]
    return {"counters": counters, "waitlist_count": len(db.list_waitlist())}


def counter_detail(counter_id: int) -> dict[str, Any]:
    row = db.get_counter(counter_id)
    if row is None:
        raise ApiError(404, "not_found", f"No emergency counter {counter_id}")
    return counter_view(row, full=True)


def with_live_counter(s: Session) -> Session:
    """Session with its current counter / waitlist position from the counters table.

    The release path already saves the session; this keeps a polling kiosk right even if a
    save raced (and shows the waitlist position moving up). Nothing changes once released."""
    if s.stage != "emergency":
        return s
    counter, position = db.emergency_status(s.id)
    if counter is None and position is None:
        return s
    if (counter, position) != (s.emergency_counter, s.emergency_wait_position):
        s.emergency_counter, s.emergency_wait_position = counter, position
        s.prompt = emergency_prompt(s)
    return s


async def _sync_emergency_session(session_id: str, fx: Effects) -> Session | None:
    """Copy a session's counter / waitlist position into it (and its alert) under its lock."""
    async with _lock_for(session_id):
        s = db.get_session(session_id)
        if s is None or s.stage != "emergency":
            return s
        counter, position = db.emergency_status(session_id)
        if (counter, position) == (s.emergency_counter, s.emergency_wait_position):
            return s
        s.emergency_counter, s.emergency_wait_position = counter, position
        s.prompt = emergency_prompt(s)
        fx.save(s)
        alert = redflag_alert(s)
        db.update_alert(session_id, {"counter": counter, "wait_position": position, "card": alert["card"]})
        return s


async def release_counter(counter_id: int, *, registry: ProviderRegistry | None = None) -> dict[str, Any]:
    """Desk frees a counter: its alert is acknowledged, the first waitlisted patient gets it."""
    fx = Effects()
    now = utc_now_iso()
    result = db.release_counter(counter_id, now)
    if result is None:
        raise ApiError(404, "not_found", f"No emergency counter {counter_id}")
    _row, released, assigned = result
    if released:
        db.ack_alert_if_open(released, now)
    if assigned:
        await _sync_emergency_session(assigned, fx)
    for item in db.list_waitlist():  # everyone behind moves up one place
        await _sync_emergency_session(item["session_id"], fx)
    session = db.get_session(assigned or released or "") if (assigned or released) else None
    ctx = AgentContext(session=session, providers=registry or get_registry())
    ctx.trace("EmergencyDesk", "release", f"Counter {counter_id}",
              f"freed{f' -> {assigned}' if assigned else ''}", "rules", "rules", 0.0)
    fx.publish("counter.updated", counters_event())
    row = db.get_counter(counter_id)
    return counter_view(row or {**_row, "status": "free", "session_id": None, "assigned_at": None}, full=True)


# --------------------------------------------------------------------------- evidence clips


def attach_clip(session_id: str, turn: int, clip_id: str) -> Session:
    """Attach an uploaded clip to transcript line `turn` and every field it filled."""
    s = get_session_or_404(session_id)
    extra = _extra(s)
    n = len(s.intake.transcript_native)
    if not 0 <= turn < max(n, 1):
        raise ApiError(400, "bad_turn", f"turn must be between 0 and {max(n - 1, 0)}")
    clip_ids: list[Any] = extra["clip_ids"]
    while len(clip_ids) < n:
        clip_ids.append(None)
    if n:
        clip_ids[turn] = clip_id
    turns = extra["turns"]
    fields = turns[turn].get("fields", []) if turn < len(turns) else []
    for field in fields:
        extra["clips"][CLIP_FIELDS.get(field, field)] = clip_id
    if turn < len(turns) and turns[turn].get("stage") == "complaint":
        extra["clips"].setdefault("complaint", clip_id)
    Effects().save(s)
    return s


# --------------------------------------------------------------------------- sample rehearsal


async def rehearse(
    language: Language, answer_for: Callable[[Session], str | None], *,
    registry: ProviderRegistry | None = None, max_turns: int = 16,
) -> tuple[list[str], str]:
    """Dry-run a scripted patient (rules only, nothing saved). Returns the utterances the
    kiosk will need, one per interactive prompt in order, and the stage it ended in."""
    reg = rules_registry(registry or get_registry())
    fx = Effects(live=False)
    session = await create_session(language, registry=reg, fx=fx)
    said: list[str] = []
    while session.stage in PRE_TOKEN and len(said) < max_turns:
        text = answer_for(session)
        if not text:
            break
        said.append(text)
        ctx = AgentContext(session=session, providers=reg, record=False)
        await run_turn(ctx, session, text, "sample", fx)
    return said, session.stage
