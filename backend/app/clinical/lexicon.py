"""Symptom / body-site lexicon in ta, hi and en, including romanised spellings
(ARCHITECTURE sections 2 and 4; research `clinical_civic_evidence.md` section 1b).

Used by `agents.intake` (extraction), `agents.triage` (department routing),
`agents.teachback` (time-of-day / food words) and the engine (yes/no words, read-back labels).

Matching: text is normalised (NFC, lower case, punctuation stripped, whitespace collapsed).
Romanised needles match at a word start (Tamil and Hindi add suffixes: "valikkudhu"), with a
one-letter tolerance for longer words because browser STT spelling varies. Script needles
match as substrings.

Terms marked [SBVU] in the research come from a published glossary; everything else is a
draft and needs native-speaker review before patient deployment (see docs/CLINICAL_RULES.md).
Routing vocabulary only: never a diagnosis vocabulary.
"""

from __future__ import annotations

import re
import unicodedata

from ..models import DepartmentId, Language


def _forms(en: str, ta: str, hi: str, *roman: str) -> dict[Language, list[str]]:
    """First form per language is the display label; the rest are accepted utterances."""
    return {"en": [en], "ta": [ta, *roman], "hi": [hi, *roman]}


# code: (en label, ta label, hi label, romanised forms...)
_SYMPTOM_ROWS: dict[str, tuple[str, ...]] = {
    # ---- general medicine
    "fever": ("fever", "காய்ச்சல்", "बुखार", "kaaichal", "kaichal", "kaychal", "jvaram", "juram", "bukhar", "bukhaar", "taap"),
    "cough": ("cough", "இருமல்", "खांसी", "irumal", "irumbal", "khansi", "khaansi"),
    "cold": ("cold", "சளி", "जुकाम", "sali", "jalathosham", "zukam", "jukam", "nazla"),
    "body_ache": ("body ache", "உடம்பு வலி", "बदन दर्द", "udambu vali", "badan dard", "body pain"),
    "weakness": ("weakness", "சோர்வு", "कमजोरी", "sorvu", "udambu sorvu", "kamzori", "kamjori", "tiredness"),
    "dizziness": ("dizziness", "தலை சுற்றல்", "चक्कर", "thalai suthu", "thalai suththu", "mayakkam", "chakkar", "giddiness", "giddy"),
    "headache": ("headache", "தலை வலி", "सिर दर्द", "thalai vali", "sir dard", "sar dard", "sir mein dard"),
    "stomach_pain": ("stomach pain", "வயிறு வலி", "पेट दर्द", "vayiru vali", "vayitru vali", "pet dard", "pet mein dard"),
    "vomiting": ("vomiting", "வாந்தி", "उल्टी", "vaanthi", "vandhi", "ulti", "ultee"),
    "diarrhoea": ("loose motions", "பேதி", "दस्त", "baythi", "bedhi", "vayitru pokku", "dast", "loose motion"),
    "urine_burning": ("burning urine", "சிறுநீர் எரிச்சல்", "पेशाब में जलन", "erichal", "onnukku erichal", "peshab mein jalan", "peshab jalan"),
    "jaundice": ("jaundice", "மஞ்சள் காமாலை", "पीलिया", "manjal kaamaalai", "kamalai", "piliya", "peeliya"),
    "diabetes_followup": ("sugar (diabetes) follow-up", "சுகர்", "शुगर", "sugar irukku", "sakkarai noi", "sugar hai", "diabetes"),
    "bp_followup": ("BP follow-up", "பிபி", "बीपी", "bp irukku", "pressure irukku", "bp hai", "blood pressure"),
    "palpitations": ("palpitations", "படபடப்பு", "धड़कन तेज", "padapadappu", "dhadkan tez", "dil ki dhadkan", "palpitation"),
    "weight_loss": ("weight loss", "எடை குறைவு", "वजन कम", "edai kuraiyudhu", "vajan kam", "weight loss"),
    "sleep_problem": ("sleep problem", "தூக்கம் வரலை", "नींद नहीं आती", "thookkam varala", "neend nahi", "can't sleep"),
    "low_mood": ("low mood", "மன அழுத்தம்", "उदासी", "mana azhuththam", "manasu sariyilla", "udaasi", "udasi", "depressed"),
    "anxiety": ("ghabrahat / uneasiness", "பதட்டம்", "घबराहट", "ghabrahat", "ghabrahut", "padattam", "anxiety"),
    "breathlessness": ("breathlessness", "மூச்சு விட கஷ்டம்", "सांस फूलना", "moochu vaangala", "moochu vida kashtam", "saans phoolna", "saans ki takleef", "breathless"),
    "chest_pain": ("chest pain", "நெஞ்சு வலி", "छाती में दर्द", "nenju vali", "maarbu vali", "chhati mein dard", "seene mein dard"),
    # ---- dental
    "toothache": ("toothache", "பல் வலி", "दाँत दर्द", "pal vali", "pallu vali", "daant dard", "dant dard", "daant mein dard", "tooth pain"),
    "gum_swelling": ("gum swelling", "ஈறு வீக்கம்", "मसूड़े की सूजन", "eeru veekkam", "eeru veengirukku", "eeru veengi", "masooda sujan", "masoode mein sujan"),
    "gum_bleeding": ("bleeding gums", "ஈறில் ரத்தம்", "मसूड़ों से खून", "eeru ratham", "eeril ratham", "masoodon se khoon"),
    "mouth_ulcer": ("mouth ulcer", "வாய் புண்", "मुंह का छाला", "vaai pun", "vaai punnu", "munh ka chhala", "chhale"),
    "tooth_sensitivity": ("tooth sensitivity", "பல் கூச்சம்", "दाँत में ठंडा लगना", "pal koocham", "pal kusam", "daant mein thanda lagna", "thanda garam lagta"),
    "tooth_decay": ("decayed or broken tooth", "பல் சொத்தை", "दाँत में कीड़ा", "pal sothai", "pal udanjiduchu", "daant mein keeda", "daant toot"),
    # ---- ENT
    "ear_pain": ("ear pain", "காது வலி", "कान में दर्द", "kaadhu vali", "kaathu vali", "kaan dard", "kaan mein dard"),
    "ear_discharge": ("ear discharge", "காதில் சீழ்", "कान से पानी", "kaadhu seel", "kaadhula seel", "kaan se paani", "kaan behna"),
    "hearing_loss": ("hearing loss", "காது கேட்கலை", "सुनाई नहीं देता", "kaadhu ketkala", "kekkala", "sunai nahi", "kam sunai"),
    "ear_ringing": ("ringing in ear", "காதில் இரைச்சல்", "कान में आवाज़", "kaadhula sattham", "kaan mein awaaz", "kaan baj"),
    "blocked_nose": ("blocked nose", "மூக்கடைப்பு", "नाक बंद", "mookadaippu", "mooku adaippu", "naak band"),
    "sore_throat": ("sore throat", "தொண்டை வலி", "गले में दर्द", "thondai vali", "gale mein dard", "gala kharab", "gale mein kharash"),
    "hoarse_voice": ("hoarse voice", "குரல் கரகரப்பு", "आवाज़ बैठ गई", "kural kammiduchu", "kural karakarappu", "awaaz baith", "awaz baith"),
    "sinus_pain": ("sinus / face pain", "சைனஸ்", "साइनस", "sinus"),
    # ---- dermatology
    "rash": ("rash", "தடிப்பு", "दाने", "thadippu", "thadippugal", "daane", "dane", "rashes"),
    "itching": ("itching", "அரிப்பு", "खुजली", "arippu", "aripu", "khujli", "khujlee", "itch"),
    "pimples": ("pimples", "முகப்பரு", "मुंहासे", "mugaparu", "parukkal", "muhase", "muhaase"),
    "hair_loss": ("hair loss", "முடி உதிர்வு", "बाल झड़ना", "mudi kottudhu", "mudi uthirvu", "baal jhadna", "baal jhad"),
    "skin_patch": ("white patches", "வெள்ளை தழும்பு", "सफेद दाग", "vellai thazhumbu", "vellai pottu", "safed daag", "safed dhabbe"),
    "boil": ("boil", "கட்டி", "फोड़ा", "katti", "phoda", "fodaa"),
    "prickly_heat": ("prickly heat", "வேர்க்குரு", "घमौरी", "verkuru", "ghamori", "ghamoriyan"),
    "fungal_infection": ("ringworm / fungal patch", "படர்தாமரை", "दाद", "padarthamarai", "daad", "ringworm"),
    # ---- eye
    "eye_pain": ("eye pain", "கண் வலி", "आंख में दर्द", "kan vali", "kann vali", "aankh dard", "aankh mein dard", "aankh ka dard"),
    "red_eye": ("red eye", "கண் சிவப்பு", "आंख लाल", "kann sivappu", "kan sivappu", "kan sivandhirukku", "aankh laal", "aankhen laal"),
    "blurred_vision": ("blurred vision", "பார்வை மங்கல்", "धुंधला दिखता", "paarvai mangal", "paarvai mangudhu", "kan theriyala", "dhundla", "dhundhla", "kam dikhta"),
    "eye_watering": ("watering eye", "கண்ணில் நீர்", "आंख से पानी", "kan neer", "kannula thanni", "aankh se paani"),
    "eye_itching": ("itchy eye", "கண் அரிப்பு", "आंख में खुजली", "kan arippu", "aankh mein khujli"),
    # ---- orthopaedics
    "joint_pain": ("joint pain", "மூட்டு வலி", "जोड़ों में दर्द", "mootu vali", "moottu vali", "mutti vali", "jodon mein dard", "jodo ka dard"),
    "knee_pain": ("knee pain", "முழங்கால் வலி", "घुटने में दर्द", "muzhangal vali", "muttu vali", "ghutne mein dard", "ghutna dard", "ghutno mein dard"),
    "back_pain": ("back pain", "முதுகு வலி", "कमर दर्द", "mudhugu vali", "muthugu vali", "kamar dard", "peeth dard", "peeth ka dard", "kamar mein dard"),
    "neck_pain": ("neck pain", "கழுத்து வலி", "गर्दन दर्द", "kazhuthu vali", "gardan dard", "gardan mein dard"),
    "shoulder_pain": ("shoulder pain", "தோள் வலி", "कंधे में दर्द", "thol vali", "kandhe mein dard", "kandha dard"),
    "sprain": ("sprain", "சுளுக்கு", "मोच", "sulukku", "moch"),
    "fracture": ("possible broken bone", "எலும்பு முறிவு", "हड्डी टूट गई", "elumbu murivu", "elumbu odanjiduchu", "haddi toot", "fracture"),
    "fall_injury": ("fall / injury", "கீழே விழுந்தேன்", "गिर गया", "keezha vizhunthen", "vizhundhuten", "adi pattuchu", "gir gaya", "gir gayi", "chot lagi"),
    # ---- obstetrics & gynaecology
    "pregnancy": ("pregnancy", "கர்ப்பம்", "गर्भावस्था", "karpam", "karppam", "garbh", "pregnant", "pet se"),
    "period_pain": ("period pain", "மாதவிடாய் வலி", "माहवारी दर्द", "maadhavidai vali", "period vali", "mahwari dard", "period mein dard"),
    "missed_period": ("missed period", "மாதவிடாய் வரவில்லை", "पीरियड नहीं आया", "period varala", "theettu varala", "period nahi aaya", "mahina nahi aaya"),
    "irregular_periods": ("irregular or heavy periods", "மாதவிடாய் சீரில்லை", "माहवारी अनियमित", "period sariya varala", "period late", "period zyada"),
    "vaginal_discharge": ("white discharge", "வெள்ளைப்படுதல்", "सफेद पानी", "vellai paduthal", "vellaipaduthal", "safed paani", "safed pani"),
    # ---- paediatrics
    "baby_feeding": ("child not feeding well", "குழந்தை சாப்பிடலை", "बच्चा खाना नहीं खा रहा", "kuzhandhai saapdala", "baby saapdala", "bachcha kha nahi raha"),
    "immunisation": ("vaccination", "தடுப்பூசி", "टीका", "thaduppoosi", "teeka", "vaccine", "vaccination"),
}

