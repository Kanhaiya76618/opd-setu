// Kiosk UI strings in Tamil, Hindi and English. Spoken prompts for the intake flow come from
// the backend (Session.prompt); these are only the fixed screen labels and the civic questions.

import type { DepartmentId, Language } from "../../lib/api";
import type { ListenErrorCode } from "../../lib/speech";

export type L3 = Record<Language, string>;

export const tr = (s: L3, lang: Language): string => s[lang];

export const S = {
  chooseLanguage: {
    ta: "உங்கள் மொழியைத் தேர்ந்தெடுக்கவும்",
    hi: "अपनी भाषा चुनें",
    en: "Choose your language",
  },
  orSay: {
    ta: "அல்லது சொல்லுங்கள்: தமிழ், हिन्दी, English",
    hi: "या बोलिए: தமிழ், हिन्दी, English",
    en: "Or say: தமிழ், हिन्दी, English",
  },
  welcome: { ta: "வணக்கம்", hi: "नमस्ते", en: "Welcome" },
  startHint: {
    ta: "மொழியைத் தொட்டால் தொடங்கும்",
    hi: "भाषा छूते ही शुरू होगा",
    en: "Tap a language to begin",
  },
  yes: { ta: "ஆம்", hi: "हाँ", en: "Yes" },
  no: { ta: "இல்லை", hi: "नहीं", en: "No" },
  correct: { ta: "சரி", hi: "सही है", en: "Correct" },
  change: { ta: "இல்லை, மாற்று", hi: "नहीं, बदलें", en: "Change" },
  holdToTalk: {
    ta: "பேச அழுத்திப் பிடியுங்கள்",
    hi: "बोलने के लिए दबाकर रखें",
    en: "Hold to talk",
  },
  listening: { ta: "கேட்கிறேன்…", hi: "सुन रहा हूँ…", en: "Listening…" },
  releaseToSend: { ta: "முடிந்ததும் விடுங்கள்", hi: "पूरा होने पर छोड़ें", en: "Release when done" },
  understanding: { ta: "புரிந்துகொள்கிறேன்…", hi: "समझ रहा हूँ…", en: "Understanding…" },
  speaking: { ta: "பேசுகிறேன்…", hi: "बोल रहा हूँ…", en: "Speaking…" },
  typeInstead: { ta: "தட்டச்சு செய்யுங்கள்", hi: "टाइप करें", en: "Type instead" },
  typePlaceholder: { ta: "இங்கே எழுதுங்கள்", hi: "यहाँ लिखें", en: "Type here" },
  send: { ta: "அனுப்பு", hi: "भेजें", en: "Send" },
  hearAgain: { ta: "மீண்டும் கேளுங்கள்", hi: "फिर से सुनें", en: "Hear again" },
  back: { ta: "பின்செல்", hi: "वापस", en: "Back" },
  done: { ta: "முடிந்தது", hi: "हो गया", en: "Done" },
  newPatient: { ta: "புதிய நோயாளி", hi: "नया मरीज़", en: "New patient" },
  startOver: { ta: "மீண்டும் தொடங்கு", hi: "फिर से शुरू करें", en: "Start over" },
  youSaid: { ta: "நீங்கள் சொன்னது", hi: "आपने कहा", en: "You said" },
  pleaseWait: { ta: "ஒரு நிமிடம்…", hi: "एक क्षण…", en: "One moment…" },
  muteAlarm: { ta: "ஒலியை நிறுத்து", hi: "आवाज़ बंद करें", en: "Silence alarm" },

  // read-back card
  readbackTitle: { ta: "நான் புரிந்துகொண்டது", hi: "मैंने जो समझा", en: "What we understood" },
  readbackAsk: { ta: "இது சரியா?", hi: "क्या यह सही है?", en: "Is this correct?" },
  name: { ta: "பெயர்", hi: "नाम", en: "Name" },
  age: { ta: "வயது", hi: "उम्र", en: "Age" },
  problem: { ta: "பிரச்சினை", hi: "समस्या", en: "Problem" },
  duration: { ta: "எத்தனை நாள்", hi: "कितने दिन से", en: "Since" },
  severity: { ta: "எவ்வளவு கடுமை", hi: "कितनी तकलीफ़", en: "How bad" },
  medicines: { ta: "மருந்துகள்", hi: "दवाइयाँ", en: "Medicines" },
  allergies: { ta: "ஒவ்வாமை", hi: "एलर्जी", en: "Allergies" },
  days: { ta: "நாள்", hi: "दिन", en: "days" },
  none: { ta: "இல்லை", hi: "कोई नहीं", en: "None" },

  // emergency
  emergencyHead: {
    ta: "இப்போதே 1-ஆம் கவுண்டருக்குச் செல்லுங்கள்",
    hi: "अभी काउंटर 1 पर जाइए",
    en: "Go to Counter 1 now",
  },
  emergencySub: {
    ta: "ஊழியர்களுக்குத் தெரிவிக்கப்பட்டுள்ளது. வரிசையில் நிற்க வேண்டாம்.",
    hi: "स्टाफ़ को सूचित कर दिया गया है। कतार में न लगें।",
    en: "Staff have been told. Do not wait in the queue.",
  },

  emergencyStay: {
    ta: "இருக்கும் இடத்திலேயே இருங்கள். அவசர ஊழியர்கள் இப்போதே உங்களிடம் வருகிறார்கள்.",
    hi: "जहाँ हैं वहीं रहिए। आपातकालीन स्टाफ़ अभी आपके पास आ रहा है।",
    en: "Stay where you are. Emergency staff are coming to you now.",
  },
  emergencyAssigning: {
    ta: "அவசர ஊழியர்களுக்குத் தெரிவிக்கப்பட்டுள்ளது. இங்கேயே இருங்கள்; உங்கள் கவுண்டர் எண் இங்கே தோன்றும்.",
    hi: "आपातकालीन स्टाफ़ को सूचित कर दिया गया है। यहीं रहिए; आपका काउंटर नंबर यहाँ दिखेगा।",
    en: "Emergency staff have been told. Please stay here; your counter number will appear on this screen.",
  },
  emergencyLive: { ta: "நேரடியாகப் புதுப்பிக்கப்படுகிறது", hi: "लाइव अपडेट हो रहा है", en: "Updating live" },
  emergencyRef: { ta: "அவசர எண்", hi: "आपातकालीन संदर्भ", en: "Emergency reference" },
  emergencyShow: {
    ta: "இப்போதே 1-ஆம் கவுண்டருக்குச் சென்று இந்த எண்ணைக் காட்டுங்கள்",
    hi: "अभी काउंटर 1 पर जाइए और यह नंबर दिखाइए",
    en: "Go to Counter 1 now — show this number",
  },
  emergencyNoRepeat: {
    ta: "உங்கள் விவரங்கள் ஏற்கனவே ஊழியர்களிடம் உள்ளன. மீண்டும் எதுவும் சொல்ல வேண்டாம்.",
    hi: "आपकी जानकारी पहले से स्टाफ़ के पास है। कुछ दोबारा बताने की ज़रूरत नहीं।",
    en: "Your details are already with the staff. You do not need to repeat anything.",
  },
  youToldUs: { ta: "நீங்கள் சொன்னது", hi: "आपने बताया", en: "What you told us" },
  myVisits: { ta: "என் வருகைகள்", hi: "मेरी विज़िट", en: "My visits" },

  // login
  loginMobile: { ta: "உங்கள் கைபேசி எண்", hi: "आपका मोबाइल नंबर", en: "Your mobile number" },
  loginName: { ta: "உங்கள் பெயர்", hi: "आपका नाम", en: "Your name" },
  loginContinue: { ta: "தொடரவும்", hi: "आगे बढ़ें", en: "Continue" },
  loginSpeak: { ta: "பெயரைச் சொல்லுங்கள்", hi: "नाम बोलिए", en: "Say your name" },
  welcomeBack: { ta: "மீண்டும் வருக", hi: "फिर से स्वागत है", en: "Welcome back" },
  logout: { ta: "வெளியேறு", hi: "लॉग आउट", en: "Logout" },

  // token
  yourToken: { ta: "உங்கள் எண்", hi: "आपका नंबर", en: "Your token" },
  room: { ta: "அறை", hi: "कमरा", en: "Room" },
  sitAndWait: {
    ta: "அமருங்கள். உங்கள் எண் அழைக்கப்படும்.",
    hi: "कृपया बैठिए। आपका नंबर बुलाया जाएगा।",
    en: "Please sit. We will call your number.",
  },
  yourTurn: { ta: "இப்போது உங்கள் முறை", hi: "अब आपकी बारी है", en: "It is your turn" },
  needsReview: {
    ta: "பொது மருத்துவர் முதலில் பார்ப்பார்.",
    hi: "सामान्य डॉक्टर पहले देखेंगे।",
    en: "A general doctor will check and guide you.",
  },
  inConsult: {
    ta: "மருத்துவர் உங்களைப் பார்க்கிறார்",
    hi: "डॉक्टर आपको देख रहे हैं",
    en: "The doctor is seeing you",
  },
  thankYou: {
    ta: "நன்றி! நலமுடன் இருங்கள்.",
    hi: "धन्यवाद! स्वस्थ रहिए।",
    en: "Thank you. Stay well.",
  },

  // civic
  whileWait: { ta: "காத்திருக்கும் போது", hi: "प्रतीक्षा करते समय", en: "While you wait" },
  schemeCard: {
    ta: "திட்டத் தகுதியைப் பாருங்கள்",
    hi: "योजना की पात्रता जाँचें",
    en: "Check scheme eligibility",
  },
  schemeSub: { ta: "ஆயுஷ்மான் / முதல்வர் காப்பீடு", hi: "आयुष्मान / राज्य बीमा", en: "Ayushman / state insurance" },
  feedbackCard: {
    ta: "கருத்து / புகார் சொல்லுங்கள்",
    hi: "सुझाव / शिकायत बताएँ",
    en: "Give feedback / complaint",
  },
  feedbackSub: { ta: "உங்கள் குரலில் பதிவு", hi: "अपनी आवाज़ में दर्ज करें", en: "Record it in your voice" },
  schemeNote: {
    ta: "இந்தத் திட்டங்கள் மருத்துவமனையில் அனுமதிக்கப்படும் சிகிச்சைக்கு மட்டும். புறநோயாளி (OPD) வருகைக்கு அல்ல.",
    hi: "ये योजनाएँ अस्पताल में भर्ती के इलाज को कवर करती हैं, OPD की सामान्य जाँच को नहीं।",
    en: "These schemes cover hospital admission, not OPD visits.",
  },
  likelyYes: { ta: "தகுதி இருக்க வாய்ப்பு உள்ளது", hi: "पात्र होने की संभावना है", en: "You are likely eligible" },
  likelyNo: { ta: "தகுதி இல்லாமல் இருக்கலாம்", hi: "शायद पात्र नहीं", en: "You may not be eligible" },
  likelyMaybe: { ta: "உறுதியாகச் சொல்ல முடியவில்லை", hi: "पक्का नहीं कह सकते", en: "We cannot be sure" },
  askDesk: {
    ta: "உதவி மேசையில் ஆவணங்களுடன் கேளுங்கள்.",
    hi: "दस्तावेज़ों के साथ हेल्प डेस्क पर पूछें।",
    en: "Please confirm at the help desk with your documents.",
  },
  reference: { ta: "குறிப்பு எண்", hi: "संदर्भ संख्या", en: "Reference number" },
  print: { ta: "அச்சிடு", hi: "प्रिंट करें", en: "Print" },
  completeness: { ta: "தகவல் முழுமை", hi: "जानकारी पूरी", en: "Details complete" },
  stillNeeded: { ta: "இன்னும் தேவை", hi: "अभी चाहिए", en: "Still needed" },
  filed: { ta: "புகார் பதிவானது", hi: "शिकायत दर्ज हुई", en: "Complaint recorded" },
  answerNext: { ta: "அடுத்த கேள்வி", hi: "अगला सवाल", en: "Next question" },
  skip: { ta: "தவிர்", hi: "छोड़ें", en: "Skip" },
  finish: { ta: "முடிக்கவும்", hi: "पूरा करें", en: "Finish" },
  feedbackAsk: {
    ta: "உங்கள் கருத்து அல்லது புகாரைச் சொல்லுங்கள். என்ன நடந்தது, எங்கே, எப்போது என்று சொல்லுங்கள்.",
    hi: "अपनी शिकायत या सुझाव बताइए। क्या हुआ, कहाँ और कब हुआ, यह बताइए।",
    en: "Tell us your feedback or complaint: what happened, where and when.",
  },
  feedbackMissing: {
    ta: "இன்னும் சில தகவல்கள் தேவை, அப்போதுதான் புகாரை மூட முடியாது என்ற நிலை வராது.",
    hi: "कुछ और जानकारी चाहिए ताकि शिकायत अधूरी न रहे।",
    en: "A few more details so the complaint cannot be closed for missing information.",
  },
  feedbackDone: {
    ta: "உங்கள் புகார் பதிவாகிவிட்டது. குறிப்பு எண்ணைப் பாருங்கள்.",
    hi: "आपकी शिकायत दर्ज हो गई है। संदर्भ संख्या देखें।",
    en: "Your complaint is recorded. Please note the reference number.",
  },

  // teach-back
  adviceTitle: { ta: "மருத்துவரின் அறிவுரை", hi: "डॉक्टर की सलाह", en: "Doctor's advice" },
  listenAgain: { ta: "மீண்டும் கேளுங்கள்", hi: "फिर से सुनें", en: "Listen again" },
  listenSlow: { ta: "மெதுவாகக் கேளுங்கள்", hi: "धीरे सुनें", en: "Listen slowly" },
  morning: { ta: "காலை", hi: "सुबह", en: "Morning" },
  noon: { ta: "மதியம்", hi: "दोपहर", en: "Noon" },
  night: { ta: "இரவு", hi: "रात", en: "Night" },
  before: { ta: "சாப்பாட்டுக்கு முன்", hi: "खाने से पहले", en: "Before food" },
  after: { ta: "சாப்பாட்டுக்குப் பின்", hi: "खाने के बाद", en: "After food" },
  anyFood: { ta: "எப்போதும்", hi: "कभी भी", en: "Any time" },
  tbPass: { ta: "சரியாகச் சொன்னீர்கள்!", hi: "आपने सही बताया!", en: "Well done, that is right!" },
  tbRetry: {
    ta: "மீண்டும் மெதுவாகச் சொல்கிறேன்.",
    hi: "मैं फिर से धीरे बताता हूँ।",
    en: "Let me explain again, slowly.",
  },
  tbFlag: {
    ta: "மருத்துவரிடம் தெரிவிக்கப்பட்டுள்ளது. அவர் உதவுவார்.",
    hi: "डॉक्टर को बता दिया गया है। वे मदद करेंगे।",
    en: "The doctor has been told and will help you.",
  },

  // samples
  samplePlaying: { ta: "மாதிரி நோயாளி", hi: "नमूना मरीज़", en: "Demo patient" },
  sampleSays: { ta: "நோயாளி சொல்கிறார்", hi: "मरीज़ कह रहे हैं", en: "Patient says" },
  stopDemo: { ta: "மாதிரியை நிறுத்து", hi: "डेमो रोकें", en: "Stop demo" },
} satisfies Record<string, L3>;

