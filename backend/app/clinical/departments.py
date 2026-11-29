"""Fixed department table (ARCHITECTURE section 6). Mirrored in frontend `lib/api.ts`.

general -> GM / Room 1, paeds -> PD / Room 2, ent -> EN / Room 3, dental -> DN / Room 4,
eye -> EY / Room 5, derm -> DR / Room 6, ortho -> OR / Room 7, obg -> OG / Room 8.
Emergency -> Counter 1 (never an OPD token).
"""

from __future__ import annotations

from dataclasses import dataclass

from ..models import DepartmentId, Language


@dataclass(frozen=True)
class Department:
    id: DepartmentId
    code: str  # token prefix, e.g. "DN" -> "DN-012"
    room: str
    name_en: str
    name_ta: str
    name_hi: str

    def name(self, lang: Language) -> str:
        return {"en": self.name_en, "ta": self.name_ta, "hi": self.name_hi}[lang]


DEPARTMENTS: dict[DepartmentId, Department] = {
    "general": Department("general", "GM", "Room 1", "General Medicine", "பொது மருத்துவம்", "सामान्य चिकित्सा"),
    "paeds": Department("paeds", "PD", "Room 2", "Paediatrics", "குழந்தைகள் நலம்", "बाल रोग"),
    "ent": Department("ent", "EN", "Room 3", "ENT (Ear, Nose, Throat)", "காது மூக்கு தொண்டை", "नाक, कान, गला"),
    "dental": Department("dental", "DN", "Room 4", "Dental", "பல் மருத்துவம்", "दंत चिकित्सा"),
    "eye": Department("eye", "EY", "Room 5", "Eye", "கண் மருத்துவம்", "नेत्र रोग"),
    "derm": Department("derm", "DR", "Room 6", "Skin (Dermatology)", "தோல் மருத்துவம்", "त्वचा रोग"),
    "ortho": Department("ortho", "OR", "Room 7", "Bones & Joints (Orthopaedics)", "எலும்பு மருத்துவம்", "हड्डी रोग"),
    "obg": Department("obg", "OG", "Room 8", "Women's Health (Obstetrics & Gynaecology)", "மகப்பேறு மருத்துவம்", "स्त्री एवं प्रसूति रोग"),
}

EMERGENCY_COUNTER = "Counter 1"
PAEDS_AGE_CUTOFF = 12


def format_token(department: DepartmentId, number: int) -> str:
    """("dental", 12) -> "DN-012"."""
    return f"{DEPARTMENTS[department].code}-{number:03d}"
