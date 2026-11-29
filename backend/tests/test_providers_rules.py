"""Rules helpers: yes/no, numbers, durations and ages in ta/hi/en (script + romanised)."""

from __future__ import annotations

import pytest

from app.orchestrator.engine import guess_name, spoken_token
from app.providers import rules


@pytest.mark.parametrize("text", ["சரி", "हाँ", "yes", "sari", "haan ji", "ஆமா", "ok"])
def test_yes(text: str) -> None:
    assert rules.is_yes(text) and not rules.is_no(text)


@pytest.mark.parametrize("text", ["இல்லை", "नहीं", "no", "illa", "sari illa", "இல்லை, நாலு நாள்"])
def test_no(text: str) -> None:
    assert rules.is_no(text) and not rules.is_yes(text)


@pytest.mark.parametrize(
    ("text", "days"),
    [
        ("இல்லை, நாலு நாள்", 4), ("ரெண்டு நாளா காய்ச்சல்", 2), ("naalu naal", 4),
        ("do din se", 2), ("तीन दिन से", 3), ("since a week", 7), ("oru vaaram", 7),
        ("2 weeks", 14), ("ek mahina", 30), ("yesterday", 1), ("4days", 4),
        ("डेढ़ हफ्ते", 10.5), ("fever", None),
    ],
)
def test_duration(text: str, days: float | None) -> None:
    assert rules.parse_duration_days(text) == days


@pytest.mark.parametrize(
    ("text", "age"),
    [("எனக்கு 72 வயசு", 72), ("उम्र 35 साल", 35), ("ezhupathi rendu vayasu", 72),
     ("I am 8 years old", 8), ("room 4", None)],
)
def test_age(text: str, age: int | None) -> None:
    assert rules.parse_age(text) == age


def test_numbers_and_strip() -> None:
    assert rules.parse_number("மூணு") == 3
    assert rules.parse_number("twenty two") == 22
    assert rules.parse_number("४") == 4
    assert rules.strip_yes_no("இல்லை, நாலு நாள்.") == "நாலு நாள்"
    assert rules.strip_yes_no("no") == ""


def test_name_guess_and_token_speech() -> None:
    assert guess_name("என் பெயர் லட்சுமி. எனக்கு 72 வயசு.") == "லட்சுமி"
    assert guess_name("मेरा नाम रमेश है, उम्र 35 साल।") == "रमेश"
    assert guess_name("my name is asha devi") == "Asha Devi"
    assert guess_name("Maina") == "Maina"
    assert spoken_token("DN-012") == "D N 12"