/** "Room 4" -> "அறை 4" etc. */
export function roomLabel(room: string, lang: Language): string {
  const n = room.match(/\d+/)?.[0];
  return n ? `${S.room[lang]} ${n}` : room;
}

export const DEPT_NATIVE: Record<DepartmentId, L3> = {
  general: { ta: "பொது மருத்துவம்", hi: "सामान्य चिकित्सा", en: "General Medicine" },
  paeds: { ta: "குழந்தை மருத்துவம்", hi: "बाल रोग", en: "Paediatrics" },
  ent: { ta: "காது மூக்கு தொண்டை", hi: "कान नाक गला", en: "ENT" },
  dental: { ta: "பல் மருத்துவம்", hi: "दंत चिकित्सा", en: "Dental" },
  eye: { ta: "கண் மருத்துவம்", hi: "नेत्र रोग", en: "Eye" },
  derm: { ta: "தோல் மருத்துவம்", hi: "त्वचा रोग", en: "Skin" },
  ortho: { ta: "எலும்பு மூட்டு மருத்துவம்", hi: "हड्डी रोग", en: "Bones & Joints" },
  obg: { ta: "மகளிர் மருத்துவம்", hi: "स्त्री रोग", en: "Women's Health" },
};

/** Friendly microphone / speech problems, in the patient's language plus English. */
export const LISTEN_ERRORS: Record<ListenErrorCode, L3> = {
  no_speech: {
    ta: "உங்கள் குரல் கேட்கவில்லை. பட்டனை அழுத்திப் பிடித்துப் பேசுங்கள், அல்லது தட்டச்சு செய்யுங்கள்.",
    hi: "आवाज़ सुनाई नहीं दी। बटन दबाकर रखें और बोलें, या टाइप करें।",
    en: "I did not hear you. Hold the button and speak, or type your answer.",
  },
  denied: {
    ta: "மைக்ரோஃபோன் அனுமதி இல்லை. தட்டச்சு செய்யுங்கள், அல்லது மாதிரி நோயாளியை முயலுங்கள்.",
    hi: "माइक्रोफ़ोन की अनुमति नहीं है। टाइप करें, या नमूना मरीज़ आज़माएँ।",
    en: "Microphone is blocked. Type your answer, or try the demo patient.",
  },
  no_mic: {
    ta: "மைக்ரோஃபோன் கிடைக்கவில்லை. தட்டச்சு செய்யுங்கள்.",
    hi: "माइक्रोफ़ोन नहीं मिला। कृपया टाइप करें।",
    en: "No microphone found. Please type your answer.",
  },
  unsupported: {
    ta: "இந்த உலாவியில் குரல் பதிவு இல்லை. Chrome பயன்படுத்துங்கள், அல்லது தட்டச்சு செய்யுங்கள்.",
    hi: "इस ब्राउज़र में आवाज़ पहचान नहीं है। Chrome इस्तेमाल करें, या टाइप करें।",
    en: "This browser cannot hear speech. Use Chrome, type, or try the demo patient.",
  },
  network: {
    ta: "குரல் சேவைக்கு இணையம் தேவை. தட்டச்சு செய்யுங்கள்.",
    hi: "आवाज़ पहचान के लिए इंटरनेट चाहिए। कृपया टाइप करें।",
    en: "Speech recognition needs internet. Please type your answer.",
  },
  failed: {
    ta: "ஏதோ தவறு நடந்தது. மீண்டும் முயலுங்கள் அல்லது தட்டச்சு செய்யுங்கள்.",
    hi: "कुछ गड़बड़ हुई। फिर से कोशिश करें या टाइप करें।",
    en: "Something went wrong. Try again or type your answer.",
  },
};

