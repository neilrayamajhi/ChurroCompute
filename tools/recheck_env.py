"""Check one classic (pre-1.0 verifiers) Hub environment's grader and save the result.

Run by tools/recheck.py inside a throwaway uv environment with verifiers 0.3.1:
    python tools/recheck_env.py liuliu/regex-craft --json results/liuliu__regex-craft.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict
from importlib import metadata
from pathlib import Path

from churro.check.recheck import CHECKER_VERSION
from churro.check.report import format_env_report
from churro.check.scoreboard import result_to_json
from churro.check.verifiers_legacy import check_legacy_env

# Packages whose versions explain most install clashes in the classic verifiers stack.
WATCHED = ("verifiers", "prime-sandboxes", "prime-tunnel", "renderers", "connectrpc", "connect-python")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("env_slug", help="owner/name on Prime's Environments Hub")
    parser.add_argument("--rows", type=int, default=5, help="tasks to check")
    parser.add_argument("--repeats", type=int, default=3, help="re-scores per answer")
    parser.add_argument("--json", type=Path, required=True, help="where to save the result")
    args = parser.parse_args()

    try:
        import verifiers as vf

        env = vf.load_environment(args.env_slug.rsplit("/", 1)[-1])
    except Exception:
        # Goes into the log before the traceback, so a clash can be traced to the
        # package that pulled the wrong version in.
        print(_install_report(), file=sys.stderr, flush=True)
        raise
    check = check_legacy_env(env, args.env_slug, rows=args.rows, n_repeats=args.repeats)
    print(format_env_report(check.result, check.verdicts))
    payload = {
        **result_to_json(check.result),
        "verdicts": {task: asdict(verdict) for task, verdict in check.verdicts.items()},
        "dict_only_grader": check.dict_only_grader,
        "grader_errors": check.grader_errors,
        "verifiers_version": vf.__version__,
        "checker": CHECKER_VERSION,
    }
    args.json.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _install_report() -> str:
    lines = [f"--- python: {sys.executable} ---", "--- installed versions ---"]
    for name in WATCHED:
        try:
            lines.append(f"{name}=={metadata.version(name)}")
        except metadata.PackageNotFoundError:
            lines.append(f"{name}: not installed")
    lines.append("--- what requires them ---")
    for dist in metadata.distributions():
        for requirement in dist.requires or []:
            needed = re.match(r"[A-Za-z0-9._-]+", requirement)
            if needed and _normal(needed.group()) in WATCHED and "extra ==" not in requirement:
                lines.append(f"{dist.metadata['Name']}=={dist.version} requires {requirement}")
    return "\n".join(lines)


def _normal(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


if __name__ == "__main__":
    main()
