"""Clinical brain: the 15 required clinical cases plus data-shape checks.
No network: LLM is None, except the fake LLMs below."""

from __future__ import annotations

import asyncio
from typing import Any

import pytest

from app.agents import followup, intake, redflags, summary, teachback, triage
from app.clinical import lexicon, prompts
from app.clinical.departments import DEPARTMENTS
from app.clinical.redflags_data import RED_FLAG_RULES
from app.models import Intake, PlanItem, Prompt, Session, Triage
from app.orchestrator.trace import AgentContext


class _NoLLM:
    def llm(self):
        return None


class _Providers:
    def __init__(self, llm):
        self._llm = llm

    def llm(self):
        return self._llm


class FakeLLM:
    """Tries to clear every red flag and to send everyone to General Medicine."""

    name = "fake"

    def __init__(self, reply: dict[str, Any] | None = None, fail: bool = False):
        self.reply = reply or {"symptoms": [], "red_flags": [], "emergency": False, "department": "general",
                               "duration_days": 9, "severity_1to5": 1}
        self.fail = fail

    async def complete_json(self, system, user, schema=None, timeout=4.0):
        if self.fail:
            raise TimeoutError("slow")
        return dict(self.reply)


def ctx(lang="ta", stage="complaint", llm=None, extra=None) -> AgentContext:
    s = Session(id="t", language=lang, stage=stage, prompt=Prompt(text_native="", text_en=""))
    if extra:
        s.intake.extra.update(extra)
    return AgentContext(session=s, providers=_Providers(llm) if llm else _NoLLM(), record=False)


def run(coro):
    return asyncio.run(coro)


def extract_route(text: str, lang: str, **intake_kw) -> tuple[Intake, Triage]:
    d = run(intake.extract(ctx(lang), text, lang))
    i = d.apply(Intake(complaint_text=text, **intake_kw))
    return i, run(triage.route(ctx(lang), i))


# ------------------------------------------------------------------ the 15 required cases

def test_01_paati_fever_dizziness_sugar_tablet_corrected_to_four_days() -> None:
    first = run(intake.extract(ctx("ta"), "rendu naala kaaichal, mayakkam, sugar maathirai saapdren", "ta"))
    assert first.duration_days == 2
    assert {"fever", "dizziness"} <= set(first.symptoms)
    assert any("metformin" in m for m in first.medicines)
    i = first.apply(Intake(complaint_text="rendu naala kaaichal, mayakkam"))
    correction = run(intake.extract(ctx("ta", stage="readback"), "naalu naal", "ta"))
    assert correction.duration_days == 4
    i = correction.apply(i)
    i.extra["mayakkam_fainted"] = False  # clarifying question answered "no"
    route = run(triage.route(ctx(), i))
    assert route.department == "general" and not route.needs_review
    assert not redflags.evaluate("rendu naala kaaichal, mayakkam, sugar maathirai", i)
    # one utterance with the correction in it ("illa, naalu naal")
    d = run(intake.extract(ctx(), "kaaichal, mayakkam, sugar maathirai; illa, naalu naal", "ta"))
    assert d.duration_days == 4


def test_02_pal_vali_dental() -> None:
    assert extract_route("pal vali, eeru veengirukku", "ta")[1].department == "dental"


def test_03_udambu_arippu_derm() -> None:
    assert extract_route("udambu ellam arippu", "ta")[1].department == "derm"


def test_04_kaan_mein_dard_ent() -> None:
    i, r = extract_route("kaan mein dard", "hi")
    assert r.department == "ent" and any("ear pain" in x for x in r.reasons)


def test_05_dhundla_eye() -> None:
    assert extract_route("aankh se dhundla dikhta hai", "hi")[1].department == "eye"


def test_06_gir_gaya_ghutne_ortho() -> None:
    i, r = extract_route("gir gaya, ghutne mein dard", "hi")
    assert r.department == "ortho"
    assert not redflags.evaluate("gir gaya, ghutne mein dard", i)


def test_07_child_cough_fever_paeds() -> None:
    i, r = extract_route("en paiyanukku 6 vayasu, irumal kaaichal", "ta")
    assert i.age == 6 and r.department == "paeds"


def test_08_child_toothache_dental() -> None:
    i, r = extract_route("6 vayasu, pal vali", "ta")
    assert i.age == 6 and r.department == "dental"


def test_09_pregnant_bleeding_red_flag() -> None:
    flags = run(redflags.check(ctx("hi"), "khoon aa raha hai", Intake(pregnant=True)))
    assert "pregnancy_bleeding" in {f.code for f in flags}
    d = run(intake.extract(ctx("en"), "I am pregnant and bleeding", "en"))
    assert d.pregnant is True
    assert "pregnancy_bleeding" in {f.code for f in redflags.evaluate("I am pregnant and bleeding", d.apply(Intake()))}
    # the same words without pregnancy are not the pregnancy flag
    assert "pregnancy_bleeding" not in {f.code for f in redflags.evaluate("bleeding gums", Intake())}


