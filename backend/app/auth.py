"""Patient and staff sign-in helpers (ARCHITECTURE section 5).

- Patients sign in with a mobile number (and a name): no OTP, no Aadhaar, ever. The number is
  stored as given (staff may need to call back) and only ever returned masked ("******3210").
  A patient token (`X-Patient-Token`) lasts 30 days.
- Staff sign in with a shared PIN (env `STAFF_PIN`, default "2468"). A staff token
  (`X-Staff-Token`) lasts 12 hours and is required for the doctor, desk and admin routes.
"""

from __future__ import annotations

import hmac
import re
import secrets
import time
from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import Request

from . import db
from .errors import ApiError
from .models import PatientOut

PATIENT_TOKEN_DAYS = 30
STAFF_TOKEN_HOURS = 12
PATIENT_HEADER = "X-Patient-Token"
STAFF_HEADER = "X-Staff-Token"
_MOBILE_RE = re.compile(r"^(?:\+?91|0)?([6-9]\d{9})$")
_PIN_WINDOW_S = 300
_PIN_MAX_FAILS = 8
_pin_fails: dict[str, deque[float]] = defaultdict(deque)


def iso(dt: datetime) -> str:
    return dt.astimezone(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def now_iso() -> str:
    return iso(datetime.now(UTC))


def new_token() -> str:
    return secrets.token_urlsafe(32)


def normalise_mobile(raw: str) -> str:
    """10-digit Indian mobile, optionally with +91 / 91 / 0; spaces and dashes ignored."""
    digits = re.sub(r"[\s\-()]", "", raw or "")
    m = _MOBILE_RE.match(digits)
    if not m:
        raise ApiError(422, "invalid_mobile", "Enter a 10-digit Indian mobile number.")
    return m.group(1)


def mask_mobile(mobile: str) -> str:
    return "*" * max(0, len(mobile) - 4) + mobile[-4:]


def patient_out(row: dict[str, Any]) -> PatientOut:
    return PatientOut(id=row["id"], name=row.get("name"), mobile_masked=mask_mobile(row["mobile"]),
                      created_at=row["created_at"])


def patient_from_request(request: Request) -> dict[str, Any] | None:
    token = (request.headers.get(PATIENT_HEADER) or "").strip()
    return db.patient_for_token(token, now_iso()) if token else None


def require_patient(request: Request) -> dict[str, Any]:
    patient = patient_from_request(request)
    if patient is None:
        raise ApiError(401, "patient_login_required", "Sign in with your mobile number again.")
    return patient


def is_staff(request: Request) -> bool:
    token = (request.headers.get(STAFF_HEADER) or "").strip()
    return bool(token) and db.staff_token_valid(token, now_iso())


def require_staff(request: Request) -> None:
    """FastAPI dependency: 401 {"error": "staff_login_required"} without a valid staff token."""
    if not is_staff(request):
        raise ApiError(401, "staff_login_required", "Staff sign-in required.")


def check_pin(request: Request, pin: str) -> None:
    """Constant-time PIN check with a small per-client lockout against guessing."""
    # Behind a proxy (e.g. Railway) every visitor shares the proxy's address, so key on the
    # first X-Forwarded-For hop when present; otherwise one guesser could lock everyone out.
    fwd = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    client = fwd or (request.client.host if request.client else "?")
    fails = _pin_fails[client]
    now = time.monotonic()
    while fails and now - fails[0] > _PIN_WINDOW_S:
        fails.popleft()
    if len(fails) >= _PIN_MAX_FAILS:
        raise ApiError(429, "rate_limited", "Too many wrong PINs. Wait a few minutes.")
    expected = request.app.state.settings.staff_pin
    if not hmac.compare_digest((pin or "").strip().encode(), expected.encode()):
        fails.append(now)
        raise ApiError(401, "invalid_pin", "Wrong staff PIN.")
    fails.clear()


def staff_expiry() -> datetime:
    return datetime.now(UTC) + timedelta(hours=STAFF_TOKEN_HOURS)


def patient_expiry() -> datetime:
    return datetime.now(UTC) + timedelta(days=PATIENT_TOKEN_DAYS)


def initials(name: str | None) -> str | None:
    """"Kanhaiya Mehta" -> "K. M." for the public board."""
    if not name:
        return name
    parts = [w for w in name.split() if w]
    return " ".join(f"{w[0].upper()}." for w in parts[:3]) or None
