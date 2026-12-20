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


def scan(paths: list[Path], extra: list[str]) -> list[tuple[str, int, str]]:
    patterns = [_base_regex()] + [re.compile(x, re.IGNORECASE) for x in extra]
    hits: list[tuple[str, int, str]] = []
    for p in paths:
        text = p.read_text(encoding="utf-8")
        for rx in patterns:
            for m in rx.finditer(text):
                hits.append((str(p), text.count("\n", 0, m.start()) + 1, m.group(0)))
    return hits


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", type=Path)
    ap.add_argument("--also-forbid", action="append", default=[], metavar="REGEX")
    args = ap.parse_args(argv)
    files = args.files or [BRIEF / n for n in DEFAULT_DOCS if (BRIEF / n).is_file()]
    missing = [f for f in files if not f.is_file()]
    if missing:
        print(f"missing files: {missing}", file=sys.stderr)
        return 2
    hits = scan(list(files), args.also_forbid)
    for f, line, m in hits:
        print(f"{f}:{line}: out-of-scope or forbidden term: {m!r}")
    print(f"{len(files)} file(s) scanned, {len(hits)} hit(s)")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
