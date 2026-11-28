"""Red-flag patterns (ARCHITECTURE section 2): RULES ONLY, safety critical.
STUB: data to be filled by the clinical agent, with tests for every code.

Codes: chest_pain, breathlessness, unconscious, heavy_bleeding, stroke_signs, seizure,
pregnancy_bleeding, child_danger_signs. Include Tamil/Devanagari script and romanised forms.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..models import Language


@dataclass(frozen=True)
class RedFlagRule:
    code: str
    label_en: str
    labels_native: dict[Language, str]
    patterns: dict[Language, list[str]] = field(default_factory=dict)
    # e.g. pregnancy_bleeding needs intake.pregnant; child_danger_signs needs age_group "child"
    requires: tuple[str, ...] = ()


RED_FLAG_RULES: list[RedFlagRule] = []
