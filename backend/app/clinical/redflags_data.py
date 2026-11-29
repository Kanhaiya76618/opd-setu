"""Red-flag patterns (ARCHITECTURE section 2): RULES ONLY, safety critical.
STUB: data to be filled by the clinical agent, with tests for every code.

Codes: chest_pain, breathlessness, unconscious, heavy_bleeding, stroke_signs, seizure,
pregnancy_bleeding, child_danger_signs. Include Tamil/Devanagari script and romanised forms.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..models import Language


@dataclass(frozen=True)
class RedFlagRule:
    code: str
    label_en: str
    labels_native: dict[Language, str]
    patterns: dict[Language, list[str]] = field(default_factory=dict)
    # e.g. pregnancy_bleeding needs intake.pregnant; child_danger_signs needs age_group "child"
    requires: tuple[str, ...] = ()
    source: str = ""


def _r(code: str, label: str, ta: str, hi: str, patterns: dict[Language, list[str]], source: str, requires: tuple[str, ...] = ()) -> RedFlagRule:
    return RedFlagRule(code, label, {"en": label, "ta": ta, "hi": hi}, patterns, requires, source)


# Phrases tagged "needs native review" in evidence remain flagged in source comments below.
RED_FLAG_RULES = [
    _r("chest_pain", "Chest pain", "நெஞ்சு வலி", "छाती में दर्द", {"en": ["chest pain", "chest tightness"], "ta": ["நெஞ்சு வலி", "nenju vali", "maarbu vali"], "hi": ["छाती में दर्द", "chhati mein dard", "seene mein dard"]}, "AIIMS Triage Protocol A3"),
    _r("breathlessness", "Severe breathing difficulty", "மூச்சு விட கஷ்டம்", "सांस लेने में कठिनाई", {"en": ["cannot breathe", "breathless"], "ta": ["மூச்சு விட கஷ்டம்", "moochu vaangala", "moochu vida kashtam"], "hi": ["सांस लेने में कठिनाई", "saans phoolna", "saans lene mein kathinai"]}, "AIIMS Triage Protocol A2"),
    _r("unconscious", "Fainting or unresponsiveness", "மயங்கி விழுதல்", "बेहोशी", {"en": ["unconscious", "fainted"], "ta": ["மயங்கி விழுந்த", "mayangi vizhund"], "hi": ["बेहोशी", "behosh ho"]}, "AIIMS Triage Protocol A5-A6"),
    _r("heavy_bleeding", "Active bleeding", "அதிக ரத்தப்போக்கு", "बहुत खून बहना", {"en": ["vomiting blood", "heavy bleeding", "bleeding not stopping"], "ta": ["ரத்தப்போக்கு", "vaanthiyil ratham", "ratham nirkala"], "hi": ["खून की उल्टी", "बहुत खून", "khoon ki ulti", "bleeding nahi ruk"]}, "AIIMS Triage Protocol A7"),
    _r("stroke_signs", "Possible stroke signs", "திடீர் பலவீனம்", "अचानक कमजोरी", {"en": ["face drooping", "slurred speech", "sudden weakness"], "ta": ["vaai konal", "pechu kozharudhu", "thideer kai kaal balam illa"], "hi": ["muh tedha", "bolne mein dikkat", "achanak kamzori"]}, "AIIMS Triage Protocol A4"), # needs native review
    _r("seizure", "Seizure", "வலிப்பு", "दौरा", {"en": ["seizure", "fit"], "ta": ["வலிப்பு", "valippu"], "hi": ["दौरा", "daura"]}, "AIIMS Triage Protocol A5"),
    _r("pregnancy_bleeding", "Bleeding in pregnancy", "கர்ப்பத்தில் ரத்தப்போக்கு", "गर्भावस्था में खून", {"en": ["bleeding", "pregnant bleeding", "bleeding during pregnancy"], "ta": ["ரத்தப்போக்கு", "கர்ப்பம் ரத்தப்போக்கு", "karpam ratham"], "hi": ["खून", "गर्भावस्था में खून", "garbh mein bleeding"]}, "ICMR antenatal danger signals", ("pregnant",)),
    _r("child_danger_signs", "Child danger sign", "குழந்தை அவசர அறிகுறி", "बच्चे में खतरे का संकेत", {"en": ["not drinking", "vomits everything", "very sleepy"], "ta": ["paal kudikala", "ellam vaanthi", "romba thoongudhu"], "hi": ["doodh nahi pee", "sab ulti", "bahut sust"]}, "WHO IMCI danger signs", ("child",)), # needs native review
    _r("severe_allergy", "Severe allergic reaction", "கடுமையான ஒவ்வாமை", "गंभीर एलर्जी", {"en": ["allergy and cannot breathe", "swollen tongue"], "ta": ["naakku veekkam", "allergy moochu kashtam"], "hi": ["jeebh sujan", "allergy saans dikkat"]}, "AIIMS Triage Protocol A1/A11"), # needs native review
    _r("suicidal_talk", "Risk of self-harm", "தற்கொலை எண்ணம்", "आत्महत्या का विचार", {"en": ["kill myself", "suicide", "want to die"], "ta": ["tharkolai", "sethu poga venum"], "hi": ["आत्महत्या", "marna chahta", "khud ko maar"]}, "Research §1a safety escalation"), # needs native review
]
