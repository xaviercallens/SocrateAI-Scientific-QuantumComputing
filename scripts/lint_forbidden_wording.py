#!/usr/bin/env python3
"""QC-W20: forbidden-wording lint (AGENTS.md section 2). Exit 1 on hits in docs/ (hard) ; Lean headers are reported only (statements frozen)."""
import pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
PAT = re.compile(r'garant|guarante|zero axioms?|z[ée]ro axiome|fully verified|enti[èe]rement v[ée]rifi[ée]|prouve l.avantage quantique|proves quantum advantage|0 axiome', re.I)
ALLOW = {('docs/QC_STREAM1_WORKFLOW.md', 15)}  # quoted rule text
def scan(glob, base):
    hits = []
    for p in sorted((ROOT / base).rglob(glob)):
        if '_superseded' in p.parts:
            continue
        for n, line in enumerate(p.read_text(errors='ignore').splitlines(), 1):
            rel = str(p.relative_to(ROOT))
            if PAT.search(line) and (rel, n) not in ALLOW:
                hits.append((rel, n, line.strip()[:100]))
    return hits
docs = scan('*.md', 'docs')
lean = scan('*.lean', 'lean')
for h in docs: print('DOCS', *h)
for h in lean: print('LEAN(report-only)', *h)
sys.exit(1 if docs else 0)
