"""OPD queue and doctor calls (ARCHITECTURE section 5).

    GET  /api/queue?department=dental      -> QueueItem[] (today; all departments if omitted;
                                              patient_name is initials and summary_en
                                              is null unless X-Staff-Token)
    POST /api/queue/{token}/call  [staff]  -> QueueItem (status "called"); publishes
                                              `token.called` = QueueItem + announcements {ta,hi,en}
                                              and `queue.updated`
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from .. import auth

from .. import db
from ..models import DepartmentId, QueueItem
from ..orchestrator import engine

router = APIRouter(prefix="/api", tags=["queue"])


@router.get("/queue", response_model=list[QueueItem])
async def list_queue(request: Request, department: DepartmentId | None = None) -> list[QueueItem]:
    items = db.list_queue(department=department)
    if not auth.is_staff(request):  # public board: initials only, no clinical summary
        for item in items:
            item.patient_name = auth.initials(item.patient_name)
            item.summary_en = None
    return items


@router.post("/queue/{token}/call", response_model=QueueItem, dependencies=[Depends(auth.require_staff)])
async def call_token(request: Request, token: str) -> QueueItem:
    return await engine.call_token(token, registry=request.app.state.registry)
