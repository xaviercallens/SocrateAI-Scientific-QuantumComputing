#!/usr/bin/env python3
"""Count pages of a pdfTeX/LaTeX PDF with the standard library only (no pdfinfo/pdftotext needed).

Reads the largest ``/Count`` of any ``/Type /Pages`` node, also inside Flate-compressed object streams.

Usage:
    python3 scripts/pdf_page_count.py a.pdf b.pdf
    python3 scripts/pdf_page_count.py brief.pdf --expect 1        # exit 1 if different
    python3 scripts/pdf_page_count.py *.pdf --log-overfull        # also report Overfull boxes in sibling .log
"""
from __future__ import annotations

import argparse
import re
import sys
import zlib
from pathlib import Path


def pdf_pages(path: Path) -> int:
    data = path.read_bytes()
    blobs = [data]
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, re.S):
        try:
            blobs.append(zlib.decompress(m.group(1)))
        except zlib.error:
            continue
    counts = [int(m.group(1)) for b in blobs for m in re.finditer(rb"/Type\s*/Pages\b[^>]*?/Count\s+(\d+)", b)]
    return max(counts) if counts else 0


def page_texts(path: Path) -> list[str]:
    """Rough per-page text (literal strings of content streams, kerning removed) to locate an overflow page."""
    data = path.read_bytes()
    out: list[str] = []
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, re.S):
        try:
            s = zlib.decompress(m.group(1))
        except zlib.error:
            continue
        if b"BT" in s and b"TJ" in s:
            out.append("".join(x.decode("latin1") for x in re.findall(rb"\(([^)]*)\)", s)))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdfs", nargs="+", type=Path)
    ap.add_argument("--expect", type=int, default=None)
    ap.add_argument("--log-overfull", action="store_true")
    ap.add_argument("--show-text", action="store_true", help="print first 100 chars of each page (find orphan footer pages)")
    args = ap.parse_args(argv)
    rc = 0
    for p in args.pdfs:
        n = pdf_pages(p)
        msg = f"{p}: {n} page(s)"
        if args.expect is not None and n != args.expect:
            msg += f"  != expected {args.expect}"
            rc = 1
        print(msg)
        if args.show_text:
            for i, t in enumerate(page_texts(p), 1):
                print(f"   p{i}: {t[:100]}")
        if args.log_overfull:
            log = p.with_suffix(".log")
            if log.is_file():
                over = re.findall(r"Overfull \\hbox \(([\d.]+)pt too wide\)", log.read_text(errors="ignore"))
                print(f"   Overfull boxes: {len(over)}")
                rc = rc or (1 if over else 0)
    return rc


if __name__ == "__main__":
    sys.exit(main())
