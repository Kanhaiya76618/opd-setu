"""OPD queue and doctor calls (ARCHITECTURE section 5). STUB.

    GET  /api/queue?department=dental      -> QueueItem[] (all departments if omitted)
    POST /api/queue/{token}/call           -> QueueItem (status "called"; publish `token.called`)

Storage helpers: `db.list_queue`, `db.get_queue_item`, `db.upsert_queue_item`.
Broadcast: `api.ws.publish_event("token.called", item)`.
"""

from __future__ import annotations

from fastapi import APIRouter

from ..errors import not_implemented
from ..models import DepartmentId, QueueItem

router = APIRouter(prefix="/api", tags=["queue"])


@router.get("/queue", response_model=list[QueueItem])
async def list_queue(department: DepartmentId | None = None) -> list[QueueItem]:
    raise not_implemented("GET /api/queue")


@router.post("/queue/{token}/call", response_model=QueueItem)
async def call_token(token: str) -> QueueItem:
    raise not_implemented("POST /api/queue/{token}/call")
