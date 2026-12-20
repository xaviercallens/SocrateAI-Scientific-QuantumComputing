#!/usr/bin/env bash
# Run every audit gate born from LL-41 / LL-42 before committing or opening a PR.
# Usage: bash scripts/run_audit_gates.sh [--strict-prereg NEW_PREREG.json ...]
# Exit code 1 if any gate fails. Pure stdlib; < 30 s.
set -u
cd "$(dirname "$0")/.." || exit 2
rc=0
run() { echo "== $*"; "$@" || rc=1; }

run python3 scripts/repo_hygiene_check.py
run python3 scripts/external_scope_lint.py
run python3 scripts/lint_forbidden_wording.py
run python3 scripts/pdf_page_count.py external_brief/technical_one_pager_en.pdf --expect 1
run python3 scripts/pdf_page_count.py external_brief/fiche_technique_1page_fr.pdf --expect 1
run python3 scripts/pdf_page_count.py external_brief/qec_slides_en.pdf --expect 7
run python3 external_brief/reproduce_2_results.py
run python3 -m unittest external_brief.test_external_brief
run python3 scripts/test_audit_gates.py

# New pre-registrations must pass strictly (legacy files are reported only).
if [ "${1:-}" = "--strict-prereg" ]; then
  shift
  for f in "$@"; do run python3 scripts/prereg_lint.py "$f" --strict; done
fi

if [ "$rc" -eq 0 ]; then echo "ALL GATES PASSED"; else echo "SOME GATES FAILED"; fi
exit "$rc"
