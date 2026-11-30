"""Emergency counters (ARCHITECTURE section 5). Desk only: 401 staff_login_required without a
staff token, 403 desk_only for a doctor token.

A red flag allocates the lowest free counter 1..N (`EMERGENCY_COUNTERS`, default 3) in one
SQLite write transaction; with every counter busy the patient joins a FIFO waitlist and staff
go to them.

    GET  /api/counters                -> {"counters": [{id, status: "free"|"busy", session_id,
                                          assigned_at, emergency_ref, patient_name, age,
                                          mobile_masked, card: {what, since, who}, red_flags,
                                          transcript_native}],
                                          "waitlist": [{position, session_id, emergency_ref,
                                          patient_name, since_ts}]}
    GET  /api/counters/{id}           -> one counter with its occupant's full handoff (also
                                          language, ts, ack_at)
    POST /api/counters/{id}/release   -> that counter after release: the occupant's alert is
                                          acknowledged, the first waitlisted patient (FIFO) is
                                          assigned to it in the same transaction and their
                                          session prompt becomes "Go to Counter {n} now";
                                          publishes `counter.updated`
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Request

from .. import auth
from ..orchestrator import engine

router = APIRouter(prefix="/api/counters", tags=["counters"], dependencies=[Depends(auth.require_desk)])


@router.get("")
async def list_counters() -> dict[str, Any]:
    return engine.counters_snapshot()


@router.get("/{counter_id}")
async def get_counter(counter_id: int) -> dict[str, Any]:
    return engine.counter_detail(counter_id)


@router.post("/{counter_id}/release")
async def release_counter(request: Request, counter_id: int) -> dict[str, Any]:
    return await engine.release_counter(counter_id, registry=request.app.state.registry)