export const SERVER_DOWN: L3 = {
  ta: "சேவையகத்துடன் இணைக்க முடியவில்லை. சிறிது நேரம் கழித்து முயலுங்கள்.",
  hi: "सर्वर से संपर्क नहीं हो पाया। थोड़ी देर बाद कोशिश करें।",
  en: "Cannot reach the server. Please try again in a moment.",
};

// ---------------------------------------------------------------------------- civic

export interface CivicQuestion {
  key: string;
  type: "yes_no" | "number";
  text: L3;
}

/** Eligibility questions (answers go to POST /api/civic/eligibility as `answers`). */
export const ELIGIBILITY_QUESTIONS: CivicQuestion[] = [
  {
    key: "age",
    type: "number",
    text: { ta: "உங்கள் வயது என்ன?", hi: "आपकी उम्र कितनी है?", en: "How old are you?" },
  },
  {
    key: "lives_in_tamil_nadu",
    type: "yes_no",
    text: {
      ta: "நீங்கள் தமிழ்நாட்டில் வசிக்கிறீர்களா?",
      hi: "क्या आप तमिलनाडु में रहते हैं?",
      en: "Do you live in Tamil Nadu?",
    },
  },
  {
    key: "has_ration_card",
    type: "yes_no",
    text: {
      ta: "உங்களிடம் குடும்ப அட்டை (ரேஷன் கார்டு) இருக்கிறதா?",
      hi: "क्या आपके पास राशन कार्ड है?",
      en: "Do you have a ration card?",
    },
  },
  {
    key: "income_below_1_2_lakh",
    type: "yes_no",
    text: {
      ta: "உங்கள் குடும்ப ஆண்டு வருமானம் 1.2 லட்சம் ரூபாய்க்குக் குறைவா?",
      hi: "क्या आपके परिवार की सालाना आमदनी 1.2 लाख रुपये से कम है?",
      en: "Is your family income below 1.2 lakh rupees a year?",
    },
  },
];

