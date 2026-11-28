"""`GET /api/health`, `GET /api/status` (ARCHITECTURE section 5)."""

from __future__ import annotations

from fastapi import APIRouter, Request

from ..models import HealthResponse, StatusResponse

router = APIRouter(prefix="/api", tags=["status"])


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(ok=True)


@router.get("/status", response_model=StatusResponse)
async def status(request: Request) -> StatusResponse:
    """Which provider serves stt/tts/translate/llm, which keys are set, and the version."""
    return request.app.state.registry.status()
