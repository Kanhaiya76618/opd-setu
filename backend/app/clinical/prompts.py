"""Spoken/display templates in ta, hi and en (ARCHITECTURE sections 1, 2 and 4).
STUB: templates to be filled by the prompts agent. No LLM is needed for any of these.

Keys are stable ids used by the engine and agents, e.g. "consent", "ask_name",
"ask_complaint", "readback", "token_issued", "emergency", "teachback_question",
followup ids from `followups.py`, medicine-instruction fragments.
Use `str.format` placeholders ({name}, {token}, {room}, ...).
"""

from __future__ import annotations

from ..models import Language

SAFETY_COPY_EN = (
    "OPD Setu does not diagnose. It helps you reach the right doctor and understand their advice."
)

# template id -> language -> text
PROMPTS: dict[str, dict[Language, str]] = {}


def render(template_id: str, lang: Language, **values: object) -> str:
    """Fill a template in `lang`."""
    raise NotImplementedError("prompts.render (ARCHITECTURE section 4)")