const YES_WORDS = /^(ஆம்|ஆமா|ஆமாம்|சரி|ஆம|yes|yeah|yep|y|ha|haan|han|haa|हाँ|हां|हा|जी|जी हाँ|ji|sari|aama|ama|ok|okay)\b/i;
const NO_WORDS = /^(இல்லை|இல்ல|இல்லன்னு|வேண்டாம்|no|nope|n|nahi|nahin|नहीं|नही|ना|illa|illai|இல்)\b/i;

export function parseYesNo(text: string): boolean | null {
  const t = text.trim().toLowerCase();
  if (YES_WORDS.test(t)) return true;
  if (NO_WORDS.test(t)) return false;
  if (/(இல்லை|नहीं|\bno\b|illa)/i.test(t)) return false;
  if (/(ஆம்|சரி|हाँ|हां|\byes\b|\bsari\b)/i.test(t)) return true;
  return null;
}

const EN_NUM: Record<string, number> = {
  zero: 0, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10,
  twenty: 20, thirty: 30, forty: 40, fifty: 50, sixty: 60, seventy: 70, eighty: 80, ninety: 90,
};

/** Digits in Latin / Tamil / Devanagari, or simple English tens+ones words. */
export function parseNumber(text: string): number | null {
  const digits = text
    .replace(/[௦-௯]/g, (c) => String(c.charCodeAt(0) - 0x0be6))
    .replace(/[०-९]/g, (c) => String(c.charCodeAt(0) - 0x0966));
  const m = digits.match(/\d+/);
  if (m) return parseInt(m[0], 10);
  let total = 0;
  let found = false;
  for (const w of text.toLowerCase().split(/[\s-]+/)) {
    if (w in EN_NUM) {
      total += EN_NUM[w];
      found = true;
    }
  }
  return found ? total : null;
}

