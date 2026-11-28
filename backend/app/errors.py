"""Shared exceptions. `main.py` turns them into the section 5 error shape:
`{"error": "<code>", "message": "..."}`, and for a missing key HTTP 503
`{"error": "key_not_set", "service": "<stt|tts|translate|llm>"}`.
"""

from __future__ import annotations


class ApiError(Exception):
    """Raise from a router to return `{"error": code, "message": message}` with `status`."""

    def __init__(self, status: int, code: str, message: str = "") -> None:
        super().__init__(message or code)
        self.status = status
        self.code = code
        self.message = message


class KeyNotSet(Exception):
    """A feature needs a provider key that is not configured (HTTP 503, `key_not_set`)."""

    def __init__(self, service: str, message: str = "") -> None:
        super().__init__(message or f"No API key set for {service}")
        self.service = service
        self.message = message or f"No API key set for {service}. Add one to .env to enable it."


def not_implemented(endpoint: str, section: str = "5") -> ApiError:
    """Placeholder used by stub routers until a feature agent implements the endpoint."""
    return ApiError(
        501,
        "not_implemented",
        f"{endpoint} is not implemented yet (ARCHITECTURE.md section {section}).",
    )
