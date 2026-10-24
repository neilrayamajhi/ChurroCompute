from __future__ import annotations

import pytest

from churro.check.probes import plausible_wrong, reference_forms


class TestReferenceForms:
    def test_plain_boxed_and_default_answer_tag(self) -> None:
        assert reference_forms("391") == [
            "391",
            "\\boxed{391}",
            "<answer>391</answer>",
        ]

    def test_adds_each_extra_tag_once_in_sorted_order(self) -> None:
        forms = reference_forms("abc", answer_tags=["reversed_text", "answer", "reversed_text"])

        assert forms == [
            "abc",
            "\\boxed{abc}",
            "<answer>abc</answer>",
            "<reversed_text>abc</reversed_text>",
        ]


    def test_think_wraps_every_form_in_a_reasoning_block(self) -> None:
        forms = reference_forms("7", think=True)

        assert len(forms) == 3
        assert all(f.startswith("<think>") and "</think>" in f for f in forms)
        assert forms[1].endswith("</think>\n\\boxed{7}")


class TestPlausibleWrong:
    @pytest.mark.parametrize(
        ("answer", "others", "expected"),
        [
            ("391", ["391", "412", "7"], "412"),
            ("Neutral", ["neutral ", "positive"], "positive"),
            ("391", ["391", " 391 "], None),
            ("391", [], None),
            ("391", ["", "  ", "412"], "412"),
        ],
        ids=[
            "first-different-answer",
            "ignores-case-and-whitespace-matches",
            "no-different-answer",
            "no-other-answers",
            "skips-blank-answers",
        ],
    )
    def test_picks_the_first_other_answer_that_differs(
        self, answer: str, others: list[str], expected: str | None
    ) -> None:
        assert plausible_wrong(answer, others) == expected
