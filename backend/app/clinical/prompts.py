"""Spoken/display templates in ta, hi and en (ARCHITECTURE sections 1, 2 and 4).
STUB: templates to be filled by the prompts agent. No LLM is needed for any of these.

Keys are stable ids used by the engine and agents, e.g. "consent", "ask_name",
"ask_complaint", "readback", "token_issued", "emergency", "teachback_question",
followup ids from `followups.py`, medicine-instruction fragments.
Use `str.format` placeholders ({name}, {token}, {room}, ...).
"""

from __future__ import annotations

from ..models import Language

SAFETY_COPY_EN = (
    "OPD Setu does not diagnose. It helps you reach the right doctor and understand their advice."
)

# Native-speaker review is required before patient deployment; Tamil is intentionally simple spoken style.
PROMPTS: dict[str, dict[Language, str]] = {
    "consent": {"en": "We will record your answers to help the doctor. OPD Setu does not diagnose or prescribe. May we continue?", "ta": "டாக்டருக்கு உதவ உங்கள் பதில்களை பதிவு செய்வோம். OPD Setu நோயை கண்டுபிடிக்கவோ மருந்து சொல்லவோ செய்யாது. தொடரலாமா?", "hi": "डॉक्टर की मदद के लिए आपके जवाब रिकॉर्ड होंगे। OPD Setu जांच या दवा नहीं बताता। आगे बढ़ें?"},
    "ask_name": {"en": "What is your name and age?", "ta": "உங்கள் பெயர், வயசு என்ன?", "hi": "आपका नाम और उम्र क्या है?"},
    "ask_complaint": {"en": "{name}, what problem brings you today?", "ta": "{name}, உங்களுக்கு என்ன பிரச்சனை?", "hi": "{name}, आपको क्या तकलीफ है?"},
    "duration": {"en": "Since when have you had this problem?", "ta": "இந்த பிரச்சனை எத்தனை நாளா இருக்கு?", "hi": "यह तकलीफ कब से है?"},
    "severity": {"en": "How bad is it, from 1 to 5?", "ta": "வலி அல்லது தொந்தரவு 1 முதல் 5 வரை எவ்வளவு?", "hi": "तकलीफ 1 से 5 में कितनी है?"},
    "medicines": {"en": "What medicines are you taking now? Say none if no medicines.", "ta": "இப்போ என்ன மாத்திரை சாப்பிடறீங்க? இல்லையென்றால் இல்லை சொல்லுங்கள்.", "hi": "आप अभी कौन सी दवा लेते हैं? नहीं लेते तो नहीं कहें।"},
    "allergies": {"en": "Do you have any medicine or food allergy?", "ta": "மருந்து அல்லது சாப்பாட்டால் ஒவ்வாமை இருக்கா?", "hi": "क्या किसी दवा या खाने से एलर्जी है?"},
    "dental_swelling": {"en": "Is your gum or face swollen?", "ta": "ஈறு அல்லது முகம் வீங்கியிருக்கா?", "hi": "मसूड़ा या चेहरा सूजा है?"},
    "skin_spreading": {"en": "Is the rash spreading?", "ta": "தடிப்பு பரவுதா?", "hi": "दाने फैल रहे हैं?"},
    "ent_discharge": {"en": "Is anything coming out of the ear?", "ta": "காதில் இருந்து ஏதாவது வருதா?", "hi": "कान से कुछ निकल रहा है?"},
    "eye_injury": {"en": "Did anything injure or splash into the eye?", "ta": "கண்ணில் அடிபட்டதா அல்லது ஏதாவது தெறித்ததா?", "hi": "आंख में चोट लगी या कुछ पड़ा?"},
    "ortho_injury": {"en": "Did this start after an injury or fall?", "ta": "அடி அல்லது விழுந்த பிறகு வந்ததா?", "hi": "चोट या गिरने के बाद हुआ?"},
    "obg_bleeding": {"en": "Do you have bleeding now?", "ta": "இப்போ ரத்தப்போக்கு இருக்கா?", "hi": "अभी खून आ रहा है?"},
    "child_drinking": {"en": "Is the child drinking or feeding normally?", "ta": "குழந்தை வழக்கம்போல குடிக்கிறதா?", "hi": "बच्चा सामान्य रूप से पी या खा रहा है?"},
    "ambiguous_ghabrahat": {"en": "With this feeling, do you have chest pain, breathlessness, sweating, or fainting?", "ta": "", "hi": "घबराहट के साथ सीने में दर्द, सांस फूलना, पसीना या बेहोशी हुई?"},
    "ambiguous_mayakkam": {"en": "Did you fall down or stop responding, or is it only dizziness?", "ta": "மயக்கத்தில் விழுந்தீங்களா அல்லது பதில் சொல்ல முடியலையா? இல்ல சுத்தலா?", "hi": ""},
    "readback": {"en": "I heard: {summary}. Is that correct?", "ta": "நான் கேட்டது: {summary}. சரியா?", "hi": "मैंने सुना: {summary}. सही है?"},
    "readback_what": {"en": "What should I correct?", "ta": "எதை திருத்தணும்?", "hi": "क्या ठीक करना है?"},
    "corrected": {"en": "OK, I have corrected it.", "ta": "சரி, திருத்திட்டேன்.", "hi": "ठीक है, मैंने सुधार दिया।"},
    "sorry": {"en": "Sorry, I did not understand.", "ta": "மன்னிக்கவும், புரியலை.", "hi": "माफ़ कीजिए, समझ नहीं आया।"},
    "token_issued": {"en": "Token {token}. {department}, {room}.", "ta": "டோக்கன் {token}. {department}, {room}.", "hi": "टोकन {token}. {department}, {room}."},
    "emergency": {"en": "This may need urgent help. Go to Counter 1 now.", "ta": "இது உடனடி உதவி தேவைப்படலாம். இப்போ கவுண்டர் 1-க்கு போங்க.", "hi": "तुरंत मदद की जरूरत हो सकती है। अभी काउंटर 1 जाएँ।"},
    "consent_declined": {"en": "Okay. Nothing was saved.", "ta": "சரி. எதுவும் சேமிக்கவில்லை.", "hi": "ठीक है। कुछ भी सहेजा नहीं गया।"},
    "stopped": {"en": "Stopped. Your answers were deleted.", "ta": "நிறுத்திட்டோம். உங்கள் பதில்கள் நீக்கப்பட்டன.", "hi": "रोक दिया। आपके जवाब हटा दिए गए।"},
    "waiting": {"en": "Please wait for your token to be called.", "ta": "டோக்கன் அழைக்கும் வரை காத்திருங்கள்.", "hi": "टोकन बुलाए जाने तक इंतजार करें।"},
    "token_called": {"en": "Token {token}, please go to {department}, {room}.", "ta": "டோக்கன் {token}, {department}, {room} செல்லுங்கள்.", "hi": "टोकन {token}, {department}, {room} जाएँ।"},
    "announce_token": {"en": "Token {token_spoken}, {department}, Room {room_no}.", "ta": "டோக்கன் {token_spoken}, {department}, அறை {room_no}.", "hi": "टोकन {token_spoken}, {department}, कमरा {room_no}।"},
    "teachback_question": {"en": "Please tell me when you will take the medicine.", "ta": "மாத்திரையை எப்போது சாப்பிடுவீங்க என்று சொல்லுங்க.", "hi": "बताइए दवा कब लेंगे।"},
    "teachback_passed": {"en": "Thank you. The doctor will confirm the instructions.", "ta": "நன்றி. டாக்டர் மருந்து சொல்லுவதை உறுதி செய்வார்.", "hi": "धन्यवाद। डॉक्टर निर्देश की पुष्टि करेंगे।"},
    "teachback_doctor": {"en": "Please ask the doctor to explain this again.", "ta": "டாக்டரிடம் மீண்டும் விளக்கச் சொல்லுங்கள்.", "hi": "डॉक्टर से फिर समझाने को कहें।"},
    "done": {"en": "Thank you.", "ta": "நன்றி.", "hi": "धन्यवाद।"},
    "in_consult": {"en": "You are with the doctor now.", "ta": "இப்போது டாக்டருடன் இருக்கிறீர்கள்.", "hi": "अब आप डॉक्टर के साथ हैं।"},
}


def render(template_id: str, lang: Language, **values: object) -> str:
    """Fill a template in `lang`; missing ids deliberately surface to the engine."""
    return PROMPTS[template_id][lang].format(**values)
