#!/usr/bin/env python3
"""Receipt hygiene gate born from LL-46 (P16 / P18):

  1. ``--autostop FILE...``: enforce ``autostop_armed: true``, valid ``vm_role`` (cpu|gpu),
     non-empty ``start_utc``/``end_utc``, and integer ``job_exit_code`` (AGENTS.md Rule 10).
  2. ``--tier-b RECEIPT --source SRC...``: if a receipt claims Tier B (standalone ``B`` token),
     require exact/interval arithmetic markers in the producer source(s); otherwise fail and
     recommend relabelling as Tier N (LL-46 / P16).
  3. ``--self-seal FILE...``: verify JSON self-seals (``receipt_sha256``, ``sha256_payload``,
     ``report_sha256``, ``artifact_sha256``); emit ``WARN_ELAPSED_UNSEALED`` when the digest
     only matches after stripping ``elapsed*`` keys.
  4. ``--zenodo-consistency [--strict-daily]``: verify ``paper/dist/zenodo_staging_manifest.json``
     has ``published_to_zenodo == false`` and every listed source file matches its SHA-256 and
     size; warn (or fail with ``--strict-daily``) if ``latest_daily_loop_receipt.json`` carries
     a stale digest.
  5. ``--audit-repo``: report-only summary of VM autostop receipts, self-seals, and Zenodo state.

Pure Python 3 stdlib. Exit 1 on hard check failures; warnings alone exit 0.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]

SEAL_KEYS = ("receipt_sha256", "sha256_payload", "report_sha256", "artifact_sha256")
TIER_KEYS = ("tier", "target_tier", "target_tiers", "proposed_tier")
LEGEND_RE = re.compile(r"A\s*/\s*A-cond\s*/\s*B\s*/\s*L\s*/\s*N", re.I)
TIER_B_RE = re.compile(r"(?<![A-Za-z0-9_-])(?:tier\s+)?B(?![A-Za-z0-9_-])")
EXACT_INTERVAL_RE = re.compile(
    r"(?:python-flint|\bflint\b|Arblib|\barb\b|\bmpmath\b|\bfractions\b|\bFraction\b|"
    r"\bDecimal\b|math\.comb|exact_binomial|exact_count|interval_enclosure)",
    re.I,
)


def _iter_tier_strings(obj: Any, in_tier_key: bool = False) -> list[str]:
    out: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.extend(_iter_tier_strings(v, in_tier_key or str(k).lower() in TIER_KEYS))
    elif isinstance(obj, list):
        for v in obj:
            out.extend(_iter_tier_strings(v, in_tier_key))
    elif in_tier_key and isinstance(obj, str):
        out.append(obj)
    return out


def check_autostop(data: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    role = data.get("vm_role")
    if role not in {"cpu", "gpu"}:
        problems.append(f"invalid or missing vm_role: {role!r} (expected 'cpu' or 'gpu')")
    if data.get("autostop_armed") is not True:
        problems.append(f"autostop_armed is {data.get('autostop_armed')!r} (expected true — AGENTS.md Rule 10)")
    for k in ("start_utc", "end_utc"):
        val = data.get(k)
        if not isinstance(val, str) or not val.strip():
            problems.append(f"missing or empty '{k}'")
    exit_code = data.get("job_exit_code")
    if not isinstance(exit_code, int) or isinstance(exit_code, bool):
        problems.append(f"missing or non-integer 'job_exit_code': {exit_code!r}")
    return problems


def claims_tier_b(receipt_data: dict[str, Any]) -> bool:
    for s in _iter_tier_strings(receipt_data):
        if LEGEND_RE.search(s):
            continue
        if TIER_B_RE.search(s):
            return True
    return False


def check_tier_b(receipt_data: dict[str, Any], source_texts: list[str]) -> list[str]:
    if not claims_tier_b(receipt_data):
        return []
    combined = "\n".join(source_texts)
    if EXACT_INTERVAL_RE.search(combined):
        return []
    return [
        "receipt claims Tier B without exact/interval arithmetic evidence in provided source(s); "
        "treat as Tier N (LL-46 / P16)"
    ]


def _digest_variants(obj: dict[str, Any]) -> set[str]:
    variants = set()
    for kwargs in (
        {"sort_keys": True, "separators": (",", ":")},
        {"sort_keys": True, "indent": 2},
    ):
        s = json.dumps(obj, **kwargs)
        variants.add(hashlib.sha256(s.encode("utf-8")).hexdigest())
        variants.add(hashlib.sha256((s + "\n").encode("utf-8")).hexdigest())
    return variants


def check_self_seal(data: dict[str, Any]) -> tuple[str, str]:
    found = [k for k in SEAL_KEYS if k in data and isinstance(data[k], str)]
    if not found:
        return ("OK", "no self-seal key present")
    key = found[0]
    expected = data[key].strip().lower()
    stripped = {k: v for k, v in data.items() if k != key}
    if expected in _digest_variants(stripped):
        return ("OK", f"{key} matches canonical JSON")
    no_elapsed = {k: v for k, v in stripped.items() if not k.startswith("elapsed")}
    if len(no_elapsed) != len(stripped) and expected in _digest_variants(no_elapsed):
        return ("WARN_ELAPSED_UNSEALED", f"{key} matches ONLY after excluding elapsed* keys (unsealed wall-clock)")
    return ("FAIL", f"{key} mismatch: archived {expected[:12]}... did not match canonical JSON")


def check_zenodo_consistency(root: Path = ROOT, strict_daily: bool = False) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    manifest_path = root / "paper" / "dist" / "zenodo_staging_manifest.json"
    if not manifest_path.is_file():
        return [f"missing manifest: {manifest_path}"], warnings
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("published_to_zenodo") is not False:
        errors.append(f"published_to_zenodo is {manifest.get('published_to_zenodo')!r} (expected false under closed H-PUB)")
    files = manifest.get("files")
    if not isinstance(files, list) or not files:
        errors.append("manifest has no 'files' entries")
        return errors, warnings
    for entry in files:
        rel = entry.get("relative_source", "")
        target = root / rel
        if not target.is_file():
            errors.append(f"missing source file: {rel}")
            continue
        raw = target.read_bytes()
        got_sha = hashlib.sha256(raw).hexdigest()
        if got_sha != entry.get("sha256"):
            errors.append(f"sha256 mismatch for {rel}: disk {got_sha[:12]}... != manifest {str(entry.get('sha256'))[:12]}...")
        if len(raw) != entry.get("size_bytes"):
            errors.append(f"size mismatch for {rel}: disk {len(raw)} != manifest {entry.get('size_bytes')}")

    daily_path = root / "verification" / "daily" / "latest_daily_loop_receipt.json"
    if daily_path.is_file():
        daily = json.loads(daily_path.read_text(encoding="utf-8"))
        zb = ((daily.get("verification_summary") or {}).get("zenodo_bilingual_bundle")) or {}
        d_digest = zb.get("sha256sums_digest")
        m_digest = manifest.get("sha256sums_digest")
        d_count = zb.get("file_count")
        if d_digest != m_digest or d_count != len(files):
            msg = (
                f"daily receipt Zenodo digest stale: daily={str(d_digest)[:12]}... ({d_count} files) "
                f"vs manifest={str(m_digest)[:12]}... ({len(files)} files)"
            )
            (errors if strict_daily else warnings).append(msg)
    return errors, warnings


def audit_repo(root: Path = ROOT) -> int:
    print("== VM auto-stop receipts")
    for p in sorted(root.rglob("*autostop*receipt*.json")):
        if ".git" in p.parts:
            continue
        probs = check_autostop(json.loads(p.read_text(encoding="utf-8")))
        tag = "OK" if not probs else "FAIL"
        print(f"  [{tag}] {p.relative_to(root)}" + (f": {'; '.join(probs)}" if probs else ""))
    print("== Self-sealed receipts")
    for p in sorted(root.rglob("*receipt*.json")):
        if ".git" in p.parts:
            continue
        data = json.loads(p.read_text(encoding="utf-8"))
        if any(k in data for k in SEAL_KEYS):
            status, msg = check_self_seal(data)
            print(f"  [{status}] {p.relative_to(root)}: {msg}")
    print("== Zenodo staging consistency")
    errs, warns = check_zenodo_consistency(root, strict_daily=False)
    for e in errs:
        print(f"  [FAIL] {e}")
    for w in warns:
        print(f"  [WARN] {w}")
    if not errs and not warns:
        print("  [OK] manifest and daily receipt consistent")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--autostop", nargs="+", type=Path, metavar="RECEIPT")
    ap.add_argument("--tier-b", type=Path, metavar="RECEIPT")
    ap.add_argument("--source", nargs="+", type=Path, default=[], metavar="SRC")
    ap.add_argument("--self-seal", nargs="+", type=Path, metavar="RECEIPT")
    ap.add_argument("--zenodo-consistency", action="store_true")
    ap.add_argument("--strict-daily", action="store_true")
    ap.add_argument("--audit-repo", action="store_true")
    args = ap.parse_args(argv)

    if not any([args.autostop, args.tier_b, args.self_seal, args.zenodo_consistency, args.audit_repo]):
        ap.error("specify at least one check flag")

    rc = 0
    if args.audit_repo:
        audit_repo(ROOT)
    if args.autostop:
        for p in args.autostop:
            probs = check_autostop(json.loads(p.read_text(encoding="utf-8")))
            if probs:
                rc = 1
                print(f"[FAIL] {p}: {'; '.join(probs)}")
            else:
                print(f"[OK] {p}")
    if args.tier_b:
        data = json.loads(args.tier_b.read_text(encoding="utf-8"))
        texts = [s.read_text(encoding="utf-8", errors="ignore") for s in args.source]
        probs = check_tier_b(data, texts)
        if probs:
            rc = 1
            print(f"[FAIL] {args.tier_b}: {'; '.join(probs)}")
        else:
            print(f"[OK] {args.tier_b}")
    if args.self_seal:
        for p in args.self_seal:
            status, msg = check_self_seal(json.loads(p.read_text(encoding="utf-8")))
            print(f"[{status}] {p}: {msg}")
            if status == "FAIL":
                rc = 1
    if args.zenodo_consistency:
        errs, warns = check_zenodo_consistency(ROOT, strict_daily=args.strict_daily)
        for e in errs:
            print(f"[FAIL] {e}")
        for w in warns:
            print(f"[WARN] {w}")
        if errs:
            rc = 1
        elif not warns:
            print("[OK] zenodo manifest consistent with paper sources")
        else:
            print("[OK] zenodo manifest consistent with paper sources (daily receipt warning noted)")
    return rc


if __name__ == "__main__":
    sys.exit(main())
