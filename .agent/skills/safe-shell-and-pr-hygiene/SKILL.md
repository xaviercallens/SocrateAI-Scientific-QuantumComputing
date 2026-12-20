---
name: safe-shell-and-pr-hygiene
description: Use whenever an agent writes files via the shell, appends to LL.md or docs, commits, pushes, or opens/edits GitHub PRs with gh in the SocrateAI quantum-computing repo. Prevents heredoc/backtick quoting accidents, stray files, garbled PR bodies, chained git+gh commands and stale PR state assumptions.
---

# Safe shell and PR hygiene

Born from LL-42 (a double-quoted `bash -c` with a heredoc executed backticks, polluted `LL.md`, created a file named `0,5`; earlier a `gh pr create --body "..."` with backticks garbled a PR body).

## Writing files
- **Prefer the file-write tool** (`Append=true` to extend `LL.md`/docs). Never build file content inside `bash -c "..."`.
- If a heredoc is unavoidable: `cat >> file <<'EOF'` with the delimiter in **single quotes**, directly as the command (not inside another quoted string). For multi-line Python use `python3 - <<'EOF'`.
- Do not paste prose containing backticks, `$(...)`, `>` or `<` into double-quoted shell strings.
- After any shell write: `git status --short` and `git diff --stat`; look for unexpected untracked files (names like `0,5`, `1`, `-`). Remove them with `python3 -c "from pathlib import Path; Path('x').unlink()"` (never `rm -rf`). Run `python3 scripts/repo_hygiene_check.py`.
- If a tracked file was corrupted: `git checkout -- <file>` (only when you are sure nothing else was uncommitted in it), then redo the edit with the file tool.

## Git / gh
- Never chain `git` and `gh` in one command line; one command per call.
- Read remote state before acting: `git fetch origin`, then `gh pr view <n> -R <owner/repo> --json state,mergedAt,comments,labels`. A PR can be merged between turns.
  Run `python3 scripts/pr_state_check.py --current` (or `<n>`) FIRST — or `bash scripts/run_audit_gates.sh --check-pr` (read-only; exit 1 if the PR is MERGED/CLOSED or the local branch is behind). LL-43 / PR #32: this was ignored twice and follow-up commits were pushed to already-merged branches. If the PR is merged, branch from the updated base (`git fetch`, `git switch -c <new> origin/<base>`) and cherry-pick; never push to the merged branch.
- PR bodies: `gh pr create ... --body "short"` then `gh pr edit <n> --body-file - <<'EOF' ... EOF`. Always a single-quoted delimiter.
- Push tags explicitly (`git push origin prereg/<ID>`); commit messages end with `proposed tier X (awaiting review)` for experimental results.
- No outreach to third parties (PRs/issues/comments on `Alice-Bob-SW/*`, e-mails, Zenodo/arXiv/HF) without the human gate `H-EXT`/`H-PUB`.

## Before every PR
`bash scripts/run_audit_gates.sh --check-pr` must be green; paste honest limits (self-audit only, no independent verifier yet) in the PR body.
