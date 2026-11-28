"""Server-side speech (ARCHITECTURE sections 3 and 5). PARTIAL STUB.

    POST /api/stt   multipart `file`, `language` -> STTResponse, or 503 key_not_set
    POST /api/tts   TTSRequest -> audio/wav (Sarvam -> Piper), or 503 key_not_set

The "no provider -> 503 key_not_set" branch is already real, so the browser fallback
(Web Speech / speechSynthesis) works today. The provider branch is a 501 stub:
implement it with `registry.stt()` / `registry.tts(language)`.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import Response

from ..errors import KeyNotSet, not_implemented
from ..models import Language, STTResponse, TTSRequest

router = APIRouter(prefix="/api", tags=["speech"])


@router.post("/stt", response_model=STTResponse)
async def speech_to_text(
    request: Request,
    file: Annotated[UploadFile, File()],
    language: Annotated[Language, Form()],
) -> STTResponse:
    if request.app.state.registry.stt() is None:
        raise KeyNotSet("stt")
    raise not_implemented("POST /api/stt")


@router.post(
    "/tts",
    response_class=Response,
    responses={200: {"content": {"audio/wav": {}}, "description": "WAV audio"}},
)
async def text_to_speech(request: Request, body: TTSRequest) -> Response:
    if request.app.state.registry.tts(body.language) is None:
        raise KeyNotSet("tts")
    raise not_implemented("POST /api/tts")
