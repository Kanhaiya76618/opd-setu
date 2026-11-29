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


CORE_FOLLOWUPS = [
    FollowUpSpec("duration", "duration_days", "speech"), FollowUpSpec("severity", "severity_1to5", "speech"),
    FollowUpSpec("medicines", "medicines", "speech"), FollowUpSpec("allergies", "allergies", "speech"),
]
SPECIALTY_FOLLOWUPS = [
    FollowUpSpec("dental_swelling", "extra.dental_swelling", "yes_no", ("dental",)),
    FollowUpSpec("skin_spreading", "extra.skin_spreading", "yes_no", ("derm",)),
    FollowUpSpec("ent_discharge", "extra.ent_discharge", "yes_no", ("ent",)),
    FollowUpSpec("eye_injury", "extra.eye_injury", "yes_no", ("eye",)),
    FollowUpSpec("ortho_injury", "extra.ortho_injury", "yes_no", ("ortho",)),
    FollowUpSpec("obg_bleeding", "extra.obg_bleeding", "yes_no", ("obg",)),
    FollowUpSpec("child_drinking", "extra.child_drinking", "yes_no", ("paeds",)),
]
