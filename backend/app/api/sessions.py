"""Kiosk sessions, demo samples and the agent trace (ARCHITECTURE section 5).

    POST /api/sessions                     CreateSessionRequest -> Session          (stub, 501)
    GET  /api/sessions/{id}                -> Session                               (stub, 501)
    POST /api/sessions/{id}/utterance      UtteranceRequest -> TurnResult           (stub, 501)
    GET  /api/samples                      -> Sample[]                              (stub, 501)
    GET  /api/trace?session_id=            -> TraceEvent[]                          (implemented)

Implementations should delegate to `orchestrator.engine` (create_session, handle_utterance)
and `db.get_session`.
"""

from __future__ import annotations

from fastapi import APIRouter

from .. import db
from ..errors import not_implemented
from ..models import CreateSessionRequest, Sample, Session, TraceEvent, TurnResult, UtteranceRequest

router = APIRouter(prefix="/api", tags=["sessions"])


@router.post("/sessions", response_model=Session)
async def create_session(body: CreateSessionRequest) -> Session:
    raise not_implemented("POST /api/sessions")


@router.get("/sessions/{session_id}", response_model=Session)
async def get_session(session_id: str) -> Session:
    raise not_implemented("GET /api/sessions/{id}")


@router.post("/sessions/{session_id}/utterance", response_model=TurnResult)
async def post_utterance(session_id: str, body: UtteranceRequest) -> TurnResult:
    raise not_implemented("POST /api/sessions/{id}/utterance")


@router.get("/samples", response_model=list[Sample])
async def list_samples() -> list[Sample]:
    raise not_implemented("GET /api/samples")


@router.get("/trace", response_model=list[TraceEvent])
async def get_trace(session_id: str | None = None, limit: int = 500) -> list[TraceEvent]:
    """Agent steps, oldest first; all sessions when `session_id` is omitted."""
    return db.list_trace(session_id=session_id, limit=max(1, min(limit, 2000)))
