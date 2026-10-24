from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

from churro.check.probes import answer_formats, plausible_wrong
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
    think: bool = False,
) -> AnswerKeyReport:
    """Run every grader probe on tasks that ship an answer key.

    `score(task, text)` grades `text` as the model's reply to `task`, the way training
    would; it returns None when the reply can't be scored offline. `answer_tags` are the
    XML tags the environment's parser reads the answer from, if any; `think` means the
    parser only reads what follows a <think>...</think> block."""
    tags = tuple(answer_tags)
    answers = [t.answer for t in tasks if t.answer is not None]
    probed = {t.key: _probe(t, answers, score, tags, think) for t in tasks}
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
    task: AnswerKeyTask, answers: list[str], score: ScoreFn, tags: tuple[str, ...], think: bool
) -> tuple[ProbeScores, str | None]:
    """Probe scores, plus the reference written in the format the grader liked best.

    The wrong answer is written in that same format, so it only has to beat the grader's
    judgement of content, not its format check. On a tie a formatted form wins over the
    bare answer (e.g. \\boxed{18} over 18): it's the format the environment asks for, so
    rewordings are tested inside it."""
    if task.answer is None:
        return ProbeScores(reference=None, noop=None), None
    scored = [
        (value, position, form)
        for position, form in enumerate(answer_formats(tags, think))
        if (value := score(task, form(task.answer))) is not None
    ]
    # max() keeps the first of equal keys, so ties go to the earliest formatted form.
    best = max(scored, key=lambda item: (item[0], item[1] > 0), default=None)
    wrong_text = plausible_wrong(task.answer, answers)
    wrong_form = best[2] if best is not None else answer_formats(tags, think)[0]
    probe = ProbeScores(
        reference=None if best is None else best[0],
        noop=score(task, ""),
        wrong=None if wrong_text is None else score(task, wrong_form(wrong_text)),
    )
    return probe, None if best is None else best[2](task.answer)


def _as_float(value: float | None) -> float:
    return 0.0 if value is None else value
