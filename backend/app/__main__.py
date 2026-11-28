"""Local dev entry point: `python -m app` (from backend/). Docker runs uvicorn directly."""

from __future__ import annotations

import uvicorn

from .config import get_settings

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=get_settings().port, reload=True)
