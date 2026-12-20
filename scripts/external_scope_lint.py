#!/usr/bin/env python3
"""Scope/wording gate for any document that leaves the repository (briefs, slides, READMEs, e-mails drafts).

Single source of truth: the regex ``_INTERNAL_JARGON_AND_FORBIDDEN_RE`` in
``external_brief/reproduce_2_results.py`` (internal jargon, forbidden epistemic vocabulary, references to
internal PRs / unrelated projects / cryptography / cloud-GPU receipts / unfinished audits).

Usage:
    python3 scripts/external_scope_lint.py                       # default: external_brief docs
    python3 scripts/external_scope_lint.py path/a.md path/b.tex  # arbitrary files
    python3 scripts/external_scope_lint.py doc.md --also-forbid 'ProjectX' --also-forbid 'internal-codename'

Exit code 1 if any hit. Add per-audience exclusions with ``--also-forbid`` (regex, case-insensitive).
"""
from __future__ import annotations

import argparse
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRIEF = ROOT / "external_brief"
DEFAULT_DOCS = (
    "README.md",
    "TECHNICAL_QA.md",
    "technical_one_pager_en.tex",
    "fiche_technique_1page_fr.tex",
    "qec_slides_en.tex",
)


def _base_regex() -> re.Pattern[str]:
    spec = importlib.util.spec_from_file_location("_ext_repro", BRIEF / "reproduce_2_results.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod._INTERNAL_JARGON_AND_FORBIDDEN_RE


CAUSAL_RE = re.compile(
    r"\b(?:because\s+of|due\s+to|caused\s+by|à\s+cause\s+de|dû\s+à|due\s+à)\b",
    re.IGNORECASE,
)


def scan(paths: list[Path], extra: list[str]) -> list[tuple[str, int, str]]:
    patterns = [_base_regex()] + [re.compile(x, re.IGNORECASE) for x in extra]
    hits: list[tuple[str, int, str]] = []
    for p in paths:
        text = p.read_text(encoding="utf-8")
        for rx in patterns:
            for m in rx.finditer(text):
                hits.append((str(p), text.count("\n", 0, m.start()) + 1, m.group(0)))
    return hits


def scan_causal(paths: list[Path]) -> list[tuple[str, int, str]]:
    hits: list[tuple[str, int, str]] = []
    for p in paths:
        text = p.read_text(encoding="utf-8")
        for m in CAUSAL_RE.finditer(text):
            hits.append((str(p), text.count("\n", 0, m.start()) + 1, m.group(0)))
    return hits


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", type=Path)
    ap.add_argument("--also-forbid", action="append", default=[], metavar="REGEX")
    ap.add_argument("--warn-causal", action="store_true", help="print advisory notices for causal claims (LL-44 / P14)")
    ap.add_argument("--strict-causal", action="store_true", help="exit 1 if causal attribution phrases are found")
    args = ap.parse_args(argv)
    files = args.files or [BRIEF / n for n in DEFAULT_DOCS if (BRIEF / n).is_file()]
    missing = [f for f in files if not f.is_file()]
    if missing:
        print(f"missing files: {missing}", file=sys.stderr)
        return 2
    hits = scan(list(files), args.also_forbid)
    for f, line, m in hits:
        print(f"{f}:{line}: out-of-scope or forbidden term: {m!r}")
    causal_hits: list[tuple[str, int, str]] = []
    if args.warn_causal or args.strict_causal:
        causal_hits = scan_causal(list(files))
        for f, line, m in causal_hits:
            print(f"[CAUSAL-CHECK] {f}:{line}: causal phrase {m!r} — confirm by second path or hedge as hypothesis (LL-44)")
    print(f"{len(files)} file(s) scanned, {len(hits)} hit(s)")
    if hits or (args.strict_causal and causal_hits):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
