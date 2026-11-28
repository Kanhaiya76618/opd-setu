"""RedFlagGate (ARCHITECTURE sections 2 and 7): RULES ONLY. STUB.

`check(ctx, text, intake) -> list[RedFlag]`
Safety-critical: chest pain, breathlessness, unconsciousness, heavy bleeding, stroke signs,
seizure, pregnancy bleeding, child danger signs (`clinical/redflags_data.py`, ta/hi/en incl.
romanised). Never calls an LLM. Any flag -> emergency screen ("go to Counter 1 now") and
`redflag.alert` to the desk; the patient is never routed to an OPD queue.
Call `ctx.trace("RedFlagGate", "check", ..., provider="rules", decided_by="rules")`.
"""

from __future__ import annotations

from ..models import Intake, RedFlag
from ..orchestrator.trace import AgentContext


async def check(ctx: AgentContext, text: str, intake: Intake) -> list[RedFlag]:
    raise NotImplementedError("redflags.check (ARCHITECTURE section 7)")