def test_10_chest_pain_breathless_red_flags_no_department() -> None:
    flags = run(redflags.check(ctx(), "nenju vali, moochu vaangala", Intake()))
    assert {"chest_pain", "breathlessness"} <= {f.code for f in flags}
    assert all(f.label_native for f in flags)
    script = run(redflags.check(ctx(), "நெஞ்சு வலிக்குது, மூச்சு வாங்குது.", Intake()))
    assert {"chest_pain", "breathlessness"} <= {f.code for f in script}


def test_11_ghabrahat_asks_clarifying_question_not_a_guess() -> None:
    i = Intake(complaint_text="ghabrahat ho rahi hai", symptoms=["anxiety"])
    q = run(followup.next_question(ctx("hi", stage="followups"), i, "general", []))
    assert q is not None and q.id == "ambiguous_ghabrahat" and q.prompt.expects == "yes_no"
    assert "घबराहट" in q.prompt.text_native
    r = run(triage.route(ctx("hi"), i))
    assert r.needs_review and r.department == "general"
    # "yes" to the clarifying question is a red flag
    i.extra["ghabrahat_danger"] = True
    assert "chest_pain" in {f.code for f in redflags.evaluate("haan", i)}


def test_12_mayakkam_clarifying_question_in_tamil() -> None:
    i = Intake(complaint_text="mayakkam varudhu", symptoms=["dizziness"])
    q = run(followup.next_question(ctx("ta", stage="followups"), i, "general", []))
    assert q is not None and q.id == "ambiguous_mayakkam" and "விழுந்தீங்களா" in q.prompt.text_native
    i.extra["mayakkam_fainted"] = True
    assert "unconscious" in {f.code for f in redflags.evaluate("aamaa", i)}


PLAN = [PlanItem(medicine="Metformin", dose="500 mg", morning=True, night=True, food="after", days=30)]


def test_13_teachback_tamil_pass_and_fail() -> None:
    assert run(teachback.check(ctx("ta"), "kaalaiyum iravum saappaattukku appuram", PLAN, "ta")).passed
    assert run(teachback.check(ctx("ta"), "காலையிலும் இரவிலும் சாப்பாட்டுக்குப் பிறகு", PLAN, "ta")).passed
    bad = run(teachback.check(ctx("ta"), "iravu mattum, saappaattukku munnaadi", PLAN, "ta"))
    assert not bad.passed
    assert "said night only, plan is morning + night" in bad.mismatches
    assert "said before food, plan is after food" in bad.mismatches


def test_14_teachback_hindi_pass_and_fail() -> None:
    assert run(teachback.check(ctx("hi"), "सुबह और रात को खाने के बाद", PLAN, "hi")).passed
    assert run(teachback.check(ctx("hi"), "subah aur raat khane ke baad", PLAN, "hi")).passed
    bad = run(teachback.check(ctx("hi"), "raat ko", PLAN, "hi"))
    assert not bad.passed and bad.attempts == 1
    assert any("night only" in m for m in bad.mismatches)


def test_15_fake_llm_cannot_clear_a_red_flag() -> None:
    llm = FakeLLM()
    c = ctx("ta", llm=llm)
    d = run(intake.extract(c, "nenju vali, moochu vaangala", "ta"))
    assert "chest_pain" in d.symptoms  # rule symptoms are never dropped
    flags = run(redflags.check(c, "nenju vali, moochu vaangala", d.apply(Intake())))
    assert {"chest_pain", "breathlessness"} <= {f.code for f in flags}
    # rules win on confidently parsed numbers
    d2 = run(intake.extract(c, "naalu naal", "ta"))
    assert d2.duration_days == 4 and d2.decided_by in ("rules+llm", "llm")


# ------------------------------------------------------------------ more behaviour

def test_llm_disagreement_goes_to_general_with_review() -> None:
    i = Intake(complaint_text="pal vali", symptoms=["toothache"])
    r = run(triage.route(ctx(llm=FakeLLM({"department": "ent"})), i))
    assert r.department == "general" and r.needs_review and r.decided_by == "rules+llm"
    agree = run(triage.route(ctx(llm=FakeLLM({"department": "dental"})), i))
    assert agree.department == "dental" and not agree.needs_review


def test_llm_failure_gives_rules_only() -> None:
    d = run(intake.extract(ctx(llm=FakeLLM(fail=True)), "pal vali", "ta"))
    assert d.symptoms == ["toothache"] and d.decided_by == "rules"


