#!/usr/bin/env python3
"""Independent second-path verifier for EXT-QUANT-SCALE-01 (T1-Verifier).

Written strictly from prereg/EXT-QUANT-SCALE-01.json (incl. amendment a1)
WITHOUT reading external_brief/quant_scale_study.py or
external_brief/quant_scale_receipt.json.

Properties:
- Pure Python 3 standard library.
- Different seeds from producer:
    coset_50_50:         88031415
    uniform_lattice_box: 99031415
- 30,000 trials per cell (producer used 20,000).
- Independent Conway-Sloane nearest-E8-point decoder from E8 = D8 U (D8 + 1/2).
- Exact enumeration check of E8 ∩ [-2, 2]^8 counts (195313, 32768, 228081).
- Exact uniform rejection sampling for uniform_lattice_box and 50/50 coset mix.
- Black-box cross-check of external_brief/reproduce_2_results.py::decode_e8_multiplier_free
  on S=4 quantised inputs (reporting exact-point, strict-distance, and validity checks).
"""

from __future__ import annotations

import hashlib
import importlib.util
import itertools
import json
import math
import pathlib
import random
import sys
import time
from typing import Dict, List, Tuple

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT_JSON = REPO_ROOT / "verification" / "ext_quant_scale_verifier_receipt.json"
OUT_SHA = REPO_ROOT / "verification" / "ext_quant_scale_verifier_receipt.sha256"

SEEDS: Dict[str, int] = {
    "coset_50_50": 88031415,
    "uniform_lattice_box": 99031415,
}
TRIALS_PER_CELL = 30000
SIGMAS = (0.0, 0.20, 0.25, 0.60)
SCALES = (4, 8, 16)
Z95 = 1.959963984540054

# Bounding boxes for E8 ∩ [-2, 2]^8
D8_COORDS = (-2, -1, 0, 1, 2)           # 5^8 = 390625
D8H_COORDS_2X = (-3, -1, 1, 3)          # 4^8 = 65536 (values are c / 2.0)
BOX_D8_SIZE = len(D8_COORDS) ** 8
BOX_D8H_SIZE = len(D8H_COORDS_2X) ** 8
BOX_UNION_SIZE = BOX_D8_SIZE + BOX_D8H_SIZE


def enumerate_e8_box_counts() -> Dict[str, int]:
    """Exhaustively enumerate E8 ∩ [-2, 2]^8 to verify exact counts."""
    n_d8 = 0
    for vec in itertools.product(D8_COORDS, repeat=8):
        if (sum(vec) & 1) == 0:
            n_d8 += 1
    n_d8h = 0
    for vec2 in itertools.product(D8H_COORDS_2X, repeat=8):
        # sum(vec2 / 2) is an even integer <=> sum(vec2) % 4 == 0
        if (sum(vec2) & 3) == 0:
            n_d8h += 1
    return {
        "N_D8": n_d8,
        "N_D8_half": n_d8h,
        "total": n_d8 + n_d8h,
        "box_D8_size": BOX_D8_SIZE,
        "box_D8_half_size": BOX_D8H_SIZE,
        "box_union_size": BOX_UNION_SIZE,
        "frac_D8": n_d8 / (n_d8 + n_d8h),
        "frac_D8_half": n_d8h / (n_d8 + n_d8h),
    }


def sample_d8_box(rng: random.Random) -> Tuple[float, ...]:
    """Exact uniform rejection sample from D8 ∩ [-2, 2]^8."""
    while True:
        v = tuple(rng.choice(D8_COORDS) for _ in range(8))
        if (sum(v) & 1) == 0:
            return tuple(float(c) for c in v)


def sample_d8h_box(rng: random.Random) -> Tuple[float, ...]:
    """Exact uniform rejection sample from (D8 + 1/2) ∩ [-2, 2]^8."""
    while True:
        v2 = tuple(rng.choice(D8H_COORDS_2X) for _ in range(8))
        if (sum(v2) & 3) == 0:
            return tuple(0.5 * c for c in v2)


