#!/usr/bin/env python3
"""QC-W20/W25: forbidden-wording lint (AGENTS.md section 2).

Exit 1 on hits in docs/, paper/usecases/*.tex, or prereg/*.json (hard);
Lean headers are reported only (statements frozen).
"""

from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAT = re.compile(
    r"garant|guarante|zero axioms?|z[ée]ro axiome|fully verified|"
    r"enti[èe]rement v[ée]rifi[ée]|prouve l.avantage quantique|"
    r"proves quantum advantage|0 axiome",
    re.IGNORECASE,
)
ALLOW = {
    ("docs/QC_STREAM1_WORKFLOW.md", 15),  # quoted rule text
    ("prereg/QC-BRIDGE-1.json", 40),  # stop criterion prohibiting guarantees
    ("prereg/QC-W14-MONOGRAPHS-V2.json", 24),  # NC-W14-01 lexical negative control quote
}


def scan(glob: str, base: str, root: pathlib.Path = ROOT) -> list[tuple[str, int, str]]:
    hits: list[tuple[str, int, str]] = []
    base_dir = root / base
    if not base_dir.exists():
        return hits
    for p in sorted(base_dir.rglob(glob)):
        if "_superseded" in p.parts:
            continue
        rel = str(p.relative_to(root))
        for n, line in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if PAT.search(line) and (rel, n) not in ALLOW:
                hits.append((rel, n, line.strip()[:100]))
    return hits


def run_lint(root: pathlib.Path = ROOT) -> dict[str, list[tuple[str, int, str]]]:
    hard: list[tuple[str, int, str]] = []
    hard.extend(scan("*.md", "docs", root=root))
    hard.extend(scan("*.tex", "paper/usecases", root=root))
    hard.extend(scan("*.json", "prereg", root=root))
    lean = scan("*.lean", "lean", root=root)
    return {"hard": hard, "lean": lean}


def main(root: pathlib.Path = ROOT) -> int:
    res = run_lint(root=root)
    for h in res["hard"]:
        print("DOCS", *h)
    for h in res["lean"]:
        print("LEAN(report-only)", *h)
    return 1 if res["hard"] else 0


if __name__ == "__main__":
    sys.exit(main())
