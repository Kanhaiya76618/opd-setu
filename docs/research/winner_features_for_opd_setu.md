# What health and civic voice winners did, and what OPD Setu should borrow

Research date: 28 Nov 2026. This draws on the 23 Nov research notes, the Round 1 OPD Setu drafts, `round2_rules.md`, and fresh reads of Devpost pages, GitHub READMEs and organiser blogs for each winner.

Evidence labels:
- **VERIFIED**: the organiser page or the team's own Devpost or GitHub page describes the build.
- **PARTIAL**: the win is confirmed, but almost nothing about the build is public.
- **SELF-REPORTED**: only the team's own post claims the win.

Rubric used below: Voice-first 30%, India relevance 25%, Working product 25%, Originality 20%, as given in the brief. The live dashboard no longer shows a rubric (checked 28 Nov). What it does show:
- A hard gate: a fresh clone must start with `docker compose up`, with no keys and no `.env`.
- "Our team will open each link and test your product."
- A brief that says "Test it… Check they can finish the task unaided."
- The deadline: 30 Nov, 11:59 pm IST.

---

## Five findings that should shape the build

1. **The winners kept AI out of clinical decisions.** The top health winners let the model listen, extract and word things, while fixed rules decide:
   - veTriage (OpenAI Build Week, 1st): "The live app intentionally does not ask an LLM to interpret each case."
   - Pulse (2nd): "The AI is never allowed to change clinical state."
   - ORION (Gemini Live grand prize): the model "cannot state a lab value it didn't retrieve from a tool."

   OPD Setu's red flags, routing and teach-back pass/fail should work the same way. The line to use is **"Agents listen and propose. Rules decide. The doctor approves."**
2. **The civic winners finish a task.** Each one ends with a filed case, a claim package or a routed ticket, not just an answer:
   - OneService Hotline files the case through a function call.
   - BimaSathi produces a PMFBY claim PDF.
   - NagarDrishti logs the pothole and says "Got it. Pothole logged."
   - MEGHA ends with a scheme summary emailed to the citizen and the government office.

   The token, eligibility and grievance steps are what make OPD Setu more than an interpreter app.
3. **Two-way interpretation plus teach-back is already taken in this hackathon.** VANISETU, a public Round 2 repo in the same Healthcare access theme, ships interpretation across 11 languages, confirmation of risky details, and teach-back. Medical-interpreter apps also haven't won elsewhere. Entune, HearMeOut, MediSage, DualVoice and an ElevenLabs Worldwide medical-translation assistant show no award on their Devpost pages. **Make interpretation one beat in the demo, not the headline.**
4. **Builds that judges can run without keys are the norm.** Pulse "ships with deterministic offline speech recognition" and needs "no API keys." Same-theme rivals (Bol-Register, SunoASHA, VaaniConnect) all run keyless with a "Try a sample" path. Without this, OPD Setu isn't scored.
5. **Proof from real speech wins over polish.**
   - NagarDrishti logged 24+ real Pune hazards on bikes and used no synthetic data.
   - Second Voice reported that its first prompt made the word error rate worse (22.3% → 32.0%) and how it fixed that.
   - Gem-Care cut word error rate from 32.7% to 19.0%.

   A small evaluation on real elderly Tamil voices is cheap and sets OPD Setu apart.

---

## 1. Most relevant winners