SYMPTOMS: dict[str, dict[Language, list[str]]] = {key: _forms(*row) for key, row in _SYMPTOM_ROWS.items()}

# canonical symptom -> departments it points to, with a weight (0..1)
SYMPTOM_DEPARTMENTS: dict[str, dict[DepartmentId, float]] = {}
_DEPT_GROUPS: dict[DepartmentId, tuple[float, tuple[str, ...]]] = {
    "dental": (.92, ("toothache", "gum_swelling", "gum_bleeding", "mouth_ulcer", "tooth_sensitivity", "tooth_decay")),
    "ent": (.90, ("ear_pain", "ear_discharge", "hearing_loss", "ear_ringing", "blocked_nose", "sore_throat", "hoarse_voice", "sinus_pain")),
    "derm": (.88, ("rash", "itching", "pimples", "hair_loss", "skin_patch", "boil", "prickly_heat", "fungal_infection")),
    "eye": (.92, ("eye_pain", "red_eye", "blurred_vision", "eye_watering", "eye_itching")),
    "ortho": (.90, ("joint_pain", "knee_pain", "back_pain", "neck_pain", "shoulder_pain", "sprain", "fracture", "fall_injury")),
    "obg": (.94, ("pregnancy", "period_pain", "missed_period", "irregular_periods", "vaginal_discharge")),
    "paeds": (.85, ("baby_feeding", "immunisation")),
}
for _dept, (_weight, _codes) in _DEPT_GROUPS.items():
    for _code in _codes:
        SYMPTOM_DEPARTMENTS[_code] = {_dept: _weight}
