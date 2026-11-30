"""OPD queue and doctor calls (ARCHITECTURE section 5).

    GET  /api/queue?department=dental      -> QueueItem[] (today). Who sees what:
                                              doctor token: only their own department, full
                                              names and summaries (`department` is ignored);
                                              desk token: every department (or `department`),
                                              in full; no token: the public board, names as
                                              initials and summary_en null
    POST /api/queue/{token}/call  [doctor] -> QueueItem (status "called"); 403 doctor_only for
                                              the desk, 403 wrong_department for another
                                              department's token; publishes `token.called` =
                                              QueueItem + announcements {ta,hi,en} and
                                              `queue.updated`
"""

from __future__ import annotations

from fastapi import APIRouter, Request

from .. import auth, db
from ..errors import ApiError
from ..models import DepartmentId, QueueItem
from ..orchestrator import engine

router = APIRouter(prefix="/api", tags=["queue"])


@router.get("/queue", response_model=list[QueueItem])
async def list_queue(request: Request, department: DepartmentId | None = None) -> list[QueueItem]:
    staff = auth.staff_from_request(request)
    if staff is not None and staff.role == "doctor":
        return db.list_queue(department=staff.department)
    items = db.list_queue(department=department)
    if staff is None:  # public board: initials only, no clinical summary
        for item in items:
            item.patient_name = auth.initials(item.patient_name)
            item.summary_en = None
    return items


@router.post("/queue/{token}/call", response_model=QueueItem)
async def call_token(request: Request, token: str) -> QueueItem:
    staff = auth.require_doctor(request)
    item = db.get_queue_item(token)
    if item is None:
        raise ApiError(404, "not_found", f"Token {token} is not in today's queue")
    auth.require_department(staff, item.department)
    return await engine.call_token(token, registry=request.app.state.registry)
