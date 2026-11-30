# OPD Setu

**Speak once in Tamil or Hindi. Reach the right doctor. Understand their advice.**

OPD Setu is a voice-first kiosk and staff console for the outpatient department (OPD) of a government hospital. An older patient who speaks only Tamil or Hindi talks to it while she waits. It reads back what it heard, stops danger signs, sends her to the right OPD with a spoken token, gives the doctor a one-screen English summary, checks by voice that she understood her medicines, and helps with the paperwork.

[![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE)
[![Docker Compose](https://img.shields.io/badge/docker%20compose-up-2496ED?logo=docker&logoColor=white)](docker-compose.yml)
[![Runs without API keys](https://img.shields.io/badge/runs%20without-API%20keys-2ea44f)](#optional-api-keys)

| | |
|---|---|
| Video walkthrough (3 min or less) | *YouTube link to be added* <!-- TODO(team): replace with the YouTube walkthrough link --> |
| Pitch deck (PDF) | [docs/deck/OPD_Setu_deck.pdf](docs/deck/OPD_Setu_deck.pdf) (source: [DECK.md](docs/deck/DECK.md)) |
| Hackathon | Scaler x Wispr Flow "India Runs on Voice", Round 2, theme **Healthcare access** |

> OPD Setu does not diagnose or prescribe. It helps you reach the right doctor and understand their advice.
> Research prototype, not a medical device. In an emergency, go to Casualty or call 108 / 112.

---

## Screenshots

Captured from the running app with the built-in demo patients (scripted, fictional; no real patient data).

| | |
|---|---|
| <img src="docs/images/home.png" alt="OPD Setu home page with the Try Paati's visit button" width="420"> | <img src="docs/images/doctor-summary.png" alt="Doctor console showing Paati's one-screen English summary" width="420"> |
| **Home.** One click starts Paati's scripted Tamil visit; no microphone or keys needed. | **Doctor console.** Paati's one-screen English summary, routed by rules, with her own Tamil words. |
| <img src="docs/images/desk-redflag-trace.png" alt="Hospital desk with a red-flag alert, queues, a grievance and the agent trace" width="420"> | <img src="docs/images/board.png" alt="Waiting-hall board calling tokens GM-002 and DN-001" width="420"> |
| **Hospital desk.** A chest-pain red flag ("Send to Counter 1 now"), every OPD queue, a spoken grievance and the agent trace. | **Waiting-hall board.** Tokens called in Tamil, Hindi and English. |
| <img src="docs/images/kiosk-token.png" alt="Kiosk on a phone showing token GM-003 for General Medicine" width="200"> <img src="docs/images/kiosk-emergency.png" alt="Kiosk emergency screen: Go to Counter 1 now" width="200"> | **Kiosk (phone size).** Left: Paati's spoken token for General Medicine. Right: chest pain and breathlessness in Tamil stop intake and send the patient to Counter 1. |

---

## For judges: run it in 60 seconds

> **You need:** Docker Desktop (running) and Google Chrome. **No `.env` file and no API keys.**
>
> ```bash
> git clone https://github.com/Kanhaiya76618/opd-setu.git
> cd opd-setu
> docker compose up
> ```
>
> Open **http://localhost:8000** in Chrome. Use `localhost` exactly: browsers only allow the microphone on `localhost` or HTTPS.
>
> - The first build takes about 1–2 minutes (frontend packages and about 140 MB of offline voices). Later starts take seconds.
> - Port 8000 busy? Run `HOST_PORT=8080 docker compose up` and open http://localhost:8080.
> - The home page banner says "Running without API keys — browser speech + rules". That is the expected, judged mode.
> - If the voice download fails, the build still succeeds and the app uses the browser's voices.
> - Doctor, desk and admin screens ask for the staff PIN: **2468** (set `STAFF_PIN` to change it). Patients sign in with just a mobile number (no OTP, no Aadhaar) or continue as a guest.
> - Works on Apple Silicon and x86.

### The 60-second tour

No microphone is needed for these. Open each in its own tab, and open the doctor, desk and board tabs first so you see events arrive live.

| Open | What you will see |
|---|---|
| [`/kiosk?sample=paati`](http://localhost:8000/kiosk?sample=paati) (or **Try Paati's visit** on the home page) | A scripted Tamil patient, 72, with fever and dizziness who takes a sugar tablet. She hears "2 days" in the read-back, says "illa, naalu naal" (no, four days), and only the duration changes. She gets a General Medicine token, spoken in Tamil. |
| [`/doctor/general`](http://localhost:8000/doctor/general) | Press **Call next**: English summary, queue, **Consult**, **Prescription** and **Agent trace**. For Paati, enter `Metformin 500 mg`, `1 tablet`, morning and night, after food, 3 days, then **Approve and send to patient**. The kiosk asks her when she will take it, and her scripted answer passes. |
| [`/kiosk?sample=chestpain_ta`](http://localhost:8000/kiosk?sample=chestpain_ta) | Chest pain and breathlessness in Tamil. Intake stops, "Go to Counter 1 now", and a red-flag card reaches the desk. |
| [`/kiosk?sample=toothache_hi`](http://localhost:8000/kiosk?sample=toothache_hi) | A Hindi toothache, routed to Dental (`DN-` token, Room 4). |
| [`/desk`](http://localhost:8000/desk) | Red-flag alerts, every department's queue with review flags, filed grievances (printable) and the agent trace. Click **Enable alarm sound** once. |
| [`/board`](http://localhost:8000/board) | Waiting-hall display. Click **Click to enable sound** once; when the doctor calls a token, the board announces it in Tamil, Hindi and English. |

The kiosk also works live: pick a language, hold the big button and speak, or use **Type instead**. Sample runs have no microphone, so they have no recorded clips; a live run records each answer, and the doctor summary gets a play button per line. Samples play only the correct teach-back answer; to see a wrong answer flagged, run your own session.

---

## The problem

Paati is 72, lives in Madurai, has diabetes and speaks only Tamil. She can explain her illness. The hospital cannot hear her.

- **Language.** About 1 in 10 Indians reports English as a language at all (Census of India 2011). OPD forms, doctors and prescriptions often use a language the patient does not. Migrant workers face the same gap in another state.
- **Crowds and short consultations.** One Kolkata medical-college study reported a mean wait of about 99 minutes for a 6.5-minute consultation (single-site, secondary report). Indian primary-care consultations have been measured at 1.5–2.3 minutes (Irving et al., BMJ Open 2017).
- **Ad hoc interpreting is risky.** In one US study, 77% of errors by untrained (ad hoc) interpreters had potential clinical consequences, and dropping the allergy question was one of them (Flores et al., Pediatrics 2003). In India, that interpreter is often a relative who loses a day's wages.
- **The result:** wrong department, missed details, repeat queues, and a patient who leaves unsure whether a tablet goes before or after food.

Sources and caveats are in [docs/research/clinical_civic_evidence.md](docs/research/clinical_civic_evidence.md).

## The solution

![Paati's visit in eight steps: speak, read-back, red-flag check, route to 1 of 8 OPDs, token, doctor summary, teach-back, paying for care and feedback](docs/deck/visuals/journey.svg)

What Paati experiences, in her own language:

1. **She is asked for consent** by voice. If she says no, nothing is saved.
2. **She says her name and her problem** in her own words.
3. **She answers up to five short follow-up questions**: since when, how bad, which medicines, any allergies, and one or two questions for the likely specialty.
4. **She hears a read-back** of what Setu understood, and corrects it with one word if needed.
5. **If she mentions a danger sign** (chest pain, breathlessness, bleeding in pregnancy, a child who cannot drink, and others), intake stops and she is told to go to Counter 1. Staff get an alert card.
6. **Otherwise she gets a spoken token** for one of 8 OPDs, such as `DN-012 / Room 4`.
7. **While she waits**, she can check scheme eligibility or file a spoken grievance with a reference number.
8. **The waiting-hall board calls her token** in Tamil, Hindi and English.
9. **The doctor reads a one-screen English summary**; each line can play her own recorded words.
10. **The doctor approves the prescription**, and Setu explains it in Tamil from fixed templates.
11. **Setu asks her when she will take the tablet** (teach-back). A wrong answer is explained again slowly; a second miss flags the doctor.

---

## How it works

### The patient journey

The red-flag gate runs on **every** utterance before the token, including the consent answer, and again on the whole transcript before a token is issued.

```mermaid
flowchart TD
    A["Patient speaks at the kiosk<br/>Tamil, Hindi or English"] --> B{"Spoken consent?"}
    B -- "No" --> X["Nothing saved, visit ends"]
    B -- "Yes" --> C["Name and complaint<br/>in her own words"]
    C --> D["Up to 5 follow-up questions"]
    D --> E["Read-back in her language<br/>one-word correction"]
    E --> F{"Red-flag gate<br/>rules only"}
    F -- "Danger sign" --> G["Emergency: go to Counter 1<br/>alert card on the desk"]
    F -- "No flag" --> H["Route to 1 of 8 OPDs<br/>unsure: General Medicine + review"]
    H --> I["Spoken token, e.g. DN-012, Room 4"]
    I --> J["While waiting: scheme check,<br/>spoken grievance"]
    I --> K["Doctor calls the token<br/>board announces in 3 languages"]
    K --> L["Doctor reads the English summary"]
    L --> M["Consult with interpretation"]
    M --> N["Doctor approves the prescription"]
    N --> O{"Teach-back:<br/>when will you take it?"}
    O -- "Matches the plan" --> P["Done"]
    O -- "Mismatch" --> Q["Re-explain slowly<br/>second miss flags the doctor"]
    Q --> O
```

### System architecture

Everything runs in one Docker container on one port. Cloud providers are used only when you add a key.

```mermaid
flowchart LR
    subgraph Browser["Browser - Chrome"]
        K["Kiosk - patient"]
        D["Doctor console"]
        S["Desk - staff"]
        B["Board - waiting hall"]
    end
    subgraph Box["One Docker container, port 8000"]
        API["FastAPI<br/>REST and WebSocket"]
        ORC["Orchestrator<br/>plain-code stage machine"]
        subgraph Agents["Agents - each step writes a trace"]
            IA["IntakeAgent"]
            RF["RedFlagGate - rules only"]
            FU["FollowUpPlanner"]
            TR["TriageAgent"]
            SU["SummaryAgent"]
            IN["InterpreterAgent"]
            TB["TeachBackAgent - rules only"]
            CV["CivicAgent"]
        end
        RU["Rules and templates<br/>always on"]
        PI["Piper offline voices"]
        DB[("SQLite and clips<br/>/data volume")]
    end
    subgraph Cloud["Optional - only with a key"]
        SA["Sarvam"]
        GE["Gemini"]
        OA["OpenAI"]
    end
    K <--> API
    D <--> API
    S <--> API
    B <--> API
    API --> ORC
    ORC --> Agents
    Agents --> RU
    Agents -.-> SA
    Agents -.-> GE
    Agents -.-> OA
    API --> PI
    ORC --> DB
```

### One voice turn

The browser turns speech into text. The server checks red flags with rules first. A language model, if configured, may only propose extra fields, within 4 seconds. Rules decide what happens next.

```mermaid
sequenceDiagram
    autonumber
    participant P as Patient
    participant K as Kiosk browser
    participant API as FastAPI
    participant O as Orchestrator
    participant R as Rules
    participant L as LLM, optional
    P->>K: Speaks an answer
    K->>K: Speech to text, Chrome Web Speech or Sarvam
    K->>API: POST /api/sessions/id/utterance
    API->>O: Turn text, Aadhaar and OTP scrubbed
    O->>R: RedFlagGate checks the text
    alt Danger sign found
        R-->>O: Red flag - rules decide
        O-->>K: Emergency screen, Counter 1
        O-->>API: redflag.alert to desk over WebSocket
    else No flag
        O->>R: IntakeAgent rules lexicon
        O->>L: Same fields as JSON, 4 s timeout
        L-->>O: Proposal only
        O->>O: Merge - rules win on numbers
        O->>R: FollowUpPlanner picks next question
        O-->>K: Next prompt and trace events
    end
    K->>API: POST /api/tts
    API-->>K: Sarvam or Piper audio, or 503
    K->>P: Plays the reply, or browser voice on 503
```

### Provider fallback chains

```mermaid
flowchart LR
    subgraph STT["Speech to text"]
        S1["Sarvam<br/>if key set"] -- "no key" --> S2["Chrome Web Speech"]
        S2 -. "no mic or no internet" .-> S3["Type instead,<br/>scripted samples"]
    end
    subgraph TTS["Text to speech"]
        T1["Sarvam<br/>if key set"] -- "no key or error" --> T2["Piper offline voice"]
        T2 -- "voice missing or error" --> T3["Browser voice"]
    end
    subgraph LLM["Understanding"]
        L1["Gemini, OpenAI or Sarvam<br/>if a key is set"] -- "no key, timeout or error" --> L2["Rules lexicon<br/>and templates"]
    end
```

## Agents listen and propose. Rules decide. The doctor approves.

![Eight agents around a deterministic orchestrator; rules-only agents in solid blue, LLM-assisted agents in dashed orange; the doctor approves](docs/deck/visuals/orchestration.svg)

The safety design in plain words, then the details.

- **Red flags are rules only.** The RedFlagGate never calls a language model. Its table ([backend/app/clinical/redflags_data.py](backend/app/clinical/redflags_data.py), versioned, `2026-11-29.1`) follows public protocols: the AIIMS Triage Protocol for adults, WHO IMCI and ETAT danger signs for children, ICMR antenatal danger signs for pregnancy, plus specialty rules (dental spreading infection, eye injury, cauda equina and others). Every rule and its source is listed in [docs/CLINICAL_RULES.md](docs/CLINICAL_RULES.md).
- **A model can never clear a flag.** A flag is ignored only when the phrase is negated right next to it ("no chest pain", "nenju vali illa"). If the gate itself crashes, a small built-in keyword net runs instead, so the check is never silently skipped.
- **Why rules:** in a 2026 *Nature Medicine* study, consumer LLM triage under-triaged 52% of emergencies (Ramaswamy et al.). In 13,754 adults, the AIIMS protocol's "Red" criteria were 96.2% sensitive for 24-hour death (Singh et al., 2022).
- **Models only propose.** IntakeAgent and TriageAgent may ask a model for a second opinion. Every model call has a **4-second timeout**, and any failure falls back to rules. Rules win on confidently parsed numbers (age, duration, severity). If the model's department disagrees with the rules, the patient goes to General Medicine with a `needs_review` flag for staff, never to a guess. Low confidence (below 0.55) does the same.
- **Teach-back is rules only.** It compares the spoken times of day and before/after food with the doctor's plan.
- **The doctor approves.** The doctor enters the prescription; the patient-language instructions are fixed templates filled from those entries, never free machine translation.
- **The agent trace.** Every step writes a trace event: agent, action, provider, `decided_by` (rules, llm or rules+llm) and latency. It is visible live on the kiosk, the doctor console and the desk, and at `GET /api/trace`.

## Features

| Screen | What it does | Works without keys? |
|---|---|---|
| Home `/` | Links to every screen, **Try Paati's visit**, live provider status banner | Yes |
| Kiosk `/kiosk` | Voice intake in Tamil, Hindi and English: consent, name, complaint, up to 5 follow-ups, read-back with one-word correction, red-flag stop, routing to 8 OPDs, spoken token, teach-back. Records each answer as an evidence clip on live runs | Yes (Chrome Web Speech for live speech; samples and typing need no mic) |
| Kiosk civic offers | Scheme check: Ayushman Vay Vandana (70+), PM-JAY, Tamil Nadu CMCHIS, worded as "may be eligible, check at 14555" and "covers admission, not OPD visits". Spoken grievance with a completeness checklist, reference such as `OPD-GRV-2026-000123`, and a printable filing | Yes (English draft wording improves with a key) |
| Doctor `/doctor/:dept` | Queue, **Call next**, one-screen English summary with `RED FLAGS` header and a play button per line, prescription builder, agent trace | Yes |
| Doctor consult mode | Patient speech to English captions; doctor speech spoken in the patient's language | Free-form translation needs a key; without one it shows **"Translation key not set"** and offers template phrases |
| Desk `/desk` | Red-flag alert cards with an alarm, all-department queue with review flags, grievances, agent trace | Yes |
| Board `/board` | Waiting-hall display; token calls announced in Tamil, Hindi and English | Yes (Piper voices, or browser voices) |
| API | `GET /api/status` shows which provider serves each capability; a missing key returns HTTP 503 `key_not_set`, never a crash | Yes |

The 8 OPDs: General Medicine (Room 1), Paediatrics (2), ENT (3), Dental (4), Eye (5), Dermatology (6), Orthopaedics (7), Obstetrics and Gynaecology (8). Emergencies go to Counter 1.

## Who it is for

<img src="docs/deck/visuals/ageing.svg" alt="Indians aged 60 or over: about 149 million in 2022, a projected 347 million in 2050 (UNFPA and IIPS, India Ageing Report 2023)" width="420">

| Who | Why it matters |
|---|---|
| **Patients** | Older people first: about 149 million Indians are 60 or over, rising to about 347 million by 2050 (UNFPA India Ageing Report 2023). Also migrant workers who need care in another state's language. |
| **Doctors** | A pre-filled English summary saves minutes in consultations measured at 1.5–2.3 minutes in Indian primary care (BMJ Open 2017), and the patient's own words back each line. |
| **OPD staff** | Fewer wrong-department visits, red-flag cards with an alarm, review flags when routing is unsure, and a grievance desk. One Chennai medical college reported about 23,000 OPD visits a day (NIRF 2025 submission, secondary report). |
| **Hospital administration** | A consent-first, self-hosted tool that runs with no paid keys, fits existing rails such as ABHA Scan & Share OPD tokens (over 23 crore tokens by mid-2026, secondary report), and supports the grievance mechanism required by the Patient Rights Charter. |

## Dependencies and risks

![Fallback chains: speech to text, text to speech and the language model each fall back to a keyless option](docs/deck/visuals/fallbacks.svg)

The core flow never depends on a paid key. Each outside service has a fallback that is already built.

| Service | Used for | If it becomes costly or stops | Our fallback |
|---|---|---|---|
| **Sarvam AI** (optional key) | Indic speech to text, text to speech, translation, LLM | Price rise, rate limits, outage | Chrome speech recognition, offline Piper voices, browser voices, rules; typed input and samples |
| **Gemini / OpenAI** (optional keys) | Extra extraction, second-opinion routing, translation, grievance wording | Price rise, API change, outage | Rules lexicon and templates run the whole flow; providers sit behind one swappable interface; 4 s timeout per call |
| **Chrome Web Speech API** (keyless) | Live speech input without a key | Chrome changes it, no internet (Chrome sends audio to Google's service) | **Type instead**, scripted samples, Sarvam STT with a key |
| **Piper voices** (offline, bundled) | Tamil and Hindi speech with no key | The Hindi voice is CC BY-NC-SA 4.0 (non-commercial) | Browser voices; swap in a commercially licensed or keyed voice |
| **Hugging Face** (voice download at build) | Fetching Piper voices from `rhasspy/piper-voices` | Download fails or files move | The download step is allowed to fail, so the build still succeeds and speech falls back to browser voices; skip it with `--build-arg PIPER_VOICES=""` |
| **Government systems** (ABHA, PM-JAY, CMCHIS, grievance portals) | Eligibility rules and helplines | APIs need onboarding | Mock connectors today with source-linked rules; nothing is sent to any government system |

Other risks: speech errors on elderly and dialect voices (mitigated by read-back, one-word correction and review flags); clinical liability (no diagnosis, the doctor approves, rules own safety); privacy law (consent first, no Aadhaar, local storage; most DPDP Rules obligations apply from May 2027, per secondary reports); scheme rules changing (rules are versioned in code). We have not yet measured cost per visit.

## Launch plan

![Launch timeline: Pilot months 0-3, Expand 3-9, Integrate 6-12, then Sustain](docs/deck/visuals/timeline.svg)

From the [deck](docs/deck/DECK.md). Each stage starts only after the previous stage's safety review.

| Stage | When | What |
|---|---|---|
| **Validate** | Weeks 1–2 | Native-speaker review of every Tamil and Hindi prompt and red-flag trigger; 20+ recorded red-flag phrases (target: no misses); 3–5 elders finish intake with consent; a 30-phrase gold set for medicine instructions. Publish results, including failures. |
| **Pilot** | Months 0–3 | One government-hospital OPD in Madurai or Chennai, General Medicine and ENT, a supervised kiosk lane at the token desk. Measure completion rate, corrections, red flags escalated and teach-back pass rate. |
| **Expand** | Months 3–9 | Hindi for migrant clinics in Chennai, a WhatsApp voice-note channel for pre-registration, clinical language review for all 8 OPDs. |
| **Integrate** | Months 6–12 | Tokens tied to ABHA Scan & Share and the hospital HMIS where approved; real scheme and grievance connectors. |
| **Sustain** | After the pilot | Per-OPD subscription paid by state health departments, with an open core so hospitals can self-host on the keyless stack. |

The full safety plan (clinician sign-off, regression corpus, pilot metrics) is in [docs/CLINICAL_SAFETY_ROADMAP.md](docs/CLINICAL_SAFETY_ROADMAP.md).

---

## Optional API keys

The judged mode is **no keys**. Keys only add better speech and wording.

```bash
cp .env.example .env     # then replace only the keys you have
docker compose up
```

| Variable | What it unlocks |
|---|---|
| `SARVAM_API_KEY` | Sarvam speech to text, Sarvam voices, translation (first choice), and Sarvam as an LLM |
| `GEMINI_API_KEY` | Gemini as the LLM (first choice in `auto`) and translation |
| `OPENAI_API_KEY` | OpenAI as the LLM and translation |
| `LLM_PROVIDER` | `auto` (Gemini, then OpenAI, then Sarvam, then rules), `gemini`, `openai`, `sarvam` or `rules` |
| `DATA_DIR` | Where SQLite and clips live (default `/data`, a Docker volume) |
| `PORT` | Port for local runs outside Docker; inside Docker the app always listens on 8000 |
| `HOST_PORT` | Host port for `docker compose` (default 8000) |

Values in `.env.example` are placeholders; anything still starting with `your-` counts as "not set". **Never commit a real key** (`.env` is git-ignored). The home banner and `GET /api/status` show what is live.

## Tech stack

- **Backend:** Python 3.12, FastAPI, Uvicorn, Pydantic, httpx, SQLite, Piper TTS on onnxruntime (CPU).
- **Frontend:** React, TypeScript, Vite, Tailwind CSS, React Router, Motion.
- **Speech:** Chrome Web Speech API and `speechSynthesis` with no key; Sarvam with a key; Piper offline voices bundled.
- **Packaging:** one multi-stage Dockerfile (frontend build, voice download, slim runtime), one service in `docker-compose.yml`, a health check on `/api/health`.

## Repository map

```text
opd-setu/
├── docker-compose.yml        one service, port ${HOST_PORT:-8000}, /data volume
├── Dockerfile                frontend build, Piper voices (best effort), Python runtime
├── .env.example              every variable, placeholders only
├── backend/
│   ├── app/
│   │   ├── main.py           FastAPI app; serves the built frontend at /
│   │   ├── orchestrator/     engine.py stage machine, trace.py agent trace
│   │   ├── agents/           intake, redflags, followup, triage, summary, interpreter, teachback, civic
│   │   ├── clinical/         red-flag table, lexicons, follow-ups, departments, ta/hi/en prompts
│   │   ├── providers/        Sarvam, Gemini, OpenAI, Piper, rules, runtime registry
│   │   ├── api/              REST routers and the /ws/hospital WebSocket
│   │   ├── samples.py        scripted patients: paati, toothache_hi, chestpain_ta
│   │   └── privacy.py        Aadhaar and OTP scrubbing
│   ├── scripts/              Piper voice download used at build
│   └── tests/                pytest, no network needed
├── frontend/src/
│   ├── pages/                Home, Kiosk, Doctor, Desk, Board
│   ├── components/           kiosk screens, staff UI, trace panel, status banner
│   └── lib/                  typed API client, speech, WebSocket
└── docs/
    ├── ARCHITECTURE.md       build contract and API
    ├── CLINICAL_RULES.md     red flags, routing, follow-ups, teach-back
    ├── CLINICAL_SAFETY_ROADMAP.md  sign-off, regression corpus, pilot metrics
    ├── VIDEO_SCRIPT.md       walkthrough script
    ├── deck/                 DECK.md and OPD_Setu_deck.pdf
    └── research/             clinical and civic evidence, voice stack research
```

## Running the tests

```bash
docker compose run --rm app pytest -q        # backend tests inside the image, no network needed
```

Local development (optional):

```bash
# Backend (Python 3.12), from backend/
pip install -r requirements.txt
python -m app                 # http://127.0.0.1:8000
pytest -q

# Frontend, from frontend/ (proxies /api and /ws to :8000)
npm install
npm run dev                   # http://localhost:5173
npm run typecheck
```

## Safety, privacy and limitations

- **Does not diagnose or prescribe.** The kiosk says so at the start. This is a research prototype, **not a medical device**.
- **Consent first.** The kiosk asks for spoken consent before recording; if the patient declines, the transcript is cleared and nothing is kept. Saying "stop" during intake deletes the answers. The emergency path does not wait for consent.
- **No Aadhaar, no OTP.** The app never asks for either. If a patient says or types a 12-digit number (optionally grouped 4-4-4 with spaces or hyphens), it is replaced with `[ID number removed]`; a 4–8 digit number that follows the word "OTP" (English, Tamil or Hindi script) is replaced with `[OTP removed]`. This happens before a kiosk turn is stored, summarised or traced, and on grievance text. Recorded audio clips are not altered. See [backend/app/privacy.py](backend/app/privacy.py).
- **Where data lives.** Transcripts, summaries and recorded clips stay in the local `/data` Docker volume. They are kept until you run `docker compose down -v`; there is no automatic deletion yet. Nothing leaves the machine unless you set a provider key, in which case that call's text or audio goes to that provider. In keyless mode, Chrome's speech recognition sends audio to Google's service.
- **Tamil and Hindi wording needs native-speaker and clinician review.** Prompts and red-flag phrases were drafted from public phrasebooks and protocols; drafts are marked `# needs native review` in the code.
- **Browser speech recognition needs Chrome and an internet connection.** Offline, use the scripted samples or **Type instead**.
- **The Piper Hindi voice (`hi_IN-priyamvada-medium`) is non-commercial** (CC BY-NC-SA 4.0). Replace it for any commercial use.
- **No pilot yet, no accuracy claim.** We have not measured speech accuracy on elderly Tamil speakers.
- **Mock connectors.** Scheme eligibility, ABHA and the grievance register use real published rules but are not connected to government systems.

## Built during the hackathon

All OPD Setu code in this repository was written during the Scaler x Wispr Flow "India Runs on Voice" hackathon. The first commit is dated 28 November 2026, and the [commit history](https://github.com/Kanhaiya76618/opd-setu/commits/main) shows the timeline. Submission deadline: 30 November 2026, 23:59 IST. We used AI coding tools, **Claude Code** and **Codex**, during development.

### Built with Wispr Flow

<!-- TODO(team): add Wispr Flow Insights screenshot and a one-line honest description of how Flow was used -->

## Credits and licence

- **Code:** OPD Setu source code is released under the [MIT License](LICENSE). Bundled voices and third-party libraries keep their own licences.
- **Voices:** Piper TTS engine (GPL-3.0, used as a Python library). Voices from [rhasspy/piper-voices](https://huggingface.co/rhasspy/piper-voices), downloaded at image build: `ta_IN-google-medium` (dataset CC BY-SA 4.0) and `hi_IN-priyamvada-medium` (CC BY-NC-SA 4.0, non-commercial).
- **Libraries:** FastAPI, Uvicorn, Pydantic, httpx, python-multipart, onnxruntime, pytest, React, React Router, Motion, Vite, Tailwind CSS, TypeScript, each under its own licence.
- **Optional services:** Sarvam AI, Google Gemini and OpenAI, used only when you supply a key, under their own terms.
- **Research sources:** Tamil and Hindi lay wording draws on the Sri Balaji Vidyapeeth *Multi Lingual Medical Vocabulary* phrasebook. Red-flag rules draw on the AIIMS Triage Protocol, WHO IMCI and ETAT, and ICMR Standard Treatment Workflows. Population and language figures come from the UNFPA India Ageing Report 2023 and Census of India 2011. Every source, with links and [secondary] labels where a figure came from a summary, is in [docs/research/clinical_civic_evidence.md](docs/research/clinical_civic_evidence.md).
