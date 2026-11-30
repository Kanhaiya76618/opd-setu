"""Follow-up question bank (ARCHITECTURE section 2; research section 1c): max 5 per patient.

Order:
1. clarifying questions for ambiguous lay words (ghabrahat, mayakkam/chakkar), before
   anything else and before routing (research §1b "Ambiguity rules", §6.7);
2. core: duration -> severity (1-5) -> current medicines -> allergies (always asked, never
   skipped unless already answered; research §1c, Flores 2003);
3. specialty add-ons for the department guess, in the listed order.

Prompt text per language lives in `prompts.py` under the same id. `field` is an `Intake`
field or `extra.<key>`; yes/no answers land as True/False in `Intake.extra`, and the red-flag
gate raises a flag for the danger questions (see `redflags_data.RedFlagRule.answers`).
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
    needs_symptoms: tuple[str, ...] = ()  # asked only if one of these symptoms is present
    danger: bool = False  # "yes" raises a red flag at the gate
    child_only: bool = False  # asked only when the patient is confidently a child


# word key (lexicon.AMBIGUOUS_WORDS) -> clarifying question
CLARIFYING_FOLLOWUPS: dict[str, FollowUpSpec] = {
    "ghabrahat": FollowUpSpec("ambiguous_ghabrahat", "extra.ghabrahat_danger", "yes_no", danger=True),
    "mayakkam": FollowUpSpec("ambiguous_mayakkam", "extra.mayakkam_fainted", "yes_no", danger=True),
}

CORE_FOLLOWUPS = [
    FollowUpSpec("duration", "duration_days", "speech"),
    FollowUpSpec("severity", "severity_1to5", "speech"),
    FollowUpSpec("medicines", "medicines", "speech"),
    FollowUpSpec("allergies", "allergies", "speech"),
]

# Research §1c specialty add-ons. Order matters: only the first one or two fit in 5 questions.
SPECIALTY_FOLLOWUPS = [
    # General medicine
    FollowUpSpec("gm_chronic", "extra.chronic_illness", "speech", ("general",)),
    FollowUpSpec("gm_fever_chills", "extra.fever_chills", "yes_no", ("general",), ("fever",)),
    FollowUpSpec("gm_cough_blood", "extra.cough_blood", "yes_no", ("general",), ("cough",), danger=True),
    FollowUpSpec("gm_weight_loss", "extra.weight_loss", "yes_no", ("general",)),
    # Dental
    FollowUpSpec("dental_swelling", "extra.dental_swelling", "yes_no", ("dental",)),
    FollowUpSpec("dental_hot_cold", "extra.dental_hot_cold", "yes_no", ("dental",)),
    FollowUpSpec("dental_airway", "extra.dental_airway", "yes_no", ("dental",), danger=True),
    # Dermatology
    FollowUpSpec("skin_spreading", "extra.skin_spreading", "yes_no", ("derm",)),
    FollowUpSpec("derm_new_medicine", "extra.derm_new_medicine", "yes_no", ("derm",)),
    FollowUpSpec("derm_mucosal_sores", "extra.derm_mucosal_sores", "yes_no", ("derm",), danger=True),
    # ENT
    FollowUpSpec("ent_discharge", "extra.ent_discharge", "yes_no", ("ent",)),
    FollowUpSpec("ent_hearing_sudden", "extra.ent_hearing_sudden", "yes_no", ("ent",)),
    FollowUpSpec("ent_danger", "extra.ent_danger", "yes_no", ("ent",), danger=True),
    # Eye
    FollowUpSpec("eye_injury", "extra.eye_injury", "yes_no", ("eye",), danger=True),
    FollowUpSpec("eye_sudden_vision_loss", "extra.eye_sudden_vision_loss", "yes_no", ("eye",), danger=True),
    FollowUpSpec("eye_one_or_both", "extra.eye_one_or_both", "speech", ("eye",)),
    # Orthopaedics
    FollowUpSpec("ortho_injury", "extra.ortho_injury", "yes_no", ("ortho",)),
    FollowUpSpec("ortho_back_bladder", "extra.ortho_back_bladder", "yes_no", ("ortho",), ("back_pain",), danger=True),
    FollowUpSpec("ortho_weight_bearing", "extra.ortho_weight_bearing", "yes_no", ("ortho",)),
    # OBG
    FollowUpSpec("obg_pregnant", "pregnant", "yes_no", ("obg",)),
    FollowUpSpec("obg_bleeding", "extra.obg_bleeding", "yes_no", ("obg",), danger=True),
    FollowUpSpec("obg_baby_moving_less", "extra.obg_baby_moving_less", "yes_no", ("obg",), danger=True),
    # Paediatrics (WHO IMCI general danger signs, asked so that "yes" = danger)
    FollowUpSpec("child_cannot_drink", "extra.child_cannot_drink", "yes_no", ("paeds",), danger=True, child_only=True),
    FollowUpSpec("child_vomits_all", "extra.child_vomits_all", "yes_no", ("paeds",), danger=True, child_only=True),
    FollowUpSpec("child_fits", "extra.child_fits", "yes_no", ("paeds",), danger=True, child_only=True),
    FollowUpSpec("child_very_sleepy", "extra.child_very_sleepy", "yes_no", ("paeds",), danger=True, child_only=True),
]

ALL_FOLLOWUPS = [*CLARIFYING_FOLLOWUPS.values(), *CORE_FOLLOWUPS, *SPECIALTY_FOLLOWUPS]

DANGER_IDS = frozenset(spec.id for spec in ALL_FOLLOWUPS if spec.danger)
SPECS_BY_ID = {spec.id: spec for spec in ALL_FOLLOWUPS}