def sample_transmitted(rng: random.Random, convention: str) -> Tuple[Tuple[float, ...], str]:
    """Sample transmitted E8 point according to amendment a1 convention."""
    if convention == "coset_50_50":
        if rng.random() < 0.5:
            return sample_d8_box(rng), "D8"
        return sample_d8h_box(rng), "D8_half"
    if convention == "uniform_lattice_box":
        # Draw uniformly from disjoint union of the two coordinate boxes;
        # reject points with odd coordinate sum. Both cosets have equal
        # per-lattice-point acceptance probability 1 / BOX_UNION_SIZE.
        while True:
            if rng.randrange(BOX_UNION_SIZE) < BOX_D8_SIZE:
                v = tuple(rng.choice(D8_COORDS) for _ in range(8))
                if (sum(v) & 1) == 0:
                    return tuple(float(c) for c in v), "D8"
            else:
                v2 = tuple(rng.choice(D8H_COORDS_2X) for _ in range(8))
                if (sum(v2) & 3) == 0:
                    return tuple(0.5 * c for c in v2), "D8_half"
    raise ValueError(f"Unknown convention: {convention}")


def nearest_int_half_up(x: float) -> int:
    return math.floor(x + 0.5)


def nearest_d8(y: Tuple[float, ...]) -> Tuple[int, ...]:
    """Conway-Sloane nearest point in D8 = {x in Z^8 : sum(x) even}."""
    f = [0] * 8
    s = 0
    best_idx = 0
    best_abs = -1.0
    best_diff = 0.0
    for i in range(8):
        yi = y[i]
        fi = math.floor(yi + 0.5)
        d = yi - fi
        ad = abs(d)
        f[i] = fi
        s += fi
        if ad > best_abs:
            best_abs = ad
            best_idx = i
            best_diff = d
    if s & 1:
        if best_diff >= 0.0:
            f[best_idx] += 1
        else:
            f[best_idx] -= 1
    return (f[0], f[1], f[2], f[3], f[4], f[5], f[6], f[7])


def decode_e8_cs(y: Tuple[float, ...]) -> Tuple[Tuple[float, ...], bool]:
    """Independent Conway-Sloane nearest-E8 decoder from E8 = D8 U (D8 + 1/2).

    Returns (decoded_point, coset_tie_between_d8_and_d8h).
    """
    c0 = nearest_d8(y)
    ys = (
        y[0] - 0.5, y[1] - 0.5, y[2] - 0.5, y[3] - 0.5,
        y[4] - 0.5, y[5] - 0.5, y[6] - 0.5, y[7] - 0.5,
    )
    c1_shift = nearest_d8(ys)

    d0 = 0.0
    d1 = 0.0
    for i in range(8):
        t0 = y[i] - c0[i]
        t1 = ys[i] - c1_shift[i]
        d0 += t0 * t0
        d1 += t1 * t1

    tie = (d0 == d1)
    if d0 <= d1:
        return (
            float(c0[0]), float(c0[1]), float(c0[2]), float(c0[3]),
            float(c0[4]), float(c0[5]), float(c0[6]), float(c0[7]),
        ), tie
    return (
        c1_shift[0] + 0.5, c1_shift[1] + 0.5, c1_shift[2] + 0.5, c1_shift[3] + 0.5,
        c1_shift[4] + 0.5, c1_shift[5] + 0.5, c1_shift[6] + 0.5, c1_shift[7] + 0.5,
    ), tie


def quantize_vec(y: Tuple[float, ...], scale: int) -> Tuple[Tuple[int, ...], Tuple[float, ...]]:
    """Quantise input vector to grid 1/scale (half-to-even; a.s. identical to half-up on continuous noise)."""
    inv = 1.0 / scale  # exact in IEEE 754 for scale in {4, 8, 16}
    zq = tuple(round(y[i] * scale) for i in range(8))
    yq = tuple(zq[i] * inv for i in range(8))
    return zq, yq


def decode_z8_error(eps: Tuple[float, ...]) -> bool:
    """True iff Z^8 per-coordinate rounding decodes eps != 0 (translation-invariant)."""
    for e in eps:
        if round(e) != 0:
            return True
    return False


def decode_z8_quant_error(eps: Tuple[float, ...], scale: int) -> bool:
    """Diagnostic: Z^8 rounding on input quantised to 1/scale."""
    inv = 1.0 / scale
    for e in eps:
        if round(round(e * scale) * inv) != 0:
            return True
    return False


def exact_z8_ser(sigma: float) -> float:
    if sigma == 0.0:
        return 0.0
    p_coord = math.erf(0.5 / (sigma * math.sqrt(2.0)))
    return 1.0 - (p_coord ** 8)


