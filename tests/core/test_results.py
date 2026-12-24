import pytest

from core.results import ResultState, RiskCategory, decide_state


def test_there_are_exactly_three_result_states() -> None:
    assert {state.value for state in ResultState} == {
        "MATCH_FOUND",
        "NO_MATCH_IN_SOURCES",
        "COULD_NOT_CHECK",
    }


def test_no_result_state_suggests_reassurance() -> None:
    for state in ResultState:
        assert "SAFE" not in state.value
        assert "OK" not in state.value.split("_")


def test_risk_categories() -> None:
    assert [category.value for category in RiskCategory] == [
        "contraindicated",
        "high",
        "moderate",
        "note",
    ]


@pytest.mark.parametrize(
    ("has_findings", "has_unresolved", "expected"),
    [
        (True, False, ResultState.MATCH_FOUND),
        (True, True, ResultState.MATCH_FOUND),
        (False, True, ResultState.COULD_NOT_CHECK),
        (False, False, ResultState.NO_MATCH_IN_SOURCES),
    ],
)
def test_state_precedence_truth_table(
    has_findings: bool, has_unresolved: bool, expected: ResultState
) -> None:
    assert decide_state(has_findings=has_findings, has_unresolved=has_unresolved) is expected


def test_no_match_requires_everything_resolved() -> None:
    """Fail closed: an unresolved item can never end in NO_MATCH_IN_SOURCES."""
    for has_findings in (True, False):
        state = decide_state(has_findings=has_findings, has_unresolved=True)
        assert state is not ResultState.NO_MATCH_IN_SOURCES
