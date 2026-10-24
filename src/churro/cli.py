"""`churro`: check whether RL environments grade answers correctly.

    churro check-harbor <oracle-job-dir> <nop-job-dir> --name <env>   # Harbor coding/terminal tasks
    churro check-taskset <taskset-id>                                # verifiers v1 answer-key tasks
    churro scoreboard <result.json>...                               # public Markdown table
    churro breakdown <result.json>...                                # audit counts: bugs vs mismatches
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from collections.abc import Mapping, Sequence
from pathlib import Path

from churro.check.breakdown import breakdown, breakdown_markdown
from churro.check.harbor_results import harbor_verdicts
from churro.check.report import format_env_report
from churro.check.scoreboard import (
    EnvResult,
    env_result_from_verdicts,
    result_from_json,
    result_to_json,
    scoreboard_markdown,
)
from churro.check.verdicts import Verdict

FAILING = {"broken", "partly_broken"}


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    return args.run(args)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="churro", description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(required=True)

    harbor = commands.add_parser(
        "check-harbor",
        help="judge Harbor tasks from an `--agent oracle` job and an `--agent nop` job",
    )
    harbor.add_argument("oracle_job", type=Path, help="job folder from `harbor run --agent oracle`")
    harbor.add_argument("nop_job", type=Path, help="job folder from `harbor run --agent nop`")
    harbor.add_argument("--name", required=True, help="name to show on the scoreboard")
    harbor.add_argument("--json", type=Path, help="save the result for `churro scoreboard`")
    harbor.set_defaults(run=_check_harbor)

    taskset = commands.add_parser(
        "check-taskset", help="probe an installed verifiers v1 taskset's grader"
    )
    taskset.add_argument("taskset_id")
    taskset.add_argument("--limit", type=int, default=5, help="how many tasks to check")
    taskset.add_argument("--repeats", type=int, default=3, help="re-scores per answer")
    taskset.add_argument("--json", type=Path, help="save the result for `churro scoreboard`")
    taskset.set_defaults(run=_check_taskset)

    board = commands.add_parser("scoreboard", help="combine saved results into one table")
    board.add_argument("results", type=Path, nargs="+")
    board.add_argument("--date", default=dt.date.today().isoformat())
    board.add_argument("--out", type=Path, help="write Markdown here instead of printing it")
    board.set_defaults(run=_scoreboard)

    counts = commands.add_parser(
        "breakdown", help="count broken graders apart from version mismatches and unchecked ones"
    )
    counts.add_argument("results", type=Path, nargs="+")
    counts.add_argument("--out", type=Path, help="write Markdown here instead of printing it")
    counts.set_defaults(run=_breakdown)
    return parser


def _check_harbor(args: argparse.Namespace) -> int:
    verdicts = harbor_verdicts(args.oracle_job, args.nop_job)
    return _finish(env_result_from_verdicts(args.name, "harbor", verdicts), verdicts, args.json)


def _check_taskset(args: argparse.Namespace) -> int:
    from churro.check.verifiers_v1 import check_v1_taskset

    report = check_v1_taskset(args.taskset_id, limit=args.limit, n_repeats=args.repeats)
    result = env_result_from_verdicts(
        args.taskset_id,
        "answer-key",
        report.verdicts,
        phrasing_rejection_rate=report.phrasing.rejection_rate,
        deterministic=report.consistency.deterministic,
    )
    return _finish(result, report.verdicts, args.json)


def _scoreboard(args: argparse.Namespace) -> int:
    results = [result_from_json(json.loads(path.read_text())) for path in args.results]
    markdown = scoreboard_markdown(results, checked_on=args.date)
    if args.out:
        args.out.write_text(markdown)
    else:
        print(markdown)
    return 0


def _breakdown(args: argparse.Namespace) -> int:
    # A run in progress leaves .partial.json files; they aren't results yet.
    paths = [path for path in args.results if not path.name.endswith(".partial.json")]
    markdown = breakdown_markdown(breakdown([json.loads(path.read_text()) for path in paths]))
    if args.out:
        args.out.write_text(markdown)
    else:
        print(markdown)
    return 0


def _finish(result: EnvResult, verdicts: Mapping[str, Verdict], json_path: Path | None) -> int:
    print(format_env_report(result, verdicts))
    if json_path:
        json_path.write_text(json.dumps(result_to_json(result), indent=2))
    return 1 if result.summary.status in FAILING else 0


if __name__ == "__main__":
    raise SystemExit(main())
