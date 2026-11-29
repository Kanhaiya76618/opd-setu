"""Privacy helpers shared by intake and civic flows.

OPD Setu never asks for an Aadhaar number or an OTP. If a patient says or types one
anyway, it is replaced before the text is stored, traced or summarised.
"""

from __future__ import annotations

import re

AADHAAR_RE = re.compile(r"(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)")
OTP_RE = re.compile(r"\b(otp|ஓடிபி|ओटीपी)\b[^0-9]{0,12}\d{4,8}", re.IGNORECASE)


def scrub(text: str) -> str:
    """Never store Aadhaar numbers or OTPs."""
    text = OTP_RE.sub("[OTP removed]", text)
    return AADHAAR_RE.sub("[ID number removed]", text)
