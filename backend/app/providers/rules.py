"""Rules "provider": the no-key path (ARCHITECTURE section 3). STUB.

With no LLM key, understanding comes from the clinical lexicon (`clinical/lexicon.py`),
language output from templates (`clinical/prompts.py`), and translation is unavailable
(`interpreter.translate` raises `KeyNotSet`). Agents may call the helpers here for
shared rule utilities such as number/duration normalisation in ta/hi/en (incl. romanised).
"""

from __future__ import annotations

from ..models import Language


class RulesProvider:
    """Deterministic helpers shared by agents. Never makes a network call."""

    name = "rules"

    def parse_number(self, text: str, language: Language) -> float | None:
        """Spoken number in ta/hi/en (digits, words, romanised) -> value, or None."""
        raise NotImplementedError("RulesProvider.parse_number (ARCHITECTURE section 3)")

    def parse_duration_days(self, text: str, language: Language) -> float | None:
        """Duration phrases such as "3 naal", "do din", "since last week" -> days, or None."""
        raise NotImplementedError("RulesProvider.parse_duration_days (ARCHITECTURE section 3)")
