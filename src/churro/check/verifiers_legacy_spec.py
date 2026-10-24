from __future__ import annotations

import pytest

from churro.check.verifiers_legacy import check_legacy_rows

ROWS = [
    {"prompt": "17 x 23?", "answer": "391"},
    {"prompt": "20 x 20?", "answer": "400"},
    {"prompt": "no key", "answer": ""},
]


def _exact(row: dict[str, object], text: str, as_dict: bool) -> float:
    return 1.0 if text == row["answer"] else 0.0


def _dict_only(row: dict[str, object], text: str, as_dict: bool) -> float:
    # iso8601-recurrence under verifiers 0.3.0: only dict-shaped messages are read.
    return 1.0 if as_dict and text == row["answer"] else 0.0


def _crashes_on_blank(row: dict[str, object], text: str, as_dict: bool) -> float:
    if not text:
        raise ValueError("empty completion")
    return 1.0 if text == row["answer"] else 0.0


class TestCheckLegacyRows:
    def test_working_grader_with_one_row_missing_its_answer(self) -> None:
        check = check_legacy_rows(ROWS, _exact, "org/mult", answer_tags={"answer"}, n_repeats=2)

        assert (
            check.result.summary.status,
            check.result.summary.n_checked,
            check.verdicts["2"].code,
            check.dict_only_grader,
            check.grader_errors,
        ) == ("ok", 2, "no_reference", False, 0)

    def test_dict_only_grader_is_reported_as_a_version_mismatch_not_a_bug(self) -> None:
        check = check_legacy_rows(ROWS, _dict_only, "org/iso", answer_tags={"answer"}, n_repeats=2)

        assert (check.dict_only_grader, check.result.summary.status, check.result.main_problem) == (
            True,
            "unchecked",
            "the grader only reads dict-shaped messages, so it was likely written for "
            "another verifiers version (a version mismatch, not a grading bug)",
        )

    def test_grader_crashes_count_as_unscoreable_and_are_tallied(self) -> None:
        check = check_legacy_rows(ROWS[:2], _crashes_on_blank, "org/crash", answer_tags={"answer"}, n_repeats=2)

        assert (check.result.summary.status, check.grader_errors) == ("ok", 2)


class ThinkParser:  # stands in for verifiers.ThinkParser; matched by class name
    answer_field = None


class _FakeEnv:
    def __init__(self, parser: object, eval_rows: list[dict[str, object]] | None, lazy: bool) -> None:
        self.parser = parser
        self.rubric = None
        self.eval_dataset = None if lazy else eval_rows
        self.dataset = None
        self._rows = eval_rows

    def get_eval_dataset(self) -> list[dict[str, object]] | None:
        return self._rows


class TestEnvironmentShape:
    def test_reads_datasets_that_are_built_only_when_asked(self) -> None:
        from churro.check.verifiers_legacy import _first_rows

        env = _FakeEnv(object(), [{"answer": "1"}, {"answer": "2"}], lazy=True)

        assert _first_rows(env, 5) == [{"answer": "1"}, {"answer": "2"}]

    def test_an_environment_without_any_dataset_says_so(self) -> None:
        from churro.check.verifiers_legacy import _first_rows

        with pytest.raises(ValueError, match="no dataset"):
            _first_rows(_FakeEnv(object(), None, lazy=True), 5)

    def test_spots_think_tag_parsers_by_class(self) -> None:
        from churro.check.verifiers_legacy import _reads_after_thinking

        class Custom(ThinkParser):
            pass

        assert _reads_after_thinking(_FakeEnv(Custom(), [], lazy=False))
        assert not _reads_after_thinking(_FakeEnv(object(), [], lazy=False))
