"""Doctor console: summary, live interpretation, prescription plan (ARCHITECTURE section 5).

Every route is doctor-only: 401 staff_login_required without a valid `X-Staff-Token`,
403 doctor_only for a desk token, and 403 wrong_department unless the patient was triaged to
the doctor's own department. The doctor is a real clinician; the AI only translates/phrases.

    GET  /api/patients/{session_id}/summary     -> DoctorSummary         (agents.summary)
    POST /api/consult/{session_id}/interpret    InterpretRequest -> InterpretResponse,
                                                or 503 key_not_set     (agents.interpreter)
    POST /api/consult/{session_id}/plan         PlanRequest -> PlanResponse (with approved_by);
                                                session -> "teachback", Session.approved_by set
"""

from __future__ import annotations

from fastapi import APIRouter, Request

from .. import auth
from ..agents import interpreter
from ..models import (
    ApprovedBy,
    DoctorSummary,
    InterpretRequest,
    InterpretResponse,
    PlanRequest,
    PlanResponse,
    Session,
)
from ..orchestrator import engine
from ..orchestrator.trace import AgentContext

router = APIRouter(prefix="/api", tags=["consult"])


def session_department(s: Session) -> str | None:
    if s.token is not None:
        return s.token.department
    return s.triage.department if s.triage is not None else None


def _doctor_for(request: Request, session_id: str) -> tuple[auth.Staff, Session]:
    staff = auth.require_doctor(request)
    session = engine.get_session_or_404(session_id)
    auth.require_department(staff, session_department(session))
    return staff, session


@router.get("/patients/{session_id}/summary", response_model=DoctorSummary)
async def patient_summary(request: Request, session_id: str) -> DoctorSummary:
    _doctor_for(request, session_id)
    return await engine.doctor_summary(session_id, registry=request.app.state.registry)


@router.post("/consult/{session_id}/interpret", response_model=InterpretResponse)
async def interpret(request: Request, session_id: str, body: InterpretRequest) -> InterpretResponse:
    _, session = _doctor_for(request, session_id)
    ctx = AgentContext(session=session, providers=request.app.state.registry)
    text = await interpreter.translate(ctx, body.text, body.from_lang, body.to_lang)
    provider = ctx.events[-1].provider if ctx.events else "none"
    return InterpretResponse(text=text, provider=provider)


@router.post("/consult/{session_id}/plan", response_model=PlanResponse)
async def submit_plan(request: Request, session_id: str, body: PlanRequest) -> PlanResponse:
    staff, _ = _doctor_for(request, session_id)
    assert staff.doctor is not None
    approved = ApprovedBy(id=staff.doctor.id, name=staff.doctor.name)
    native, english = await engine.submit_plan(
        session_id, body.items, registry=request.app.state.registry, approved_by=approved
    )
    return PlanResponse(instructions_native=native, instructions_en=english, approved_by=approved)
