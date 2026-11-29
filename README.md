# OPD Setu

**The voice front door of a government hospital OPD.** An older patient who speaks only Tamil or Hindi talks once while she waits. OPD Setu reads back what it heard, stops danger signs, routes her to the right OPD with a spoken token, gives the doctor a one-screen English summary where every line plays her own words, checks by voice that she understood her medicines, and finishes the paperwork (scheme eligibility, grievance filing).

> OPD Setu does not diagnose or prescribe. It helps you reach the right doctor and understand their advice.
> Research prototype, not a medical device.

Built for the Scaler x Wispr Flow **"India Runs on Voice"** hackathon, theme **Healthcare access**.

## The problem

- Government OPDs are crowded. One Kolkata study reported a mean wait of about 99 minutes for a 6.5-minute consultation (secondary report; see `docs/research/clinical_civic_evidence.md`).
- Many patients, especially older people and migrant workers, do not speak the language the doctor and the forms use. Only about one in ten Indians reports English as a language (Census 2011).
- The result: missed details, wrong departments, repeat queues, and a patient who leaves unsure whether a tablet goes before or after food.

## Quick start

```bash
docker compose up
```

Then open **http://localhost:8000** in **Chrome**. Use `localhost` exactly, because browsers only allow the microphone on `localhost` or HTTPS.

Port 8000 busy? Run `HOST_PORT=8080 docker compose up` and open http://localhost:8080.

- **No `.env` file and no API keys are needed.** It takes about 1–2 minutes on first build (it fetches the frontend dependencies and about 140 MB of offline voices). Later starts take seconds.
- The home page shows a status banner such as "Running without API keys — browser speech + rules". That is expected.
- If the voice download fails, the build still succeeds and the app uses the browser's voices.
- Works on Apple Silicon and x86 (no platform pins).

## 60-second tour

No microphone is needed for steps 1 to 4. Keep each page in its own tab.

1. **Try Paati's visit.** On the home page click **Try Paati's visit** (or open `/kiosk?sample=paati`). A scripted Tamil patient (age 72, fever and dizziness, takes a sugar tablet) runs the whole flow: consent, name, complaint, follow-up questions, read-back. She first hears "2 days", says "illa, naalu naal" (no, four days), and only the duration changes. She gets a General Medicine token, spoken in Tamil.
2. **`/doctor/general`.** Press **Call next**. You see the English summary, the department queue, **Consult** (interpretation), **Prescription** (for Paati enter `Metformin 500 mg`, `1 tablet`, morning and night, after food, 3 days, then press *Approve and send to patient*) and **Agent trace**. The kiosk then asks Paati when she will take the tablet (teach-back), and her scripted answer, "morning and night, after food, three days", passes. To see a wrong answer flagged and re-explained, run your own kiosk session (live mic, or the **Type instead** box) rather than the sample, which plays only the right answer.
3. **`/desk`.** Hospital desk: red-flag alerts, all-department queue with review flags, filed grievances (with a printable filing) and the agent trace. The scheme check and the spoken grievance happen on the kiosk while the patient waits. Try `/kiosk?sample=chestpain_ta` to see the emergency stop and the alert card arrive here.
4. **`/board`.** Waiting-hall display. Click **Click to enable sound** once. When the doctor calls the token, the board announces it in Tamil, Hindi and English.

The Tamil, Hindi and English kiosk also works live with a microphone (hold the big button and speak). With a live microphone the app records each answer, and the doctor summary shows a play button next to each line. Scripted sample runs have no microphone, so they have no recordings and those buttons stay inactive.

## Features

- **Voice intake in Tamil, Hindi and English**: spoken consent, name, free description, up to 5 deterministic follow-up questions (duration, severity, medicines, allergies, specialty-specific).
- **Read-back with one-word correction**: the kiosk repeats what it understood in the patient's language; a correction changes only that field.
- **Red-flag stop (rules only)**: chest pain, breathlessness, unconsciousness, heavy bleeding, stroke signs, seizure, bleeding in pregnancy, child danger signs and similar. Intake stops, the patient is told to go to Counter 1, and the desk gets a short handoff card with an alarm tone. An LLM can add a flag but can never remove one.
- **Rules-based routing to 8 OPDs** (General Medicine, Paediatrics, ENT, Dental, Eye, Dermatology, Orthopaedics, OBG) with a confidence, the reasons, and a token such as `DN-012 / Room 4`. Low confidence or a rule/LLM disagreement goes to General Medicine with a "needs review" flag for staff.
- **Evidence-backed doctor summary**: one English screen with complaint, duration, severity, medicines, allergies, flags and the original transcript. When the answers were recorded, each line has a play button for the patient's own voice.
- **Consult interpretation**: patient speech becomes English captions, and the doctor's words are spoken in the patient's language. Free-form translation needs a key; without one the console shows "key not set" and template phrases.
- **Prescription and teach-back**: the doctor enters medicine, dose, timing and days. Instructions are generated in the patient's language from templates, the patient is asked when she will take the tablet, and rules check the answer (pass, or re-explain and flag the doctor).
- **Waiting-hall board**: token calls announced in Tamil, Hindi and English with speech output.
- **Civic tasks**: scheme eligibility questions (Ayushman Vay Vandana for age 70 and over, PM-JAY, CMCHIS), framed honestly as "covers admission, not OPD visits" and as "may be eligible, check at 14555". Spoken grievance with a completeness checklist, a reference number of the form `OPD-GRV-2026-000123`, a printable filing and a desk record. The scheme lookup and the filing register are **mock connectors**; nothing is sent to any government system.
- **Agent trace**: every agent step (agent, action, provider, rules vs LLM, latency) is visible on the desk, in the doctor console and in the kiosk.

