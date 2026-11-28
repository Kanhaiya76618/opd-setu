"""Deterministic stage machine (ARCHITECTURE sections 2 and 3). STUB.

Plain code owns the flow; agents only extract, phrase and translate.

    consent -> name -> complaint -> followups (max 5) -> readback -> token -> civic/waiting
                                         |                                  -> consult -> teachback -> done
                     any red flag (rules) +-> emergency  (Counter 1, `redflag.alert`; never queued)

Per utterance (`handle_utterance`):
  1. append the text to `intake.transcript_native`;
  2. `redflags.check` on EVERY utterance (rules only; an LLM may add flags, never remove);
     any flag -> stage "emergency", publish `redflag.alert`, stop;
  3. `intake.extract` -> merge the IntakeDelta;
  4. pick the next stage/prompt (`followup.next_question`, read-back, `triage.route`,
     token issue via `db.next_token_number` + `clinical.departments`), publish `queue.updated`;
  5. save the session (`db.save_session`) and return `TurnResult(trace=ctx.events)`.
Keep follow-up ids already asked in `session.intake.extra["asked"]`.
"""

from __future__ import annotations

from ..models import Language, Session, TurnResult, UtteranceSource


async def create_session(language: Language, channel: str = "kiosk") -> Session:
    """`POST /api/sessions`: new session at stage "consent" with the consent prompt."""
    raise NotImplementedError("engine.create_session (ARCHITECTURE sections 2, 5)")


async def handle_utterance(session_id: str, text: str, source: UtteranceSource) -> TurnResult:
    """`POST /api/sessions/{id}/utterance`: advance the stage machine by one patient turn."""
    raise NotImplementedError("engine.handle_utterance (ARCHITECTURE sections 2, 3)")
