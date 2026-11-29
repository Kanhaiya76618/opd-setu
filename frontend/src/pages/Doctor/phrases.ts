import type { Language } from "../../lib/api";

export interface Phrase {
  en: string;
  ta: string;
  hi: string;
}

/** Template phrases the doctor can tap when free-form translation has no key. */
export const PHRASES: Phrase[] = [
  { en: "Take this tablet twice a day.", ta: "இந்த மாத்திரையை ஒரு நாளைக்கு இரண்டு முறை சாப்பிடுங்கள்.", hi: "यह गोली दिन में दो बार लीजिए।" },
  { en: "Take this tablet after food.", ta: "இந்த மாத்திரையை சாப்பிட்ட பிறகு எடுத்துக்கொள்ளுங்கள்.", hi: "यह गोली खाने के बाद लीजिए।" },
  { en: "Come back in one week.", ta: "ஒரு வாரம் கழித்து மீண்டும் வாருங்கள்.", hi: "एक हफ़्ते बाद फिर आइए।" },
  { en: "Get a blood test.", ta: "இரத்தப் பரிசோதனை செய்து கொள்ளுங்கள்.", hi: "खून की जाँच करवाइए।" },
  { en: "Please take an X-ray.", ta: "எக்ஸ்-ரே எடுத்துக்கொள்ளுங்கள்.", hi: "कृपया एक्स-रे करवाइए।" },
  { en: "Drink plenty of water and rest.", ta: "நிறைய தண்ணீர் குடித்து ஓய்வெடுங்கள்.", hi: "खूब पानी पीजिए और आराम कीजिए।" },
  { en: "Where does it hurt?", ta: "எங்கே வலிக்கிறது?", hi: "कहाँ दर्द हो रहा है?" },
  { en: "Are you allergic to any medicine?", ta: "ஏதாவது மருந்து உங்களுக்கு ஒத்துக்கொள்ளாதா?", hi: "क्या आपको किसी दवा से एलर्जी है?" },
  { en: "Please open your mouth.", ta: "தயவுசெய்து வாயைத் திறங்கள்.", hi: "कृपया मुँह खोलिए।" },
  { en: "Take a deep breath.", ta: "ஆழமாக மூச்சு விடுங்கள்.", hi: "गहरी साँस लीजिए।" },
  { en: "Do not worry, this is not serious.", ta: "கவலைப்பட வேண்டாம், இது தீவிரமானது அல்ல.", hi: "चिंता मत कीजिए, यह गंभीर नहीं है।" },
  { en: "Come back immediately if it gets worse.", ta: "மோசமானால் உடனே வாருங்கள்.", hi: "हालत बिगड़े तो तुरंत आइए।" },
];

export function phraseIn(p: Phrase, lang: Language): string {
  return p[lang];
}
