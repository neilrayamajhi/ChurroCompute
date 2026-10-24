from __future__ import annotations

import pytest

from churro.check.breakdown import Entry, breakdown, breakdown_markdown, categorize


def _payload(env_id: str, status: str, **extra: object) -> dict[str, object]:
    return {
        "env_id": env_id,
        "summary": {"status": status},
        "main_problem": None,
        "phrasing_rejection_rate": 0.0,
        "deterministic": True,
        **extra,
    }


REGEX_CRAFT = _payload(
    "liuliu/regex-craft", "broken", main_problem="a wrong answer scores 0.5, as much as the correct answer (0.5)"
)
FINGPT = _payload("sgzsh269/fingpt-sentiment", "ok", phrasing_rejection_rate=1.0)
ISO8601 = _payload("joeljose/iso8601-recurrence", "unchecked", dict_only_grader=True)
CAPA_V1 = _payload(
    "kyleavery/capa",
    "unchecked",
    main_problem="built for verifiers 0.4+ (v1); not checked by the classic-environment pass",
)
DETERMINANT = _payload(
    "halfounce/exact-determinant",
    "unchecked",
    main_problem="the answer key scores 0 in every format; it may not be a literal answer",
)
TIMEOUT = _payload("x/slow", "unchecked", failure="timeout")
REVERSE = _payload("primeintellect/reverse-text", "ok")


class TestCategorize:
    @pytest.mark.parametrize(
        ("payload", "expected"),
        [
            (REGEX_CRAFT, "broken"),
            (_payload("a/b", "partly_broken"), "broken"),
            (FINGPT, "format_strict"),
            (REVERSE, "ok"),
            (ISO8601, "version_mismatch"),
            (CAPA_V1, "version_mismatch"),
            (DETERMINANT, "cant_check"),
            (TIMEOUT, "cant_check"),
        ],
        ids=[
            "wrong-scores-like-right",
            "partly-broken",
            "rejects-rewording",
            "fine",
            "dict-only-grader",
            "needs-v1-from-old-note",
            "answer-key-scores-zero",
            "timeout",
        ],
    )
    def test_sorts_each_result(self, payload: dict[str, object], expected: str) -> None:
        assert categorize(payload) == expected

    def test_a_version_mismatch_is_never_counted_as_a_grading_bug(self) -> None:
        assert categorize(_payload("a/b", "broken", dict_only_grader=True)) == "version_mismatch"


class TestBreakdown:
    def test_counts_only_checkable_environments_as_checked(self) -> None:
        result = breakdown([REGEX_CRAFT, FINGPT, ISO8601, CAPA_V1, DETERMINANT, REVERSE])

        assert (result.total, result.checked) == (6, 3)
        assert result.by_category["broken"] == [
            Entry("liuliu/regex-craft", "a wrong answer scores 0.5, as much as the correct answer (0.5)")
        ]

    def test_lists_environments_that_score_the_same_answer_differently(self) -> None:
        flaky = _payload("a/flaky", "ok", deterministic=False)

        assert breakdown([flaky, REVERSE]).inconsistent == ["a/flaky"]

    def test_markdown_leads_with_the_headline_numbers(self) -> None:
        markdown = breakdown_markdown(breakdown([REGEX_CRAFT, ISO8601, REVERSE]))

        assert markdown.splitlines()[0] == (
            "**3 environments.** 2 could be checked; 1 of those has a broken grader."
        )
        assert "- `liuliu/regex-craft`: a wrong answer scores 0.5" in markdown
