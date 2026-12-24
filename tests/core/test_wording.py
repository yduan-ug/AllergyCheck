import pytest

from core.wording import BANNED_PHRASES, find_banned_phrases, is_allowed


def test_the_list_holds_the_phrases_named_in_the_rules() -> None:
    assert {"safe", "no risk", "you can take"} <= set(BANNED_PHRASES)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("This medicine is safe for you.", ["safe"]),
        ("SAFE to use", ["safe"]),
        ("There is no risk here.", ["no risk"]),
        ("There is no\n  risk here.", ["no risk"]),
        ("You can take it with food.", ["you can take"]),
        ("It is safe, so you can take it.", ["safe", "you can take"]),
    ],
)
def test_banned_phrases_are_found(text: str, expected: list[str]) -> None:
    assert find_banned_phrases(text) == expected
    assert not is_allowed(text)


@pytest.mark.parametrize(
    "text",
    [
        "No match found in the listed sources.",
        "Could not check this product.",
        "A match was found. Speak to a doctor or pharmacist.",
        "See the safety information in the leaflet.",
        "This combination is unsafe.",
        "",
    ],
)
def test_neutral_text_is_allowed(text: str) -> None:
    assert find_banned_phrases(text) == []
    assert is_allowed(text)
