#!/usr/bin/env python3
"""Lint pre-registration files (``prereg/<id>.json``) before any experiment code is written.

Born from LL-41: a negative control was pre-registered as ``SER > 0.5`` although the expected value
was ~0.5 (a coin flip), and was only noticed because the author re-derived the expectation by hand.
This linter enforces the structural rules of AGENTS.md Rule 5 and flags the classic traps.

Usage:
    python3 scripts/prereg_lint.py                      # lint every prereg/*.json, report only
    python3 scripts/prereg_lint.py prereg/NEW.json --strict   # exit 1 on any error (use for new files)

Errors (exit 1 with --strict): numeric study without power/sample-size justification (strict only); missing id / hypotheses / negative_controls / kill-or-stop criterion /
limits / tier / declaration; amendments not flagged ``made_before_any_code``; numeric study without seed.
Warnings (never fatal): threshold sitting on a chance level (``> 0.5`` / ``< 0.5`` / ``== 0.5``) without margin;
no explicit statement of what would retract a claim; hypotheses without any number.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]

CHANCE_RE = re.compile(r"(?<![\d.])(?:>|<|>=|<=|==|=)\s*0?\.5(?![\d])")
NUMBER_RE = re.compile(r"\d")


def _find(obj: Any, key: str) -> Any:
    """Depth-first search for ``key`` anywhere in nested dict/list."""
    if isinstance(obj, dict):
        if key in obj:
            return obj[key]
        for v in obj.values():
            r = _find(v, key)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = _find(v, key)
            if r is not None:
                return r
    return None


def lint(path: Path, strict: bool = False) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"invalid JSON: {exc}"], []
    if not isinstance(data, dict):
        return ["top level must be an object"], []

    if not data.get("id"):
        errors.append("missing 'id'")
    hyps = data.get("hypotheses") or data.get("hypothesis")
    if not hyps:
        errors.append("missing 'hypotheses'")
    ncs = data.get("negative_controls") or data.get("negative_control")
    if not ncs:
        errors.append("missing 'negative_controls'")
    if not (data.get("kill_criterion") or data.get("stop_criterion") or data.get("kill_criteria")):
        errors.append("missing 'kill_criterion' / 'stop_criterion'")
    if not data.get("limits"):
        errors.append("missing 'limits' (what the study does NOT show)")
    if not (_find(data, "tier") or data.get("tiers")):
        errors.append("missing 'tier' (use 'proposed ... awaiting review')")
    if not data.get("declared"):
        errors.append("missing 'declared' (statement that prereg was committed+tagged before code)")

    amendments = data.get("amendments") or []
    for i, a in enumerate(amendments):
        if not isinstance(a, dict) or not a.get("made_before_any_code"):
            errors.append(f"amendment #{i} must state made_before_any_code=true (else file a new prereg)")
        if isinstance(a, dict) and not a.get("tag"):
            errors.append(f"amendment #{i} missing 'tag'")

    setup = data.get("setup")
    if isinstance(setup, dict) and any(k in setup for k in ("trials_per_cell", "trials", "shots")) and "seed" not in setup:
        errors.append("numeric study without 'setup.seed'")

    # LL-42 c / P2: a numeric two-arm comparison must justify its sample size (power) up front.
    if isinstance(setup, dict) and any(k in setup for k in ("trials_per_cell", "trials", "shots")):
        if not re.search(r"(?i)power|sample[_ -]?size|power_calc", json.dumps(data)):
            msg = "numeric study without a power / sample-size justification (run scripts/power_calc.py)"
            (errors if strict else warnings).append(msg)

        # LL-44 / P15: numeric study must specify input/sampling distribution quantitatively.
        dist_keys = ("input_distribution", "sampling_distribution", "transmitted_points", "sampling", "distribution")
        dist_vals = [setup[k] for k in dist_keys if setup.get(k)]
        if not dist_vals:
            msg = "numeric study without an input/sampling distribution in 'setup' (LL-44 / P15)"
            (errors if strict else warnings).append(msg)
        else:
            combined = json.dumps(dist_vals) + " " + json.dumps(amendments)
            if not re.search(
                r"(?i)\d|\[\s*-?\d|/\s*\d|sample_|uniform|gaussian|bernoulli|poisson|coset|binomial|normal",
                combined,
            ):
                warnings.append("input distribution should be quantitative/executable (function, formula, or proportions) — LL-44")

    def _items(x: Any) -> list[tuple[str, str]]:
        if isinstance(x, dict):
            return [(str(k), str(v)) for k, v in x.items()]
        if isinstance(x, list):
            return [(str(i), str(v)) for i, v in enumerate(x)]
        return [("-", str(x))] if x else []

    for k, v in _items(ncs):
        if CHANCE_RE.search(v):
            warnings.append(f"negative control {k}: threshold on a chance level (0.5) — add a margin or an exact test")
    for k, v in _items(hyps):
        if not NUMBER_RE.search(v):
            warnings.append(f"hypothesis {k}: no number/threshold — hard to falsify")
        if CHANCE_RE.search(v):
            warnings.append(f"hypothesis {k}: threshold on a chance level (0.5)")
    kc = str(data.get("kill_criterion") or data.get("stop_criterion") or "")
    if kc and not re.search(r"(?i)retract|stop|halt|abandon|arr[êe]t|r[ée]tract", kc):
        warnings.append("kill criterion does not say what is retracted/stopped")
    if "inversion" not in json.dumps(data).lower() and "negative result" not in json.dumps(data).lower():
        warnings.append("no statement on how unfavourable outcomes (inversions / negative results) are reported")
    return errors, warnings


def legacy_semantic_summary(files: list[Path]) -> dict[str, Any]:
    """Summarize canonical schema vs legacy-alias semantic coverage (never weakens lint)."""
    canonical_ok = 0
    invalid_json = 0
    alias_core_ok = 0  # id + hypotheses + negative controls + stop/kill criterion + tier/scope under legacy keys
    alias_missing: list[tuple[str, list[str]]] = []
    for f in files:
        errs, _ = lint(f, strict=False)
        if not errs:
            canonical_ok += 1
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            invalid_json += 1
            alias_missing.append((f.name, ["invalid_json"]))
            continue
        if not isinstance(d, dict):
            invalid_json += 1
            alias_missing.append((f.name, ["not_object"]))
            continue
        has_id = bool(d.get("id") or d.get("experiment_id") or d.get("prereg_id"))
        has_hyp = bool(d.get("hypotheses") or d.get("hypothesis") or d.get("predictions"))
        has_nc = bool(
            d.get("negative_controls")
            or d.get("negative_control")
            or d.get("mandatory_negative_controls")
            or (isinstance(d.get("controls"), dict) and d["controls"].get("negative_controls"))
        )
        has_kill = bool(d.get("kill_criterion") or d.get("stop_criterion") or d.get("kill_criteria") or d.get("stop_criteria"))
        has_tier = bool(
            _find(d, "tier")
            or d.get("tiers")
            or d.get("target_tier")
            or d.get("target_tiers")
            or d.get("epistemic_scope")
            or d.get("evidence_kind")
        )
        missing = [k for k, ok in (("id", has_id), ("hyp", has_hyp), ("nc", has_nc), ("kill", has_kill), ("tier", has_tier)) if not ok]
        if not missing:
            alias_core_ok += 1
        else:
            alias_missing.append((f.name, missing))
    return {
        "total": len(files),
        "canonical_ok": canonical_ok,
        "legacy_alias_core_ok": alias_core_ok,
        "invalid_json": invalid_json,
        "legacy_alias_missing": alias_missing,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", type=Path)
    ap.add_argument("--strict", action="store_true", help="exit 1 if any file has errors")
    ap.add_argument("--legacy-summary", action="store_true", help="print canonical vs legacy-alias semantic breakdown")
    args = ap.parse_args(argv)
    files = args.files or sorted((ROOT / "prereg").glob("*.json"))
    bad = 0
    for f in files:
        errs, warns = lint(f, strict=args.strict)
        status = "FAIL" if errs else ("WARN" if warns else "OK")
        print(f"[{status}] {f.name}")
        for e in errs:
            print(f"    error:   {e}")
        for w in warns:
            print(f"    warning: {w}")
        bad += bool(errs)
    if args.legacy_summary or (not args.files and len(files) > 1):
        sem = legacy_semantic_summary(files)
        print(
            f"summary: canonical_ok={sem['canonical_ok']}/{sem['total']} "
            f"legacy_alias_core_ok={sem['legacy_alias_core_ok']}/{sem['total']} "
            f"invalid_json={sem['invalid_json']}"
        )
        if args.legacy_summary:
            for name, missing in sem["legacy_alias_missing"]:
                print(f"    legacy-incomplete: {name}: {missing}")
    print(f"{len(files)} file(s), {bad} with errors")
    return 1 if (args.strict and bad) else 0


if __name__ == "__main__":
    sys.exit(main())
