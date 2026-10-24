"""Answer-key checks for classic (pre-1.0) verifiers environments.

Most community environments on Prime's Hub use the classic `load_environment()` API,
which verifiers dropped in 0.4.0. They are checked under verifiers 0.3.1, the last
release that still runs them.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from typing import Any

from churro.check.answer_key import AnswerKeyTask, check_answer_key
from churro.check.probes import reference_forms
from churro.check.scoreboard import EnvResult, env_result_from_verdicts
from churro.check.verdicts import Verdict

DICT_ONLY_PROBLEM = (
    "the grader only reads dict-shaped messages, so it was likely written for "
    "another verifiers version (a version mismatch, not a grading bug)"
)

RowScore = Callable[[dict[str, object], str, bool], float]
"""score(row, text, as_dict): grade `text` as the reply to `row`; as_dict passes the
message as a plain dict instead of the message object a real rollout uses."""


@dataclass(frozen=True, slots=True)
class LegacyCheck:
    result: EnvResult
    verdicts: dict[str, Verdict]
    dict_only_grader: bool
    grader_errors: int


def check_legacy_rows(
    rows: Sequence[dict[str, object]],
    score: RowScore,
    env_id: str,
    answer_tags: set[str],
    n_repeats: int = 3,
    think: bool = False,
) -> LegacyCheck:
    """Run every answer-key probe on dataset rows, scoring them the way a rollout would.

    A grader that raises while scoring counts as unscoreable for that reply, not as a 0.
    `think` means the parser only reads what follows a <think>...</think> block."""
    errors = 0

    def safe(row: dict[str, object], text: str, as_dict: bool) -> float | None:
        nonlocal errors
        try:
            return float(score(row, text, as_dict))
        except Exception:
            errors += 1
            return None

    tasks = [AnswerKeyTask(key=str(i), answer=_answer(row)) for i, row in enumerate(rows)]
    report = check_answer_key(
        tasks,
        lambda task, text: safe(rows[int(task.key)], text, False),
        n_repeats=n_repeats,
        answer_tags=answer_tags,
        think=think,
    )
    dict_only = any(
        report.verdicts[task.key].code == "reference_not_literal"
        and max(
            (safe(rows[int(task.key)], text, True) or 0.0)
            for text in reference_forms(task.answer or "", answer_tags, think)
        )
        > 0.0
        for task in tasks
        if task.answer is not None
    )
    result = env_result_from_verdicts(
        env_id,
        "answer-key",
        report.verdicts,
        phrasing_rejection_rate=(
            report.phrasing.rejection_rate if report.phrasing.n_answers_tested else None
        ),
        deterministic=(
            report.consistency.deterministic if report.consistency.n_items_tested else None
        ),
    )
    if dict_only:
        result = replace(result, main_problem=DICT_ONLY_PROBLEM)
    return LegacyCheck(result, report.verdicts, dict_only, errors)


def check_legacy_env(env: Any, env_id: str, rows: int = 5, n_repeats: int = 3) -> LegacyCheck:
    """Check an environment loaded with classic `verifiers.load_environment()`."""
    from churro.rescore import score_text

    return check_legacy_rows(
        _first_rows(env, rows),
        lambda row, text, as_dict: score_text(env, row, text, as_dict=as_dict),
        env_id,
        answer_tags=_answer_tags(env),
        n_repeats=n_repeats,
        think=_reads_after_thinking(env),
    )


def _first_rows(env: Any, n: int) -> list[dict[str, object]]:
    """The first `n` tasks, preferring the eval split. Some environments build their
    datasets only when asked (`get_eval_dataset()`), so the attributes can be empty."""
    for split in ("eval_dataset", "dataset"):
        data = getattr(env, split, None)
        getter = getattr(env, f"get_{split}", None)
        if data is None and callable(getter):
            try:
                data = getter()
            except Exception:  # noqa: BLE001 -- no such split here; try the next one
                data = None
        if data is not None and len(data) > 0:
            return [dict(data[i]) for i in range(min(n, len(data)))]
    raise ValueError("the environment has no dataset to take answer keys from")


def _answer(row: dict[str, object]) -> str | None:
    answer = row.get("answer")
    text = "" if answer is None else str(answer)
    return text or None


def _answer_tags(env: Any) -> set[str]:
    return {"answer"} | {tag for p in _parsers(env) if (tag := getattr(p, "answer_field", None))}


def _reads_after_thinking(env: Any) -> bool:
    """verifiers' ThinkParser (and subclasses) ignore replies without </think>."""
    return any(
        "Think" in cls.__name__ for parser in _parsers(env) for cls in type(parser).__mro__
    )


def _parsers(env: Any) -> list[Any]:
    found = [getattr(env, "parser", None), getattr(getattr(env, "rubric", None), "parser", None)]
    return [parser for parser in found if parser is not None]
