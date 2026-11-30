"""Rules "provider": the no-key path (ARCHITECTURE section 3).

With no LLM key, understanding comes from the clinical lexicon (`clinical/lexicon.py`),
language output from templates (`clinical/prompts.py`), and translation is unavailable
(`interpreter.translate` raises `KeyNotSet`). This module holds the shared deterministic
helpers: yes/no detection and number / duration normalisation in ta, hi and en, in native
script and romanised (browser STT output varies), e.g. "இல்லை, நாலு நாள்" -> no + 4 days.

Module functions (`is_yes`, `is_no`, `parse_number`, `parse_duration_days`, `parse_age`,
`strip_yes_no`) are also exposed as `RulesProvider` methods for agents.
"""

from __future__ import annotations

import re
import unicodedata

from ..models import Language

# --------------------------------------------------------------------------- tokens

_TOKEN_RE = re.compile(r"[^\W_]+(?:[.'][^\W_]+)*", re.UNICODE)


def _normalise(text: str) -> str:
    text = unicodedata.normalize("NFC", text or "").lower()
    # Native digits -> ASCII; split "4days" / "4நாள்" into number + word.
    text = "".join(str(unicodedata.digit(ch)) if ch.isdigit() and not ch.isascii() else ch for ch in text)
    return re.sub(r"(\d)([^\d\s.,])", r"\1 \2", text)


def tokens(text: str) -> list[str]:
    """Lower-cased word tokens (Tamil/Devanagari combining marks stay inside words)."""
    return re.findall(r"[\w஀-௿ऀ-ॿ.]+", _normalise(text))


# --------------------------------------------------------------------------- yes / no

YES_WORDS: set[str] = {
    # Tamil
    "சரி", "சரிதான்", "சரியா", "சரியே", "ஆமா", "ஆமாம்", "ஆம்", "ஓகே", "ஓக்கே", "சம்மதம்",
    "sari", "seri", "saridhaan", "sarithan", "aama", "aamaa", "aamam", "amam", "ama", "sammadham",
    # Hindi
    "हाँ", "हां", "हा", "जी", "ठीक", "सही", "बिल्कुल", "हाँजी",
    "haan", "han", "haa", "ha", "haanji", "ji", "theek", "thik", "sahi", "bilkul",
    # English
    "yes", "yeah", "yep", "yup", "ok", "okay", "sure", "correct", "right", "fine",
}
NO_WORDS: set[str] = {
    # Tamil
    "இல்லை", "இல்ல", "இல்லே", "இல்லீங்க", "வேண்டாம்", "வேணாம்", "தப்பு", "தவறு", "கிடையாது",
    "illa", "illai", "ille", "illainga", "vendam", "vendaam", "venaam", "venam", "thappu",
    "thavaru", "kidaiyathu", "kidaiyadhu",
    # Hindi
    "नहीं", "नही", "नहि", "मत", "ग़लत", "गलत", "ना",
    "nahi", "nahin", "nahee", "galat", "mat",
    # English
    "no", "nope", "not", "wrong", "none", "never", "nothing",
}


def _merge_lexicon_words() -> None:
    """Add the clinical lexicon's yes/no words when that module provides them."""
    try:
        from ..clinical import lexicon
    except Exception:  # noqa: BLE001 - clinical data is optional here
        return
    for source, target in ((getattr(lexicon, "YES_WORDS", {}), YES_WORDS),
                           (getattr(lexicon, "NO_WORDS", {}), NO_WORDS)):
        if isinstance(source, dict):
            for words in source.values():
                for word in words or []:
                    for tok in tokens(str(word)):
                        target.add(tok)


_merged = False


def _ensure_merged() -> None:
    global _merged
    if not _merged:
        _merge_lexicon_words()
        _merged = True


def is_no(text: str, language: Language | None = None) -> bool:
    """Any negation word ("illa", "நहीं", "no") -> True. Negation dominates "sari illa"."""
    _ensure_merged()
    return any(tok in NO_WORDS for tok in tokens(text))


def is_yes(text: str, language: Language | None = None) -> bool:
    """An affirmative word and no negation word."""
    _ensure_merged()
    toks = tokens(text)
    if any(tok in NO_WORDS for tok in toks):
        return False
    return any(tok in YES_WORDS or tok.startswith(("சரி", "ஆமா")) for tok in toks)


