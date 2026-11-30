# OPD Setu — Architecture & Build Contract

> Voice-first bridge between Indian government hospital OPDs and patients who speak Tamil or Hindi.
> Theme: **Healthcare access** (with a civic-services layer). Hackathon: Scaler × Wispr Flow "India Runs on Voice", Round 2 (submit by 30 Nov 2026, 23:59 IST).
> This file is the **contract** every contributor (human or AI agent) builds against. Change it first, then the code.

## 1. Hard constraints (from the Round 2 rules)

1. `docker compose up` from a fresh clone must start the app with **no `.env` file and no API keys**, and `http://localhost:8000/` must show the app (not a default page).
2. Features that need a key show a clear **"key not set"** state; the core voice flow must still work without keys.
3. `.env.example` lists every variable with placeholder values. Never commit real keys.
4. All code is written during the hackathon (no starter templates beyond tool scaffolds).
5. Multi-arch: must work on Apple Silicon and x86 (no `platform:` pins). LF line endings everywhere (`.gitattributes`).
6. The microphone only works on `localhost` or HTTPS — README tells judges to open `http://localhost:8000`.
7. The product never diagnoses. Safety copy: "OPD Setu does not diagnose. It helps you reach the right doctor and understand their advice."

## 2. The core flow (what the demo shows end to end)

1. **Kiosk (patient, Tamil/Hindi/English)**: tap language or say it → spoken consent ("sari"/"haan") → name → free description of the problem → up to 5 deterministic follow-up questions (duration, severity, medicines, allergies, specialty-specific) → **read-back** in the patient's language, patient confirms or corrects by voice.
2. **Red-flag gate (rules only)**: chest pain, breathlessness, unconsciousness, heavy bleeding, stroke signs, seizure, pregnancy bleeding, child danger signs → **Emergency screen** ("go to counter 1 now") + `redflag.alert` to the desk. Never routed to an OPD queue.
3. **Specialty routing**: rules lexicon (+ LLM when a key is set) → one of 8 departments with a confidence and reasons. Low confidence or rule/LLM disagreement → General Medicine + `needs_review` flag on the desk.
4. **Token**: `DN-012 → Dental, Room 4`, spoken and shown; the waiting-hall board announces it in Tamil, Hindi and English when the doctor calls.
5. **Civic offers** (while waiting): scheme check (PM-JAY / CMCHIS-style eligibility questions, mock lookup), ABHA info, and **voice feedback/grievance** with a completeness checklist so it cannot be closed for "insufficient information".
6. **Doctor console (English)**: department queue → one-screen English summary (complaint, duration, severity, meds, allergies, flags, original transcript) → **consult mode**: patient speech → English captions; doctor speech → spoken in patient's language (needs a key for free-form translation; otherwise "key not set" + template phrases).
7. **Prescription → teach-back**: doctor enters plan items (medicine, dose, timing morning/noon/night, before/after food, days) → instructions generated in patient's language from templates → patient is asked "when will you take this tablet?" → spoken answer parsed by rules → pass, or re-explain slowly and flag to the doctor.
8. **Agent trace panel**: every agent step (agent, decision, provider, rules-vs-LLM, latency) is visible — this is the "AI orchestration" story.

**Positioning line:** "Agents listen and propose. Rules decide. The doctor approves."
Lead the demo with what happens *before and after* the consultation (routing, red-flag stop, evidence-backed summary, finished paperwork) — two-way interpretation and teach-back already exist in rival entries, so they are supporting features, not the headline.

### Differentiators (must ship)
- **Patient's own words as evidence**: the kiosk records each answer with `MediaRecorder` alongside speech recognition and uploads it (`POST /api/sessions/{id}/audio`); every line of the doctor summary has a ▶ button that plays the clip it came from.
- **Red-flag handoff card**: emergency path produces a 3-line staff card (what, since when, which flag, age) pushed to the desk and board with an alarm tone.
- **"Try Paati's visit"**: one-click scripted Tamil patient (age 72, fever + diabetes follow-up, one correction "illa, naalu naal") that runs the whole flow with no mic, using TTS for her voice — so judges see everything even without Chrome speech.
- **Civic tasks completed, not just answered**: eligibility for *Ayushman Vay Vandana* (everyone 70+, no income test, ₹5 lakh/yr), *PM-JAY* and *CMCHIS* (TN; income < ₹1.2 lakh + ration card) — framed honestly as "covers admission, not OPD visits"; grievance drafting with a completeness checklist, ending in a printable filing (HTML print view with reference number) and a desk record.
- **Multilingual waiting-hall board**: token calls announced in Tamil, Hindi and English with TTS.

