"""Doctor console: summary, live interpretation, prescription plan (ARCHITECTURE section 5). STUB.

    GET  /api/patients/{session_id}/summary     -> DoctorSummary         (agents.summary)
    POST /api/consult/{session_id}/interpret    InterpretRequest -> InterpretResponse,
                                                or 503 key_not_set     (agents.interpreter)
    POST /api/consult/{session_id}/plan         PlanRequest -> PlanResponse; session -> "teachback"
                                                                        (agents.teachback)
Raise `errors.KeyNotSet("translate")` for the 503; main.py formats it.
"""

from __future__ import annotations

from fastapi import APIRouter

from ..errors import not_implemented
from ..models import DoctorSummary, InterpretRequest, InterpretResponse, PlanRequest, PlanResponse

router = APIRouter(prefix="/api", tags=["consult"])


@router.get("/patients/{session_id}/summary", response_model=DoctorSummary)
async def patient_summary(session_id: str) -> DoctorSummary:
    raise not_implemented("GET /api/patients/{session_id}/summary")


@router.post("/consult/{session_id}/interpret", response_model=InterpretResponse)
async def interpret(session_id: str, body: InterpretRequest) -> InterpretResponse:
    raise not_implemented("POST /api/consult/{session_id}/interpret")


@router.post("/consult/{session_id}/plan", response_model=PlanResponse)
async def submit_plan(session_id: str, body: PlanRequest) -> PlanResponse:
    raise not_implemented("POST /api/consult/{session_id}/plan")
