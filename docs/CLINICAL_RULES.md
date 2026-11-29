# OPD Setu clinical rules

OPD Setu does not diagnose or prescribe. Research prototype, not a medical device.

## Emergency gate

| Flag | Example recognised phrases | Evidence source |
|---|---|---|
| Chest pain / severe breathlessness | `nenju vali`, `moochu vaangala`, `chhati mein dard` | AIIMS Triage Protocol (ATP) A2–A3 |
| Unresponsive, seizure, stroke signs | `mayangi vizhund`, `valippu`, `muh tedha` | ATP A4–A6 |
| Active bleeding / pregnancy bleeding | `rathappokku`, `khoon ki ulti`, pregnancy + bleeding | ATP A7; ICMR antenatal danger signals |
| Child danger sign | not drinking, vomits everything, very sleepy | WHO IMCI / ETAT |
| Severe allergy or self-harm talk | swollen tongue + breathing difficulty; `tharkolai` | ATP A1/A11; safety escalation |

Every utterance, including consent, is checked by rules only. A matching phrase sends the patient to Counter 1 and never creates an OPD token.

## Routing and questions

Order is: emergency → pregnancy/OBG → child under 12 (except clear dental, eye or ENT) → keyword specialty → General Medicine. Low-confidence or conflicting evidence goes to General Medicine with staff review.

Up to five deterministic questions are used: duration, severity, medicines, allergies, then one specialty question. Dental asks swelling; skin asks spreading; ENT asks discharge; eye asks injury; orthopaedics asks injury; OBG asks bleeding; paediatrics asks drinking/feeding. `ghabrahat` and `mayakkam` receive a fixed clarification before routing.

## Teach-back and AI boundary

Teach-back checks spoken morning/noon/night and before/after-food words against the doctor's plan. It passes only when each planned timing is repeated; mismatches are shown concretely to the doctor.

An LLM may extract additional non-safety intake detail or polish wording after a four-second timeout. It cannot clear a rule-matched red flag, silently change a route, prescribe, or decide teach-back pass/fail. Rules retain parsed numbers and all matched symptoms.

Native-speaker review remains required for drafted Tamil/Hindi phrases, especially stroke, child danger, severe-allergy and self-harm variants in `redflags_data.py`.

Sources: [AIIMS ATP](https://pmc.ncbi.nlm.nih.gov/articles/PMC7472824/), [WHO IMCI](https://apo.who.int/publications/i/item/9789241506823), [clinical evidence base](research/clinical_civic_evidence.md).
