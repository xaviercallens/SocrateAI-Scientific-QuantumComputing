#!/usr/bin/env python3
"""In-silico noise-realism study for the integer multiplier-free E8 soft decoder.

Pre-registered in ``prereg/EXT-NOISE-ROBUSTNESS-01.json`` (tags
``prereg/EXT-NOISE-ROBUSTNESS-01`` and ``prereg/EXT-NOISE-ROBUSTNESS-01-a1``).

Question answered: how does the E8 integer decoder compare with a Z^8 per-coordinate
rounding baseline of IDENTICAL point density (both lattices have determinant 1) when the
clean iid-Gaussian assumption is relaxed to common-mode drift, temporally correlated noise,
leakage-like outliers and neighbour crosstalk?

Everything here is emulation (pure Python 3 stdlib, seeded, deterministic). It is not a
hardware measurement. Results, including inversions where E8 is worse, are written to
``noise_robustness_receipt.json`` (+ ``.sha256``).

Usage:  python3 external_brief/noise_robustness_study.py [--trials N] [--quick]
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
SEED = 20261226
DEFAULT_TRIALS = 10000
DIM = 8


def _load_decoder() -> Callable[[tuple[int, ...]], tuple[tuple[int, ...], int]]:
    spec = importlib.util.spec_from_file_location("_repro", BRIEF_DIR / "reproduce_2_results.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("_repro", mod)
    spec.loader.exec_module(mod)
    return mod.decode_e8_multiplier_free


decode_e8_int = _load_decoder()


# ---------------------------------------------------------------------------
# Lattice sampling and decoders
# ---------------------------------------------------------------------------
def _even_sum_ints(rng: random.Random, lo: int, hi: int) -> list[int]:
    vals = [rng.randint(lo, hi) for _ in range(DIM - 1)]
    want_even = sum(vals) % 2 == 0
    choices = [v for v in range(lo, hi + 1) if (v % 2 == 0) == want_even]
    vals.append(rng.choice(choices))
    return vals


def sample_e8_point(rng: random.Random) -> list[float]:
    if rng.random() < 0.5:
        return [float(v) for v in _even_sum_ints(rng, -2, 2)]
    return [v + 0.5 for v in _even_sum_ints(rng, -2, 1)]


def sample_z8_point(rng: random.Random) -> list[float]:
    return [float(rng.randint(-2, 2)) for _ in range(DIM)]


def _round_half_up(v: float) -> int:
    return int(math.floor(v + 0.5))


def decode_z8(y: list[float]) -> list[float]:
    return [float(_round_half_up(v)) for v in y]


def decode_e8_int_from_float(y: list[float]) -> list[float]:
    """Integer S=4 decoder: quantise to units of 1/4 first, then decode with the verified core."""
    y4 = tuple(_round_half_up(4.0 * v) for v in y)
    coords, _ = decode_e8_int(y4)
    return [c / 4.0 for c in coords]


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


# ---------------------------------------------------------------------------
# Noise / channel models. Each returns the received vector y given the sent point x.
# ---------------------------------------------------------------------------
Channel = Callable[[random.Random, list[float]], list[float]]


def ch_iid(sigma: float) -> Channel:
    def f(rng: random.Random, x: list[float]) -> list[float]:
        return [x[i] + rng.gauss(0.0, sigma) for i in range(DIM)]

    return f


def ch_common_mode(delta: float, sigma: float) -> Channel:
    def f(rng: random.Random, x: list[float]) -> list[float]:
        return [x[i] + delta + rng.gauss(0.0, sigma) for i in range(DIM)]

    return f


def ch_random_direction(delta: float, sigma: float) -> Channel:
    """Offset of the same Euclidean norm as the common-mode one (delta * sqrt(8)), random direction."""
    norm = delta * math.sqrt(DIM)

    def f(rng: random.Random, x: list[float]) -> list[float]:
        g = [rng.gauss(0.0, 1.0) for _ in range(DIM)]
        s = math.sqrt(sum(v * v for v in g))
        return [x[i] + norm * g[i] / s + rng.gauss(0.0, sigma) for i in range(DIM)]

    return f


def ch_ar1(rho: float, sigma: float) -> Channel:
    inno = math.sqrt(max(0.0, 1.0 - rho * rho)) * sigma

    def f(rng: random.Random, x: list[float]) -> list[float]:
        n_prev = rng.gauss(0.0, sigma)
        y = [x[0] + n_prev]
        for i in range(1, DIM):
            n_prev = rho * n_prev + rng.gauss(0.0, inno)
            y.append(x[i] + n_prev)
        return y

    return f


def ch_leakage(p_leak: float, sigma: float) -> Channel:
    def f(rng: random.Random, x: list[float]) -> list[float]:
        y = []
        for i in range(DIM):
            v = x[i] + rng.gauss(0.0, sigma)
            if rng.random() < p_leak:
                v += rng.uniform(-1.5, 1.5)
            y.append(v)
        return y

    return f


def ch_crosstalk(eps: float, sigma: float) -> Channel:
    def f(rng: random.Random, x: list[float]) -> list[float]:
        y = []
        for i in range(DIM):
            left = x[i - 1] if i > 0 else 0.0
            right = x[i + 1] if i < DIM - 1 else 0.0
            y.append(x[i] + eps * (left + right) + rng.gauss(0.0, sigma))
        return y

    return f


# ---------------------------------------------------------------------------
# Statistics and cell runner
# ---------------------------------------------------------------------------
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


def run_cell(
    name: str,
    channel: Channel,
    trials: int,
    *,
    e8_decoder: Callable[[list[float]], list[float]] = decode_e8_int_from_float,
    z8_decoder: Callable[[list[float]], list[float]] = decode_z8,
) -> dict[str, Any]:
    """Run E8 and Z^8 on paired noise streams (same noise seed, independent constellations)."""
    rng_pts_e = random.Random(f"{SEED}:{name}:pts-e8")
    rng_pts_z = random.Random(f"{SEED}:{name}:pts-z8")
    rng_noise_e = random.Random(f"{SEED}:{name}:noise")
    rng_noise_z = random.Random(f"{SEED}:{name}:noise")
    err_e = err_z = 0
    energy_e = energy_z = 0.0
    for _ in range(trials):
        xe = sample_e8_point(rng_pts_e)
        xz = sample_z8_point(rng_pts_z)
        energy_e += sum(v * v for v in xe)
        energy_z += sum(v * v for v in xz)
        if e8_decoder(channel(rng_noise_e, xe)) != xe:
            err_e += 1
        if z8_decoder(channel(rng_noise_z, xz)) != xz:
            err_z += 1
    e = _ser_block(err_e, trials)
    z = _ser_block(err_z, trials)
    ratio = (z["ser"] / e["ser"]) if e["ser"] > 0 else None
    return {
        "cell": name,
        "e8": e,
        "z8": z,
        "ratio_z8_over_e8": ratio,
        "mean_energy": {"e8": energy_e / trials, "z8": energy_z / trials},
    }


def _intervals_disjoint_e8_better(cell: dict[str, Any]) -> bool:
    return cell["e8"]["wilson95"][1] < cell["z8"]["wilson95"][0]


# ---------------------------------------------------------------------------
# Study
# ---------------------------------------------------------------------------
def run_study(trials: int = DEFAULT_TRIALS) -> dict[str, Any]:
    cells: dict[str, dict[str, Any]] = {}

    def add(name: str, ch: Channel, **kw: Any) -> None:
        cells[name] = run_cell(name, ch, trials, **kw)

    for s in (0.15, 0.20, 0.25):
        add(f"H1_iid_sigma_{s:.2f}", ch_iid(s))
    for d in (0.05, 0.10, 0.15):
        add(f"H2_common_mode_delta_{d:.2f}", ch_common_mode(d, 0.15))
        add(f"H2_random_direction_delta_{d:.2f}", ch_random_direction(d, 0.15))
    for r in (0.0, 0.5, 0.9):
        add(f"H3_ar1_rho_{r:.1f}", ch_ar1(r, 0.20))
    for p in (0.01, 0.03):
        add(f"H4_leakage_p_{p:.2f}", ch_leakage(p, 0.15))
    for e in (0.02, 0.05):
        add(f"H5_crosstalk_eps_{e:.2f}", ch_crosstalk(e, 0.15))

    # H6: fixed-point fidelity (integer S=4 vs float nearest-point reference)
    h6 = run_cell("H6_float_reference", ch_iid(0.20), trials, e8_decoder=decode_e8_float_reference)
    h6_int = cells["H1_iid_sigma_0.20"]

    # Negative controls
    nc1 = run_cell("NC1_sigma_0", ch_iid(0.0), trials)
    nc2 = run_cell("NC2_sigma_0.60", ch_iid(0.60), trials)
    # NC-3: transmit Z^8 points, decode them with the E8 decoder
    rng_p = random.Random(f"{SEED}:NC3:pts")
    rng_n = random.Random(f"{SEED}:NC3:noise")
    ch = ch_iid(0.15)
    err = 0
    for _ in range(trials):
        x = sample_z8_point(rng_p)
        if decode_e8_int_from_float(ch(rng_n, x)) != x:
            err += 1
    nc3 = _ser_block(err, trials)

    controls = {
        "NC-1": {
            "passed": nc1["e8"]["errors"] == 0 and nc1["z8"]["errors"] == 0,
            "e8_errors": nc1["e8"]["errors"],
            "z8_errors": nc1["z8"]["errors"],
        },
        "NC-2": {
            "passed": nc2["e8"]["ser"] > 0.9
            and nc2["z8"]["ser"] > 0.9
            and 0.9 <= (nc2["ratio_z8_over_e8"] or 0.0) <= 1.1,
            "e8_ser": nc2["e8"]["ser"],
            "z8_ser": nc2["z8"]["ser"],
            "ratio": nc2["ratio_z8_over_e8"],
        },
        "NC-3": {"passed": nc3["ser"] >= 0.45, "e8_decoder_on_z8_points_ser": nc3["ser"]},
    }

    def ratio(n: str) -> float:
        r = cells[n]["ratio_z8_over_e8"]
        return float("inf") if r is None else r

    h1 = all(_intervals_disjoint_e8_better(cells[f"H1_iid_sigma_{s:.2f}"]) for s in (0.15, 0.20, 0.25))
    cm = [ratio(f"H2_common_mode_delta_{d:.2f}") for d in (0.05, 0.10, 0.15)]
    h2_monotone = cm[0] >= cm[1] >= cm[2]
    h2_inversion_at = [d for d, r in zip((0.05, 0.10, 0.15), cm) if r < 1.0]
    rd = [ratio(f"H2_random_direction_delta_{d:.2f}") for d in (0.05, 0.10, 0.15)]
    h2_random_milder = all(rd[i] >= cm[i] for i in range(3))
    ar = [ratio(f"H3_ar1_rho_{r:.1f}") for r in (0.0, 0.5, 0.9)]
    h3 = ar[0] >= ar[1] >= ar[2]
    h4 = all(cells[f"H4_leakage_p_{p:.2f}"]["e8"]["ser"] <= cells[f"H4_leakage_p_{p:.2f}"]["z8"]["ser"] for p in (0.01, 0.03))
    h5 = all(cells[f"H5_crosstalk_eps_{e:.2f}"]["e8"]["ser"] <= cells[f"H5_crosstalk_eps_{e:.2f}"]["z8"]["ser"] for e in (0.02, 0.05))
    h6_gap = abs(h6_int["e8"]["ser"] - h6["e8"]["ser"])

    # Exploratory, NOT pre-registered (added after H-6 failed): infinite-resolution E8 reference
    # at the H-1 noise levels, to separate the lattice gain from the S=4 input-quantisation cost.
    exploratory = {
        f"float_reference_iid_sigma_{s:.2f}": run_cell(
            f"EXPL_float_iid_{s:.2f}", ch_iid(s), trials, e8_decoder=decode_e8_float_reference
        )
        for s in (0.15, 0.20, 0.25)
    }
    # Consistency check: integer core == float reference when both see the same quantised input.
    rng_c = random.Random(f"{SEED}:consistency")
    mismatches = 0
    n_c = min(trials, 3000)
    for _ in range(n_c):
        x = sample_e8_point(rng_c)
        y = [x[i] + rng_c.gauss(0.0, 0.20) for i in range(DIM)]
        yq = [_round_half_up(4.0 * v) / 4.0 for v in y]
        if decode_e8_int_from_float(y) != decode_e8_float_reference(yq):
            mismatches += 1

    def _quantised_ref(scale: int) -> Callable[[list[float]], list[float]]:
        return lambda y: decode_e8_float_reference([_round_half_up(scale * v) / scale for v in y])

    quant_sweep = {
        f"S_{sc}": run_cell(f"EXPL_quant_S{sc}", ch_iid(0.20), trials, e8_decoder=_quantised_ref(sc))
        for sc in (4, 8, 16)
    }

    hypotheses = {
        "H-1": {"supported": h1, "criterion": "E8 Wilson upper < Z8 Wilson lower at sigma 0.15/0.20/0.25"},
        "H-2": {
            "monotone_decrease_supported": h2_monotone,
            "inversion_observed_at_delta": h2_inversion_at,
            "random_direction_milder_than_common_mode": h2_random_milder,
            "common_mode_ratios": cm,
            "random_direction_ratios": rd,
        },
        "H-3": {"supported": h3, "ratios_rho_0_0.5_0.9": ar},
        "H-4": {"supported": h4},
        "H-5": {"supported": h5, "note": "signal-dependent distortion; constellation energies reported per cell"},
        "H-6": {"supported": h6_gap <= 0.005, "abs_ser_gap": h6_gap},
    }

    receipt = {
        "schema": "external_noise_robustness_receipt/1.0",
        "prereg": ["prereg/EXT-NOISE-ROBUSTNESS-01", "prereg/EXT-NOISE-ROBUSTNESS-01-a1"],
        "tier": "N (proposed, awaiting review) - in-silico emulation only",
        "seed": SEED,
        "trials_per_cell": trials,
        "negative_controls": controls,
        "negative_controls_all_passed": all(v["passed"] for v in controls.values()),
        "hypotheses": hypotheses,
        "cells": cells,
        "h6_float_reference_cell": h6,
        "exploratory_not_preregistered": {
            "note": "Added after H-6 did not hold; separates the lattice gain from the S=4 input-quantisation cost.",
            "float_reference_cells": exploratory,
            "quantisation_scale_sweep_sigma_0.20_float_reference_on_quantised_input": quant_sweep,
            "int_vs_float_on_same_quantised_input": {"trials": n_c, "mismatches": mismatches},
        },
        "limits": "Per-lattice-point error rate at equal density in a synthetic channel; not a logical error rate, not a hardware measurement.",
    }
    return receipt


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=DEFAULT_TRIALS)
    ap.add_argument("--quick", action="store_true", help="2000 trials, do not write receipt")
    args = ap.parse_args(argv)
    trials = 2000 if args.quick else args.trials
    receipt = run_study(trials)
    if not receipt["negative_controls_all_passed"]:
        print(json.dumps(receipt["negative_controls"], indent=2))
        print("NEGATIVE CONTROL FAILURE: stop and log in LL.md", file=sys.stderr)
        return 2
    if args.quick:
        print(json.dumps(receipt["hypotheses"], indent=2))
        return 0
    raw = json.dumps(receipt, indent=2, sort_keys=True) + "\n"
    out = BRIEF_DIR / "noise_robustness_receipt.json"
    out.write_text(raw, encoding="utf-8")
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    (BRIEF_DIR / "noise_robustness_receipt.sha256").write_text(f"{digest}  {out.name}\n", encoding="utf-8")
    print(json.dumps({"status": "done", "receipt_sha256": digest, "hypotheses": receipt["hypotheses"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
