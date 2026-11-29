"""SummaryAgent (ARCHITECTURE sections 2 and 7): template, optionally polished by an LLM. STUB.

`doctor_summary(ctx, session) -> DoctorSummary`
One-screen English summary for the doctor console: complaint, duration, severity,
medicines, allergies, red flags, plus the original native transcript. The template path
must work with no key. Call `ctx.trace(...)`.
"""

from __future__ import annotations

from ..models import DoctorSummary, Session
from ..orchestrator.trace import AgentContext
from ..models import Intake


async def doctor_summary(ctx: AgentContext, session: Session) -> DoctorSummary:
    sw = ctx.stopwatch(); i = session.intake; none = set(i.extra.get("none_fields", [])); flags = session.triage.red_flags if session.triage else []
    lines = ["RED FLAGS: " + (", ".join(x.label_en for x in flags) if flags else "none detected"),
             f"Patient-reported, unverified. Name: {i.name or 'not stated'}.",
             f"Complaint: {i.complaint_text or 'not stated'}", f"Symptoms: {', '.join(i.symptoms) or 'not stated'}",
             f"Duration: {i.duration_days:g} day(s)" if i.duration_days is not None else "Duration: not asked",
             f"Severity: {i.severity_1to5}/5" if i.severity_1to5 is not None else "Severity: not asked",
             "Medicines: " + (", ".join(i.medicines) if i.medicines else ("none reported" if "medicines" in none else "not asked")),
             "Allergies: " + (", ".join(i.allergies) if i.allergies else ("none reported" if "allergies" in none else "not asked")),]
    fact_turns: dict[str, int] = {}
    for idx, turn in enumerate(i.extra.get("turns", [])):
        for field in turn.get("fields", []): fact_turns.setdefault(field, idx)
    fields = i.model_copy(deep=True); fields.extra["fact_turns"] = fact_turns
    result = DoctorSummary(session_id=session.id, token=session.token.token if session.token else "", department=session.token.department if session.token else (session.triage.department if session.triage else "general"), summary_en=" ".join(lines), fields=fields, red_flags=flags, transcript_native=list(i.transcript_native))
    ctx.trace("SummaryAgent", "doctor_summary", session.id, "template summary", "rules", "rules", sw.ms)
    return result