## 3. System design

```
Browser (React SPA)                          FastAPI (single container, port 8000)
 ├─ /kiosk      patient voice UI  ──REST──▶  /api/sessions/*  ──▶ Orchestrator (state machine)
 ├─ /doctor     department console            /api/consult/*         ├─ IntakeAgent     (rules ⊕ LLM)
 ├─ /desk       hospital/civic desk           /api/civic/*           ├─ RedFlagGate     (rules ONLY)
 ├─ /board      waiting-hall display ◀─WS──  /ws/hospital           ├─ TriageAgent     (rules ⊕ LLM, disagreement → review)
 └─ speech.ts   Web Speech STT/TTS            /api/stt, /api/tts     ├─ FollowUpPlanner (rules)
                (fallback when no key)        /api/status            ├─ SummaryAgent    (template ⊕ LLM)
                                                                     ├─ InterpreterAgent(key required)
                                                                     ├─ TeachBackAgent  (rules)
                                                                     └─ CivicAgent      (rules ⊕ LLM)
                                              Providers: Sarvam (STT/TTS/translate/LLM), Gemini, OpenAI, Rules
                                              SQLite (/data/opd_setu.db), Trace log
```

Principles:
- **Deterministic orchestrator, probabilistic helpers.** Plain code owns the stage machine, red flags, follow-up order, number/duration normalisation and teach-back pass/fail. LLMs only extract, phrase and translate, and every LLM call has a timeout (4 s) and a rules fallback.
- **Safety-critical decisions are rules-only** (red flags). LLM can add flags, never remove them.
- **Every step leaves a TraceEvent.**
- **Provider selection at runtime** from env: `SARVAM_API_KEY`, `GEMINI_API_KEY`, `OPENAI_API_KEY`. None set → STT in the browser (Web Speech API, Chrome, `http://localhost`, needs internet), rules for understanding, templates for language output.
- **TTS chain: Sarvam → Piper → browser.** Chrome ships no Tamil voice, so the image bundles offline Piper voices (`ta_IN-google-medium`, a Hindi voice; ~140 MB, CPU) downloaded at image build from the ungated `rhasspy/piper-voices` repo. The download step must not fail the build (`|| true`); if voices are missing, `/api/tts` returns 503 and the browser `speechSynthesis` fallback is used. `/api/status` reports `tts: "sarvam" | "piper" | "browser"`.
- **Sarvam endpoints (verified 28 Nov):** STT `POST /speech-to-text` (`saaras:v4`); TTS `POST /text-to-speech` (`language_code`, `speaker`, `model` `bulbul:v3` for a female Tamil voice e.g. `ishita`; returns `{audios:[base64]}`; ≤2,500 chars); translate `POST /translate` (`mayura:v1`); LLM `POST /v1/chat/completions` (`sarvam-105b-conversations`, set `reasoning_effort` explicitly). Header `api-subscription-key`. Details: [`docs/research/voice_stack_apis.md`](research/voice_stack_apis.md).

## 4. Repository layout

