"""Pydantic models (ARCHITECTURE section 6), mirrored 1:1 in `frontend/src/lib/api.ts`.

Change the contract first, then this file AND api.ts in the same commit.

Conventions:
- Timestamps are ISO 8601 UTC strings (`utc_now_iso()`), e.g. "2026-11-28T07:30:00Z".
- Optional fields (`?` in the contract) default to None; lists/dicts default to empty.
- `Triage.confidence` and `Grievance.completeness` are 0..1.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

# --------------------------------------------------------------------------- enums

Language = Literal["ta", "hi", "en"]
Stage = Literal[
    "consent",
    "name",
    "complaint",
    "followups",
    "readback",
    "emergency",
    "token",
    "civic",
    "waiting",
    "consult",
    "teachback",
    "done",
]
DepartmentId = Literal["general", "dental", "derm", "ent", "eye", "ortho", "paeds", "obg"]
Expects = Literal["speech", "yes_no", "choice", "none"]
AgeGroup = Literal["child", "adult", "elder"]
DecidedBy = Literal["rules", "llm", "rules+llm"]
TokenStatus = Literal["waiting", "called", "done"]
Food = Literal["before", "after", "any"]
Scheme = Literal["PM-JAY", "CMCHIS"]
GrievanceStatus = Literal["draft", "filed"]
UtteranceSource = Literal["browser_stt", "server_stt", "typed", "sample"]

LANGUAGES: tuple[Language, ...] = ("ta", "hi", "en")
DEPARTMENT_IDS: tuple[DepartmentId, ...] = (
    "general",
    "dental",
    "derm",
    "ent",
    "eye",
    "ortho",
    "paeds",
    "obg",
)


def utc_now_iso() -> str:
    """Current time as an ISO 8601 UTC string with a trailing Z (second precision)."""
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


# --------------------------------------------------------------------------- section 6


class Prompt(BaseModel):
    text_native: str
    text_en: str
    expects: Expects = "speech"
    choices: list[str] | None = None


class Intake(BaseModel):
    name: str | None = None
    age: int | None = None
    age_group: AgeGroup | None = None
    complaint_text: str | None = None
    symptoms: list[str] = Field(default_factory=list)
    body_site: str | None = None
    duration_days: float | None = None
    severity_1to5: int | None = None
    medicines: list[str] = Field(default_factory=list)
    allergies: list[str] = Field(default_factory=list)
    pregnant: bool | None = None
    extra: dict[str, Any] = Field(default_factory=dict)
    transcript_native: list[str] = Field(default_factory=list)


class RedFlag(BaseModel):
    code: str
    label_en: str
    label_native: str
    matched: str


class Triage(BaseModel):
    department: DepartmentId
    confidence: float
    reasons: list[str] = Field(default_factory=list)
    decided_by: DecidedBy
    needs_review: bool = False
    red_flags: list[RedFlag] = Field(default_factory=list)


class Token(BaseModel):
    token: str  # e.g. "DN-012"
    department: DepartmentId
    room: str  # e.g. "Room 4"
    status: TokenStatus = "waiting"
    created_at: str = Field(default_factory=utc_now_iso)


class PlanItem(BaseModel):
    medicine: str
    dose: str
    morning: bool = False
    noon: bool = False
    night: bool = False
    food: Food = "any"
    days: int


class TeachBack(BaseModel):
    passed: bool
    attempts: int
    mismatches: list[str] = Field(default_factory=list)


class TraceEvent(BaseModel):
    ts: str = Field(default_factory=utc_now_iso)
    session_id: str | None = None
    agent: str
    action: str
    input_summary: str = ""
    output_summary: str = ""
    provider: str = "rules"
    decided_by: str = "rules"
    latency_ms: float = 0.0


class ApprovedBy(BaseModel):
    """The doctor (a real hospital clinician, never the AI) who approved a plan."""

    id: str
    name: str


class Session(BaseModel):
    id: str
    language: Language
    stage: Stage
    prompt: Prompt
    intake: Intake = Field(default_factory=Intake)
    triage: Triage | None = None
    token: Token | None = None
    plan: list[PlanItem] = Field(default_factory=list)
    instructions_native: str | None = None
    teachback: TeachBack | None = None
    emergency_ref: str | None = None  # "EM-20261130-007" once a red flag is raised
    emergency_counter: int | None = None  # emergency counter 1..N assigned to this patient
    emergency_wait_position: int | None = None  # 1-based, while every counter is busy
    approved_by: ApprovedBy | None = None  # doctor who submitted the plan
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)


class TurnResult(BaseModel):
    session: Session
    transcript: str
    trace: list[TraceEvent] = Field(default_factory=list)


class DoctorSummary(BaseModel):
    session_id: str
    token: str
    department: DepartmentId
    summary_en: str
    fields: Intake
    red_flags: list[RedFlag] = Field(default_factory=list)
    transcript_native: list[str] = Field(default_factory=list)


class QueueItem(BaseModel):
    token: str
    department: DepartmentId
    room: str
    session_id: str
    patient_name: str | None = None
    status: TokenStatus = "waiting"
    summary_en: str | None = None
    needs_review: bool = False
    created_at: str = Field(default_factory=utc_now_iso)


class EligibilityResult(BaseModel):
    scheme: Scheme
    likely_eligible: bool | None
    reasons: list[str] = Field(default_factory=list)
    next_steps_native: str
    next_steps_en: str


class Grievance(BaseModel):
    id: str
    session_id: str | None = None
    category: str
    fields: dict[str, Any] = Field(default_factory=dict)
    missing_fields: list[str] = Field(default_factory=list)
    completeness: float = 0.0
    draft_en: str
    draft_native: str
    status: GrievanceStatus = "draft"
    created_at: str = Field(default_factory=utc_now_iso)


# --------------------------------------------------------------------------- section 7 helpers


class IntakeDelta(BaseModel):
    """Result of `agents.intake.extract` (section 7): only what this utterance added.

    Scalars: None means "not mentioned". Lists are additive (merged, de-duplicated).
    `extra` is merged key by key. `confidence` maps field name -> 0..1 so the engine can
    apply "rules win on conflicts for numbers parsed with high confidence".
    """

    name: str | None = None
    age: int | None = None
    age_group: AgeGroup | None = None
    complaint_text: str | None = None
    symptoms: list[str] = Field(default_factory=list)
    body_site: str | None = None
    duration_days: float | None = None
    severity_1to5: int | None = None
    medicines: list[str] = Field(default_factory=list)
    allergies: list[str] = Field(default_factory=list)
    pregnant: bool | None = None
    extra: dict[str, Any] = Field(default_factory=dict)
    confidence: dict[str, float] = Field(default_factory=dict)
    decided_by: DecidedBy = "rules"

    def apply(self, intake: Intake) -> Intake:
        """Return a copy of `intake` with this delta merged in (scalars overwrite, lists add)."""
        merged = intake.model_copy(deep=True)
        for field in (
            "name",
            "age",
            "age_group",
            "complaint_text",
            "body_site",
            "duration_days",
            "severity_1to5",
            "pregnant",
        ):
            value = getattr(self, field)
            if value is not None:
                setattr(merged, field, value)
        for field in ("symptoms", "medicines", "allergies"):
            current: list[str] = getattr(merged, field)
            for item in getattr(self, field):
                if item not in current:
                    current.append(item)
        merged.extra.update(self.extra)
        return merged


class Question(BaseModel):
    """A follow-up question from `agents.followup.next_question` (section 7)."""

    id: str  # stable id, e.g. "duration", "severity", "dental_swelling"; kept in `asked`
    field: str  # Intake field (or `extra.<key>`) the answer fills
    prompt: Prompt


# --------------------------------------------------------------------------- section 5 bodies


class HealthResponse(BaseModel):
    ok: bool = True


class ProviderStatus(BaseModel):
    stt: Literal["sarvam", "browser"]
    tts: Literal["sarvam", "piper", "browser"]
    translate: Literal["sarvam", "gemini", "openai", "none"]
    llm: Literal["gemini", "openai", "sarvam", "rules"]


class KeyStatus(BaseModel):
    sarvam: bool
    gemini: bool
    openai: bool


class StatusResponse(BaseModel):
    providers: ProviderStatus
    keys: KeyStatus
    version: str


class ErrorResponse(BaseModel):
    error: str
    message: str = ""
    service: str | None = None


class CreateSessionRequest(BaseModel):
    language: Language
    channel: str = "kiosk"
    demo: bool = False  # scripted sample (`/api/samples`): no patient login needed


SessionCreate = CreateSessionRequest  # name used in the 30 Nov contract


class UtteranceRequest(BaseModel):
    text: str
    source: UtteranceSource = "typed"
    confidence: float | None = None  # speech-recognition confidence 0..1, when known


class STTResponse(BaseModel):
    text: str
    provider: str


class TTSRequest(BaseModel):
    text: str
    language: Language


class InterpretRequest(BaseModel):
    text: str
    from_lang: Language
    to_lang: Language


class InterpretResponse(BaseModel):
    text: str
    provider: str


class PlanRequest(BaseModel):
    items: list[PlanItem]


class PlanResponse(BaseModel):
    instructions_native: str
    instructions_en: str
    approved_by: ApprovedBy | None = None


class EligibilityRequest(BaseModel):
    session_id: str | None = None
    answers: dict[str, Any] = Field(default_factory=dict)


class GrievanceRequest(BaseModel):
    session_id: str | None = None
    text: str
    language: Language


class Sample(BaseModel):
    """A scripted demo patient for `GET /api/samples` (works with no microphone)."""

    id: str
    language: Language
    label: str
    utterances: list[str]


HospitalEventType = Literal[
    "queue.updated", "token.called", "redflag.alert", "grievance.created", "trace", "counter.updated"
]


class HospitalEvent(BaseModel):
    """Message on `WS /ws/hospital`. Payload shapes per type are listed in `api/ws.py`."""

    type: HospitalEventType
    data: dict[str, Any] = Field(default_factory=dict)


# --------------------------------------------------------------------------- auth (section 5)


class PatientLoginRequest(BaseModel):
    mobile: str
    name: str | None = None


class PatientOut(BaseModel):
    id: str
    name: str | None = None
    mobile_masked: str
    created_at: str


class PatientLoginResponse(BaseModel):
    patient: PatientOut
    token: str


class Visit(BaseModel):
    session_id: str
    created_at: str
    stage: Stage
    department: DepartmentId | None = None
    token: str | None = None
    room: str | None = None
    red_flags: list[RedFlag] = Field(default_factory=list)
    emergency_ref: str | None = None
    summary_en: str | None = None
    instructions_native: str | None = None
    instructions_en: str | None = None
    teachback_passed: bool | None = None
    approved_by_name: str | None = None


class PatientMeResponse(BaseModel):
    patient: PatientOut
    visits: list[Visit] = Field(default_factory=list)


StaffRole = Literal["doctor", "desk"]


class DoctorOut(BaseModel):
    """A hospital doctor as listed on the staff login screen (the PIN is never returned)."""

    id: str
    name: str
    department: DepartmentId
    department_name: str
    room: str


class StaffLoginRequest(BaseModel):
    role: StaffRole = "desk"  # no role = desk (the old single-PIN login)
    doctor_id: str | None = None
    pin: str


class StaffLoginResponse(BaseModel):
    token: str
    expires_at: str
    role: StaffRole = "desk"
    doctor: DoctorOut | None = None


class StaffMe(BaseModel):
    role: StaffRole
    doctor: DoctorOut | None = None
