# OPD Setu clinical rules

**OPD Setu does not diagnose or prescribe. Research prototype, not a medical device.**
In an emergency go to Casualty or call 108/112.

> "Agents listen and propose. Rules decide. The doctor approves."

Code: `backend/app/clinical/` (data) and `backend/app/agents/` (logic). Evidence: `docs/research/clinical_civic_evidence.md` §1 and §6. Rules version `2026-11-29.1` (shown in every RedFlagGate trace line).

## 1. Emergency gate (rules only)

The gate runs on **every utterance, including the consent answer**, and once more on the whole transcript before any token. A match stops intake, shows "Go to Counter 1 now", and pushes a red-flag card to the desk. No OPD token is ever issued. Pregnancy and child context are read from the intake *or the same utterance*, so "I am pregnant and bleeding" is caught in one turn. A flag is ignored only when the phrase is negated immediately next to it ("no chest pain", "nenju vali illa"). A negation further away never clears it.

| Code | Flag | Example phrases (en; ta; hi) | Source |
|---|---|---|---|
| `airway_swelling` | Noisy breathing, choking, swollen face/lips/tongue | choking; naakku veekkam; jeebh sujan | AIIMS Triage Protocol (ATP) A1 |
| `breathlessness` | Severe breathing difficulty | cannot breathe; moochu vida kashtam / மூச்சு வாங்குது; saans lene mein kathinai | ATP A2 |
| `chest_pain` | Chest pain | chest pain; maarbu vali / nenju vali; chhati mein dard | ATP A3; ICMR NSTEMI STW |
| `stroke_signs` | Sudden weakness, face droop, slurred speech | face drooping; vaai konal; muh tedha | ATP A4 |
| `seizure` | Fit | seizure; valippu; daura | ATP A5; WHO ETAT |
| `unconscious` | Fainted / not responding | fainted; mayangi vizhundhaar; behosh | ATP A5–A6 |
| `heavy_bleeding` | Vomiting/coughing blood, bleeding not stopping | vomiting blood; vaanthiyil ratham; khoon ki ulti | ATP A7 |
| `sudden_headache` | Sudden severe headache | sudden + headache; thideer + thalai vali; achanak + sir dard | ATP A8 |
| `sudden_abdominal_pain` | Sudden severe abdominal pain | sudden + stomach pain; thideer + vayiru vali; achanak + pet dard | ATP A9 |
| `unbearable_pain` | Pain ≥8/10 | unbearable; thaanga mudiyala; bardaasht se bahar | ATP A10; ESI |
| `severe_allergy` | Rash/swelling plus breathing trouble | allergy + breathe; arippu + moochu; khujli + saans | ATP A11 |
| `poisoning_bite` | Poison, snake bite, scorpion sting | snake bite; paambu kadi; saanp ne kaata | ATP A12 |
| `major_trauma` | Road accident, fall from height, burns, shock | road accident; vibathu; current laga | ATP A13 |
| `chemo_fever` | Fever on chemotherapy | chemo + fever | ATP A14 |
| `urinary_retention` | Cannot pass urine | onnukku pogavae mudiyala; peshab bilkul nahi | ATP A15 |
| `testicular_pain` | Sudden testicular pain | andkosh mein achanak dard | ATP A16 |
| `suicidal_talk` | Self-harm talk (staff + Tele-MANAS 14416) | want to die; saaganum; marne ka mann | ATP A17; NIMH ASQ |
| `cold_limb` | Cold, pale, painful limb | pair thanda + dard | ATP A18 |
| `pregnancy_bleeding` | Bleeding in pregnancy | pregnant + bleeding; karppa kaalathil rathappokku; pregnancy mein khoon | ICMR antenatal STW P1–P2; ATP |
| `pregnancy_danger` | Severe headache, blurred vision, fluid leak, baby moving less | baby moving less; kuzhandhai asaivu kuraivu; bachcha kam hil raha | ICMR antenatal STW P3–P5 |
| `child_danger_signs` | Cannot drink, vomits everything, fits, very sleepy, struggling to breathe | not drinking; paal kudikka maattengudhu; doodh nahi pee raha | WHO IMCI; WHO ETAT |
| `newborn_fever` | Newborn with fever | pirandha kuzhandhai + kaaichal; navjaat + bukhar | ESI v4 |
| `dental_spreading_infection` | Swelling + trouble swallowing/breathing/opening mouth | veekkam + muzhunga; sujan + nigal | MJA 2003; BDJ 2020 |
| `skin_blistering` | Blisters with mouth/eye sores | koppulam + vaai; chhale + munh | Am J Clin Dermatol 2024 (SJS/TEN) |
| `eye_emergency` | Eye injury, chemical, sudden vision loss | chemical in eye; kannula adi; aankh mein chot | BMJ Open Qual 2016; Moorfields |
| `cauda_equina` | Back pain + bladder/bowel trouble or weak legs | mudhugu + onnukku; kamar + peshab | NHS Scotland; NICE |

A **"yes" to a danger follow-up** also raises a flag: ghabrahat with chest pain/breathlessness/sweating/fainting → `chest_pain`; mayakkam with a fall/blackout → `unconscious`; blood in cough → `heavy_bleeding`; trouble opening the mouth or swallowing → `dental_spreading_infection`; child unable to drink, vomiting everything, fits or very sleepy → `child_danger_signs`; and so on (`RedFlagRule.answers`).

