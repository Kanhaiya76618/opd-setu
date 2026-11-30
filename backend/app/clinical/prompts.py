"""Spoken/display templates in ta, hi and en (ARCHITECTURE sections 1, 2 and 4).

NATIVE-SPEAKER REVIEW REQUIRED: every Tamil and Hindi string below is a draft written in
simple spoken style ("ponga", "sollunga", "bataiye") and must be checked by a native speaker
before any patient use. No LLM is needed for any of these.

`render(key, lang, **values)` fills a `str.format` template and raises `KeyError` for an
unknown key (the engine then uses its own fallback text). Keys used by the engine:
consent, ask_name, ask_complaint{name}, readback{summary}, readback_what, corrected, sorry,
token_issued{token,department,room,room_no}, emergency{counter,ref}, emergency_waitlist{ref},
consent_declined, stopped, waiting,
token_called, announce_token{token_spoken,department,room_no}, teachback_question,
teachback_passed, teachback_doctor, done, in_consult. Follow-up ids from `followups.py` and
the civic / teach-back fragments are also here.
"""

from __future__ import annotations

from ..models import Language

SAFETY_COPY_EN = (
    "OPD Setu does not diagnose or prescribe. Research prototype, not a medical device. "
    "In an emergency go to Casualty or call 108/112."
)

