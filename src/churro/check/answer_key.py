from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from churro.check.probes import plausible_wrong, reference_forms
from churro.check.verdicts import EnvSummary, ProbeScores, Verdict, summarize, task_verdict
from churro.metrics.consistency import ConsistencyReport, consistency
from churro.metrics.narrowness import NarrownessReport, narrowness


@dataclass(frozen=True, slots=True)
class AnswerKeyTask:
    key: str
    answer: str | None


@dataclass(frozen=True, slots=True)
class AnswerKeyReport:
    verdicts: dict[str, Verdict]
    summary: EnvSummary
    phrasing: NarrownessReport
    consistency: ConsistencyReport


ScoreFn = Callable[[AnswerKeyTask, str], float | None]


def check_answer_key(
    tasks: Sequence[AnswerKeyTask], score: ScoreFn, n_repeats: int = 3
) -> AnswerKeyReport:
    """Run every grader probe on tasks that ship an answer key.

    `score(task, text)` grades `text` as the model's reply to `task`, the way training
    would; it returns None when the reply can't be scored offline."""
    answers = [t.answer for t in tasks if t.answer is not None]
    verdicts = {t.key: task_verdict(_probe(t, answers, score)) for t in tasks}
    answered = [t for t in tasks if t.answer is not None]
    return AnswerKeyReport(
        verdicts=verdicts,
        summary=summarize(list(verdicts.values())),
        phrasing=narrowness(
            lambda text, task: _as_float(score(task, text)),
            answered,
            answer_of=lambda task: task.answer or "",
        ),
        consistency=consistency(
            lambda task: _as_float(score(task, task.answer or "")), answered, n_repeats
        ),
    )


def _probe(task: AnswerKeyTask, answers: list[str], score: ScoreFn) -> ProbeScores:
    if task.answer is None:
        return ProbeScores(reference=None, noop=None)
    forms = [score(task, text) for text in reference_forms(task.answer)]
    reference = max((s for s in forms if s is not None), default=None)
    wrong_text = plausible_wrong(task.answer, answers)
    return ProbeScores(
        reference=reference,
        noop=score(task, ""),
        wrong=None if wrong_text is None else score(task, wrong_text),
    )


def _as_float(value: float | None) -> float:
    return 0.0 if value is None else value
