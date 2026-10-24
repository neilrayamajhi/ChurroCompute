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
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

from scan_hub import _candidates, _kill_tree  # noqa: E402

from churro.check.breakdown import breakdown, breakdown_markdown  # noqa: E402
from churro.check.recheck import (  # noqa: E402
    classify_failure,
    failure_result,
    fallback_verifiers,
    final_error,
    is_current,
    merge_candidates,
    relabel_windows_only,
    result_path,
    shared_setup_error,
)
from churro.check.scoreboard import (  # noqa: E402
    result_from_json,
    result_to_json,
    scoreboard_markdown,
)
from churro.pod_ladder import PRIME_HUB_INDEX  # noqa: E402

LEGACY_PINS = (
    "verifiers==0.3.1",
    # Pinned to verifiers 0.3.1's own lock file, so every environment is checked
    # against the same stack.
    "prime-sandboxes==0.2.39",
    "prime-tunnel==0.1.10",
    "renderers==0.1.10",
)
EARLY_STOP_AFTER = 3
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
    parser.add_argument("--timeout", type=int, default=900, help="seconds per environment")
    parser.add_argument("--workers", type=int, default=3, help="environments checked at once")
    parser.add_argument("--python", default="3.12")
    parser.add_argument("--results", type=Path, default=REPO / "results")
    parser.add_argument("--no-listing", action="store_true", help="skip fetching the Hub listing")
    parser.add_argument("--redo", action="store_true", help="recheck environments already done")
    parser.add_argument(
        "--keep-going", action="store_true",
        help=f"don't stop when the first {EARLY_STOP_AFTER} environments crash the same way",
    )
    args = parser.parse_args()

    (args.results / "logs").mkdir(parents=True, exist_ok=True)
    todo = merge_candidates(MUST_CHECK, _previous_scan(), [] if args.no_listing else _listing(), args.limit)
    pending = [s for s in todo if args.redo or not _checked(result_path(args.results, s))]
    print(f"{len(todo)} environments in scope, {len(pending)} to check, {args.workers} at a time", flush=True)

    first_errors: list[str | None] = []
    stopped_for = None
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(_check, slug, args): slug for slug in pending}
        for done, future in enumerate(as_completed(futures), 1):
            slug = futures[future]
            outcome = future.result()
            print(f"[{done}/{len(pending)}] {slug:50} {outcome.status:19} {outcome.seconds:4.0f}s", flush=True)
            if args.keep_going or len(first_errors) >= EARLY_STOP_AFTER:
                continue
            first_errors.append(outcome.setup_error)
            if len(first_errors) == EARLY_STOP_AFTER and (stopped_for := shared_setup_error(first_errors)):
                print(
                    f"\nStopping early: the first {EARLY_STOP_AFTER} environments all crashed with\n"
                    f"  {stopped_for}\nThat points at the checking setup, not the environments. "
                    "Waiting for the ones already running, then stopping.\n"
                    "Tell Claude; the details are in results/logs.",
                    flush=True,
                )
                pool.shutdown(wait=True, cancel_futures=True)
                break

    payloads = [
        json.loads(path.read_text(encoding="utf-8"))
        for slug in todo
        if (path := result_path(args.results, slug)).exists()
    ]
    results = [result_from_json(payload) for payload in payloads]
    board = args.results / "SCOREBOARD.md"
    board.write_text(scoreboard_markdown(results, dt.date.today().isoformat()), encoding="utf-8")
    (args.results / "BREAKDOWN.md").write_text(breakdown_markdown(breakdown(payloads)), encoding="utf-8")
    print("\nstatus counts:", dict(Counter(r.summary.status for r in results)))
    print(f"scoreboard: {board}")
    return 1 if stopped_for else 0


@dataclass(frozen=True)
class Outcome:
    status: str
    seconds: float
    setup_error: str | None  # the crash line, when the environment failed to load


@dataclass(frozen=True)
class _Attempt:
    log: str
    stderr: str
    timed_out: bool


