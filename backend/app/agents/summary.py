"""SummaryAgent (ARCHITECTURE sections 2 and 7): English one-screen doctor summary.

`doctor_summary(ctx, session) -> DoctorSummary`
Extract, not inference (research §1c "Doctor summary format", §6.8): header
`RED FLAGS: none detected / <list>`, then complaint + duration, severity, medicines,
allergies ("none reported" only when the patient said none, from `extra.none_fields`;
otherwise "NOT ASKED"), chronic illness, pregnancy, clarifying answers, routing and the
patient's own phrase quoted in the original language. Every field is patient-reported,
unverified. No diagnosis.

`fields.extra["fact_turns"] = {field: turn_index}` maps each fact to the transcript turn it
came from (the last turn that changed it, so corrections point at the correction). Keys are
Intake field names plus the clip aliases (`complaint`, `duration`, `severity`, `medicines`,
`allergies`). Only in the returned `fields`, never written to the session.
Template path needs no key; an LLM is not used (no polish needed for a fixed template).
"""

from __future__ import annotations

from ..clinical import lexicon
from ..clinical.departments import DEPARTMENTS
from ..models import DoctorSummary, Session
from ..orchestrator.trace import AgentContext

_ALIASES = {"complaint_text": "complaint", "duration_days": "duration", "severity_1to5": "severity",
            "medicines": "medicines", "allergies": "allergies"}
_YES_NO_LABELS = {
    "ghabrahat_danger": "ghabrahat with chest pain/breathlessness/sweating/fainting",
    "mayakkam_fainted": "fell or blacked out with mayakkam",
    "fever_chills": "fever with chills", "cough_blood": "blood in cough", "weight_loss": "weight loss",
    "dental_swelling": "gum/face swelling", "dental_hot_cold": "pain with hot/cold", "dental_airway": "trouble opening mouth/swallowing/breathing",
    "skin_spreading": "rash spreading", "derm_new_medicine": "started after new medicine/soap/cream", "derm_mucosal_sores": "blisters or mouth/eye sores",
    "ent_discharge": "ear discharge", "ent_hearing_sudden": "sudden hearing loss", "ent_danger": "breathing/swallowing trouble or nosebleed",
    "eye_injury": "eye injury/chemical", "eye_sudden_vision_loss": "sudden vision loss",
    "ortho_injury": "after fall/injury", "ortho_back_bladder": "bladder/bowel trouble or leg weakness", "ortho_weight_bearing": "can bear weight",
    "obg_bleeding": "bleeding now", "obg_baby_moving_less": "baby moving less",
    "child_cannot_drink": "child unable to drink", "child_vomits_all": "child vomits everything", "child_fits": "child had fits", "child_very_sleepy": "child very sleepy",
}


def _fmt_days(d: float) -> str:
    if d < 1:
        return "today (<1 day)"
    return f"{d:g} day" + ("" if d == 1 else "s")


def fact_turns(session: Session) -> dict[str, int]:
    out: dict[str, int] = {}
    for idx, turn in enumerate(session.intake.extra.get("turns", []) or []):
        for f in (turn or {}).get("fields", []) or []:
            out[f] = idx  # last change wins (a correction overrides the first answer)
            if f in _ALIASES:
                out[_ALIASES[f]] = idx
        qid = (turn or {}).get("question")
        if qid and (turn or {}).get("stage") == "followups":
            out[f"answer:{qid}"] = idx
    return out


async def doctor_summary(ctx: AgentContext, session: Session) -> DoctorSummary:
    sw = ctx.stopwatch()
    i = session.intake
    none = set(i.extra.get("none_fields", []) or [])
    triage = session.triage
    flags = list(triage.red_flags) if triage else []

    def listed(values: list[str], key: str) -> str:
        if values:
            return ", ".join(values)
        return "none reported (patient said none)" if key in none else "NOT ASKED"

    symptoms = ", ".join(lexicon.SYMPTOMS.get(s, {}).get("en", [s.replace("_", " ")])[0] for s in i.symptoms)
    cc = symptoms or (i.complaint_text or "not stated")
    who = ", ".join(x for x in (i.name, f"{i.age} y" if i.age is not None else None, i.age_group) if x)
    lines = [
        "RED FLAGS: " + ("; ".join(f"{f.label_en} (heard: \"{f.matched}\")" for f in flags) if flags else "none detected"),
        f"Patient: {who or 'not stated'}. All fields patient-reported, unverified.",
        f"CC: {cc}" + (f", {_fmt_days(i.duration_days)}" if i.duration_days is not None else ", duration NOT ASKED") + ".",
        f"Severity: {i.severity_1to5}/5." if i.severity_1to5 is not None else "Severity: NOT ASKED.",
        f"Medicines: {listed(i.medicines, 'medicines')}.",
        f"Allergies: {listed(i.allergies, 'allergies')}.",
    ]
    if i.body_site:
        lines.append(f"Site: {i.body_site}.")
    if "headache" in i.symptoms and i.extra.get("headache_screen_related"):
        lines.append(f"Note (Eye): {lexicon.SCREEN_HEADACHE_NOTE}.")
    chronic = i.extra.get("chronic_illness")
    if chronic not in (None, ""):
        lines.append("Chronic illness: " + ("none reported" if chronic is False else "yes" if chronic is True else f"\"{chronic}\"") + ".")
    if i.pregnant is not None:
        lines.append(f"Pregnant: {'yes' if i.pregnant else 'no'}.")
    answers = [f"{label}: {'yes' if i.extra[k] else 'no'}" for k, label in _YES_NO_LABELS.items() if isinstance(i.extra.get(k), bool)]
    if answers:
        lines.append("Follow-up answers: " + "; ".join(answers) + ".")
    if triage:
        lines.append(f"Routed: {DEPARTMENTS[triage.department].name_en} ({triage.decided_by}, conf {triage.confidence:.2f})"
                     + (" NEEDS STAFF REVIEW" if triage.needs_review else "") + f". Why: {'; '.join(triage.reasons)}.")
    corrections = i.extra.get("corrections") or []
    if corrections:
        lines.append("Corrected by patient at read-back: " + "; ".join(f"{c.get('field')} {c.get('old')} -> {c.get('new')}" for c in corrections) + ".")
    if i.complaint_text:
        lines.append(f"Own words: \"{i.complaint_text.strip()}\"")
    lines.append("OPD Setu does not diagnose or prescribe.")

    fields = i.model_copy(deep=True)
    fields.extra["fact_turns"] = fact_turns(session)
    department = session.token.department if session.token else (triage.department if triage else "general")
    result = DoctorSummary(session_id=session.id, token=session.token.token if session.token else "",
                           department=department, summary_en="\n".join(lines), fields=fields,
                           red_flags=flags, transcript_native=list(i.transcript_native))
    ctx.trace("SummaryAgent", "doctor_summary", session.id,
              f"{len(lines)} lines, {len(fields.extra['fact_turns'])} facts linked to turns", "rules", "rules", sw.ms)
    return result
