"""Patient and staff sign-in helpers (ARCHITECTURE section 5).

- Patients sign in with a mobile number (and a name): no OTP, no Aadhaar, ever. The number is
  stored as given (staff may need to call back) and only ever returned masked ("******3210").
  A patient token (`X-Patient-Token`) lasts 30 days.
- Staff have a role. Doctors are real hospital clinicians (the AI is never the doctor): they
  pick their name on the login screen and enter their own PIN (seeded demo doctors below,
  stored as salted PBKDF2 hashes; env `DOCTOR_PINS` overrides). The desk signs in with the
  desk PIN (env `DESK_PIN`, else the older `STAFF_PIN`, default "2468"). A staff token
  (`X-Staff-Token`) lasts 12 hours and carries the role:
    - doctor-only routes (summary, consult, calling a token) also require the patient's
      department to be the doctor's own: 403 `doctor_only` / `wrong_department`;
    - desk-only routes (alerts, grievances, the full trace, emergency counters): 403 `desk_only`.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import re
import secrets
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import Request

from . import db
from .clinical.departments import DEPARTMENTS
from .errors import ApiError
from .models import DoctorOut, PatientOut

log = logging.getLogger(__name__)

PATIENT_TOKEN_DAYS = 30
STAFF_TOKEN_HOURS = 12
PATIENT_HEADER = "X-Patient-Token"
STAFF_HEADER = "X-Staff-Token"
_MOBILE_RE = re.compile(r"^(?:\+?91|0)?([6-9]\d{9})$")
_PIN_WINDOW_S = 300
_PIN_MAX_FAILS = 8
_pin_fails: dict[str, deque[float]] = defaultdict(deque)
PIN_HASH_ITERATIONS = 20_000

# Seeded on first start (stable slugs, one per department). Demo PINs only: set DOCTOR_PINS
# for anything real.
DEMO_DOCTORS: tuple[tuple[str, str, str, str], ...] = (
    ("dr-meena", "Dr. Meena Raman", "general", "1111"),
    ("dr-arjun", "Dr. Arjun Pillai", "paeds", "2222"),
    ("dr-farah", "Dr. Farah Khan", "ent", "3333"),
    ("dr-ravi", "Dr. Ravi Kumar", "dental", "4444"),
    ("dr-lakshmi", "Dr. Lakshmi Iyer", "eye", "5555"),
    ("dr-sanjay", "Dr. Sanjay Gupta", "derm", "6666"),
    ("dr-anita", "Dr. Anita Das", "ortho", "7777"),
    ("dr-priya", "Dr. Priya Nair", "obg", "8888"),
)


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


# --------------------------------------------------------------------------- doctors


def hash_pin(pin: str, salt: bytes | None = None) -> tuple[str, str]:
    """(salt_hex, hash_hex): PBKDF2-HMAC-SHA256 with a random per-row salt."""
    salt = salt if salt is not None else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", pin.strip().encode(), salt, PIN_HASH_ITERATIONS)
    return salt.hex(), digest.hex()


def pin_matches(pin: str, salt_hex: str, hash_hex: str) -> bool:
    _, digest = hash_pin(pin, bytes.fromhex(salt_hex))
    return hmac.compare_digest(digest, hash_hex)


def doctor_out(row: dict[str, Any]) -> DoctorOut:
    dept = DEPARTMENTS[row["department"]]
    return DoctorOut(id=row["id"], name=row["name"], department=dept.id, department_name=dept.name_en,
                     room=dept.room)


def seed_doctors(doctor_pins: dict[str, str] | None = None) -> None:
    """Create the demo doctors when the table is empty; apply `DOCTOR_PINS` overrides."""
    doctor_pins = doctor_pins or {}
    if db.count_doctors() == 0:
        for doctor_id, name, department, pin in DEMO_DOCTORS:
            salt, digest = hash_pin(doctor_pins.get(doctor_id, pin))
            db.insert_doctor(doctor_id, name, department, salt, digest, now_iso())
        log.info("Seeded %d demo doctors", len(DEMO_DOCTORS))
        return
    for doctor_id, pin in doctor_pins.items():
        salt, digest = hash_pin(pin)
        if not db.set_doctor_pin(doctor_id, salt, digest):
            log.warning("DOCTOR_PINS names an unknown doctor id: %s", doctor_id)


# --------------------------------------------------------------------------- staff tokens & roles


@dataclass(frozen=True)
class Staff:
    role: str  # "doctor" | "desk"
    doctor: DoctorOut | None = None

    @property
    def department(self) -> str | None:
        return self.doctor.department if self.doctor else None


def staff_from_request(request: Request) -> Staff | None:
    token = (request.headers.get(STAFF_HEADER) or "").strip()
    if not token:
        return None
    row = db.staff_for_token(token, now_iso())
    if row is None:
        return None
    if row["role"] == "doctor":
        doctor = db.get_doctor(row["doctor_id"] or "")
        return Staff("doctor", doctor_out(doctor)) if doctor else None
    return Staff("desk")


def is_staff(request: Request) -> bool:
    return staff_from_request(request) is not None


def require_staff(request: Request) -> Staff:
    """401 {"error": "staff_login_required"} without a valid staff token (any role)."""
    staff = staff_from_request(request)
    if staff is None:
        raise ApiError(401, "staff_login_required", "Staff sign-in required.")
    return staff


def require_desk(request: Request) -> Staff:
    """FastAPI dependency for desk routes: 401 without a token, 403 `desk_only` for a doctor."""
    staff = require_staff(request)
    if staff.role != "desk":
        raise ApiError(403, "desk_only", "Only the hospital desk can open this.")
    return staff


def require_doctor(request: Request) -> Staff:
    """FastAPI dependency for doctor routes: 401 without a token, 403 `doctor_only` for the desk."""
    staff = require_staff(request)
    if staff.role != "doctor" or staff.doctor is None:
        raise ApiError(403, "doctor_only", "Only a doctor can do this.")
    return staff


def require_department(staff: Staff, department: str | None) -> None:
    """403 `wrong_department` unless the patient was triaged to the doctor's own department."""
    if department is None or department != staff.department:
        raise ApiError(403, "wrong_department", "This patient is not in your department.")


# --------------------------------------------------------------------------- PIN checks


def _client_key(request: Request) -> str:
    # Behind a proxy (e.g. Railway) every visitor shares the proxy's address, so key on the
    # first X-Forwarded-For hop when present; otherwise one guesser could lock everyone out.
    fwd = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    return fwd or (request.client.host if request.client else "?")


def check_pin(request: Request, pin: str, doctor_id: str | None = None) -> dict[str, Any] | None:
    """Desk PIN (doctor_id None) or that doctor's PIN, with a small per-visitor lockout.

    Returns the doctor row for a doctor login. Wrong PIN or unknown doctor: 401 `invalid_pin`.
    """
    fails = _pin_fails[_client_key(request)]
    now = time.monotonic()
    while fails and now - fails[0] > _PIN_WINDOW_S:
        fails.popleft()
    if len(fails) >= _PIN_MAX_FAILS:
        raise ApiError(429, "rate_limited", "Too many wrong PINs. Wait a few minutes.")
    doctor = None
    if doctor_id is None:
        expected = request.app.state.settings.desk_pin
        ok = hmac.compare_digest((pin or "").strip().encode(), expected.encode())
    else:
        doctor = db.get_doctor(doctor_id)
        ok = doctor is not None and pin_matches(pin or "", doctor["pin_salt"], doctor["pin_hash"])
    if not ok:
        fails.append(now)
        raise ApiError(401, "invalid_pin", "Wrong staff PIN.")
    fails.clear()
    return doctor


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
