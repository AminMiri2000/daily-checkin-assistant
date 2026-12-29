import pytest

from app.domain.text import find_quote


@pytest.mark.parametrize(
    ("quote", "reply", "expected"),
    [
        ("a 7", "I'd say A 7.", "A 7"),
        ("can't sleep", "I can’t   sleep", "can’t   sleep"),
        ("7.5", "About 7.5 hours", "7.5"),
        ("stiff knee", "My knee is stiff", None),  # same words, different order
        ("1", "It is 12", None),  # part of another number
        ("", "Anything", None),
        ("   ", "Anything", None),
        ("a.c", "abc", None),  # punctuation is never treated as a pattern
    ],
)
def test_find_quote(quote: str, reply: str, expected: str | None) -> None:
    assert find_quote(quote, reply) == expected
