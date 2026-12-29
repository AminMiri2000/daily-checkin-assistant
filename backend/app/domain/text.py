"""Helpers for comparing text typed by people, who mix quotes, spacing and case."""

import re
import unicodedata

# Every character people and phones use as an apostrophe.
_APOSTROPHES = "'’‘`´ʼ＇"
_APOSTROPHE_CLASS = f"[{re.escape(_APOSTROPHES)}]"
# People write "chest-pain" for "chest pain". Sentence punctuation is kept, so
# "It is in my chest. Pain is 3." does not turn into "chest pain".
_WORD_JOINERS = re.compile(r"[\s\-_/\u2010-\u2015]+")


def normalize(text: str) -> str:
    """Lowercase the text and remove differences that do not change its meaning."""
    # Apostrophes go first, because NFKC would split "´" into a space and an accent.
    text = re.sub(_APOSTROPHE_CLASS, "", text)
    text = unicodedata.normalize("NFKC", text).casefold()
    # Category "Cf" holds invisible characters that could split a word.
    text = "".join(char for char in text if unicodedata.category(char) != "Cf")
    return _WORD_JOINERS.sub(" ", text).strip()


def find_quote(quote: str, reply: str) -> str | None:
    """Return the part of ``reply`` that matches ``quote``, or None if it is not there.

    Case, spacing and apostrophe style may differ. The words may not. The result is
    cut from the reply itself, so the record always holds the patient's own text.
    """
    words = quote.split()
    if not words:
        return None
    pattern = r"\s+".join(_word_pattern(word) for word in words)
    match = re.search(rf"(?<!\w){pattern}(?!\w)", reply, flags=re.IGNORECASE)
    return match.group(0) if match else None


def _word_pattern(word: str) -> str:
    return "".join(
        f"{_APOSTROPHE_CLASS}?" if char in _APOSTROPHES else re.escape(char) for char in word
    )
