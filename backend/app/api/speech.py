"""Server-side speech (ARCHITECTURE sections 3 and 5).

    POST /api/stt   multipart `file`, `language` -> STTResponse (Sarvam saaras:v4),
                    or 503 key_not_set (the browser then uses Web Speech)
    POST /api/tts   TTSRequest -> audio/wav. Chain: Sarvam bulbul:v3 -> Piper (bundled voice)
                    -> 503 (`key_not_set` when no server voice exists, `tts_unavailable` when
                    every configured provider failed); the browser then uses speechSynthesis.

Every call is traced (provider, latency, fallbacks); audio and text are never logged.
Recent TTS results are cached in memory: the kiosk repeats the same prompts all day.
"""

from __future__ import annotations

from collections import OrderedDict
from typing import Annotated

from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import Response

from ..errors import ApiError, KeyNotSet
from ..models import Language, STTResponse, TTSRequest
from ..orchestrator.trace import AgentContext, Stopwatch
from ..providers.base import ProviderError

router = APIRouter(prefix="/api", tags=["speech"])

MAX_AUDIO_BYTES = 10 * 1024 * 1024
MAX_TTS_CHARS = 5000
STT_TIMEOUT_S = 20.0
TTS_TIMEOUT_S = 15.0
_CACHE_SIZE = 128
_tts_cache: OrderedDict[tuple[str, str, str], bytes] = OrderedDict()


@router.post("/stt", response_model=STTResponse)
async def speech_to_text(
    request: Request,
    file: Annotated[UploadFile, File()],
    language: Annotated[Language, Form()],
) -> STTResponse:
    registry = request.app.state.registry
    provider = registry.stt()
    if provider is None:
        raise KeyNotSet("stt")
    audio = await file.read(MAX_AUDIO_BYTES + 1)
    if len(audio) > MAX_AUDIO_BYTES:
        raise ApiError(413, "payload_too_large", "Audio is larger than 10 MB.")
    if not audio:
        raise ApiError(400, "empty_file", "The audio file is empty.")
    ctx = AgentContext(session=None, providers=registry)
    sw = Stopwatch()
    try:
        text = await provider.transcribe(
            audio, language, filename=file.filename or "speech.webm",
            content_type=file.content_type or "audio/webm", timeout=STT_TIMEOUT_S,
        )
    except ProviderError as exc:
        ctx.trace("SpeechService", "stt_failed", f"{language}, {len(audio)} bytes", str(exc)[:120],
                  provider.name, "rules", sw.ms)
        raise ApiError(502, "stt_failed", "Server speech recognition failed; use browser speech.") from exc
    ctx.trace("SpeechService", "stt", f"{language}, {len(audio)} bytes", f"{len(text)} chars",
              provider.name, "rules", sw.ms)
    return STTResponse(text=text, provider=provider.name)


@router.post(
    "/tts",
    response_class=Response,
    responses={200: {"content": {"audio/wav": {}}, "description": "WAV audio"}},
)
async def text_to_speech(request: Request, body: TTSRequest) -> Response:
    registry = request.app.state.registry
    text = " ".join(body.text.split())
    if not text:
        raise ApiError(400, "empty_text", "Nothing to say.")
    if len(text) > MAX_TTS_CHARS:
        raise ApiError(413, "payload_too_large", f"Text is longer than {MAX_TTS_CHARS} characters.")
    chain = registry.tts_chain(body.language)
    if not chain:
        raise KeyNotSet("tts", f"No server voice for {body.language}; the browser voice is used.")
    for provider in chain:
        key = (provider.name, body.language, text)
        if key in _tts_cache:
            _tts_cache.move_to_end(key)
            return _wav(_tts_cache[key], provider.name, cached=True)
    ctx = AgentContext(session=None, providers=registry)
    for provider in chain:
        sw = Stopwatch()
        try:
            audio = await provider.synthesize(text, body.language, timeout=TTS_TIMEOUT_S)
        except ProviderError as exc:
            ctx.trace("SpeechService", "tts_failed", f"{body.language}, {len(text)} chars",
                      f"{str(exc)[:100]} -> next voice", provider.name, "rules", sw.ms)
            continue
        ctx.trace("SpeechService", "tts", f"{body.language}, {len(text)} chars",
                  f"{len(audio)} bytes wav", provider.name, "rules", sw.ms)
        _tts_cache[(provider.name, body.language, text)] = audio
        while len(_tts_cache) > _CACHE_SIZE:
            _tts_cache.popitem(last=False)
        return _wav(audio, provider.name)
    raise ApiError(503, "tts_unavailable", "Server voices failed; the browser voice is used.")


def _wav(audio: bytes, provider: str, cached: bool = False) -> Response:
    return Response(
        content=audio,
        media_type="audio/wav",
        headers={"X-TTS-Provider": provider, "X-TTS-Cache": "hit" if cached else "miss",
                 "Cache-Control": "private, max-age=3600"},
    )