for _code in SYMPTOMS:
    SYMPTOM_DEPARTMENTS.setdefault(_code, {"general": .70})

OBG_SYMPTOMS = frozenset(_DEPT_GROUPS["obg"][1])
# A child under the cut-off still goes to these OPDs when the complaint is clearly theirs (§1b).
# (sore throat with fever in a child stays with Paediatrics)
CHILD_SPECIALTY_SYMPTOMS = frozenset(_DEPT_GROUPS["dental"][1] + _DEPT_GROUPS["eye"][1]
                                     + tuple(s for s in _DEPT_GROUPS["ent"][1] if s != "sore_throat"))

# canonical body site -> language -> surface forms
BODY_SITES: dict[str, dict[Language, list[str]]] = {
    "tooth": _forms("tooth", "பல்", "दाँत", "pallu", "daant", "dant", "दांत", "teeth"),
    "ear": _forms("ear", "காது", "कान", "kaadhu", "kaathu", "kaan"),
    "eye": _forms("eye", "கண்", "आंख", "kannu", "aankh", "आँख", "aankhon"),
    "chest": _forms("chest", "நெஞ்சு", "छाती", "nenju", "maarbu", "chhati", "seene", "सीने"),
    "knee": _forms("knee", "முழங்கால்", "घुटना", "muzhangal", "ghutna", "ghutne", "घुटने"),
    "back": _forms("back", "முதுகு", "कमर", "mudhugu", "muthugu", "kamar", "peeth", "पीठ"),
    "head": _forms("head", "தலை", "सिर", "thalai", "sir", "sar"),
    "stomach": _forms("stomach", "வயிறு", "पेट", "vayiru", "vayitru", "pet"),
    "throat": _forms("throat", "தொண்டை", "गला", "thondai", "gala", "gale", "गले"),
    "joint": _forms("joint", "மூட்டு", "जोड़", "moottu", "mootu", "jod", "jodon"),
    "neck": _forms("neck", "கழுத்து", "गर्दन", "kazhuthu", "gardan"),
    "skin": _forms("skin", "தோல்", "त्वचा", "tholu", "chamdi", "चमड़ी"),
}
PAIN_WORDS = ["pain", "ache", "hurts", "vali", "valikkudhu", "valikudhu", "வலி", "dard", "दर्द", "takleef", "तकलीफ"]
# body site + a pain word anywhere in the utterance -> symptom ("दाँत में बहुत दर्द" -> toothache)
SITE_PAIN_SYMPTOM = {"tooth": "toothache", "ear": "ear_pain", "eye": "eye_pain", "chest": "chest_pain",
                     "knee": "knee_pain", "back": "back_pain", "head": "headache", "stomach": "stomach_pain",
                     "throat": "sore_throat", "joint": "joint_pain", "neck": "neck_pain"}