def strip_yes_no(text: str) -> str:
    """Remove yes/no words, keep the rest ("இல்லை, நாலு நாள்" -> "நாலு நாள்")."""
    _ensure_merged()
    kept = [
        part
        for part in re.split(r"(\s+|[,.;!?।])", text or "")
        if not (part.strip() and all(t in NO_WORDS or t in YES_WORDS for t in tokens(part)))
    ]
    return re.sub(r"^[\s,.;!?।-]+|[\s,.;!?।-]+$", "", "".join(kept)).strip()


# --------------------------------------------------------------------------- numbers

_UNITS: dict[str, float] = {
    # English
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
    "eighty": 80, "ninety": 90, "couple": 2, "few": 3, "half": 0.5,
    # Tamil, romanised
    "onnu": 1, "onru": 1, "ondru": 1, "oru": 1, "rendu": 2, "randu": 2, "irandu": 2,
    "erandu": 2, "moonu": 3, "munu": 3, "moondru": 3, "mundru": 3, "naalu": 4, "nalu": 4,
    "naangu": 4, "nangu": 4, "anju": 5, "anji": 5, "ainthu": 5, "aindhu": 5, "aaru": 6,
    "ezhu": 7, "yezhu": 7, "elu": 7, "ettu": 8, "onbathu": 9, "ombathu": 9, "onpathu": 9,
    "pathu": 10, "paththu": 10, "patthu": 10, "padhinanju": 15, "pathinainthu": 15,
    "irupathu": 20, "irubathu": 20, "muppathu": 30, "naarpathu": 40, "narpathu": 40,
    "aimbathu": 50, "ambathu": 50, "arubathu": 60, "aruvathu": 60, "ezhubathu": 70,
    "ezhupathu": 70, "enbathu": 80, "thonnooru": 90, "thonnuru": 90, "arai": 0.5,
    # Tamil script
    "ஒன்று": 1, "ஒண்ணு": 1, "ஒரு": 1, "இரண்டு": 2, "ரெண்டு": 2, "இரெண்டு": 2,
    "மூன்று": 3, "மூணு": 3, "நான்கு": 4, "நாலு": 4, "ஐந்து": 5, "அஞ்சு": 5, "ஆறு": 6,
    "ஏழு": 7, "எட்டு": 8, "ஒன்பது": 9, "பத்து": 10, "பதினைந்து": 15, "பதினஞ்சு": 15,
    "இருபது": 20, "முப்பது": 30, "நாற்பது": 40, "ஐம்பது": 50, "அறுபது": 60, "எழுபது": 70,
    "எண்பது": 80, "தொண்ணூறு": 90, "அரை": 0.5,
    # Hindi, romanised and Devanagari
    "ek": 1, "do": 2, "teen": 3, "tin": 3, "chaar": 4, "char": 4, "paanch": 5, "panch": 5,
    "chhe": 6, "chhah": 6, "che": 6, "saat": 7, "aath": 8, "nau": 9, "das": 10,
    "pandrah": 15, "bees": 20, "tees": 30, "chaalis": 40, "pachaas": 50, "saath": 60,
    "sattar": 70, "assi": 80, "nabbe": 90, "dedh": 1.5, "dhai": 2.5, "aadha": 0.5,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "छः": 6, "छे": 6,
    "सात": 7, "आठ": 8, "नौ": 9, "दस": 10, "पंद्रह": 15, "बीस": 20, "तीस": 30,
    "चालीस": 40, "पचास": 50, "साठ": 60, "सत्तर": 70, "अस्सी": 80, "नब्बे": 90,
    "डेढ़": 1.5, "ढाई": 2.5, "आधा": 0.5,
    # English teens
    "thirteen": 13, "fourteen": 14, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    # Tamil teens
    "பதினொன்று": 11, "பன்னிரண்டு": 12, "பதிமூன்று": 13, "பதினான்கு": 14, "பதினாறு": 16,
    "பதினேழு": 17, "பதினெட்டு": 18, "பத்தொன்பது": 19,
    # Hindi 11-99 (ages are often said this way: "इक्कीस साल")
    "ग्यारह": 11, "बारह": 12, "तेरह": 13, "चौदह": 14, "सोलह": 16, "सत्रह": 17, "अठारह": 18,
    "उन्नीस": 19, "इक्कीस": 21, "बाईस": 22, "तेईस": 23, "चौबीस": 24, "पच्चीस": 25, "छब्बीस": 26,
    "सत्ताईस": 27, "अट्ठाईस": 28, "उनतीस": 29, "इकतीस": 31, "बत्तीस": 32, "तैंतीस": 33,
    "चौंतीस": 34, "पैंतीस": 35, "छत्तीस": 36, "सैंतीस": 37, "अड़तीस": 38, "उनतालीस": 39,
    "इकतालीस": 41, "बयालीस": 42, "तैंतालीस": 43, "चवालीस": 44, "पैंतालीस": 45, "छियालीस": 46,
    "सैंतालीस": 47, "अड़तालीस": 48, "उनचास": 49, "इक्यावन": 51, "बावन": 52, "तिरपन": 53,
    "चौवन": 54, "पचपन": 55, "छप्पन": 56, "सत्तावन": 57, "अट्ठावन": 58, "उनसठ": 59, "इकसठ": 61,
    "बासठ": 62, "तिरसठ": 63, "चौंसठ": 64, "पैंसठ": 65, "छियासठ": 66, "सड़सठ": 67, "अड़सठ": 68,
    "उनहत्तर": 69, "इकहत्तर": 71, "बहत्तर": 72, "तिहत्तर": 73, "चौहत्तर": 74, "पचहत्तर": 75,
    "छिहत्तर": 76, "सतहत्तर": 77, "अठहत्तर": 78, "उनासी": 79, "इक्यासी": 81, "बयासी": 82,
    "तिरासी": 83, "चौरासी": 84, "पचासी": 85, "छियासी": 86, "सत्तासी": 87, "अट्ठासी": 88, "नवासी": 89,
    "gyarah": 11, "barah": 12, "terah": 13, "chaudah": 14, "solah": 16, "satrah": 17,
    "atharah": 18, "unnis": 19, "ikkis": 21, "bais": 22, "chaubis": 24, "pachis": 25,
    "pachchis": 25, "chhabbis": 26, "pachpan": 55,
}
# Tamil tens that combine with a following unit: "எழுபத்தி இரண்டு" / "ezhupathi rendu" = 72.
_TENS_PREFIX: dict[str, int] = {
    "irupaththi": 20, "irupathi": 20, "muppaththi": 30, "muppathi": 30, "naarpaththi": 40,
    "naarpathi": 40, "aimbaththi": 50, "aimbathi": 50, "arubaththi": 60, "arubathi": 60,
    "ezhupaththi": 70, "ezhupathi": 70, "enbaththi": 80, "enbathi": 80,
    "இருபத்தி": 20, "இருபத்து": 20, "முப்பத்தி": 30, "முப்பத்து": 30, "நாற்பத்தி": 40,
    "நாற்பத்து": 40, "ஐம்பத்தி": 50, "ஐம்பத்து": 50, "அறுபத்தி": 60, "அறுபத்து": 60,
    "எழுபத்தி": 70, "எழுபத்து": 70, "எண்பத்தி": 80, "எண்பத்து": 80,
}
_ARTICLES = {"a", "an"}  # "a week" -> 1 week, only directly before a unit


