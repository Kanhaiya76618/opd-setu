"""No-network examples for the deterministic clinical safety layer."""
from __future__ import annotations

import asyncio

from app.agents import intake, redflags, teachback, triage
from app.models import Intake, PlanItem, Prompt, Session
from app.orchestrator.trace import AgentContext


def ctx(lang="ta"):
    return AgentContext(session=Session(id="clinical", language=lang, stage="complaint", prompt=Prompt(text_native="", text_en="")), record=False)


def test_tamil_correction_and_specialty_routing() -> None:
    d = asyncio.run(intake.extract(ctx(), "kaaichal, mayakkam, sugar maathirai; illa, naalu naal", "ta"))
    assert d.duration_days == 4 and "fever" in d.symptoms
    assert any("metformin" in medicine or "sugar tablet" in medicine for medicine in d.medicines)
    route = asyncio.run(triage.route(ctx(), d.apply(Intake(complaint_text=""))))
    assert route.department == "general"
    for text, lang, expected in (("pal vali, eeru veengirukku", "ta", "dental"), ("udambu ellam arippu", "ta", "derm"), ("kaan mein dard", "hi", "ent"), ("aankh se dhundla dikhta hai", "hi", "eye"), ("gir gaya, ghutne mein dard", "hi", "ortho")):
        delta = asyncio.run(intake.extract(ctx(lang), text, lang))
        assert asyncio.run(triage.route(ctx(lang), delta.apply(Intake(complaint_text=text)))).department == expected


def test_child_override_and_rule_red_flags() -> None:
    child = Intake(age=6, age_group="child", symptoms=["cough", "fever"])
    assert asyncio.run(triage.route(ctx(), child)).department == "paeds"
    tooth = Intake(age=6, age_group="child", symptoms=["toothache"])
    assert asyncio.run(triage.route(ctx(), tooth)).department == "dental"
    flags = asyncio.run(redflags.check(ctx(), "nenju vali, moochu vaangala", Intake()))
    assert {x.code for x in flags} >= {"chest_pain", "breathlessness"}
    pregnancy_flags = asyncio.run(redflags.check(ctx(), "bleeding", Intake(pregnant=True)))
    assert "pregnancy_bleeding" in {x.code for x in pregnancy_flags}


def test_teachback_tamil_and_hindi() -> None:
    plan = [PlanItem(medicine="Metformin", dose="500 mg", morning=True, night=True, food="after", days=30)]
    assert asyncio.run(teachback.check(ctx("ta"), "kaalaiyum iravum saappaattukku appuram", plan, "ta")).passed
    assert not asyncio.run(teachback.check(ctx("hi"), "raat ko", plan, "hi")).passed