# Headache that comes with screen use / looking or reading: still General Medicine (never an
# emergency), but the doctor sees a note to consider an Eye check (refraction).
SCREEN_LOOKING_WORDS = ["mobile", "मोबाइल", "phone", "फोन", "फ़ोन", "screen", "स्क्रीन", "computer",
                        "कंप्यूटर", "laptop", "लैपटॉप", "tv", "टीवी", "reading", "looking", "पढ़", "देख",
                        "padhne", "padhta", "dekhne", "dekhta", "மொபைல்", "போன்", "டிவி", "பார்க்க",
                        "பார்க்கும்", "படிக்க", "படிக்கும்", "paakkum", "paarkum", "padikkum"]
SCREEN_HEADACHE_NOTE = ("headache worse with screen use / looking or reading: consider an Eye OPD "
                        "check (refraction)")

# Ambiguous lay words that must be clarified before routing (research §1b, §6.7).
AMBIGUOUS_WORDS: dict[str, list[str]] = {
    "ghabrahat": ["ghabrahat", "ghabrahut", "ghabarahat", "घबराहट", "घबराहत"],
    "mayakkam": ["mayakkam", "mayakam", "மயக்கம்", "மயக்கமா", "chakkar", "चक्कर"],
}

# ---- yes / no (merged into the engine's parser; keep kiosk button words first)
_YES = {"ta": ["சரி", "ஆமா", "ஆம்", "ஆமாம்", "sari", "seri", "aamaa", "aama", "aamam", "amaa", "ok"],
        "hi": ["हाँ", "हां", "हा", "जी", "जी हाँ", "ठीक है", "haan", "han", "haa", "ha", "ji", "haanji", "theek hai"],
        "en": ["yes", "yeah", "ok", "okay", "correct", "right"]}