/** Follow-up question for a missing grievance field (spoken as a follow-up). */
export function grievanceFieldQuestion(field: string, lang: Language): string {
  const f = field.toLowerCase();
  const pick = (l: L3) => l[lang];
  if (/(when|date|time|day)/.test(f))
    return pick({ ta: "இது எப்போது நடந்தது? தேதி அல்லது நாளைச் சொல்லுங்கள்.", hi: "यह कब हुआ? तारीख़ या दिन बताइए।", en: "When did this happen? Tell us the date or day." });
  if (/(where|place|location|ward|counter|department|dept|room)/.test(f))
    return pick({ ta: "இது எங்கே நடந்தது? எந்தப் பிரிவு அல்லது அறை?", hi: "यह कहाँ हुआ? कौन सा विभाग या कमरा?", en: "Where did this happen? Which department or room?" });
  if (/(who|staff|person|doctor|official)/.test(f))
    return pick({ ta: "யார் சம்பந்தப்பட்டவர்? பெயர் அல்லது பணியைச் சொல்லுங்கள்.", hi: "कौन शामिल था? नाम या पद बताइए।", en: "Who was involved? Tell us a name or role." });
  if (/(contact|phone|mobile)/.test(f))
    return pick({ ta: "உங்களைத் தொடர்புகொள்ள ஒரு எண்ணைச் சொல்லுங்கள்.", hi: "संपर्क के लिए एक नंबर बताइए।", en: "Tell us a number where we can reach you." });
  if (/name/.test(f))
    return pick({ ta: "உங்கள் பெயரைச் சொல்லுங்கள்.", hi: "अपना नाम बताइए।", en: "Please tell us your name." });
  return pick({
    ta: "இதைப் பற்றி இன்னும் கொஞ்சம் சொல்லுங்கள்: " + field.replace(/_/g, " "),
    hi: "इस बारे में थोड़ा और बताइए: " + field.replace(/_/g, " "),
    en: "Please tell us a bit more about: " + field.replace(/_/g, " "),
  });
}

