"""Provider interfaces (ARCHITECTURE section 3: "Providers: Sarvam, Gemini, OpenAI, Rules").

Concrete providers live in sarvam.py, gemini.py, openai_llm.py, piper.py and rules.py;
`registry.py` decides at runtime which one serves each capability.

Rules for implementers:
- Every network call uses `timeout` (default `config.LLM_TIMEOUT_S` = 4 s) and raises
  `ProviderError` on failure so the caller can fall back to rules/templates.
- A missing key raises `KeyNotSet(service)` (re-exported here) -> HTTP 503 `key_not_set`.
- Never log API keys or full patient transcripts. `ProviderError` messages carry the HTTP
  status and the vendor's short error text only (vendors never echo the key back).

Shared helpers: `request_json` (one httpx call with error mapping), `extract_json`
(tolerant JSON parsing of LLM output), `split_text` and `concat_wavs` (chunked TTS).
Tests replace the network with `set_transport(httpx.MockTransport(handler))`.
"""

from __future__ import annotations

import io
import json
import re
import wave
from typing import Any, Protocol, runtime_checkable

import httpx

from ..config import LLM_TIMEOUT_S
from ..errors import KeyNotSet
from ..models import Language

__all__ = [
    "LANGUAGE_NAMES",
    "KeyNotSet",
    "LLMProvider",
    "ProviderError",
    "STTProvider",
    "TTSProvider",
    "TranslateProvider",
    "concat_wavs",
    "extract_json",
    "request_json",
    "set_transport",
    "split_text",
]

LANGUAGE_NAMES: dict[str, str] = {"ta": "Tamil", "hi": "Hindi", "en": "English"}


class ProviderError(Exception):
    """A provider call failed (network, timeout, bad response). Callers fall back."""

    def __init__(self, provider: str, message: str, status: int | None = None) -> None:
        super().__init__(f"{provider}: {message}")
        self.provider = provider
        self.status = status


@runtime_checkable
class STTProvider(Protocol):
    name: str

    async def transcribe(
        self,
        audio: bytes,
        language: Language,
        *,
        filename: str = "audio.webm",
        content_type: str = "audio/webm",
        timeout: float = LLM_TIMEOUT_S,
    ) -> str:
        """Speech -> text in `language` (native script)."""
        ...


@runtime_checkable
class TTSProvider(Protocol):
    name: str

    async def synthesize(self, text: str, language: Language, *, timeout: float = 10.0) -> bytes:
        """Text -> WAV bytes (`audio/wav`)."""
        ...


@runtime_checkable
class TranslateProvider(Protocol):
    name: str

    async def translate(
        self, text: str, src: Language, tgt: Language, *, timeout: float = LLM_TIMEOUT_S
    ) -> str:
        ...


@runtime_checkable
class LLMProvider(Protocol):
    name: str

    async def complete_json(
        self,
        system: str,
        user: str,
        *,
        schema: dict[str, Any] | None = None,
        timeout: float = LLM_TIMEOUT_S,
    ) -> dict[str, Any]:
        """Return a parsed JSON object (validated against `schema` when given)."""
        ...

    async def complete_text(self, system: str, user: str, *, timeout: float = LLM_TIMEOUT_S) -> str:
        ...


# --------------------------------------------------------------------------- HTTP

_transport: httpx.AsyncBaseTransport | None = None


def set_transport(transport: httpx.AsyncBaseTransport | None) -> None:
    """Route every provider HTTP call through `transport` (tests: httpx.MockTransport)."""
    global _transport
    _transport = transport


def _vendor_message(response: httpx.Response) -> str:
    """Short, key-free error text from a vendor error body."""
    try:
        body = response.json()
    except ValueError:
        return response.text[:160].strip()
    if isinstance(body, dict):
        err = body.get("error", body)
        if isinstance(err, dict):
            for key in ("message", "code", "status"):
                if err.get(key):
                    return str(err[key])[:160]
        elif err:
            return str(err)[:160]
        if body.get("message"):
            return str(body["message"])[:160]
    return str(body)[:160]


