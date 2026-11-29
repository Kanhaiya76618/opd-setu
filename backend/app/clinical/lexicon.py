"""Symptom / body-site lexicon in ta, hi and en, including romanised spellings
(ARCHITECTURE sections 2 and 4). STUB: data to be filled by the clinical agent.

Used by `agents.intake` (extraction) and `agents.triage` (department routing).
Match on lower-cased, whitespace-normalised text; include Tamil and Devanagari script AND
romanised forms (e.g. "pal vali", "daant dard") because browser STT output varies.
"""

from __future__ import annotations

import re
import unicodedata

from ..models import DepartmentId, Language

# canonical symptom (English, snake_case) -> language -> surface forms
def _forms(en: str, ta: str, hi: str, *roman: str) -> dict[Language, list[str]]:
    """First form is the display label; remaining forms are accepted utterances."""
    return {"en": [en], "ta": [ta, *roman], "hi": [hi, *roman]}


# Kept deliberately lay-facing: this is routing vocabulary, never a diagnosis vocabulary.
_SYMPTOM_ROWS = {
    "fever": ("fever", "காய்ச்சல்", "बुखार", "kaaichal", "kaichal", "bukhar"),
    "cough": ("cough", "இருமல்", "खांसी", "irumal", "khansi"),
    "cold": ("cold", "சளி", "जुकाम", "sali", "zukam"),
    "body_ache": ("body ache", "உடம்பு வலி", "बदन दर्द", "udambu vali", "badan dard"),
    "weakness": ("weakness", "சோர்வு", "कमजोरी", "sorvu", "kamzori"),
    "dizziness": ("dizziness", "மயக்கம்", "चक्कर", "mayakkam", "chakkar"),
    "headache": ("headache", "தலை வலி", "सिर दर्द", "thalai vali", "sir dard"),
    "stomach_pain": ("stomach pain", "வயிறு வலி", "पेट दर्द", "vayiru vali", "pet dard"),
    "vomiting": ("vomiting", "வாந்தி", "उल्टी", "vaanthi", "ulti"),
    "diarrhoea": ("loose motions", "வயிற்றுப்போக்கு", "दस्त", "baythi", "dast"),
    "urine_burning": ("burning urine", "சிறுநீர் எரிச்சல்", "पेशाब में जलन", "erichal", "peshab mein jalan"),
    "toothache": ("toothache", "பல் வலி", "दाँत दर्द", "pal vali", "daant dard"),
    "gum_swelling": ("gum swelling", "ஈறு வீக்கம்", "मसूड़े की सूजन", "eeru veengirukku", "masooda sujan"),
    "gum_bleeding": ("bleeding gums", "ஈறில் ரத்தம்", "मसूड़ों से खून", "eeru ratham", "masoodon se khoon"),
    "mouth_ulcer": ("mouth ulcer", "வாய் புண்", "मुंह का छाला", "vaai pun", "munh ka chhala"),
    "ear_pain": ("ear pain", "காது வலி", "कान में दर्द", "kaadhu vali", "kaan dard", "kaan mein dard"),
    "ear_discharge": ("ear discharge", "காதில் சீழ்", "कान से पानी", "kaadhu seel", "kaan se paani"),
    "hearing_loss": ("hearing loss", "கேட்கவில்லை", "सुनाई नहीं देता", "ketkala", "sunai nahi deta"),
    "blocked_nose": ("blocked nose", "மூக்கடைப்பு", "नाक बंद", "mookadaippu", "naak band"),
    "sore_throat": ("sore throat", "தொண்டை வலி", "गले में दर्द", "thondai vali", "gale mein dard"),
    "rash": ("rash", "தடிப்பு", "दाने", "thadippu", "daane"),
    "itching": ("itching", "அரிப்பு", "खुजली", "arippu", "khujli"),
    "pimples": ("pimples", "முகப்பரு", "मुंहासे", "mugaparu", "muhase"),
    "hair_loss": ("hair loss", "முடி உதிர்வு", "बाल झड़ना", "mudi kottudhu", "baal jhadna"),
    "skin_patch": ("white patches", "வெள்ளை தழும்பு", "सफेद दाग", "vellai thazhumbu", "safed daag"),
    "eye_pain": ("eye pain", "கண் வலி", "आंख में दर्द", "kan vali", "aankh dard"),
    "red_eye": ("red eye", "கண் சிவப்பு", "आंख लाल", "kann sivappu", "aankh laal"),
    "blurred_vision": ("blurred vision", "பார்வை மங்கல்", "धुंधला दिखता", "paarvai mangal", "dhundla dikhta"),
    "eye_watering": ("watering eye", "கண் நீர்", "आंख से पानी", "kan neer", "aankh se paani"),
    "joint_pain": ("joint pain", "மூட்டு வலி", "जोड़ों में दर्द", "mutti vali", "moottu vali", "jodon mein dard"),
    "knee_pain": ("knee pain", "முழங்கால் வலி", "घुटने में दर्द", "muzhangal vali", "ghutne mein dard"),
    "back_pain": ("back pain", "முதுகு வலி", "कमर दर्द", "mudhugu vali", "muthugu vali", "kamar dard"),
    "sprain": ("sprain", "சுளுக்கு", "मोच", "sulukku", "moch"),
    "fracture": ("broken bone", "எலும்பு முறிவு", "हड्डी टूट गई", "elumbu murivu", "haddi toot gayi"),
    "pregnancy": ("pregnancy", "கர்ப்பம்", "गर्भावस्था", "karpam", "garbh"),
    "period_pain": ("period pain", "மாதவிடாய் வலி", "माहवारी दर्द", "maadhavidai vali", "mahina dard"),
    "missed_period": ("missed period", "மாதவிடாய் வரவில்லை", "पीरियड नहीं आया", "period varala", "period nahi aaya"),
    "vaginal_discharge": ("white discharge", "வெள்ளைப்படுதல்", "सफेद पानी", "vellai paduthal", "safed paani"),
    "baby_feeding": ("not feeding", "பால் குடிக்கவில்லை", "दूध नहीं पी रहा", "paal kudikala", "doodh nahi pee raha"),
    "breathlessness": ("breathlessness", "மூச்சு விட கஷ்டம்", "सांस फूलना", "moochu vaangala", "saans phoolna"),
    "chest_pain": ("chest pain", "நெஞ்சு வலி", "छाती में दर्द", "nenju vali", "maarbu vali", "chhati mein dard"),
    "anxiety": ("anxiety", "பதட்டம்", "घबराहट", "ghabrahat", "padattam"),
}
SYMPTOMS: dict[str, dict[Language, list[str]]] = {
    key: _forms(*values) for key, values in _SYMPTOM_ROWS.items()
}

