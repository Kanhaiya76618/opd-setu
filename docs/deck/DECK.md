# OPD Setu — pitch deck text

## 1. A voice bridge to the OPD

Older Tamil and Hindi-speaking patients can explain a problem, reach the right OPD, receive a token, and repeat prescription timing back in their own words.

## 2. The problem

Government OPDs are crowded and multilingual. Patients must explain symptoms, navigate departments, and understand medicine instructions under pressure. Language mismatch causes missed details and repeat queues.

## 3. The solution

OPD Setu is a voice-first kiosk and staff console: spoken intake → emergency stop → rules-based OPD route → token → evidence-backed English summary → prescription teach-back.

## 4. Safety architecture

Agents listen and propose. Rules decide. The doctor approves. Deterministic rules stop red flags, choose the route, and check teach-back; the doctor retains clinical authority.

## 5. Who it is for

First users are older Tamil speakers and Hindi-speaking migrants at Tamil Nadu government-hospital OPDs, plus registration and OPD staff. India has hundreds of millions of public-health users; the initial pilot focuses on one hospital rather than claiming national deployment.

## 6. The lived flow

Paati says in Tamil: fever, dizziness and diabetes medicine. She corrects “two days” to “four days.” Setu reads it back, routes General Medicine, and speaks her token. Her doctor sees her original words and clips.

## 7. A visible emergency stop

Chest pain, breathlessness, pregnancy bleeding, child danger signs and self-harm talk interrupt intake immediately: “Go to Counter 1 now.” No model can downgrade that stop.

## 8. Beyond translation

The output is a completed task: a department token, waiting-hall announcements in Tamil/Hindi/English, and a structured grievance reference. Teach-back closes the prescription communication loop.

## 9. What we depend on—and the fallback

Sarvam may provide speech and optional LLM help; Gemini/OpenAI may extract or polish; browser speech supplies keyless input/output. If services cost more or stop, Piper offline voices, deterministic clinical rules, scripted samples, and no-key browser mode keep the core flow working. Provider status is visible.

## 10. Launch plan

Pilot one Madurai or Chennai government-hospital OPD with staff oversight, real-language testing and a small red-flag audit. Measure completion, correction, and escalation recall. Then tie tokens to ABHA Scan & Share where the hospital approves integration.

## 11. Why now / ask

We ask a pilot OPD for a supervised kiosk lane, native-language clinical review, and feedback from registration staff and patients. We will validate locally before making any safety or accuracy claims.