```
docker-compose.yml  Dockerfile  .env.example  .gitattributes  .dockerignore  README.md
backend/
  requirements.txt
  app/
    main.py            FastAPI app, mounts /api, /ws, serves frontend/dist at /
    config.py          Settings from env (all optional)
    db.py              SQLite (sqlite3 or SQLModel), auto-create tables on startup
    models.py          Pydantic models (section 6)
    api/               routers: sessions.py, consult.py, civic.py, queue.py, speech.py, status.py, ws.py
    orchestrator/      engine.py (stage machine), trace.py
    agents/            intake.py, redflags.py, triage.py, followup.py, summary.py, interpreter.py, teachback.py, civic.py
    clinical/          departments.py, lexicon.py (ta/hi/en incl. romanised), redflags_data.py, followups.py, prompts.py (ta/hi/en templates)
    providers/         base.py, sarvam.py, gemini.py, openai_llm.py, rules.py, registry.py
  tests/               pytest, no network
frontend/
  package.json  vite.config.ts  index.html
  src/
    main.tsx  App.tsx  router
    lib/api.ts         typed client for section 5 (single source for frontend)
    lib/speech.ts      STT: server (/api/stt) if status says sarvam, else Web Speech; TTS: /api/tts else speechSynthesis
    lib/ws.ts          hospital WebSocket hook
    pages/Kiosk/  pages/Doctor/  pages/Desk/  pages/Board/  pages/Home.tsx
    components/        HoldToTalk, StatusBanner, TracePanel, TokenCard, LanguagePicker ...
```

## 5. HTTP / WS API

All JSON. Errors: `{"error": "<code>", "message": "..."}`; missing key → HTTP 503 `{"error":"key_not_set","service":"translate"}`.

**Auth (30 Nov).** Patients: mobile number + name, no OTP and no Aadhaar, ever; header `X-Patient-Token` (30 days). Staff: shared PIN (`STAFF_PIN`, default `2468`); header `X-Staff-Token` (12 h). Routes marked **[staff]** return 401 `{"error":"staff_login_required"}` without a valid staff token. Everything else stays open (kiosk guests, samples and judges need no login).

| Method & path | Body → Response |
|---|---|
| `GET /api/health` | → `{"ok": true}` |
| `GET /api/status` | → `{"providers":{"stt":"sarvam"\|"browser","tts":"sarvam"\|"piper"\|"browser","translate":"sarvam"\|"gemini"\|"openai"\|"none","llm":"gemini"\|"openai"\|"sarvam"\|"rules"},"keys":{"sarvam":bool,"gemini":bool,"openai":bool},"version":str}` |
| `POST /api/patients/login` | `{"mobile":"9876543210"\|"+919876543210","name":str}` → `{"patient": Patient, "token": str}`; same mobile = same patient; 422 `invalid_mobile` |
| `GET /api/patients/me` | header `X-Patient-Token` → `{"patient": Patient, "visits": Visit[]}` newest first; 401 `patient_login_required` |
| `POST /api/patients/logout` | header `X-Patient-Token`, no body → `{"ok": true}` |
| `POST /api/staff/login` | `{"pin": str}` → `{"token", "expires_at"}`; wrong PIN → 401 `invalid_pin` (429 after repeated failures) |
| `POST /api/sessions` | `{"language":"ta"\|"hi"\|"en","channel":"kiosk"}` → `Session`. With a valid `X-Patient-Token`: linked to the patient, `intake.name` filled, consent goes straight to `complaint` |
| `GET /api/sessions/{id}` | → `Session` |
| `POST /api/sessions/{id}/utterance` | `{"text":str, "source":"browser_stt"\|"server_stt"\|"typed"\|"sample", "confidence"?: 0..1}` → `TurnResult` (confidence < 0.6 makes a danger-question answer "unclear") |
| `POST /api/stt` | multipart `file`, `language` → `{"text":str,"provider":"sarvam"}` or 503 key_not_set |
| `POST /api/tts` | `{"text":str,"language":"ta"\|"hi"\|"en"}` → `audio/wav` or 503 key_not_set |
| `GET /api/queue?department=dental` | → `QueueItem[]` (all departments if omitted; `patient_name` is initials, "A. D.", and `summary_en` is null, unless `X-Staff-Token`) |
| `POST /api/queue/{token}/call` **[staff]** | → `QueueItem` (status `called`; emits `token.called`) |
| `GET /api/patients/{session_id}/summary` **[staff]** | → `DoctorSummary` |
| `POST /api/consult/{session_id}/interpret` **[staff]** | `{"text":str,"from_lang":"ta"\|"hi"\|"en","to_lang":...}` → `{"text":str,"provider":str}` or 503 |
| `POST /api/consult/{session_id}/plan` **[staff]** | `{"items": PlanItem[]}` → `{"instructions_native":str,"instructions_en":str}`; moves session to `teachback` |
| `POST /api/civic/eligibility` | `{"session_id":str?, "answers":{...}}` → `EligibilityResult` |
| `POST /api/civic/grievance` | `{"session_id":str?, "text":str, "language":...}` → `Grievance` |
| `GET /api/civic/grievances` **[staff]** | → `Grievance[]` |
| `GET /api/trace?session_id=` | → `TraceEvent[]` (without `session_id`: **[staff]**) |
| `GET /api/alerts` **[staff]** | → alert payloads, newest first (see `redflag.alert` below, plus `mobile_masked`, `transcript_native`, `ack_at`) |
| `POST /api/alerts/{session_id}/ack` **[staff]** | → that alert with `ack_at` set |
| `POST /api/sessions/{id}/audio` | multipart `file` (webm/ogg/wav), `turn` (int) → `{"clip_id":str}`; stored under DATA_DIR/clips |
| `GET /api/clips/{clip_id}` | → audio bytes |
| `GET /api/samples` | → `[{"id","language","label","utterances":[str]}]` scripted demo patients (works with no mic) |
| `WS /ws/hospital` | server → `{"type":"queue.updated"\|"token.called"\|"redflag.alert"\|"grievance.created"\|"trace", "data":{...}}` |

