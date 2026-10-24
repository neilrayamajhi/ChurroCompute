from __future__ import annotations

from collections.abc import Callable, Iterable

Format = Callable[[str], str]

# For parsers that only read what comes after </think> (verifiers' ThinkParser).
THINK_PREFIX = "<think>\nI worked it out.\n</think>\n"


def answer_formats(answer_tags: Iterable[str] = ("answer",), think: bool = False) -> list[Format]:
    """Each way a grader's parser might expect an answer to be written.

    The first format is the bare answer. `think` wraps every format in a reasoning block,
    for environments whose parser ignores replies without one."""
    tags = sorted(set(answer_tags) | {"answer"})
    formats: list[Format] = [
        lambda answer: answer,
        lambda answer: f"\\boxed{{{answer}}}",
        *(_tagged(tag) for tag in tags),
    ]
    if think:
        return [_after_thinking(form) for form in formats]
    return formats


def reference_forms(
    answer: str, answer_tags: Iterable[str] = ("answer",), think: bool = False
) -> list[str]:
    """The reference answer in each format a grader's parser might expect."""
    return [form(answer) for form in answer_formats(answer_tags, think)]


def plausible_wrong(answer: str, other_answers: Iterable[str]) -> str | None:
    """A real answer to a different task: well-formed, but wrong for this one."""
    own = _normalize(answer)
    return next(
        (other for other in other_answers if (key := _normalize(other)) and key != own),
        None,
    )


def _tagged(tag: str) -> Format:
    return lambda answer: f"<{tag}>{answer}</{tag}>"


def _after_thinking(form: Format) -> Format:
    return lambda answer: THINK_PREFIX + form(answer)


def _normalize(text: str) -> str:
    return text.strip().lower()
