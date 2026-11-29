"""High-risk regressions for deterministic clinical rules (no network / no LLM)."""
from __future__ import annotations

import asyncio

from app.agents import followup, intake, redflags, teachback, triage
from app.models import Intake, PlanItem, Prompt, Session
from app.orchestrator.trace import AgentContext


def context(lang: str = "en", *, stage: str = "complaint", question: str | None = None) -> AgentContext:
    extra = {"current_question": {"id": question, "field": "severity_1to5"}} if question else {}
    return AgentContext(
        session=Session(id="clinical-regression", language=lang, stage=stage, prompt=Prompt(text_native="", text_en=""), intake=Intake(extra=extra)),
        record=False,
    )


def extract(text: str, lang: str = "en", *, stage: str = "complaint", question: str | None = None):
    return asyncio.run(intake.extract(context(lang, stage=stage, question=question), text, lang))


def flags(text: str, intake_: Intake | None = None, lang: str = "en"):
    return asyncio.run(redflags.check(context(lang), text, intake_ or Intake()))


class _SingleReplyLLM:
    name = "fake"

    async def complete_json(self, *args, **kwargs):
        return {"duration_days": 9}


class _LLMProviders:
    def llm(self):
        return _SingleReplyLLM()


def test_age_and_duration_do_not_corrupt_each_other_or_severity() -> None:
    age = extract("My name is Asha, 72 years old")
    assert age.age == 72
    assert age.duration_days is None
    assert age.severity_1to5 is None
    mixed = extract("I am 72 years old and have had fever for two days")
    assert mixed.age == 72 and mixed.duration_days == 2
    duration = extract("I have knee pain for two days")
    assert duration.duration_days == 2
    assert duration.severity_1to5 is None
    severity = extract("four", stage="followups", question="severity")
    assert severity.severity_1to5 == 4


def test_matcher_does_not_create_spurious_symptom_or_red_flag() -> None:
    neutral = extract("Pain severity 4")
    assert "fever" not in neutral.symptoms
    assert not flags("I want to fit into my clothes")
    assert not flags("No chest pain and no breathlessness")


def test_same_utterance_pregnancy_and_child_context_are_safe() -> None:
    assert "pregnancy_bleeding" in {flag.code for flag in flags("I am pregnant and bleeding")}
    child = flags("my six year old child is not drinking")
    assert any(flag.code == "child_danger_signs" for flag in child)


def test_native_script_ambiguity_and_clear_child_ent_route() -> None:
    hindi = Intake(complaint_text="घबराहट हो रही है")
    tamil = Intake(complaint_text="மயக்கம் வருகிறது")
    assert followup.plan(hindi, "general", []).id == "ambiguous_ghabrahat"
    assert followup.plan(tamil, "general", []).id == "ambiguous_mayakkam"
    route = asyncio.run(triage.route(context("ta"), Intake(age=6, age_group="child", symptoms=["blocked_nose"])))
    assert route.department == "ent"


def test_multi_system_routing_requires_review_and_contradictory_food_fails() -> None:
    routed = asyncio.run(triage.route(context(), Intake(symptoms=["toothache", "knee_pain"])))
    assert routed.department == "general" and routed.needs_review
    plan = [PlanItem(medicine="Metformin", dose="500 mg", morning=True, food="after", days=30)]
    result = asyncio.run(teachback.check(context(), "morning before and after food", plan, "en"))
    assert not result.passed and any("both" in mismatch for mismatch in result.mismatches)


def test_llm_only_extraction_is_not_mislabeled_as_rules_plus_llm() -> None:
    session = Session(id="llm-only", language="en", stage="complaint", prompt=Prompt(text_native="", text_en=""))
    result = asyncio.run(intake.extract(AgentContext(session=session, providers=_LLMProviders(), record=False), "unstructured words", "en"))
    assert result.duration_days == 9
    assert result.decided_by == "llm"
