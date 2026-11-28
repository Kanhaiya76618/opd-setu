"""Civic desk: scheme eligibility and voice grievances (ARCHITECTURE section 5). STUB.

    POST /api/civic/eligibility    EligibilityRequest -> EligibilityResult   (agents.civic.eligibility)
    POST /api/civic/grievance      GrievanceRequest -> Grievance             (agents.civic.grievance;
                                                                            publish `grievance.created`)
    GET  /api/civic/grievances     -> Grievance[]                            (db.list_grievances)
"""

from __future__ import annotations

from fastapi import APIRouter

from ..errors import not_implemented
from ..models import EligibilityRequest, EligibilityResult, Grievance, GrievanceRequest

router = APIRouter(prefix="/api/civic", tags=["civic"])


@router.post("/eligibility", response_model=EligibilityResult)
async def eligibility(body: EligibilityRequest) -> EligibilityResult:
    raise not_implemented("POST /api/civic/eligibility")


@router.post("/grievance", response_model=Grievance)
async def file_grievance(body: GrievanceRequest) -> Grievance:
    raise not_implemented("POST /api/civic/grievance")


@router.get("/grievances", response_model=list[Grievance])
async def list_grievances() -> list[Grievance]:
    raise not_implemented("GET /api/civic/grievances")
