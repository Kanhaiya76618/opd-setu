"""Piper offline TTS (ARCHITECTURE section 3: TTS chain Sarvam -> Piper -> browser).

Voices are baked into the image at `Settings.piper_voices_dir` (/app/voices) by the
Dockerfile `voices` stage (`ta_IN-google-medium`, `hi_IN-priyamvada-medium`; files
`<name>.onnx` + `<name>.onnx.json`). The registry maps them to languages via
`registry.find_piper_voices()`; a language without a voice is not offered.

`piper` (and onnxruntime) is imported lazily, one `PiperVoice` is loaded per language and
cached for the process, and synthesis runs in a worker thread with a timeout so it never
blocks the event loop. Licence: Piper is GPL-3.0 (used as a library); voice licences are
listed in the README.
"""

from __future__ import annotations

import asyncio
import io
import threading
import wave
from pathlib import Path
from typing import Any

from ..models import Language
from .base import ProviderError

MAX_CHARS = 2500
_voices: dict[str, Any] = {}
_load_lock = threading.Lock()


def _load(path: Path) -> Any:
    key = str(path)
    with _load_lock:
        voice = _voices.get(key)
        if voice is None:
            from piper import PiperVoice  # slow import: onnxruntime

            voice = _voices[key] = PiperVoice.load(str(path))
        return voice


def _synthesize_sync(path: Path, text: str) -> bytes:
    voice = _load(path)
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav_file:
        voice.synthesize_wav(text, wav_file)
    return buffer.getvalue()


class PiperProvider:
    """Implements TTSProvider for the languages whose voice files are present."""

    name = "piper"

    def __init__(self, voices: dict[Language, Path]) -> None:
        self.voices = voices

    def supports(self, language: Language) -> bool:
        return language in self.voices

    async def synthesize(self, text: str, language: Language, *, timeout: float = 10.0) -> bytes:
        path = self.voices.get(language)
        if path is None:
            raise ProviderError(self.name, f"no bundled voice for {language}")
        text = " ".join(text.split())[:MAX_CHARS]
        try:
            # The first call also loads the model (a few seconds), so allow extra time once.
            budget = timeout if str(path) in _voices else max(timeout, 30.0)
            audio = await asyncio.wait_for(asyncio.to_thread(_synthesize_sync, path, text), budget)
        except TimeoutError as exc:
            raise ProviderError(self.name, f"timed out after {timeout:g}s") from exc
        except Exception as exc:
            raise ProviderError(self.name, f"synthesis failed ({type(exc).__name__})") from exc
        if len(audio) <= 44:
            raise ProviderError(self.name, "empty audio")
        return audio


def warm_up(voices: dict[Language, Path]) -> threading.Thread:
    """Load bundled voices in the background at startup (best effort). Join the returned
    thread before exit: onnxruntime aborts the process if it is torn down mid-load."""
    def run() -> None:
        for path in voices.values():
            try:
                _load(path)
            except Exception:  # noqa: BLE001
                pass

    thread = threading.Thread(target=run, name="piper-warmup", daemon=True)
    thread.start()
    return thread
