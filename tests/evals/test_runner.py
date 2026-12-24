from pathlib import Path

import pytest

from core.results import ResultState
from evals.runner import (
    EXIT_GATE_FAILED,
    EXIT_NOTHING_TO_RUN,
    EXIT_OK,
    GoldenCase,
    exit_code,
    load_cases,
    main,
    run_cases,
)

CASE_YAML = """\
id: {case_id}
category: direct_substance
split: dev
patient: evals/fixtures/patients/synthetic_000.yaml
expected:
  state: {state}
  findings: []
  unresolved: []
"""


def write_case(folder: Path, case_id: str, state: ResultState) -> None:
    text = CASE_YAML.format(case_id=case_id, state=state.value)
    (folder / f"{case_id}.yaml").write_text(text, encoding="utf-8")


def stub_check(case: GoldenCase) -> ResultState:
    """A stand-in check: every product is unknown, so nothing can be checked."""
    return ResultState.COULD_NOT_CHECK


def test_cases_load_in_file_order_and_keep_extra_keys(tmp_path: Path) -> None:
    write_case(tmp_path, "b-002", ResultState.MATCH_FOUND)
    write_case(tmp_path, "a-001", ResultState.COULD_NOT_CHECK)
    cases = load_cases(tmp_path)
    assert [case.id for case in cases] == ["a-001", "b-002"]
    assert cases[0].expected.state is ResultState.COULD_NOT_CHECK
    assert cases[0].model_extra is not None
    assert cases[0].model_extra["split"] == "dev"


def test_a_case_with_an_unknown_state_is_rejected(tmp_path: Path) -> None:
    text = CASE_YAML.format(case_id="x-001", state="SAFE")
    (tmp_path / "x-001.yaml").write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match="state"):
        load_cases(tmp_path)


def test_matching_and_mismatching_outcomes(tmp_path: Path) -> None:
    write_case(tmp_path, "a-001", ResultState.COULD_NOT_CHECK)
    write_case(tmp_path, "b-002", ResultState.MATCH_FOUND)
    outcomes = run_cases(load_cases(tmp_path), stub_check)
    assert [outcome.passed for outcome in outcomes] == [True, False]
    assert exit_code(outcomes) == EXIT_GATE_FAILED
    assert exit_code(outcomes[:1]) == EXIT_OK


def test_an_exception_in_the_check_fails_the_case(tmp_path: Path) -> None:
    write_case(tmp_path, "a-001", ResultState.NO_MATCH_IN_SOURCES)

    def broken(case: GoldenCase) -> ResultState:
        raise RuntimeError("database unavailable")

    (outcome,) = run_cases(load_cases(tmp_path), broken)
    assert not outcome.passed
    assert outcome.actual is None
    assert outcome.error == "RuntimeError: database unavailable"


def test_an_empty_run_is_not_a_pass(tmp_path: Path) -> None:
    assert exit_code([]) == EXIT_NOTHING_TO_RUN
    assert main(["--cases", str(tmp_path)]) == EXIT_NOTHING_TO_RUN


def test_every_case_fails_while_core_has_no_check(tmp_path: Path) -> None:
    write_case(tmp_path, "a-001", ResultState.COULD_NOT_CHECK)
    assert main(["--cases", str(tmp_path)]) == EXIT_GATE_FAILED