# canonical symptom -> departments it points to, with a weight (0..1)
SYMPTOM_DEPARTMENTS: dict[str, dict[DepartmentId, float]] = {}
for _code in ("toothache", "gum_swelling", "gum_bleeding", "mouth_ulcer"):
    SYMPTOM_DEPARTMENTS[_code] = {"dental": .92}
for _code in ("ear_pain", "ear_discharge", "hearing_loss", "blocked_nose", "sore_throat"):
    SYMPTOM_DEPARTMENTS[_code] = {"ent": .90}
for _code in ("rash", "itching", "pimples", "hair_loss", "skin_patch"):
    SYMPTOM_DEPARTMENTS[_code] = {"derm": .88}
for _code in ("eye_pain", "red_eye", "blurred_vision", "eye_watering"):
    SYMPTOM_DEPARTMENTS[_code] = {"eye": .92}
for _code in ("joint_pain", "knee_pain", "back_pain", "sprain", "fracture"):
    SYMPTOM_DEPARTMENTS[_code] = {"ortho": .90}
for _code in ("pregnancy", "period_pain", "missed_period", "vaginal_discharge"):
    SYMPTOM_DEPARTMENTS[_code] = {"obg": .94}
for _code in SYMPTOMS:
    SYMPTOM_DEPARTMENTS.setdefault(_code, {"general": .70})

# canonical body site -> language -> surface forms
BODY_SITES: dict[str, dict[Language, list[str]]] = {
    "tooth": _forms("tooth", "பல்", "दाँत", "pal", "daant"),
    "ear": _forms("ear", "காது", "कान", "kaadhu", "kaan"),
    "eye": _forms("eye", "கண்", "आंख", "kan", "aankh"),
    "chest": _forms("chest", "நெஞ்சு", "छाती", "nenju", "chhati"),
    "knee": _forms("knee", "முழங்கால்", "घुटना", "muzhangal", "ghutna"),
    "back": _forms("back", "முதுகு", "कमर", "mudhugu", "kamar"),
}

# yes / no words per language, for consent and read-back confirmation ("sari", "haan", ...)
YES_WORDS: dict[Language, list[str]] = {"ta": ["சரி", "ஆமா", "ஆம்", "sari", "seri", "aamaa", "aama"], "hi": ["हाँ", "हां", "haan", "han", "जी", "ji"], "en": ["yes", "ok", "okay"]}
NO_WORDS: dict[Language, list[str]] = {"ta": ["இல்லை", "இல்ல", "illa", "illai"], "hi": ["नहीं", "नही", "nahi", "nahin"], "en": ["no", "none"]}

def normalise(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s஀-௿ऀ-ॿ]", " ", unicodedata.normalize("NFC", text or "").lower())).strip()

def matches(text: str, phrase: str) -> bool:
    """Small tolerant matcher for romanised ASR spelling variation."""
    hay, needle = normalise(text), normalise(phrase)
    if not needle:
        return False
    if needle in hay:
        return True
    if needle.isascii() and len(needle) >= 5:
        words = hay.split()
        return any(abs(len(word) - len(needle)) <= 1 and sum(a != b for a, b in zip(word, needle)) <= 1 for word in words)
    return False
