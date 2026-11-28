"""Symptom / body-site lexicon in ta, hi and en, including romanised spellings
(ARCHITECTURE sections 2 and 4). STUB: data to be filled by the clinical agent.

Used by `agents.intake` (extraction) and `agents.triage` (department routing).
Match on lower-cased, whitespace-normalised text; include Tamil and Devanagari script AND
romanised forms (e.g. "pal vali", "daant dard") because browser STT output varies.
"""

from __future__ import annotations

from ..models import DepartmentId, Language

# canonical symptom (English, snake_case) -> language -> surface forms
SYMPTOMS: dict[str, dict[Language, list[str]]] = {}

# canonical symptom -> departments it points to, with a weight (0..1)
SYMPTOM_DEPARTMENTS: dict[str, dict[DepartmentId, float]] = {}

# canonical body site -> language -> surface forms
BODY_SITES: dict[str, dict[Language, list[str]]] = {}

# yes / no words per language, for consent and read-back confirmation ("sari", "haan", ...)
YES_WORDS: dict[Language, list[str]] = {}
NO_WORDS: dict[Language, list[str]] = {}
