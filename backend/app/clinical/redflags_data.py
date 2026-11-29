"""Red-flag patterns (ARCHITECTURE section 2): RULES ONLY, safety critical.

Source: docs/research/clinical_civic_evidence.md section 1a (voice-detectable tier "Tier V").
- Adult flags A1-A18: AIIMS Triage Protocol (ATP), Sahu et al., JETS 2020 (PMC7472824).
- Pregnancy flags P1-P5: ICMR Standard Treatment Workflow, Antenatal (Dec 2025) + ATP.
- Child flags C1-C8: WHO IMCI general danger signs + WHO ETAT; C8 from ESI v4.
- Specialty overrides: dental (MJA 2003 / BDJ 2020), derm (SJS/TEN), eye, ortho (cauda equina).

Pattern syntax (see `matches_pattern`):
- a plain phrase matches via `lexicon.matches` (script substring, romanised word-start/fuzzy);
- "a | b" = any alternative; "x + y" = every part must be present somewhere in the text,
  e.g. "pregnan|karpam|garbh + bleed|ratham|khoon".
`answers` lists `Intake.extra` keys from yes/no clarifying follow-ups whose True value raises
the flag (e.g. the ghabrahat question). `requires`: "pregnant" (intake.pregnant is True) or
"child" (age_group == "child").

Phrases labelled [draft] in the research carry `# needs native review`. This list is
versioned config that a clinician must sign off before deployment; an LLM never edits it
and can never clear a flag.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..models import Language
from .lexicon import matches, normalise

RULES_VERSION = "2026-11-29.1"


@dataclass(frozen=True)
class RedFlagRule:
    code: str
    label_en: str
    labels_native: dict[Language, str]
    patterns: dict[Language, list[str]] = field(default_factory=dict)
    requires: tuple[str, ...] = ()
    source: str = ""
    answers: tuple[str, ...] = ()  # Intake.extra keys: True -> flag

    @property
    def label_ta(self) -> str:
        return self.labels_native["ta"]

    @property
    def label_hi(self) -> str:
        return self.labels_native["hi"]


def _r(code: str, label: str, ta: str, hi: str, patterns: dict[Language, list[str]], source: str,
       requires: tuple[str, ...] = (), answers: tuple[str, ...] = ()) -> RedFlagRule:
    return RedFlagRule(code, label, {"en": label, "ta": ta, "hi": hi}, patterns, requires, source, answers)


_NEG_BEFORE = {"no", "not", "without", "never", "denies", "na"}
_NEG_AFTER = {"illa", "illai", "இல்லை", "இல்ல", "nahi", "nahin", "नहीं", "नही", "kidaiyathu", "கிடையாது"}


def _occurrences(hay: str, needle: str) -> list[tuple[int, int]]:
    if needle.isascii():
        return [(m.start(), m.end()) for m in re.finditer(r"(?<![\w])" + re.escape(needle), hay)]
    return [(m.start(), m.end()) for m in re.finditer(re.escape(needle), hay)]


def negated(text: str, phrase: str) -> bool:
    """True only when every exact occurrence is directly negated: "no chest pain",
    "nenju vali illa", "seene mein dard nahi". Fuzzy-only matches are never negated, and a
    negation further away ("chest pain, saans nahi aa rahi") does not count (under-triage
    is the dangerous error)."""
    hay, needle = normalise(text), normalise(phrase)
    spans = _occurrences(hay, needle)
    if not spans:
        return False
    for start, end in spans:
        while end < len(hay) and hay[end] != " ":
            end += 1  # extend to the end of an agglutinated word ("valikkudhu")
        before = hay[:start].split()[-1:]
        after = hay[end:].split()[:1]
        if not ((before and before[0] in _NEG_BEFORE) or (after and after[0] in _NEG_AFTER)):
            return False
    return True


def _part_hit(text: str, part: str) -> bool:
    return any(matches(text, alt.strip()) and not negated(text, alt.strip()) for alt in part.split("|") if alt.strip())


def matches_pattern(text: str, pattern: str) -> bool:
    return all(_part_hit(text, part) for part in pattern.split(" + "))


_BLEED = "bleed|bleeding|ratham|rattham|ரத்த|rathappokku|khoon|खून"
_SUDDEN = "sudden|suddenly|thideer|திடீர்|achanak|अचानक"

RED_FLAG_RULES: list[RedFlagRule] = [
    # ------------------------------------------------------------------ adult (ATP, age ≥14)
    _r("airway_swelling", "Noisy breathing / choking / swollen face, lips or tongue", "மூச்சில் சத்தம் / முகம், உதடு, நாக்கு வீக்கம்", "सांस में सीटी / चेहरे, होंठ, जीभ में सूजन", {
        "en": ["choking", "stridor", "swollen tongue", "swollen lips", "lips swelling", "face swelling"],
        "ta": ["moochu vidumbodhu sattham",  # needs native review
               "naakku veekkam", "udhadu veekkam", "mugam veekkam", "நாக்கு வீக்கம்", "உதடு வீக்கம்", "முகம் வீங்கி"],  # needs native review
        "hi": ["saans mein seeti", "ghar ghar",  # needs native review
               "jeebh sujan", "jeebh mein sujan", "honth sooj", "chehra sooj", "जीभ में सूजन", "होंठ सूज"],  # needs native review
    }, "AIIMS Triage Protocol A1 (airway: stridor, facial angioedema)"),
    _r("breathlessness", "Severe breathing difficulty", "மூச்சு விட கஷ்டம்", "सांस लेने में कठिनाई", {
        "en": ["cannot breathe", "can't breathe", "breathless", "shortness of breath", "difficulty breathing"],
        "ta": ["மூச்சு விட கஷ்டம்", "moochu vida kashtam", "மூச்சு வாங்கு", "மூச்சு வாங்க", "moochu vaangala",  # needs native review
               "moochu vaanguthu", "moochu mutta", "மூச்சு முட்டு"],  # needs native review
        "hi": ["सांस लेने में कठिनाई", "साँस लेने में कठिनाई", "saans lene mein kathinai", "saans phoolna", "saans phool",
               "सांस फूल", "saans nahi aa", "सांस नहीं"],  # needs native review
    }, "AIIMS Triage Protocol A2 (incomplete sentences; acute breathlessness <12 h)"),
    _r("chest_pain", "Chest pain", "நெஞ்சு வலி", "छाती में दर्द", {
        "en": ["chest pain", "chest tightness", "pain in chest", "chest + pain"],
        "ta": ["மார்பு வலி", "maarbu vali", "நெஞ்சு வலி", "nenju vali",  # nenju vali: needs native review
               "நெஞ்சு + வலி", "nenju + vali|valikkudhu", "nenju adaippu"],  # needs native review
        "hi": ["छाती में दर्द", "chhati mein dard", "seene mein dard",  # seene mein dard: needs native review
               "छाती + दर्द", "सीने + दर्द", "chhati|seene + dard"],
    }, "AIIMS Triage Protocol A3 (acute chest pain <24 h); ICMR NSTEMI STW", answers=("ghabrahat_danger",)),
    _r("stroke_signs", "Possible stroke signs (sudden weakness, face droop, slurred speech)", "திடீர் கை கால் பலவீனம் / வாய் கோணல்", "अचानक कमजोरी / मुंह टेढ़ा", {
        "en": ["face drooping", "slurred speech", "sudden weakness", "one side weak", "cannot move arm"],
        "ta": ["vaai konal", "vaai kOnal", "pechu kozharudhu", "kai kaal thideer", "thideer kai kaal",  # needs native review
               "வாய் கோணல்", "பேச்சு குழறு"],  # needs native review
        "hi": ["muh tedha", "munh tedha", "bolne mein dikkat", "achanak kamzori", "haath pair sunn",  # needs native review
               "मुंह टेढ़ा", "बोलने में दिक्कत"],  # needs native review
    }, "AIIMS Triage Protocol A4 (limb weakness <24 h, suspected stroke)"),
    _r("seizure", "Seizure / fit", "வலிப்பு", "दौरा", {
        "en": ["seizure", "fits", "convulsion", "had a fit"],
        "ta": ["வலிப்பு", "valippu", "kakka valippu"],
        "hi": ["दौरा", "daura", "mirgi", "मिर्गी"],
    }, "AIIMS Triage Protocol A5 (active seizure); WHO ETAT convulsion"),
    _r("unconscious", "Fainting or not responding", "மயங்கி விழுதல் / சுயநினைவு இல்லை", "बेहोशी", {
        "en": ["unconscious", "fainted", "passed out", "not responding", "collapsed"],
        "ta": ["மயங்கி விழு", "mayangi vizhund", "mayangi vizhunth",  # needs native review
               "suya ninaivu illa", "சுயநினைவு இல்லை", "நினைவு இழந்"],
        "hi": ["बेहोश", "behosh", "behoshi", "होश नहीं"],  # behosh ho gaye: needs native review
    }, "AIIMS Triage Protocol A5-A6 (AVPU < Alert; syncope)", answers=("mayakkam_fainted",)),
    _r("heavy_bleeding", "Active bleeding (vomiting/coughing blood, bleeding not stopping)", "அதிக ரத்தப்போக்கு", "बहुत खून बहना", {
        "en": ["vomiting blood", "coughing blood", "blood in vomit", "heavy bleeding", "bleeding not stopping", "nose bleeding"],
        "ta": ["vaanthiyil ratham", "vaandhiyil ratham", "irumbinaal ratham", "irumalil ratham", "mookil ratham",
               "வாந்தியில் ரத்தம்", "இருமலில் ரத்தம்", "மூக்கில் ரத்தம்", "ratham nikkala", "ratham nirkala"],  # needs native review
        "hi": ["खून की उल्टी", "khoon ki ulti", "balgam mein khoon", "naak se khoon", "kaan se khoon",
               "khoon nahi ruk", "खून नहीं रुक", "bahut khoon", "बहुत खून"],  # needs native review
    }, "AIIMS Triage Protocol A7 (active bleeding)", answers=("cough_blood", "ent_danger")),
    _r("sudden_headache", "Sudden severe headache", "திடீர் கடுமையான தலை வலி", "अचानक तेज़ सिर दर्द", {
        "en": ["sudden severe headache", "worst headache"],
        "ta": [f"{_SUDDEN} + thalai vali|தலை வலி|தலைவலி"],  # thideer-nu romba: needs native review
        "hi": [f"{_SUDDEN} + sir dard|sir mein dard|सिर दर्द|सिर में"],  # achanak bahut tez: needs native review
    }, "AIIMS Triage Protocol A8"),
    _r("sudden_abdominal_pain", "Sudden severe abdominal pain", "திடீர் கடுமையான வயிறு வலி", "अचानक तेज़ पेट दर्द", {
        "en": ["sudden severe stomach pain", "sudden abdominal pain"],
        "ta": [f"{_SUDDEN} + vayiru vali|vayitru vali|வயிறு வலி|வயிற்று வலி"],  # needs native review
        "hi": [f"{_SUDDEN} + pet dard|pet mein dard|पेट दर्द|पेट में दर्द"],  # needs native review
    }, "AIIMS Triage Protocol A9"),
    _r("unbearable_pain", "Unbearable pain (≥8/10)", "தாங்க முடியாத வலி", "बर्दाश्त से बाहर दर्द", {
        "en": ["unbearable pain", "worst pain", "pain is unbearable"],
        "ta": ["thaanga mudiyaadha vali", "thaanga mudiyala", "தாங்க முடியல", "தாங்க முடியாத"],  # needs native review
        "hi": ["bardaasht se bahar", "bardaasht nahi", "बर्दाश्त से बाहर", "बर्दाश्त नहीं"],  # needs native review
    }, "AIIMS Triage Protocol A10 (VAS >7); ESI pain ≥7/10"),
    _r("severe_allergy", "Severe allergic reaction (rash or swelling with breathing trouble)", "கடுமையான ஒவ்வாமை", "गंभीर एलर्जी", {
        "en": ["allergy + breath|breathe", "rash + breath|breathe", "anaphylaxis"],
        "ta": ["allergy|அலர்ஜி|ஒவ்வாமை|arippu|thadippu + moochu|மூச்சு"],  # needs native review
        "hi": ["allergy|एलर्जी|khujli|daane + saans|सांस|साँस"],  # needs native review
    }, "AIIMS Triage Protocol A11 (anaphylaxis = A1 + A2)"),
    _r("poisoning_bite", "Poison swallowed / snake bite / scorpion sting", "விஷம் / பாம்பு கடி / தேள் கொட்டு", "ज़हर / सांप का काटना / बिच्छू", {
        "en": ["poison", "pesticide", "snake bite", "snakebite", "scorpion"],
        "ta": ["visham", "விஷம்", "paambu kadi", "பாம்பு கடி", "thel kotti", "தேள் கொட்டி"],  # needs native review
        "hi": ["zeher", "zahar", "ज़हर", "जहर", "saanp ne kaata", "सांप ने काटा", "bichhoo", "बिच्छू"],  # needs native review
    }, "AIIMS Triage Protocol A12"),
    _r("major_trauma", "Major trauma (road accident, fall from height, burns, electric shock)", "பெரிய விபத்து / தீக்காயம் / கரண்ட் அடி", "दुर्घटना / जलना / करंट", {
        "en": ["road accident", "fell from height", "electric shock", "burns", "hanging", "drowning"],
        "ta": ["vibathu", "விபத்து", "current adichiduchu", "கரண்ட் அடி", "theekkaayam", "தீக்காயம்"],  # needs native review
        "hi": ["accident", "oonchai se gir", "current laga", "करंट लगा", "jal gaya", "जल गया"],  # needs native review
    }, "AIIMS Triage Protocol A13 (dangerous mechanism); WHO ETAT burns"),
    _r("chemo_fever", "Fever during chemotherapy", "கீமோ எடுக்கும்போது காய்ச்சல்", "कीमो के दौरान बुखार", {
        "en": ["chemo + fever"],
        "ta": ["chemo|கீமோ + kaaichal|காய்ச்சல்"],  # needs native review
        "hi": ["chemo|कीमो + bukhar|बुखार"],  # needs native review
    }, "AIIMS Triage Protocol A14"),
    _r("urinary_retention", "Cannot pass urine at all", "சிறுநீர் வரவே இல்லை", "पेशाब बिल्कुल नहीं हो रहा", {
        "en": ["cannot pass urine", "can't pass urine", "no urine"],
        "ta": ["onnukku pogavae mudiyala", "onnukku pogave mudiyala", "சிறுநீர் வரவே இல்லை"],  # needs native review
        "hi": ["peshab bilkul nahi", "पेशाब बिल्कुल नहीं"],  # needs native review
    }, "AIIMS Triage Protocol A15"),
    _r("testicular_pain", "Sudden testicular / groin pain", "திடீர் விரை வலி", "अचानक अंडकोष में दर्द", {
        "en": ["testicle pain", "testicular pain", "sudden groin pain"],
        "ta": ["viraippai vali", "விரை வலி"],  # needs native review (research: needs a draft)
        "hi": ["andkosh mein achanak dard", "andkosh + dard", "अंडकोष"],  # needs native review
    }, "AIIMS Triage Protocol A16"),
    _r("suicidal_talk", "Risk of self-harm (call Tele-MANAS 14416)", "தற்கொலை எண்ணம்", "आत्महत्या का विचार", {
        "en": ["kill myself", "suicide", "want to die", "end my life", "self harm"],
        "ta": ["tharkolai", "தற்கொலை", "saaganum", "sethu poganum", "செத்துப் போக"],  # needs native review
        "hi": ["आत्महत्या", "marne ka mann", "marna chahta", "marna chahti", "khud ko nuksaan", "khud ko maar"],  # needs native review
    }, "AIIMS Triage Protocol A17; NIMH ASQ; Tele-MANAS 14416"),
    _r("cold_limb", "Cold, pale, painful limb", "கை/கால் குளிர்ந்து வெளுத்து வலி", "पैर ठंडा, सफेद, बहुत दर्द", {
        "en": ["cold pale leg", "cold pale arm", "leg cold and painful"],
        "ta": ["kaal kulirndhu vali"],  # needs native review (research: needs a draft)
        "hi": ["pair thanda + dard", "pair thanda safed"],  # needs native review
    }, "AIIMS Triage Protocol A18 (acute limb ischaemia)"),
    # ------------------------------------------------------------------ pregnancy (ICMR + ATP)
    _r("pregnancy_bleeding", "Bleeding in pregnancy", "கர்ப்ப காலத்தில் ரத்தப்போக்கு", "गर्भावस्था में खून आना", {
        "en": [_BLEED],
        "ta": ["karppa kaalathil rathappokku", "கர்ப்ப + ரத்த"],  # needs native review
        "hi": ["pregnancy mein khoon", "garbh + khoon|खून"],  # needs native review
    }, "ICMR Antenatal STW danger signals (P1, P2); ATP", requires=("pregnant",), answers=("obg_bleeding",)),
    _r("pregnancy_danger", "Pregnancy danger sign (severe headache, blurred vision, fits, fluid leak, baby moving less)", "கர்ப்ப அவசர அறிகுறி", "गर्भावस्था में खतरे का संकेत", {
        "en": ["severe headache", "blurred vision", "water leaking", "fluid leaking", "baby not moving", "baby moving less"],
        "ta": ["kadumaiyaana thalai vali", "paarvai mangudhu", "thanni maadhiri kasivu", "kuzhandhai asaivu kuraiv",  # needs native review
               "பார்வை மங்க", "குழந்தை அசைவு"],  # needs native review
        "hi": ["tez sir dard", "dhundhla dikh", "dhundla dikh", "paani jaisa risaav", "bachcha kam hil", "bachcha hil nahi",  # needs native review
               "धुंधला दिख", "बच्चा कम हिल"],  # needs native review
    }, "ICMR Antenatal STW danger signals (P3-P5)", requires=("pregnant",), answers=("obg_baby_moving_less",)),
    # ------------------------------------------------------------------ child (WHO IMCI / ETAT)
    _r("child_danger_signs", "Child danger sign (cannot drink, vomits everything, fits, very sleepy, struggling to breathe)", "குழந்தை அவசர அறிகுறி", "बच्चे में खतरे का संकेत", {
        "en": ["not drinking", "not feeding", "unable to drink", "vomits everything", "very sleepy", "hard to wake", "blue lips"],
        "ta": ["paal kudikka maattengudhu", "thanni kudikka maattengudhu", "paal kudikala", "edhu koduthaalum vaanthi",  # needs native review
               "ellam vaanthi", "romba sornthu", "ezhuppa mudiyala", "udhadu neelam", "moochu vida romba kashtam"],  # needs native review
        "hi": ["doodh nahi pee", "paani nahi pee", "sab ulti", "sab kuch ulti", "bahut sust", "jaag nahi raha",  # needs native review
               "honth neele", "दूध नहीं पी"],  # needs native review
    }, "WHO IMCI general danger signs (C1-C4); WHO ETAT (C5)", requires=("child",),
       answers=("child_cannot_drink", "child_vomits_all", "child_fits", "child_very_sleepy")),
    _r("newborn_fever", "Newborn (<28 days) with fever", "பிறந்த குழந்தைக்கு காய்ச்சல்", "नवजात को बुखार", {
        "en": ["newborn + fever", "new born + fever"],
        "ta": ["pirandha kuzhandhai + kaaichal|காய்ச்சல்", "பிறந்த குழந்தை + காய்ச்சல்"],  # needs native review
        "hi": ["nayi paidaish + bukhar", "navjaat + bukhar|बुखार", "नवजात + बुखार"],  # needs native review
    }, "ESI v4 (infant 1-28 days with fever ≥ level 2)"),
    # ------------------------------------------------------------------ specialty overrides
    _r("dental_spreading_infection", "Dental/facial swelling with trouble swallowing, breathing or opening the mouth", "பல்/முக வீக்கத்துடன் விழுங்க/மூச்சு விட கஷ்டம்", "दाँत/चेहरे की सूजन के साथ निगलने या सांस में दिक्कत", {
        "en": ["swelling + swallow|breathe|open my mouth|open mouth"],
        "ta": ["veekkam|வீக்கம்|veengi + muzhunga|விழுங்க|vaai thirakka|வாய் திறக்க"],  # needs native review
        "hi": ["sujan|सूजन + nigal|निगल|munh nahi khul|मुंह नहीं खुल"],  # needs native review
    }, "MJA 2003; BDJ 2020 (FATLIPS, Ludwig's angina)", answers=("dental_airway",)),
    _r("skin_blistering", "Blistering / peeling skin with mouth or eye sores", "தோல் கொப்புளம் + வாய்/கண் புண்", "छाले और मुंह/आंख में घाव", {
        "en": ["blisters + mouth|eye", "skin peeling"],
        "ta": ["koppulam|கொப்புளம் + vaai|வாய்|kan|கண்"],  # needs native review
        "hi": ["chhale|छाले + munh|मुंह|aankh|आंख"],  # needs native review
    }, "Am J Clin Dermatol 2024 (SJS/TEN)", answers=("derm_mucosal_sores",)),
    _r("eye_emergency", "Eye injury, chemical splash or sudden loss of vision", "கண் காயம் / ரசாயனம் / திடீர் பார்வை இழப்பு", "आंख में चोट / केमिकल / अचानक दिखना बंद", {
        "en": ["chemical in eye", "sudden loss of vision", "suddenly cannot see", "eye injury"],
        "ta": [f"{_SUDDEN} + kan theriyala|கண் தெரியல|paarvai pochu", "kannula adi", "கண்ணில் அடி"],  # needs native review
        "hi": [f"{_SUDDEN} + dikhna band|दिखना बंद", "aankh mein chot", "आंख में चोट", "aankh mein chemical"],  # needs native review
    }, "BMJ Open Quality 2016; Moorfields red-eye red flags", answers=("eye_injury", "eye_sudden_vision_loss")),
    _r("cauda_equina", "Back pain with bladder/bowel trouble or leg weakness", "முதுகு வலியுடன் சிறுநீர்/மலம் பிரச்சனை", "कमर दर्द के साथ पेशाब/शौच में दिक्कत", {
        "en": ["back pain + bladder|urine|bowel|legs weak"],
        "ta": ["mudhugu|muthugu|முதுகு + onnukku|சிறுநீர்|kaal balam"],  # needs native review
        "hi": ["kamar|कमर|peeth + peshab|पेशाब|pair kamzor"],  # needs native review
    }, "NHS Scotland Right Decisions (serious lumbar spine); NICE via GPnotebook", answers=("ortho_back_bladder",)),
]

RULES_BY_CODE = {rule.code: rule for rule in RED_FLAG_RULES}