_NO = {"ta": ["இல்லை", "இல்ல", "இல்லீங்க", "கிடையாது", "illa", "illai", "illainga", "kidaiyathu", "edhuvum illa"],
       "hi": ["नहीं", "नही", "ना", "कोई नहीं", "nahi", "nahin", "na", "koi nahi"],
       "en": ["no", "none", "nothing", "nope"]}


def _with_punct(table: dict[str, list[str]]) -> dict[Language, list[str]]:
    # The engine's tokenizer keeps a trailing "." or "।" on a word ("இல்லை." / "नहीं।"),
    # so each word is also listed with that ending.
    return {lang: [*words, *(w + p for w in words for p in (".", "।") if " " not in w)]
            for lang, words in table.items()}  # type: ignore[misc]


YES_WORDS: dict[Language, list[str]] = _with_punct(_YES)
NO_WORDS: dict[Language, list[str]] = _with_punct(_NO)

# ---- numbers and duration units (the engine's `providers.rules` parses these; listed here
# for intake and documentation). "naalu naal" = 4 days, "rendu vaaram" = 14 days.
NUMBER_WORDS: dict[str, int] = {
    "onnu": 1, "oru": 1, "rendu": 2, "moonu": 3, "naalu": 4, "anju": 5, "aaru": 6, "ezhu": 7, "ettu": 8, "onbathu": 9, "pathu": 10,
    "ஒண்ணு": 1, "ரெண்டு": 2, "மூணு": 3, "நாலு": 4, "அஞ்சு": 5, "ஆறு": 6, "ஏழு": 7, "எட்டு": 8, "ஒன்பது": 9, "பத்து": 10,
    "ek": 1, "do": 2, "teen": 3, "chaar": 4, "paanch": 5, "chhe": 6, "saat": 7, "aath": 8, "nau": 9, "das": 10,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "छह": 6, "सात": 7, "आठ": 8, "नौ": 9, "दस": 10,
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}
DURATION_UNITS: dict[str, float] = {"naal": 1, "நாள்": 1, "din": 1, "दिन": 1, "day": 1,
                                    "vaaram": 7, "வாரம்": 7, "hafta": 7, "हफ्ता": 7, "week": 7,
                                    "maasam": 30, "மாசம்": 30, "mahina": 30, "महीना": 30, "month": 30}
