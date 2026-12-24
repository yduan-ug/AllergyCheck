"""Prohibited wording for user-facing text.

The app must never reassure, and must never give dose or treatment advice.
This module holds the phrase list and the check that fixed templates are
tested against and that model-written text must pass at runtime.

The list is deliberately small and literal. It grows only by adding phrases.
"""

import re

BANNED_PHRASES: tuple[str, ...] = (
    "safe",
    "no risk",
    "you can take",
)

_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (
        phrase,
        re.compile(r"\b" + r"\s+".join(map(re.escape, phrase.split())) + r"\b", re.IGNORECASE),
    )
    for phrase in BANNED_PHRASES
)


def find_banned_phrases(text: str) -> list[str]:
    """Return the banned phrases that occur in ``text``, in list order.

    Matching ignores case and treats any run of whitespace as one space.
    A phrase matches on word boundaries, so "safe" matches "safe" and
    "Safe." but not "unsafe" or "safety".
    """
    return [phrase for phrase, pattern in _PATTERNS if pattern.search(text)]


def is_allowed(text: str) -> bool:
    """Return True when ``text`` contains no banned phrase."""
    return not find_banned_phrases(text)
