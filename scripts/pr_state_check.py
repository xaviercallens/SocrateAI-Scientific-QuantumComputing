#!/usr/bin/env python3
"""Read the REAL state of a pull request before acting on it (born from LL-42 f / P9).

PR #30 was merged between two agent turns and the agent kept reasoning on a stale assumption.
This tool fetches the state with ``gh pr view`` (read-only), refuses to continue if the PR is merged
or closed, and reports whether the local branch is behind its remote.

Usage:
    python3 scripts/pr_state_check.py                          # check PR(s) for current branch
    python3 scripts/pr_state_check.py --current                # explicit current-branch mode
    python3 scripts/pr_state_check.py 31                       # exit 0 only if OPEN
    python3 scripts/pr_state_check.py 31 --allow-merged        # report only
    python3 scripts/pr_state_check.py 31 --repo owner/name

Exit codes: 0 open and local branch up to date (or new branch with no PR yet);
1 merged/closed or branch behind; 2 gh/git error.
Never writes to GitHub. Do not chain this with ``gh`` write commands in the same shell line.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys

DEFAULT_REPO = "xaviercallens/SocrateAI-Scientific-QuantumComputing"
DEFAULT_BASE = "worktree-qc-stream1-prep"
FIELDS = "number,state,mergedAt,baseRefName,headRefName,isDraft,mergeable,statusCheckRollup,comments"


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def current_branch(runner=run) -> str:
    cp = runner(["git", "rev-parse", "--abbrev-ref", "HEAD"])
    if cp.returncode != 0:
        raise RuntimeError(cp.stderr.strip() or f"git exited {cp.returncode}")
    return cp.stdout.strip()


def fetch_pr(number: int, repo: str, runner=run) -> dict:
    cp = runner(["gh", "pr", "view", str(number), "-R", repo, "--json", FIELDS])
    if cp.returncode != 0:
        raise RuntimeError(cp.stderr.strip() or f"gh exited {cp.returncode}")
    return json.loads(cp.stdout)


def fetch_prs_for_branch(branch: str, repo: str, runner=run) -> list[dict]:
    cp = runner(["gh", "pr", "list", "-R", repo, "--head", branch, "--state", "all", "--json", FIELDS])
    if cp.returncode != 0:
        raise RuntimeError(cp.stderr.strip() or f"gh exited {cp.returncode}")
    data = json.loads(cp.stdout)
    return data if isinstance(data, list) else []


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


def branch_behind_base(base_ref: str, runner=run) -> int | None:
    """Commits on origin/<base> not in local HEAD (None if unknown)."""
    fetch = runner(["git", "fetch", "-q", "origin", base_ref])
    if fetch.returncode != 0:
        return None
    cp = runner(["git", "rev-list", "--count", f"HEAD..origin/{base_ref}"])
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


def evaluate_branch_prs(
    branch: str,
    prs: list[dict],
    behind_head: int | None,
    behind_base: int | None,
    allow_merged: bool = False,
    base: str = DEFAULT_BASE,
) -> tuple[int, list[str]]:
    open_prs = [p for p in prs if p.get("state") == "OPEN"]
    if open_prs:
        rc, lines = evaluate(open_prs[0], behind_head, allow_merged)
        if behind_base and behind_base > 0:
            lines.append(f"warning: branch '{branch}' is {behind_base} commit(s) behind origin/{base}")
        return rc, lines
    closed_or_merged = [p for p in prs if p.get("state") in {"MERGED", "CLOSED"}]
    if closed_or_merged:
        pr = closed_or_merged[0]
        rc = 0 if allow_merged else 1
        lines = [
            f"PR #{pr['number']}: state={pr['state']} mergedAt={pr.get('mergedAt')} base={pr.get('baseRefName')} head={branch}",
            f"STOP: branch '{branch}' has {pr['state']} PR #{pr['number']} — create a new branch from origin/{base} instead of pushing",
        ]
        if behind_base and behind_base > 0:
            lines.append(f"warning: branch '{branch}' is {behind_base} commit(s) behind origin/{base}")
        return rc, lines
    lines = [f"branch '{branch}': no PR found yet"]
    if behind_base and behind_base > 0:
        lines.append(f"warning: branch '{branch}' is {behind_base} commit(s) behind origin/{base}")
    lines.append(f"OK: branch '{branch}' has no PR yet")
    return 0, lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("number", nargs="?", type=int)
    ap.add_argument("--current", action="store_true", help="check PR(s) matching the current git branch")
    ap.add_argument("--base", default=DEFAULT_BASE, help="base branch name for staleness warnings")
    ap.add_argument("--repo", default=DEFAULT_REPO)
    ap.add_argument("--allow-merged", action="store_true")
    args = ap.parse_args(argv)

    if args.number is not None and not args.current:
        try:
            pr = fetch_pr(args.number, args.repo)
        except (RuntimeError, json.JSONDecodeError, FileNotFoundError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        behind = branch_behind(pr.get("headRefName", ""))
        rc, lines = evaluate(pr, behind, args.allow_merged)
        print("\n".join(lines))
        return rc

    try:
        branch = current_branch()
        prs = fetch_prs_for_branch(branch, args.repo)
    except (RuntimeError, json.JSONDecodeError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    behind_head = branch_behind(branch)
    behind_base = branch_behind_base(args.base)
    rc, lines = evaluate_branch_prs(branch, prs, behind_head, behind_base, args.allow_merged, args.base)
    print("\n".join(lines))
    return rc


if __name__ == "__main__":
    sys.exit(main())
