"""Piper offline TTS (ARCHITECTURE section 3: TTS chain Sarvam -> Piper -> browser). STUB.

Voices are baked into the image at `Settings.piper_voices_dir` (/app/voices) by the
Dockerfile `voices` stage: `ta_IN-google-medium` and `hi_IN-priyamvada-medium`
(`<name>.onnx` + `<name>.onnx.json`). The registry maps them to languages via
`registry.find_piper_voices()`.

Implementation notes:
    from piper import PiperVoice          # import lazily; loading onnxruntime is slow
    voice = PiperVoice.load(str(onnx_path))   # cache one PiperVoice per language
    with wave.open(buf, "wb") as wf:
        voice.synthesize_wav(text, wf)
Run synthesis in a thread (`asyncio.to_thread`) so it does not block the event loop.
Licence: Piper is GPL-3.0 (used as a library); voice licences are listed in the README.
"""

from __future__ import annotations

from pathlib import Path

from ..models import Language


class PiperProvider:
    """Implements TTSProvider for the languages whose voice files are present."""

    name = "piper"

    def __init__(self, voices: dict[Language, Path]) -> None:
        self.voices = voices

    def supports(self, language: Language) -> bool:
        return language in self.voices

    async def synthesize(self, text: str, language: Language, *, timeout: float = 10.0) -> bytes:
        raise NotImplementedError("PiperProvider.synthesize (ARCHITECTURE section 3)")
