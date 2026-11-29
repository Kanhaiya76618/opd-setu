"""OPD queue and doctor calls (ARCHITECTURE section 5).

    GET  /api/queue?department=dental      -> QueueItem[] (today; all departments if omitted)
    POST /api/queue/{token}/call           -> QueueItem (status "called"); publishes
                                              `token.called` = QueueItem + announcements {ta,hi,en}
                                              and `queue.updated`
"""

from __future__ import annotations

from fastapi import APIRouter, Request

from .. import db
from ..models import DepartmentId, QueueItem
from ..orchestrator import engine

router = APIRouter(prefix="/api", tags=["queue"])


@router.get("/queue", response_model=list[QueueItem])
async def list_queue(department: DepartmentId | None = None) -> list[QueueItem]:
    return db.list_queue(department=department)


@router.post("/queue/{token}/call", response_model=QueueItem)
async def call_token(request: Request, token: str) -> QueueItem:
    return await engine.call_token(token, registry=request.app.state.registry)
