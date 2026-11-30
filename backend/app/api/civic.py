"""Civic desk: scheme eligibility and voice grievances (ARCHITECTURE section 5).

    POST /api/civic/eligibility    EligibilityRequest -> EligibilityResult   (agents.civic.eligibility)
    POST /api/civic/grievance      GrievanceRequest -> Grievance             (agents.civic.grievance;
                                   a repeat call with the same session_id updates that draft;
                                   publishes `grievance.created`)
    GET  /api/civic/grievances  [staff] -> Grievance[]                            (db.list_grievances)
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from ..auth import require_staff

from .. import db
from ..agents import civic
from ..errors import ApiError
from ..models import EligibilityRequest, EligibilityResult, Grievance, GrievanceRequest
from ..orchestrator import engine
from ..orchestrator.trace import AgentContext

router = APIRouter(prefix="/api/civic", tags=["civic"])


@router.post("/eligibility", response_model=EligibilityResult)
async def eligibility(request: Request, body: EligibilityRequest) -> EligibilityResult:
    session = engine.get_session_or_404(body.session_id) if body.session_id else None
    ctx = AgentContext(session=session, providers=request.app.state.registry)
    return await civic.eligibility(ctx, body.answers)


@router.post("/grievance", response_model=Grievance)
async def file_grievance(request: Request, body: GrievanceRequest) -> Grievance:
    if not body.text.strip():
        raise ApiError(400, "empty_text", "Tell us what happened first.")
    if len(body.text) > 5000:
        raise ApiError(413, "payload_too_large", "Grievance text is too long (max 5000 characters).")
    session = engine.get_session_or_404(body.session_id) if body.session_id else None
    ctx = AgentContext(session=session, providers=request.app.state.registry)
    return await civic.grievance(ctx, body.text, body.language, session)


@router.get("/grievances", response_model=list[Grievance], dependencies=[Depends(require_staff)])
async def list_grievances() -> list[Grievance]:
    return db.list_grievances()
