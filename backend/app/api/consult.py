"""Doctor console: summary, live interpretation, prescription plan (ARCHITECTURE section 5).

Every route needs the `X-Staff-Token` header (401 staff_login_required otherwise).

    GET  /api/patients/{session_id}/summary     -> DoctorSummary         (agents.summary)
    POST /api/consult/{session_id}/interpret    InterpretRequest -> InterpretResponse,
                                                or 503 key_not_set     (agents.interpreter)
    POST /api/consult/{session_id}/plan         PlanRequest -> PlanResponse; session -> "teachback"
                                                                        (agents.teachback)
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from ..auth import require_staff

from ..agents import interpreter
from ..models import (
    DoctorSummary,
    InterpretRequest,
    InterpretResponse,
    PlanRequest,
    PlanResponse,
)
from ..orchestrator import engine
from ..orchestrator.trace import AgentContext

router = APIRouter(prefix="/api", tags=["consult"], dependencies=[Depends(require_staff)])


@router.get("/patients/{session_id}/summary", response_model=DoctorSummary)
async def patient_summary(request: Request, session_id: str) -> DoctorSummary:
    return await engine.doctor_summary(session_id, registry=request.app.state.registry)


@router.post("/consult/{session_id}/interpret", response_model=InterpretResponse)
async def interpret(request: Request, session_id: str, body: InterpretRequest) -> InterpretResponse:
    session = engine.get_session_or_404(session_id)
    ctx = AgentContext(session=session, providers=request.app.state.registry)
    text = await interpreter.translate(ctx, body.text, body.from_lang, body.to_lang)
    provider = ctx.events[-1].provider if ctx.events else "none"
    return InterpretResponse(text=text, provider=provider)


@router.post("/consult/{session_id}/plan", response_model=PlanResponse)
async def submit_plan(request: Request, session_id: str, body: PlanRequest) -> PlanResponse:
    native, english = await engine.submit_plan(
        session_id, body.items, registry=request.app.state.registry
    )
    return PlanResponse(instructions_native=native, instructions_en=english)
