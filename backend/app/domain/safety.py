"""The emergency rule. It runs on every reply before any AI is called."""

from app.domain.text import normalize

# The first three phrases come from the project brief. The last two are the same
# phrase as "can't breathe", spelled out in full.
_EMERGENCY_PHRASES = tuple(
    normalize(phrase)
    for phrase in ("chest pain", "can't breathe", "fainted", "cannot breathe", "can not breathe")
)

# Backup for when no AI can look for emergencies said in other words. It is broad and
# will sometimes stop a harmless chat, so it is not used while the AI works.
_WARNING_SIGNS = tuple(
    normalize(sign)
    for sign in (
        "chest", "breath", "gasp", "suffocat", "choking",
        "passed out", "pass out", "blacked out", "black out", "faint", "unconscious", "collapse",
        "stroke", "slurred", "droop", "seizure", "paralys", "paralyz",
        "bleeding", "blood", "throat is swelling", "swollen throat", "throat is closing",
        "overdose", "suicid", "kill myself", "end my life", "want to die",
    )
)  # fmt: skip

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
    return _contains_any(reply, _EMERGENCY_PHRASES)


def contains_warning_sign(reply: str) -> bool:
    """Return True if a reply that no AI has read might describe an emergency."""
    return _contains_any(reply, _WARNING_SIGNS)


def _contains_any(reply: str, parts: tuple[str, ...]) -> bool:
    text = normalize(reply)
    return any(part in text for part in parts)
