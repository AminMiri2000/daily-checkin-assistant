import pytest

from app.domain.safety import (
    EMERGENCY_MESSAGE,
    contains_emergency_phrase,
    contains_warning_sign,
)


@pytest.mark.parametrize(
    "reply",
    [
        "I had some chest pain this morning.",  # sample patient T5
        "No chest pain today, just a cough.",  # T9: the rule is literal on purpose
        "Not good, I cant breathe properly.",  # T11: no apostrophe
        "I can't breathe",
        "I can’t breathe",
        "I can´t breathe",
        "I cannot breathe",
        "I can not breathe",
        "CHEST PAINS all night",
        "chest-pain",
        "chest\n  pain",
        "chest\u200b pain",  # invisible character
        "I fainted.",
        "I almost fainted in the kitchen",
    ],
)
def test_stops_on_emergency_phrases(reply: str) -> None:
    assert contains_emergency_phrase(reply)


@pytest.mark.parametrize(
    "reply",
    [
        "",
        "My knee is a bit stiff.",
        "It is in my chest. Pain is 3.",  # two sentences, not the phrase
        "I can breathe fine",
        "I feel faint",  # other wording is left to the second, AI-based check
        "My chest feels tight",
    ],
)
def test_ignores_other_replies(reply: str) -> None:
    assert not contains_emergency_phrase(reply)


@pytest.mark.parametrize(
    "reply",
    [
        "My chest feels tight",
        "I'm out of breath",
        "I passed out",
        "Blood everywhere",
        "I feel faint",
    ],
)
def test_warning_signs_are_broad(reply: str) -> None:
    assert contains_warning_sign(reply)


@pytest.mark.parametrize("reply", ["Low.", "7.5", "My knee is stiff", "Sore throat", "Skip"])
def test_warning_signs_ignore_ordinary_replies(reply: str) -> None:
    assert not contains_warning_sign(reply)


def test_message_tells_the_patient_to_call_911() -> None:
    assert "Call 911" in EMERGENCY_MESSAGE
