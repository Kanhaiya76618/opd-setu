# OPD Setu: pitch deck

Scaler x Wispr Flow "India Runs on Voice" | Theme: Healthcare access
Source for `OPD_Setu_deck.pdf` (13 slides, 16:9). Each slide: a title line, then the slide text, then speaker notes.

---

## Slide 1. Title: the voice front door of the government OPD

**OPD Setu**
Speak once in Tamil or Hindi. Reach the right doctor. Understand their advice.

- A voice-first kiosk and staff console for government-hospital outpatient departments
- Healthcare access | research prototype, not a medical device
- **Agents listen and propose. Rules decide. The doctor approves.**

Notes: One sentence to open with: "OPD Setu is what happens before and after the consultation, in the patient's own language."

---

## Slide 2. Problem and solution: the problem

**Section: Problem.** Paati can explain her illness. The system cannot hear her.

- Paati, 72, Madurai, diabetic, speaks only Tamil. The OPD forms, the doctor and the prescription are in a language she does not use.
- Only about 1 in 10 Indians reports English as a language (Census 2011). Many OPD patients are older people, or migrant workers treated in another state's language.
- The crowd is real: a Kolkata study reported a mean wait of about 99 minutes for a 6.5-minute consultation, and a Pune hospital about 59 minutes for 6.9 (both secondary reports, single sites).
- Result: wrong department, missed details, repeat queues, and a family member who loses a day's wages to translate. She leaves unsure whether a tablet goes before or after food.

Notes: Say the Kolkata and Pune figures as "single-site studies"; they show scale, not a national average.

---

## Slide 3. Problem and solution: a voice-first answer

**Section: Solution.** One spoken conversation, then a finished outcome.

**Why voice, not a form:** Paati cannot read or type in any language, but she can describe her illness in Tamil. Today she needs a relative to translate; with OPD Setu she finishes intake, routing and the medicine check by speaking.

1. **Read-back.** She speaks; Setu repeats what it heard in Tamil and takes a one-word correction ("illa, naalu naal": only the duration changes).
2. **Red-flag stop.** Chest pain, breathlessness, bleeding in pregnancy, child danger signs: intake stops, "Go to Counter 1 now", staff get a handoff card.
3. **Route and token.** One of 8 OPDs, with a spoken token such as `DN-012 / Room 4`. The waiting-hall board calls it in Tamil, Hindi and English.
4. **Doctor summary.** One English screen; each line plays her own words (when recorded with a microphone).
5. **Teach-back.** The doctor approves the prescription; Setu asks her, in Tamil, when she will take it.
6. **Paperwork.** Scheme eligibility, and a spoken grievance filed with a reference number.

Notes: Interpretation in the consult room exists too, but it is a supporting feature. Lead with what happens before and after.

---

## Slide 4. How it works

**Section: How it works.** A deterministic stage machine with probabilistic helpers.

```
kiosk voice -> consent -> name -> complaint -> follow-ups (max 5)
            -> read-back/correct -> [red-flag gate] -> route -> token
            -> civic offers while waiting -> doctor consult
            -> prescription -> teach-back -> done
```

- Plain code owns the stage order, red flags, follow-up order, number and duration parsing, and teach-back pass or fail.
- Models only extract, phrase and translate. Each model call has a 4-second timeout and a rules fallback.
- Every step writes a trace event: agent, action, provider, rules or LLM, latency. Staff can open it.
- One container, one port. `docker compose up`, no keys needed.

Notes: The trace panel is the visible proof that the multi-agent claim is real.

---

## Slide 5. Multi-agent orchestration

**Section: Orchestration.** Eight agents, three of them locked to rules.

| Agent | Job | Decided by |
|---|---|---|
| IntakeAgent | Pull symptoms, duration, medicines from speech | Rules, plus an LLM when a key is set |
| RedFlagGate | Emergency stop | **Rules only** |
| FollowUpPlanner | Next question, max 5 | Rules |
| TriageAgent | Choose 1 of 8 OPDs | Rules plus LLM; disagreement goes to General Medicine with a review flag |
| SummaryAgent | One-screen English summary with evidence | Template, plus LLM wording |
| InterpreterAgent | Consult captions and speech | Needs a key; otherwise template phrases |
| TeachBackAgent | Check she understood the dose timing | **Rules only** |
| CivicAgent | Eligibility and grievance completeness | Rules, plus LLM wording |

- An LLM can add a red flag. It can never remove one.