PROMPTS: dict[str, dict[Language, str]] = {
    # ---------------------------------------------------------------- consent / name / complaint
    "consent": {
        "en": "Hello. I will record your answers so the doctor can hear your own words. I do not diagnose or prescribe. Say yes to continue, or stop at any time.",
        "ta": "வணக்கம். டாக்டர் கேட்க உங்க பதில்களை பதிவு செய்வேன். நான் நோய் கண்டுபிடிக்கவோ மருந்து எழுதவோ மாட்டேன். சரி என்றால் சரி சொல்லுங்க. எப்போ வேணும்னாலும் நிறுத்தலாம்.",
        "hi": "नमस्ते। डॉक्टर आपकी बात सुन सकें, इसलिए आपके जवाब रिकॉर्ड होंगे। मैं बीमारी नहीं बताता और दवा नहीं लिखता। आगे बढ़ने के लिए हाँ कहिए, कभी भी रोक सकते हैं।",
    },
    "ask_name": {"en": "What is your name and age?", "ta": "உங்க பேர் என்ன? வயசு என்ன?", "hi": "आपका नाम और उम्र क्या है?"},
    "ask_complaint": {"en": "{name}, please tell me your problem in your own words.", "ta": "{name}, உங்களுக்கு என்ன பிரச்சனை? உங்க வார்த்தையிலேயே சொல்லுங்க.", "hi": "{name}, अपनी तकलीफ़ अपने शब्दों में बताइए।"},
    # ---------------------------------------------------------------- core follow-ups
    "duration": {"en": "Since how many days have you had this?", "ta": "இது எத்தனை நாளா இருக்கு?", "hi": "यह कितने दिन से है?"},
    "severity": {"en": "How bad is it, from 1 to 5? 1 is a little, 5 is very bad.", "ta": "1 முதல் 5 வரை எவ்வளவு கஷ்டம்? 1 கொஞ்சம், 5 ரொம்ப அதிகம்.", "hi": "1 से 5 में कितनी तकलीफ़ है? 1 थोड़ी, 5 बहुत ज़्यादा।"},
    "medicines": {"en": "What medicines are you taking now, including home remedies? Say none if nothing.", "ta": "இப்போ என்ன மாத்திரை, மருந்து சாப்பிடறீங்க? நாட்டு மருந்தும் சொல்லுங்க. இல்லைன்னா இல்லை சொல்லுங்க.", "hi": "अभी कौन सी दवा ले रहे हैं, घरेलू दवा भी? कुछ नहीं तो नहीं कहिए।"},
    "allergies": {"en": "Are you allergic to any medicine or food? Say none if not.", "ta": "ஏதாவது மருந்து அல்லது சாப்பாடு ஒத்துக்காதா? அலர்ஜி இருக்கா? இல்லைன்னா இல்லை சொல்லுங்க.", "hi": "क्या किसी दवा या खाने से एलर्जी है? नहीं है तो नहीं कहिए।"},
    # ---------------------------------------------------------------- clarifying (ambiguous words)
    "ambiguous_ghabrahat": {"en": "With this uneasy feeling, do you have chest pain, breathlessness, sweating or fainting? Yes or no?", "ta": "இந்த பதட்டத்தோட நெஞ்சு வலி, மூச்சு வாங்குதல், வியர்வை, மயக்கம் ஏதாவது இருக்கா? ஆமா அல்லது இல்லை?", "hi": "घबराहट के साथ छाती में दर्द, सांस फूलना, पसीना या बेहोशी है? हाँ या नहीं?"},
    "ambiguous_mayakkam": {"en": "Did you fall down or stop responding, even for a moment? Or is it only giddiness? Say yes if you fell or blacked out.", "ta": "மயக்கத்துல கீழே விழுந்தீங்களா, இல்ல நினைவு போச்சா? இல்ல தலை சுத்தல் மட்டும்தானா? விழுந்திருந்தா ஆமா சொல்லுங்க.", "hi": "चक्कर में क्या आप गिर गए या होश चला गया था? या सिर्फ़ चक्कर है? गिरे या बेहोश हुए तो हाँ कहिए।"},
    # ---------------------------------------------------------------- specialty follow-ups
    "gm_chronic": {"en": "Do you have sugar, BP, heart trouble, asthma, fits, TB or kidney trouble?", "ta": "சுகர், பிபி, இதய நோய், ஆஸ்துமா, வலிப்பு, டிபி, கிட்னி பிரச்சனை ஏதாவது இருக்கா?", "hi": "क्या शुगर, बीपी, दिल की बीमारी, दमा, दौरे, टीबी या किडनी की तकलीफ़ है?"},
    "gm_fever_chills": {"en": "Does the fever come with shivering?", "ta": "காய்ச்சலோட குளிர், நடுக்கம் வருதா?", "hi": "बुखार के साथ कंपकंपी आती है?"},
    "gm_cough_blood": {"en": "Is there blood when you cough? Say yes if so, no if not.", "ta": "இருமும்போது ரத்தம் வருதா? அப்படின்னா 'ஆமா', இல்லைன்னா 'இல்லை' சொல்லுங்க.", "hi": "खांसी में खून आता है? ऐसा है तो 'हाँ', नहीं तो 'नहीं' कहिए।"},
    "gm_weight_loss": {"en": "Have you lost weight without trying?", "ta": "காரணம் இல்லாம எடை குறைஞ்சிருக்கா?", "hi": "बिना वजह वजन कम हुआ है?"},
    "dental_swelling": {"en": "Is your gum or face swollen?", "ta": "ஈறு அல்லது முகம் வீங்கியிருக்கா?", "hi": "मसूड़ा या चेहरा सूजा है?"},
    "dental_hot_cold": {"en": "Does it hurt with hot or cold food?", "ta": "சூடா, ஜில்லுன்னு சாப்பிட்டா வலிக்குதா?", "hi": "गरम या ठंडा खाने से दर्द होता है?"},
    "dental_airway": {"en": "Is it hard to open your mouth, swallow or breathe? Say yes if so, no if not.", "ta": "வாய் திறக்க, விழுங்க, அல்லது மூச்சு விட கஷ்டமா இருக்கா? அப்படின்னா 'ஆமா', இல்லைன்னா 'இல்லை' சொல்லுங்க.", "hi": "मुंह खोलने, निगलने या सांस लेने में दिक्कत है? ऐसा है तो 'हाँ', नहीं तो 'नहीं' कहिए।"},
    "skin_spreading": {"en": "Is the rash or itching spreading?", "ta": "தடிப்பு அல்லது அரிப்பு பரவுதா?", "hi": "दाने या खुजली फैल रही है?"},
    "derm_new_medicine": {"en": "Did it start after a new medicine, soap or cream?", "ta": "புது மாத்திரை, சோப்பு, கிரீம் போட்ட பிறகு வந்ததா?", "hi": "क्या नई दवा, साबुन या क्रीम के बाद शुरू हुआ?"},
    "derm_mucosal_sores": {"en": "Are there blisters, or sores in the mouth or eyes? Say yes if so, no if not.", "ta": "கொப்புளம், அல்லது வாய், கண்ணுல புண் இருக்கா? அப்படின்னா 'ஆமா', இல்லைன்னா 'இல்லை' சொல்லுங்க.", "hi": "छाले हैं, या मुंह या आंख में घाव हैं? ऐसा है तो 'हाँ', नहीं तो 'नहीं' कहिए।"},
    "ent_discharge": {"en": "Is anything coming out of the ear?", "ta": "காதுல இருந்து சீழ், தண்ணி ஏதாவது வருதா?", "hi": "कान से कुछ निकल रहा है?"},
    "ent_hearing_sudden": {"en": "Did your hearing go down suddenly?", "ta": "திடீர்னு காது கேட்காம போச்சா?", "hi": "क्या अचानक सुनाई कम हो गया?"},
    "ent_danger": {"en": "Is there trouble breathing or swallowing, or a nose bleed that does not stop? Say yes if so, no if not.", "ta": "மூச்சு விட, விழுங்க கஷ்டமா? அல்லது மூக்குல ரத்தம் நிக்காம வருதா? அப்படின்னா 'ஆமா', இல்லைன்னா 'இல்லை' சொல்லுங்க.", "hi": "सांस लेने या निगलने में दिक्कत है, या नाक से खून रुक नहीं रहा? ऐसा है तो 'हाँ', नहीं तो 'नहीं' कहिए।"},
    "eye_injury": {"en": "Did anything hit the eye, or did a chemical splash into it? Say yes if so, no if not.", "ta": "கண்ணுல அடிபட்டதா, இல்ல ஏதாவது ரசாயனம் தெறிச்சதா? அப்படின்னா 'ஆமா', இல்லைன்னா 'இல்லை' சொல்லுங்க.", "hi": "आंख में चोट लगी या कोई केमिकल गया? ऐसा है तो 'हाँ', नहीं तो 'नहीं' कहिए।"},
    "eye_sudden_vision_loss": {"en": "Did your vision go down suddenly? Say yes if so, no if not.", "ta": "திடீர்னு பார்வை குறைஞ்சதா? அப்படின்னா 'ஆமா', இல்லைன்னா 'இல்லை' சொல்லுங்க.", "hi": "क्या अचानक दिखना कम हो गया? ऐसा है तो 'हाँ', नहीं तो 'नहीं' कहिए।"},
    "eye_one_or_both": {"en": "Is it one eye or both eyes?", "ta": "ஒரு கண்ணா, ரெண்டு கண்ணுமா?", "hi": "एक आंख में है या दोनों में?"},
    "ortho_injury": {"en": "Did this start after a fall or an injury?", "ta": "விழுந்த பிறகு அல்லது அடிபட்ட பிறகு வந்ததா?", "hi": "क्या यह गिरने या चोट के बाद हुआ?"},
    "ortho_back_bladder": {"en": "With the back pain, any trouble passing urine or stools, or weak legs? Say yes if so, no if not.", "ta": "முதுகு வலியோட சிறுநீர், மலம் போக கஷ்டமா, இல்ல கால் பலம் இல்லையா? அப்படின்னா 'ஆமா', இல்லைன்னா 'இல்லை' சொல்லுங்க.", "hi": "कमर दर्द के साथ पेशाब या शौच में दिक्कत, या पैरों में कमजोरी है? ऐसा है तो 'हाँ', नहीं तो 'नहीं' कहिए।"},
    "ortho_weight_bearing": {"en": "Can you put weight on it and walk?", "ta": "அந்த காலை ஊன்றி நடக்க முடியுதா?", "hi": "क्या उस पर वजन डालकर चल पाते हैं?"},
    "obg_pregnant": {"en": "Are you pregnant now?", "ta": "இப்போ கர்ப்பமா இருக்கீங்களா?", "hi": "क्या आप अभी गर्भवती हैं?"},
    "obg_bleeding": {"en": "Do you have bleeding now? Say yes if so, no if not.", "ta": "இப்போ ரத்தப்போக்கு இருக்கா? அப்படின்னா 'ஆமா', இல்லைன்னா 'இல்லை' சொல்லுங்க.", "hi": "क्या अभी खून आ रहा है? ऐसा है तो 'हाँ', नहीं तो 'नहीं' कहिए।"},
    "obg_baby_moving_less": {"en": "Is the baby moving less than usual? Say yes if so, no if not.", "ta": "குழந்தை வழக்கத்தை விட குறைவா அசையுதா? அப்படின்னா 'ஆமா', இல்லைன்னா 'இல்லை' சொல்லுங்க.", "hi": "क्या बच्चा पहले से कम हिल रहा है? ऐसा है तो 'हाँ', नहीं तो 'नहीं' कहिए।"},
    "child_cannot_drink": {"en": "Is the child unable to drink or breastfeed? Say yes if the child cannot drink, no if the child drinks normally.", "ta": "குழந்தையால பால் அல்லது தண்ணி குடிக்கவே முடியலையா? குடிக்க முடியலைன்னா 'ஆமா' சொல்லுங்க, நல்லா குடிச்சா 'இல்லை' சொல்லுங்க.", "hi": "क्या बच्चा पानी या माँ का दूध पीने में असमर्थ है? बच्चा पी नहीं पा रहा तो 'हाँ' कहिए, ठीक से पी रहा है तो 'नहीं' कहिए।"},
    "child_vomits_all": {"en": "Does the child vomit everything you give? Say yes if so, no if not.", "ta": "எது கொடுத்தாலும் குழந்தை எல்லாத்தையும் வாந்தி எடுக்குதா? அப்படின்னா 'ஆமா', இல்லைன்னா 'இல்லை' சொல்லுங்க.", "hi": "क्या बच्चा जो भी दो, सब उल्टी कर देता है? ऐसा है तो 'हाँ', नहीं तो 'नहीं' कहिए।"},
    "child_fits": {"en": "Has the child had fits in this illness? Say yes if so, no if not.", "ta": "இந்த உடம்பு சரியில்லாத நேரத்துல குழந்தைக்கு வலிப்பு வந்ததா? வந்திருந்தா 'ஆமா', இல்லைன்னா 'இல்லை' சொல்லுங்க.", "hi": "क्या इस बीमारी में बच्चे को दौरा पड़ा? पड़ा है तो 'हाँ', नहीं तो 'नहीं' कहिए।"},
    "child_very_sleepy": {"en": "Is the child very sleepy or hard to wake? Say yes if so, no if not.", "ta": "குழந்தை ரொம்ப சோர்ந்து, எழுப்ப முடியாம இருக்கா? அப்படின்னா 'ஆமா', இல்லைன்னா 'இல்லை' சொல்லுங்க.", "hi": "क्या बच्चा बहुत सुस्त है या जगाने पर भी नहीं जागता? ऐसा है तो 'हाँ', नहीं तो 'नहीं' कहिए।"},
    # ---------------------------------------------------------------- read-back
    "readback": {"en": "I heard: {summary}. Is that right?", "ta": "நான் கேட்டது: {summary}. சரியா?", "hi": "मैंने सुना: {summary}. क्या यह सही है?"},
    "readback_what": {"en": "What should I correct? Please say it again.", "ta": "எதை மாத்தணும்? திரும்ப சொல்லுங்க.", "hi": "क्या ठीक करना है? फिर से बताइए।"},
    "corrected": {"en": "OK, I have corrected it.", "ta": "சரி, மாத்திட்டேன்.", "hi": "ठीक है, मैंने सुधार दिया।"},
    "danger_reask": {"en": "Please answer only yes or no.", "ta": "'ஆமா' அல்லது 'இல்லை' மட்டும் சொல்லுங்க.", "hi": "कृपया सिर्फ़ 'हाँ' या 'नहीं' कहिए।"},
    "sorry": {"en": "Sorry, I did not catch that.", "ta": "மன்னிக்கணும், சரியா கேட்கலை.", "hi": "माफ़ कीजिए, ठीक से समझ नहीं आया।"},
    # ---------------------------------------------------------------- token / emergency / waiting
    "token_issued": {"en": "Your token is {token}. Please go to {department}, Room {room_no}.", "ta": "உங்க டோக்கன் {token}. {department}, அறை {room_no}-க்கு போங்க.", "hi": "आपका टोकन {token} है। {department}, कमरा {room_no} में जाइए।"},
    "emergency": {"en": "Go to Counter {counter} now. Show this number {ref}. Your details are already with the staff; you do not need to repeat anything.", "ta": "இப்பவே கவுண்டர் {counter}-க்கு போங்க. இந்த எண்ணைக் காட்டுங்க: {ref}. உங்க விவரங்கள் ஏற்கனவே ஊழியர்களிடம் இருக்கு; எதையும் திரும்ப சொல்ல வேண்டாம்.", "hi": "अभी काउंटर {counter} पर जाइए। यह नंबर दिखाइए: {ref}। आपकी जानकारी पहले से स्टाफ़ के पास है; आपको कुछ भी दोबारा बताने की ज़रूरत नहीं है।"},
    "emergency_waitlist": {"en": "Stay where you are. Emergency staff are coming to you now. Your number is {ref}.", "ta": "இருக்கிற இடத்திலேயே இருங்க. அவசர சிகிச்சை ஊழியர்கள் இப்போ உங்ககிட்ட வர்றாங்க. உங்க எண் {ref}.", "hi": "जहाँ हैं वहीं रहिए। इमरजेंसी स्टाफ़ अभी आपके पास आ रहा है। आपका नंबर {ref} है।"},
    "emergency_suicide": {"en": "You are not alone. Staff are coming now. You can also call Tele-MANAS 14416, free, any time.", "ta": "நீங்க தனியா இல்லை. ஊழியர்கள் இப்போ வர்றாங்க. டெலி-மனஸ் 14416-க்கு இலவசமா எப்போ வேணும்னாலும் கூப்பிடலாம்.", "hi": "आप अकेले नहीं हैं। स्टाफ़ अभी आ रहा है। आप टेली-मानस 14416 पर मुफ़्त, कभी भी कॉल कर सकते हैं।"},
    "consent_declined": {"en": "Okay. Nothing was saved. Please go to the registration counter.", "ta": "சரி. எதுவும் சேமிக்கலை. பதிவு கவுண்டருக்கு போங்க.", "hi": "ठीक है। कुछ भी सहेजा नहीं गया। पंजीकरण काउंटर पर जाइए।"},
    "stopped": {"en": "Stopped. Your answers were deleted.", "ta": "நிறுத்திட்டோம். உங்க பதில்கள் அழிக்கப்பட்டது.", "hi": "रोक दिया। आपके जवाब मिटा दिए गए।"},
    "waiting": {"en": "Please wait. Your token will be called on the screen and by voice.", "ta": "கொஞ்சம் காத்திருங்க. உங்க டோக்கனை திரையிலும் குரலிலும் கூப்பிடுவாங்க.", "hi": "कृपया इंतज़ार कीजिए। आपका टोकन स्क्रीन पर और आवाज़ से बुलाया जाएगा।"},
    "token_called": {"en": "Token {token}, please go to {department}, Room {room_no}.", "ta": "டோக்கன் {token}, {department}, அறை {room_no}-க்கு வாங்க.", "hi": "टोकन {token}, {department}, कमरा {room_no} में आइए।"},
    "announce_token": {"en": "Token {token_spoken}, {department}, Room {room_no}.", "ta": "டோக்கன் {token_spoken}, {department}, அறை எண் {room_no}.", "hi": "टोकन {token_spoken}, {department}, कमरा नंबर {room_no}।"},
    "civic_offer": {"en": "While you wait, I can check health scheme eligibility, explain ABHA, or take a complaint. Would you like that?", "ta": "காத்திருக்கும்போது, காப்பீட்டு திட்டம், ABHA பற்றி சொல்லலாம், இல்ல புகார் எழுதலாம். வேணுமா?", "hi": "इंतज़ार के दौरान मैं योजना की पात्रता देख सकता हूँ, ABHA समझा सकता हूँ, या शिकायत लिख सकता हूँ। चाहिए?"},
    # ---------------------------------------------------------------- consult / teach-back
    "in_consult": {"en": "You are with the doctor now.", "ta": "இப்போ டாக்டர் கிட்ட இருக்கீங்க.", "hi": "अब आप डॉक्टर के पास हैं।"},
    "teachback_question": {"en": "To check I explained it well: when will you take this medicine, and before or after food?", "ta": "நான் சரியா சொன்னேனான்னு பார்க்க: இந்த மாத்திரையை எப்போ சாப்பிடுவீங்க? சாப்பாட்டுக்கு முன்னாடியா, அப்புறமா?", "hi": "मैंने ठीक समझाया या नहीं, यह देखने के लिए: यह दवा कब लेंगे, खाने से पहले या बाद?"},
    "teachback_retry": {"en": "Let me say it again slowly. {instructions} Now please tell me again.", "ta": "மெதுவா திரும்ப சொல்றேன். {instructions} இப்போ நீங்க திரும்ப சொல்லுங்க.", "hi": "मैं धीरे से फिर बताता हूँ। {instructions} अब आप फिर से बताइए।"},
    "teachback_passed": {"en": "Correct. Thank you. Take it exactly like this.", "ta": "சரியா சொன்னீங்க. நன்றி. இப்படியே சாப்பிடுங்க.", "hi": "बिल्कुल सही। धन्यवाद। ठीक ऐसे ही लीजिए।"},
    "teachback_doctor": {"en": "I will ask the doctor or pharmacist to explain this to you once more.", "ta": "டாக்டர் அல்லது மருந்தாளர் இன்னொரு முறை விளக்குவாங்க.", "hi": "डॉक्टर या फार्मासिस्ट आपको एक बार फिर समझाएँगे।"},
    "done": {"en": "Thank you. Take care.", "ta": "நன்றி. உடம்பை பார்த்துக்கோங்க.", "hi": "धन्यवाद। अपना ध्यान रखिए।"},
}