# Words that start like a duration unit but are not one ("maathirai" = tablet, not "maadham").
NOT_DURATION_PREFIXES = ("மாத்திர", "மாத்தர", "மாதவிட", "maathir", "mathir", "maatthir", "maadhavidai")

# ---- severity words -> 1..5 (asked as "1 to 5"; ≥ "unbearable" is red flag A10)
SEVERITY_WORDS: dict[int, list[str]] = {
    1: ["very little", "romba konjam", "bahut thoda"],
    2: ["mild", "konjam", "lesa", "lesaa", "thoda", "halka", "kam"],
    3: ["moderate", "medium", "paravaillai", "theek thaak", "beech mein"],
    4: ["severe", "a lot", "romba", "rombo", "ரொம்ப", "bahut", "बहुत", "zyada", "ज़्यादा"],
    5: ["unbearable", "worst", "thaanga mudiyala", "தாங்க முடியல", "bardaasht nahi", "bardaasht se bahar", "बर्दाश्त"],
}

# ---- teach-back: time of day and food timing
TIME_WORDS: dict[str, list[str]] = {
    "morning": ["morning", "kaalai", "kaalaiyil", "kaalaila", "காலை", "subah", "suba", "सुबह"],
    "noon": ["noon", "afternoon", "lunch", "madhiyam", "mathiyam", "மதியம்", "dopahar", "dupahar", "दोपहर"],
    "night": ["night", "evening", "iravu", "iravil", "raathiri", "இரவு", "இரவி", "ராத்திரி", "raat", "रात", "shaam", "शाम"],
}
ALL_TIMES_WORDS = ["three times", "moonu vela", "moonu velai", "மூணு வேளை", "மூன்று வேளை", "teen baar", "teen bar", "तीन बार"]
FOOD_WORDS: dict[str, list[str]] = {
    "before": ["before", "before food", "before eating", "before meal", "empty stomach", "saappaattukku munnaadi", "munnaadi", "munnadi",
               "முன்னாடி", "முன்", "verum vayitril", "khaane se pehle", "khane se pehle", "pehle", "पहले", "khali pet"],
    "after": ["after", "after food", "after eating", "after meal", "saappaattukku appuram", "appuram", "apram", "piragu", "pirahu",
              "அப்புறம்", "பிறகு", "பின்", "khaane ke baad", "khane ke baad", "baad", "बाद"],
}

# chronic illnesses (research §1c core question 7), for the gm_chronic answer
CHRONIC_CONDITIONS: dict[str, list[str]] = {
    "diabetes": ["sugar", "சுகர்", "சர்க்கரை", "sakkarai", "शुगर", "diabetes", "madhumeh", "मधुमेह"],
    "hypertension (BP)": ["bp", "பிபி", "बीपी", "pressure", "blood pressure"],
    "heart disease": ["heart", "இதய", "idhaya", "दिल", "dil ki"],
    "asthma": ["asthma", "ஆஸ்துமா", "இழுப்பு", "izhuppu", "dama", "दमा"],
    "epilepsy (fits)": ["fits", "valippu", "வலிப்பு", "mirgi", "मिर्गी"],
    "TB": ["tb", "டிபி", "टीबी"],
    "kidney disease": ["kidney", "கிட்னி", "किडनी"],
    "thyroid": ["thyroid", "தைராய்டு", "थायराइड"],
}

