"""Runtime provider selection (ARCHITECTURE sections 3, 5 `/api/status`, 8).

Which provider serves each capability, decided from the environment:

    stt        sarvam (SARVAM_API_KEY)                      else "browser" (Web Speech API)
    tts        sarvam  >  piper (bundled voices present)    else "browser" (speechSynthesis)
    translate  sarvam  >  gemini  >  openai                 else "none"   (-> 503 key_not_set)
    llm        LLM_PROVIDER=auto: gemini > openai > sarvam  else "rules"
               LLM_PROVIDER=<name>: that provider if its key is set, else "rules"

Agents get the registry through `AgentContext.providers` and ask for a provider instance
(`llm()`, `translator()`, `stt()`, `tts(lang)`); `None` means "use rules/templates" or,
for translation, raise `KeyNotSet`.
"""

from __future__ import annotations

import importlib.util
from functools import lru_cache
from pathlib import Path
from typing import Literal

from ..config import Settings, get_settings
from ..models import KeyStatus, Language, ProviderStatus, StatusResponse
from .base import LLMProvider, STTProvider, TranslateProvider, TTSProvider

STTName = Literal["sarvam", "browser"]
TTSName = Literal["sarvam", "piper", "browser"]
TranslateName = Literal["sarvam", "gemini", "openai", "none"]
LLMName = Literal["gemini", "openai", "sarvam", "rules"]

_LLM_AUTO_ORDER: tuple[LLMName, ...] = ("gemini", "openai", "sarvam")
_TRANSLATE_ORDER: tuple[TranslateName, ...] = ("sarvam", "gemini", "openai")

# Piper voice filename prefix -> language, e.g. "ta_IN-google-medium.onnx" -> "ta".
_PIPER_LOCALES: dict[str, Language] = {"ta_": "ta", "hi_": "hi", "en_": "en"}


def piper_installed() -> bool:
    """True when the `piper` package is importable (checked without importing onnxruntime)."""
    try:
        return importlib.util.find_spec("piper") is not None
    except (ImportError, ValueError):
        return False


def find_piper_voices(voices_dir: Path) -> dict[Language, Path]:
    """Map language -> `.onnx` voice file for voices that also have their `.onnx.json`."""
    found: dict[Language, Path] = {}
    if not voices_dir.is_dir():
        return found
    for onnx in sorted(voices_dir.glob("*.onnx")):
        if not onnx.with_name(onnx.name + ".json").is_file() or onnx.stat().st_size == 0:
            continue
        for prefix, lang in _PIPER_LOCALES.items():
            if onnx.name.startswith(prefix) and lang not in found:
                found[lang] = onnx
    return found


class ProviderRegistry:
    def __init__(self, settings: Settings, *, piper_available: bool | None = None) -> None:
        self.settings = settings
        self.keys: dict[str, bool] = {
            "sarvam": bool(settings.sarvam_api_key),
            "gemini": bool(settings.gemini_api_key),
            "openai": bool(settings.openai_api_key),
        }
        installed = piper_installed() if piper_available is None else piper_available
        self.piper_voices: dict[Language, Path] = (
            find_piper_voices(settings.piper_voices_dir) if installed else {}
        )
        self._cache: dict[str, object] = {}

    # ------------------------------------------------------------------ names

    @property
    def stt_name(self) -> STTName:
        return "sarvam" if self.keys["sarvam"] else "browser"

    @property
    def tts_name(self) -> TTSName:
        if self.keys["sarvam"]:
            return "sarvam"
        if self.piper_voices:
            return "piper"
        return "browser"

    def tts_name_for(self, language: Language) -> TTSName:
        """Per-language TTS: Piper only counts if that language's voice is bundled."""
        if self.keys["sarvam"]:
            return "sarvam"
        if language in self.piper_voices:
            return "piper"
        return "browser"

    @property
    def translate_name(self) -> TranslateName:
        for name in _TRANSLATE_ORDER:
            if self.keys[name]:
                return name
        return "none"

    @property
    def llm_name(self) -> LLMName:
        choice = self.settings.llm_provider
        if choice == "rules":
            return "rules"
        if choice in _LLM_AUTO_ORDER:
            return choice if self.keys[choice] else "rules"  # type: ignore[return-value]
        for name in _LLM_AUTO_ORDER:
            if self.keys[name]:
                return name
        return "rules"

    @property
    def has_llm(self) -> bool:
        return self.llm_name != "rules"

    # ------------------------------------------------------------------ instances

    def _instance(self, name: str) -> object:
        """One cached instance per provider (Piper keeps its loaded voices)."""
        if name in self._cache:
            return self._cache[name]
        from .gemini import GeminiProvider
        from .openai_llm import OpenAIProvider
        from .sarvam import SarvamProvider

        instance: object
        if name == "sarvam":
            instance = SarvamProvider(self.settings.sarvam_api_key)
        elif name == "gemini":
            instance = GeminiProvider(self.settings.gemini_api_key)
        elif name == "openai":
            instance = OpenAIProvider(self.settings.openai_api_key)
        elif name == "piper":
            from .piper import PiperProvider

            instance = PiperProvider(self.piper_voices)
        else:
            raise ValueError(f"unknown provider {name!r}")
        self._cache[name] = instance
        return instance

    def provider(self, name: str) -> object:
        """A configured provider by name (callers check `keys` first)."""
        return self._instance(name)

    def llm(self) -> LLMProvider | None:
        name = self.llm_name
        return None if name == "rules" else self._instance(name)  # type: ignore[return-value]

    def translator(self) -> TranslateProvider | None:
        name = self.translate_name
        return None if name == "none" else self._instance(name)  # type: ignore[return-value]

    def stt(self) -> STTProvider | None:
        return self._instance("sarvam") if self.stt_name == "sarvam" else None  # type: ignore[return-value]

    def tts(self, language: Language) -> TTSProvider | None:
        name = self.tts_name_for(language)
        return None if name == "browser" else self._instance(name)  # type: ignore[return-value]

    def tts_chain(self, language: Language) -> list[TTSProvider]:
        """Server voices to try in order: Sarvam (key) then Piper (bundled voice)."""
        chain: list[TTSProvider] = []
        if self.keys["sarvam"]:
            chain.append(self._instance("sarvam"))  # type: ignore[arg-type]
        if language in self.piper_voices:
            chain.append(self._instance("piper"))  # type: ignore[arg-type]
        return chain

    # ------------------------------------------------------------------ status

    def status(self) -> StatusResponse:
        return StatusResponse(
            providers=ProviderStatus(
                stt=self.stt_name,
                tts=self.tts_name,
                translate=self.translate_name,
                llm=self.llm_name,
            ),
            keys=KeyStatus(**self.keys),
            version=self.settings.version,
        )

    def describe(self) -> str:
        p = self.status().providers
        return f"stt={p.stt} tts={p.tts} translate={p.translate} llm={p.llm}"


@lru_cache(maxsize=1)
def get_registry() -> ProviderRegistry:
    return ProviderRegistry(get_settings())
