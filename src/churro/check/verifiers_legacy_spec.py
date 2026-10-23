from __future__ import annotations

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
