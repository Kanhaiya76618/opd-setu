"""Agent trace (ARCHITECTURE sections 3 and 7): "Every step leaves a TraceEvent."

    ctx = AgentContext(session=session)            # providers default to the global registry
    sw = ctx.stopwatch()
    ...do work...
    ctx.trace("TriageAgent", "route", "complaint: tooth pain", "dental 0.86",
              provider="rules", decided_by="rules", latency_ms=sw.ms)
    turn = TurnResult(session=session, transcript=text, trace=ctx.events)

Each event is stored in SQLite (`trace` table, read back by `GET /api/trace`) and
broadcast on `WS /ws/hospital` as `{"type": "trace", "data": TraceEvent}`.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from .. import db
from ..models import Session, TraceEvent
from ..providers.registry import ProviderRegistry, get_registry

SUMMARY_LIMIT = 280  # keep trace rows short; never dump full transcripts


def _clip(text: object, limit: int = SUMMARY_LIMIT) -> str:
    value = " ".join(str(text).split())
    return value if len(value) <= limit else value[: limit - 1] + "…"


def trace(
    agent: str,
    action: str,
    input_summary: object = "",
    output_summary: object = "",
    provider: str = "rules",
    decided_by: str = "rules",
    latency_ms: float = 0.0,
    *,
    session_id: str | None = None,
    publish: bool = True,
) -> TraceEvent:
    """Record one agent step: store it, broadcast it, return it."""
    event = TraceEvent(
        session_id=session_id,
        agent=agent,
        action=action,
        input_summary=_clip(input_summary),
        output_summary=_clip(output_summary),
        provider=provider,
        decided_by=decided_by,
        latency_ms=round(float(latency_ms), 1),
    )
    db.add_trace(event)
    if publish:
        from ..api.ws import publish_event

        publish_event("trace", event)
    return event


class Stopwatch:
    """`sw = Stopwatch(); ...; sw.ms` -> elapsed milliseconds."""

    def __init__(self) -> None:
        self._start = time.perf_counter()

    @property
    def ms(self) -> float:
        return (time.perf_counter() - self._start) * 1000.0


@dataclass
class AgentContext:
    """Passed to every agent (section 7): the session, the provider registry, and trace()."""

    session: Session | None = None
    providers: ProviderRegistry = field(default_factory=get_registry)
    events: list[TraceEvent] = field(default_factory=list)
    # False = dry run (sample rehearsal): events are kept in `events` only, never stored
    # in SQLite or broadcast.
    record: bool = True

    @property
    def session_id(self) -> str | None:
        return self.session.id if self.session else None

    def trace(
        self,
        agent: str,
        action: str,
        input_summary: object = "",
        output_summary: object = "",
        provider: str = "rules",
        decided_by: str = "rules",
        latency_ms: float = 0.0,
    ) -> TraceEvent:
        if self.record:
            event = trace(
                agent,
                action,
                input_summary,
                output_summary,
                provider,
                decided_by,
                latency_ms,
                session_id=self.session_id,
            )
        else:
            event = TraceEvent(
                session_id=self.session_id,
                agent=agent,
                action=action,
                input_summary=_clip(input_summary),
                output_summary=_clip(output_summary),
                provider=provider,
                decided_by=decided_by,
                latency_ms=round(float(latency_ms), 1),
            )
        self.events.append(event)
        return event

    @staticmethod
    def stopwatch() -> Stopwatch:
        return Stopwatch()
