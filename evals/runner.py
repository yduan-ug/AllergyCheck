"""Golden-set runner.

Loads golden cases, runs each through a check function and compares the
result state with the expected one. The check function is passed in, so the
runner can be tested against a stub now and will call the same entry point
as the API once ``core`` has a check.

An empty case folder is an error. A gate that passes because it ran nothing
is worse than no gate.
"""

import argparse
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict

from core.results import ResultState

EXIT_OK = 0
EXIT_GATE_FAILED = 1
EXIT_NOTHING_TO_RUN = 2


class ExpectedResult(BaseModel):
    """The part of a case's expected result that the runner compares today."""

    model_config = ConfigDict(extra="allow")

    state: ResultState


class GoldenCase(BaseModel):
    """One golden case. Extra keys are kept so the full case format can load."""

    model_config = ConfigDict(extra="allow")

    id: str
    category: str
    expected: ExpectedResult


class CaseOutcome(BaseModel):
    """What happened when one case was run."""

    case_id: str
    expected: ResultState
    actual: ResultState | None
    error: str | None = None

    @property
    def passed(self) -> bool:
        return self.error is None and self.actual == self.expected


CheckFn = Callable[[GoldenCase], ResultState]


def load_cases(folder: Path) -> list[GoldenCase]:
    """Load every ``*.yaml`` case in ``folder``, sorted by file name."""
    cases: list[GoldenCase] = []
    for path in sorted(folder.glob("*.yaml")):
        raw: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
        cases.append(GoldenCase.model_validate(raw))
    return cases


def run_cases(cases: Sequence[GoldenCase], check: CheckFn) -> list[CaseOutcome]:
    """Run each case. An exception in the check counts as a failed case."""
    outcomes: list[CaseOutcome] = []
    for case in cases:
        try:
            actual = check(case)
        except Exception as exc:
            outcomes.append(
                CaseOutcome(
                    case_id=case.id,
                    expected=case.expected.state,
                    actual=None,
                    error=f"{type(exc).__name__}: {exc}",
                )
            )
            continue
        outcomes.append(CaseOutcome(case_id=case.id, expected=case.expected.state, actual=actual))
    return outcomes


def exit_code(outcomes: Sequence[CaseOutcome]) -> int:
    """Translate outcomes into a process exit code."""
    if not outcomes:
        return EXIT_NOTHING_TO_RUN
    return EXIT_OK if all(o.passed for o in outcomes) else EXIT_GATE_FAILED


def _check_not_implemented(case: GoldenCase) -> ResultState:
    raise NotImplementedError("core has no check yet")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the golden set.")
    parser.add_argument("--cases", type=Path, required=True, help="Folder of YAML cases")
    args = parser.parse_args(argv)

    cases = load_cases(args.cases)
    if not cases:
        print(f"No golden cases found in {args.cases}. Nothing was checked.", file=sys.stderr)
        return EXIT_NOTHING_TO_RUN

    outcomes = run_cases(cases, _check_not_implemented)
    for outcome in outcomes:
        status = "PASS" if outcome.passed else "FAIL"
        detail = outcome.error or f"expected {outcome.expected}, got {outcome.actual}"
        print(f"{status} {outcome.case_id}: {detail}")
    passed = sum(o.passed for o in outcomes)
    print(f"{passed} of {len(outcomes)} cases passed.")
    return exit_code(outcomes)


if __name__ == "__main__":
    sys.exit(main())
