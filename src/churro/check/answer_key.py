from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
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
    tasks: Sequence[AnswerKeyTask],
    score: ScoreFn,
    n_repeats: int = 3,
    answer_tags: Iterable[str] = ("answer",),
) -> AnswerKeyReport:
    """Run every grader probe on tasks that ship an answer key.

    `score(task, text)` grades `text` as the model's reply to `task`, the way training
    would; it returns None when the reply can't be scored offline. `answer_tags` are the
    XML tags the environment's parser reads the answer from, if any."""
    tags = tuple(answer_tags)
    answers = [t.answer for t in tasks if t.answer is not None]
    probed = {t.key: _probe(t, answers, score, tags) for t in tasks}
    verdicts = {key: task_verdict(probe) for key, (probe, _) in probed.items()}
    best = {key: form for key, (_, form) in probed.items() if form is not None}
    answered = [t for t in tasks if t.key in best]
    return AnswerKeyReport(
        verdicts=verdicts,
        summary=summarize(list(verdicts.values())),
        phrasing=narrowness(
            lambda text, task: _as_float(score(task, text)),
            answered,
            answer_of=lambda task: best[task.key],
        ),
        consistency=consistency(
            lambda task: _as_float(score(task, best[task.key])), answered, n_repeats
        ),
    )


def _probe(
    task: AnswerKeyTask, answers: list[str], score: ScoreFn, tags: tuple[str, ...]
) -> tuple[ProbeScores, str | None]:
    """Probe scores, plus the reference written in the format the grader liked best.

    On a tie the formatted form wins (e.g. \\boxed{18} over 18): it's the format the
    environment asks for, so rewordings are tested inside it."""
    if task.answer is None:
        return ProbeScores(reference=None, noop=None), None
    scored = [
        (value, text)
        for text in reference_forms(task.answer, tags)
        if (value := score(task, text)) is not None
    ]
    best = max(scored, key=lambda pair: (pair[0], pair[1] != task.answer), default=None)
    wrong_text = plausible_wrong(task.answer, answers)
    probe = ProbeScores(
        reference=None if best is None else best[0],
        noop=score(task, ""),
        wrong=None if wrong_text is None else score(task, wrong_text),
    )
    return probe, None if best is None else best[1]


def _as_float(value: float | None) -> float:
    return 0.0 if value is None else value
