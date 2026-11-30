"""Regressions from the live deployment (2026-11-30).

A real Hindi user said "उम्र एक बीस साल" (speech recognition's way of writing 21). The old
parser read age 1 -> child -> asked "child cannot drink?" -> "हा" -> child danger sign ->
Emergency / Counter 1. Every link of that chain is pinned here.
"""

from __future__ import annotations

import asyncio

import pytest
from fastapi.testclient import TestClient

from app.agents import followup, intake, redflags, triage
from app.models import Intake
from app.orchestrator.engine import strict_yes_no
from app.orchestrator.trace import AgentContext
from app.providers import rules

LIVE_TRANSCRIPT = [
    "हाँ",
    "मेरा नाम कन्हैया मेहता है उम्र एक बीस साल है",
    "मेरे सिर में दर्द रहता है और में जब भी देखता हूँ या मोबाइल चलता हूँ तो दर्द और बढ़ जाता है",
    "यह दो दिन से है",
    "अब चार",
    "अभी तो कुछ नहीं ले रहा हूँ",
    "नहीं मेरे को अभी कोई ऑल नहीं है",
    "हा",
    "हा यह सही है",
]


# --------------------------------------------------------------------------- age parsing


@pytest.mark.parametrize(
    ("text", "age"),
    [
        ("मेरा नाम कन्हैया मेहता है उम्र एक बीस साल है", 21),  # ASR writes 21 as "एक बीस"
        ("उम्र इक्कीस साल", 21),
        ("मेरी उम्र 21 साल है", 21),
        ("I am twenty one years old", 21),
        ("age 21", 21),
        ("எனக்கு இருபத்தி ஒன்று வயசு", 21),
        ("வயது 40", 40),
        ("वय 40 वर्ष", 40),
        ("मैं 30 साल का हूँ", 30),
        # ambiguous or not an age: no age at all, never a stray number word
        ("उम्र दो तीन साल", None),
        ("दो साल से दर्द है", None),
        ("एक बीस", None),
        ("मेरे सिर में एक दर्द है", None),
        ("twenty one", None),
    ],
)
def test_age_parses_confidently_or_not_at_all(text: str, age: int | None) -> None:
    assert rules.parse_age(text) == age


def test_age_marker_with_unit_wins() -> None:
    # "उम्र <n> साल" beats a weaker "<n> years old" elsewhere in the same sentence
    assert rules.parse_age("उम्र 21 साल है, बेटा 5 years old") == 21


def test_child_only_from_confident_age_or_child_words() -> None:
    assert rules.age_group(11) == "child" and rules.age_group(12) == "adult"
    adult = intake.rule_delta("मेरा नाम कन्हैया मेहता है उम्र एक बीस साल है", "name")
    assert adult.age == 21 and adult.age_group == "adult"
    vague = intake.rule_delta("मेरा नाम राम है, एक बीस", "name")
    assert vague.age is None and vague.age_group is None
    assert intake.rule_delta("mera beta 6 saal ka hai", "complaint").age == 6
    assert intake.rule_delta("my son is 5", "complaint").age == 5
    assert intake.rule_delta("बच्चा दूध नहीं पी रहा", "complaint").age_group == "child"
    assert intake.rule_delta("beta, sir dard hai", "complaint").age_group is None


# --------------------------------------------------------------------------- danger questions


def test_child_danger_questions_only_for_a_confident_child() -> None:
    adult_unknown_age = Intake(symptoms=["fever"], duration_days=2, severity_1to5=3,
                               extra={"none_fields": ["medicines", "allergies"]})
    asked = ["duration", "severity", "medicines", "allergies"]
    spec = followup.plan(adult_unknown_age, "paeds", asked)
    assert spec is None or not spec.id.startswith("child_")
    child = adult_unknown_age.model_copy(update={"age": 3, "age_group": "child"})
    assert followup.plan(child, "paeds", asked).id == "child_cannot_drink"


def test_danger_prompts_say_yes_means_danger() -> None:
    from app.clinical.prompts import render

    assert render("child_cannot_drink", "en") .startswith("Is the child unable to drink or breastfeed?")
    assert "'हाँ'" in render("child_cannot_drink", "hi")
    assert "'ஆமா'" in render("child_cannot_drink", "ta")


@pytest.mark.parametrize("word", ["हा", "हां", "हाँ", "haa", "ha", "yes", "ஆமா"])
def test_yes_variants(word: str) -> None:
    assert rules.is_yes(word) and strict_yes_no(word, "hi") is True


