#!/usr/bin/env python3
"""
tools/sorry_grep.py — gate G2: no `sorry`, `admit` or `native_decide` in built code.

Why this is a script and not a grep. A naive `grep -rn sorry` over this repository returns
~20 false positives from docstrings ("0 sorry, 0 admit") and one from a *string literal*,
`s!"{totalSorryCount} sorry axioms remaining"` in StringTheoryFormalization/Pipeline/
DAGOrchestrator.lean. A gate that is permanently red on a known false positive is a signal
engineered to be ignored (LL.md S11.9), so the stripping has to be part of the tool.

Removed before matching, in order: nested block comments and docstrings `/- ... -/`, line
comments `--`, then string literals `"..."` (including `s!"..."` interpolations).

Exit 0 = clean, 1 = a real occurrence, 2 = self-test failure.
Usage:  python3 tools/sorry_grep.py [lib ...]        (default: all ten first-party libraries)
        python3 tools/sorry_grep.py --self-test
"""

from __future__ import annotations

import pathlib
import re
import sys

LIBS = [
    "DualScaleDyons", "StringTheoryFoundation", "DualScaleStream2", "DualScaleMoonshine",
    "DualScaleCosmology", "DoubleFieldTheory", "StringTheoryFormalization",
    "DualScaleM24Formalization", "DualScaleValidation", "Lean5Corpus",
]
BAD = re.compile(r"\bsorry\b|\badmit\b|native_decide")


def _strip_nested_block_comments(text: str) -> str:
    """Depth-aware Lean 4 nested block-comment stripper preserving newlines."""
    out: list[str] = []
    i, depth, n = 0, 0, len(text)
    while i < n:
        two = text[i : i + 2]
        if two == "/-":
            depth += 1
            i += 2
        elif two == "-/" and depth > 0:
            depth -= 1
            i += 2
        elif depth > 0:
            if text[i] == "\n":
                out.append("\n")
            i += 1
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def strip(text: str) -> str:
    text = _strip_nested_block_comments(text)
    text = re.sub(r"--[^\n]*", "", text)                # line comments
    text = re.sub(r'"(?:[^"\\\n]|\\.)*"', '""', text)   # string literals, incl. s!"..."
    return text


def scan(roots: list[str]) -> list[str]:
    hits: list[str] = []
    for root in roots:
        for f in sorted(pathlib.Path(root).rglob("*.lean")):
            for i, line in enumerate(strip(f.read_text(encoding="utf-8")).splitlines(), 1):
                if BAD.search(line):
                    hits.append(f"{f}:{i}: {line.strip()}")
    return hits


def self_test() -> int:
    """Negative control: the stripper must hide comments (incl. nested) and strings, never code."""
    cases = [
        ("/-- 0 sorry, 0 admit -/\ntheorem t : True := trivial", False, "docstring"),
        ("/- outer /- inner -/ sorry -/\ntheorem t : True := trivial", False, "nested block comment"),
        ("/- outer /- inner -/ -/ theorem t : False := by sorry", True, "code after nested block comment"),
        ("-- sorry\ntheorem t : True := trivial", False, "line comment"),
        ('def f := s!"{n} sorry axioms remaining"', False, "string literal"),
        ("theorem t : (0:Nat) = 1 := by sorry", True, "real sorry"),
        ("theorem t : True := by native_decide", True, "native_decide"),
    ]
    bad = []
    for src, should_hit, label in cases:
        got = bool(BAD.search(strip(src)))
        if got != should_hit:
            bad.append(f"{label}: expected {'hit' if should_hit else 'no hit'}, got the opposite")
    print(
        "SELF-TEST "
        + ("FAIL -- " + "; ".join(bad) if bad else "ok -- comments and strings hidden, real occurrences visible"),
        file=sys.stderr,
    )
    return 2 if bad else 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if "--self-test" in args:
        return self_test()
    roots = [a for a in args if not a.startswith("-")] or LIBS
    found = scan(roots)
    print("\n".join(found) if found else f"G2 clean: no sorry/admit/native_decide in {len(roots)} libraries")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
