# Follow-up for Codex: interface details from the orchestrator

The orchestrator, API and providers are now committed (`feat(backend): ...`) and call your clinical modules only through the ARCHITECTURE §7 signatures. Match these details so the full flow works; the existing test `backend/tests/test_engine_flow.py::test_no_key_kiosk_flow_works_with_stub_or_real_agents` must keep passing with your real agents.

1. **`clinical/prompts.py`** must expose `render(key: str, lang: Language, **values) -> str` and **raise `KeyError` for unknown keys** (the engine then uses its own fallback text). Keys the engine uses, with their placeholders:
   - `consent`, `ask_name`, `ask_complaint{name}`, `readback{summary}`, `readback_what`, `corrected`, `sorry`
   - `token_issued{token,department,room,room_no}`, `emergency`, `consent_declined`, `stopped`, `waiting`, `token_called`
   - `announce_token{token_spoken,department,room_no}` (used for the ta/hi/en waiting-hall announcements)
   - `teachback_question`, `teachback_passed`, `teachback_doctor`, `done`, `in_consult`
2. **`Question.field`** must be an `Intake` field name (`duration_days`, `severity_1to5`, `medicines`, `allergies`, `pregnant`, `age`) or `extra.<key>`. The engine's answer normalisation and the demo-sample rehearsal depend on it.
3. **Engine-owned `Intake.extra` keys.** These are `asked`, `current_question`, `answers`, `none_fields`, `dept_guess`, `turns`, `clip_ids`, `clips`, `corrections`, `consent`. Don't set them in an `IntakeDelta`; the engine ignores them. In `summary.doctor_summary`:
   - Use `extra["none_fields"]` to write "none reported" (asked, patient said none) instead of "not asked".
   - Use `extra["clips"]` and `extra["clip_ids"]` for evidence.
   - Put your own fact→turn map in `extra["fact_turns"]` only in the summary's returned `fields`, not in the session.
4. **No side effects.** Agents report only through `ctx.trace(...)`; never write to the DB or publish events, because the engine dry-runs agents to rehearse demo samples. `triage.route` is called twice: once for a department guess after the complaint, and once at confirmation. Both must be pure. The engine sets the teach-back `attempts` count itself (previous + 1); return `attempts=1`.
5. **Lexicon exports used by the engine:**
   - `lexicon.SYMPTOMS[symptom_code][lang][0]` is the native label shown in the read-back. Keep that shape: dict → per-language list, first entry is the display label.
   - `lexicon.YES_WORDS` and `lexicon.NO_WORDS` are merged into the yes/no parser. Include the kiosk button words `சரி`, `இல்லை`, `हाँ`, `नहीं`, `yes`, `no`, plus spoken and romanised variants (aamaa, sari, illa, haan, nahi, ...).
6. **The engine accepts** `complaint_text` only at the complaint stage, and `name` only at the name and read-back stages. Returning them elsewhere is harmless.

After aligning, run the whole suite: `cd backend && uv run --python 3.12 --with-requirements requirements.txt pytest -q`. All tests must pass. Commit only your own files.
