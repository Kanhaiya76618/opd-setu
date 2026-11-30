"""FastAPI app (ARCHITECTURE sections 3-5): mounts /api and /ws, serves frontend/dist at /.

- Every non-API GET path falls back to index.html so client routes (/kiosk, /doctor,
  /desk, /board) work on reload.
- Errors use the section 5 shape `{"error": "<code>", "message": "..."}`; a missing key is
  HTTP 503 `{"error": "key_not_set", "service": "..."}`.
- CORS allows the Vite dev server (localhost:5173); in production the SPA is same-origin.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import auth, db
from .api import accounts, civic, consult, counters, queue, sessions, speech, status, ws
from .config import Settings, get_settings
from .errors import ApiError, KeyNotSet
from .providers.base import ProviderError
from .providers.registry import ProviderRegistry, get_registry

log = logging.getLogger("uvicorn.error")

DEV_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]

_ERROR_CODES = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    413: "payload_too_large",
    422: "validation_error",
    429: "rate_limited",
    500: "internal_error",
    501: "not_implemented",
    503: "service_unavailable",
}

_NO_BUILD_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>OPD Setu (API only)</title></head>
<body style="font-family: system-ui, sans-serif; padding: 2rem; font-size: 1.25rem">
<h1>OPD Setu API is running</h1>
<p>The frontend has not been built. Run <code>npm run dev</code> in <code>frontend/</code>
(http://localhost:5173), or <code>npm run build</code> and reload this page.</p>
<p><a href="/api/status">/api/status</a> &middot; <a href="/docs">/docs</a></p>
</body></html>"""


def _error(status_code: int, code: str, message: str = "", **extra: object) -> JSONResponse:
    return JSONResponse(
        status_code=status_code, content={"error": code, "message": message, **extra}
    )


def _install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def _api_error(_: Request, exc: ApiError) -> JSONResponse:
        return _error(exc.status, exc.code, exc.message)

    @app.exception_handler(KeyNotSet)
    async def _key_not_set(_: Request, exc: KeyNotSet) -> JSONResponse:
        return _error(503, "key_not_set", exc.message, service=exc.service)

    @app.exception_handler(ProviderError)
    async def _provider_error(_: Request, exc: ProviderError) -> JSONResponse:
        return _error(502, "provider_error", str(exc), service=exc.provider)

    @app.exception_handler(NotImplementedError)
    async def _not_implemented(_: Request, exc: NotImplementedError) -> JSONResponse:
        return _error(501, "not_implemented", str(exc) or "Not implemented yet")

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = _ERROR_CODES.get(exc.status_code, "error")
        return _error(exc.status_code, code, str(exc.detail))

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        return _error(
            422, "validation_error", "Invalid request", details=jsonable_encoder(exc.errors())
        )


def _install_frontend(app: FastAPI, dist: Path) -> None:
    """Serve the built SPA: real files from dist/, index.html for every other GET path."""
    dist = dist.resolve()
    index = dist / "index.html"

    @app.api_route("/{full_path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    async def spa(full_path: str) -> Response:
        first = full_path.split("/", 1)[0]
        if first in ("api", "ws"):
            raise ApiError(404, "not_found", f"/{full_path} does not exist")
        if not index.is_file():
            return HTMLResponse(_NO_BUILD_HTML)
        if full_path:
            candidate = (dist / full_path).resolve()
            if candidate.is_file() and candidate.is_relative_to(dist):
                cache = (
                    "public, max-age=31536000, immutable"
                    if full_path.startswith("assets/")
                    else "public, max-age=3600"
                )
                return FileResponse(candidate, headers={"Cache-Control": cache})
        return FileResponse(index, headers={"Cache-Control": "no-cache"})


def create_app(
    settings: Settings | None = None, registry: ProviderRegistry | None = None
) -> FastAPI:
    if settings is None:
        settings = get_settings()
    if registry is None:
        registry = get_registry() if settings is get_settings() else ProviderRegistry(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        path = db.init_db(settings.data_dir)
        auth.seed_doctors(settings.doctor_pins)
        db.sync_counters(settings.emergency_counters)
        log.info("OPD Setu %s | database %s", settings.version, path)
        log.info("Providers: %s", registry.describe())
        if not any(registry.keys.values()):
            log.info("Running without API keys: browser speech + rules (keys are optional)")
        warmup = None
        if registry.piper_voices and not registry.keys["sarvam"]:
            from .providers.piper import warm_up

            warmup = warm_up(registry.piper_voices)
        log.info("Open http://localhost:8000 in Chrome")
        yield
        if warmup is not None:
            warmup.join(timeout=60)
        db.close_db()

    app = FastAPI(
        title="OPD Setu",
        version=settings.version,
        description="Voice-first bridge between government hospital OPDs and patients "
        "who speak Tamil or Hindi. OPD Setu does not diagnose.",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.registry = registry

    app.add_middleware(
        CORSMiddleware,
        allow_origins=DEV_ORIGINS,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    _install_error_handlers(app)

    for module in (status, accounts, sessions, queue, consult, counters, civic, speech, ws):
        app.include_router(module.router)

    _install_frontend(app, settings.frontend_dist)  # last: catch-all GET
    return app


app = create_app()