def _token_number(tok: str) -> float | None:
    if re.fullmatch(r"\d+(?:\.\d+)?", tok):
        return float(tok)
    return _UNITS.get(tok)


def _numbers(toks: list[str]) -> list[tuple[int, int, float]]:
    """(start, end, value) for every number in the token list, combining 70 + 2 -> 72."""
    found: list[tuple[int, int, float]] = []
    i = 0
    while i < len(toks):
        tok = toks[i]
        if tok in _TENS_PREFIX:
            nxt = _token_number(toks[i + 1]) if i + 1 < len(toks) else None
            if nxt is not None and nxt < 10:
                found.append((i, i + 2, _TENS_PREFIX[tok] + nxt))
                i += 2
                continue
            found.append((i, i + 1, float(_TENS_PREFIX[tok])))
            i += 1
            continue
        value = _token_number(tok)
        if value is not None:
            # English "twenty two", Hindi-free compounds: tens followed by a unit digit
            nxt = _token_number(toks[i + 1]) if i + 1 < len(toks) else None
            if value >= 20 and value % 10 == 0 and nxt is not None and 0 < nxt < 10:
                found.append((i, i + 2, value + nxt))
                i += 2
                continue
            found.append((i, i + 1, value))
        i += 1
    return found


def parse_number(text: str, language: Language | None = None) -> float | None:
    """First spoken number in ta/hi/en (digits, words, romanised) -> value, or None."""
    nums = _numbers(tokens(text))
    return nums[0][2] if nums else None


