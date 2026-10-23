from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass

from churro.check.verdicts import EnvSummary, Severity, Verdict, summarize

_STATUS_ORDER = {"broken": 0, "partly_broken": 1, "ok": 2, "unchecked": 3}
STATUS_WORDS = {
    "broken": "broken",
    "partly_broken": "partly broken",
    "ok": "ok",
    "unchecked": "can't check",
}


@dataclass(frozen=True, slots=True)
class EnvResult:
    env_id: str
    source: str
    summary: EnvSummary
    main_problem: str | None
    phrasing_rejection_rate: float | None
    deterministic: bool | None


def env_result_from_verdicts(
    env_id: str,
    source: str,
    verdicts: Mapping[str, Verdict],
    phrasing_rejection_rate: float | None = None,
    deterministic: bool | None = None,
) -> EnvResult:
    summary = summarize(list(verdicts.values()))
    return EnvResult(
        env_id=env_id,
        source=source,
        summary=summary,
        main_problem=_main_problem(list(verdicts.values()), summary),
        phrasing_rejection_rate=phrasing_rejection_rate,
        deterministic=deterministic,
    )


def result_to_json(result: EnvResult) -> dict[str, object]:
    return asdict(result)


def result_from_json(data: Mapping[str, object]) -> EnvResult:
    fields = dict(data)
    fields["summary"] = EnvSummary(**fields["summary"])  # type: ignore[arg-type]
    return EnvResult(**fields)  # type: ignore[arg-type]


def scoreboard_markdown(results: Sequence[EnvResult], checked_on: str) -> str:
    """One public table of every checked environment, broken ones first."""
    ordered = sorted(results, key=lambda r: (_STATUS_ORDER[r.summary.status], r.env_id))
    counts = Counter(r.summary.status for r in results)
    lines = [
        "# Churro scoreboard",
        "",
        f"Checked {checked_on}. {len(results)} environment{'' if len(results) == 1 else 's'}: "
        f"{counts['broken']} broken, {counts['partly_broken']} partly broken, "
        f"{counts['ok']} ok, {counts['unchecked']} can't check.",
        "",
        "| Environment | Status | Tasks checked | Broken | Notes |",
        "| --- | --- | --- | --- | --- |",
    ]
    lines += [
        f"| {r.env_id} | {STATUS_WORDS[r.summary.status]} | {r.summary.n_checked} "
        f"| {r.summary.n_broken} | {_notes(r)} |"
        for r in ordered
    ]
    return "\n".join([*lines, ""])


def _main_problem(verdicts: list[Verdict], summary: EnvSummary) -> str | None:
    severities: tuple[Severity, ...] = ("broken", "warn")
    if summary.status == "unchecked":
        severities = ("unchecked",)
    for severity in severities:
        hits = [v for v in verdicts if v.severity == severity]
        if hits:
            code, _ = Counter(v.code for v in hits).most_common(1)[0]
            return next(v.reason for v in hits if v.code == code)
    return None


def _notes(result: EnvResult) -> str:
    notes = [result.main_problem] if result.main_problem else []
    if result.phrasing_rejection_rate:
        notes.append(f"rejects {result.phrasing_rejection_rate:.0%} of reworded correct answers")
    if result.deterministic is False:
        notes.append("scores change between runs")
    return "; ".join(notes)