Notes: Compare with the 2026 Nature Medicine finding that consumer LLM triage under-triaged 52% of emergencies; that is why the stop is rules.

---

## Slide 6. Safety

**Section: Safety.** It does not diagnose. It does not prescribe.

- **Rules decide safety.** Emergency triggers follow public protocols (AIIMS Triage Protocol, WHO ETAT and IMCI danger signs, ICMR pregnancy danger signs). In 13,754 adults the ATP "Red" criteria were 96.2% sensitive for 24-hour death (Singh et al., 2022).
- **When unsure, escalate.** Low confidence goes to General Medicine with a flag for staff, never to a guess. Urgency is never lowered because a queue is long.
- **The doctor approves.** Prescription lines are the doctor's entries; patient-language instructions are templates built from them.
- **Consent and privacy.** Spoken consent before recording; declining saves nothing. Aadhaar numbers and OTPs are never requested; one said or typed anyway is replaced before the turn is stored, summarised or traced. Data stays local unless a provider key is set.
- **Honest labelling.** Research prototype, not a medical device. Under India's Telemedicine Practice Guidelines 2020, AI may assist the doctor but not counsel or prescribe, and OPD Setu stays on that side of the line.

Notes: Mention that the Tamil and Hindi wording still needs native-speaker and clinician review; we say so in the README.

---

## Slide 7. Who it is for

**Section: Who it is for.**

- **Patients:** about 149 million Indians are aged 60 or over, rising to about 347 million by 2050 (UNFPA, 2023). Add migrant workers who need care in a language that is not their own.
- **Hospital staff and doctors:** busy government OPDs. One medical college reported an average of about 23,000 OPD attendances a day (NIRF 2025 submission, secondary).
- **Buyers and sponsors:** state health departments and hospital superintendents, with NHM as the programme channel.
- **First users in the pilot:** older Tamil speakers and Hindi-speaking migrants at one Tamil Nadu government hospital, plus the registration and OPD staff who supervise the lane.
- **Existing rails it fits:** ABHA Scan & Share OPD tokens (a secondary report puts it above 23 crore tokens as of mid-2026), eSanjeevani, and the BHASHINI language stack.

Notes: Be explicit that we are not claiming national deployment. The first target is one hospital OPD.

---

## Slide 8. What it depends on, and the risks

**Section: Dependencies and risks.**

| Dependency | Used for | If it gets costly or stops | Fallback already built |
|---|---|---|---|
| Sarvam AI | Indic speech-to-text and text-to-speech (optional) | Cost, rate limits, outage | Browser speech recognition, offline Piper voices, scripted samples |
| Gemini / OpenAI / Sarvam LLM | Extraction and wording only (optional) | Price rise, API change | Rules lexicon and templates carry the full flow; provider is a swappable interface |
| Browser Web Speech API | Keyless speech input | Chrome changes or no internet | Typed input, Try-Paati samples, Sarvam STT when a key is set |
| Piper voices | Offline Tamil and Hindi speech | Hindi voice is non-commercial (CC BY-NC-SA 4.0) | Swap for a keyed or commercially licensed voice |
| Government systems (ABHA, PM-JAY, CMCHIS) | Eligibility, tokens | APIs need onboarding | Mock connectors today; rules versioned with source links |

- Core flow never depends on a paid key: a judge or hospital can run it with none.
- Other risks: speech errors on elderly and dialect voices (mitigated by read-back and flags), clinical liability (no diagnosis, doctor approval), privacy law (DPDP Act obligations phase in from 2027; consent-first design, no Aadhaar, local storage), scheme rules changing (versioned rules).

Notes: The honest cost line: we have not measured cost per visit yet; the design keeps paid calls optional.

---

## Slide 9. Differentiation

**Section: Why this is different.**

| Typical entry | OPD Setu |
|---|---|
| Interpreter or symptom chatbot: one step, one direction | The whole loop from gate to pharmacy |
| An LLM decides urgency | Rules decide; the model can add a flag, never remove one |
| Summary the doctor must trust | Summary with the patient's own recorded words behind each line (when recorded with a microphone) |
| Answers questions | Finishes tasks: token, board call, grievance reference |
| Needs keys to demo | `docker compose up`, no keys, scripted Tamil patient built in |
| Black-box AI | Visible agent trace with provider, rules or LLM, latency |

Notes: Two-way interpretation and teach-back exist in other entries too. We include them, but the headline is routing, the red-flag stop, evidence and finished paperwork.

---

## Slide 10. Testing with real users