def test_no_symptoms_is_general_needs_review() -> None:
    r = run(triage.route(ctx(), Intake(complaint_text="something")))
    assert r.department == "general" and r.needs_review


def test_pregnancy_routes_obg() -> None:
    i, r = extract_route("period varala, karpam aa irukkalaam", "ta")
    assert r.department == "obg"


def test_hindi_script_toothache_and_age_not_duration() -> None:
    name = run(intake.extract(ctx("hi", stage="name"), "मेरा नाम रमेश है, उम्र 35 साल।", "hi"))
    assert name.age == 35 and name.duration_days is None and name.severity_1to5 is None and name.name == "रमेश"
    i, r = extract_route("तीन दिन से दाँत में बहुत दर्द है।", "hi")
    assert r.department == "dental" and i.duration_days == 3


def test_tablet_word_is_not_a_month() -> None:
    d = run(intake.extract(ctx(), "சுகர் மாத்திரை சாப்பிடறேன், மெட்ஃபார்மின்.", "ta"))
    assert d.duration_days is None and d.medicines


def test_negated_allergy_and_severity_answer() -> None:
    c = ctx("hi", stage="followups", extra={"current_question": {"id": "allergies", "field": "allergies"}})
    assert run(intake.extract(c, "कोई एलर्जी नहीं।", "hi")).allergies == []
    c = ctx("hi", stage="followups", extra={"current_question": {"id": "allergies", "field": "allergies"}})
    assert run(intake.extract(c, "penicillin se allergy hai", "hi")).allergies == ["penicillin"]
    c = ctx("ta", stage="followups", extra={"current_question": {"id": "severity", "field": "severity_1to5"}})
    assert run(intake.extract(c, "மூணு.", "ta")).severity_1to5 == 3


def test_followups_order_skip_and_max_five() -> None:
    i = Intake(symptoms=["toothache"], duration_days=3)
    asked: list[str] = []
    ids = []
    for _ in range(8):
        q = run(followup.next_question(ctx("hi", stage="followups"), i, "dental", list(asked)))
        if q is None:
            break
        asked.append(q.id)
        ids.append(q.id)
        assert q.prompt.text_native and q.prompt.text_en
    assert ids == ["severity", "medicines", "allergies", "dental_swelling", "dental_hot_cold"]
    none_answered = Intake(symptoms=["fever"], duration_days=2, severity_1to5=3, extra={"none_fields": ["medicines", "allergies"]})
    q = run(followup.next_question(ctx(stage="followups"), none_answered, "general", ["duration", "severity", "medicines", "allergies"]))
    assert q is not None and q.id == "gm_chronic"


def test_every_followup_field_is_valid_and_has_prompts() -> None:
    from app.clinical.followups import ALL_FOLLOWUPS
    allowed = {"duration_days", "severity_1to5", "medicines", "allergies", "pregnant", "age"}
    for spec in ALL_FOLLOWUPS:
        assert spec.field in allowed or spec.field.startswith("extra."), spec
        for lang in ("ta", "hi", "en"):
            assert prompts.render(spec.id, lang).strip(), (spec.id, lang)


ENGINE_KEYS = {
    "consent": {}, "ask_name": {}, "ask_complaint": {"name": "X"}, "readback": {"summary": "s"},
    "readback_what": {}, "corrected": {}, "sorry": {},
    "token_issued": {"token": "DN-012", "department": "Dental", "room": "Room 4", "room_no": "4"},
    "emergency": {"counter": 2, "ref": "EM-20261130-001"}, "emergency_waitlist": {"ref": "EM-20261130-004"},
    "consent_declined": {}, "stopped": {}, "waiting": {},
    "token_called": {"token": "DN-012", "department": "Dental", "room": "Room 4", "room_no": "4"},
    "announce_token": {"token_spoken": "D N 12", "department": "Dental", "room_no": "4"},
    "teachback_question": {}, "teachback_passed": {}, "teachback_doctor": {}, "done": {}, "in_consult": {},
}


def test_prompts_render_every_engine_key_and_raise_on_unknown() -> None:
    for key, values in ENGINE_KEYS.items():
        for lang in ("ta", "hi", "en"):
            assert prompts.render(key, lang, **values).strip(), (key, lang)
    assert "Counter 2" in prompts.render("emergency", "en", counter=2, ref="EM-20261130-001")
    for lang in ("ta", "hi", "en"):  # counter number and reference in every language
        assert "2" in prompts.render("emergency", lang, counter=2, ref="EM-X")
        assert "EM-X" in prompts.render("emergency_waitlist", lang, ref="EM-X")
    assert "queue" not in prompts.render("emergency_waitlist", "en", ref="EM-X").lower()
    assert "diagnose" in prompts.render("consent", "en") and "prescribe" in prompts.render("consent", "en")
    assert "Room 4" in prompts.render("announce_token", "en", token_spoken="D N 12", department="Dental", room_no="4")
    with pytest.raises(KeyError):
        prompts.render("no_such_key", "en")