# ---- common medicines and allergy phrases
MEDICINES: dict[str, list[str]] = {
    "metformin (sugar tablet)": ["metformin", "மெட்ஃபார்மின்", "मेटफॉर्मिन", "sugar maathirai", "sugar mathirai", "sugar tablet",
                                 "சுகர் மாத்திரை", "शुगर की गोली", "sugar ki goli", "sugar ki dawa"],
    "amlodipine (BP tablet)": ["amlodipine", "bp tablet", "bp maathirai", "pressure maathirai", "பிபி மாத்திரை", "बीपी की गोली", "bp ki goli", "bp ki dawa"],
    "insulin": ["insulin", "இன்சுலின்", "इंसुलिन", "oosi"],
    "paracetamol": ["paracetamol", "dolo", "crocin", "calpol", "பாராசிட்டமால்", "पैरासिटामोल"],
    "aspirin": ["aspirin", "ecosprin", "ஆஸ்பிரின்", "एस्पिरिन"],
    "thyroid tablet": ["thyroid", "thyronorm", "eltroxin", "தைராய்டு", "थायराइड"],
    "inhaler": ["inhaler", "asthalin", "pump", "இன்ஹேலர்", "इनहेलर"],
    "home / AYUSH remedy": ["kashayam", "kashaayam", "siddha", "nattu marundhu", "ayurvedic", "desi dawa", "kadha", "homeopathy"],
}
ALLERGY_WORDS = ["allergy", "allergic", "allerg", "ஒவ்வாமை", "அலர்ஜி", "एलर्जी", "ovvamai"]
ALLERGENS: dict[str, list[str]] = {
    "penicillin": ["penicillin", "பெனிசிலின்", "पेनिसिलिन"],
    "sulfa drugs": ["sulfa", "sulpha"],
    "painkillers (NSAIDs)": ["painkiller", "ibuprofen", "diclofenac", "brufen", "vali maathirai", "dard ki goli"],
    "injection": ["injection", "oosi", "ஊசி", "इंजेक्शन", "sui"],
    "seafood / prawn": ["prawn", "eraal", "இறால்", "jhinga", "seafood", "fish", "meen", "मछली"],
    "peanut": ["peanut", "groundnut", "kadalai", "nilakadalai", "moongphali", "मूंगफली"],
    "egg": ["egg", "muttai", "முட்டை", "anda", "अंडा"],
    "milk": ["milk allergy", "paal allergy", "doodh se allergy"],
}

NEGATION_WORDS = ["illa", "illai", "இல்லை", "இல்ல", "nahi", "nahin", "नहीं", "नही", "no", "none", "not", "never",
                  "koi nahi", "edhuvum illa", "kidaiyathu", "கிடையாது", "nothing"]


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFC", text or "").lower().replace("।", " ").replace("॥", " ")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s஀-௿ऀ-ॿ]", " ", text)).strip()


def _close(word: str, needle: str) -> bool:
    """One substitution/insertion/deletion apart, or a suffixed form of it."""
    if word.startswith(needle):
        return True
    if abs(len(word) - len(needle)) > 1:
        # agglutinated forms: compare the first len(needle) letters
        word = word[: len(needle)]
    if len(word) == len(needle):
        return sum(a != b for a, b in zip(word, needle)) <= 1
    short, long_ = sorted((word, needle), key=len)
    return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


def matches(text: str, phrase: str) -> bool:
    """Tolerant phrase matcher.

    Script phrases: substring. Romanised phrases: each word must start a word in the text,
    in order and adjacent; words of 6+ letters tolerate one letter of ASR spelling drift.
    """
    hay, needle = normalise(text), normalise(phrase)
    if not needle or not hay:
        return False
    if not needle.isascii():
        return needle in hay
    if re.search(r"(?<![\w])" + re.escape(needle), hay):
        return True
    words, parts = hay.split(), needle.split()
    if all(len(p) < 6 for p in parts):
        return False
    for start in range(len(words) - len(parts) + 1):
        if all((words[start + k].startswith(p) if len(p) < 6 else _close(words[start + k], p))
               for k, p in enumerate(parts)):
            return True
    return False


def find_any(text: str, phrases: list[str]) -> str | None:
    return next((p for p in phrases if matches(text, p)), None)


def has_negation(text: str) -> bool:
    toks = normalise(text).split()
    return any(w in toks for w in NEGATION_WORDS if " " not in w) or any(
        w in normalise(text) for w in NEGATION_WORDS if " " in w)


def all_forms(table: dict[str, dict[Language, list[str]]], code: str) -> list[str]:
    return [form for forms in table[code].values() for form in forms]
