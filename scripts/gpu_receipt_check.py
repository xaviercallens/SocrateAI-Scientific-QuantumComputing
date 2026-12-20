#!/usr/bin/env python3
"""Refuse to cite a "GPU" receipt that silently ran on CPU.

Incident (LL-42-e): a Tesla-T4 job receipt reported ``cpu_exact_p0_fallback`` and ``0 MiB`` of VRAM, i.e. the
GPU run had silently fallen back to CPU. Nothing in the pipeline forced anyone to look.

A receipt passes only if ALL hold (heuristic search through nested JSON):
  - no string value/key contains ``fallback`` or ``cpu_exact`` (case-insensitive);
  - at least one VRAM/GPU-memory field exists and the maximum observed value is > 0;
  - at least one device field mentions ``cuda`` or ``gpu`` or ``tesla``/``t4``/``l4``;
  - no ``mode``/``status``/``device`` value says dry-run / smoke / mock / stub, and no ``cuda_active``-style flag is false;
  - plan fields (``*ceiling*``, ``*limit*``, ``*budget*``, ``*total*``, ``*target*``) are not counted as VRAM usage;
  - (optional ``--min-vram-mib N``) the maximum VRAM value is >= N.

Usage: python3 scripts/gpu_receipt_check.py receipt.json [--min-vram-mib 500]
Exit 0 = real GPU use evidenced; 1 = fallback / no evidence. This is a tripwire, not a proof.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Iterator

VRAM_KEY = re.compile(r"(vram|gpu_?mem|memory_?allocated|max_?memory|peak_?mem)", re.I)
DEVICE_RE = re.compile(r"(cuda|gpu|tesla|\bt4\b|\bl4\b)", re.I)
FALLBACK_RE = re.compile(r"(fallback|cpu_exact)", re.I)
# LL-46: a plan limit ("vram_ceiling_gb") is not usage; a dry-run/smoke mode is not a GPU run.
VRAM_PLAN_KEY = re.compile(r"(ceiling|limit|budget|capacity|total|target|required|quota|plan)", re.I)
SMOKE_RE = re.compile(r"(dry[_ -]?run|smoke|mock|stub|simulat)", re.I)
MODE_KEY = re.compile(r"(mode|status|device|executed|backend)", re.I)
CUDA_FLAG_KEY = re.compile(r"(cuda_?active|gpu_?used|used_?gpu|cuda_?used)", re.I)


def walk(obj: Any, key: str = "") -> Iterator[tuple[str, Any]]:
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from walk(v, str(k))
    elif isinstance(obj, list):
        for v in obj:
            yield from walk(v, key)
    else:
        yield key, obj


def check(data: Any, min_vram: float = 0.0) -> list[str]:
    problems: list[str] = []
    vram: list[float] = []
    device_hit = False
    for k, v in walk(data):
        if FALLBACK_RE.search(k) or (isinstance(v, str) and FALLBACK_RE.search(v)):
            problems.append(f"fallback marker at '{k}': {v!r}")
        if isinstance(v, str) and MODE_KEY.search(k) and SMOKE_RE.search(v):
            problems.append(f"dry-run / smoke mode at '{k}': {v!r} (not a GPU result)")
        if CUDA_FLAG_KEY.search(k) and v is False:
            problems.append(f"'{k}' is false")
        if VRAM_KEY.search(k) and not VRAM_PLAN_KEY.search(k) and isinstance(v, (int, float)) and not isinstance(v, bool):
            vram.append(float(v))
        if isinstance(v, str) and DEVICE_RE.search(v) and not FALLBACK_RE.search(v):
            device_hit = True
    if not vram:
        problems.append("no VRAM / GPU-memory field found")
    elif max(vram) <= 0:
        problems.append(f"VRAM is 0 everywhere ({vram}) — job did not use the GPU")
    elif max(vram) < min_vram:
        problems.append(f"max VRAM {max(vram)} < required {min_vram}")
    if not device_hit:
        problems.append("no device field mentioning cuda/gpu/tesla/T4/L4")
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("receipt", type=Path)
    ap.add_argument("--min-vram-mib", type=float, default=0.0)
    args = ap.parse_args(argv)
    problems = check(json.loads(args.receipt.read_text(encoding="utf-8")), args.min_vram_mib)
    for p in problems:
        print(f"[FAIL] {p}")
    print("GPU use evidenced" if not problems else f"{len(problems)} problem(s): do NOT cite this as a GPU result")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