def wilson_ci(k: int, n: int, z: float = Z95) -> Tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def is_valid_4e8(p4: Tuple[int, ...]) -> bool:
    """Check membership in 4*E8 = 4*D8 U (4*D8 + 2)."""
    if len(p4) != 8:
        return False
    r0 = p4[0] & 3
    if r0 not in (0, 2):
        return False
    for v in p4:
        if (v & 3) != r0:
            return False
    # For r0=0: p4 = 4*x, sum(x) even <=> sum(p4) % 8 == 0
    # For r0=2: p4 = 4*x + 2, sum(p4) = 4*sum(x) + 16, sum(x) even <=> sum(p4) % 8 == 0
    return (sum(p4) & 7) == 0


def load_blackbox_decoder():
    path = REPO_ROOT / "external_brief" / "reproduce_2_results.py"
    spec = importlib.util.spec_from_file_location("reproduce_2_results_bb", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.decode_e8_multiplier_free


def self_check_cs_decoder(rng: random.Random) -> Dict[str, object]:
    """Check our Conway-Sloane decoder against brute force over 4*E8 neighborhood on 500 random points."""
    checked = 0
    suboptimal = 0
    # Generate all offsets in {-1, 0, 1}^8? Too many (3^8); instead check all single/double coordinate
    # shifts around c0 and c1, plus all 240 minimal vectors of E8!
    min_vecs: List[Tuple[float, ...]] = []
    # D8 roots: +-e_i +- e_j (112)
    for i in range(8):
        for j in range(i + 1, 8):
            for si in (-1.0, 1.0):
                for sj in (-1.0, 1.0):
                    v = [0.0] * 8
                    v[i] = si
                    v[j] = sj
                    min_vecs.append(tuple(v))
    # D8+1/2 roots: (+-1/2)^8 with even number of minus signs (128)
    for bits in range(256):
        v = tuple(-0.5 if ((bits >> k) & 1) else 0.5 for k in range(8))
        if (bits.bit_count() & 1) == 0:
            min_vecs.append(v)
    assert len(min_vecs) == 240

    # Check exactness of is_e8 + no root neighbor strictly closer
    for _ in range(500):
        y = tuple(rng.uniform(-3.0, 3.0) for _ in range(8))
        p, _ = decode_e8_cs(y)
        p4 = tuple(int(round(4.0 * c)) for c in p)
        if not is_valid_4e8(p4):
            raise AssertionError(f"Decoded point not in E8: {p}")
        d2_best = sum((y[i] - p[i]) ** 2 for i in range(8))
        for mv in min_vecs:
            cand = tuple(p[i] + mv[i] for i in range(8))
            d2_c = sum((y[i] - cand[i]) ** 2 for i in range(8))
            if d2_c + 1e-12 < d2_best:
                suboptimal += 1
        checked += 1
    return {"checked_vectors": checked, "suboptimal_vs_240_roots": suboptimal}


def make_rate_entry(k: int, n: int) -> Dict[str, object]:
    lo, hi = wilson_ci(k, n)
    return {
        "errors": k,
        "trials": n,
        "ser": (k / n) if n else None,
        "wilson95_lo": lo,
        "wilson95_hi": hi,
    }


def run_cell(
    convention: str,
    sigma: float,
    seed_root: int,
    trials: int,
    bb_decoder,
) -> Dict[str, object]:
    rng = random.Random(f"{seed_root}:{convention}:{sigma}")

    counts = {
        "e8_float": 0,
        "e8_S4": 0,
        "e8_S8": 0,
        "e8_S16": 0,
        "e8_S4_bb": 0,
        "z8_float": 0,
        "z8_S4": 0,
        "z8_S8": 0,
        "z8_S16": 0,
    }
    coset_n = {"D8": 0, "D8_half": 0}
    coset_err: Dict[str, Dict[str, int]] = {
        dec: {"D8": 0, "D8_half": 0} for dec in counts
    }
    coset_ties = {
        "e8_float": 0,
        "e8_S4": 0,
        "e8_S8": 0,
        "e8_S16": 0,
    }
    bb_stats = {
        "trials": trials,
        "invalid_4e8": 0,
        "bb_dist2_mismatch": 0,
        "exact_point_mismatches": 0,
        "strict_distance_mismatches": 0,
        "bb_strictly_better": 0,
        "bb_strictly_worse": 0,
        "tie_mismatches": 0,
        "exact_point_mismatches_by_coset": {"D8": 0, "D8_half": 0},
        "tie_mismatches_where_bb_err_not_ours": 0,
        "tie_mismatches_where_ours_err_not_bb": 0,
    }

    for _ in range(trials):
        tx, coset = sample_transmitted(rng, convention)
        coset_n[coset] += 1

        if sigma == 0.0:
            eps = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
            y = tx
        else:
            eps = tuple(rng.gauss(0.0, sigma) for _ in range(8))
            y = tuple(tx[i] + eps[i] for i in range(8))

        # Float E8
        pf, tf = decode_e8_cs(y)
        if tf:
            coset_ties["e8_float"] += 1
        if pf != tx:
            counts["e8_float"] += 1
            coset_err["e8_float"][coset] += 1

        # Quantised E8 for S in {4, 8, 16}
        tx4 = tuple(int(round(4.0 * c)) for c in tx)
        for s in SCALES:
            key = f"e8_S{s}"
            zq, yq = quantize_vec(y, s)
            pq, tq = decode_e8_cs(yq)
            if tq:
                coset_ties[key] += 1
            err_ours = (pq != tx)
            if err_ours:
                counts[key] += 1
                coset_err[key][coset] += 1

            # Black-box check on S=4
            if s == 4:
                bb_out, bb_d2_reported = bb_decoder(zq)
                bb_out = tuple(bb_out)
                if not is_valid_4e8(bb_out):
                    bb_stats["invalid_4e8"] += 1
                d2_bb = sum((bb_out[i] - zq[i]) ** 2 for i in range(8))
                if bb_d2_reported != d2_bb:
                    bb_stats["bb_dist2_mismatch"] += 1
                err_bb = (bb_out != tx4)
                if err_bb:
                    counts["e8_S4_bb"] += 1
                    coset_err["e8_S4_bb"][coset] += 1

                ours4 = tuple(int(round(4.0 * c)) for c in pq)
                if bb_out != ours4:
                    bb_stats["exact_point_mismatches"] += 1
                    bb_stats["exact_point_mismatches_by_coset"][coset] += 1
                    d2_ours = sum((ours4[i] - zq[i]) ** 2 for i in range(8))
                    if d2_bb != d2_ours:
                        bb_stats["strict_distance_mismatches"] += 1
                        if d2_bb < d2_ours:
                            bb_stats["bb_strictly_better"] += 1
                        else:
                            bb_stats["bb_strictly_worse"] += 1
                    else:
                        bb_stats["tie_mismatches"] += 1
                        if err_bb and not err_ours:
                            bb_stats["tie_mismatches_where_bb_err_not_ours"] += 1
                        elif err_ours and not err_bb:
                            bb_stats["tie_mismatches_where_ours_err_not_bb"] += 1

        # Z^8 baseline (float + diagnostic quantised)
        if decode_z8_error(eps):
            counts["z8_float"] += 1
            coset_err["z8_float"][coset] += 1
        for s in SCALES:
            if decode_z8_quant_error(eps, s):
                zkey = f"z8_S{s}"
                counts[zkey] += 1
                coset_err[zkey][coset] += 1

    decoders_out: Dict[str, object] = {}
    z8_ser = counts["z8_float"] / trials
    for dec, k in counts.items():
        entry = make_rate_entry(k, trials)
        entry["by_coset"] = {
            c: make_rate_entry(coset_err[dec][c], coset_n[c])
            for c in ("D8", "D8_half")
        }
        if dec in coset_ties:
            entry["d8_vs_d8h_distance_ties"] = coset_ties[dec]
        if dec.startswith("e8_"):
            ser = k / trials
            entry["ratio_z8_over_e8"] = (z8_ser / ser) if ser > 0 else None
        decoders_out[dec] = entry

    return {
        "sigma": sigma,
        "trials": trials,
        "coset_counts": coset_n,
        "coset_fractions": {
            c: coset_n[c] / trials for c in ("D8", "D8_half")
        },
        "z8_analytical_ser": exact_z8_ser(sigma),
        "decoders": decoders_out,
        "blackbox_s4_crosscheck": bb_stats,
    }


def evaluate_prereg(results_by_conv: Dict[str, Dict[str, Dict[str, object]]]) -> Dict[str, object]:
    """Evaluate NC-1..NC-3 and H-Q1..H-Q4 strictly from prereg/EXT-QUANT-SCALE-01.json."""
    summary: Dict[str, object] = {"by_convention": {}}
    all_hyp_keys = ("H-Q1", "H-Q2", "H-Q3", "H-Q4")
    all_nc_keys = ("NC-1", "NC-2", "NC-3")

    for conv, cells in results_by_conv.items():
        c0 = cells["0.0"]["decoders"]
        c20 = cells["0.2"]["decoders"]
        c25 = cells["0.25"]["decoders"]
        c60 = cells["0.6"]["decoders"]

        nc1_ok = all(
            c0[d]["errors"] == 0 for d in ("e8_float", "e8_S4", "e8_S8", "e8_S16", "z8_float")
        )
        nc2_ok = True
        nc2_detail = {}
        for s in SCALES:
            d_e8 = c60[f"e8_S{s}"]
            d_z8 = c60["z8_float"]
            ratio = d_e8["ratio_z8_over_e8"]
            ok = (d_e8["ser"] > 0.9) and (d_z8["ser"] > 0.9) and (0.9 <= ratio <= 1.1)
            nc2_detail[f"S{s}"] = {
                "e8_ser": d_e8["ser"],
                "z8_ser": d_z8["ser"],
                "ratio": ratio,
                "pass": ok,
            }
            nc2_ok = nc2_ok and ok

        nc3_ser = c20["e8_float"]["ser"]
        nc3_ok = (0.0233 <= nc3_ser <= 0.0333)

        # H-Q1: sigma=0.20, SER(S=4) - SER(S=16) >= 0.02 AND non-overlapping Wilson 95% CIs
        s4 = c20["e8_S4"]
        s8 = c20["e8_S8"]
        s16 = c20["e8_S16"]
        hq1_diff = s4["ser"] - s16["ser"]
        hq1_non_overlap = s16["wilson95_hi"] < s4["wilson95_lo"]
        hq1_ok = (hq1_diff >= 0.02) and hq1_non_overlap

        # H-Q2: sigma=0.20, Z8/E8 ratio at S=16 >= 2.5
        hq2_ratio = s16["ratio_z8_over_e8"]
        hq2_ok = hq2_ratio >= 2.5

        # H-Q3: sigma=0.20, SER(S=4) >= SER(S=8) >= SER(S=16) AND SER(S=4) - SER(S=8) > 0.01
        hq3_monotone = (s4["ser"] >= s8["ser"] >= s16["ser"])
        hq3_diff_4_8 = s4["ser"] - s8["ser"]
        hq3_ok = hq3_monotone and (hq3_diff_4_8 > 0.01)

        # H-Q4: sigma=0.25, Z8/E8 ratio at S=16 >= 1.3
        hq4_ratio = c25["e8_S16"]["ratio_z8_over_e8"]
        hq4_ok = hq4_ratio >= 1.3

        summary["by_convention"][conv] = {
            "negative_controls": {
                "NC-1": {"pass": nc1_ok},
                "NC-2": {"pass": nc2_ok, "detail": nc2_detail},
                "NC-3": {"pass": nc3_ok, "e8_float_ser_sigma_0_20": nc3_ser, "window": [0.0233, 0.0333]},
            },
            "hypotheses": {
                "H-Q1": {
                    "pass": hq1_ok,
                    "ser_S4": s4["ser"],
                    "ser_S16": s16["ser"],
                    "diff_S4_minus_S16": hq1_diff,
                    "non_overlapping_wilson95": hq1_non_overlap,
                    "S4_ci": [s4["wilson95_lo"], s4["wilson95_hi"]],
                    "S16_ci": [s16["wilson95_lo"], s16["wilson95_hi"]],
                },
                "H-Q2": {
                    "pass": hq2_ok,
                    "ratio_z8_over_e8_S16_sigma_0_20": hq2_ratio,
                    "threshold": 2.5,
                },
                "H-Q3": {
                    "pass": hq3_ok,
                    "ser_S4": s4["ser"],
                    "ser_S8": s8["ser"],
                    "ser_S16": s16["ser"],
                    "monotone": hq3_monotone,
                    "diff_S4_minus_S8": hq3_diff_4_8,
                    "threshold_diff": 0.01,
                },
                "H-Q4": {
                    "pass": hq4_ok,
                    "ratio_z8_over_e8_S16_sigma_0_25": hq4_ratio,
                    "threshold": 1.3,
                },
            },
        }

    # Overall (per amendment a1: hypotheses must hold under BOTH conventions)
    summary["overall"] = {
        "negative_controls": {
            k: all(summary["by_convention"][c]["negative_controls"][k]["pass"] for c in SEEDS)
            for k in all_nc_keys
        },
        "hypotheses": {
            k: all(summary["by_convention"][c]["hypotheses"][k]["pass"] for c in SEEDS)
            for k in all_hyp_keys
        },
    }
    summary["overall"]["all_pass"] = (
        all(summary["overall"]["negative_controls"].values())
        and all(summary["overall"]["hypotheses"].values())
    )
    return summary


def main() -> int:
    t0 = time.perf_counter()
    print("[1/4] Exhaustively enumerating E8 ∩ [-2, 2]^8 ...")
    box_counts = enumerate_e8_box_counts()
    print(f"      Counts: N_D8={box_counts['N_D8']}, N_D8_half={box_counts['N_D8_half']}, total={box_counts['total']}")
    assert box_counts["N_D8"] == 195313, box_counts
    assert box_counts["N_D8_half"] == 32768, box_counts
    assert box_counts["total"] == 228081, box_counts

    print("[2/4] Self-checking Conway-Sloane decoder against 240 E8 minimal vectors ...")
    self_check = self_check_cs_decoder(random.Random(123456789))
    print(f"      Checked {self_check['checked_vectors']} vectors, suboptimal={self_check['suboptimal_vs_240_roots']}")
    assert self_check["suboptimal_vs_240_roots"] == 0

    print("[3/4] Loading black-box decoder external_brief/reproduce_2_results.py::decode_e8_multiplier_free ...")
    bb_decoder = load_blackbox_decoder()

    results_by_conv: Dict[str, Dict[str, Dict[str, object]]] = {}
    for conv, seed in SEEDS.items():
        results_by_conv[conv] = {}
        for sigma in SIGMAS:
            tc0 = time.perf_counter()
            cell = run_cell(conv, sigma, seed, TRIALS_PER_CELL, bb_decoder)
            dt = time.perf_counter() - tc0
            results_by_conv[conv][str(sigma)] = cell
            e8f = cell["decoders"]["e8_float"]["ser"]
            s4 = cell["decoders"]["e8_S4"]["ser"]
            s8 = cell["decoders"]["e8_S8"]["ser"]
            s16 = cell["decoders"]["e8_S16"]["ser"]
            bb = cell["blackbox_s4_crosscheck"]
            print(
                f"      {conv:20s} sigma={sigma:4.2f} ({dt:5.2f}s) | "
                f"float={e8f:.5f} S4={s4:.5f} S8={s8:.5f} S16={s16:.5f} "
                f"bb_mm={bb['exact_point_mismatches']} strict={bb['strict_distance_mismatches']}"
            )

    print("[4/4] Evaluating preregistered controls and hypotheses ...")
    evaluation = evaluate_prereg(results_by_conv)
    elapsed = time.perf_counter() - t0

    receipt = {
        "study_id": "EXT-QUANT-SCALE-01",
        "role": "T1-Verifier (independent second-path replay)",
        "script": "verification/ext_quant_scale_verifier.py",
        "python_version": sys.version,
        "independence_notes": {
            "read_producer_script_before_run": False,
            "read_producer_receipt_before_run": False,
            "seeds_different_from_producer": True,
            "trials_per_cell": TRIALS_PER_CELL,
            "producer_trials_per_cell": 20000,
            "model_independence": "PARTIAL (same model family as producer; separate clean-room implementation and execution)",
            "decoder_rounding_convention": "Conway-Sloane nearest_d8 uses math.floor(x + 0.5) (half-up); quantiser uses Python round(S * y) / S (half-to-even; a.s. identical to half-up on continuous Gaussian noise).",
        },
        "seeds": SEEDS,
        "trials_per_cell": TRIALS_PER_CELL,
        "sigmas": list(SIGMAS),
        "scales": list(SCALES),
        "e8_box_exact_counts": box_counts,
        "cs_decoder_self_check": self_check,
        "results": results_by_conv,
        "evaluation": evaluation,
        "elapsed_seconds": round(elapsed, 3),
    }

    payload = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode("utf-8")
    OUT_JSON.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    OUT_SHA.write_text(f"{digest}  ext_quant_scale_verifier_receipt.json\n", encoding="utf-8")

    print(f"\nWrote {OUT_JSON}")
    print(f"Wrote {OUT_SHA} -> {digest}")
    print(f"Overall all_pass={evaluation['overall']['all_pass']} | elapsed={elapsed:.2f}s")
    print("NC overall:", evaluation["overall"]["negative_controls"])
    print("H  overall:", evaluation["overall"]["hypotheses"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
