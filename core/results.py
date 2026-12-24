"""Result states and the rule that chooses between them."""

from enum import StrEnum


class ResultState(StrEnum):
    """The only three outcomes of a check. There is no state that means "safe"."""

    MATCH_FOUND = "MATCH_FOUND"
    NO_MATCH_IN_SOURCES = "NO_MATCH_IN_SOURCES"
    COULD_NOT_CHECK = "COULD_NOT_CHECK"


class RiskCategory(StrEnum):
    """Risk category of a finding. Always read from the rule row, never set by a model."""

    CONTRAINDICATED = "contraindicated"
    HIGH = "high"
    MODERATE = "moderate"
    NOTE = "note"


def decide_state(*, has_findings: bool, has_unresolved: bool) -> ResultState:
    """Choose the result state for a finished check.

    Precedence is ``MATCH_FOUND`` > ``COULD_NOT_CHECK`` > ``NO_MATCH_IN_SOURCES``.
    ``NO_MATCH_IN_SOURCES`` is therefore only reachable when nothing matched
    and everything resolved, which is the fail-closed rule.
    """
    if has_findings:
        return ResultState.MATCH_FOUND
    if has_unresolved:
        return ResultState.COULD_NOT_CHECK
    return ResultState.NO_MATCH_IN_SOURCES