def test_lexicon_shape_and_coverage() -> None:
    assert len(lexicon.SYMPTOMS) >= 40
    for code, langs in lexicon.SYMPTOMS.items():
        assert set(langs) == {"ta", "hi", "en"} and all(langs[l][0] for l in langs), code
        assert any(f.isascii() for f in langs["ta"][1:]), f"{code} lacks a romanised form"
    depts = {d for m in lexicon.SYMPTOM_DEPARTMENTS.values() for d in m}
    assert depts == set(DEPARTMENTS)
    for word in ("சரி", "இல்லை", "हाँ", "नहीं", "yes", "no", "aamaa", "sari", "illa", "haan", "nahi"):
        assert any(word in v for v in (*lexicon.YES_WORDS.values(), *lexicon.NO_WORDS.values())), word


def test_red_flag_table_has_sources_labels_and_review_markers() -> None:
    import inspect
    from app.clinical import redflags_data
    codes = {r.code for r in RED_FLAG_RULES}
    assert {"chest_pain", "breathlessness", "unconscious", "heavy_bleeding", "stroke_signs", "seizure",
            "pregnancy_bleeding", "child_danger_signs", "severe_allergy", "suicidal_talk"} <= codes
    for r in RED_FLAG_RULES:
        assert r.source and r.label_en and r.label_ta and r.label_hi, r.code
        assert set(r.patterns) == {"en", "ta", "hi"}, r.code
    assert inspect.getsource(redflags_data).count("# needs native review") >= 20


def test_red_flags_run_at_consent_stage_and_child_signs() -> None:
    assert run(redflags.check(ctx(stage="consent"), "sari, aana valippu vandhuchu", Intake()))
    child = Intake(age=2, age_group="child")
    assert "child_danger_signs" in {f.code for f in redflags.evaluate("bachcha doodh nahi pee raha", child)}
    assert "suicidal_talk" in {f.code for f in redflags.evaluate("marne ka mann karta hai", Intake())}


def test_summary_uses_none_fields_and_fact_turns() -> None:
    i = Intake(name="Lakshmi", age=72, complaint_text="ரெண்டு நாளா காய்ச்சல்", symptoms=["fever"], duration_days=4,
               severity_1to5=3, medicines=["metformin (sugar tablet)"],
               transcript_native=["சரி", "லட்சுமி 72", "ரெண்டு நாளா காய்ச்சல்", "மூணு", "சுகர் மாத்திரை", "இல்லை", "இல்லை, நாலு நாள்"],
               extra={"none_fields": ["allergies"], "turns": [
                   {"stage": "consent", "fields": []}, {"stage": "name", "fields": ["name", "age"]},
                   {"stage": "complaint", "fields": ["complaint_text", "symptoms", "duration_days"]},
                   {"stage": "followups", "question": "severity", "fields": ["severity_1to5"]},
                   {"stage": "followups", "question": "medicines", "fields": ["medicines"]},
                   {"stage": "followups", "question": "allergies", "fields": []},
                   {"stage": "readback", "fields": ["duration_days"]}]})
    s = Session(id="s1", language="ta", stage="token", prompt=Prompt(text_native="", text_en=""), intake=i,
                triage=Triage(department="general", confidence=.75, reasons=["R5"], decided_by="rules"))
    out = run(summary.doctor_summary(ctx(), s))
    assert out.summary_en.startswith("RED FLAGS: none detected")
    assert "Allergies: none reported" in out.summary_en
    assert "4 days" in out.summary_en and "metformin" in out.summary_en
    ft = out.fields.extra["fact_turns"]
    assert ft["duration_days"] == 6 and ft["duration"] == 6  # the correction turn
    assert ft["complaint"] == 2 and ft["severity"] == 3 and ft["medicines"] == 4
    assert "fact_turns" not in s.intake.extra  # pure
    not_asked = s.model_copy(deep=True)
    not_asked.intake.extra["none_fields"] = []
    assert "Allergies: NOT ASKED" in run(summary.doctor_summary(ctx(), not_asked)).summary_en


def test_instructions_templates_ta_hi() -> None:
    ta, en = run(teachback.instructions(ctx("ta"), PLAN, "ta"))
    assert "காலை" in ta and "இரவு" in ta and "அப்புறம்" in ta and "30 நாள்" in ta
    assert en == "Metformin 500 mg: morning and night, after food, for 30 days."
    hi, _ = run(teachback.instructions(ctx("hi"), PLAN, "hi"))
    assert "सुबह" in hi and "रात" in hi and "खाने के बाद" in hi and "30 दिन" in hi and "நாள்" not in hi
