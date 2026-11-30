"""Kiosk sessions, evidence clips, demo samples, alerts and the agent trace (ARCHITECTURE s.5).

    POST /api/sessions                     CreateSessionRequest -> Session. Needs a valid
                                           X-Patient-Token (linked to that patient, name known,
                                           consent goes straight to the complaint) unless
                                           `demo: true` (scripted samples; intake.extra.demo,
                                           never linked); else 401 patient_login_required
    GET  /api/sessions/{id}                -> Session (emergency_counter / wait position as
                                           of now, so a polling kiosk sees a reassignment)
    POST /api/sessions/{id}/utterance      UtteranceRequest -> TurnResult
    POST /api/sessions/{id}/audio          multipart file + turn -> {"clip_id"}  (after consent)
    GET  /api/clips/{clip_id}              -> audio bytes
    GET  /api/samples                      -> Sample[]
    GET  /api/alerts                [desk] -> recent redflag.alert payloads, newest first
    POST /api/alerts/{session_id}/ack [desk] -> that alert with ack_at
    GET  /api/trace?session_id=            -> TraceEvent[] (without session_id: desk only)
"""

from __future__ import annotations

import re
import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import FileResponse

from .. import auth, db, samples
from ..errors import ApiError
from ..models import (
    CreateSessionRequest,
    Sample,
    Session,
    TraceEvent,
    TurnResult,
    UtteranceRequest,
)
from ..orchestrator import engine

router = APIRouter(prefix="/api", tags=["sessions"])

MAX_CLIP_BYTES = 10 * 1024 * 1024
CLIP_TYPES = {"webm": "audio/webm", "ogg": "audio/ogg", "wav": "audio/wav", "mp4": "audio/mp4",
              "m4a": "audio/mp4", "mpeg": "audio/mpeg", "mp3": "audio/mpeg"}
_CLIP_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,80}$")


def _clips_dir():
    path = db.data_dir() / "clips"
    path.mkdir(parents=True, exist_ok=True)
    return path


@router.post("/sessions", response_model=Session)
async def create_session(request: Request, body: CreateSessionRequest) -> Session:
    if body.demo:  # a labelled scripted sample: never linked to a patient
        return await engine.create_session(body.language, body.channel,
                                           registry=request.app.state.registry, demo=True)
    patient = auth.require_patient(request)
    return await engine.create_session(body.language, body.channel, registry=request.app.state.registry,
                                       patient=patient)


@router.get("/sessions/{session_id}", response_model=Session)
async def get_session(session_id: str) -> Session:
    return engine.with_live_counter(engine.get_session_or_404(session_id))


@router.post("/sessions/{session_id}/utterance", response_model=TurnResult)
async def post_utterance(request: Request, session_id: str, body: UtteranceRequest) -> TurnResult:
    return await engine.handle_utterance(
        session_id, body.text, body.source, registry=request.app.state.registry,
        confidence=body.confidence,
    )


def _extension(file: UploadFile) -> str:
    ctype = (file.content_type or "").split(";")[0].strip().lower()
    for ext, mime in CLIP_TYPES.items():
        if ctype == mime or ctype == f"audio/{ext}" or ctype == f"video/{ext}":
            return ext
    name = (file.filename or "").rsplit(".", 1)[-1].lower()
    if name in CLIP_TYPES:
        return name
    raise ApiError(415, "unsupported_media_type", "Upload webm, ogg, wav or mp4 audio.")


@router.post("/sessions/{session_id}/audio")
async def upload_audio(
    session_id: str,
    file: Annotated[UploadFile, File()],
    turn: Annotated[int, Form()],
) -> dict[str, str]:
    """The patient's own words as evidence; only after spoken consent (or in an emergency)."""
    session = engine.get_session_or_404(session_id)
    if not session.intake.extra.get("consent") and session.stage != "emergency":
        raise ApiError(409, "consent_required", "Audio is kept only after the patient consents.")
    ext = _extension(file)
    data = await file.read(MAX_CLIP_BYTES + 1)
    if len(data) > MAX_CLIP_BYTES:
        raise ApiError(413, "payload_too_large", "Clip is larger than 10 MB.")
    if not data:
        raise ApiError(400, "empty_file", "The audio file is empty.")
    clip_id = f"{session_id}-{turn}-{uuid.uuid4().hex[:6]}"
    (_clips_dir() / f"{clip_id}.{ext}").write_bytes(data)
    engine.attach_clip(session_id, turn, clip_id)
    return {"clip_id": clip_id}


@router.get("/clips/{clip_id}")
async def get_clip(clip_id: str) -> FileResponse:
    if not _CLIP_ID_RE.match(clip_id):
        raise ApiError(404, "not_found", "No such clip")
    for path in _clips_dir().glob(f"{clip_id}.*"):
        ext = path.suffix.lstrip(".")
        return FileResponse(path, media_type=CLIP_TYPES.get(ext, "application/octet-stream"),
                            headers={"Cache-Control": "private, max-age=3600"})
    raise ApiError(404, "not_found", "No such clip")


@router.get("/samples", response_model=list[Sample])
async def list_samples(request: Request) -> list[Sample]:
    return await samples.list_samples(request.app.state.registry)


@router.get("/alerts", dependencies=[Depends(auth.require_desk)])
async def list_alerts(limit: int = 50) -> list[dict[str, Any]]:
    """Recent red-flag alerts (newest first) so the desk survives a reload."""
    return db.list_alerts(limit=max(1, min(limit, 200)))


@router.post("/alerts/{session_id}/ack", dependencies=[Depends(auth.require_desk)])
async def ack_alert(session_id: str) -> dict[str, Any]:
    """Emergency staff have the patient: mark the alert acknowledged (`ack_at`)."""
    alert = db.ack_alert(session_id, auth.now_iso())
    if alert is None:
        raise ApiError(404, "not_found", f"No alert for session {session_id}")
    return alert


@router.get("/trace", response_model=list[TraceEvent])
async def get_trace(request: Request, session_id: str | None = None, limit: int = 500) -> list[TraceEvent]:
    """Agent steps, oldest first; all sessions (desk only) when `session_id` is omitted."""
    if not session_id:
        auth.require_desk(request)
    return db.list_trace(session_id=session_id, limit=max(1, min(limit, 2000)))
