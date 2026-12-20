#!/usr/bin/env bash
# Run every audit gate born from LL-41 / LL-42 before committing or opening a PR.
# Usage: bash scripts/run_audit_gates.sh [--check-pr] [--strict-prereg NEW_PREREG.json ...]
# Exit code 1 if any gate fails. Pure stdlib; < 30 s.
set -u
cd "$(dirname "$0")/.." || exit 2
rc=0
run() { echo "== $*"; "$@" || rc=1; }

check_pr=0
if [ "${1:-}" = "--check-pr" ]; then
  check_pr=1
  shift
fi

run python3 scripts/repo_hygiene_check.py
run python3 scripts/external_scope_lint.py --warn-causal
run python3 scripts/lint_forbidden_wording.py
run python3 scripts/pdf_page_count.py external_brief/technical_one_pager_en.pdf --expect 1
run python3 scripts/pdf_page_count.py external_brief/fiche_technique_1page_fr.pdf --expect 1
run python3 scripts/pdf_page_count.py external_brief/qec_slides_en.pdf --expect 7
run python3 external_brief/reproduce_2_results.py
run python3 -m unittest external_brief.test_external_brief
run python3 scripts/test_audit_gates.py
run python3 scripts/test_audit_gates_v2.py
run python3 scripts/lean_axioms_gate.py --static lean
run env LEAN_PROJECT_ROOT=lean python3 solvers/astrolabe_qec/tools/statement_lock.py --check lean/CatCircuits/*.lean
run python3 scripts/receipt_hygiene_check.py --zenodo-consistency
if [ "$check_pr" -eq 1 ]; then
  run python3 scripts/pr_state_check.py --current
fi

# New pre-registrations must pass strictly (legacy files are reported only).
# Auto-detected: prereg/*.json added (committed or not) relative to the merge-base with the default branch,
# minus scripts/prereg_strict_exempt.txt. Explicit files can still be given with --strict-prereg.
run python3 scripts/prereg_lint.py
BASE_BRANCH="${BASE_BRANCH:-origin/worktree-qc-stream1-prep}"
auto_files=""
if base=$(git merge-base HEAD "$BASE_BRANCH" 2>/dev/null); then
  auto_files=$( { git diff --name-only --diff-filter=A "$base" -- 'prereg/*.json'; git ls-files --others --exclude-standard -- 'prereg/*.json'; } | sort -u )
else
  echo "note: no merge-base with $BASE_BRANCH, automatic strict prereg detection skipped"
fi
for f in $auto_files; do
  name=$(basename "$f")
  if grep -q "^${name}[[:space:]#]" scripts/prereg_strict_exempt.txt 2>/dev/null; then
    echo "-- exempt from strict prereg gate: $name"
  else
    run python3 scripts/prereg_lint.py "$f" --strict
  fi
done
if [ "${1:-}" = "--strict-prereg" ]; then
  shift
  for f in "$@"; do run python3 scripts/prereg_lint.py "$f" --strict; done
fi

if [ "$rc" -eq 0 ]; then echo "ALL GATES PASSED"; else echo "SOME GATES FAILED"; fi
exit "$rc"