@pytest.mark.parametrize(
    ("text", "confidence", "expected"),
    [("नहीं", None, False), ("नहीं है", None, False), ("जी नहीं", None, False),
     ("नहीं पी पा रहा", None, None), ("हाँ नहीं पी रहा", None, None), ("हाँ", 0.3, None)],
)
def test_strict_yes_no_for_danger_answers(text: str, confidence: float | None, expected: bool | None) -> None:
    assert strict_yes_no(text, "hi", confidence) is expected


def _say(client: TestClient, sid: str, text: str, **extra: object) -> dict:
    response = client.post(f"/api/sessions/{sid}/utterance", json={"text": text, "source": "typed", **extra})
    assert response.status_code == 200, response.text
    return response.json()["session"]


def _child_at_danger_question(client: TestClient) -> str:
    sid = client.post("/api/sessions", json={"language": "en"}).json()["id"]
    for text in ("yes", "My name is Asha", "my child is 3 years old and has fever and cough",
                 "two days", "3", "none", "none"):
        s = _say(client, sid, text)
    assert s["stage"] == "followups" and s["intake"]["extra"]["current_question"]["id"].startswith("child_")
    return sid


def test_unclear_danger_answer_is_asked_again_then_needs_review(guest_client: TestClient) -> None:
    sid = _child_at_danger_question(guest_client)
    first = _say(guest_client, sid, "he is drinking a little bit only")
    assert first["stage"] == "followups" and "yes or no" in first["prompt"]["text_en"]
    second = _say(guest_client, sid, "maybe")
    assert second["stage"] != "emergency"
    assert second["intake"]["extra"]["unclear_answers"]
    while second["stage"] == "followups":
        second = _say(guest_client, sid, "no")
    assert second["stage"] == "readback"
    final = _say(guest_client, sid, "yes")
    assert final["stage"] == "token" and final["triage"]["needs_review"] is True
    assert any("Unclear answer" in r for r in final["triage"]["reasons"])


def test_low_confidence_yes_to_danger_question_does_not_flag(guest_client: TestClient) -> None:
    sid = _child_at_danger_question(guest_client)
    s = _say(guest_client, sid, "yes", confidence=0.2)
    assert s["stage"] == "followups"  # asked again, not an emergency


def test_clear_yes_to_child_danger_question_still_escalates(guest_client: TestClient) -> None:
    sid = _child_at_danger_question(guest_client)
    s = _say(guest_client, sid, "yes")
    assert s["stage"] == "emergency" and s["emergency_ref"].startswith("EM-")


# --------------------------------------------------------------------------- routing


def test_screen_headache_routes_to_general_with_eye_note() -> None:
    text = LIVE_TRANSCRIPT[2]
    delta = intake.rule_delta(text, "complaint")
    assert delta.symptoms == ["headache"] and delta.extra.get("headache_screen_related") is True
    i = Intake(age=21, age_group="adult", symptoms=delta.symptoms, extra=dict(delta.extra))
    assert redflags.evaluate(text, i, "hi") == []
    result = asyncio.run(triage.route(AgentContext(session=None, providers=None), i))
    assert result.department == "general" and not result.red_flags
    assert "headache" in result.reasons[0] and any("Eye" in r for r in result.reasons)


# --------------------------------------------------------------------------- full replay


def test_full_live_transcript_reaches_a_token(guest_client: TestClient) -> None:
    sid = guest_client.post("/api/sessions", json={"language": "hi"}).json()["id"]
    stages = []
    for text in LIVE_TRANSCRIPT:
        s = _say(guest_client, sid, text)
        stages.append(s["stage"])
        assert "child" not in s["prompt"]["text_en"].lower(), (text, s["prompt"]["text_en"])
    assert "emergency" not in stages
    assert s["stage"] == "token" and s["token"]["department"] == "general"
    assert s["emergency_ref"] is None and s["triage"]["red_flags"] == []
    i = s["intake"]
    assert i["age"] in (21, None) and i["age_group"] != "child"
    assert i["duration_days"] == 2 and i["severity_1to5"] == 4
    assert i["medicines"] == [] and i["allergies"] == []
    assert {"medicines", "allergies"} <= set(i["extra"]["none_fields"])
    assert s["triage"]["reasons"][0].startswith("R5") and "headache" in s["triage"]["reasons"][0]
    staff = guest_client.post("/api/staff/login", json={"pin": "2468"}).json()["token"]
    summary = guest_client.get(f"/api/patients/{sid}/summary", headers={"X-Staff-Token": staff}).json()
    assert "Eye" in summary["summary_en"] and "RED FLAGS: none" in summary["summary_en"]