# --------------------------------------------------------------------------- durations

_UNIT_DAYS: list[tuple[tuple[str, ...], float]] = [
    # (prefixes, days). Checked after numbers, so "naalu" (four) never reads as "naal" (day).
    (("hour", "hr", "mani", "மணி", "ghant", "घंट"), 1 / 24),
    (("day", "naal", "naat", "நாள", "நாள்", "நாட்க", "din", "दिन", "roj", "roz", "रोज़"), 1),
    (("week", "wk", "vaar", "vaaram", "varam", "வாரம", "வார", "haft", "हफ्त", "हफ़्त",
      "saptah", "सप्ताह"), 7),
    (("month", "maas", "maasam", "masam", "maadh", "madham", "மாதம", "மாத", "மாச",
      "mahin", "महीन", "महिन"), 30),
    (("year", "yr", "varush", "varsh", "varud", "வருட", "வருஷ", "saal", "sal", "साल",
      "वर्ष", "baras"), 365),
]
_NOT_UNITS = {"naalu", "நாலு", "das", "sal"}  # number words that look like unit prefixes
_RELATIVE_DAYS: dict[str, float] = {
    "yesterday": 1, "nethu": 1, "netru": 1, "nethiki": 1, "நேற்று": 1, "நேத்து": 1,
    "kal": 1, "कल": 1, "parson": 2, "परसों": 2, "munthanaal": 2, "முந்தாநாள்": 2,
    "today": 0.5, "inniki": 0.5, "indru": 0.5, "இன்று": 0.5, "இன்னிக்கு": 0.5,
    "aaj": 0.5, "आज": 0.5, "morning": 0.5, "kaalai": 0.5, "காலை": 0.5, "subah": 0.5,
    "सुबह": 0.5,
}


def _unit_days(tok: str) -> float | None:
    if tok in _NOT_UNITS and tok != "sal":
        return None
    for prefixes, days in _UNIT_DAYS:
        if tok.startswith(prefixes):
            return days
    return None


def parse_duration_days(text: str, language: Language | None = None) -> float | None:
    """Duration phrases such as "3 naal", "do din", "oru vaaram", "நாலு நாள்" -> days."""
    toks = tokens(text)
    for start, end, value in _numbers(toks):
        for j in range(end, min(end + 2, len(toks))):
            days = _unit_days(toks[j])
            if days is not None:
                return round(value * days, 2)
    for i, tok in enumerate(toks):
        days = _unit_days(tok)
        if days is not None and tok not in _NOT_UNITS:
            if i > 0 and toks[i - 1] in _ARTICLES:
                return days
            if days >= 7:  # "since a week", "hafte se", "maasama"
                return days
    for tok in toks:
        if tok in _RELATIVE_DAYS:
            return _RELATIVE_DAYS[tok]
    return None


# Age parsing is safety relevant (a child gets the child danger questions), so it is strict:
# an age is returned only from a confident parse, otherwise None ("don't know" beats a wrong age).
_AGE_MARKERS = ("vayas", "vayadh", "vayath", "வயசு", "வயது", "வயச", "umar", "umr", "उम्र", "उमर",
                "age", "aged", "वय")  # words that mean "age" itself
_AGE_UNITS = ("saal", "sal", "साल", "बरस", "baras", "year", "yr", "वर्ष", "varsh", "வருஷ", "வருட",
              "வயசு", "வயது", "vayasu", "vayasa")  # "<n> years"
_AGE_OLD = ("old",)
_AGE_OF = ("का", "की", "के", "ka", "ki", "ke")  # "30 साल का हूँ"
_AGE_BE = ("हूँ", "हूं", "हू", "है", "hoon", "hun", "hu", "hai", "होगा", "होगी")
_RELATION_WORDS = ("my son", "my daughter", "मेरा बेटा", "मेरी बेटी", "मेरे बेटे", "mera beta",
                   "meri beti", "என் மகன்", "என் மகள்", "en magan", "en magal", "en ponnu", "en paiyan")