## 6. Data models (Pydantic, mirrored in `frontend/src/lib/api.ts`)

```
Language = "ta" | "hi" | "en"
Stage = "consent" | "name" | "complaint" | "followups" | "readback" | "emergency" | "token"
      | "civic" | "waiting" | "consult" | "teachback" | "done"
DepartmentId = "general" | "dental" | "derm" | "ent" | "eye" | "ortho" | "paeds" | "obg"

Prompt   { text_native, text_en, expects: "speech"|"yes_no"|"choice"|"none", choices?: string[] }
Intake   { name?, age?, age_group?: "child"|"adult"|"elder", complaint_text?, symptoms: string[], body_site?,
           duration_days?: number, severity_1to5?: number, medicines: string[], allergies: string[],
           pregnant?: bool, extra: {k: v}, transcript_native: string[] }
RedFlag  { code, label_en, label_native, matched: string }
Triage   { department: DepartmentId, confidence: number, reasons: string[], decided_by: "rules"|"llm"|"rules+llm",
           needs_review: bool, red_flags: RedFlag[] }
Token    { token: "DN-012", department, room, status: "waiting"|"called"|"done", created_at }
PlanItem { medicine, dose, morning: bool, noon: bool, night: bool, food: "before"|"after"|"any", days: number }
TeachBack{ passed: bool, attempts: number, mismatches: string[] }
Session  { id, language, stage, prompt: Prompt, intake: Intake, triage?: Triage, token?: Token,
           plan: PlanItem[], instructions_native?, teachback?: TeachBack, emergency_ref?: "EM-20261130-007",
           created_at, updated_at }
TurnResult { session: Session, transcript: string, trace: TraceEvent[] }
Patient  { id, name?, mobile_masked: "******3210", created_at }       (the full number is stored, never returned)
Visit    { session_id, created_at, stage, department?, token?, room?, red_flags: RedFlag[], emergency_ref?,
           summary_en?, instructions_native?, instructions_en?, teachback_passed?: bool }
DoctorSummary { session_id, token, department, summary_en, fields: Intake, red_flags, transcript_native: string[] }
QueueItem { token, department, room, session_id, patient_name?, status, summary_en?, needs_review, created_at }
EligibilityResult { scheme: "PM-JAY"|"CMCHIS", likely_eligible: bool|null, reasons: string[], next_steps_native, next_steps_en }
Grievance { id, session_id?, category, fields: {k: v}, missing_fields: string[], completeness: number,
            draft_en, draft_native, status: "draft"|"filed", created_at }
TraceEvent { ts, session_id?, agent, action, input_summary, output_summary, provider, decided_by, latency_ms }
```

