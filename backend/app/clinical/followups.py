"""Follow-up question bank (ARCHITECTURE section 2): max 5 per patient, fixed order.
STUB: data to be filled by the clinical agent.

Order: duration -> severity -> medicines -> allergies -> one specialty-specific question.
Prompt text per language lives in `prompts.py`; this module holds ids, the Intake field
each answer fills, and which departments a specialty question applies to.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..models import DepartmentId, Expects

MAX_FOLLOWUPS = 5


@dataclass(frozen=True)
class FollowUpSpec:
    id: str
    field: str  # Intake field or "extra.<key>"
    expects: Expects
    departments: tuple[DepartmentId, ...] = ()  # empty = asked for everyone


CORE_FOLLOWUPS: list[FollowUpSpec] = []
SPECIALTY_FOLLOWUPS: list[FollowUpSpec] = []
