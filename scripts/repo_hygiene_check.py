#!/usr/bin/env python3
"""Pre-commit hygiene gate for the repository (run before every ``git add``/commit).

Checks, each born from a real incident:
  1. Stray files (LL-42-a): untracked top-level files that look like shell-redirection accidents
     (name made only of digits/commas/dots, no extension, e.g. ``0,5``) or are empty.
  2. LaTeX build residue (LL-42-b): ``*.aux *.log *.out *.toc *.nav *.snm`` inside ``external_brief/``.
  3. ``LL.md`` consistency (LL-42-c): ``## LL-<n>`` headings unique and strictly increasing; no shell
     expansion damage (``command not found``, ``/bin/bash`` messages) pasted into it.
  4. Sealed receipts (LL-42-d): every ``external_brief/*.sha256`` matches the file it seals.

Usage:  python3 scripts/repo_hygiene_check.py          # exit 1 on any finding
"""
from __future__ import annotations

import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STRAY_NAME_RE = re.compile(r"^[\d,.\-_]+$")
LATEX_RESIDUE = (".aux", ".log", ".out", ".toc", ".nav", ".snm")


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=False).stdout


def stray_files() -> list[str]:
    out = []
    for line in _git("status", "--porcelain", "--untracked-files=all").splitlines():
        if not line.startswith("??"):
            continue
        rel = line[3:].strip().strip('"')
        p = ROOT / rel
        if "/" not in rel and p.is_file() and (STRAY_NAME_RE.match(p.name) or p.stat().st_size == 0):
            out.append(rel)
    return out


def latex_residue() -> list[str]:
    d = ROOT / "external_brief"
    return sorted(str(p.relative_to(ROOT)) for ext in LATEX_RESIDUE for p in d.glob(f"*{ext}")) if d.is_dir() else []


def ll_problems() -> list[str]:
    path = ROOT / "LL.md"
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8")
    ids = [int(m.group(1)) for m in re.finditer(r"^## LL-(\d+)\b", text, re.M)]
    problems = []
    if len(ids) != len(set(ids)):
        problems.append("duplicate LL ids")
    if ids != sorted(ids):
        problems.append("LL ids not increasing")
    if re.search(r"command not found|/bin/bash:|Permission denied", text):
        problems.append("shell error text pasted into LL.md (quoting accident?)")
    return problems


def bad_seals() -> list[str]:
    d = ROOT / "external_brief"
    bad = []
    for seal in sorted(d.glob("*.sha256")) if d.is_dir() else []:
        parts = seal.read_text(encoding="utf-8").split()
        if len(parts) < 2:
            bad.append(f"{seal.name}: malformed")
            continue
        target = d / parts[1].lstrip("*")
        if not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest() != parts[0]:
            bad.append(f"{seal.name}: hash mismatch or target missing")
    return bad


def main() -> int:
    findings = {
        "stray files": stray_files(),
        "LaTeX build residue": latex_residue(),
        "LL.md problems": ll_problems(),
        "broken seals": bad_seals(),
    }
    rc = 0
    for name, items in findings.items():
        if items:
            rc = 1
            print(f"[FAIL] {name}: {items}")
        else:
            print(f"[ OK ] {name}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
