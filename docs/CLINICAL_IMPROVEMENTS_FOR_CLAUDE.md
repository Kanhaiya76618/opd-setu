# Clinical improvement handoff for Claude

This is a safety and evaluation handoff, not permission to change clinical routing by prompt
or intuition. OPD Setu is a research prototype: it does not diagnose or prescribe.

## Current guardrails to preserve

- **Rules are terminal for red flags.** The rule set is versioned in
  `backend/app/clinical/redflags_data.py`; the LLM must never remove, down-rank, or explain
  away a rule match.
- **Routing is an OPD lookup, not a diagnosis.** If a complaint spans specialties, is
  ambiguous, has low confidence, or disagrees with the LLM, route to General Medicine with
  `needs_review=True`.
- **Every summary fact needs evidence.** `DoctorSummary.fields.extra.fact_turns` must point to
  the latest transcript turn that supplied or corrected each fact. Preserve explicit
  `none reported` versus `NOT ASKED`.
- **Medication wording comes from structured doctor fields and fixed templates.** Do not use
  free-form machine translation for dose, timing, or duration.

These choices follow the local evidence review:

- AIIMS ATP's time-sensitive red criteria support a deterministic emergency gate.
  [AIIMS protocol](https://pmc.ncbi.nlm.nih.gov/articles/PMC7472824/)
- WHO IMCI treats inability to drink, vomiting everything, convulsions, and lethargy or
  unconsciousness as child danger signs requiring urgent attention.
  [WHO IMCI module](https://iris.who.int/bitstream/handle/10665/104772/9789241506823_Module-1_eng.pdf)
- ICMR's antenatal workflow includes vaginal bleeding and other pregnancy danger signals.
  [ICMR antenatal workflow](https://www.icmr.gov.in/icmrobject/uploads/STWs/1771568619_ante-natalmanagementofnormalpregnancy-7.pdf)
- `docs/research/clinical_civic_evidence.md` §§1a–1c and §6 are the repository's detailed,
  source-linked design record.

## Do next, in priority order

### P0 — clinician and language sign-off before real use

1. Give a clinician the exact versioned red-flag table, every trigger phrase, source, and
   escalation action. Record reviewer, date, and approved rule-set ID.
2. Have separate Tamil and Hindi native speakers validate every phrase marked
   `# needs native review`, including whether a negative answer can be understood correctly.
3. Do not widen fuzzy matching for red flags. Add reviewed variants as explicit phrases;
   broad fuzzy matches create dangerous false alarms (for example, matching `fit` inside an
   unrelated word).

**Go/no-go:** no patient pilot until both sign-offs are recorded and all `P0` test cases pass.

### P1 — build a measurable safety regression corpus

Create a fixture matrix rather than claiming accuracy from a few demos. For every red-flag
code, include at least:

| Dimension | Minimum cases |
|---|---:|
| Tamil script, Hindi script, English | 3 positive fixtures per rule family |
| Romanised/code-mixed forms | 2 positive fixtures per rule family |
| Negated phrase | 1 non-escalation fixture per trigger |
| Same-turn context | pregnancy + bleeding and child age + danger sign |
| Near miss | unrelated word that resembles a trigger |
| Correction | wrong duration/age/severity then a spoken correction |

Track these measures for each release:

- red-flag recall: `matched emergency fixtures / all emergency fixtures`;
- false-positive escalation rate: `non-emergency fixtures escalated / all non-emergency fixtures`;
- duration and age extraction accuracy separately (never combine them into one number metric);
- specialty route agreement against clinician-labelled fixtures;
- teach-back timing/food mismatch recall;
- percent of doctor-summary facts with a transcript turn and audio clip where a clip exists.

Do not set production targets from this document. Establish a clinician-reviewed baseline first,
then publish the numerator, denominator, rule-set ID, and language mix with every result.

### P1 — strengthen the real pilot loop

Pilot one supervised Madurai or Chennai OPD lane only after sign-off. For each consented visit,
measure:

1. patient completion rate without staff taking over;
2. number/duration correction rate after read-back;
3. median and p95 voice-turn latency;
4. emergency escalations, false alarms confirmed by staff, and any missed-event report;
5. staff route override rate and structured reason (missing vocabulary, ASR error, multiple
   complaints, clinic availability, or clinician judgment).

The evidence review warns that raw patient speech is incomplete and that LLM triage can
under-triage. Treat a staff override as useful feedback for the lexicon/rules, not as a signal
to let the model decide.

### P2 — engineering requests outside the clinical-module ownership boundary

These require the orchestrator/API owner; do not quietly patch them in a clinical rules change.

- Re-run the red-flag gate after applying a complaint delta as defence in depth, even though the
  clinical gate also infers same-turn pregnancy/child context.
- Pass ASR confidence or an `uncertain_trigger` marker into the engine. The researched policy is
  a spoken yes/no confirmation for a partly heard emergency phrase, followed by staff review if
  still unclear.
- Add a stable `rule_set_version` to trace events, emergency handoff cards, and clinician
  override records so an incident can be reproduced against the exact configuration.
- Store reviewer approvals and pilot metrics outside patient clinical notes; avoid retaining
  unnecessary audio/identifiers.

### P2 — teach-back expansion, only after template review

The current deterministic checker compares time of day and food relation. A future version may
add medicine name, dose, days, and return precautions—but only with fixed templates, native
language fixtures, and explicit handling of multi-medicine plans. Do not infer a dose from free
speech. The local review cites discharge teach-back evidence and notes return precautions as a
frequent gap (`clinical_civic_evidence.md` §2.4).

## Claude implementation checklist

Before proposing a clinical edit, Claude should:

1. Read `docs/ARCHITECTURE.md` §2, §3, §6, and §7 plus the evidence review §§1 and 6.
2. Add a failing no-network regression test in `backend/tests/test_clinical_*.py`.
3. Keep agent functions pure: no DB writes or events; trace only through `ctx.trace(...)`.
4. Keep four-second LLM timeouts and rules-only fallbacks.
5. Run `cd backend && uv run --python 3.12 --with-requirements requirements.txt pytest -q`.
6. State the rule-set version, source, patient-safety effect, and native-speaker-review status in
   the commit message or PR summary.

Never describe this prototype as a medical device or claim that it diagnoses, prescribes, or
replaces an emergency clinician.
