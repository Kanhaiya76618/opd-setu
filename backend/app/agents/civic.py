"""CivicAgent (ARCHITECTURE sections 2 and 7; evidence: docs/research/clinical_civic_evidence.md s.4-6).

`eligibility(ctx, answers) -> EligibilityResult` (rules only). The kiosk sends
`{"age": int, "lives_in_tamil_nadu": bool, "has_ration_card": bool, "income_below_1_2_lakh": bool}`
(optional: `has_ayushman_card`, `pays_income_tax`, `differently_abled_member`, `scheme`).
- Ayushman Vay Vandana (part of PM-JAY): everyone 70+, no income test, up to Rs 5 lakh/yr.
- PM-JAY under 70: SECC 2011 / occupation lists -> "may be eligible, check at 14555".
- TN CMCHIS: TN resident + family card + family income <= Rs 1.2 lakh/yr (Rs 25 lakh raise
  only "announced (Aug 2026)").
Never asserts eligibility ("may be eligible"), always says "covers hospital admission, not
OPD visits", names the real helplines, and never asks for Aadhaar numbers or OTPs.

`grievance(ctx, text, lang, session) -> Grievance`: category detection, the required
fields (hospital, department, when, what_happened, what_you_want; optional name, contact),
`missing_fields` + completeness so it cannot be closed as "insufficient information",
English + native drafts, reference `OPD-GRV-2026-000123`, status "filed" once complete.
A second call for the same session updates that session's draft (same id). Lines like
"what you want: refund" (the kiosk's follow-up answers) fill that field directly.
Aadhaar-like numbers and OTPs are scrubbed before anything is stored.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Any

from .. import db
from ..clinical.departments import DEPARTMENTS
from ..models import EligibilityResult, Grievance, Language, Session, utc_now_iso
from ..orchestrator.trace import AgentContext, Stopwatch
from ..providers import rules
from ..providers.base import LANGUAGE_NAMES

AGENT = "CivicAgent"

HOSPITAL = {
    "en": "Government General Hospital (demo)",
    "ta": "அரசு பொது மருத்துவமனை (டெமோ)",
    "hi": "सरकारी सामान्य अस्पताल (डेमो)",
}
HELPLINES = {
    "pmjay": "14555",
    "cmchis": "104 / 1800 425 3993",
    "tn_cm_helpline": "1100",
    "cpgrams": "pgportal.gov.in",
    "pmjay_cgrms": "cgrms.pmjay.gov.in",
    "tele_manas": "14416",
}
ADMISSION_ONLY_EN = "These schemes cover hospital admission, not OPD visits."
ADMISSION_ONLY = {
    "en": ADMISSION_ONLY_EN,
    "ta": "இந்தத் திட்டங்கள் மருத்துவமனையில் சேர்ந்து பெறும் சிகிச்சைக்கு மட்டும்; OPD வருகைக்கு அல்ல.",
    "hi": "ये योजनाएँ अस्पताल में भर्ती के इलाज के लिए हैं, ओपीडी जाँच के लिए नहीं।",
}
NO_AADHAAR = {
    "en": "We never ask for your Aadhaar number or OTP here.",
    "ta": "இங்கே உங்கள் ஆதார் எண்ணையோ OTP யையோ நாங்கள் கேட்பதில்லை.",
    "hi": "हम यहाँ आपका आधार नंबर या ओटीपी कभी नहीं माँगते।",
}

# --------------------------------------------------------------------------- eligibility

STEPS: dict[str, dict[str, str]] = {
    "vay_vandana": {
        "en": "Ayushman Vay Vandana (PM-JAY): everyone aged 70 or more may be eligible, with no "
        "income test, for up to ₹5 lakh a year of hospital admission cover (not OPD visits). "
        "Next step: enrol with Aadhaar e-KYC at the Ayushman desk or on the Ayushman app, or call 14555.",
        "ta": "ஆயுஷ்மான் வய வந்தனா (PM-JAY): 70 வயது அல்லது அதற்கு மேற்பட்ட அனைவரும் வருமான வரம்பு "
        "இன்றித் தகுதி பெறலாம்; மருத்துவமனையில் சேர்ந்து சிகிச்சை பெற ஆண்டுக்கு ₹5 லட்சம் வரை (OPD "
        "வருகைக்கு அல்ல). அடுத்து: ஆயுஷ்மான் உதவி மேசையில் அல்லது ஆயுஷ்மான் செயலியில் ஆதார் e-KYC "
        "மூலம் பதிவு செய்யுங்கள், அல்லது 14555 அழையுங்கள்.",
        "hi": "आयुष्मान वय वंदना (PM-JAY): 70 साल या उससे ज़्यादा उम्र के सभी लोग बिना आय सीमा के पात्र "
        "हो सकते हैं; अस्पताल में भर्ती होने पर साल में ₹5 लाख तक (ओपीडी जाँच के लिए नहीं)। अगला कदम: "
        "आयुष्मान डेस्क या आयुष्मान ऐप पर आधार ई-केवाईसी से नामांकन कीजिए, या 14555 पर कॉल कीजिए।",
    },
    "pmjay_card": {
        "en": "You already have an Ayushman (PM-JAY) card: show it at the Ayushman desk if you are "
        "admitted. It covers up to ₹5 lakh a year of hospital admission, not OPD visits. Help: 14555.",
        "ta": "உங்களிடம் ஏற்கனவே ஆயுஷ்மான் (PM-JAY) அட்டை உள்ளது: மருத்துவமனையில் சேரும்போது ஆயுஷ்மான் "
        "உதவி மேசையில் காட்டுங்கள். ஆண்டுக்கு ₹5 லட்சம் வரை, சேர்க்கை சிகிச்சைக்கு மட்டும்; OPD க்கு "
        "அல்ல. உதவி: 14555.",
        "hi": "आपके पास आयुष्मान (PM-JAY) कार्ड है: भर्ती होने पर आयुष्मान डेस्क पर दिखाइए। साल में ₹5 लाख "
        "तक, सिर्फ़ भर्ती के इलाज के लिए; ओपीडी के लिए नहीं। मदद: 14555।",
    },
    "pmjay_check": {
        "en": "PM-JAY depends on the SECC 2011 list and some occupation groups, so we cannot confirm "
        "it here. Next step: check with your family card at the Ayushman desk, on "
        "beneficiary.nha.gov.in, or by calling 14555. It covers up to ₹5 lakh a year of hospital "
        "admission, not OPD visits.",
        "ta": "PM-JAY தகுதி SECC 2011 பட்டியல் மற்றும் சில தொழில் பிரிவுகளைப் பொறுத்தது; இங்கே உறுதி "
        "செய்ய முடியாது. அடுத்து: குடும்ப அட்டையுடன் ஆயுஷ்மான் உதவி மேசையில், beneficiary.nha.gov.in "
        "இல், அல்லது 14555 அழைத்துச் சரிபாருங்கள். மருத்துவமனையில் சேர்ந்தால் ஆண்டுக்கு ₹5 லட்சம் "
        "வரை; OPD வருகைக்கு அல்ல.",
        "hi": "PM-JAY की पात्रता SECC 2011 सूची और कुछ पेशा-समूहों पर निर्भर है, इसलिए यहाँ पक्का नहीं कह "
        "सकते। अगला कदम: राशन कार्ड के साथ आयुष्मान डेस्क पर, beneficiary.nha.gov.in पर, या 14555 पर "
        "कॉल करके जाँचिए। अस्पताल में भर्ती होने पर साल में ₹5 लाख तक; ओपीडी के लिए नहीं।",
    },
    "cmchis_likely": {
        "en": "Tamil Nadu CMCHIS: with a family card and a family income of ₹1.2 lakh a year or "
        "less, you may be eligible for up to ₹5 lakh a year per family for hospital admission (not "
        "OPD visits). A raise to ₹25 lakh was announced in Aug 2026 but is not yet in force. Next "
        "step: get an income certificate from the VAO, then take your family card and Aadhaar card "
        "to the CMCHIS centre at the district collectorate. Helpline 104 or 1800 425 3993.",
        "ta": "தமிழ்நாடு முதலமைச்சர் விரிவான மருத்துவக் காப்பீட்டுத் திட்டம் (CMCHIS): குடும்ப அட்டையும், "
        "ஆண்டு குடும்ப வருமானம் ₹1.2 லட்சம் அல்லது குறைவாகவும் இருந்தால், மருத்துவமனையில் சேர்ந்து "
        "சிகிச்சை பெற குடும்பத்துக்கு ஆண்டுக்கு ₹5 லட்சம் வரை தகுதி பெறலாம் (OPD வருகைக்கு அல்ல). ₹25 "
        "லட்சமாக உயர்த்துவது ஆகஸ்ட் 2026 இல் அறிவிக்கப்பட்டது; இன்னும் நடைமுறைக்கு வரவில்லை. அடுத்து: "
        "VAO இடம் வருமானச் சான்றிதழ் பெற்று, குடும்ப அட்டை, ஆதார் அட்டையுடன் மாவட்ட ஆட்சியர் அலுவலக "
        "CMCHIS மையத்துக்குச் செல்லுங்கள். உதவி எண் 104 அல்லது 1800 425 3993.",
        "hi": "तमिलनाडु CMCHIS: फ़ैमिली (राशन) कार्ड हो और सालाना पारिवारिक आय ₹1.2 लाख या कम हो, तो "
        "अस्पताल में भर्ती के लिए परिवार को साल में ₹5 लाख तक मिल सकता है (ओपीडी के लिए नहीं)। ₹25 लाख "
        "तक बढ़ाने की घोषणा अगस्त 2026 में हुई है, अभी लागू नहीं। अगला कदम: वीएओ से आय प्रमाणपत्र लेकर, "
        "राशन कार्ड और आधार कार्ड के साथ ज़िला कलेक्टरेट के CMCHIS केंद्र जाइए। हेल्पलाइन 104 या "
        "1800 425 3993।",
    },
    "cmchis_not_tn": {
        "en": "CMCHIS is only for Tamil Nadu residents.",
        "ta": "CMCHIS தமிழ்நாட்டில் வசிப்பவர்களுக்கு மட்டும்.",
        "hi": "CMCHIS सिर्फ़ तमिलनाडु के निवासियों के लिए है।",
    },
    "cmchis_income": {
        "en": "CMCHIS needs a family income of ₹1.2 lakh a year or less (families with a "
        "differently abled member are covered without this limit). Helpline 104 or 1800 425 3993.",
        "ta": "CMCHIS க்கு ஆண்டு குடும்ப வருமானம் ₹1.2 லட்சம் அல்லது குறைவாக இருக்க வேண்டும் "
        "(மாற்றுத்திறனாளி உறுப்பினர் உள்ள குடும்பங்களுக்கு இந்த வரம்பு இல்லை). உதவி எண் 104 அல்லது "
        "1800 425 3993.",
        "hi": "CMCHIS के लिए सालाना पारिवारिक आय ₹1.2 लाख या कम होनी चाहिए (दिव्यांग सदस्य वाले "
        "परिवारों पर यह सीमा नहीं)। हेल्पलाइन 104 या 1800 425 3993।",
    },
    "cmchis_card": {
        "en": "CMCHIS needs a Tamil Nadu family (ration) card. Apply for one at the taluk supply "
        "office first. Helpline 104 or 1800 425 3993.",
        "ta": "CMCHIS க்கு தமிழ்நாடு குடும்ப அட்டை தேவை. முதலில் வட்ட வழங்கல் அலுவலகத்தில் விண்ணப்பியுங்கள். "
        "உதவி எண் 104 அல்லது 1800 425 3993.",
        "hi": "CMCHIS के लिए तमिलनाडु का राशन कार्ड ज़रूरी है। पहले तालुक आपूर्ति कार्यालय में आवेदन कीजिए। "
        "हेल्पलाइन 104 या 1800 425 3993।",
    },
    "cmchis_unknown": {
        "en": "For CMCHIS, tell us whether you have a family card and whether your family income is "
        "₹1.2 lakh a year or less, or call 104 / 1800 425 3993.",
        "ta": "CMCHIS க்கு, குடும்ப அட்டை உள்ளதா, குடும்ப வருமானம் ஆண்டுக்கு ₹1.2 லட்சம் அல்லது குறைவா "
        "என்று சொல்லுங்கள்; அல்லது 104 / 1800 425 3993 அழையுங்கள்.",
        "hi": "CMCHIS के लिए बताइए कि राशन कार्ड है या नहीं और सालाना पारिवारिक आय ₹1.2 लाख या कम है या "
        "नहीं; या 104 / 1800 425 3993 पर कॉल कीजिए।",
    },
}


def _flag(answers: dict[str, Any], *keys: str) -> bool | None:
    """Read a yes/no answer that may be a bool, "yes"/"no", or spoken text."""
    for key in keys:
        if key not in answers or answers[key] is None or answers[key] == "":
            continue
        value = answers[key]
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return bool(value)
        text = str(value)
        if rules.is_no(text):
            return False
        if rules.is_yes(text) or text.strip().lower() in ("true", "1"):
            return True
    return None


def _age(answers: dict[str, Any], session: Session | None) -> int | None:
    value = answers.get("age")
    if isinstance(value, (int, float)) and 0 < value < 120:
        return int(value)
    if isinstance(value, str):
        n = rules.parse_number(value)
        if n is not None and 0 < n < 120:
            return int(n)
    return session.intake.age if session and session.intake.age else None


async def eligibility(ctx: AgentContext, answers: dict[str, Any]) -> EligibilityResult:
    sw = Stopwatch()
    session = ctx.session
    lang: Language = answers.get("language") or (session.language if session else "en")  # type: ignore[assignment]
    if lang not in ("ta", "hi", "en"):
        lang = "en"
    age = _age(answers, session)
    tn = _flag(answers, "lives_in_tamil_nadu", "tamil_nadu", "tn_resident")
    ration = _flag(answers, "has_ration_card", "ration_card", "family_card")
    income_ok = _flag(answers, "income_below_1_2_lakh", "income_below_limit")
    if income_ok is None and isinstance(answers.get("annual_income"), (int, float)):
        income_ok = answers["annual_income"] <= 120_000
    disabled = _flag(answers, "differently_abled_member")
    has_card = _flag(answers, "has_ayushman_card", "has_pmjay_card")
    excluded = _flag(answers, "pays_income_tax", "government_job")

    reasons: list[str] = []
    # PM-JAY incl. Ayushman Vay Vandana
    if age is not None and age >= 70:
        pmjay, pmjay_key = True, "vay_vandana"
        reasons.append(f"Ayushman Vay Vandana: age {age} is 70 or more; no income test; up to ₹5 lakh/yr (may be eligible).")
    elif has_card:
        pmjay, pmjay_key = True, "pmjay_card"
        reasons.append("Already holds an Ayushman (PM-JAY) card.")
    elif excluded:
        pmjay, pmjay_key = False, "pmjay_check"
        reasons.append("PM-JAY excludes income-tax payers and salaried government employees (SECC exclusion).")
    else:
        pmjay, pmjay_key = None, "pmjay_check"
        reasons.append("PM-JAY under 70 depends on the SECC 2011 list: check at 14555 or beneficiary.nha.gov.in.")

    # TN CMCHIS
    if tn is False:
        cmchis, cmchis_key = False, "cmchis_not_tn"
        reasons.append("CMCHIS: not a Tamil Nadu resident.")
    elif income_ok is False and not disabled:
        cmchis, cmchis_key = False, "cmchis_income"
        reasons.append("CMCHIS: family income is above ₹1.2 lakh a year.")
    elif ration is False:
        cmchis, cmchis_key = False, "cmchis_card"
        reasons.append("CMCHIS: needs a Tamil Nadu family (ration) card.")
    elif ration and (income_ok or disabled) and tn is not False:
        cmchis, cmchis_key = True, "cmchis_likely"
        reasons.append("CMCHIS: family card and income within ₹1.2 lakh/yr (may be eligible); ₹25 lakh raise announced (Aug 2026), not yet in force.")
    else:
        cmchis, cmchis_key = None, "cmchis_unknown"
        reasons.append("CMCHIS: not enough answers yet (family card, income).")
    reasons.append(ADMISSION_ONLY_EN)
    reasons.append("Free 24x7 mental-health support: Tele-MANAS 14416.")

    requested = answers.get("scheme")
    if requested in ("PM-JAY", "CMCHIS"):
        scheme = requested
    elif pmjay:
        scheme = "PM-JAY"
    elif cmchis:
        scheme = "CMCHIS"
    elif pmjay is None or cmchis is not None:
        scheme = "PM-JAY"  # still possible: "may be eligible, check at 14555"
    else:
        scheme = "CMCHIS"
    primary_key, likely = (pmjay_key, pmjay) if scheme == "PM-JAY" else (cmchis_key, cmchis)
    secondary_key, secondary = (cmchis_key, cmchis) if scheme == "PM-JAY" else (pmjay_key, pmjay)
    keys = [primary_key] + ([secondary_key] if secondary else [])

    def steps(language: str) -> str:
        parts = [STEPS[k][language] for k in keys]
        if not any(k in ("vay_vandana", "cmchis_likely", "pmjay_check", "pmjay_card") for k in keys):
            parts.append(ADMISSION_ONLY[language])
        parts.append(NO_AADHAAR[language])
        return " ".join(parts)

    result = EligibilityResult(
        scheme=scheme,  # type: ignore[arg-type]
        likely_eligible=likely,
        reasons=reasons,
        next_steps_native=steps(lang),
        next_steps_en=steps("en"),
    )
    ctx.trace(AGENT, "eligibility",
              f"age={age} tn={tn} card={ration} income_ok={income_ok}",
              f"{scheme}: {'may be eligible' if likely else 'unknown' if likely is None else 'not eligible'}"
              + (f"; also {secondary_key}" if secondary else ""),
              "rules", "rules", sw.ms)
    return result


# --------------------------------------------------------------------------- grievance

REQUIRED_FIELDS = ("hospital", "department", "when", "what_happened", "what_you_want")
OPTIONAL_FIELDS = ("name", "contact")

CATEGORIES: dict[str, dict[str, Any]] = {
    "fees_asked": {
        "label": {"en": "Money or fees asked", "ta": "பணம் கேட்டார்கள்", "hi": "पैसे माँगे गए"},
        "words": ("money", "bribe", "fee", "fees", "charge", "charged", "paid", "rupees", "rs",
                  "panam", "paisa", "paise", "kaasu", "lanjam", "rishwat",
                  "பணம்", "காசு", "லஞ்சம்", "ரூபாய்", "கட்டணம்", "पैसा", "पैसे", "रिश्वत", "रुपये",
                  "रुपए", "फीस", "शुल्क"),
    },
    "staff_behaviour": {
        "label": {"en": "Staff behaviour", "ta": "ஊழியர்களின் நடத்தை", "hi": "कर्मचारियों का व्यवहार"},
        "words": ("rude", "shout", "shouted", "scold", "scolded", "insult", "misbehave",
                  "behaviour", "behavior", "abuse", "thitti", "mariyadhai", "badtameez", "chillaya",
                  "திட்டி", "திட்டினார்", "திட்டினாங்க", "மரியாதை", "கத்தி", "கத்தினார்",
                  "बदतमीज़", "बदतमीजी", "चिल्ला", "चिल्लाया", "डांटा", "डाँटा", "व्यवहार", "अपमान"),
    },
    "medicine_unavailable": {
        "label": {"en": "Medicine not available", "ta": "மருந்து கிடைக்கவில்லை", "hi": "दवा उपलब्ध नहीं"},
        "words": ("medicine", "medicines", "tablet", "tablets", "pharmacy", "stock", "outside",
                  "marundhu", "marunthu", "maathirai", "dawa", "dawai",
                  "மருந்து", "மருந்துகள்", "மாத்திரை", "மருந்தகம்", "दवा", "दवाई", "दवाइयाँ", "गोली"),
    },
    "waiting_time": {
        "label": {"en": "Long waiting time", "ta": "நீண்ட காத்திருப்பு", "hi": "लंबा इंतज़ार"},
        "words": ("wait", "waiting", "waited", "hours", "queue", "line", "delay", "late",
                  "kaathiru", "neram", "intezaar", "intazar", "der",
                  "காத்திருந்தேன்", "காத்திருக்க", "காத்திருப்பு", "மணி", "நேரம்", "வரிசை",
                  "इंतज़ार", "इंतजार", "घंटे", "देर", "लाइन"),
    },
    "cleanliness": {
        "label": {"en": "Cleanliness", "ta": "சுத்தம்", "hi": "साफ़-सफ़ाई"},
        "words": ("dirty", "toilet", "toilets", "clean", "smell", "garbage", "unclean",
                  "asuththam", "kuppai", "gandagi", "ganda",
                  "அசுத்தம்", "சுத்தம்", "குப்பை", "நாற்றம்", "கழிப்பறை",
                  "गंदगी", "गंदा", "सफ़ाई", "सफाई", "बदबू", "शौचालय"),
    },
    "other": {"label": {"en": "Other", "ta": "மற்றவை", "hi": "अन्य"}, "words": ()},
}
_PRIORITY = ("fees_asked", "staff_behaviour", "medicine_unavailable", "waiting_time", "cleanliness")

_UNIT_WORDS: list[tuple[tuple[str, ...], str]] = [
    (("pharmacy", "மருந்தகம்", "dawakhana", "दवाखाना", "फार्मेसी"), "Pharmacy"),
    (("registration", "op counter", "ticket counter", "பதிவு", "पर्ची", "रजिस्ट्रेशन"), "Registration counter"),
    (("toilet", "கழிப்பறை", "शौचालय"), "Toilets"),
    (("lab", "laboratory", "blood test", "ஆய்வகம்", "लैब"), "Laboratory"),
    (("dental", "tooth", "teeth", "பல்", "daant", "dant", "दांत", "दाँत"), "dental"),
    (("eye", "கண்", "aankh", "आंख", "आँख"), "eye"),
    (("ortho", "bone", "எலும்பு", "haddi", "हड्डी"), "ortho"),
    (("skin", "தோல்", "twacha", "त्वचा"), "derm"),
    (("ent", "ear", "காது", "kaan", "कान"), "ent"),
    (("child", "children", "paediatric", "pediatric", "குழந்தை", "bachcha", "बच्चा", "बच्चे"), "paeds"),
    (("pregnan", "maternity", "gynaec", "மகப்பேறு", "प्रसूति"), "obg"),
    (("general medicine", "general ward", "பொது மருத்துவ", "सामान्य"), "general"),
    (("casualty", "emergency", "அவசர", "इमरजेंसी"), "Casualty / Emergency"),
]
_WANT_WORDS = ("want", "should", "please", "action", "refund", "return", "need", "expect", "demand",
               "venum", "vendum", "nadavadikkai", "thiruppi", "chahiye", "chahta", "chahti",
               "karwai", "karyavahi", "wapas", "vapas",
               "வேண்டும்", "வேணும்", "நடவடிக்கை", "திருப்பி", "தர வேண்டும்",
               "चाहिए", "चाहता", "चाहती", "चाहते", "कार्रवाई", "कार्यवाही", "वापस")
_TODAY = ("today", "this morning", "inniki", "indru", "இன்று", "இன்னிக்கு", "இன்னைக்கு", "aaj", "आज")
_YESTERDAY = ("yesterday", "nethu", "netru", "நேற்று", "நேத்து", "kal", "कल")
_DATE_RE = re.compile(r"\b(\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?|\d{1,2}\s*(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*)\b", re.IGNORECASE)
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?([6-9]\d{4}[\s-]?\d{5})(?!\d)")
_AADHAAR_RE = re.compile(r"(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)")
_OTP_RE = re.compile(r"\b(otp|ஓடிபி|ओटीपी)\b[^0-9]{0,12}\d{4,8}", re.IGNORECASE)
_LABEL_RE = re.compile(r"^\s*(hospital|department|when|what happened|what you want|name|contact)\s*:\s*(.+)$", re.IGNORECASE)

PLACEHOLDER = {"en": "(still needed)", "ta": "(இன்னும் தேவை)", "hi": "(अभी चाहिए)"}
FOLLOW_UP: dict[str, dict[str, str]] = {
    "hospital": {"en": "Which hospital was this?", "ta": "இது எந்த மருத்துவமனையில்?", "hi": "यह किस अस्पताल में हुआ?"},
    "department": {"en": "Which department or counter did this happen at?",
                   "ta": "இது எந்தப் பிரிவு அல்லது கவுண்டரில் நடந்தது?",
                   "hi": "यह किस विभाग या काउंटर पर हुआ?"},
    "when": {"en": "When did this happen?", "ta": "இது எப்போது நடந்தது?", "hi": "यह कब हुआ?"},
    "what_happened": {"en": "Please tell me a little more about what happened.",
                      "ta": "என்ன நடந்தது என்று கொஞ்சம் விரிவாகச் சொல்லுங்கள்.",
                      "hi": "क्या हुआ, थोड़ा विस्तार से बताइए।"},
    "what_you_want": {"en": "What would you like the hospital to do about it?",
                      "ta": "இதற்கு மருத்துவமனை என்ன செய்ய வேண்டும் என்று விரும்புகிறீர்கள்?",
                      "hi": "आप अस्पताल से इस पर क्या करवाना चाहते हैं?"},
}


def follow_up_question(missing: list[str], lang: Language) -> tuple[str, str] | None:
    """(native, English) question for the first missing required field."""
    for field in REQUIRED_FIELDS:
        if field in missing:
            return FOLLOW_UP[field][lang], FOLLOW_UP[field]["en"]
    return None


def scrub(text: str) -> str:
    """Never store Aadhaar numbers or OTPs."""
    text = _OTP_RE.sub("[OTP removed]", text)
    return _AADHAAR_RE.sub("[ID number removed]", text)


def _contains(low: str, words: tuple[str, ...]) -> int:
    toks = set(rules.tokens(low))
    count = 0
    for word in words:
        w = word.lower()
        if (" " in w and w in low) or w in toks or (not w.isascii() and len(w) > 2 and w in low):
            count += 1
    return count


def detect_category(text: str) -> str:
    low = text.lower()
    scores = {cat: _contains(low, CATEGORIES[cat]["words"]) for cat in _PRIORITY}
    best = max(_PRIORITY, key=lambda c: (scores[c], -_PRIORITY.index(c)))
    return best if scores[best] > 0 else "other"


def _department(text: str, session: Session | None) -> str | None:
    low = text.lower()
    for words, dept in _UNIT_WORDS:
        if _contains(low, words):
            return DEPARTMENTS[dept].name_en if dept in DEPARTMENTS else dept  # type: ignore[index]
    if session and session.token:
        return DEPARTMENTS[session.token.department].name_en
    return None


def _when(text: str, session: Session | None) -> str | None:
    low = text.lower()
    now = datetime.now(db.IST)
    match = _DATE_RE.search(text)
    if match:
        return match.group(1)
    if _contains(low, _YESTERDAY):
        return (now - timedelta(days=1)).date().isoformat() + " (yesterday)"
    if _contains(low, _TODAY) or session is not None:
        # Filed from the hospital kiosk during the visit: the incident is today.
        return now.strftime("%Y-%m-%d, about %H:%M") + " (today)"
    return None


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"[.!?।\n]+", text) if s.strip()]


def extract_fields(text: str, session: Session | None) -> dict[str, Any]:
    """Rules extraction of the grievance fields from (possibly combined) text."""
    fields: dict[str, Any] = {"hospital": HOSPITAL["en"]}
    labelled: dict[str, str] = {}
    free: list[str] = []
    for line in text.splitlines():
        m = _LABEL_RE.match(line)
        if m:
            labelled[m.group(1).lower().replace(" ", "_")] = m.group(2).strip()
        elif line.strip():
            free.append(line.strip())
    free_text = " ".join(free)
    happened = [s for s in _sentences(free_text) if not _contains(s.lower(), _WANT_WORDS)]
    wants = [s for s in _sentences(free_text) if _contains(s.lower(), _WANT_WORDS)]
    if happened and len(" ".join(happened).split()) >= 3:
        fields["what_happened"] = ". ".join(happened)
    if wants:
        fields["what_you_want"] = ". ".join(wants)
    dept = _department(labelled.get("department", "") or free_text, session)
    if dept:
        fields["department"] = dept
    when = _when(labelled.get("when", "") or free_text, session)
    if when:
        fields["when"] = when
    if session and session.intake.name:
        fields["name"] = session.intake.name
    phone = _PHONE_RE.search(text)
    if phone:
        fields["contact"] = re.sub(r"[\s-]", "", phone.group(1))
    for key, value in labelled.items():
        if key in ("department", "when") and key in fields:
            continue
        if key == "contact":
            m = _PHONE_RE.search(value)
            fields["contact"] = re.sub(r"[\s-]", "", m.group(1)) if m else value
        else:
            fields[key] = value
    return fields


def _draft_native(g_fields: dict[str, Any], category: str, ref: str, lang: Language) -> str:
    ph = PLACEHOLDER[lang]
    f = {k: g_fields.get(k) or ph for k in (*REQUIRED_FIELDS, *OPTIONAL_FIELDS)}
    hospital = HOSPITAL[lang] if g_fields.get("hospital") == HOSPITAL["en"] else f["hospital"]
    label = CATEGORIES[category]["label"][lang]
    if lang == "ta":
        return (f"புகார் ({label}) — {hospital}, {f['department']}, {f['when']}.\n"
                f"நடந்தது: {f['what_happened']}\nஎதிர்பார்ப்பது: {f['what_you_want']}\n"
                f"குறிப்பு எண்: {ref}. 21 நாட்களுக்குள் பதில் கிடைக்க வேண்டும்; இல்லையெனில் முதல்வர் "
                f"உதவி மையம் 1100 அல்லது CPGRAMS (pgportal.gov.in) இல் மேல்முறையீடு செய்யலாம்.")
    if lang == "hi":
        return (f"शिकायत ({label}) — {hospital}, {f['department']}, {f['when']}।\n"
                f"क्या हुआ: {f['what_happened']}\nक्या चाहते हैं: {f['what_you_want']}\n"
                f"संदर्भ संख्या: {ref}। 21 दिन में जवाब मिलना चाहिए; न मिले तो तमिलनाडु मुख्यमंत्री "
                f"हेल्पलाइन 1100 या CPGRAMS (pgportal.gov.in) पर अपील कर सकते हैं।")
    return _draft_en(g_fields, category, ref, g_fields.get("what_happened"), g_fields.get("what_you_want"))


def _draft_en(g_fields: dict[str, Any], category: str, ref: str,
              happened_en: str | None, want_en: str | None) -> str:
    ph = PLACEHOLDER["en"]
    return (
        f"To: The Hospital Grievance Officer, {g_fields.get('hospital') or ph}\n"
        f"Subject: {CATEGORIES[category]['label']['en']} at {g_fields.get('department') or ph}, "
        f"{g_fields.get('when') or ph}\n"
        f"What happened: {happened_en or ph}\n"
        f"What the patient wants: {want_en or ph}\n"
        f"Complainant: {g_fields.get('name') or 'not given'}; contact: {g_fields.get('contact') or 'not given'}\n"
        f"Reference: {ref}. Filed via OPD Setu (research prototype). Reply expected within 21 days; "
        f"escalation: TN CM Helpline 1100, CPGRAMS (pgportal.gov.in); PM-JAY issues: 14555 / "
        f"cgrms.pmjay.gov.in."
    )


async def _to_english(ctx: AgentContext, texts: dict[str, str], lang: Language) -> tuple[dict[str, str], str]:
    """Best-effort English for the draft (translator, then LLM). Returns (texts, provider)."""
    if lang == "en" or not texts:
        return texts, "rules"
    translator = ctx.providers.translator()
    if translator is not None:
        try:
            out = {k: await translator.translate(v, lang, "en") for k, v in texts.items()}
            return out, translator.name
        except Exception:  # noqa: BLE001 - fall back to the LLM or the quoted original
            pass
    llm = ctx.providers.llm()
    if llm is not None:
        try:
            data = await llm.complete_json(
                "Translate each value of this JSON object from "
                f"{LANGUAGE_NAMES[lang]} to English exactly, adding nothing. Keep the keys.",
                __import__("json").dumps(texts, ensure_ascii=False),
                schema={"type": "object", "required": list(texts)},
            )
            return {k: str(data.get(k) or v) for k, v in texts.items()}, llm.name
        except Exception:  # noqa: BLE001
            pass
    quoted = {k: f"(patient's words, {LANGUAGE_NAMES[lang]}) “{v}”" for k, v in texts.items()}
    return quoted, "rules"


async def grievance(
    ctx: AgentContext, text: str, lang: Language, session: Session | None
) -> Grievance:
    sw = Stopwatch()
    text = scrub(text or "")
    existing: Grievance | None = None
    if session is not None:
        gid = session.intake.extra.get("grievance_id")
        found = db.get_grievance(gid) if gid else None
        if found is not None and found.status == "draft":
            existing = found
    fields = extract_fields(text, session)
    if existing is not None:
        merged = dict(existing.fields)
        merged.update({k: v for k, v in fields.items() if v})
        fields = merged
    category = detect_category(" ".join(str(fields.get(k, "")) for k in ("what_happened", "what_you_want")) + " " + text)
    if existing is not None and category == "other":
        category = existing.category
    fields = {k: fields[k] for k in (*REQUIRED_FIELDS, *OPTIONAL_FIELDS) if fields.get(k)}
    missing = [k for k in REQUIRED_FIELDS if not fields.get(k)]
    completeness = round((len(REQUIRED_FIELDS) - len(missing)) / len(REQUIRED_FIELDS), 2)

    to_translate = {k: str(fields[k]) for k in ("what_happened", "what_you_want") if fields.get(k)}
    english, provider = await _to_english(ctx, to_translate, lang)

    # Allocate the reference only now (no awaits between numbering and saving).
    if existing is not None:
        ref, created_at = existing.id, existing.created_at
    else:
        prefix = f"OPD-GRV-{datetime.now(db.IST).year}-"
        ref, created_at = f"{prefix}{db.next_grievance_number(prefix):06d}", utc_now_iso()
    result = Grievance(
        id=ref,
        session_id=session.id if session else None,
        category=category,
        fields=fields,
        missing_fields=missing,
        completeness=completeness,
        draft_en=_draft_en(fields, category, ref, english.get("what_happened"), english.get("what_you_want")),
        draft_native=_draft_native(fields, category, ref, lang),
        status="filed" if not missing else "draft",
        created_at=created_at,
    )
    db.save_grievance(result)
    if session is not None:
        session.intake.extra["grievance_id"] = ref
        session.updated_at = utc_now_iso()
        db.save_session(session)
    if ctx.record:
        from ..api.ws import publish_event

        publish_event("grievance.created", result)
    ctx.trace(AGENT, "grievance",
              f"{len(text)} chars ({lang})" + (" + update" if existing else ""),
              f"{ref} {category} {int(completeness * 100)}% {result.status}"
              + (f"; missing {', '.join(missing)}" if missing else ""),
              provider, "rules+llm" if provider != "rules" else "rules", sw.ms)
    return result
