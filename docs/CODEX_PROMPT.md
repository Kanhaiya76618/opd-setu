You are a senior Python engineer joining a hackathon team mid-build. Project: **OPD Setu**, a voice-first web app for Indian government hospital outpatient departments (OPDs). Older patients speak Tamil or Hindi. The app takes their symptoms by voice, stops emergencies, routes them to the right specialty OPD with a token, gives the doctor an English summary, and checks by voice that they understood their prescription. Repo: `~/opd-setu` (FastAPI backend in `backend/`, React frontend in `frontend/`, one Docker container). **Hard deadline: 30 Nov 2026, 23:59 IST.** Work fast, but get it right: this is the clinical core of the product.

## Read first (in this order)
1. `docs/ARCHITECTURE.md`: the contract. §2 core flow, §3 principles, §6 models, §7 agent signatures.
2. `docs/research/clinical_civic_evidence.md`: §1a red flags, §1b routing order, §1c intake questions, §6 design rules. Cite its sources.
3. `backend/app/models.py` (`Intake`, `IntakeDelta`, `Question`, `RedFlag`, `Triage`, `PlanItem`, `TeachBack`, `DoctorSummary`), `backend/app/orchestrator/trace.py` (`AgentContext`, `ctx.trace(...)`), `backend/app/providers/base.py` and `registry.py` (`ctx.providers.llm()` returns an `LLMProvider` or `None`; use `complete_json(...)` with a 4 s timeout).
4. The stub files you will replace. Each docstring states the exact job.

## Coordination rules (important: other AI agents are editing this repo at the same time)
- You OWN and may edit ONLY:
  - `backend/app/clinical/departments.py`, `lexicon.py`, `redflags_data.py`, `followups.py`, `prompts.py`
  - `backend/app/agents/intake.py`, `redflags.py`, `triage.py`, `followup.py`, `summary.py`, `teachback.py`
  - new files `backend/tests/test_clinical_*.py`
  - new docs `docs/CLINICAL_RULES.md`, `docs/deck/DECK.md`, `docs/VIDEO_SCRIPT.md`
- Do NOT edit anything else: not `models.py`, `engine.py`, `api/`, `providers/` or `frontend/`. If you need a model change, write it under "Requests" in your final summary.
- Keep the §7 function signatures exactly. The orchestrator calls them.
- Commit only your own paths: `git add <your files>` (never `git add -A` or `git add .`). Use messages like `feat(clinical): ...`. Do not push.

## Task 1 (MAIN, do this first): the clinical brain
Principle: **"Agents listen and propose. Rules decide. The doctor approves."** Safety decisions are rules-only. An LLM may add information but may never clear a red flag or override a routing rule silently. Every function calls `ctx.trace(agent, action, input_summary, output_summary, provider, decided_by, latency_ms)`.

1. `clinical/departments.py`: 8 departments with id, `name_en`, `name_ta`, `name_hi`, token prefix and room: general GM/Room 1, paeds PD/Room 2, ent EN/Room 3, dental DN/Room 4, eye EY/Room 5, derm DR/Room 6, ortho OR/Room 7, obg OG/Room 8; Emergency → Counter 1. Add `PAEDS_AGE_CUTOFF = 12`.
2. `clinical/lexicon.py`: ≥40 symptom concepts across the 8 departments. Each concept has synonyms in English, Tamil script, Hindi Devanagari AND romanised Tanglish/Hinglish as people really speak (kaaichal/kaichal/காய்ச்சல், bukhar/बुखार, pal vali/பல் வலி, daant dard, arippu, khujli, kaadhu vali, kaan dard, kann sivappu, aankh laal, mutti vali, ghutne mein dard, mudhugu vali, kamar dard...). Also:
   - number words (ta onnu…pathu, hi ek…das) and duration units (naal/vaaram/maasam, din/hafta/mahina); "naalu naal" = 4, "rendu vaaram" = 14
   - severity words
   - yes/no words (aamaa/sari/illa, haan/nahi)
   - teach-back words: time of day (kaalai/madhiyam/iravu, subah/dopahar/raat) and food (saappaattukku munnaadi/appuram, khaane se pehle/baad)
   - common medicines (sugar maathirai, BP tablet, metformin, amlodipine) and allergy phrases
   Normalise text (lowercase, strip punctuation, NFC) and use tolerant matching (simple fuzzy match for romanised spellings).
3. `clinical/redflags_data.py` + `agents/redflags.py` (rules ONLY):
   - adult flags from the AIIMS Triage Protocol (voice-detectable tier), pregnancy flags (ICMR), child danger signs (WHO), plus suicidal talk and severe allergic reaction, as in research §1a
   - each flag has `code`, `label_en`, `label_ta`, `label_hi`, `source`, and ta/hi/en/romanised trigger phrases
   - mark every phrase the research labels [draft] with `# needs native review`
   - red flags run on every utterance, including at the consent stage
4. `clinical/followups.py` + `agents/followup.py`:
   - deterministic follow-ups, max 5 per session: duration, severity 1–5, current medicines, allergies (always ask these two), plus specialty questions per research §1c
   - ambiguous words (Hindi "ghabrahat", Tamil "mayakkam") trigger fixed clarifying questions before routing
   - skip anything already answered; return `Question` with a `Prompt` in the session language
