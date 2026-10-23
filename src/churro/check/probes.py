from __future__ import annotations

from collections.abc import Iterable


def reference_forms(answer: str, answer_tags: Iterable[str] = ("answer",)) -> list[str]:
    """The reference answer in each format a grader's parser might expect."""
    tags = sorted(set(answer_tags) | {"answer"})
    return [answer, f"\\boxed{{{answer}}}", *(f"<{tag}>{answer}</{tag}>" for tag in tags)]


def plausible_wrong(answer: str, other_answers: Iterable[str]) -> str | None:
    """A real answer to a different task: well-formed, but wrong for this one."""
    own = _normalize(answer)
    return next(
        (other for other in other_answers if (key := _normalize(other)) and key != own),
        None,
    )


def _normalize(text: str) -> str:
    return text.strip().lower()
