"""`WS /ws/hospital`: server -> client hospital events (ARCHITECTURE section 5).

Every message is `{"type": <HospitalEventType>, "data": {...}}`. Payload per type:

    queue.updated      QueueItem      (the item that was added or changed; clients may refetch /api/queue)
    token.called       QueueItem      (status "called"; the board announces it in ta/hi/en)
    redflag.alert      {"session_id", "emergency_ref", "language", "patient_name", "age",
                        "red_flags": RedFlag[], "card": {what, since, who}, "counter": int | null,
                        "wait_position": int | null, "ts", "ack_at"}  (no mobile, no transcript)
    counter.updated    {"counters": [GET /api/counters item minus mobile_masked and
                        transcript_native], "waitlist_count": int}
    grievance.created  Grievance
    trace              TraceEvent     (published automatically by orchestrator.trace)

Publish from anywhere (sync or async code) with `publish_event(type, data)`; it is a
no-op when nobody is connected or there is no running event loop. Client messages are
read and ignored (clients may send "ping" to keep proxies happy).
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from ..models import HospitalEvent, HospitalEventType

log = logging.getLogger(__name__)

router = APIRouter(tags=["ws"])


class HospitalHub:
    def __init__(self) -> None:
        self._clients: set[WebSocket] = set()
        self._tasks: set[asyncio.Task[None]] = set()  # strong refs to in-flight broadcasts

    @property
    def client_count(self) -> int:
        return len(self._clients)

    async def connect(self, websocket: WebSocket) -> None:
        self._clients.add(websocket)  # before accept, so no event is missed after the handshake
        try:
            await websocket.accept()
        except Exception:
            self._clients.discard(websocket)
            raise

    def disconnect(self, websocket: WebSocket) -> None:
        self._clients.discard(websocket)

    async def broadcast(self, type_: HospitalEventType, data: dict[str, Any] | BaseModel) -> None:
        payload = data.model_dump(mode="json") if isinstance(data, BaseModel) else data
        message = HospitalEvent(type=type_, data=payload).model_dump(mode="json")
        for websocket in list(self._clients):
            try:
                await websocket.send_json(message)
            except Exception:  # noqa: BLE001 - a dead socket must not break the others
                self.disconnect(websocket)

    def publish(self, type_: HospitalEventType, data: dict[str, Any] | BaseModel) -> None:
        if not self._clients:
            return
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        task = loop.create_task(self.broadcast(type_, data))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)


hub = HospitalHub()


def publish_event(type_: HospitalEventType, data: dict[str, Any] | BaseModel) -> None:
    """Fire-and-forget broadcast to every connected hospital screen."""
    hub.publish(type_, data)


@router.websocket("/ws/hospital")
async def hospital_socket(websocket: WebSocket) -> None:
    await hub.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        hub.disconnect(websocket)
