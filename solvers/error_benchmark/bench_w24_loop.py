#!/usr/bin/env python3
"""QC-W24 biased-noise and iterative optimization loop (pure stdlib, CPU).
Pre-registered in prereg/QC-W24-BIASED-NOISE-OPT-LOOP.json (tag prereg/qc-w24).
Tier N / B (proposed, awaiting H-TIER review). Zero invented physical constants."""
import hashlib
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cat_noise_models"))
import cat_noise_models as M  # noqa: E402


def _tail(d: int, p: float) -> float:
    return sum(math.comb(d, k) * (p ** k) * ((1.0 - p) ** (d - k)) for k in range((d + 1) // 2, d + 1))


def _zscore(p_mc: float, p_ex: float, shots: int) -> float:
    var = max(p_ex * (1.0 - p_ex), 1e-12) / shots
    return (p_mc - p_ex) / math.sqrt(var)


# ---------------------------------------------------------------------------
# Loop 1: Biased-noise Shor-style (d_X, d_Z) asymmetric allocation optimization
# ---------------------------------------------------------------------------
def exact_shor_ler(dx: int, dz: int, px: float, pz: float) -> tuple[float, float, float]:
    # Inner Z-repetition code of size dz, outer X-repetition parity of size dx
    p_row_x = 0.5 * (1.0 - (1.0 - 2.0 * px) ** dz)
    pl_x = _tail(dx, p_row_x)
    p_row_z = _tail(dz, pz)
    pl_z = 1.0 - (1.0 - p_row_z) ** dx
    pl_tot = pl_x + pl_z - pl_x * pl_z
    return pl_x, pl_z, pl_tot


def mc_shor_ler(dx: int, dz: int, px: float, pz: float, shots: int, rng: random.Random) -> float:
    fails = 0
    for _ in range(shots):
        x_row_parities = 0
        z_fail = False
        for _r in range(dx):
            rx = 0
            rz = 0
            for _c in range(dz):
                if rng.random() < px:
                    rx ^= 1
                if rng.random() < pz:
                    rz += 1
            x_row_parities += rx
            if rz * 2 > dz:
                z_fail = True
        x_fail = (x_row_parities * 2 > dx)
        if x_fail or z_fail:
            fails += 1
    return fails / shots


def run_loop1(shots: int = 50000) -> dict:
    rng = random.Random(20261224)
    pz = 0.05
    pairs = [(dx, dz) for dx in range(1, 26, 2) for dz in range(1, 26, 2) if dx * dz <= 25]
    # Include Pareto frontier candidates for clarity, plus evaluate all pairs analytically
    results = []
    max_z = 0.0
    h1_beats = True
    nc1_ok = True
    for eta in (1, 10, 100, 1000):
        px = pz / eta
        scored = []
        for dx, dz in pairs:
            plx, plz, plt = exact_shor_ler(dx, dz, px, pz)
            scored.append((plt, dx * dz, dx, dz, plx, plz))
        scored.sort()
        best_tot, best_n, bdx, bdz, _bplx, _bplz = scored[0]
        _sym_plx, _sym_plz, sym_tot = exact_shor_ler(5, 5, px, pz)
        mc_best = mc_shor_ler(bdx, bdz, px, pz, shots, rng)
        mc_sym = mc_shor_ler(5, 5, px, pz, shots, rng)
        z_best = _zscore(mc_best, best_tot, shots)
        z_sym = _zscore(mc_sym, sym_tot, shots)
        max_z = max(max_z, abs(z_best), abs(z_sym))
        if eta in (10, 100, 1000) and not (best_tot < sym_tot):
            h1_beats = False
        if eta == 1:
            _, _, s1_25 = exact_shor_ler(1, 25, px, pz)
            _, _, s3_7 = exact_shor_ler(3, 7, px, pz)
            if not (sym_tot <= s1_25 and sym_tot <= s3_7):
                nc1_ok = False
        if eta == 1000 and not (sym_tot > best_tot):
            nc1_ok = False
        results.append({
            "eta": eta,
            "px": px,
            "pz": pz,
            "best_dx_dz": [bdx, bdz],
            "best_n_qubits": best_n,
            "best_exact_ler": round(best_tot, 10),
            "best_mc_ler": round(mc_best, 6),
            "best_z": round(z_best, 3),
            "sym_5x5_exact_ler": round(sym_tot, 10),
            "sym_5x5_mc_ler": round(mc_sym, 6),
            "sym_5x5_z": round(z_sym, 3),
            "reduction_factor_vs_5x5": round(sym_tot / best_tot, 4) if best_tot > 0 else None,
        })
    # Also note (7,3) vs (5,5) at eta=1 honestly
    _, _, l73_e1 = exact_shor_ler(7, 3, pz, pz)
    _, _, l55_e1 = exact_shor_ler(5, 5, pz, pz)
    return {
        "shots": shots,
        "seed": 20261224,
        "pairs_evaluated": len(pairs),
        "eta_sweep": results,
        "note_eta1_shor_asymmetry": {
            "ler_7x3": round(l73_e1, 8),
            "ler_5x5": round(l55_e1, 8),
            "explanation": "At eta=1, inner parity check increases effective row X error above px, so (7,3) slightly beats (5,5).",
        },
        "max_abs_z": round(max_z, 3),
        "NC1_ok": nc1_ok,
        "passed": h1_beats and (max_z < 4.0) and nc1_ok,
    }


# ---------------------------------------------------------------------------
# Loop 2: Closed-loop minimax cat-qubit sizing optimization (arXiv:2302.06639)
# ---------------------------------------------------------------------------
def worst_case_ler(d: int, alpha_sq: float, k_box: tuple[float, float], px_sat_box: tuple[float, float]):
    worst = -1.0
    for k in k_box:
        for px in px_sat_box:
            v = M.rep_cat_ler_2302_06639(d, alpha_sq, k, px)
            if v is None:
                return None
            worst = max(worst, v)
    return worst


def golden_min_alpha(d: int, k_box, px_sat_box, lo: float = 2.0, hi: float = 28.0, iters: int = 32):
    phi = (math.sqrt(5.0) - 1.0) / 2.0
    a, b = lo, hi
    # Sample coarse first to find a valid bracket around minimum
    grid = [lo + (hi - lo) * i / 52.0 for i in range(53)]
    vals = []
    for x in grid:
        w = worst_case_ler(d, x, k_box, px_sat_box)
        vals.append((w if w is not None else float("inf"), x))
    best_v, best_x = min(vals)
    if best_v == float("inf"):
        return None, float("inf")
    step = (hi - lo) / 52.0
    a, b = max(lo, best_x - 2.0 * step), min(hi, best_x + 2.0 * step)
    c = b - phi * (b - a)
    e = a + phi * (b - a)
    def f(x):
        w = worst_case_ler(d, x, k_box, px_sat_box)
        return w if w is not None else float("inf")
    fc, fe = f(c), f(e)
    for _ in range(iters):
        if fc < fe:
            b, e, fe = e, c, fc
            c = b - phi * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, e, fe
            e = a + phi * (b - a)
            fe = f(e)
    x_star = (a + b) / 2.0
    return x_star, f(x_star)


def optimize_minimax_for_target(eps_target: float, k_box=(1e-5, 1e-4), px_sat_box=(0.0, 1e-8)):
    trajectory: list[dict[str, object]] = []
    # Stage 1: coarse grid
    best: tuple[int, float, float] | None = None
    for d in range(3, 45, 2):
        for a2 in (4.0, 8.0, 12.0, 16.0, 20.0):
            w = worst_case_ler(d, a2, k_box, px_sat_box)
            if w is not None and w <= eps_target and (best is None or d < best[0] or (d == best[0] and w < best[2])):
                best = (d, a2, w)
    trajectory.append({"stage": "coarse_grid", "best_d": best[0] if best else None, "alpha_sq": best[1] if best else None, "worst_ler": best[2] if best else None})

    # Stage 2: local refinement over alpha_sq (step 0.5) and smaller odd d
    if best is not None:
        d_start = best[0]
        for d in range(max(3, d_start - 6), d_start + 1, 2):
            for i in range(4, 49):
                a2 = 0.5 * i
                w = worst_case_ler(d, a2, k_box, px_sat_box)
                if w is not None and w <= eps_target and (d < best[0] or (d == best[0] and w < best[2])):
                    best = (d, a2, w)
    trajectory.append({"stage": "local_refinement", "best_d": best[0] if best else None, "alpha_sq": best[1] if best else None, "worst_ler": best[2] if best else None})

    # Stage 3: golden-section continuous tightening on alpha_sq trying d_best - 2, -4...
    if best is not None:
        d_try = best[0]
        while d_try >= 3:
            a_star, w_star = golden_min_alpha(d_try, k_box, px_sat_box, lo=2.0, hi=28.0)
            if a_star is not None and w_star <= eps_target:
                if d_try < best[0] or (d_try == best[0] and w_star < best[2]):
                    best = (d_try, a_star, w_star)
                d_try -= 2
            else:
                break
    trajectory.append({"stage": "golden_tightening", "best_d": best[0] if best else None, "alpha_sq": round(best[1], 4) if best else None, "worst_ler": best[2] if best else None})

    # Nominal-only sizing (negative control NC-2)
    nom: tuple[int, float, float] | None = None
    for d in range(3, 45, 2):
        a_nom, w_nom = golden_min_alpha(d, (1e-5, 1e-5), px_sat_box, lo=2.0, hi=28.0)
        if a_nom is not None and w_nom <= eps_target:
            nom = (d, a_nom, w_nom)
            break
    nom_at_worst = worst_case_ler(nom[0], nom[1], (1e-4, 1e-4), px_sat_box) if nom else None
    nc2_violates = (nom_at_worst is None) or (nom_at_worst > eps_target)
    ds = [int(bd) for t in trajectory if isinstance((bd := t["best_d"]), int)]
    monotone = len(ds) == 3 and ds[0] >= ds[1] >= ds[2]
    return {
        "eps_target": eps_target,
        "trajectory": trajectory,
        "minimax_d": best[0] if best else None,
        "minimax_alpha_sq": round(best[1], 4) if best else None,
        "minimax_worst_ler": best[2] if best else None,
        "nominal_only_d": nom[0] if nom else None,
        "nominal_only_alpha_sq": round(nom[1], 4) if nom else None,
        "nominal_only_ler_at_worst_corner": nom_at_worst,
        "NC2_nominal_fails_worst_case": nc2_violates,
        "monotone_non_increasing_d": monotone,
        "passed": (best is not None) and (best[2] <= eps_target) and monotone and nc2_violates,
    }


def run_loop2() -> dict:
    # Note: with px_sat_box=(0.0, 1e-8), check whether eps_target=1e-12 is achievable!
    # At d=3, lxp = 2*(d-1)*px_sat >= 4e-8, so d * lxp >= 1.2e-7 > 1e-12!
    # Honest physical check: px_sat=1e-8 sets a floor above 1e-12. Let's test both px_sat=0.0 and px_sat_box=(0, 1e-8)!
    targets_no_sat = [optimize_minimax_for_target(eps, px_sat_box=(0.0, 0.0)) for eps in (1e-6, 1e-9, 1e-12)]
    floor_check = optimize_minimax_for_target(1e-12, px_sat_box=(0.0, 1e-8))
    return {
        "k_uncertainty_box": [1e-5, 1e-4],
        "reference_model": "arXiv:2302.06639 via solvers/cat_noise_models (Tier L constants)",
        "targets_px_sat_0": targets_no_sat,
        "saturation_floor_check_px_sat_1e8_target_1e12": {
            "feasible": floor_check["minimax_d"] is not None,
            "reason": "Linear bit-flip floor d*2*(d-1)*px_sat exceeds 1e-12 when px_sat=1e-8 (no finite d can overcome a flat saturation floor in this model).",
        },
        "passed": all(r["passed"] for r in targets_no_sat) and (floor_check["minimax_d"] is None),
    }


# ---------------------------------------------------------------------------
# Loop 3: Correlated burst / cosmic-ray interleaving optimization (d = 7)
# ---------------------------------------------------------------------------
def exact_burst_fail_prob(d: int, b: int, stride: int) -> tuple[float, int, int]:
    positions = {i * stride for i in range(d)}
    n_slots = (d - 1) * stride + 1
    # All contiguous bursts of length b overlapping the frame (start in [0, n_slots - b] when frame >= b)
    n_starts = max(1, n_slots - b + 1)
    fails = 0
    for s in range(n_starts):
        hit = sum(1 for pos in positions if s <= pos < s + b)
        if hit * 2 > d:
            fails += 1
    return fails / n_starts, fails, n_starts


def mc_burst_fail_prob(d: int, b: int, stride: int, shots: int, rng: random.Random) -> float:
    positions = {i * stride for i in range(d)}
    n_slots = (d - 1) * stride + 1
    n_starts = max(1, n_slots - b + 1)
    fails = 0
    for _ in range(shots):
        s = rng.randrange(n_starts)
        hit = sum(1 for pos in positions if s <= pos < s + b)
        if hit * 2 > d:
            fails += 1
    return fails / shots


def run_loop3(shots: int = 30000) -> dict:
    rng = random.Random(20261225)
    d = 7
    max_z = 0.0
    out_b = []
    for b in (2, 3, 4):
        stride_scan = []
        s_star = None
        for stride in range(1, 5):
            ex, fails, total = exact_burst_fail_prob(d, b, stride)
            mc = mc_burst_fail_prob(d, b, stride, shots, rng)
            z = _zscore(mc, ex, shots)
            max_z = max(max_z, abs(z))
            if s_star is None and ex == 0.0:
                s_star = stride
            stride_scan.append({
                "stride": stride,
                "frame_slots": (d - 1) * stride + 1,
                "exact_fail_prob": round(ex, 6),
                "fails_of_starts": f"{fails}/{total}",
                "mc_fail_prob": round(mc, 6),
                "z": round(z, 3),
            })
        out_b.append({"burst_len": b, "min_zero_fail_stride": s_star, "scan": stride_scan})
    nc3_ex, _, _ = exact_burst_fail_prob(7, 4, 1)
    ok_all = all(x["min_zero_fail_stride"] is not None for x in out_b) and (nc3_ex > 0.0) and (max_z < 4.0)
    return {
        "d": d,
        "shots": shots,
        "seed": 20261225,
        "burst_sweep": out_b,
        "NC3_stride1_b4_fail_prob": nc3_ex,
        "max_abs_z": round(max_z, 3),
        "passed": ok_all,
    }


# ---------------------------------------------------------------------------
# Loop 4: Zero-multiplier dyadic-shift optimization on H_8 = [8, 4, 4]
# ---------------------------------------------------------------------------
def build_h8_codewords() -> list[tuple[int, ...]]:
    # G = [I_4 | J_4 - I_4] over GF(2)
    G = [
        [1, 0, 0, 0, 0, 1, 1, 1],
        [0, 1, 0, 0, 1, 0, 1, 1],
        [0, 0, 1, 0, 1, 1, 0, 1],
        [0, 0, 0, 1, 1, 1, 1, 0],
    ]
    cws = []
    for m in range(16):
        c = [0] * 8
        for r in range(4):
            if (m >> r) & 1:
                for j in range(8):
                    c[j] ^= G[r][j]
        cws.append(tuple(c))
    return cws


def _bpsk(cws):
    # 0 -> +1, 1 -> -1
    return [tuple(1.0 if b == 0 else -1.0 for b in cw) for cw in cws]


def _sample_block(sigmas: list[float], cws_pm, rng: random.Random):
    idx = rng.randrange(16)
    cw = cws_pm[idx]
    y = [cw[i] + rng.gauss(0.0, sigmas[i]) for i in range(8)]
    return idx, y


def _decode_weighted(y, weights, cws_pm) -> int:
    best_i, best_s = 0, -1e30
    for i, cw in enumerate(cws_pm):
        sc = 0.0
        for j in range(8):
            sc += y[j] * weights[j] * cw[j]
        if sc > best_s:
            best_s = sc
            best_i = i
    return best_i


def _eval_ler(dataset, weights, cws_pm) -> float:
    err = 0
    for idx, y in dataset:
        if _decode_weighted(y, weights, cws_pm) != idx:
            err += 1
    return err / len(dataset)


def _eval_hard_ler(dataset, cws_pm) -> float:
    err = 0
    for idx, y in dataset:
        yh = [1.0 if v >= 0.0 else -1.0 for v in y]
        if _decode_weighted(yh, [1.0] * 8, cws_pm) != idx:
            err += 1
    return err / len(dataset)


def _shifts_to_weights(shifts: list[int]) -> list[float]:
    return [2.0 ** (-s) for s in shifts]


def run_loop4(cal_shots: int = 8000, test_shots: int = 20000) -> dict:
    cws = build_h8_codewords()
    wt_hist: dict[int, int] = {}
    for cw in cws:
        w = sum(cw)
        wt_hist[w] = wt_hist.get(w, 0) + 1
    assert wt_hist == {0: 1, 4: 14, 8: 1}, wt_hist
    cws_pm = _bpsk(cws)
    sigma_clean = 0.55
    cases = []
    all_ok = True
    for r in (2.0, 3.0):
        sigmas = [sigma_clean] * 4 + [sigma_clean * r] * 4
        cal_rng = random.Random(20261226 + int(r))
        tst_rng = random.Random(20261227 + int(r))
        cal_data = [_sample_block(sigmas, cws_pm, cal_rng) for _ in range(cal_shots)]
        tst_data = [_sample_block(sigmas, cws_pm, tst_rng) for _ in range(test_shots)]
        # Coordinate descent over dyadic right-shifts s_j in {0,1,2,3,4} (pure bit-shifts, 0 multipliers)
        shifts = [0] * 8
        best_cal = _eval_ler(cal_data, _shifts_to_weights(shifts), cws_pm)
        traj = [{"iter": 0, "shifts": shifts[:], "cal_ler": round(best_cal, 5)}]
        for it in range(1, 4):
            changed = False
            for j in range(8):
                orig = shifts[j]
                best_sj = orig
                for cand in (0, 1, 2, 3, 4):
                    if cand == orig:
                        continue
                    shifts[j] = cand
                    v = _eval_ler(cal_data, _shifts_to_weights(shifts), cws_pm)
                    if v < best_cal - 1e-9:
                        best_cal = v
                        best_sj = cand
                        changed = True
                shifts[j] = best_sj
            traj.append({"iter": it, "shifts": shifts[:], "cal_ler": round(best_cal, 5)})
            if not changed:
                break
        # Evaluate on DISJOINT test seed
        w_hard = _eval_hard_ler(tst_data, cws_pm)
        w_unif = _eval_ler(tst_data, [1.0] * 8, cws_pm)
        w_opt = _eval_ler(tst_data, _shifts_to_weights(shifts), cws_pm)
        w_map = _eval_ler(tst_data, [1.0 / (s * s) for s in sigmas], cws_pm)
        # Inverted shifts negative control: swap clean and noisy shifts
        inv_shifts = shifts[4:] + shifts[:4]
        w_inv = _eval_ler(tst_data, _shifts_to_weights(inv_shifts), cws_pm)
        ok = (w_opt < w_hard) and (w_opt < w_unif) and (w_inv > w_unif) and (w_map <= w_opt + 0.005)
        all_ok = all_ok and ok
        cases.append({
            "noise_ratio_r": r,
            "sigma_clean": sigma_clean,
            "sigma_noisy": round(sigma_clean * r, 3),
            "cal_shots": len(cal_data),
            "test_shots": len(tst_data),
            "optimized_shifts": shifts,
            "opt_trajectory": traj,
            "test_ler_hard_1bit": round(w_hard, 5),
            "test_ler_uniform_soft": round(w_unif, 5),
            "test_ler_dyadic_opt": round(w_opt, 5),
            "test_ler_float_map_bound": round(w_map, 5),
            "test_ler_NC4_inverted_shifts": round(w_inv, 5),
            "gain_vs_hard_x": round(w_hard / w_opt, 3) if w_opt > 0 else None,
            "gain_vs_uniform_x": round(w_unif / w_opt, 3) if w_opt > 0 else None,
            "gap_to_map_abs": round(w_opt - w_map, 5),
            "ok": ok,
        })
    return {"h8_weight_distribution": wt_hist, "cases": cases, "passed": all_ok}


# ---------------------------------------------------------------------------
# Loop 5: Exact Caspar-Klug vs A_2 norm shell certificate (Biology B3)
# ---------------------------------------------------------------------------
def _prime_factors(n: int) -> dict[int, int]:
    f: dict[int, int] = {}
    d = 2
    while d * d <= n:
        while n % d == 0:
            f[d] = f.get(d, 0) + 1
            n //= d
        d += 1
    if n > 1:
        f[n] = f.get(n, 0) + 1
    return f


def run_loop5() -> dict:
    # Method 1: Caspar-Klug T = h^2 + h*k + k^2, h,k >= 0
    ck = set()
    for h in range(12):
        for k in range(12):
            t = h * h + h * k + k * k
            if 1 <= t <= 100:
                ck.add(t)
    # Method 2: Direct A_2 lattice enumeration (signed coords x, y in Z)
    a2_counts: dict[int, int] = {}
    for x in range(-12, 13):
        for y in range(-12, 13):
            t = x * x + x * y + y * y
            if 1 <= t <= 100:
                a2_counts[t] = a2_counts.get(t, 0) + 1
    # Method 3: Number-theoretic criterion: every prime p == 2 (mod 3) has even exponent
    nt = set()
    for t in range(1, 101):
        pf = _prime_factors(t)
        if all((p % 3 != 2) or (e % 2 == 0) for p, e in pf.items()):
            nt.add(t)
    eq_all = ck == set(a2_counts.keys()) == nt
    nc5_bad = [2, 5, 6, 8, 10, 11, 14, 15]
    nc5_ok = all((t not in ck) and (t not in a2_counts) and (t not in nt) for t in nc5_bad)
    return {
        "range": [1, 100],
        "n_admissible_T": len(ck),
        "first_15_T": sorted(ck)[:15],
        "a2_shell_counts_first_10": {str(t): a2_counts[t] for t in sorted(a2_counts)[:10]},
        "three_way_equivalence": eq_all,
        "NC5_excluded_non_A2": nc5_bad,
        "NC5_all_rejected": nc5_ok,
        "epistemic_note": "Exact integer identity (proposed tier B). Biological claim about protein frustration/non-CK viruses remains Tier C (untested).",
        "passed": eq_all and nc5_ok,
    }


def main(
    out_path: Path | None = None,
    l1_shots: int = 50000,
    l3_shots: int = 30000,
    l4_cal_shots: int = 8000,
    l4_test_shots: int = 20000,
) -> int:
    l1 = run_loop1(shots=l1_shots)
    l2 = run_loop2()
    l3 = run_loop3(shots=l3_shots)
    l4 = run_loop4(cal_shots=l4_cal_shots, test_shots=l4_test_shots)
    l5 = run_loop5()
    report = {
        "experiment_id": "QC-W24-BIASED-NOISE-OPT-LOOP",
        "prereg": "prereg/QC-W24-BIASED-NOISE-OPT-LOOP.json",
        "tier": "N / B (proposed, awaiting H-TIER review)",
        "loop1_biased_shor_allocation": l1,
        "loop2_minimax_cat_sizing": l2,
        "loop3_burst_interleaving": l3,
        "loop4_h8_dyadic_shift_opt": l4,
        "loop5_caspar_klug_a2_exact": l5,
        "all_passed": l1["passed"] and l2["passed"] and l3["passed"] and l4["passed"] and l5["passed"],
    }
    out = out_path if out_path is not None else (HERE / "out_w24_loop_report.json")
    out.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    out.with_suffix(".sha256").write_text(hashlib.sha256(out.read_bytes()).hexdigest() + "\n", encoding="utf-8")
    print(json.dumps({
        "all_passed": report["all_passed"],
        "L1": l1["passed"], "L1_max_z": l1["max_abs_z"],
        "L2": l2["passed"],
        "L3": l3["passed"], "L3_max_z": l3["max_abs_z"],
        "L4": l4["passed"],
        "L5": l5["passed"], "L5_n_T": l5["n_admissible_T"],
    }))
    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
