#!/usr/bin/env python3
"""Read the REAL state of a pull request before acting on it (born from LL-42 f / P9).

PR #30 was merged between two agent turns and the agent kept reasoning on a stale assumption.
This tool fetches the state with ``gh pr view`` (read-only), refuses to continue if the PR is merged
or closed, and reports whether the local branch is behind its remote.

Usage:
    python3 scripts/pr_state_check.py 31                       # exit 0 only if OPEN
    python3 scripts/pr_state_check.py 31 --allow-merged        # report only
    python3 scripts/pr_state_check.py 31 --repo owner/name

Exit codes: 0 open and local branch up to date; 1 merged/closed or branch behind; 2 gh error.
Never writes to GitHub. Do not chain this with ``gh`` write commands in the same shell line.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys

DEFAULT_REPO = "xaviercallens/SocrateAI-Scientific-QuantumComputing"
FIELDS = "number,state,mergedAt,baseRefName,headRefName,isDraft,mergeable,statusCheckRollup,comments"


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def fetch_pr(number: int, repo: str, runner=run) -> dict:
    cp = runner(["gh", "pr", "view", str(number), "-R", repo, "--json", FIELDS])
    if cp.returncode != 0:
        raise RuntimeError(cp.stderr.strip() or f"gh exited {cp.returncode}")
    return json.loads(cp.stdout)


def branch_behind(head_ref: str, runner=run) -> int | None:
    """Commits on origin/<head> not in local HEAD (None if unknown). Runs `git fetch` first."""
    fetch = runner(["git", "fetch", "-q", "origin", head_ref])
    if fetch.returncode != 0:
        return None
    cp = runner(["git", "rev-list", "--count", f"HEAD..origin/{head_ref}"])
    if cp.returncode != 0:
        return None
    try:
        return int(cp.stdout.strip())
    except ValueError:
        return None


def evaluate(pr: dict, behind: int | None, allow_merged: bool = False) -> tuple[int, list[str]]:
    lines = [
        f"PR #{pr['number']}: state={pr['state']} draft={pr.get('isDraft')} base={pr.get('baseRefName')} "
        f"head={pr.get('headRefName')} mergeable={pr.get('mergeable')} comments={len(pr.get('comments') or [])}"
    ]
    rc = 0
    if pr["state"] != "OPEN":
        lines.append(f"STOP: PR is {pr['state']} (mergedAt={pr.get('mergedAt')}); re-read the base branch before acting")
        rc = 0 if allow_merged else 1
    if behind:
        lines.append(f"STOP: local branch is {behind} commit(s) behind origin/{pr.get('headRefName')}: pull/rebase first")
        rc = 1
    elif behind is None:
        lines.append("note: could not compare local branch with remote")
    rollup = pr.get("statusCheckRollup") or []
    failed = [c.get("name") or c.get("context") for c in rollup if (c.get("conclusion") or c.get("state")) in {"FAILURE", "ERROR"}]
    if failed:
        lines.append(f"warning: failing checks: {', '.join(map(str, failed))}")
    if rc == 0:
        lines.append("OK: PR state read, safe to continue")
    return rc, lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("number", type=int)
    ap.add_argument("--repo", default=DEFAULT_REPO)
    ap.add_argument("--allow-merged", action="store_true")
    args = ap.parse_args(argv)
    try:
        pr = fetch_pr(args.number, args.repo)
    except (RuntimeError, json.JSONDecodeError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    behind = branch_behind(pr.get("headRefName", ""))
    rc, lines = evaluate(pr, behind, args.allow_merged)
    print("\n".join(lines))
    return rc


if __name__ == "__main__":
    sys.exit(main())