5. `agents/intake.py`:
   - rules extraction from one utterance into `IntakeDelta`: symptoms, body site, duration_days, severity, medicines, allergies, pregnancy, age/age_group, and name when the stage asks for it
   - handle corrections ("illa, naalu naal" → duration 4)
   - if `ctx.providers.llm()` exists, ask for the same fields as strict JSON (4 s timeout) and merge: rules win on confidently parsed numbers, and rule-found symptoms are never dropped; any LLM failure gives the rules-only result
   - set `decided_by` to "rules", "llm" or "rules+llm"
6. `agents/triage.py`, routing order from research §1b:
   - red flag → no OPD (the engine shows Emergency)
   - pregnancy-related → obg
   - age < cutoff → paeds, unless the complaint is clearly dental, eye or ENT
   - specialty keywords → that OPD
   - otherwise general
   - confidence < 0.55, or LLM disagreement → general with `needs_review=True`
   - reasons must name the matched words
7. `agents/summary.py`: an English one-screen doctor summary from Intake + Triage (template; optional LLM polish with timeout). Keep a mapping from each fact to the transcript turn it came from, and put it in `extra["fact_turns"] = {field: turn_index}`. The engine maps turns to audio clips.
8. `agents/teachback.py`:
   - `instructions(plan, lang)` → (native, English) from templates, e.g. ta "Metformin maathirai: kaalaiyum iravum, saappaattukku appuram, 30 naal."
   - `check(answer, plan, lang)` → parse the spoken answer for times of day and before/after food; pass, or list concrete mismatches ("said night only, plan is morning + night")
9. `clinical/prompts.py`: every patient-facing template in ta, hi, en. Stages: consent (mentions recording and "does not diagnose or prescribe"), name, complaint, each follow-up, read-back built from Intake, emergency ("Go to Counter 1 now"), token announcement ("Token DN-012, Dental, Room 4", in all 3 languages for the waiting-hall board), civic offer, teach-back question. Keep the Tamil simple and spoken-style. Add a header comment that a native speaker must review it.
10. Tests (`backend/tests/test_clinical_*.py`, no network, LLM = None plus one fake LLM). These cases must pass:
    - Tamil fever + dizziness + "sugar maathirai", corrected to "illa, naalu naal" → general, duration 4, medicine metformin/sugar tablet
    - "pal vali, eeru veengirukku" → dental
    - "udambu ellam arippu" → derm
    - "kaan mein dard" → ent
    - "aankh se dhundla dikhta hai" → eye
    - Hindi "gir gaya, ghutne mein dard" → ortho
    - 6-year-old with cough and fever → paeds
    - 6-year-old with toothache → dental
    - pregnant with bleeding → red flag
    - "nenju vali, moochu vaangala" (chest pain, breathless) → red flags, no department
    - "ghabrahat ho rahi hai" → a clarifying follow-up, not a guess
    - teach-back pass and fail in Tamil and Hindi
    - a fake LLM that tries to clear a red flag → the flag stays
    Run: `cd backend && python3.12 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt && pytest -q` (or `uv run --with-requirements requirements.txt pytest -q`). All tests in the repo must still pass.

**Done when:** all clinical tests pass, no `NotImplementedError` is left in your files, and you've committed with clear messages.

## Task 2: `docs/CLINICAL_RULES.md`
A short, judge-readable page covering:
- the red-flag table (flag, example phrases, source)
- the routing order
- follow-up questions per specialty
- teach-back logic
- what the LLM may and may not do
- the safety line: "OPD Setu does not diagnose or prescribe. Research prototype, not a medical device."
- which phrases need native-speaker review

## Task 3: deck and video drafts (text only)
1. `docs/deck/DECK.md`: 10–12 slides of text, using `docs/research/winner_features_for_opd_setu.md` (positioning and deck outline) and `docs/research/round2_rules.md`. The judges read only the text, and these four sections are REQUIRED:
   - problem and solution
   - who it is for (with numbers)
   - what it depends on, and the risks if those services get costly or stop (Sarvam, Gemini/OpenAI, browser speech; and our fallbacks: Piper offline voices, rules engine, no-key mode)
   - the launch plan (pilot one Madurai or Chennai government hospital OPD, then the ABHA Scan & Share tie-in)
   Also include the architecture ("Agents listen and propose. Rules decide. The doctor approves."), the safety slide and the ask.
2. `docs/VIDEO_SCRIPT.md`: a ≤3:00 YouTube walkthrough, beat by beat with timestamps. Open on Paati speaking Tamil, hearing the read-back, correcting "illa, naalu naal", and getting a spoken Tamil token. Then cover:
   - the red-flag interrupt
   - the doctor summary with ▶ clips of her own words
   - teach-back
   - the waiting-hall board announcing in Tamil, Hindi and English
   - the grievance with a reference number
   - the agent trace
   - a 10-second clip of building with Wispr Flow
   - `docker compose up`

Final message: what you finished, test output, commits made, and any "Requests" for other files.
