#!/usr/bin/env python3
"""Lean axiom gate (born from LL-42 / P12): make the axiom dependency of every key theorem explicit.

In an earlier CryptoShield session, ``simp`` / ``omega`` silently pulled ``Classical.choice`` into proofs
that were described more strongly than the kernel output justified. AGENTS.md section 2 only allows the
wording "depends only on propext, Classical.choice, Quot.sound". This tool checks that mechanically.

Two modes (stdlib only):

1. Static scan of source files (no Lean needed):
       python3 scripts/lean_axioms_gate.py --static lean/CatCircuits
   Fails on ``sorry``, ``admit``, ``native_decide`` and user ``axiom`` declarations (comments are ignored).

2. Parse the output of ``#print axioms`` (from ``lake env lean file.lean`` or ``lake build``):
       lake env lean MyFile.lean | python3 scripts/lean_axioms_gate.py --log -
       python3 scripts/lean_axioms_gate.py --log build.log --constructive
   Fails on any axiom outside {propext, Classical.choice, Quot.sound} (so ``sorryAx`` and
   ``Lean.ofReduceBool`` are rejected). ``--constructive`` additionally rejects ``Classical.choice``
   for theorems that must be constructive (e.g. ``decide``-style finite checks).

A passing gate supports the wording "depends only on ..." for the checked theorems; it is not a
replacement for the independent ``lean-proof-gate`` / ``nanoda`` replay (producer != verifier).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ALLOWED = {"propext", "Classical.choice", "Quot.sound"}
STATIC_PATTERNS = {
    "sorry": re.compile(r"\bsorry\b"),
    "admit": re.compile(r"\badmit\b"),
    "native_decide": re.compile(r"\bnative_decide\b"),
    "axiom declaration": re.compile(r"^\s*(?:private\s+|protected\s+)?axiom\s+\w", re.MULTILINE),
}
AXIOMS_RE = re.compile(r"'(\S+?)' depends on axioms: \[([^\]]*)\]", re.DOTALL)
NO_AXIOMS_RE = re.compile(r"'(\S+?)' does not depend on any axioms")


def strip_comments(src: str) -> str:
    """Remove ``/- ... -/`` (nested) and ``-- ...`` comments and string literals (best effort)."""
    out: list[str] = []
    i, depth, n = 0, 0, len(src)
    while i < n:
        two = src[i : i + 2]
        if two == "/-":
            depth += 1
            i += 2
        elif two == "-/" and depth:
            depth -= 1
            i += 2
        elif depth:
            i += 1
        elif two == "--":
            while i < n and src[i] != "\n":
                i += 1
        elif src[i] == '"':
            i += 1
            while i < n and src[i] != '"':
                i += 2 if src[i] == "\\" else 1
            i += 1
        else:
            out.append(src[i])
            i += 1
    return "".join(out)


def static_scan(paths: list[Path]) -> list[str]:
    """Scan the ``.lean`` files given, or found under the directories given, with comments stripped.

    Returns one ``file:line: label`` string per ``sorry``, ``admit``, ``native_decide`` or user ``axiom``
    declaration found; an empty list when there is none.
    """
    problems: list[str] = []
    files: list[Path] = []
    for p in paths:
        if p.is_dir():
            files += [f for f in sorted(p.rglob("*.lean")) if ".lake" not in f.parts]
        elif p.suffix == ".lean":
            files.append(p)
    for f in files:
        code = strip_comments(f.read_text(encoding="utf-8", errors="replace"))
        for label, rx in STATIC_PATTERNS.items():
            for m in rx.finditer(code):
                line = code.count("\n", 0, m.start()) + 1
                problems.append(f"{f}:{line}: {label}")
    return problems


def parse_log(text: str) -> dict[str, set[str]]:
    """Read the output of ``#print axioms`` and return a mapping from each theorem name to its set of axioms.

    A theorem reported as not depending on any axiom is mapped to an empty set.
    """
    result: dict[str, set[str]] = {}
    for m in AXIOMS_RE.finditer(text):
        axioms = {a.strip() for a in m.group(2).replace("\n", " ").split(",") if a.strip()}
        result[m.group(1)] = axioms
    for m in NO_AXIOMS_RE.finditer(text):
        result.setdefault(m.group(1), set())
    return result


def check_log(text: str, constructive: bool = False) -> tuple[list[str], dict[str, set[str]]]:
    """Check a ``#print axioms`` log and return ``(problems, parsed)``.

    ``problems`` lists the theorems that use an axiom outside ``ALLOWED``, or says that the log holds no
    ``#print axioms`` output. With ``constructive=True``, ``Classical.choice`` is rejected as well.
    """
    parsed = parse_log(text)
    problems: list[str] = []
    if not parsed:
        problems.append("no '#print axioms' output found (add `#print axioms <thm>` after each key theorem)")
    allowed = ALLOWED - ({"Classical.choice"} if constructive else set())
    for name, axioms in parsed.items():
        bad = sorted(axioms - allowed)
        if bad:
            problems.append(f"{name}: forbidden axiom(s) {bad}")
    return problems, parsed


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--static", nargs="+", metavar="PATH", help="scan .lean files/directories")
    ap.add_argument("--log", metavar="FILE", help="file with `#print axioms` output ('-' for stdin)")
    ap.add_argument("--constructive", action="store_true", help="also reject Classical.choice")
    args = ap.parse_args(argv)
    if not args.static and not args.log:
        ap.error("give --static and/or --log")

    problems: list[str] = []
    if args.static:
        problems += static_scan([Path(p) for p in args.static])
    if args.log:
        text = sys.stdin.read() if args.log == "-" else Path(args.log).read_text(encoding="utf-8", errors="replace")
        log_problems, parsed = check_log(text, args.constructive)
        problems += log_problems
        for name, axioms in sorted(parsed.items()):
            print(f"{name}: {sorted(axioms) if axioms else 'no axioms'}")
    for p in problems:
        print(f"FAIL {p}", file=sys.stderr)
    if not problems:
        print("lean axiom gate: OK")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
