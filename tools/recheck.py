"""Recheck the graders of classic Prime Hub environments, then build the scoreboard.

Each environment is installed into its own throwaway uv environment with verifiers
0.3.1 (the last release that runs classic environments) and checked by
tools/recheck_env.py. Results land in results/, one JSON file per environment, plus
results/SCOREBOARD.md and a log per environment in results/logs/.

    uv run --no-project --python 3.12 --with-editable . python tools/recheck.py
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

from scan_hub import _candidates, _kill_tree  # noqa: E402

from churro.check.recheck import (  # noqa: E402
    classify_failure,
    failure_result,
    merge_candidates,
    result_path,
)
from churro.check.scoreboard import (  # noqa: E402
    result_from_json,
    result_to_json,
    scoreboard_markdown,
)
from churro.pod_ladder import PRIME_HUB_INDEX  # noqa: E402

LEGACY_PINS = (
    "verifiers==0.3.1",
    # Pinned to verifiers 0.3.1's own lock file. Newer prime-sandboxes refuses to import
    # next to the connect-python that the rest of that stack still pulls in.
    "prime-sandboxes==0.2.39",
    "prime-tunnel==0.1.10",
    "renderers==0.1.10",
)
MUST_CHECK = (
    "liuliu/regex-craft",
    "sgzsh269/fingpt-sentiment",
    "kyleavery/capa",
    "joeljose/iso8601-recurrence",
    "halfounce/exact-determinant",
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--limit", type=int, default=60, help="environments to check")
    parser.add_argument("--rows", type=int, default=5, help="tasks per environment")
    parser.add_argument("--timeout", type=int, default=420, help="seconds per environment")
    parser.add_argument("--workers", type=int, default=3, help="environments checked at once")
    parser.add_argument("--python", default="3.12")
    parser.add_argument("--results", type=Path, default=REPO / "results")
    parser.add_argument("--no-listing", action="store_true", help="skip fetching the Hub listing")
    parser.add_argument("--redo", action="store_true", help="recheck environments already done")
    args = parser.parse_args()

    (args.results / "logs").mkdir(parents=True, exist_ok=True)
    todo = merge_candidates(MUST_CHECK, _previous_scan(), [] if args.no_listing else _listing(), args.limit)
    pending = [s for s in todo if args.redo or not _checked(result_path(args.results, s))]
    print(f"{len(todo)} environments in scope, {len(pending)} to check, {args.workers} at a time", flush=True)

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(_check, slug, args): slug for slug in pending}
        for done, future in enumerate(as_completed(futures), 1):
            slug = futures[future]
            status, seconds = future.result()
            print(f"[{done}/{len(pending)}] {slug:50} {status:14} {seconds:4.0f}s", flush=True)

    results = [
        result_from_json(json.loads(path.read_text(encoding="utf-8")))
        for slug in todo
        if (path := result_path(args.results, slug)).exists()
    ]
    board = args.results / "SCOREBOARD.md"
    board.write_text(scoreboard_markdown(results, dt.date.today().isoformat()), encoding="utf-8")
    print("\nstatus counts:", dict(Counter(r.summary.status for r in results)))
    print(f"scoreboard: {board}")
    return 0


def _check(slug: str, args: argparse.Namespace) -> tuple[str, float]:
    started = time.time()
    out_path = result_path(args.results, slug)
    log_path = args.results / "logs" / f"{out_path.stem}.log"
    command = [
        "uv", "run", "--no-project", "--python", args.python,
        # uv splits --with values on commas, and the repo path may contain some
        # ("My Code, Projects, etc"), so point at it as "." from inside the repo.
        "--with-editable", ".",
        *(arg for pin in LEGACY_PINS for arg in ("--with", pin)),
        "--with", slug.rsplit("/", 1)[-1],
        "--extra-index-url", PRIME_HUB_INDEX.format(slug=slug),
        "python", str(REPO / "tools" / "recheck_env.py"), slug,
        "--rows", str(args.rows), "--json", str(out_path),
    ]
    proc = subprocess.Popen(
        command, cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", errors="replace", env=_env(),
    )
    try:
        stdout, stderr = proc.communicate(timeout=args.timeout)
        failure = None if out_path.exists() else classify_failure(stderr)
    except subprocess.TimeoutExpired:
        _kill_tree(proc.pid)
        stdout, stderr = proc.communicate()
        failure = "timeout"
    log_path.write_text(f"$ {' '.join(command)}\n\n--- stdout ---\n{stdout}\n--- stderr ---\n{stderr}", encoding="utf-8")
    if failure is not None:
        out_path.write_text(json.dumps(result_to_json(failure_result(slug, failure)), indent=2), encoding="utf-8")
        return failure, time.time() - started
    status = json.loads(out_path.read_text(encoding="utf-8"))["summary"]["status"]
    return status, time.time() - started


def _checked(path: Path) -> bool:
    """A finished check saves its verdicts; a failed attempt doesn't, so it's retried."""
    if not path.exists():
        return False
    return "verdicts" in json.loads(path.read_text(encoding="utf-8"))


def _previous_scan() -> list[str]:
    path = REPO / "outputs" / "hub_scan.jsonl"
    if not path.is_file():
        return []
    return [json.loads(line)["environment"] for line in path.open(encoding="utf-8") if line.strip()]


def _listing() -> list[str]:
    try:
        return [str(env["environment"]) for env in _candidates()]
    except Exception as error:  # the listing is a bonus; the known environments still run
        print(f"could not fetch the Hub listing ({error}); using known environments only", flush=True)
        return []


def _env() -> dict[str, str]:
    return {**os.environ, "PYTHONUTF8": "1", "PRIME_DISABLE_VERSION_CHECK": "1"}


if __name__ == "__main__":
    sys.exit(main())