## Architecture

**Agents listen and propose. Rules decide. The doctor approves.**

```
 Browser (React + Vite + Tailwind)                 FastAPI, one container, port 8000
 +------------------+                               +-----------------------------------------+
 | /kiosk   patient |--- REST /api/sessions/* ----->|  Orchestrator (plain-code stage machine)|
 | /doctor  console |--- REST /api/consult/* ------>|    consent > name > complaint > follow-ups
 | /desk    staff   |--- REST /api/civic/*   ------>|    > read-back > token > waiting > consult
 | /board   hall    |<-- WebSocket /ws/hospital ----|    > teach-back > done                  |
 +------------------+                               |                                         |
   speech: Web Speech STT (browser)                 |  Agents (every step writes a trace)     |
           Sarvam STT if key                        |   IntakeAgent      rules + LLM (opt.)   |
   voice:  Sarvam > Piper (offline) > browser       |   RedFlagGate      RULES ONLY           |
                                                    |   FollowUpPlanner  rules                |
                                                    |   TriageAgent      rules + LLM, then    |
                                                    |                    disagreement > review|
                                                    |   SummaryAgent     template + LLM (opt.)|
                                                    |   InterpreterAgent needs a key          |
                                                    |   TeachBackAgent   RULES ONLY           |
                                                    |   CivicAgent       rules + LLM (opt.)   |
                                                    |                                         |
                                                    |  Providers: Sarvam | Gemini | OpenAI    |
                                                    |             | Rules (always on)         |
                                                    |  SQLite + clips in /data (Docker volume)|
                                                    +-----------------------------------------+
```

Design principles:

- **Deterministic orchestrator, probabilistic helpers.** Plain code owns the stage machine, red flags, follow-up order, number and duration normalisation and the teach-back pass or fail. Models only extract, phrase and translate, and every model call has a 4-second timeout and a rules fallback.
- **Safety decisions are rules.** Red flags, routing precedence and teach-back scoring never depend on a model.
- **Everything is traceable.** Each agent step leaves a trace event you can inspect.

The full build contract is in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md); the clinical rules are in [`docs/CLINICAL_RULES.md`](docs/CLINICAL_RULES.md).

## Providers: what runs with and without keys

| Capability | No key (default) | With a key |
|---|---|---|
| Speech to text | Browser Web Speech API (Chrome, needs internet) | **Sarvam** (`SARVAM_API_KEY`) |
| Text to speech | **Piper** offline Tamil and Hindi voices bundled in the image; if absent, the browser's voices | **Sarvam** voices (Piper and the browser remain fallbacks) |
| Understanding the complaint | Rules lexicon (Tamil, Hindi, English, romanised) | Rules plus **Gemini**, **OpenAI** or **Sarvam** LLM (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `SARVAM_API_KEY`) |
| Routing, red flags, teach-back | Rules | Rules (same; models cannot override) |
| Free-form translation in consult mode | "Key not set", template phrases only | Sarvam, Gemini or OpenAI |
| Doctor summary | Template | Template plus model wording |

The home page banner and `GET /api/status` show which provider is live for each capability.

To enable a provider:

```bash
cp .env.example .env     # then replace only the keys you have
docker compose up
```

`.env.example` lists every variable: `SARVAM_API_KEY`, `GEMINI_API_KEY`, `OPENAI_API_KEY`, `LLM_PROVIDER` (`auto`, `gemini`, `openai`, `sarvam` or `rules`; `auto` prefers Gemini, then OpenAI, then Sarvam, then rules), `DATA_DIR` and `PORT`. Values that still start with `your-` are treated as "not set". Never commit a real key.

## Safety and privacy