/** Language detection from a spoken word on the start screen. */
export function detectLanguage(text: string): Language | null {
  const t = text.toLowerCase();
  if (/(tamil|thamizh|tamizh|தமிழ்|தமிழ|तमिल)/.test(t)) return "ta";
  if (/(hindi|हिन्दी|हिंदी|ஹிந்தி)/.test(t)) return "hi";
  if (/(english|angrezi|ஆங்கிலம்|इंग्लिश|अंग्रेज)/.test(t)) return "en";
  return null;
}

/** Localised names for the grievance checklist fields (backend keys are English). */
export const GRIEVANCE_FIELD_LABELS: Record<string, L3> = {
  hospital: { ta: "மருத்துவமனை", hi: "अस्पताल", en: "Hospital" },
  department: { ta: "பிரிவு", hi: "विभाग", en: "Department" },
  when: { ta: "எப்போது", hi: "कब", en: "When" },
  what_happened: { ta: "என்ன நடந்தது", hi: "क्या हुआ", en: "What happened" },
  what_you_want: { ta: "நீங்கள் விரும்புவது", hi: "आप क्या चाहते हैं", en: "What you want" },
  name: { ta: "பெயர்", hi: "नाम", en: "Name" },
  contact: { ta: "தொடர்பு எண்", hi: "संपर्क नंबर", en: "Contact number" },
};

export function grievanceFieldLabel(field: string, lang: Language): string {
  const l = GRIEVANCE_FIELD_LABELS[field];
  return l ? l[lang] : field.replace(/_/g, " ");
}

export const STAGE_LABELS = {
  speak: { ta: "பேசுங்கள்", hi: "बोलिए", en: "Speak" },
  check: { ta: "சரிபார்", hi: "जाँचें", en: "Check" },
  token: { ta: "டோக்கன்", hi: "टोकन", en: "Token" },
} as const;

/** "Go to Counter n" in the patient's language (headline) and the full trilingual set. */
export const counterHead = (n: number): Record<Language, string> => ({
  ta: `இப்போதே ${n}-ஆம் கவுண்டருக்குச் செல்லுங்கள்`,
  hi: `अभी काउंटर ${n} पर जाइए`,
  en: `Go to Counter ${n}`,
});