## 2. Routing order (TriageAgent)

1. Any red flag → **no OPD**: Emergency, Counter 1.
2. Pregnant, or a pregnancy/women's-health complaint → **Obstetrics & Gynaecology** (R2).
3. Age < 12 (`PAEDS_AGE_CUTOFF`) → **Paediatrics** (R3), unless the complaint is clearly dental, eye or ear/nose (sore throat stays with Paediatrics).
4. Specialty words → the single best OPD (R4): Dental, ENT, Skin, Eye, Bones & Joints.
5. Otherwise → **General Medicine** (R5).

Any of these sends the patient to General Medicine with **`needs_review`** on the desk:
- confidence < 0.55;
- two specialties match about equally (multiple systems);
- no words recognised;
- an ambiguous word (ghabrahat, mayakkam, chakkar) has not been clarified;
- the LLM's department disagrees with the rules.

Reasons always name the rule and the matched words, e.g. `R4 specialty words -> Dental: toothache`.

## 3. Follow-up questions (max 5, deterministic)

Questions are asked in this order, and anything already answered is skipped (including "none", which is kept as `none_fields`):
1. **Clarify** ambiguous words first. *ghabrahat*: "With this feeling, chest pain, breathlessness, sweating or fainting?" *mayakkam/chakkar*: "Did you fall down or stop responding, or is it only giddiness?"
2. **Core**: since when → how bad (1–5) → current medicines (including home/AYUSH) → allergies (always asked).
3. **Specialty add-ons**, in this order:

| OPD | Questions |
|---|---|
| General Medicine | chronic illness (sugar, BP, heart, asthma, fits, TB, kidney); fever with chills*; blood in cough*†; weight loss |
| Dental | gum/face swelling; pain with hot/cold; trouble opening mouth/swallowing/breathing† |
| Skin | spreading; after new medicine/soap/cream; blisters or mouth/eye sores† |
| ENT | ear discharge; sudden hearing loss; breathing/swallowing trouble or nosebleed† |
| Eye | injury or chemical†; sudden vision loss†; one eye or both |
| Bones & Joints | after fall/injury; bladder/bowel trouble or weak legs (back pain only)†; can bear weight |
| OBG | pregnant now?; bleeding now†; baby moving less† |
| Paediatrics | unable to drink†; vomits everything†; fits†; very sleepy† |

\* only if that symptom was heard. † "yes" is a red flag.

## 4. Teach-back

- Instructions come from fixed templates filled from the doctor's structured plan, never free translation. Example in Tamil: `Metformin 500 mg மாத்திரை: காலை, இரவு, சாப்பாட்டுக்கு அப்புறம், 30 நாள்.` Example in Hindi: `… गोली: सुबह, रात, खाने के बाद, 30 दिन.`
- The patient is asked when they will take it. The spoken answer is parsed for:
  - times of day: kaalai / madhiyam / iravu, subah / dopahar / raat, or "moonu velai" / "teen baar" for all three;
  - food timing: saappaattukku munnaadi / appuram, khaane se pehle / baad.
- **Pass** only when the times match the plan exactly and the food timing is right. Otherwise the mismatches are concrete, e.g. `said night only, plan is morning + night` or `said before food, plan is after food`. The kiosk then re-explains slowly; after the second failure the doctor or pharmacist is flagged.

## 5. What the LLM may and may not do

| May | May not |
|---|---|
| Add symptoms, but only codes from the lexicon | Clear, suppress or downgrade a red flag (the gate never calls an LLM) |
| Fill a field the rules left empty (4 s timeout; any failure means rules only) | Override a confidently parsed number (duration, age, severity) |
| Give a second-opinion department | Change the route silently: a disagreement means General Medicine + `needs_review` |
| | Diagnose, prescribe, or decide teach-back pass/fail |

Every agent step is written to the trace with `decided_by` = rules / llm / rules+llm.

## 6. Doctor summary

The summary is English and extracted, not inferred:
- It opens with a header line, `RED FLAGS: none detected / <list>`.
- It then gives CC + duration, severity, medicines, allergies, chronic illness, pregnancy, follow-up answers, the route and its reasons, any read-back corrections, and the patient's own words quoted in Tamil or Hindi.
- Allergies are written "none reported" only when the patient said none. Otherwise the field reads **NOT ASKED**.
- Every fact maps to the transcript turn it came from (`fact_turns`), so the ▶ button plays the patient's own clip. A corrected fact plays the correction.

## 7. Native-speaker review needed

Every Tamil and Hindi string in `prompts.py` is a draft. Every red-flag phrase that the research marks [draft] carries `# needs native review` in `redflags_data.py`. These include:
- the stroke cues (vaai konal, muh tedha);
- the child danger signs (paal kudikka maattengudhu, doodh nahi pee raha);
- the pregnancy signs (karppa kaalathil rathappokku);
- severe allergy;
- self-harm (saaganum, marne ka mann);
- poisoning, trauma and the testicular and cold-limb cues (for which the research has no Tamil draft yet);
- nenju vali and seene mein dard.

Phrases tagged [SBVU] in the research (glossary-backed), such as maarbu vali, chhati mein dard, valippu and daura, are lower risk. The whole table is versioned config and needs sign-off by a clinician.
