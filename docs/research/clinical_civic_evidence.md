# OPD Setu: clinical and civic evidence base (Round 2 build)

Researched 28 Nov 2026. Every claim carries a source URL. Sections 1 and 6 hold the rules engineers encode; sections 2–5 hold the evidence (2), OPD workflow (3), civic services (4) and safety/privacy (5) behind them.

**Labels**
- **[SBVU]**: Tamil/Hindi lay wording from Sri Balaji Vidyapeeth (Puducherry), *Multi Lingual Medical Vocabulary*, a doctor–patient phrasebook in English, Tamil (with Roman transliteration) and Hindi: https://sbvu.ac.in/wp-content/uploads/2021/01/MultiLingual-Medical-Vocabulary.pdf. The PDF prints Tamil in a legacy font, so the Tamil script here is my rendering of their transliteration. The Hindi is theirs.
- **[draft]**: lay phrasing I wrote. No source found. A native speaker and a clinician must check it before use, demos included.
- **[secondary]**: taken from a summary, news report or search snippet because the primary page could not be fetched. Check it before quoting in the deck.

---

## 0. TL;DR for engineers

1. **Hard-code the emergency bypass; never let an LLM decide it.** Adult rules follow the **AIIMS Triage Protocol (ATP)**. In 13,754 adults, its "Red" criteria were 96.2% sensitive for 24-hour death (red 10.31% vs yellow 0.35% mortality) ([Singh et al., JETS 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9639733/)). For children use WHO ETAT and IMCI danger signs; for pregnancy use the ICMR danger signals (section 1a).
2. **Keyword rules run first and own escalation.** The LLM may add a red flag but never remove one. Consumer LLM triage under-triaged 52% of emergencies in a 2026 *Nature Medicine* test, and when a relative minimised symptoms the advice shifted toward less urgent care (OR 11.7) ([Ramaswamy et al. 2026](https://doi.org/10.1038/s41591-026-04297-7)).
3. **Routing precedence:** red flag → Emergency; pregnancy-related → OBG; child below the paediatric age cut-off → Paediatrics; specialty keywords → that OPD; otherwise General Medicine (section 1b).
4. **Core questions for every patient:** complaint in their own words, duration, severity, medicines, **allergies**, chronic illness, pregnancy status (section 1c). Dropping the allergy question was a clinically consequential interpreter error in [Flores 2003](https://doi.org/10.1542/peds.111.1.6).
5. **Ambiguous lay words trigger clarifying questions, never conclusions.** Clinicians read Hindi *ghabrahat* inconsistently: 86% linked it to the heart and 73.8% to the mind ([Garg & Thakre, JAPI 2025](https://journal-api.s3.ap-south-1.amazonaws.com/issues/articles/japi-73-8-40.pdf)). Tamil *mayakkam* is glossed "giddiness" [SBVU] but is also used for fainting.
6. **A human confirms every translated medication instruction.** In low-resource languages, GPT-4 produced potentially clinically significant errors in 33.3% of Haitian Creole discharge instructions, against 8.3% for professional translators ([Brewster et al., Pediatrics 2024](https://doi.org/10.1542/peds.2023-065573)).
7. **Teach-back is cheap and evidence-based.** Comprehension deficits at ED discharge fell from 49% to 11.9%, and teach-back took 1 min 39 s on average ([Mahajan et al. 2020](https://doi.org/10.1186/s12245-020-00306-9)).
8. **Civic hooks to plug in or mock:** ABHA **Scan & Share** OPD tokens, PM-JAY helpline **14555**, CMCHIS toll-free **1800 425 3993**, **CPGRAMS** (pgportal.gov.in), TN **CM Helpline 1100**, mental health **Tele-MANAS 14416**.
9. **Grievances need complete fields.** DARPG has a closure category "Closed due to insufficient information" ([DARPG OM, 23 Aug 2024](https://pgportal.gov.in/Home/Preview/Q29tcHJlaGVuc2l2ZUd1aWRlbGluZXNGb3JIYW5kbGluZ1RoZVB1YmxpY0dyaWV2YW5jZXMucGRm)). Section 4.4 lists the fields.
10. **Wording:** "Helps you reach the right OPD and explain your problem to the doctor. It does not diagnose or prescribe." Under India's Telemedicine Practice Guidelines 2020, AI/ML platforms cannot counsel patients or prescribe; they may only assist the doctor ([TPG 2020](https://covid19dashboard.mohfw.gov.in/pdf/Telemedicine.pdf); [summary](https://psalegal.com/telemedicine-guidelines-2020-faq/)).

---

## 1. Triage and routing rules (deterministic)

### 1a. Red flags that bypass the OPD queue

**Sources**
- **AIIMS Triage Protocol (ATP):** Red/Yellow/Green, built for high-volume Indian EDs and adopted or modified by AIIMS Bhubaneswar, CMC Vellore, GTB Delhi and Kerala DHS. The full criteria are in [Sahu et al., JETS 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7472824/). It applies to patients aged ≥14 ([Singh 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9639733/)).
- **DGHS/MoHFW Hospital Manual (Apr 2025):** emergencies must have a triage policy with RED, YELLOW, GREEN and BLACK zones, run by trained staff ([manual](https://vmmc-sjh.mohfw.gov.in/sites/default/files/Hospital%20Manual%2C%20April%202025%2C%20DGHS%2C%20MoHFW%20-%2001.04.2025.pdf)) [secondary].
- **WHO ETAT (children):** Emergency → immediate treatment; Priority → rapid assessment; Non-urgent → wait in queue. Emergency signs follow "ABCD" (Airway-Breathing, Circulation, Coma, Convulsion, severe Dehydration); priority signs follow "3TPR-MOB" ([WHO ETAT manual](https://www.afro.who.int/sites/default/files/2017-06/participant_manual_0.pdf)).
- **WHO IMCI general danger signs (2 months–5 years):** not able to drink or breastfeed, vomits everything, convulsions, lethargic or unconscious. Any one means urgent attention and referral ([IMCI chart booklet](https://apo.who.int/publications/i/item/9789241506823); wording per [2019 adaptation](https://sites.pitt.edu/~super1/Pirzado/Chartbooklet%202019%20Pakistan.pdf)).
- **ICMR Standard Treatment Workflow, Antenatal (Dec 2025):** "Danger signals for patient to report to health facility" ([ICMR STW](https://www.icmr.gov.in/icmrobject/uploads/STWs/1771568619_ante-natalmanagementofnormalpregnancy-7.pdf)).
- **ESI:** pain ≥7/10 counts as level 2; an infant aged 1–28 days with temperature >38.0 °C is at least ESI 2 ([archived AHRQ ESI v4](https://git.lsit.ucsb.edu/publicdata/ahrq-gov/raw/commit/58222b51ed2ca5fbc109e641d86b5c7039a3725c/archive.ahrq.gov/research/esi/esifig3-1a.htm); [ESI v5, ENA 2023](https://emscimprovement.center/documents/2177/Emergency_Severity_Index_Handbook.pdf)).

**What voice can detect.** Many ATP Red criteria are vital signs, which voice cannot measure: RR >22 or <10; SpO₂ <90%; pulse <50 or >120 without fever; SBP >220 or <90; DBP >110 or <60; shock index >1 ([Sahu 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7472824/)). Use two tiers:
- **Tier V (voice):** the symptom flags below. Any match ends intake and shows the Emergency card.
- **Tier S (staff):** an optional vitals form for the registration nurse. Crossing any threshold sets the patient to Red.

#### Adult red flags (age ≥14)

| ID | Flag (plain English) | Hindi cues | Tamil cues | Source |
|---|---|---|---|---|
| A1 | Noisy breathing or choking; swollen face, lips or tongue | *saans mein seeti / ghar-ghar* [draft]; *sujan* (सूजन) [draft] | *moochu vidumbodhu sattham* [draft]; *veekkam* (வீக்கம்) [SBVU] | ATP airway: stridor, facial angioedema ([Sahu 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7472824/)) |
| A2 | Severe breathlessness: can't finish a sentence, breathless at rest, or sudden onset within 12 h | *saans lene mein kathinai* (साँस लेने में कठिनाई); *saans phoolna* [SBVU] | *moochu vida kashtam* (மூச்சு விட கஷ்டம்) [SBVU] | ATP: incomplete sentences; acute SOB <12 h |
| A3 | Chest pain within the last 24 h, especially lasting >20 min or with sweating, breathlessness or fainting | *chhati mein dard* (छाती में दर्द) [SBVU]; *seene mein dard* [draft]; sweat *pasina* [SBVU] | *maarbu vali* (மார்பு வலி) [SBVU]; *nenju vali* [draft]; sweat *viyarvai* (வியர்வை) [SBVU] | ATP: acute chest pain <24 h; ICMR NSTEMI STW red flags ([ICMR](https://icmr.gov.in/icmrobject/uploads/STWs/1725951567_cardiology_nstemi.pdf)) [secondary] |
| A4 | Sudden weakness or numbness of face, arm or leg; slurred speech; face drooping (onset <24 h) | *achanak haath-pair mein kamzori/sunn*; *muh tedha*; *bolne mein dikkat* [draft] | *kai kaal thideer-nu sathu illai*; *vaai kOnal*; *pechu kozharudhu* [draft] | ATP: limb weakness <24 h; suspected stroke |
| A5 | Fit now or today; not fully awake or responding | *daura* (दौरा); *behoshi* (बेहोशी) [SBVU] | *valippu* (வலிப்பு); *suya ninaivu illaamal ponadhu* [SBVU] | ATP: active seizures; AVPU less than Alert |
| A6 | Fainted | *behosh ho gaye* [draft from SBVU] | *mayangi vizhundhaar* [draft]. Note: *mayakkam* = giddiness [SBVU], so ask "did they fall and not respond?" | ATP: history of syncope |
| A7 | Active bleeding: vomiting blood, coughing blood, nose/gum/ear bleed not stopping, heavy bleeding | *khoon ki ulti*; *balgam mein khoon aana*; *naak ya kaan se khoon beh raha hai* [SBVU] | *vaanthiyil ratham varudhal*; *irumbinaal ratham varudhal*; *mookil ratham vandhadha*; *rathappokku* (இரத்தப்போக்கு) [SBVU] | ATP: active bleeding |
| A8 | Sudden severe headache | *sir mein dard* [SBVU] + *achanak bahut tez* [draft] | *thalai vali* (தலை வலி) [SBVU] + *thideer-nu romba* [draft] | ATP: sudden severe headache |
| A9 | Sudden severe abdominal pain | *pet mein dard* [SBVU] + *achanak* [draft] | *vayiru vali* (வயிறு வலி) [SBVU] + *thideer-nu* [draft] | ATP: sudden-onset abdominal pain |
| A10 | Pain rated ≥8/10 or "unbearable" | *bardaasht se bahar dard* [draft] | *thaanga mudiyaadha vali* [draft] | ATP VAS >7; ESI ≥7 |
| A11 | Allergic reaction: rash or swelling plus breathing trouble after a food, drug or sting | A1 + A2 | A1 + A2 | ATP: anaphylaxis |
| A12 | Poison or pesticide swallowed; snake bite; scorpion sting | *zeher kha liya*; *saanp ne kaata*; *bichhoo ne kaata* [draft] | *visham kudichittaanga*; *paambu kadichiduchu*; *thel kottiduchu* [draft] | ATP: poisoning, snake bite, scorpion sting |
| A13 | Road accident or fall from height; drowning; hanging; electric shock; major burns | *accident*; *oonchai se gire*; *current laga* [draft] | *vibathu* (விபத்து) [SBVU]; *current adichiduchu* [draft] | ATP dangerous mechanism; ETAT burns |
| A14 | Fever while on chemotherapy (within 14 days), or with leukaemia or aplastic anaemia | *chemo chal rahi hai aur bukhar* [draft] | *chemo eduthurukkaen, kaaichal* [draft] | ATP |
| A15 | Cannot pass urine at all | *peshab bilkul nahi ho raha* [draft] | *onnukku pogavae mudiyala* [draft; *onnukku* from SBVU] | ATP: acute urinary retention |
| A16 | Sudden testicular or groin pain in a young male | *andkosh mein achanak dard* [draft] | needs a draft | ATP |
| A17 | Suicidal thoughts, self-harm, or agitated/violent behaviour | *marne ka mann karta hai*; *khud ko nuksaan* [draft] | *saaganum-nu thonudhu* [draft] | ATP: agitated or violent patient; NIMH ASQ: "yes" to any of 4 questions is positive ([ASQ](https://www.nimh.nih.gov/research/research-conducted-at-nimh/asq-toolkit-materials/asq-tool/asq-screening-tool.shtml)) |
| A18 | Cold, pale, painful limb (within 48 h) | *pair thanda, safed, bahut dard* [draft] | needs a draft | ATP: acute limb ischaemia |

For A17, alert staff now and say **Tele-MANAS 14416 / 1-800-891-4416** aloud (free, 24×7, about 20 languages; [MoHFW doc via PIB](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2024/oct/doc20241013415701.pdf)) [secondary].

#### Pregnancy red flags

The ICMR danger signals are: fever; persistent vomiting; abnormal vaginal discharge; palpitations, easy fatigability or breathlessness at rest or on mild exertion; vaginal bleeding; decreased or absent fetal movements after 28 weeks; leaking of watery fluid per vaginum; severe headache, blurring of vision or convulsion ([ICMR STW Dec 2025](https://www.icmr.gov.in/icmrobject/uploads/STWs/1771568619_ante-natalmanagementofnormalpregnancy-7.pdf)). ATP adds two Red items: third-trimester pregnancy with abdominal pain or vaginal bleeding, and abdominal pain with vaginal bleeding ([Sahu 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7472824/)).

| ID | Flag | Action | Hindi | Tamil |
|---|---|---|---|---|
| P1 | Bleeding from the vagina in pregnancy | Emergency / labour room | *pregnancy mein khoon aana* [draft] | *karppa kaalathil rathappokku* [draft; the term இரத்தப்போக்கு appears on [Tamil Vikaspedia](https://ta.vikaspedia.in/viewcontent/health/women-health/b95bb0bcdbaabcdbaa-b9abc1b95bbeba4bbebb0baebcd/பாதுகாப்பான-தாய்மை?lgn=ta)] |
| P2 | Abdominal pain with bleeding (including a missed period) | Emergency | *pet dard aur khoon* [draft] | *vayiru vali, rathappokku* [draft] |
| P3 | Severe headache, blurred vision, or a fit | Emergency | *tez sir dard, dhundhla dikhna, daura* [draft] | *kadumaiyaana thalai vali, paarvai mangudhal, valippu* [draft] |
| P4 | Watery fluid leaking | Emergency / labour room | *paani jaisa risaav* [draft] | *thanni maadhiri kasivu* [draft] |
| P5 | Baby moving less or not at all (>28 weeks) | Emergency / labour room | *bachcha kam hil raha hai* [draft] | *kuzhandhai asaivu kuraivaa irukku* [draft] |
| P6 | Fever, persistent vomiting, abnormal discharge, breathless or palpitations at rest | Same-day OBG, flagged urgent | *bukhar*, *ulti* [SBVU] | *kaaichal* (காய்ச்சல்), *vaanthi* (வாந்தி) [SBVU] |

#### Child red flags (any one → Emergency)

| ID | Flag (parent's words) | Hindi | Tamil | Source |
|---|---|---|---|---|
| C1 | Not able to drink or breastfeed | *bachcha doodh/paani nahi pee raha* [draft] | *kuzhandhai paal/thanni kudikka maattengudhu* [draft] | IMCI |
| C2 | Vomits everything | *jo bhi do sab ulti kar deta hai* [draft] | *edhu koduthaalum vaanthi edukkudhu* [draft] | IMCI |
| C3 | Fits now or during this illness | *daura pada* [draft; *daura* from SBVU] | *valippu vandhuchu* [draft; SBVU also lists *kakka valippu*] | IMCI; ETAT |
| C4 | Very sleepy, hard to wake, or not responding | *bahut sust, jaag nahi raha* [draft] | *romba sornthu irukku, ezhuppa mudiyala* [draft] | IMCI; ETAT coma |
| C5 | Struggling to breathe, noisy breathing, blue lips or tongue | *saans mein bahut takleef, honth neele* [draft] | *moochu vida romba kashtam, udhadu neelam* [draft] | ETAT airway/breathing, central cyanosis ([ETAT](https://www.afro.who.int/sites/default/files/2017-06/participant_manual_0.pdf)) |
| C6 | Diarrhoea plus two of: very sleepy, sunken eyes, slow skin pinch (>2 s) | *dast* [SBVU] + *aankhen dhansi* [draft] | *baythi* (பேதி) [SBVU] + *kan kuzhi vizhundhirukku* [draft] | ETAT severe dehydration |
| C7 | Cold hands, capillary refill >3 s, weak fast pulse | staff check | staff check | ETAT shock |
| C8 | Baby under 28 days with fever | *nayi paidaish ko bukhar* [draft] | *pirandha kuzhandhaikku kaaichal* [draft] | ESI v4 |

**ETAT priority signs** do not bypass to the ED, but the child goes to the front of the paediatric queue. They are: baby under 2 months; very hot; trauma or other urgent surgical condition; severe pallor; poisoning; severe pain; respiratory distress; restless, continuously irritable or lethargic; urgent referral; visible severe wasting; oedema of both feet; burns ([ETAT](https://www.afro.who.int/sites/default/files/2017-06/participant_manual_0.pdf)). WHO says the list may need local adaptation (same source).

#### Specialty red flags (override routine specialty routing)

| Specialty | Escalate to Emergency or same-day | Source |
|---|---|---|
| Eye | Reduced vision; marked pain with photophobia; copious discharge; contact-lens wearer; recent trauma. Chemical splash: irrigate, same-day referral. Sudden painful vision loss: urgent | [BMJ Open Quality 2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC4964165); [Moorfields](https://moorfields.nhs.uk/private/refer-to-us/for-healthcare-professionals/news-and-articles/red-eyes-and-red-flags-when-to-refer); [Bradford VTS](https://www.bradfordvts.co.uk/wp-content/onlineresources/clinical-knowledge/ophthalmology/Eye%20Emergencies.pdf) [secondary] |
| Ortho (back) | Back pain with bladder or bowel problems, saddle numbness, worsening or bilateral leg weakness (cauda equina): immediate referral. Weight loss or fever with back pain: flag | [NHS Scotland Right Decisions](https://www.rightdecisions.scot.nhs.uk/msk-pathways/spine-pathways/lumbar-spine-pathways/supporting-information-on-relevant-conditions/serious-lumbar-spine-conditions); [GPnotebook (NICE)](https://gpnotebook.com/en-GB/pages/musculoskeletal-medicine/referral-criteria-from-primary-care-acute-low-back-pain) [secondary] |
| Ortho (trauma) | Open long-bone fracture, pelvic fracture, crush, amputation, dangerous mechanism | ATP trauma Red ([Sahu 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7472824/)) |
| ENT | Stridor; active nosebleed | ATP |
| OBG | P1–P5 | ICMR; ATP |
| Psychiatry | A17 | ATP; ASQ |
| Dental | Dental or facial swelling with any of: fever, noisy breathing/stridor, raised or protruding tongue, difficulty swallowing, can't open the mouth (trismus), swelling spreading below the jaw, to the neck or toward the eye → same-day maxillofacial/Emergency. Ludwig's angina (bilateral floor-of-mouth cellulitis) carries 4–10% adult mortality. The UK "FATLIPS" mnemonic: Failed treatment, Airway, Trismus, Location of swelling, Immunosuppression, Pyrexia, Swallowing | [MJA 2003, serious sequelae of maxillofacial infections](https://www.mja.com.au/journal/2003/179/10/serious-sequelae-maxillofacial-infections); [BDJ 2020](https://www.nature.com/articles/s41415-020-2114-5.pdf); [PMC7517749](https://pmc.ncbi.nlm.nih.gov/articles/PMC7517749) [secondary] |
| Dermatology | Blistering or peeling skin, especially with mouth, eye or genital sores, often after a new medicine (possible SJS/TEN, a rare drug-triggered emergency) → Emergency. Rash with breathing trouble or face swelling = A11 | [Update on SJS/TEN, Am J Clin Dermatol 2024](https://pubmed.ncbi.nlm.nih.gov/39278968/) [secondary]; ATP anaphylaxis |

Guidelines disagree on red flags. A review of low-back-pain guidelines found 46 discrete red flags and "a lack of consensus" between them ([Verhagen et al., Eur Spine J 2016](https://rd.springer.com/content/pdf/10.1007/s00586-016-4684-0.pdf)). Keep the list as **versioned config** signed off by a clinician, not prompt text.

### 1b. Complaint → specialty OPD mapping

**Basis.** IPHS 2022 (Vol I, district hospitals) lists these as essential specialists: general medicine, OBG, paediatrics, orthopaedics, anaesthesia, ophthalmology, dentistry, radiology, ENT and psychiatry. Dermatology is "desirable", so not every district hospital has a Derm OPD ([IPHS 2022 Vol I, NHSRC](https://nhsrcindia.org/sites/default/files/Volume%201_SDH-DH_0.pdf)) [secondary summary; Annexure 3 not checked]. No official symptom-to-OPD table exists. The mapping below is a design convention built from standard specialty scopes, plus the override rules above. Show it to a clinician once.

**Precedence (encode exactly):**
```
1. any red flag (A*, P1-P5, C*, specialty overrides)  -> EMERGENCY (stop intake, show card, alert staff)
2. pregnant AND complaint plausibly pregnancy-related -> OBG   (P6 -> OBG urgent)
3. age < PAEDS_CUTOFF (config; brief says 12, ATP adult protocol starts at 14) -> PAEDIATRICS
   (ETAT priority sign -> PAEDIATRICS, front of queue)
4. specialty keyword match (table below), single best match -> that OPD
   if specialty not offered at this hospital (e.g. no Derm) -> GENERAL MEDICINE
5. multiple systems / unclear / low ASR confidence -> GENERAL MEDICINE + "staff check" tag
```

| Route | Typical complaints (English) | Hindi cues | Tamil cues | Must check first (override) |
|---|---|---|---|---|
| **Dental** | toothache, gum swelling, bleeding gums, broken/loose/decayed tooth, mouth ulcer, sensitivity | *daant* (दाँत) [SBVU]; *daant dard*, *masoodon se khoon* [draft] | *pal* (பல்) [SBVU]; *pal vali*, *eeru veekkam* [draft] | facial swelling + difficulty swallowing/breathing/opening mouth → Emergency |
| **Dermatology** (else GM) | rash, itching, pimples, hair loss, white patches, fungal infection, boils, prickly heat | *khujli*, *daane*, *baal jhadna*, *safed daag* [draft]; boil *phoda* (फोड़ा), prickly heat *ghamori* [SBVU] | *arippu*, *thadippu*, *mudi kottudhu* [draft]; boil *katti* (கட்டி), prickly heat *verkuru* (வேர்க்குரு) [SBVU] | blisters + mouth/eye sores; rash + breathlessness (A11) → Emergency |
| **ENT** | ear pain or discharge, hearing loss, ringing, blocked nose, sinus pain, sore throat, hoarse voice, trouble swallowing | *kaan mein dard*, *naak band*, *gale mein kharash* [SBVU] | *kaadhu vali* (காது வலி), *mookadaippu* (மூக்கடைப்பு) [SBVU] | stridor, active nosebleed → Emergency |
| **Ophthalmology** | red eye, eye pain, blurred or reduced vision, watering, itching, foreign body, cataract or glasses | *aankh ka dard* [SBVU]; *aankh laal*, *dhundhla dikhna* [draft] | *kan vali* (கண் வலி) [SBVU]; *kan sivappu*, *paarvai mangal* [draft] | sudden vision loss, chemical splash, trauma, painful red eye with reduced vision → Emergency/same day |
| **Orthopaedics** | joint pain, knee pain, back or neck pain, sprain, swelling after a fall, suspected fracture | *peeth ka dard*, *jodon mein dard* [SBVU]; *haddi toot gayi* [draft] | *muthugu vali* (முதுகு வலி), *moottu vali* (மூட்டு வலி) [SBVU]; *elumbu murivu* [draft] | cauda equina signs; open fracture or dangerous mechanism → Emergency |
| **OBG** | pregnancy (any), missed period, heavy/irregular/painful periods, white discharge, contraception, menopause | *mahina / masik dharm* (मासिक धर्म), *prasav* [SBVU]; *safed paani* [draft] | *theettu* [SBVU]; *maadhavidai* (மாதவிடாய்) [draft]; *prasavam* (பிரசவம்) [SBVU] | P1–P5 → Emergency |
| **Paediatrics** | any complaint in a child under the cut-off; newborn issues; poor feeding; immunisation | — | — | C1–C8 → Emergency; ETAT priority → front of queue |
| **General Medicine** (default) | fever, cough, cold, body ache, weakness, diabetes or BP follow-up, burning urination, loose motions without dehydration, jaundice, mild or chronic stomach pain, giddiness | *bukhar*, *khansi*, *dast*, *pilia*, *kamzori*, *chakkar*, *peshab mein jalan* [SBVU] | *kaaichal*, *irumal* (இருமல்), *baythi*, *manjal kaamaalai* (மஞ்சள் காமாலை), *udambu sorvu*, *mayakkam*, *erichal* [SBVU] | all adult A-flags |
| **Psychiatry** (if available, else GM) | low mood, sleep problems, anxiety, hearing voices, alcohol or drug problems, memory loss | *udaasi*, *neend nahi aati*, *ghabrahat* (ambiguous!) [draft] | *mana azhuththam*, *thookkam varala* [draft] | A17 → Emergency + Tele-MANAS |

**Ambiguity rules.** *ghabrahat* (SBVU glosses it "palpitation"; [JAPI 2025](https://journal-api.s3.ap-south-1.amazonaws.com/issues/articles/japi-73-8-40.pdf) finds mixed cardiac and psychological readings) and *mayakkam* (giddiness vs fainting) **must** trigger the follow-ups "chest pain? breathless? sweating? fell down / not responding?" before routing.

### 1c. Minimal intake questions

**Order:** red-flag screen (yes/no, about 30 s) → core → specialty add-on (at most 4 questions) → read back the summary to the patient → confirm.

**Core questions (every patient)**
1. What is the main problem? (free speech, kept verbatim in the patient's language plus English)
2. Since when? (hours / days / weeks / months)
3. How bad? (0–10, or mild / moderate / severe; ≥8 → A10)
4. Age and sex. If female and roughly 12–50: "Could you be pregnant? When was your last period?"
5. Medicines taken now (including from a pharmacy, home remedies, and AYUSH medicines)
6. **Allergies** to any medicine or food. Always ask; never skip ([Flores 2003](https://doi.org/10.1542/peds.111.1.6))
7. Long-term illnesses: sugar, BP, heart, asthma, fits, TB, kidney
8. Earlier visit for the same problem? Old OPD slip, ABHA or prescription?

**Pain (any site): SOCRATES.** Site, Onset, Character, Radiation, Associations, Time course, Exacerbating/relieving factors, Severity ([Univ. of Dundee teaching page](https://learningspaces.dundee.ac.uk/som-acg/pain/how-to-assess-a-patient-in-pain); [overview](https://en.wikipedia.org/wiki/SOCRATES_(pain_assessment)), not peer-reviewed). OPQRST is an equivalent alternative. For voice, ask only S, O, C and S, then "does anything make it better or worse?"

**Specialty add-ons**
| OPD | Ask (max 4) |
|---|---|
| General Medicine | Fever: how many days, with chills? Cough: with phlegm or blood (*balgam* / *chali* [SBVU])? Any weight loss? Last sugar or BP reading and whether medicines are taken daily |
| Dental | Which side or tooth? Pain with hot or cold? Swelling of face or gum? Any trouble opening the mouth or swallowing? |
| Dermatology | Where, and since when? Itchy? Spreading? Any new medicine, soap or cream before it started? Others at home itching? Sores in mouth or eyes? |
| ENT | Which ear or side? Discharge? Hearing loss sudden or slow? Nose block or bleed? Trouble swallowing or breathing? Voice change, and for how long? |
| Ophthalmology | One eye or both? Vision reduced, and suddenly? Pain, redness, discharge? Any injury or chemical? Contact lenses? |
| Orthopaedics | Was there an injury, and how (fall from height, road accident)? Can you put weight on it? Swelling or deformity? Numbness or weakness? For back pain: any bladder or bowel trouble? |
| OBG | Date of last period. Pregnant, and how many weeks? Bleeding, discharge, pain? Baby's movements (>28 wk)? Previous caesarean? |
| Paediatrics | Age in months (<5 y), weight. Drinking or feeding OK? Vomiting everything? Fits? Very sleepy? Diarrhoea days and urine output? Immunisation card (MCP card)? |
| Psychiatry | Mood, sleep, appetite; ASQ four questions verbatim (NIMH ASQ, link above); alcohol or drugs |

**Doctor summary format (English, ≤120 words).** Header line: `RED FLAGS: none detected / <list>`. Then: CC + duration; HPI (SOCRATES); medicines; allergies (`NKDA` only if the patient explicitly said none; otherwise `NOT ASKED`); chronic illnesses; pregnancy status; patient's own key phrase quoted in the original language. Mark every field `patient-reported, unverified`.

---

## 2. Research evidence and what each finding means for the design

### 2.1 Symptom checkers and LLM triage

| Study | Finding | Design consequence |
|---|---|---|
| Semigran et al., BMJ 2015: 23 symptom checkers, 45 vignettes ([doi](https://doi.org/10.1136/bmj.h3480); [abstract](https://dash.harvard.edu/handle/1/17820908)) | Correct diagnosis listed first in 34%, in the top 20 in 58%. Appropriate triage in 80% of emergent, 55% of non-emergent and 33% of self-care cases. Advice generally risk-averse | Don't show diagnoses. A conservative (over-triage) bias is acceptable; under-triage is not |
| Semigran et al., JAMA IM 2016 ([doi](https://doi.org/10.1001/jamainternmed.2016.6001); [PSNet](https://psnet.ahrq.gov/issue/comparison-physician-and-computer-diagnostic-accuracy)) | Physicians listed the correct diagnosis first in 72.1% of cases vs 34% for symptom checkers (top 3: 84.3% vs 51.2%) | Keep the doctor as the diagnostician; the tool only prepares the history |
| Levine et al., Lancet Digit Health 2024 ([doi](https://doi.org/10.1016/S2589-7500(24)00097-9)) | GPT-3 had the correct diagnosis in its top 3 in 88% of cases vs 54% for lay people. Triage ≈71% vs lay 74% vs physicians 91% [triage figures secondary: [HMS DBMI](https://dbmi.hms.harvard.edu/publication/diagnostic-triage-accuracy-gpt-3-artificial-intelligence-model-observational-study)] | LLMs know diagnoses better than they triage. Don't let them triage |
| Masanneck et al., JMIR 2024: Manchester Triage System, 124 vignettes ([doi](https://doi.org/10.2196/53297)) | GPT-4 ChatGPT κ=0.67 vs untrained doctors κ=0.68. LLMs **over**-triaged; untrained doctors under-triaged. Using the LLM as a second opinion gave no significant gain (κ 0.70) | An LLM second opinion does not fix novices. Rules plus staff review do |
| Williams et al., JAMA Netw Open 2024 ([doi](https://doi.org/10.1001/jamanetworkopen.2024.8895)) | GPT-4 picked the higher-acuity patient in 89% of 10,000 ESI pairs, working from **physician notes** | Works on clinician-written text, not raw patient speech. Don't over-generalise |
| Kaboudi et al. 2024 meta-analysis ([DOAJ](https://doaj.org/article/d7d638e333534912a412d00694b0c963)) [secondary] | Pooled ChatGPT-4 triage accuracy 0.86 with heterogeneity I²=93%; ChatGPT-3.5 0.63 | Results vary widely by study, so validate locally |
| Bean et al., Nature Medicine 2026, randomised, n=1,298 ([doi](https://doi.org/10.1038/s41591-025-04074-y); [Oxford news](https://www.ox.ac.uk/news/2026-02-10-new-study-warns-risks-ai-chatbots-giving-medical-advice)) | LLMs alone: correct condition 94.9%, correct disposition 56.3%. **With real users:** conditions <34.5%, disposition <44.2%, no better than control. Users gave incomplete information; benchmarks and simulated users did not predict this | Use structured questioning, not open chat. Test with real users in the target languages before claiming accuracy |
| Ramaswamy et al., Nature Medicine 2026: ChatGPT Health, 960 responses ([doi](https://doi.org/10.1038/s41591-026-04297-7)) | Under-triaged **52%** of gold-standard emergencies (e.g. DKA, impending respiratory failure), though classic stroke and anaphylaxis were handled correctly. Minimisation by family shifted advice (OR 11.7). Crisis messages appeared inconsistently for suicidal ideation | Deterministic red flags; ignore companion minimisation; a hard-coded suicide pathway |
| ATP validation, Singh et al. 2022, n=13,754 ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC9639733/)) | Red criteria 96.2% sensitive / 56.8% specific for 24-h mortality | A simple Indian rule set achieves high sensitivity, so encode it |

### 2.2 Speech and voice intake in multilingual, low-resource settings

| Study | Finding | Design consequence |
|---|---|---|
| Zhou et al., JAMA Netw Open 2018: 217 dictated notes ([doi](https://doi.org/10.1001/jamanetworkopen.2018.0530)) | Speech-recognition error rate 7.4 per 100 words; 5.7% of those errors clinically significant; 0.3% after human review | Read the transcript back to the patient; the doctor reviews the summary |
| Koenecke et al., FAccT 2024, "Careless Whisper" ([arXiv](https://arxiv.org/abs/2402.08021)) | About 1% of Whisper transcriptions contained hallucinated phrases, and 38% of those were harmful; worse for speakers with long pauses (aphasia) | Don't feed Whisper-style output straight into the summary; check for spans not supported by the audio; slow speakers are at higher risk |
| Kumar et al. 2025, "ASR Under the Stethoscope": real clinical interviews in Kannada, Hindi and Indian English ([arXiv](https://arxiv.org/abs/2512.10967)) | ASR does well on Indian English but fails on code-mixed or vernacular speech; error gaps between patients and clinicians, and by gender | Expect Tamil/Hindi patient speech to be the weakest link; confirm red-flag keywords with yes/no questions |
| Eka Care Parrotlet model card (vendor) ([HF](https://huggingface.co/ekacare/parrotlet-a-2.5-pro)) | Semantic WER on Hindi medical conversations 18.16 (vendor-reported); no Tamil figure | Measure drug-name and number errors, not just WER |
| ASHABot, Microsoft Research ([MSR](https://www.microsoft.com/en-us/research/?p=1085778)); high-risk-pregnancy CHW chatbot used by 8,500+ CHWs ([NeurIPS 2026 listing](https://neurips.cc/virtual/2026/177596)) [secondary] | WhatsApp voice-note input with experts in the loop. Design constraints: show referral advice first, give short answers, handle code-mixed input | Say the referral or route first; short replies; expect code-mixing |
| Low-literacy women, conversational AI vs forms, n=315 ([IJCAI 2026](https://www.ijcai.org/proceedings/2026/0818.pdf)) [secondary] | Conversational AI significantly improved survey completion over paper and web forms | Voice intake suits low-literacy OPD users |

### 2.3 Interpretation errors (what an AI interpreter must avoid)

| Study | Finding | Design consequence |
|---|---|---|
| Flores et al., Pediatrics 2003 ([doi](https://doi.org/10.1542/peds.111.1.6)) | 13 encounters, 396 interpreter errors (31 per encounter). Omission 52%, false fluency 16%, substitution 13%, editorialising 10%, addition 8%. 63% had potential clinical consequences; ad hoc interpreters 77% vs hospital interpreters 53%. Examples: allergy question omitted; amoxicillin "in both ears" | The AI is an ad hoc interpreter. Translate sentence by sentence, never summarise, keep a two-language transcript |
| Flores et al., Ann Emerg Med 2012 ([doi](https://doi.org/10.1016/j.annemergmed.2012.01.025)) | 57 ED encounters, 1,884 errors. Consequential errors: professional 12%, ad hoc 22%, no interpreter 20%; ≥100 h training cut this to 2% | Training matters, so build a medical-phrase test set and evaluate against it |
| Douglass et al., Int J Emerg Med 2021: six Indian EDs ([doi](https://doi.org/10.1186/s12245-021-00380-7)) | Clinicians spoke 3.75 languages on average; 53% reported at least one critical incident in the past year involving poor communication; low health literacy, high volume and hierarchy also cited | Language mismatch is a real safety problem in Indian hospitals (a strong deck point) |
| Narayan, NMJI 2013 ([PDF](https://nmji.in/nmji/archives/Volume-26/Issue-4/SFM-II.pdf)) | Linguistic minorities and migrant labourers use overcrowded public hospitals; no professional interpreter systems | Target users: TN hospitals serving Hindi-speaking migrants, and the reverse |

### 2.4 Teach-back

| Study | Finding | Design consequence |
|---|---|---|
| Schillinger et al., Arch Intern Med 2003 ([PubMed](https://pubmed.ncbi.nlm.nih.gov/12523921/)) | Diabetes patients with low health literacy: physician use of "closing the loop" (teach-back) was independently associated with good glycaemic control (reported OR ≈15, wide CI) [secondary]. Used in only 20% of visits; did not lengthen them ([UCSF](https://www.ucsf.edu/news/2003/01/97177/simple-communication-technique-may-imrpove-health-outcomes-among-diabetes)) | Automate the step doctors skip |
| Talevski et al., PLoS One 2020: 20 studies ([doi](https://doi.org/10.1371/journal.pone.0231350)) | Teach-back effective in 19 of 20 studies (knowledge recall up to readmissions) | Evidence base for the teach-back feature |
| Ha Dinh et al., JBI 2016: 12 studies ([doi](https://doi.org/10.11124/jbisrir-2016-2296)) | Heterogeneous studies, no meta-analysis; one study showed significantly better medication and diet adherence in type 2 diabetes (p<0.001) | Claim "improves understanding", not "proven to improve adherence" |
| Mahajan et al., EM-TeBa 2020, n=483 ([doi](https://doi.org/10.1186/s12245-020-00306-9)) | Comprehension deficit fell from 49% to 11.9%. Return-precaution deficits 41.3% vs 8.1%. Teach-back took 1:39 vs 3:11 for a regular discharge talk | Always include "when to come back" in the teach-back slots |

### 2.5 Machine translation of patient instructions

| Study | Finding | Design consequence |
|---|---|---|
| Patil & Davies, BMJ 2014 ([doi](https://doi.org/10.1136/bmj.g7392)) | 10 phrases × 26 languages: 57.7% correct; African languages about 45% | Accuracy depends on language; low-resource languages fare worst |
| Khoong et al., JAMA IM 2019 ([doi](https://doi.org/10.1001/jamainternmed.2018.7653); [UCSF](https://www.ucsf.edu/news/2019/02/413376/google-translates-doctors-orders-spanish-and-chinese-few-significant-errors)) | Google Translate on ED discharge instructions: accuracy 92% Spanish, 81% Chinese; **2% / 8%** of sentences could cause significant harm; authors advise labelling machine translations | Label MT; keep English alongside; human check |
| Taira et al., JGIM 2021 ([doi](https://doi.org/10.1007/s11606-021-06666-z)) | 400 statements, 7 languages: meaning kept in 82.5% overall; Spanish 94% … Armenian 55%. "Should not be relied on" | Validate Tamil and Hindi separately |
| Brewster et al., Pediatrics 2024 ([doi](https://doi.org/10.1542/peds.2023-065573)) | GPT-4 and Google close to professionals for Spanish and Portuguese; Haitian Creole clinically significant errors 33.3% (GPT) and 23.3% (Google) vs 8.3% (professional) | Tamil is lower-resource than Hindi; use templates for doses |
| Indic medical NLP (preprints) e.g. Hindi medical benchmark showing English→Hindi accuracy drops ([arXiv search result](https://arxiv.org/pdf/2605.13292)) [secondary] | No peer-reviewed study found on LLM translation of **Tamil/Hindi medication instructions** | Treat Tamil/Hindi MT as unvalidated; build a 30-phrase gold set with native-speaker review |

### 2.6 AI summaries and scribes (doctor summary)

| Study | Finding | Design consequence |
|---|---|---|
| Van Veen et al., Nature Medicine 2024 ([doi](https://doi.org/10.1038/s41591-024-02855-5)) | Adapted-LLM clinical summaries were judged equivalent (45%) or superior (36%) to experts' | Summarising is a reasonable LLM task, with review |
| UC Davis ambient-scribe pilot, JMIR Med Inform 2026: 356 notes ([PDF](https://medinform.jmir.org/2026/1/e86474/PDF)) [secondary] | Omissions 18%, hallucinations 11.5%, accidental inclusions 9.3%; 5.3% of notes carried serious risk | Each summary line links to the transcript; mark "patient-reported"; doctor signs off |
| Biro et al., JMIR 2025 ([PDF](https://jmir.org/2025/1/e64993/PDF)) [secondary] | Omissions were the most frequent error type across two scribe products | Slot-completeness check (allergies, medicines) before showing the summary |

### 2.7 Multi-agent orchestration

| Study | Finding | Design consequence |
|---|---|---|
| MDAgents, NeurIPS 2024 ([paper](https://proceedings.neurips.cc/paper_files/paper/2024/hash/90d1fc07f46e31387978b88e7e057a31-Abstract.html)) | Chooses solo vs team LLM collaboration by case complexity; best on 7 of 10 benchmarks | Use multiple agents only where complexity warrants; a simple path for simple cases |
| TriageAgent, EMNLP Findings 2024 ([PDF](https://aclanthology.org/2024.findings-emnlp.329.pdf)) | Multi-agent role-play with confidence-based early stopping plus retrieval over the ESI handbook beat LLM baselines on 3 triage sets | Ground any triage reasoning in retrieved protocol text (ATP/ETAT), not model memory |
| MAI-DxO, Nori et al. 2025 ([arXiv](https://arxiv.org/abs/2506.22405)) | An orchestrated agent "panel" solved 85.5% of 304 NEJM CPC cases vs 20% for physicians (no references allowed); not clinically validated | Impressive on rare-case benchmarks; irrelevant to OPD routing. Don't cite as proof of safety |
| AMIE, Tu et al., Nature 2025 ([doi](https://doi.org/10.1038/s41586-025-08866-7)) | Text consultations with patient-actors across 159 scenarios (including from India); higher diagnostic accuracy than primary-care physicians on specialist-rated axes [axis counts secondary] | History-taking by AI is feasible, but it was text-only and simulated |
| Cemri et al. 2025, MAST taxonomy, 1,642 traces ([arXiv](https://arxiv.org/abs/2503.13657)) | 14 failure modes: system design 44.2%, inter-agent misalignment 32.4%, verification failures 23.5%. Prompt or topology fixes gave at most a 15.6% gain | A deterministic state machine as orchestrator; typed shared state; explicit termination; a dedicated verifier step; no free agent-to-agent chat |

---

## 3. The real OPD workflow in Indian government hospitals

**Flow.** Registration counter (OPD slip / card with UHID) → department OPD queue → doctor → investigation, pharmacy and billing queues. The DGHS Hospital Manual (2025) also governs emergency triage zones ([manual](https://vmmc-sjh.mohfw.gov.in/sites/default/files/Hospital%20Manual%2C%20April%202025%2C%20DGHS%2C%20MoHFW%20-%2001.04.2025.pdf)) [secondary].

**Waiting vs doctor time**
- **Kolkata medical college:** mean wait 98.6 min vs consultation 6.5 min; General Medicine longest at 122 min ([IJCM 2024 via DOAJ](https://doaj.org/article/eddf9f61ef654d8ea8c61cea48214dd9)) [secondary].
- **Pune (Sassoon GH):** wait 59 min vs consultation 6.9 min ([BVMJ 2023](https://mcpune.bharatividyapeeth.edu/media/pdfs/journals/bvmj.in/journal/khot_2023.pdf)) [secondary].
- **Faridabad:** registration 38.2 min, doctor wait 41.3 min, drug dispensing 61 min ([IJCMPH](https://www.ijcmph.com/index.php/ijcmph/article/download/16572/9846/86585)) [secondary].
- **Primary-care consultation length:** Indian studies report 1.5–2.3 minutes, against a global range of 48 s (Bangladesh) to 22.5 min (Sweden) ([Irving et al., BMJ Open 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5695512)).
- **Pitch implication:** a 1-page pre-filled English summary saves the scarcest resource, the 2–7 doctor minutes.

**Volume.** Madras Medical College & Rajiv Gandhi GGH reported average OPD attendance of 23,322 a day in 2023 ([NIRF 2025 submission](https://www.nirfindia.org/nirfpdfcdn/2025/pdf/Medical/IR-D-C-49008.pdf)) [secondary].

**ABDM "Scan & Share" (ABHA-based OPD registration)**
- **How it works:** the facility shows its QR at the registration counter. The patient scans it with the ABHA app or another ABDM PHR app (Aarogya Setu, Paytm, Eka Care, Driefcase, Bajaj Health) and shares their ABHA profile: name, age, gender, ABHA number. They get a **token** and collect the OP slip when it is called. The facility must be on the Health Facility Registry and run an ABDM-compliant HMIS ([ABDM onboarding manual](https://abdm.gov.in/strapicms/uploads/ABDM_Scan_and_Share_Onboarding_Manual_18_01_2023_1_0600fe7747.pdf); [Business Insider explainer](https://www.businessinsider.in/india/news/what-is-scan-and-share-opd-registration-service-how-to-avail-its-benefits/articleshow/96429771.cms)) [secondary].
- **Token rule:** per ABDM PHR test cases, the app displays the token number and blocks a second token for 30 minutes ([ABDM docs mirror](https://kiranma72.github.io/abdm-docs/5-building-a-phr-app/scan-share/index.html)) [secondary].
- **Adoption:** 23.21 crore ABHA-linked tokens as of 18 Jun 2026 ([PIB doc](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/jul/doc202676912801.pdf)) and 25 crore by 7 Aug 2026, about 4 lakh a day. Bihar 7.30 crore, UP 4.09 crore, AP 3.38 crore ([GKToday](https://www.gktoday.in/25-crore-opd-registrations-turn-digital/); [NewsOnAir](https://newsonair.gov.in/national-health-authoritys-scan-share-service-crosses-landmark-milestone-of-25-crore-opd-registrations/)) [secondary]. AIIMS Delhi had generated 14.9 lakh tokens by the 3-crore mark in June 2024 ([NewsOnAir](https://www.newsonair.gov.in/national-health-authority-achieves-milestone-with-over-3-crore-opd-tokens-generated-through-abha-based-scan-and-share-service)) [secondary].
- **ABHA scale:** 93.95 crore ABHA numbers and over 105 crore linked records by 10 Jul 2026 ([GKToday](https://www.gktoday.in/ayushman-bharat-digital-mission-crosses-93-95-crore-health-accounts/)) [secondary].

**ORS / NextGen eHospital.** ORS (ors.gov.in) launched in July 2015 with 63 hospitals at launch ([Digit](https://www.digit.in/news/general/it-ministry-launches-aadhar-based-online-registration-appointment-system-for-government-hospitals-33929.html)). It offers Aadhaar-verified online appointments (choose hospital, department and date; SMS confirmation), lab reports and blood availability ([NIC Appscape, Oct 2025](https://informatics.nic.in/files/websites/october-2025/nextgen-ors.php)) [secondary]. NextGen eHospital is NIC's cloud HMIS on MeghRaj with 12 modules, rolling out state by state (AP workshop May 2026; Chhattisgarh's Bastar division) ([NIC](https://xn--m1bet4hqd2b.xn--11b7cb3a6a.xn--h2brj9c/?p=5829); [Digital Health News](https://www.digitalhealthnews.com/next-gen-e-hospital-system-successful-in-six-hospitals-says-chhattisgarh-health-minister)) [secondary]. No national hospital count found.

**Language tech already in government use.** BHASHINI (ASR, MT and TTS across 22 scheduled languages) powers eSanjeevani and grievance systems ([PIB doc Oct 2025](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/oct/doc20251025675501.pdf)) [secondary]. NHA signed an MoU to integrate BHASHINI into PM-JAY and ABDM apps ([Construction World](https://www.constructionworld.in/policy-updates-and-economic-news/bhashini-nha-sign-mou-to-enable-multilingual-digital-health/84831)) [secondary].

**What the prototype can realistically plug into or mock**
1. A **mock Scan & Share**: kiosk shows a fake facility QR → simulated ABHA profile share (demo data only) → token number → route to the OPD queue.
2. A **mock HMIS queue**: per-department token counters and room numbers; print or display an OPD slip with token, department, room and the English summary ID.
3. An **ORS deep link** for next-visit appointments (link only).
4. A **BHASHINI / Sarvam** adapter as the ASR/TTS provider (see `voice_stack_apis.md`).
5. Do **not** claim live ABDM integration. Say "ABDM-compatible flow, mocked".

---

## 4. Civic connections

### 4.1 Ayushman Bharat PM-JAY
- **Benefit:** ₹5 lakh per family per year for secondary and tertiary hospitalisation, cashless at empanelled hospitals; covers up to 3 days of pre-hospitalisation ([PIB, Sep 2024](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2024/sep/doc2024923400001.pdf)) [secondary]. About 55 crore people in 12.37 crore families, the bottom 40% ([parliamentary reply](https://eparlib.nic.in/bitstream/123456789/2979094/1/AU1927_EFuDgW.pdf)) [secondary].
- **Who is eligible**
  - **Rural:** SECC 2011 deprivation criteria D1–D5 and D7, plus automatically included households (no shelter, destitute or living on alms, manual scavengers, primitive tribal groups, legally released bonded labourers) ([NHA Policy Brief 13](https://nha.gov.in/img/pmjay-files/Policy-Brief-13-Projecting-Updated-Eligibility.pdf)) [secondary].
  - **Urban:** 11 occupational categories (e.g. ragpicker, domestic worker, street vendor).
  - **Others:** former RSBY families ([NHA](https://nha.gov.in/PM-JAY)) [secondary]; about 37 lakh ASHA/AWW/AWH families added in March 2024 ([PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=2116209)) [secondary]; **everyone aged 70+ irrespective of income** (Ayushman Vay Vandana; age per Aadhaar; e-KYC mandatory), effective 29 Oct 2024 ([Rajya Sabha reply, Feb 2025](https://rsdebate.nic.in/bitstream/123456789/758871/1/PQ_267_11022025_U903_p367_p370.pdf)) [secondary].
- **How a citizen checks:** beneficiary.nha.gov.in or the Ayushman app → mobile OTP → choose scheme (PM-JAY) and state → search (Aadhaar / family ID / name) → Aadhaar OTP e-KYC; or call **14555** (24×7) ([NHA call-centre FAQ](https://nha.gov.in/img/resources/PMJAY-Call-Centre-FAQ-Document-UPDATED.docx); [Rajya Sabha reply](https://rsdebate.nic.in/bitstream/123456789/758871/1/PQ_267_11022025_U903_p367_p370.pdf)) [secondary]. Over 36.9 crore Ayushman cards had been created by 24 Mar 2025 ([PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=2116209)) [secondary].
- **Grievances:** CGRMS (https://cgrms.pmjay.gov.in), 14555, email, or a letter to the State Health Agency. Redressal runs at district, state and national tiers ([NHA grievance guideline Dec 2021](https://nha.gov.in/img/resources/OM-Grievance-Redressal-Guideline-Dec-2021.pdf); [PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=2116209)) [secondary].
- **Prototype rule:** never assert eligibility. Ask 3–4 screening facts (age 70+? ration card type? occupation? already has an Ayushman card?) → "you *may* be eligible; check at 14555 / the Ayushman desk / beneficiary.nha.gov.in".

### 4.2 Tamil Nadu CMCHIS
- **Eligibility:** TN residents with annual family income ≤ ₹1.20 lakh (raised from ₹72,000 in Dec 2021, [DT Next](https://www.dtnext.in/news/tamilnadu/tamil-nadu-income-ceiling-for-cm-health-scheme-increased)). Covered members are those named on the family card (spouse, children, parents). Families with a differently abled member are covered without an income ceiling, and so are Sri Lankan Tamil refugees in camps. Members must not be covered by another health insurance scheme.
- **Documents:** VAO or revenue income certificate, family/ration card, and Aadhaar for all members.
- **Enrolment:** at the CMCHIS registration centre in the district collectorate, with biometric verification; you then get a CMCHIS card.
- **Helplines:** **104** and **1800 425 3993** ([DT Next explainer, Sep 2026](https://www.dtnext.in/explainer/how-to-apply-for-tamil-nadu-cms-comprehensive-health-insurance-scheme-eligibility-documents-and-process)).
- **Cover:** ₹5 lakh per family per year, family floater ([Policybazaar summary](https://www.policybazaar.com/health-insurance/govt-scheme/chief-minister-comprehensive-health-insurance-scheme/)) [secondary]. The scheme continued from 11 Jan 2022 to 10 Jan 2027 under G.O.(Ms) No. 530 dated 25 Nov 2021 ([search result](https://kygcms.tn.gov.in/cms_migrated/document/GO/hfw_e_16_2022.pdf)) [secondary].
- **Aug 2026:** CM C. Joseph Vijay announced a raise to ₹25 lakh, to take effect after official guidelines are issued ([Outlook Money, 20 Aug 2026](https://www.outlookmoney.com/personal-finance/tamil-nadu-health-scheme-cover-raised-fivefold-to-rs-25-lakh-what-beneficiaries-should-know)) [secondary]. Say "announced", not "in force".

### 4.3 ABHA creation
- **Portal:** abha.abdm.gov.in; needs only an Aadhaar number and mobile, "in about a minute" ([ABDM standee](https://abdm.gov.in/strapicms/uploads/ABDM_STANDEE_24aabea939.pdf)).
- **Flow:** Aadhaar OTP e-KYC (or the driving-licence route) → 14-digit ABHA number → ABHA address (e.g. name@abdm) ([ABDM docs mirror: Aadhaar](https://kiranma72.github.io/abdm-docs/2-milestone1/abha-number/aadhar-otp/index.html), [DL](https://kiranma72.github.io/abdm-docs/2-milestone1/abha-number/driving-license/index.html)) [secondary]. Assisted and offline modes exist for low-connectivity areas ([PIB doc](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/jul/doc202676912801.pdf)) [secondary].
- **Prototype:** explain the steps by voice and hand off to the official portal or app. **Never** collect an Aadhaar number or OTP in the prototype.

### 4.4 Grievance channels
- **CPGRAMS** (pgportal.gov.in), per DARPG OM of 23 Aug 2024 ([PDF](https://pgportal.gov.in/Home/Preview/Q29tcHJlaGVuc2l2ZUd1aWRlbGluZXNGb3JIYW5kbGluZ1RoZVB1YmxpY0dyaWV2YW5jZXMucGRm)):
  - Resolve within **21 days**; priority grievances within **3 days**. If a case takes longer, file an interim Action Taken Report.
  - Appeals are decided within **30 days**; they can be filed via portal, chatbot, WhatsApp or the feedback call centre.
  - A grievance must not be closed as "does not pertain"; it must be transferred to the right authority.
  - Closures need a speaking reason, with the relied-upon document uploaded.
  - **Not treated as grievances:** RTI matters, sub-judice matters, religious matters, government employees' service matters, suggestions, and matters affecting territorial integrity. Demands for a scheme benefit are forwarded and bulk-closed. Spam is AI-filtered.
- **Insufficient information:**
  - The GRO must try to collect missing details by phone, through the feedback call centre, or with CPGRAMS's "seek additional information" feature before closing.
  - If that fails, the case is closed as **"Closed due to insufficient information"**. The call centre tells the citizen what was missing and invites them to refile (same OM, §3.1.3–3.1.5).
- **TN CM Helpline 1100 (Mudhalvarin Mugavari):** phone, portal cmhelpline.tnega.org, app, email or post. Reopen a closed case to appeal to higher officers ([india.gov.in service](https://services.india.gov.in/service/detail/file-your-grievance-tamil-nadu-1); [DT Next launch report](https://www.dtnext.in/news/tamilnadu/tn-cm-launches-1100-helpline-for-redressal-of-people-grievances)) [secondary].
- **Mera Aspataal** (MoHFW patient feedback, launched 29 Aug 2016):
  - Channels: web, app, SMS and IVRS/OBD; 7 languages; for hospital visits within the last 7 days.
  - Scale: Very satisfied / Satisfied / Not satisfied, then the reasons.
  - Data flow: hospitals share OPD/IPD phone numbers daily.
  - Sources: [Mera Aspataal](https://meraaspataal.mohfw.gov.in/about_us); [NHSRC](https://qps.nhsrcindia.org/sites/default/files/2022-04/Mera_Asptaal.pdf) [secondary].
- **Hospital grievance officer:** under charter right (xix), every hospital must run a time-bound grievance mechanism, display the grievance officer's name and contact in the local language and English, and display the district registering authority for escalation ([Patient Rights Charter 2021](https://clinicalestablishments.mohfw.gov.in/sites/default/files/2023-06/3181.pdf)).

**Grievance fields to capture** (built from the DARPG closure rules and the CPGRAMS lodging form; the officer manual lists source, name, gender, letter date, description and documents: [CPGRAMS manual](https://pgportal.gov.in/CPGOFFICE/Documents/CPGRAMS-Help.pdf)):
1. Name, gender, mobile (needed for the GRO call-back), address with state, district and PIN
2. Which hospital (full name, town), which department or OPD, which counter or ward
3. Date and approximate time of the incident; OPD slip, token, UHID or PM-JAY/CMCHIS card number if any
4. What happened (facts, in sequence), who was involved (role, not necessarily name)
5. What outcome the citizen wants (e.g. refund of money taken for a free medicine, a reply, action)
6. Whether it was raised before, where, and its reference number
7. Attachments (photo of slip or bill)
8. Category check: route RTI, court and service matters elsewhere. Set expectations: 21 days, appeal within 30 days

Before filing, the agent reads back a one-paragraph draft in the user's language and in English, then asks for consent. Default to the **hospital grievance officer** first; then TN 1100 / CPGRAMS; CGRMS for PM-JAY issues.

### 4.5 Patient rights charter (NHRC → MoHFW → NCCE)
NHRC drafted 17 rights in Aug 2018 ([PARI library](https://ruralindiaonline.org/en/library/resource/charter-of-patients-rights-draft)). MoHFW sent rights i–xiii to the states on 2 Jun 2019, and NCCE added xiv–xx on 23 Aug 2021, giving 20 rights ([Charter PDF](https://clinicalestablishments.mohfw.gov.in/sites/default/files/2023-06/3181.pdf)). The rights most relevant to OPD Setu:
- (i) information on illness, care and expected costs
- (ii) rates displayed in the local language and English
- (iii) copy of records
- (iv) informed consent
- (v) second opinion
- (vi) confidentiality, dignity and privacy
- (vii) a female attendant present during examination by a male practitioner
- (xii) non-discrimination, including on "linguistic or geographical/social origins"
- **(xiii) informed consent before digitisation of medical records**
- (xv) choice of pharmacy or lab
- (xviii) patient education
- (xix) grievance redressal
- (xx) proper referral and transfer

Right (xiii) means the kiosk must obtain consent before creating any digital record.

---

## 5. Safety, privacy and consent

### 5.1 DPDP Act 2023 and DPDP Rules 2025
- **Consent:** must be "free, specific, informed, unconditional and unambiguous with a clear affirmative action", limited to the data necessary for the stated purpose (§6(1)). It can be withdrawn at any time, as easily as it was given (§6(4)). The fiduciary must prove notice and consent (§6(10)) ([dpdpa.com §6](https://dpdpa.com/dpdpa2023/chapter-2/section6.html); official text: [India Code](https://www.indiacode.nic.in/bitstream/123456789/22037/2/a2023-22.pdf)).
- **Notice:** must accompany or precede the consent request (§5) ([TRAI copy](https://www.trai.gov.in/sites/default/files/2024-09/DPDT_11082024.pdf)) [secondary].
- **No-consent "legitimate uses"** include responding to a medical emergency involving a threat to life or immediate threat to health (§7(f)) and treatment during an epidemic (§7(g)) ([dpdpa.com §7](https://dpdpa.com/dpdpa2023/chapter-2/section7.html)). The red-flag escalation path can rely on §7(f); routine intake should rely on consent.
- **Children:** under 18; verifiable parental consent; no tracking, behavioural monitoring or targeted ads (§9, §2(k)) ([dpdpa.com §9](https://dpdpa.com/dpdpa2023/chapter-2/section9.html)). The Rules' **Fourth Schedule** exempts clinical establishments and healthcare professionals only "to the extent necessary" for health services ([dpdpa.com Schedule 4](https://www.dpdpa.com/schedule/schedule4.html)) [secondary].
- **Rules timeline:** notified 13–14 Nov 2025; consent-manager rules from Nov 2026; most obligations from **13 May 2027**, including notice, security, breach intimation (Rule 7: inform the Board without delay, detailed report within 72 h) and verifiable consent (Rule 10) ([DSCI Insight Brief](https://www.dsci.in/files/content/knowledge-centre/2025/Insight-Brief-on-DPDP-Rules.pdf); [YourStory](https://yourstory.com/2025/11/digital-personal-data-protection-dpdp-rules-2025-rollout-over-18-months)) [secondary]. Build to the Act's standard now.

### 5.2 ABDM consent principles
The Health Data Management Policy defines a **consent artefact** (a machine-readable record of the scope of data sharing) and a **consent manager**. It requires purpose limitation (no further disclosure without consent; no retention beyond the purpose) and **data minimisation**. ABDM is federated, with no central health-data repository ([HDM Policy](https://abdm.gov.in:8081/uploads/health_management_policy_bac9429a79.pdf); [Rajya Sabha reply](https://rsdebate.nic.in/bitstream/123456789/734275/1/PQ_258_20122022_S140_p39_p45.pdf)) [secondary].

### 5.3 Regulatory posture and clinical-safety language
- **Telemedicine Practice Guidelines 2020:** AI/ML platforms "cannot counsel patients or prescribe medicines"; decision support may only assist the doctor ([TPG](https://covid19dashboard.mohfw.gov.in/pdf/Telemedicine.pdf); [PSA summary](https://psalegal.com/telemedicine-guidelines-2020-faq/)).
- **CDSCO Medical Device Software guidance:** draft 21 Oct 2025; final reported July 2026 (Doc CDSCO/MD/GD/MDSW/01/2026). Software is classified by **intended use** into the MDR 2017 risk classes ([Nishith Desai](https://nishithdesai.com/research-and-articles/hotline/pharma-healthcare-update/the-next-frontier-in-medtech-regulation-dissecting-cdscos-draft-guidance-on-medical-device-software-15465); [Emergo](https://www.emergobyul.com/news/india-cdsco-finalizes-guidance-medical-device-software)) [secondary]. A tool that claims to triage clinically could fall under device regulation. Label the build "**research prototype, not a medical device, not for clinical use**".
- **ICMR Ethical Guidelines for AI in Healthcare (2023):** cover accountability, oversight, autonomy and consent ([ICMR](https://www.icmr.gov.in/icmrobject/custom_data/pdf/Ethical-guidelines/Ethical_Guidelines_AI_Healthcare_2023.pdf)) [secondary].
- **WHO LMM guidance (Jan 2024):** over 40 recommendations; names patient-guided symptom investigation as a use case; calls for regulators and audits ([WHO](https://www.who.int/news/item/18-01-2024-who-releases-ai-ethics-and-governance-guidance-for-large-multi-modal-models)).

**Say:**
- "I'll help you reach the right OPD and tell the doctor your problem in English."
- "I can't tell you what illness you have. The doctor will decide."
- "These signs need the emergency department now. Please go to Casualty / I am calling staff."

**Never say:** "You have X." "You don't need a doctor." "This medicine is safe for you." "Stop / change your medicine."

**Consent script** (spoken first; Hindi/Tamil versions are [draft]):
> "I will record what you say only to help you register and to give the doctor a summary. The recording is deleted after it is converted to text. You can say 'stop' at any time. Shall we continue?"

Data rules: keep audio only in memory; store the text transcript only for the session; no Aadhaar or OTP capture; demo data only for ABHA; a parent must be present for under-18s; the emergency path proceeds even without consent (DPDP §7(f)).

---

## 6. Design implications: rules for the orchestrator and agents

1. **Safety gate first, deterministic.** A rules engine (versioned YAML from section 1a) runs on every utterance, in the original language and on the English translation. A match is terminal: stop intake, show the Emergency card, alert staff. An LLM may *add* a flag but can never clear one ([Ramaswamy 2026](https://doi.org/10.1038/s41591-026-04297-7); [Bean 2026](https://doi.org/10.1038/s41591-025-04074-y)).
2. **When uncertain, escalate.** If ASR confidence is low, or a red-flag keyword is partly heard, ask a yes/no confirmation. If still unclear, route to staff, never to "General Medicine, wait". Under-triage is the dangerous error.
3. **Third-party minimisation does not lower urgency.** If a relative or companion says "it's nothing", keep the flag. Anchoring by companions shifted LLM triage toward less urgent care (OR 11.7, [Ramaswamy 2026](https://doi.org/10.1038/s41591-026-04297-7)).
4. **Routing is a lookup, not a diagnosis.** Use the precedence in section 1b. Output an OPD name plus the matched rule ID (e.g. `ROUTE=ENT via R-ENT-03`) so staff can audit it. Never output a disease name to the patient.
5. **Structured slots, not free chat.** The intake agent fills a fixed schema (section 1c) and stops after at most about 8 core + 4 specialty questions. Users give incomplete information to chatbots; with real users, LLMs identified relevant conditions in under 34.5% of cases ([Bean 2026](https://doi.org/10.1038/s41591-025-04074-y)).
6. **Always ask about allergies and medicines,** and record "not asked" explicitly rather than guessing.
7. **Clarify ambiguous lay terms** (*ghabrahat*, *mayakkam*, *chakkar*) with fixed follow-up questions before routing.
8. **Doctor summary = extract, not inference.** Every line traces to a transcript span; show the patient's own phrase; header lists red-flag status. No differential diagnosis. Clinician review is mandatory (AI scribes omit and hallucinate; see section 2).
9. **Interpretation in the room:** the model renders utterances faithfully and says when it is unsure ("I may have misheard the dose"). It never summarises away the doctor's instructions. Omission was the commonest interpreter error (52%) in [Flores 2003](https://doi.org/10.1542/peds.111.1.6).
10. **Medication instructions (drug, dose, frequency, duration) come from the doctor's own structured entry,** rendered with fixed templates per language, not free MT. If a template is missing, show English plus "ask the pharmacist", and label machine-translated text as such ([Khoong 2019](https://doi.org/10.1001/jamainternmed.2018.7653) authors advised labelling).
11. **Teach-back loop:** after the prescription, ask the patient to say back (in their language) what they will take, how often, for how long, and when to come back. Compare slot by slot. On a mismatch, re-explain once, then flag "needs pharmacist / doctor". Return precautions are the most-missed item (41% deficit without teach-back, [Mahajan 2020](https://doi.org/10.1186/s12245-020-00306-9)).
12. **Civic actions are draft-and-confirm.** Eligibility checks, ABHA steps and grievance drafts are prepared by the agent, read back, and submitted only after explicit consent. The prototype mocks the APIs. It never claims someone *is* eligible; it says "may be eligible, check at 14555 or the Ayushman desk".
13. **Grievance completeness check** before "submit": name, mobile, district, hospital name, department or OPD, date and time, what happened, what was expected, any token/OPD number, and documents (section 4.4). This avoids closure as "insufficient information".
14. **Consent and privacy by default:** consent notice before recording in the patient's language; audio deleted after transcription unless the patient opts in; no ABHA number or Aadhaar stored in the prototype; children's data only with a parent present (DPDP Act §9; see section 5.1).
15. **Fixed disclaimer** spoken at start and printed on every summary: "This assistant helps you reach the right OPD and explain your problem. It does not diagnose or prescribe. In an emergency go to Casualty or call 108/112."

---

## 7. Population figures used in the deck

| Figure in the deck | Source | Note |
|---|---|---|
| About 1 in 10 Indians reports English as a language (10.6%) | Census of India 2011, Table C-17 "Population by bilingualism and trilingualism" ([Census tables](https://censusindia.gov.in/census.website/data/census-tables); [Language Atlas of India 2011](https://censusindia.gov.in/nada/index.php/catalog/42561)) | English as first, second or third language, about 129 million people out of 1.21 billion. Only about 0.26 million reported it as their mother tongue |
| About 149 million Indians aged 60+, rising to about 347 million by 2050 | UNFPA and IIPS, *India Ageing Report 2023* ([PDF](https://india.unfpa.org/sites/default/files/pub-pdf/20230926_india_ageing_report_2023_web_version_.pdf)) | 149 million is the 2022 estimate (about 10.5% of the population); 347 million (about 20.8%) is the 2050 projection |