| # | Winner (event, place) | What they built | Winning demo moment | Architecture | Why it won / what judges praised | Source |
|---|---|---|---|---|---|---|
| 1 | **veTriage**: OpenAI Build Week, 1st, Work & Productivity. VERIFIED | Phone-triage PWA (installable web app) for vet receptionists. Steps: screen for RED, pick one of 10 complaint pathways, ask observable questions. Output: a 4-colour category, next steps, wording for the client, worsening precautions, and a note ready to paste into the medical record | Live on a real reception desk. A RED case produces a decision-ready handoff (trigger, happening now?, last normal, trend, one detail) instead of just "interrupt the vet" | Deterministic, versioned rules at runtime; GPT-5.6 and Codex helped build them. Only a vet can lower a RED. The rule version is stamped on every note. No patient data stored | "Clinical need and hospital capacity must be handled separately." In routine pilot use at Paoli Vetcare | [Devpost](https://devpost.com/software/veterinary-four-color-triage-app), [OpenAI](https://developers.openai.com/blog/build-week-winners) |
| 2 | **Pulse**: OpenAI Build Week, 2nd, Work & Productivity. VERIFIED | Listens to a cardiac-arrest room, including code-switched Egyptian Arabic, and keeps the clinical state | "Rhythm is VF" moves the screen to the shockable pathway. After the 3rd shock it surfaces "consider amiodarone" before anyone asks | Speech → evidence → candidate event → deterministic state machine. Stated completions are accepted with a 30-second undo; orders wait for confirmation. Echo de-duplication, silence fails closed, full audit log. **Runs with no keys via deterministic offline ASR (speech recognition) and a type-a-phrase demo panel** | Supports clinicians without taking over decisions. "No language model in the clinical loop" | [Devpost](https://devpost.com/software/pulse-ewjaf9), [GitHub](https://github.com/drmohpioneer/pulse) |
| 3 | **OneService Hotline**: GovTech × OpenAI Singapore 2024, 1st (4-hour event). VERIFIED | Lets elderly people file municipal cases by voice instead of using the OneService app | A senior speaks in English, Singlish, Mandarin, Malay or Tamil. The agent collects contact details and case details, then submits the case | OpenAI Realtime console (React), switchable push-to-talk or voice-activity detection, function-calling tool `submit case` | "High-quality execution and focus on accessibility" (team README) | [GitHub](https://github.com/faqihxdev/OneService-Hotline), [OpenAI forum](https://community.openai.com/t/openai-s-first-hackathon-in-asia-in-conjunction-with-govtechsg/1028468) |
| 4 | **NagarDrishti**: Gemini Live Agent Challenge 2026, honourable mention (1,536 projects). VERIFIED | Pune riders report potholes hands-free. Officers query a dashboard in plain language | Rider: "There's a big pothole ahead". Agent: "Got it. Pothole logged. Stay safe." An officer asks, "Which areas have the most overdue potholes?" | Flutter app plus Gemini Live over a two-way WebSocket. Voice-activity silence threshold 800 ms, function calling, English/Hindi/Marathi prompts. FastAPI on Cloud Run, BigQuery. **Deterministic polygon-based jurisdiction routing** (AI routing failed near boundaries). Leaderboard against the Bombay HC 48-hour repair deadline | Team's claims: real field data, under 4 s voice turns (down from 10–15 s), deterministic routing at 100% accuracy | [Devpost](https://devpost.com/software/nagardrishti), [Google](https://cloud.google.com/blog/topics/developers-practitioners/winners-and-highlights-of-the-gemini-live-agent-challenge), [dev.to](https://dev.to/omkar598/building-nagardrishti-a-live-ai-agent-for-road-safety-in-india-31pk) |
| 5 | **MEGHA**: Harvard Kennedy School AI for Good Hackathon, 1st (Apr 2025). VERIFIED | Voice-first guide to government schemes for rural Meghalaya, on a toll-free line from any phone | Explains eligibility, documents and process. **Asks age, occupation and income only when eligibility needs them, with consent.** Escalates when it has no answer. Emails a summary to the office and the citizen | RAG (answers retrieved from documents) over about 140 cleaned, cross-checked government orders. ChatGPT via PingPong for voice, Jotform avatar. Data erased after each call | Answers "grounded strictly on verified, uploaded official documents." Team included IAS, IRS and IPS officers | [Devpost](https://devpost.com/software/megha-meghalaya-e-governance-human-centred-assistance), [FPJ](https://www.freepressjournal.in/india/ai-solution-for-india-wins-top-spot-at-harvards-hackathon) |
| 6 | **BimaSathi**: AWS AI for Bharat 2026, Student 1st (about 96K registrations). VERIFIED | WhatsApp-first, voice-enabled crop-insurance claims (PMFBY) for farmers | OTP, then an AI conversation, then damage photos. Automatic checks follow. **The farmer verifies a summary before submitting**, and a claim PDF package is generated. Appeals are drafted if a claim is rejected | Amazon Transcribe in 7 Indian languages, Polly, Bedrock Nova Pro, Rekognition, Step Functions, DynamoDB, Twilio. SHA-256 tamper hashes on evidence, GPS checks. React dashboard for Common Service Centre operators | Pitched as a "UPI-style" shift for insurance | [GitHub](https://github.com/ammarsksk/BimaSathi), [SkillOutlook](https://skilloutlook.com/education/iiit-delhi-team-wins-ai-for-bharat-hackathon-by-aws-in-the-student-track) |
| 7 | **Dawai Dost**: Bharat Bricks Hacks 2026, IIT Madras, 1st. SELF-REPORTED | Voice-first prescription companion for low-literacy rural patients | Explains the prescription in the patient's language and checks it against CDSCO's banned and substandard lists. Suggests Jan Aushadhi generics. **A red emergency button places an outbound Indic voice call to the doctor** | Databricks, Llama for OCR and reasoning, Sarvam for Indic speech-to-text and text-to-speech, Bolna for calls. Built in under 24 h | Not published | [LinkedIn post (search snippet)](https://in.linkedin.com/in/ruhir) |
| 8 | **CurePharma AI**: Meta Llama Hackathon India 2024, 1st ($3K). VERIFIED win; repo match likely | Medication information in regional languages for low-literacy users | Send a prescription or medicine photo on WhatsApp, get an explanation in your language, order from 1mg or PharmEasy | WhatsApp bot plus Llama 3.2 vision. The repo was created 19 Oct 2024, during the event | Meta: for "linguistically diverse, rural, and literacy-challenged areas" | [Meta](https://ai.meta.com/blog/llama-hackathon-india/), [GitHub](https://github.com/VivekSil/curepharmai) |
| 9 | **Second Voice**: OpenAI Build Week, 1st, Apps for Your Life. VERIFIED | Turns dysarthric speech into clear sentences | Offers 2–3 candidate sentences. **The user confirms before anything is spoken** | Whisper transcript, plus a personal phrasebook and context, into GPT-5.6, then TTS. Evaluation-driven: prompts weigh the audio first, and an explicit rule tells the model to abstain rather than guess | Dignity and user control. "Small UX decisions… matter enormously" | [Devpost](https://devpost.com/software/second-voice-uk1peq) |
| 10 | **ORION**: Gemini Live Agent Challenge 2026, Grand Prize. VERIFIED | Voice surgical co-pilot, used "without breaking scrub" | Voice alone drives the whole console: labs, CT slices, WHO timeout, blood-loss alerts, operative report | Gemini Live native audio plus ADK, Google's Agent Development Kit. **A 9-agent hierarchy (orchestrator plus 8 specialists) with a visible routing log, agent chips and tool metrics.** Tool-call whitelists. Vanilla JS, FastAPI WebSocket | Listens, sees, thinks and speaks at once. Grounding stops made-up clinical values | [Devpost](https://devpost.com/software/orion-operating-room-intelligent-orchestration-node) |
| 11 | **Junction**: Penn AI Hackathon 2026, Best use of ElevenLabs. PARTIAL | The step after an AI intake: hands the patient to the right human provider and passes on their context | The handoff "leads to a booked appointment instead of a dead end" | ElevenLabs voice. Nothing else published | Solved "what happens after the chatbot" | [ElevenLabs](https://elevenlabs.io/blog/how-hackathon-teams-are-using-elevenlabs-to-make-care-more-accessible) |
| 12 | **Health Butler**: Clinical OpenClaw Hackathon (UK), winner. PARTIAL | Speaks to NHS primary-care patients in their native language | The patient understands "what's wrong and what comes next" | Localised ElevenLabs voice. Nothing else published | Targets health inequality caused by language barriers | [ElevenLabs](https://elevenlabs.io/blog/how-hackathon-teams-are-using-elevenlabs-to-make-care-more-accessible) |
| 13 | **Timbre**: Penn AI Hackathon 2026, overall winner (41 teams). PARTIAL | 60-second Parkinson's voice screen plus rehab | "The microphone becomes a low-cost, at-home screening device" | Not published | Voice used "as an input, not just an output" (34 of 41 teams used the same voice vendor) | [ElevenLabs](https://elevenlabs.io/blog/how-hackathon-teams-are-using-elevenlabs-to-make-care-more-accessible) |
| 14 | **Praja Svaram**: Google "Code for Communities" 2026, winner, People's Priorities. PARTIAL | Voice-first, multilingual grievance filing over WhatsApp or phone, with AI classification, verification and a dashboard for MPs | Demoed live to MPs. The prize is a pilot in a real constituency | Gemini and Gemma. Nothing else published | Problem statements came from MPs, and deployment was the reward | [FoneArena](https://www.fonearena.com/blog/488078/google-wraps-up-build-with-ai.html) |
| 15 | **CivicFix**: Meta Llama Hackathon India 2024, 2nd ($2K). PARTIAL | WhatsApp voice notes, photos or text about potholes and streetlights, classified and prioritised by frequency, severity and location, then routed to the local authority | Not published | WhatsApp plus Llama 3 | Not published | [Meta](https://ai.meta.com/blog/llama-hackathon-india/) |

Thin or adjacent precedents:
- **Sauti Yetu**: Swahili–English clinic front-desk triage, reported 2nd in Intron's challenge. It rests on one LinkedIn post that couldn't be re-verified.
- **Candling**: a Vapi community pick that triages emergency calls, escalates and writes case summaries. Vapi cited "thoughtful application of voice AI to a public-good use case." No build details are public.
- **MedGemma Impact Challenge 2026** ([Google](https://blog.google/innovation-and-ai/technology/health/med-gemma-impact-challenge/)):
  - EpiCast (1st) turns health workers' local-language observations into outbreak signals.
  - FieldScreen AI (3rd) is on-device TB screening with voice input and local-language output.
- **Gemma 4 Good 2026** ([Google](https://blog.google/innovation-and-ai/technology/developers-tools/winning-entries-gemma-4-good-challenge/)):
  - MindBridge does Hindi-dialect mental-health screening for community health workers.
  - PreVillage is a voice-first WhatsApp guide to Nepali government offices.

### Rivals in the same theme (public Round 2 repos, 28 Nov)

| Repo | Overlap with OPD Setu | What it means |
|---|---|---|
| [VANISETU](https://github.com/chandan1005/vanisetu) | Two-way doctor–patient interpretation in 11 languages, confirmation of risky details, teach-back "Mismatch / Understood", keyless Docker | Don't lead with interpretation or teach-back. Lead with the steps before and after the consultation |
| [Bol-Register](https://github.com/harshareddy-bathala/bol-register), [SunoASHA](https://github.com/abhayguptas/SunoAasha), [VaaniConnect](https://github.com/kushal-punem/vaaniconnect) | ASHA voice registers with read-back, one-field voice correction, "Try a sample", keyless | Sets the quality bar. Bol-Register adds a "For judges: Round 1 promise → where it is" table, and its live link names the voice provider in a header chip |
| [DawaShield](https://github.com/micneeraj/dawashield-voice) | Voice medicine checks against the CDSCO list | Medicine-safety checks are taken (Dawai Dost too) |

---

## 2. What to add or borrow, ranked by impact per hour

Hours are person-hours for a 2.5-day build. **Must** = items 1–6 (about 20 h), **Should** = 7–9 (about 11 h), **Could** = 10–12.

| Rank | Feature or demo moment | Precedent | Rubric criterion | Hours | Why it pays |
|---|---|---|---|---|---|
| 1 | **A keyless "golden path."** A "Try Paati's visit" button plays recorded Tamil clips through the whole flow with the rules engine and no keys. Browser speech as the fallback. A header chip shows the mode, e.g. `Voice: Browser · Brain: Rules (key not set)` | Pulse (offline ASR, demo panel); Bol-Register and SunoASHA "Try a sample" | Working product (hard gate) | 4–6 | If judges can't run it, nothing else counts. It also answers the deck's "what if the services stop working" question |
| 2 | **Read-back with one-word correction.** "Moonu naala kaaichal, sariya?" She replies "illa, naalu naal" and only that field changes, with the change highlighted | Second Voice (confirm before acting); BimaSathi (verify summary before submitting); Bol-Register (one field corrected) | Voice-first | 2–3 | Shows that code-mixed numbers and corrections work. This is Wispr's own "zero edit" theme |
| 3 | **RED stop with a decision-ready handoff.** Fixed rules for chest pain, breathlessness, one-sided weakness, fainting, heavy bleeding and bleeding in pregnancy. On a trigger: intake stops, a red screen, Tamil "Udane counter-ku ponga", and the staff tablet gets 4 lines (trigger, happening now?, since when, getting worse?). Only a doctor can downgrade. The rule version is logged | veTriage (RED workflow, downgrade lock); Pulse (deterministic, audit); Dawai Dost and Candling (escalation) | India relevance + Working product | 3 | A 10-second moment that proves safety: it flags and never diagnoses |
| 4 | **Rule-based routing to one of 8 OPDs plus a spoken token.** Keyword and slot rules map the complaint to an OPD: ear → ENT, tooth → Dental, itching → Derm, knee or joint → Ortho, child → Paeds, pregnancy → OBG, eye → Eye, otherwise General Medicine. Example: "ENT · Room 14 · Token E-027", spoken in Tamil. If unsure, it routes to General Medicine and tells staff; it never guesses. Urgency is never lowered because a queue is long | NagarDrishti (rules beat AI for routing); veTriage (urgency kept separate from capacity); ABHA Scan & Share tokens ([4 crore by 2024](https://mohfw.gov.in/press-info/7476); a secondary report says [23.21 crore by Jun 2026](https://www.newkerala.com/news/a/ayushman-bharat-digital-mission-links-over-104-crore-187.htm)) | India relevance | 3 | Ends the intake in a concrete government-OPD outcome. No rival in the theme does routing. Have a Tamil speaker check the trigger words |
| 5 | **Real-user test plus a reliability card.** Record 3–5 Tamil-speaking elders finishing intake unaided (with consent). Report character error rate on names, numbers and durations, red-flag recall on 20+ clips, and median turn time. Show it in the video for 10 s and in the README | NagarDrishti (real field data); Second Voice and Gem-Care (measured error rates); Wispr × Bolna (3 real calls) | Working product + India relevance | 4–5 | The brief literally says "Check they can finish the task unaided." Few entrants will have numbers |
| 6 | **A doctor card backed by her own words.** A one-screen English summary in which every field plays her original Tamil clip when tapped. Low-confidence fields are amber with the transcript. The doctor clicks Approve | Pulse ("evidence, never fact"); ORION (no value without a tool); Junction (context passed in the handoff) | Voice-first + Working product | 3 | Builds doctor trust and makes the multi-agent claim checkable |
| 7 | **The paperwork step, unprompted.** The civic agent asks only what eligibility needs, with consent (age, ration card, income band). It then says, for example, "You're 72, so you qualify for the Ayushman Vay Vandana card, ₹5 lakh a year, no income test, bring Aadhaar". It also checks CMCHIS (income under ₹1.2 lakh plus ration card). A spoken complaint ("pharmacy-la maathirai illa") becomes a structured grievance that is read back, filed to a mock register and given a reference number | MEGHA (consent-gated, grounded); OneService (files the case); BimaSathi (claim package); Pulse (surfaces the next step before anyone asks); Praja Svaram and CivicFix (routing grievances) | Originality + India relevance | 4–5 | This is the "agent does things" step that VANISETU lacks. Use clearly labelled mock connectors with real eligibility rules ([NHA Vay Vandana FAQ](https://www.nha.gov.in/img/resources/English_FAQs_related_to_the_benefits_for_senior_citizens.pdf), [CMCHIS eligibility](https://cmchistn.com/eligibility_en.php)). Two cautions: PM-JAY and CMCHIS cover hospitalisation, not OPD visits, so frame it as "if you're admitted, you're covered". Paati is 68 in Round 1, so make the demo patient 70+ or show the honest "not yet" path |
| 8 | **Teach-back that fails, then passes, plus a picture dose card.** For example: "Indha maathirai eppo saapduveenga?" She answers "after food" when the plan says before food. The app re-explains slowly and the second attempt passes. A sun, sun-and-plate and moon card shows the timings, and the audio summary can be replayed. The doctor's English plan can be dictated into a text field with Wispr Flow | Health Butler ("understand what comes next"); Second Voice (user control) | Voice-first | 3–4 | Keep it as the emotional climax, but not the opener, since VANISETU also has teach-back. The Wispr dictation hook costs about 30 minutes and lands with Wispr judges |
| 9 | **A visible agent rail.** Intake → Red-flag guard (rules) → Router (rules) → Summary → Interpreter → Teach-back (rules) → Civic. Each step lights up with its latency in ms. Rules steps carry a lock icon | ORION (routing log, agent chips, tool metrics) | Originality | 2 | Makes the multi-agent design visible and shows where AI is kept out of decisions. Investors and AI founders read architecture from the screen |
| 10 | **A "For judges" table in the README.** Map each Round 1 promise to where it lives, list the keys and the fallback for each, and link a Wispr build log with screenshots | Bol-Register | Working product | 1 | The team will "open each link and test." Make that 5 minutes, not 30 |
| 11 | **A Hindi pair through configuration.** A 10-second clip of a Bihari construction worker in Chennai using the same flow | OneService (any language); Sauti Yetu (code-switching) | India relevance | 2 | Proves "a language pair is configuration," as Round 1 claimed. Skip it if the speech-to-text provider can't do it in under 2 h |
| 12 | **Turn-by-turn consultation interpretation**, with captions on both sides and each turn spoken in the other language | Health Butler; VANISETU (rival) | Voice-first | 3 | Necessary, but it doesn't set OPD Setu apart. Build it plain and keep it short in the video |

### The opening moment for the video (0:00–0:15)

Open cold in a real or staged OPD queue, with no title card.
1. Paati holds the big button and says, in code-mixed Tamil: *"Moonu naala kaaichal, thalai suthudhu, sugar maathirai saapdren."*
2. Within about 3 s the split screen fills. Her side plays the Tamil read-back. The doctor's side shows English: *Fever 3 days · dizziness · on diabetes tablets*.
3. She corrects: *"illa, naalu naal"*. Only the duration flips, highlighted.
4. A token prints and is spoken in Tamil: *General Medicine · Room 7 · G-031*.
5. Caption: **"No typing. No reading. No son taking a day off."**

This is NagarDrishti's "Pothole logged" pattern: speech becomes a visible outcome in seconds. The correction proves it isn't a canned clip.

**Second beat (0:15–0:25).** She mentions *"nenju valikkudhu"* (chest pain). The screen goes red, the Tamil instruction plays, and the staff tablet shows the handoff.

**Rest of the 3:00.**
- 0:25–1:10: doctor card with tap-to-hear evidence, agent rail, Approve.
- 1:10–1:45: short turn-by-turn interpretation, then teach-back failing and passing.
- 1:45–2:15: civic step (Vay Vandana eligibility and a grievance with a reference number).
- 2:15–2:35: elders using it unaided, plus the reliability card.
- 2:35–2:50: keyless `docker compose up` run, and 5 s on the Wispr build log.
- 2:50–3:00: limits ("never diagnoses; doctor approves"). Finish by 2:55.

---

## 3. Features to avoid

**Clichés that haven't won**
- **Leading with "AI interpreter for doctors."** VANISETU covers it in this theme, and five similar Devpost projects (HooHacks 2026, HackPrinceton F25, ElevenLabs Worldwide and others) show no award.
- **Naming diagnoses, suggesting medicines or doses, or an "AI doctor" chat.** Every health winner kept the model out of clinical decisions, as finding 1 shows.
- **Medicine-safety checks (CDSCO lists, Jan Aushadhi swaps).** Dawai Dost and DawaShield already have them.
- **ASHA visit registers.** Three keyless rivals already exist in this theme.
- **A generic health Q&A bot or "elder companion."** In AssemblyAI's challenge, CareSetu AI (appointments plus health Q&A) was shortlisted but didn't win.
- **Showy agents talking to each other** with no rules or audit trail.
- **Voice used where a form would do.** Every patient step must be speakable, and typing is only a fallback.
- **Unmeasured claims** ("works in 22 languages", "99% accurate"). Claiming Wispr powers the product: it has no public dictation API.

**Over-scoping traps in 2.5 days**
- **Real WhatsApp (Twilio), ABHA/ABDM, PM-JAY, CPGRAMS or TN health APIs.** They need keys and sandbox access, which breaks the keyless gate. Use labelled mock connectors, and keep WhatsApp for the deck and the finale.
- **Deep flows for all 8 specialties.** Route to all 8, but script only 2 complaint pathways end to end: fever with diabetes to General Medicine, and ear pain to ENT.
- **Dose-time reminder schedulers, kiosk hardware, on-device models, avatars, a separate WhatsApp intake, gamification, Timbre-style voice-biomarker screening.** None of these is in the core flow.
- **Multi-container stacks** (Postgres, Redis, MediaMTX, Jitsi) **or reusing VoxBento wholesale.** The rules require code "written by you during the hackathon," and two containers have already failed for one rival. Use one container, force LF line endings, and use multi-arch base images.
- **Claiming "live" simultaneous interpretation.** Demo turn-by-turn unless the measured Saaras latency supports it.
- **An always-on open microphone in a noisy OPD.** Keep hold-to-talk with a level meter.

---

## 4. Positioning and deck

### Positioning statement

OPD Setu is the voice front door of the government outpatient department. An older patient who speaks only Tamil, or Hindi, talks once while she waits. OPD Setu then:
- reads back what it heard and takes her one-word corrections
- catches danger signs and sends her straight to staff
- routes her to the right OPD with a spoken token
- gives the doctor a one-screen English summary in which every line plays her own words
- interprets the consultation
- checks by voice that she understood her medicines
- finishes the paperwork her son used to take a day off for: scheme eligibility and grievances

Symptom chatbots and interpreter apps each handle one step in one direction. OPD Setu closes the loop from the gate to the pharmacy. It is built the way health winners build: agents listen and propose, fixed rules make every safety decision (red flags, routing, teach-back pass or fail), and the doctor approves. It runs end to end even with no cloud keys.

### Five-slide deck (written as text, since judges read the words only)

The deck must cover four things: problem and solution, who it is for and how many, dependencies and risks, and the launch plan.

1. **Problem and solution.**
   - Paati, a Madurai diabetic who speaks only Tamil.
   - Only 10.6% of Indians speak English (Census 2011). A specialist can have about 150 patients waiting.
   - Her son loses a day's wages to translate, and she leaves unsure whether a tablet goes before or after food.
   - The solution is one sentence plus the seven-step loop above, with the "rules decide, doctor approves" line.
2. **How it works, and proof.**
   - The agent rail diagram in words.
   - What sets it apart from rivals: routing plus token, eligibility and grievance, evidence-linked summary.
   - Reliability card: error rate on names, numbers and durations; red-flag recall; median turn time.
   - "N elders finished intake unaided in about X min" (fill in from the test).
3. **Who it is for and how many.**
   - Patients: 149 million Indians aged 60+, rising to 347 million by 2050 (UNFPA 2023), plus migrant workers treated in another state's language.
   - Doctors and OPD staff in government hospitals.
   - Buyers: state health departments and NHM, then hospital superintendents.
   - Existing rails it slots into: ABHA Scan & Share OPD tokens (a secondary report puts it at 23 crore+ tokens), and eSanjeevani pre-consultation.
4. **What it depends on, and the risks.**
   - Speech: Sarvam Saaras and Bulbul, with alternates swappable behind one provider interface.
   - LLM: extraction and wording only.
   - Cost: about ₹10 per patient, from Round 1.
   - If services get costly or go down: browser speech plus the rules engine still completes the flow. That is exactly what judges run.
   - Risks and mitigations:
     - Speech recognition on elderly and dialect voices: read-back, amber flags, measured error rates.
     - Clinical liability: no diagnosis, doctor approval, downgrade lock.
     - DPDP Act privacy: spoken consent, no Aadhaar number stored, audio deleted in 24 h.
     - Scheme rules changing: versioned rule files with source links.
5. **Launch plan.**
   - Pilot in one Madurai government hospital OPD (General Medicine and ENT), run as pre-registration at the token desk.
   - Metrics: time to history, teach-back pass rate, red flags escalated, son-free visits.
   - Then the Hindi pair for Chennai migrant clinics, a WhatsApp voice-note channel, and integration with ABHA Scan & Share and eSanjeevani.
   - Revenue: a per-OPD subscription paid by state health departments.