async def request_json(
    provider: str,
    method: str,
    url: str,
    *,
    headers: dict[str, str],
    timeout: float,
    json_body: Any = None,
    files: Any = None,
    data: dict[str, Any] | None = None,
) -> Any:
    """One HTTP call returning parsed JSON; every failure becomes `ProviderError`."""
    try:
        async with httpx.AsyncClient(timeout=timeout, transport=_transport) as client:
            response = await client.request(
                method, url, headers=headers, json=json_body, files=files, data=data
            )
    except httpx.TimeoutException as exc:
        raise ProviderError(provider, f"timed out after {timeout:g}s") from exc
    except httpx.HTTPError as exc:
        raise ProviderError(provider, f"network error ({type(exc).__name__})") from exc
    if response.status_code >= 400:
        raise ProviderError(
            provider,
            f"HTTP {response.status_code}: {_vendor_message(response)}",
            status=response.status_code,
        )
    try:
        return response.json()
    except ValueError as exc:
        raise ProviderError(provider, "response was not JSON") from exc


# --------------------------------------------------------------------------- JSON

_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_FENCE_RE = re.compile(r"^```[a-zA-Z0-9]*\s*|\s*```$")


def strip_reasoning(text: str) -> str:
    """Drop `<think>...</think>` blocks some chat models prepend."""
    return _THINK_RE.sub("", text or "").strip()


def extract_json(text: str, provider: str, schema: dict[str, Any] | None = None) -> dict[str, Any]:
    """Parse the first JSON object in an LLM reply (tolerates fences and chatter)."""
    cleaned = _FENCE_RE.sub("", strip_reasoning(text)).strip()
    candidates = [cleaned]
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start != -1 and end > start:
        candidates.append(cleaned[start : end + 1])
    for candidate in candidates:
        try:
            value = json.loads(candidate)
        except ValueError:
            continue
        if isinstance(value, dict):
            check_schema(value, schema, provider)
            return value
    raise ProviderError(provider, "reply did not contain a JSON object")


def check_schema(value: dict[str, Any], schema: dict[str, Any] | None, provider: str) -> None:
    """Light validation: required top-level keys are present. Agents re-validate types."""
    if not schema:
        return
    missing = [key for key in schema.get("required", []) if key not in value]
    if missing:
        raise ProviderError(provider, f"JSON missing required keys: {', '.join(missing)}")


def json_instruction(schema: dict[str, Any] | None) -> str:
    """Suffix for system prompts: reply with JSON only (and the schema when given)."""
    text = "Reply with a single JSON object only. No prose, no markdown."
    if schema:
        text += " It must match this JSON schema: " + json.dumps(schema, ensure_ascii=False)
    return text


# --------------------------------------------------------------------------- text and audio

_SENTENCE_RE = re.compile(r"(?<=[.!?।|\n])\s+")


def split_text(text: str, limit: int) -> list[str]:
    """Split on sentence boundaries into chunks of at most `limit` characters."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return [text] if text else []
    chunks: list[str] = []
    current = ""
    for sentence in _SENTENCE_RE.split(text):
        while len(sentence) > limit:  # a single overlong sentence: hard split on a space
            cut = sentence.rfind(" ", 0, limit)
            cut = cut if cut > 0 else limit
            if current:
                chunks.append(current)
                current = ""
            chunks.append(sentence[:cut].strip())
            sentence = sentence[cut:].strip()
        candidate = f"{current} {sentence}".strip()
        if len(candidate) > limit:
            chunks.append(current)
            current = sentence
        else:
            current = candidate
    if current:
        chunks.append(current)
    return [c for c in chunks if c]


def concat_wavs(parts: list[bytes]) -> bytes:
    """Join WAV files with identical formats into one WAV."""
    if len(parts) == 1:
        return parts[0]
    out = io.BytesIO()
    params = None
    with wave.open(out, "wb") as writer:
        for part in parts:
            with wave.open(io.BytesIO(part), "rb") as reader:
                if params is None:
                    params = reader.getparams()
                    writer.setparams(params)
                writer.writeframes(reader.readframes(reader.getnframes()))
    return out.getvalue()
