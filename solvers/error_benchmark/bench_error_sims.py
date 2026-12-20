#!/usr/bin/env python3
"""QC-W23/W25 error-simulation benchmark (pure stdlib, CPU). See prereg/QC-W23-ERROR-SIM-BENCH.json & QC-W25.

Includes ScaLER-style stratified fault-weight estimation (Ye & Palsberg 2026, arXiv:2602.04921v1, Eqs. 2-4):
P_L = sum_{w=t+1..d} P_L^w * comb(d, w) * p^w * (1-p)^(d-w), eliminating false-zero sampling at low p.
Tier N, proposed (awaiting review). Validates simulator machinery and exponent structure, not physical constants.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cat_noise_models"))
import cat_noise_models as M  # noqa: E402

SEED, SHOTS = 20261219, 100000


def exact_tail(d: int, p: float) -> float:
    if d < 1 or not math.isfinite(p) or not (0.0 <= p <= 1.0):
        raise ValueError("invalid d or p")
    return sum(math.comb(d, k) * (p ** k) * ((1.0 - p) ** (d - k)) for k in range((d + 1) // 2, d + 1))


def mc_ler(d: int, p: float, shots: int, rng: random.Random, decoder: str = "majority") -> float:
    if d < 1 or shots < 1 or not math.isfinite(p) or not (0.0 <= p <= 1.0):
        raise ValueError("invalid args")
    if decoder not in ("majority", "first_bit"):
        raise ValueError(f"unknown decoder: {decoder}")
    err = 0
    for _ in range(shots):
        bits = [rng.random() < p for _ in range(d)]
        out = (sum(bits) * 2 > d) if decoder == "majority" else bits[0]
        err += int(out)
    return err / shots


def stratified_rep_ler(d: int, p: float, decoder: str = "majority") -> tuple[float, dict[int, float]]:
    """Exact stratified fault-weight decomposition P_L = sum_w P_L^w * Binom(d, w, p) (arXiv:2602.04921v1 Eq. 3)."""
    if d < 1 or not math.isfinite(p) or not (0.0 <= p <= 1.0):
        raise ValueError("invalid d or p")
    if decoder not in ("majority", "first_bit"):
        raise ValueError(f"unknown decoder: {decoder}")
    t = (d - 1) // 2
    per_weight: dict[int, float] = {}
    total = 0.0
    for w in range(d + 1):
        pw_binom = math.comb(d, w) * (p ** w) * ((1.0 - p) ** (d - w))
        pl_w = (0.0 if w <= t else 1.0) if decoder == "majority" else (w / d)
        per_weight[w] = pl_w
        total += pl_w * pw_binom
    return total, per_weight


def stratified_mc_ler(
    d: int,
    p: float,
    shots_per_weight: int,
    rng: random.Random,
    decoder: str = "majority",
) -> tuple[float, dict[int, float]]:
    """Stratified Monte-Carlo fault injection over weight strata w in 1..d (Ye & Palsberg 2026)."""
    if d < 1 or shots_per_weight < 1 or not math.isfinite(p) or not (0.0 <= p <= 1.0):
        raise ValueError("invalid args")
    if decoder not in ("majority", "first_bit"):
        raise ValueError(f"unknown decoder: {decoder}")
    t = (d - 1) // 2
    per_weight: dict[int, float] = {0: 0.0}
    total = 0.0
    indices = list(range(d))
    for w in range(1, d + 1):
        if decoder == "majority" and w <= t:
            pl_w = 0.0
        else:
            errs = 0
            for _ in range(shots_per_weight):
                flipped = rng.sample(indices, w)
                out = (w * 2 > d) if decoder == "majority" else (0 in flipped)
                errs += int(out)
            pl_w = errs / shots_per_weight
        per_weight[w] = pl_w
        total += pl_w * math.comb(d, w) * (p ** w) * ((1.0 - p) ** (d - w))
    return total, per_weight


def zscore(ler_mc: float, ler_ex: float, shots: int) -> float:
    if shots < 1:
        raise ValueError("shots must be >= 1")
    var = max(ler_ex * (1.0 - ler_ex), 1e-12) / shots
    return (ler_mc - ler_ex) / math.sqrt(var)


def slope(xs: list[float], ys: list[float]) -> float:
    if len(xs) < 2 or len(xs) != len(ys):
        raise ValueError("need at least 2 matching points")
    lx, ly = [math.log(x) for x in xs], [math.log(y) for y in ys]
    mx, my = sum(lx) / len(lx), sum(ly) / len(ly)
    denom = sum((a - mx) ** 2 for a in lx)
    if denom == 0.0:
        raise ValueError("degenerate x values")
    return sum((a - mx) * (b - my) for a, b in zip(lx, ly)) / denom


def run(shots: int = SHOTS, seed: int = SEED) -> dict[str, Any]:
    rng = random.Random(seed)
    out: dict[str, Any] = {
        "seed": seed,
        "shots": shots,
        "prereg": "QC-W23-ERROR-SIM-BENCH",
        "tier": "N (proposed, awaiting review)",
    }
    # H-A and NC-A
    points_a, nc_a = [], []
    for d in (3, 5, 7):
        for p in (0.02, 0.05, 0.1, 0.2):
            ex = exact_tail(d, p)
            m = mc_ler(d, p, shots, rng)
            z = zscore(m, ex, shots)
            nc = mc_ler(d, p, shots, rng, decoder="first_bit")
            znc = zscore(nc, ex, shots)
            points_a.append({"d": d, "p": p, "exact": ex, "mc": m, "z": round(z, 3)})
            nc_a.append({
                "d": d,
                "p": p,
                "z_first_bit": round(znc, 2),
                "differs_by_5sigma": abs(p - ex) > 5 * math.sqrt(ex * (1.0 - ex) / shots),
            })
    out["H_A"] = {
        "points": points_a,
        "max_abs_z": max(abs(r["z"]) for r in points_a),
        "passed": all(abs(r["z"]) < 4 for r in points_a),
    }
    must = [r for r in nc_a if r["differs_by_5sigma"]]
    out["NC_A"] = {
        "points": nc_a,
        "rejected_where_required": all(abs(r["z_first_bit"]) > 5 for r in must),
        "n_required": len(must),
    }
    # H-B and NC-B
    points_b = []
    for d in (3, 5):
        ps_small = [1e-3, 2e-3]
        ex_small = slope(ps_small, [exact_tail(d, p) for p in ps_small])
        ps_mid = [0.04, 0.06, 0.08, 0.12]
        ex_mid = slope(ps_mid, [exact_tail(d, p) for p in ps_mid])
        mc_mid = slope(ps_mid, [mc_ler(d, p, shots, rng) for p in ps_mid])
        points_b.append({
            "d": d,
            "model_exponent": (d + 1) // 2,
            "exact_small_p_slope": round(ex_small, 4),
            "exact_mid_slope": round(ex_mid, 4),
            "mc_mid_slope": round(mc_mid, 4),
            "ok_small": abs(ex_small - (d + 1) // 2) < 0.05,
            "ok_mc": abs(mc_mid - ex_mid) < 0.25,
            "nc_wrong_exponent_d_rejected": abs(ex_small - d) >= 0.05,
        })
    out["H_B"] = {
        "points": points_b,
        "passed": all(r["ok_small"] and r["ok_mc"] for r in points_b),
        "NC_B_rejected": all(r["nc_wrong_exponent_d_rejected"] for r in points_b),
    }
    # H-C
    viol, n_pts = 0, 0
    for d in (3, 5, 9, 15):
        for a2 in (4.0, 8.0):
            prev: float | None = None
            for k in (1e-6, 1e-5, 1e-4, 1e-3, 1e-2):
                v = M.rep_cat_ler_2302_06639(d, a2, k)
                n_pts += 1
                if v is None:
                    prev = float("inf")
                    continue
                if prev is not None and (prev == float("inf") or v < prev):
                    viol += 1
                prev = v
    thr_none = M.rep_cat_ler_2302_06639(5, 8.0, 0.013 / (8.0 ** 0.86) * 1.0001) is None
    out["H_C"] = {
        "points": n_pts,
        "monotonicity_violations": viol,
        "returns_none_at_threshold": thr_none,
        "passed": viol == 0 and thr_none,
    }
    # informational spread across profiles (not a test)
    prof = M.load_profiles()
    spread: dict[str, Any] = {}
    for name, v in prof.items():
        if name.startswith("_"):
            continue
        ks = v["k1_k2"] if isinstance(v["k1_k2"], list) else [v["k1_k2"]]
        spread[name] = {
            "unsourced": "UNSOURCED" in v["source"],
            "ref_ler_d15_alpha2_8": [M.rep_cat_ler_2302_06639(15, 8.0, k) for k in ks],
        }
    out["informational_profile_spread"] = spread
    out["all_passed"] = (
        out["H_A"]["passed"]
        and out["NC_A"]["rejected_where_required"]
        and out["H_B"]["passed"]
        and out["H_B"]["NC_B_rejected"]
        and out["H_C"]["passed"]
    )
    return out


def main(out_path: Path | None = None, shots: int = SHOTS) -> int:
    r = run(shots=shots)
    path = out_path or (HERE / "out_error_sim_bench.json")
    path.write_text(json.dumps(r, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    path.with_suffix(".sha256").write_text(hashlib.sha256(path.read_bytes()).hexdigest() + "\n", encoding="utf-8")
    print(
        json.dumps({"all_passed": r["all_passed"]}),
        "max|z|=", r["H_A"]["max_abs_z"],
        "H_B", r["H_B"]["passed"], r["H_B"]["NC_B_rejected"],
        "H_C", r["H_C"]["passed"],
        "NC_A", r["NC_A"]["rejected_where_required"], r["NC_A"]["n_required"],
    )
    return 0 if r["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