def _check(slug: str, args: argparse.Namespace) -> Outcome:
    started = time.time()
    out_path = result_path(args.results, slug)
    # The check writes here first, so an earlier result is only replaced by a finished one.
    fresh = out_path.with_name(f"{out_path.stem}.partial.json")
    fresh.unlink(missing_ok=True)

    attempts = [_attempt(slug, args, LEGACY_PINS, fresh)]
    older = None if attempts[-1].timed_out else fallback_verifiers(attempts[-1].stderr)
    if not fresh.exists() and older is not None:
        attempts.append(_attempt(slug, args, (f"verifiers=={older}", *LEGACY_PINS[1:]), fresh))
    log_path = args.results / "logs" / f"{out_path.stem}.log"
    log_path.write_text("\n\n".join(attempt.log for attempt in attempts), encoding="utf-8")

    last = attempts[-1]
    if fresh.exists():
        payload = relabel_windows_only(json.loads(fresh.read_text(encoding="utf-8")), last.stderr)
        out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        fresh.unlink(missing_ok=True)
        return Outcome(payload.get("failure") or payload["summary"]["status"], time.time() - started, None)
    failure = "timeout" if last.timed_out else classify_failure(last.stderr)
    if not _has_verdicts(out_path):  # never overwrite an earlier real result with a failure note
        note = {**result_to_json(failure_result(slug, failure)), "failure": failure}
        out_path.write_text(json.dumps(note, indent=2), encoding="utf-8")
    setup_error = final_error(last.stderr) if failure == "load_failed" else None
    return Outcome(failure, time.time() - started, setup_error)


def _attempt(slug: str, args: argparse.Namespace, pins: tuple[str, ...], json_path: Path) -> _Attempt:
    """Install the environment into a brand-new virtual environment, check it, delete it.

    Not `uv run --with`: that layers the packages on top of whatever environment it finds
    in the current folder, and the repo's own .venv (verifiers 0.3.0 with an old
    connect-python) leaked into every check that way.
    """
    workdir = Path(tempfile.mkdtemp(prefix="churro-check-"))
    venv = workdir / "venv"
    python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    steps = [
        ["uv", "venv", str(venv), "--python", args.python, "--quiet"],
        [
            "uv", "pip", "install", "--python", str(python),
            "-e", ".",  # the repo; run from inside it because its path may contain commas
            *pins, slug.rsplit("/", 1)[-1],
            "--extra-index-url", PRIME_HUB_INDEX.format(slug=slug),
        ],
        [
            str(python), str(REPO / "tools" / "recheck_env.py"), slug,
            "--rows", str(args.rows), "--json", str(json_path),
        ],
    ]
    deadline = time.monotonic() + args.timeout
    logs: list[str] = []
    try:
        for command in steps:
            stdout, stderr, returncode, timed_out = _run(command, deadline - time.monotonic())
            logs.append(f"$ {' '.join(command)}\n\n--- stdout ---\n{stdout}\n--- stderr ---\n{stderr}")
            if timed_out or returncode != 0:
                break
        return _Attempt("\n\n".join(logs), stderr, timed_out)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def _run(command: list[str], timeout: float) -> tuple[str, str, int, bool]:
    if timeout <= 0:
        return "", "", 1, True
    proc = subprocess.Popen(
        command, cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", errors="replace", env=_env(),
    )
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
        return stdout, stderr, proc.returncode, False
    except subprocess.TimeoutExpired:
        _kill_tree(proc.pid)
        stdout, stderr = proc.communicate()
        return stdout, stderr, 1, True


def _checked(path: Path) -> bool:
    """Done already: a finished check by this version of the checker. Failed attempts
    and results from an older checker are redone."""
    return path.exists() and is_current(json.loads(path.read_text(encoding="utf-8")))


def _has_verdicts(path: Path) -> bool:
    return path.exists() and "verdicts" in json.loads(path.read_text(encoding="utf-8"))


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


# Settings that would point the check at some other Python environment (this script's
# own, an activated conda one) instead of the fresh one it builds.
_ENVIRONMENT_POINTERS = (
    "VIRTUAL_ENV", "CONDA_PREFIX", "CONDA_DEFAULT_ENV", "CONDA_SHLVL",
    "PYTHONPATH", "PYTHONHOME", "UV_PROJECT_ENVIRONMENT",
)


def _env() -> dict[str, str]:
    inherited = {k: v for k, v in os.environ.items() if k.upper() not in _ENVIRONMENT_POINTERS}
    return {**inherited, "PYTHONUTF8": "1", "PRIME_DISABLE_VERSION_CHECK": "1"}


if __name__ == "__main__":
    sys.exit(main())