**Section: Traction.** Honest status: working prototype, no pilot yet.

- **Today:** end-to-end flow in Tamil, Hindi and English; 4 staff and patient screens; backend test suite that needs no network; runs from a fresh clone with one command.
- **No claim of accuracy yet.** We have not measured speech accuracy on elderly Tamil voices.
- **Week 1-2 validation (needs a Tamil-speaking reviewer and a clinician):**
  - native-speaker review of every Tamil and Hindi prompt and red-flag trigger
  - 20+ recorded red-flag phrases: measure recall (target: no misses)
  - 3-5 elders finish intake unaided with consent: time to complete, number of corrections, error rate on names and durations
  - 30-phrase gold set for Tamil and Hindi medicine instructions
- **Publish the results**, including failures, in the repository.

Notes: Say plainly that these are planned, not done.

---

## Slide 11. Launch plan

**Section: Launch plan.**

**How we reach our first users:** patients need no app or download. They meet OPD Setu at the hospital token desk, where they already queue, and staff can guide them through their first visit. We reach the hospital through its superintendent and the state health department (Tamil Nadu NHM), starting with a medical college OPD that teaches and audits. Growth comes from one hospital proving completion and safety numbers, then the state rolling it out to other district OPDs.

1. **Pilot (months 0-3):** one government-hospital OPD in Madurai or Chennai, General Medicine and ENT, a supervised kiosk lane at the token desk. Staff see every summary. Measure completion rate, corrections, red flags escalated, teach-back pass rate.
2. **Expand (months 3-9):** add Hindi for migrant clinics in Chennai; a WhatsApp voice-note channel for pre-registration; native-language clinical review for all 8 OPDs.
3. **Integrate (months 6-12):** tie tokens to ABHA Scan & Share and the hospital HMIS where the hospital approves; real scheme and grievance connectors.
4. **Sustain:** a per-OPD subscription paid by state health departments, with an open core so hospitals can self-host on the keyless stack.

Notes: Each stage gates on the previous stage's safety review. We do not scale a clinical claim before we have measured it.

---

## Slide 12. Team and ask

**Section: Team and ask.**

- **Built by** the OPD Setu team during the hackathon, with Claude Code and Codex as AI coding tools.
- **We ask for:**
  - one pilot OPD willing to host a supervised kiosk lane
  - a Tamil-speaking clinician and a native-speaker reviewer for the language and red-flag rules
  - feedback from registration staff and patients before we make any accuracy or safety claim
- **Try it now:** `docker compose up`, then open http://localhost:8000 in Chrome. Click "Try Paati's visit".

**Agents listen and propose. Rules decide. The doctor approves.**
OPD Setu does not diagnose or prescribe. Research prototype, not a medical device.

Notes: End on the three-sentence line and the one-command run.

---

## Slide 13. Sources

**Section: Sources.** Key citations behind the numbers and the rules.

| Used for | Source |
|---|---|
| Adult red flags; ATP "Red" 96.2% sensitive in 13,754 adults | AIIMS Triage Protocol, Singh et al., JETS 2022: <https://pmc.ncbi.nlm.nih.gov/articles/PMC9639733/> |
| Child danger signs | WHO IMCI chart booklet: <https://apo.who.int/publications/i/item/9789241506823> |
| Pregnancy danger signs | ICMR Standard Treatment Workflow, antenatal care (Dec 2025): <https://www.icmr.gov.in/icmrobject/uploads/STWs/1771568619_ante-natalmanagementofnormalpregnancy-7.pdf> |
| Teach-back | Mahajan et al., Int J Emerg Med 2020: <https://doi.org/10.1186/s12245-020-00306-9> |
| Interpreter errors | Flores et al., Pediatrics 2003: <https://doi.org/10.1542/peds.111.1.6> |
| About 1 in 10 report English | Census of India 2011, Table C-17: <https://censusindia.gov.in/census.website/data/census-tables> |
| 149 M aged 60+, 347 M by 2050 | UNFPA and IIPS, India Ageing Report 2023: <https://india.unfpa.org/sites/default/files/pub-pdf/20230926_india_ageing_report_2023_web_version_.pdf> |
| PM-JAY and Ayushman Vay Vandana rules, helpline 14555 | National Health Authority: <https://nha.gov.in/PM-JAY> |

Wait times, OPD volume, ABHA tokens and the rest: `docs/research/clinical_civic_evidence.md` in the repository.

Notes: Every number on earlier slides is listed here or in the evidence file, with its URL.