**Contract additions (29 Nov, already used by the staff UI):**
- Evidence clips: the backend fills `Intake.extra.clips = {field: clip_id}` (fields: `complaint`, `duration`, `severity`, `medicines`, `allergies`) and `Intake.extra.clip_ids = [clip_id | null, ...]` aligned index-for-index with `Intake.transcript_native`. Uploaded clips (`POST /api/sessions/{id}/audio`, `turn` = index into `transcript_native`) are attached to the turn and to every field extracted from that turn.
- `token.called` WS payload = `QueueItem` plus `announcements: {"ta": str, "hi": str, "en": str}` (backend owns the wording, from `clinical/prompts.py`).
- `redflag.alert` WS payload = `{session_id, language, patient_name, red_flags, ts, card: {what, since, who}}`; `GET /api/alerts` returns recent alerts so the desk survives a reload.
- **30 Nov:** a red flag assigns `Session.emergency_ref` (`EM-<IST date>-<per-day number>`, persisted). The emergency prompt tells the patient to go to Counter 1, show that number, and that their details are already with the staff. Stored alerts (`GET /api/alerts`) = `{session_id, emergency_ref, language, patient_name, age, mobile_masked?, red_flags, card, counter, transcript_native, ts, ack_at}`; the open `redflag.alert` WS broadcast carries the same minus `mobile_masked` and `transcript_native` (no phone numbers on the socket).
- **30 Nov (live regression):** age is set only from a confident parse ("उम्र एक बीस साल" = 21; ambiguous → no age); a child (< 12) only from such an age or a word like बच्चा/child/குழந்தை. Child danger questions are asked only of a confident child, phrased so yes = danger; an unclear answer is asked again once, then left for staff (`needs_review`), never flagged automatically.
- Storage: SQLite `DATA_DIR/opd_setu.db` (default `/data`, the Docker volume) and clips in `DATA_DIR/clips`. Tables are created with `CREATE TABLE IF NOT EXISTS`; new columns are added by guarded `ALTER TABLE ... ADD COLUMN`, so an existing volume keeps its rows.
- Kiosk deep link `/kiosk?sample=paati|toothache_hi|chestpain_ta` auto-runs that sample.

Departments (fixed): general → GM / Room 1, paeds → PD / Room 2, ent → EN / Room 3, dental → DN / Room 4, eye → EY / Room 5, derm → DR / Room 6, ortho → OR / Room 7, obg → OG / Room 8. Emergency → Counter 1.

## 7. Agent interfaces (backend/app/agents)

Every agent is a plain async function taking `(ctx: AgentContext, ...)` and returning a typed result; it must call `ctx.trace(...)`. `AgentContext` has `session`, `providers` (registry), `trace(agent, action, input_summary, output_summary, provider, decided_by, latency_ms)`.

- `intake.extract(ctx, text, lang) -> IntakeDelta` — rules lexicon always; if LLM available, merge LLM JSON (rules win on conflicts for numbers parsed with high confidence).
- `redflags.check(ctx, text, intake) -> list[RedFlag]` — rules only.
- `followup.next_question(ctx, intake, dept_guess, asked: list[str]) -> Question | None` — max 5.
- `triage.route(ctx, intake) -> Triage`.
- `summary.doctor_summary(ctx, session) -> DoctorSummary`.
- `interpreter.translate(ctx, text, src, tgt) -> str` — raises `KeyNotSet` when no translate/LLM provider.
- `teachback.instructions(ctx, plan, lang) -> (native, en)`; `teachback.check(ctx, answer, plan, lang) -> TeachBack`.
- `civic.eligibility(ctx, answers) -> EligibilityResult`; `civic.grievance(ctx, text, lang, session) -> Grievance`.

## 8. Environment variables (all optional)

`SARVAM_API_KEY`, `GEMINI_API_KEY`, `OPENAI_API_KEY`, `LLM_PROVIDER` (`auto`|`gemini`|`openai`|`sarvam`|`rules`, default auto), `DATA_DIR` (default `/data`), `PORT` (default 8000).

## 9. Definition of done

- Fresh clone + `docker compose up` → `http://localhost:8000` shows Home with a status banner ("Running without API keys: browser speech + rules").
- In Chrome with no keys: Tamil kiosk session completes consent → token by voice (or with the sample patient buttons), doctor console shows the English summary, teach-back passes/fails correctly, board announces the token, a grievance shows completeness.
- `pytest` passes in the container (`docker compose run --rm app pytest`).
