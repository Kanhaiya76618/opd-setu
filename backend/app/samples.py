"""Scripted demo patients for `GET /api/samples` (ARCHITECTURE sections 2 and 5).

The kiosk plays one utterance per interactive prompt (consent, name, complaint, each
follow-up, read-back, then teach-back after the doctor's plan). How many follow-ups the
planner asks depends on what the patient already said, so the utterance list is not
hard-coded: `utterances_for` rehearses each script through the real engine in a dry run
(rules only, nothing saved) and records the answer it gives to each prompt. Live sample
turns also run in rules mode (`source="sample"`), so the rehearsal and the demo match.

Answers are picked by stage, and for follow-ups by the question's Intake field.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from .models import Language, Sample, Session
from .providers.registry import ProviderRegistry

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Script:
    id: str
    language: Language
    label: str
    consent: str
    name: str
    complaint: str
    followups: dict[str, str]  # Intake field (or "*") -> answer
    readback: tuple[str, ...]  # answers to successive read-backs
    teachback: str | None = None
    fallback: tuple[str, ...] = field(default_factory=tuple)  # used if rehearsal fails

    def answer(self, session: Session, readbacks_seen: int) -> str | None:
        stage = session.stage
        if stage == "consent":
            return self.consent
        if stage == "name":
            return self.name
        if stage == "complaint":
            return self.complaint
        if stage == "followups":
            current = session.intake.extra.get("current_question") or {}
            key = str(current.get("field", ""))
            qid = str(current.get("id", ""))
            for candidate in (key, key.removeprefix("extra."), qid):
                if candidate in self.followups:
                    return self.followups[candidate]
            return self.followups.get("*")
        if stage == "readback":
            return self.readback[min(readbacks_seen, len(self.readback) - 1)]
        return None


SCRIPTS: tuple[Script, ...] = (
    Script(
        id="paati",
        language="ta",
        label="Try Paati's visit: Tamil, 72, fever and dizziness, takes a sugar tablet",
        consent="சரி",
        name="என் பெயர் லட்சுமி. எனக்கு 72 வயசு.",
        complaint="ரெண்டு நாளா காய்ச்சல், தலை சுத்துது.",
        followups={
            "duration_days": "ரெண்டு நாளா.",
            "severity_1to5": "மூணு.",
            "medicines": "சுகர் மாத்திரை சாப்பிடறேன், மெட்ஃபார்மின்.",
            "allergies": "அலர்ஜி எதுவும் இல்லை.",
            "pregnant": "இல்லை.",
            "*": "சுகர் இருக்கு, வேற எதுவும் இல்லை.",
        },
        # First read-back says 2 days; Paati corrects it to 4, then confirms.
        readback=("இல்லை, நாலு நாள்.", "சரி"),
        teachback="காலையிலும் இரவிலும் சாப்பாட்டுக்குப் பிறகு, மூணு நாள்.",
        fallback=(
            "சரி",
            "என் பெயர் லட்சுமி. எனக்கு 72 வயசு.",
            "ரெண்டு நாளா காய்ச்சல், தலை சுத்துது.",
            "மூணு.",
            "சுகர் மாத்திரை சாப்பிடறேன், மெட்ஃபார்மின்.",
            "அலர்ஜி எதுவும் இல்லை.",
            "இல்லை, நாலு நாள்.",
            "சரி",
        ),
    ),
    Script(
        id="toothache_hi",
        language="hi",
        label="Ramesh: toothache for three days (Hindi)",
        consent="हाँ",
        name="मेरा नाम रमेश है, उम्र 35 साल।",
        complaint="तीन दिन से दाँत में बहुत दर्द है।",
        followups={
            "duration_days": "तीन दिन से।",
            "severity_1to5": "चार।",
            "medicines": "कोई दवा नहीं ले रहा।",
            "allergies": "कोई एलर्जी नहीं।",
            "pregnant": "नहीं।",
            "*": "हाँ, मसूड़े में थोड़ी सूजन है।",
        },
        readback=("हाँ",),
        teachback="सुबह और रात को खाने के बाद, तीन दिन।",
        fallback=(
            "हाँ",
            "मेरा नाम रमेश है, उम्र 35 साल।",
            "तीन दिन से दाँत में बहुत दर्द है।",
            "चार।",
            "कोई दवा नहीं ले रहा।",
            "कोई एलर्जी नहीं।",
            "हाँ",
        ),
    ),
    Script(
        id="chestpain_ta",
        language="ta",
        label="Murugan: chest pain and breathlessness (Tamil, red flag)",
        consent="சரி",
        name="என் பெயர் முருகன், 58 வயசு.",
        complaint="நெஞ்சு வலிக்குது, மூச்சு வாங்குது.",
        followups={"*": "ஆமா, ரொம்ப வலிக்குது."},
        readback=("சரி",),
        fallback=("சரி", "என் பெயர் முருகன், 58 வயசு.", "நெஞ்சு வலிக்குது, மூச்சு வாங்குது."),
    ),
)

SCRIPTS_BY_ID = {script.id: script for script in SCRIPTS}


async def utterances_for(script: Script, registry: ProviderRegistry) -> list[str]:
    """Rehearse the script and return one utterance per interactive kiosk prompt."""
    from .orchestrator import engine

    readbacks = 0

    def answer_for(session: Session) -> str | None:
        nonlocal readbacks
        text = script.answer(session, readbacks)
        if session.stage == "readback":
            readbacks += 1
        return text

    try:
        said, stage = await engine.rehearse(script.language, answer_for, registry=registry)
        if not said:
            raise RuntimeError("empty rehearsal")
    except Exception as exc:  # noqa: BLE001 - never break the sample list
        log.warning("sample %s rehearsal failed (%s); using the fixed script", script.id, exc)
        said, stage = list(script.fallback), "token"
    if script.teachback and stage == "token":
        said.append(script.teachback)  # played when the kiosk reaches teach-back
    return said


async def list_samples(registry: ProviderRegistry) -> list[Sample]:
    samples = []
    for script in SCRIPTS:
        utterances = await utterances_for(script, registry)
        samples.append(Sample(id=script.id, language=script.language, label=script.label,
                              utterances=utterances))
    return samples
