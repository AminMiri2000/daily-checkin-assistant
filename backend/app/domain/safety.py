"""The emergency rule. It runs on every reply before any AI is called."""

from app.domain.text import normalize

# The first three phrases come from the project brief. The last two are the same
# phrase as "can't breathe", spelled out in full.
_EMERGENCY_PHRASES = tuple(
    normalize(phrase)
    for phrase in ("chest pain", "can't breathe", "fainted", "cannot breathe", "can not breathe")
)

# Fixed text, written by a person. The AI never writes or changes this message.
EMERGENCY_MESSAGE = (
    "This could be an emergency. Call 911 now, or ask someone near you to call. "
    "This chat has stopped, and nobody is monitoring it."
)


def contains_emergency_phrase(reply: str) -> bool:
    """Return True if the reply includes an emergency phrase.

    The rule is literal on purpose: "No chest pain today" also stops the chat. A
    needless stop is far safer than guessing that a sentence was harmless.
    """
    text = normalize(reply)
    return any(phrase in text for phrase in _EMERGENCY_PHRASES)
