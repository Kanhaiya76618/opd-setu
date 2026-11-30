"""Patient and staff sign-in (ARCHITECTURE section 5). No OTP, no Aadhaar, ever.

    POST /api/patients/login    {"mobile", "name"} -> {"patient": PatientOut, "token"}
    GET  /api/patients/me       header X-Patient-Token -> {"patient", "visits": Visit[]} (newest
                                first), 401 patient_login_required without a valid token
    POST /api/patients/logout   header X-Patient-Token (no body) -> {"ok": true}
    POST /api/staff/login       {"pin"} -> {"token", "expires_at"} (12 h); 401 invalid_pin
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Request

from .. import auth, db
from ..models import (
    PatientLoginRequest,
    PatientLoginResponse,
    PatientMeResponse,
    Session,
    StaffLoginRequest,
    StaffLoginResponse,
    Visit,
)
from ..orchestrator import engine

router = APIRouter(prefix="/api", tags=["accounts"])


@router.post("/patients/login", response_model=PatientLoginResponse)
async def patient_login(body: PatientLoginRequest) -> PatientLoginResponse:
    mobile = auth.normalise_mobile(body.mobile)
    name = " ".join((body.name or "").split())[:80] or None
    row = db.upsert_patient(f"P{uuid.uuid4().hex[:11]}", mobile, name, auth.now_iso())
    token = auth.new_token()
    db.add_patient_token(token, row["id"], auth.now_iso(), auth.iso(auth.patient_expiry()))
    return PatientLoginResponse(patient=auth.patient_out(row), token=token)


def visit_for(s: Session) -> Visit:
    item = db.get_queue_item_for_session(s.id)
    summary = item.summary_en if item and item.summary_en else None
    if summary is None and s.intake.complaint_text:
        summary = engine.fallback_summary(s).summary_en
    department = s.token.department if s.token else (s.triage.department if s.triage else None)
    return Visit(
        session_id=s.id,
        created_at=s.created_at,
        stage=s.stage,
        department=department,
        token=s.token.token if s.token else None,
        room=s.token.room if s.token else None,
        red_flags=list(s.triage.red_flags) if s.triage else [],
        emergency_ref=s.emergency_ref,
        summary_en=summary,
        instructions_native=s.instructions_native,
        instructions_en=s.intake.extra.get("instructions_en"),
        teachback_passed=s.teachback.passed if s.teachback else None,
    )


@router.get("/patients/me", response_model=PatientMeResponse)
async def patient_me(request: Request) -> PatientMeResponse:
    patient = auth.require_patient(request)
    visits = [visit_for(s) for s in db.list_patient_sessions(patient["id"])]
    return PatientMeResponse(patient=auth.patient_out(patient), visits=visits)


@router.post("/patients/logout")
async def patient_logout(request: Request) -> dict[str, bool]:
    token = (request.headers.get(auth.PATIENT_HEADER) or "").strip()
    if token:
        db.delete_patient_token(token)
    return {"ok": True}


@router.post("/staff/login", response_model=StaffLoginResponse)
async def staff_login(request: Request, body: StaffLoginRequest) -> StaffLoginResponse:
    auth.check_pin(request, body.pin)
    token = auth.new_token()
    expires = auth.iso(auth.staff_expiry())
    db.add_staff_token(token, auth.now_iso(), expires)
    return StaffLoginResponse(token=token, expires_at=expires)