- **Does not diagnose or prescribe.** The kiosk says so at the start, and the summary carries the same line. This is a research prototype, **not a medical device**. In an emergency, go to Casualty or call 108 / 112.
- **Rules own safety.** Red-flag detection and routing are keyword and rule based and versioned in the repository. Where the router is unsure it sends the patient to General Medicine with a review flag for staff, never to a guess.
- **The doctor approves.** The prescription is entered by the doctor; the patient-language instructions are templates built from the doctor's own entries.
- **Consent first.** The kiosk asks for spoken consent before recording. If the patient declines, nothing is saved. The emergency path does not wait for consent.
- **No Aadhaar, no OTP.** The app never asks for an Aadhaar number or an OTP. If a patient says or types an Aadhaar-like 12-digit number or an OTP anyway, it is replaced before the kiosk turn is stored, summarised or traced, and the same scrub runs on grievance filings. Recorded audio clips are kept as spoken. Scheme checks use demo data; ABHA is mentioned, not integrated.
- **Where data lives.** Transcripts, summaries and any recorded answers are stored on the local `/data` volume only. Nothing leaves the machine unless you set a provider key, in which case the text or audio for that call goes to that provider. The prototype does not yet have an automatic deletion job for recorded clips; remove them with `docker compose down -v`.

## Limitations

- **Tamil and Hindi phrases need native-speaker and clinician review.** Prompts, symptom words and red-flag triggers were drafted from public phrasebooks and sources and are unvalidated for real patients.
- **Piper Hindi voice (`hi_IN-priyamvada-medium`) is licensed CC BY-NC-SA 4.0: non-commercial.** Replace it or use a keyed voice for any commercial use.
- **Browser speech recognition needs Chrome and an internet connection** (Chrome sends audio to Google's service for the Web Speech API). Offline, use the scripted samples or typed input.
- **No pilot yet.** There are no measured accuracy figures on real elderly Tamil speakers, so we make no accuracy claim.
- Scripted sample runs have no microphone, so they produce no playable evidence clips.
- Scheme eligibility, ABHA and the grievance register are mock connectors with real eligibility rules; they are not integrated with government systems.
- Eight OPDs are routed; only a few complaint pathways are scripted end to end.

## Running the tests

```bash
docker compose run --rm app pytest                      # backend tests, no network needed
cd frontend && npm ci && npm run typecheck              # frontend type check
```

## Local development (optional)

```bash
# Backend (Python 3.12), from backend/
pip install -r requirements.txt
python -m app                 # http://127.0.0.1:8000

# Frontend, from frontend/ (proxies /api and /ws to :8000)
npm install
npm run dev                   # http://localhost:5173
```

## Repository map

| Path | What is there |
|---|---|
| `backend/app/orchestrator`, `agents`, `providers`, `api` | Stage machine, the agents, provider adapters, REST and WebSocket API |
| `backend/app/clinical` | Lexicons, red-flag data, follow-up questions, Tamil / Hindi / English prompts |
| `frontend/src/pages` | Kiosk, Doctor, Desk, Board, Home |
| `docs/ARCHITECTURE.md`, `docs/CLINICAL_RULES.md` | Build contract and clinical rules |
| `docs/CLINICAL_SAFETY_ROADMAP.md` | Clinician sign-off, safety regression corpus and pilot metrics still to do |
| `docs/research/` | Clinical and civic evidence base, voice stack research |
| `docs/deck/` | Pitch deck source and PDF |
| `docs/VIDEO_SCRIPT.md` | Walkthrough video script |

## Built with

Built during the hackathon with **Wispr Flow** (voice dictation for prompts, specs and notes) and AI coding tools (Claude Code and Codex). Wispr Flow has no public API, so it is a development tool here, not a runtime dependency.

## Credits and licences

- **Piper** TTS engine: GPL-3.0, used as a Python library. Voices: `ta_IN-google-medium` (dataset CC BY-SA 4.0) and `hi_IN-priyamvada-medium` (CC BY-NC-SA 4.0, non-commercial), downloaded at image build from the public [rhasspy/piper-voices](https://huggingface.co/rhasspy/piper-voices) repository.
- **Sarvam AI**, **Google Gemini** and **OpenAI** are optional services used only when you supply a key, under their own terms.
- Tamil and Hindi lay wording draws on the Sri Balaji Vidyapeeth *Multi Lingual Medical Vocabulary* phrasebook, and the red-flag rules on public guidance (for example the AIIMS Triage Protocol, WHO ETAT/IMCI, ICMR danger signals); sources are listed in `docs/research/clinical_civic_evidence.md`.
- Open-source libraries: FastAPI, Uvicorn, Pydantic, httpx, onnxruntime, React, Vite, Tailwind CSS, each under its own licence.
- The OPD Setu source code was written during the hackathon and is released under the [MIT License](LICENSE). Bundled voices and third-party libraries keep their own licences (see above).
