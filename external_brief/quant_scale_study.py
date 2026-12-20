#!/usr/bin/env python3
"""In-silico input-quantisation scale study for the E8 soft decoder.

Pre-registered in ``prereg/EXT-QUANT-SCALE-01.json`` (tags
``prereg/EXT-QUANT-SCALE-01`` and ``prereg/EXT-QUANT-SCALE-01-a1``).

Question answered: how much of the lattice gain of E8 over an equal-density
Z^8 rounding baseline is lost on the fixed input grid 1/S for S in {4, 8, 16},
compared with a floating-point nearest-E8-point reference?

Per amendment a1, every cell is executed under BOTH transmitted-point
conventions:
  (i)  ``coset_50_50`` (seed 20261227): identical to EXT-NOISE-ROBUSTNESS-01
       (50% D8 via parity-adjusted draw in [-2, 2]^8, 50% D8+1/2 in [-1.5, 1.5]^8).
  (ii) ``uniform_lattice_box`` (seed 20261228): exact uniform over all 228,081
       E8 lattice points in [-2, 2]^8 (195,313 in D8, 32,768 in D8+1/2).

Pure Python 3 standard library, seeded, deterministic. Emulation only — not an
RTL change and not a hardware measurement. All outcomes, including negative
results, are written to ``quant_scale_receipt.json`` (+ ``.sha256``).

Usage:
    python3 external_brief/quant_scale_study.py [--trials N] [--quick]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import random
import sys
from pathlib import Path
from typing import Any, Callable

BRIEF_DIR = Path(__file__).resolve().parent
DIM = 8
DEFAULT_TRIALS = 20000
SCALES = (4, 8, 16)

# Exact E8 lattice point counts inside [-2, 2]^8:
#   D8:      integer coordinates in {-2,-1,0,1,2} with even sum -> (5^8 + 1) / 2 = 195313
#   D8+1/2:  half-integer coordinates in {-1.5,-0.5,0.5,1.5} with even sum -> (4^8) / 2 = 32768
N_D8_BOX = (5**DIM + 1) // 2
N_D8_HALF_BOX = (4**DIM) // 2
N_E8_BOX_TOTAL = N_D8_BOX + N_D8_HALF_BOX

CONVENTIONS: tuple[tuple[str, int], ...] = (
    ("coset_50_50", 20261227),
    ("uniform_lattice_box", 20261228),
)


def _load_integer_decoder() -> Callable[[tuple[int, ...]], tuple[tuple[int, ...], int]]:
    spec = importlib.util.spec_from_file_location("_repro_qs", BRIEF_DIR / "reproduce_2_results.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("_repro_qs", mod)
    spec.loader.exec_module(mod)
    return mod.decode_e8_multiplier_free


decode_e8_int = _load_integer_decoder()


# ---------------------------------------------------------------------------
# Samplers
# ---------------------------------------------------------------------------
def _even_sum_ints(rng: random.Random, lo: int, hi: int) -> list[int]:
    """Parity-adjusted coset draw identical to EXT-NOISE-ROBUSTNESS-01."""
    vals = [rng.randint(lo, hi) for _ in range(DIM - 1)]
    want_even = sum(vals) % 2 == 0
    choices = [v for v in range(lo, hi + 1) if (v % 2 == 0) == want_even]
    vals.append(rng.choice(choices))
    return vals


def sample_e8_coset_50_50(rng: random.Random) -> tuple[list[float], str]:
    """50/50 coset mix matching noise_robustness_study.sample_e8_point."""
    if rng.random() < 0.5:
        return [float(v) for v in _even_sum_ints(rng, -2, 2)], "D8"
    return [v + 0.5 for v in _even_sum_ints(rng, -2, 1)], "D8_half"


def sample_e8_uniform_box(rng: random.Random) -> tuple[list[float], str]:
    """Exact uniform sampler over all 228,081 E8 lattice points in [-2, 2]^8."""
    if rng.randrange(N_E8_BOX_TOTAL) < N_D8_BOX:
        while True:
            vals = [rng.randint(-2, 2) for _ in range(DIM)]
            if sum(vals) % 2 == 0:
                return [float(v) for v in vals], "D8"
    while True:
        vals = [rng.randint(-2, 1) for _ in range(DIM)]
        if sum(vals) % 2 == 0:
            return [v + 0.5 for v in vals], "D8_half"


def sample_z8_uniform_box(rng: random.Random) -> list[float]:
    return [float(rng.randint(-2, 2)) for _ in range(DIM)]


# ---------------------------------------------------------------------------
# Decoders and statistics
# ---------------------------------------------------------------------------
def _round_half_up(v: float) -> int:
    return int(math.floor(v + 0.5))


def decode_z8(y: list[float]) -> list[float]:
    return [float(_round_half_up(v)) for v in y]


def _nearest_d8_float(y: list[float]) -> list[float]:
    c = [float(_round_half_up(v)) for v in y]
    if int(sum(c)) % 2 != 0:
        worst = max(range(DIM), key=lambda i: abs(y[i] - c[i]))
        c[worst] += 1.0 if y[worst] >= c[worst] else -1.0
    return c


def decode_e8_float_reference(y: list[float]) -> list[float]:
    a = _nearest_d8_float(y)
    b_shift = _nearest_d8_float([v - 0.5 for v in y])
    b = [v + 0.5 for v in b_shift]
    da = sum((y[i] - a[i]) ** 2 for i in range(DIM))
    db = sum((y[i] - b[i]) ** 2 for i in range(DIM))
    return a if da <= db else b


def decode_e8_quantised(y: list[float], scale: int) -> list[float]:
    """Nearest E8 point on inputs quantised to the grid 1/scale."""
    yq = [_round_half_up(scale * v) / scale for v in y]
    return decode_e8_float_reference(yq)


def decode_e8_int_from_float(y: list[float]) -> list[float]:
    """Verified S=4 multiplier-free integer core wrapper."""
    y4 = tuple(_round_half_up(4.0 * v) for v in y)
    coords, _ = decode_e8_int(y4)
    return [c / 4.0 for c in coords]


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    den = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


def _ser_block(errors: int, n: int) -> dict[str, Any]:
    lo, hi = wilson(errors, n)
    return {"errors": errors, "trials": n, "ser": errors / n, "wilson95": [lo, hi]}


def _sampler_for(convention: str) -> Callable[[random.Random], tuple[list[float], str]]:
    if convention == "coset_50_50":
        return sample_e8_coset_50_50
    if convention == "uniform_lattice_box":
        return sample_e8_uniform_box
    raise ValueError(f"Unknown sampling convention: {convention}")


def run_cell(
    convention: str,
    seed: int,
    sigma: float,
    trials: int,
    *,
    name: str | None = None,
    check_s4_int_trials: int = 5000,
) -> dict[str, Any]:
    """Run Z^8, float E8, and quantised E8 (S=4,8,16) on paired iid Gaussian noise."""
    cell_name = name or f"{convention}_sigma_{sigma:.2f}"
    sample_e8 = _sampler_for(convention)
    rng_pts_e = random.Random(f"{seed}:{cell_name}:pts-e8")
    rng_pts_z = random.Random(f"{seed}:{cell_name}:pts-z8")
    rng_noise = random.Random(f"{seed}:{cell_name}:noise")

    keys = ("z8", "e8_float", "e8_S4", "e8_S8", "e8_S16")
    errors = {k: 0 for k in keys}
    coset_counts = {"D8": 0, "D8_half": 0}
    coset_errors: dict[str, dict[str, int]] = {
        "D8": {k: 0 for k in ("e8_float", "e8_S4", "e8_S8", "e8_S16")},
        "D8_half": {k: 0 for k in ("e8_float", "e8_S4", "e8_S8", "e8_S16")},
    }
    int_check_n = min(trials, check_s4_int_trials)
    s4_int_mismatches = 0

    for t in range(trials):
        xe, coset = sample_e8(rng_pts_e)
        xz = sample_z8_uniform_box(rng_pts_z)
        coset_counts[coset] += 1
        noise = [rng_noise.gauss(0.0, sigma) for _ in range(DIM)]
        ye = [xe[i] + noise[i] for i in range(DIM)]
        yz = [xz[i] + noise[i] for i in range(DIM)]

        if decode_z8(yz) != xz:
            errors["z8"] += 1

        if decode_e8_float_reference(ye) != xe:
            errors["e8_float"] += 1
            coset_errors[coset]["e8_float"] += 1

        for sc in SCALES:
            dec = decode_e8_quantised(ye, sc)
            k = f"e8_S{sc}"
            if dec != xe:
                errors[k] += 1
                coset_errors[coset][k] += 1
            if sc == 4 and t < int_check_n:
                if decode_e8_int_from_float(ye) != dec:
                    s4_int_mismatches += 1

    z_blk = _ser_block(errors["z8"], trials)
    decoders: dict[str, Any] = {"z8": z_blk}
    for k in ("e8_float", "e8_S4", "e8_S8", "e8_S16"):
        blk = _ser_block(errors[k], trials)
        blk["ratio_z8_over_e8"] = (z_blk["ser"] / blk["ser"]) if blk["ser"] > 0 else None
        decoders[k] = blk

    per_coset = {
        c: {
            "count": coset_counts[c],
            "decoders": {k: _ser_block(coset_errors[c][k], coset_counts[c]) for k in ("e8_float", "e8_S4", "e8_S8", "e8_S16")},
        }
        for c in ("D8", "D8_half")
    }

    return {
        "cell": cell_name,
        "convention": convention,
        "seed": seed,
        "sigma": sigma,
        "trials": trials,
        "decoders": decoders,
        "coset_counts": coset_counts,
        "per_coset": per_coset,
        "s4_int_vs_quant_ref": {"trials_checked": int_check_n, "mismatches": s4_int_mismatches},
    }


def _evaluate_convention(cells: dict[str, Any]) -> dict[str, Any]:
    c20 = cells["sigma_0.20"]["decoders"]
    c25 = cells["sigma_0.25"]["decoders"]
    nc1 = cells["NC1_sigma_0.00"]["decoders"]
    nc2 = cells["NC2_sigma_0.60"]["decoders"]

    def _ratio(blk: dict[str, Any]) -> float:
        r = blk["ratio_z8_over_e8"]
        return float("inf") if r is None else float(r)

    controls = {
        "NC-1": {
            "passed": all(nc1[k]["errors"] == 0 for k in ("z8", "e8_float", "e8_S4", "e8_S8", "e8_S16")),
            "errors": {k: nc1[k]["errors"] for k in ("z8", "e8_float", "e8_S4", "e8_S8", "e8_S16")},
        },
        "NC-2": {
            "passed": nc2["z8"]["ser"] > 0.9
            and all(
                nc2[k]["ser"] > 0.9 and 0.9 <= _ratio(nc2[k]) <= 1.1
                for k in ("e8_float", "e8_S4", "e8_S8", "e8_S16")
            ),
            "z8_ser": nc2["z8"]["ser"],
            "e8_ser": {k: nc2[k]["ser"] for k in ("e8_float", "e8_S4", "e8_S8", "e8_S16")},
            "ratios": {k: nc2[k]["ratio_z8_over_e8"] for k in ("e8_float", "e8_S4", "e8_S8", "e8_S16")},
        },
        "NC-3": {
            "passed": 0.0233 <= c20["e8_float"]["ser"] <= 0.0333,
            "e8_float_sigma_0.20_ser": c20["e8_float"]["ser"],
            "window": [0.0233, 0.0333],
        },
    }

    s4_s16_diff = c20["e8_S4"]["ser"] - c20["e8_S16"]["ser"]
    s4_s16_disjoint = c20["e8_S16"]["wilson95"][1] < c20["e8_S4"]["wilson95"][0]
    s4_s8_diff = c20["e8_S4"]["ser"] - c20["e8_S8"]["ser"]
    s8_s16_diff = c20["e8_S8"]["ser"] - c20["e8_S16"]["ser"]

    hypotheses = {
        "H-Q1": {
            "supported": s4_s16_diff >= 0.02 and s4_s16_disjoint,
            "ser_s4_minus_s16": s4_s16_diff,
            "wilson_disjoint": s4_s16_disjoint,
        },
        "H-Q2": {
            "supported": _ratio(c20["e8_S16"]) >= 2.5,
            "ratio_z8_over_s16_sigma_0.20": c20["e8_S16"]["ratio_z8_over_e8"],
        },
        "H-Q3": {
            "supported": c20["e8_S4"]["ser"] >= c20["e8_S8"]["ser"] >= c20["e8_S16"]["ser"] and s4_s8_diff > 0.01,
            "ser_s4_s8_s16": [c20["e8_S4"]["ser"], c20["e8_S8"]["ser"], c20["e8_S16"]["ser"]],
            "ser_s4_minus_s8": s4_s8_diff,
            "ser_s8_minus_s16": s8_s16_diff,
        },
        "H-Q4": {
            "supported": _ratio(c25["e8_S16"]) >= 1.3,
            "ratio_z8_over_s16_sigma_0.25": c25["e8_S16"]["ratio_z8_over_e8"],
        },
    }

    descriptive = {
        "note": "Not powered as a hypothesis in prereg/EXT-QUANT-SCALE-01.json; reported descriptively only.",
        "float_vs_s16_gap_sigma_0.20": c20["e8_S16"]["ser"] - c20["e8_float"]["ser"],
        "float_vs_s16_gap_sigma_0.25": c25["e8_S16"]["ser"] - c25["e8_float"]["ser"],
    }
    return {
        "negative_controls": controls,
        "negative_controls_all_passed": all(v["passed"] for v in controls.values()),
        "hypotheses": hypotheses,
        "descriptive_not_powered": descriptive,
    }


def run_study(trials: int = DEFAULT_TRIALS) -> dict[str, Any]:
    by_convention: dict[str, Any] = {}
    for conv, seed in CONVENTIONS:
        cells = {
            "sigma_0.20": run_cell(conv, seed, 0.20, trials, name=f"{conv}_sigma_0.20"),
            "sigma_0.25": run_cell(conv, seed, 0.25, trials, name=f"{conv}_sigma_0.25"),
            "NC1_sigma_0.00": run_cell(conv, seed, 0.0, trials, name=f"{conv}_NC1_sigma_0.00"),
            "NC2_sigma_0.60": run_cell(conv, seed, 0.60, trials, name=f"{conv}_NC2_sigma_0.60"),
        }
        ev = _evaluate_convention(cells)
        by_convention[conv] = {"seed": seed, "cells": cells, **ev}

    all_nc_ok = all(by_convention[c]["negative_controls_all_passed"] for c, _ in CONVENTIONS)
    hyp_overall = {
        h: {
            "supported": all(by_convention[c]["hypotheses"][h]["supported"] for c, _ in CONVENTIONS),
            "coset_50_50": by_convention["coset_50_50"]["hypotheses"][h]["supported"],
            "uniform_lattice_box": by_convention["uniform_lattice_box"]["hypotheses"][h]["supported"],
        }
        for h in ("H-Q1", "H-Q2", "H-Q3", "H-Q4")
    }
    nc_overall = {
        nc: {
            "passed": all(by_convention[c]["negative_controls"][nc]["passed"] for c, _ in CONVENTIONS),
            "coset_50_50": by_convention["coset_50_50"]["negative_controls"][nc]["passed"],
            "uniform_lattice_box": by_convention["uniform_lattice_box"]["negative_controls"][nc]["passed"],
        }
        for nc in ("NC-1", "NC-2", "NC-3")
    }

    return {
        "schema": "external_quant_scale_receipt/1.0",
        "prereg": ["prereg/EXT-QUANT-SCALE-01", "prereg/EXT-QUANT-SCALE-01-a1"],
        "tier": "N (proposed, awaiting review) - software emulation only, no RTL, no hardware",
        "trials_per_cell": trials,
        "scales_tested": list(SCALES),
        "box_counts_exact": {"D8": N_D8_BOX, "D8_half": N_D8_HALF_BOX, "total": N_E8_BOX_TOTAL},
        "conventions": by_convention,
        "negative_controls": nc_overall,
        "negative_controls_all_passed": all_nc_ok,
        "hypotheses": hyp_overall,
        "limits": (
            "Software emulation of an iid Gaussian channel only. Does not measure RTL area/latency of a wider input, "
            "nor real I/Q traces, drift, leakage, or correlated noise. Per-lattice-point SER at equal density, "
            "not a logical error rate of a code."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=DEFAULT_TRIALS)
    ap.add_argument("--quick", action="store_true", help="2000 trials per cell, do not write receipt")
    args = ap.parse_args(argv)
    trials = 2000 if args.quick else args.trials
    receipt = run_study(trials)
    if not receipt["negative_controls_all_passed"]:
        print(json.dumps(receipt["negative_controls"], indent=2), file=sys.stderr)
        print("NEGATIVE CONTROL FAILURE: stop and log in LL.md", file=sys.stderr)
        return 2
    if args.quick:
        print(json.dumps({"hypotheses": receipt["hypotheses"], "negative_controls": receipt["negative_controls"]}, indent=2))
        return 0
    raw = json.dumps(receipt, indent=2, sort_keys=True) + "\n"
    out = BRIEF_DIR / "quant_scale_receipt.json"
    out.write_text(raw, encoding="utf-8")
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    (BRIEF_DIR / "quant_scale_receipt.sha256").write_text(f"{digest}  {out.name}\n", encoding="utf-8")
    print(json.dumps({"status": "done", "receipt_sha256": digest, "hypotheses": receipt["hypotheses"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
