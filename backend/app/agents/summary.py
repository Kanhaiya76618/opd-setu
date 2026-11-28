"""SummaryAgent (ARCHITECTURE sections 2 and 7): template, optionally polished by an LLM. STUB.

`doctor_summary(ctx, session) -> DoctorSummary`
One-screen English summary for the doctor console: complaint, duration, severity,
medicines, allergies, red flags, plus the original native transcript. The template path
must work with no key. Call `ctx.trace(...)`.
"""

from __future__ import annotations

from ..models import DoctorSummary, Session
from ..orchestrator.trace import AgentContext


async def doctor_summary(ctx: AgentContext, session: Session) -> DoctorSummary:
    raise NotImplementedError("summary.doctor_summary (ARCHITECTURE section 7)")