# Medicine-instruction fragments for teach-back templates (research §6.10: fixed templates,
# not free machine translation).
INSTRUCTION_WORDS: dict[Language, dict[str, str]] = {
    "en": {"morning": "morning", "noon": "afternoon", "night": "night", "and": " and ", "before": "before food",
           "after": "after food", "any": "", "days": "for {n} days", "tablet": "tablet", "as_directed": "as the doctor said"},
    "ta": {"morning": "காலை", "noon": "மதியம்", "night": "இரவு", "and": ", ", "before": "சாப்பாட்டுக்கு முன்னாடி",
           "after": "சாப்பாட்டுக்கு அப்புறம்", "any": "", "days": "{n} நாள்", "tablet": "மாத்திரை", "as_directed": "டாக்டர் சொன்னபடி"},
    "hi": {"morning": "सुबह", "noon": "दोपहर", "night": "रात", "and": ", ", "before": "खाने से पहले",
           "after": "खाने के बाद", "any": "", "days": "{n} दिन", "tablet": "गोली", "as_directed": "डॉक्टर के बताए अनुसार"},
}


def render(template_id: str, lang: Language, **values: object) -> str:
    """Fill a template in `lang`. Unknown ids raise KeyError (the engine falls back)."""
    text = PROMPTS[template_id][lang]
    try:
        return text.format(**values)
    except (KeyError, IndexError):
        raise KeyError(template_id) from None