def _combine_age(values: list[float]) -> int | None:
    """One number phrase -> value, or None when it is not a single clear number.

    "21" / "इक्कीस" / "twenty one" / "இருபத்தி ஒன்று" come in as one value. Hindi speech
    recognition also writes 21 as "एक बीस" (unit then tens): that is combined to 21. Any other
    run of number words ("दो तीन" = two or three) is ambiguous.
    """
    if any(v != int(v) for v in values):
        return None
    if len(values) == 1:
        return int(values[0])
    if len(values) == 2 and 1 <= values[0] <= 9 and values[1] in (20, 30, 40, 50, 60, 70, 80, 90):
        return int(values[1] + values[0])
    return None


def _number_groups(toks: list[str]) -> list[tuple[int, int, list[float]]]:
    """Adjacent number spans merged into phrases: (start, end, [values])."""
    groups: list[tuple[int, int, list[float]]] = []
    for start, end, value in _numbers(toks):
        if groups and groups[-1][1] == start:
            g_start, _, vals = groups[-1]
            groups[-1] = (g_start, end, [*vals, value])
        else:
            groups.append((start, end, [value]))
    return groups


_SINCE = ("से", "se", "since", "from", "ago", "pehle", "पहले", "aagudhu", "ஆகுது", "ஆச்சு", "aachu")


def parse_age(text: str, language: Language | None = None, *, asked: bool = False) -> int | None:
    """Age in years from a confident phrase, else None.

    Accepted: an age word next to the number ("उम्र 35", "age 21", "72 வயசு", "வயது 40"),
    or "<n> years old" / "<n> साल का हूँ". "उम्र <n> साल" (marker + number + unit) wins over
    everything else. "2 साल से" (for two years) is a duration, never an age. When the kiosk
    has just asked for the age (`asked=True`), "<n> years" / "<n> साल" alone also counts. Two different
    ages, or a number phrase that is not one clear number, give None.
    """
    toks = tokens(text)
    strong: list[int | None] = []
    weak: list[int | None] = []
    for start, end, vals in _number_groups(toks):
        before = toks[max(0, start - 2) : start]
        after = toks[end : end + 3]
        marker = any(t.startswith(_AGE_MARKERS) for t in before) or (
            bool(after) and after[0].startswith(_AGE_MARKERS))
        unit = bool(after) and after[0].startswith(_AGE_UNITS)
        old = unit and (
            any(t in _AGE_OLD for t in after[1:2])
            or (len(after) >= 3 and after[1] in _AGE_OF and after[2] in _AGE_BE)
        )
        if asked and unit and not old:
            old = not any(t.startswith(_SINCE) for t in after[1:3])
        if not (marker or old):
            continue
        value = _combine_age(vals)
        if value is not None and not 0 < value < 120:
            value = None
        (strong if marker and unit else weak).append(value)
    found = strong or weak
    if not found or any(v is None for v in found) or len(set(found)) != 1:
        return None
    return found[0]


def parse_relation_age(text: str) -> int | None:
    """"my son is 5" / "मेरा बेटा 6 साल का है": a child's age stated by a parent."""
    low = " ".join(tokens(text))
    for phrase in _RELATION_WORDS:
        idx = low.find(phrase)
        if idx == -1:
            continue
        rest = tokens(low[idx + len(phrase) :])[:4]
        groups = _number_groups(rest)
        if len(groups) == 1:
            value = _combine_age(groups[0][2])
            if value is not None and 0 < value < 18:
                return value
    return None


def age_group(age: int | None) -> str | None:
    if age is None:
        return None
    if age < 12:  # PAEDS_AGE_CUTOFF
        return "child"
    if age >= 60:
        return "elder"
    return "adult"


class RulesProvider:
    """Deterministic helpers shared by agents. Never makes a network call."""

    name = "rules"

    def parse_number(self, text: str, language: Language) -> float | None:
        """Spoken number in ta/hi/en (digits, words, romanised) -> value, or None."""
        return parse_number(text, language)

    def parse_duration_days(self, text: str, language: Language) -> float | None:
        """Duration phrases such as "3 naal", "do din", "since last week" -> days, or None."""
        return parse_duration_days(text, language)

    def parse_age(self, text: str, language: Language) -> int | None:
        return parse_age(text, language)

    def is_yes(self, text: str, language: Language) -> bool:
        return is_yes(text, language)

    def is_no(self, text: str, language: Language) -> bool:
        return is_no(text, language)
