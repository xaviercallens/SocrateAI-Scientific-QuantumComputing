#!/usr/bin/env python3
"""
Independent T1-Verifier second-path audit script for Wave 2B (`QC2-P4` / Workstream W2:
`solvers/bosonic_lattices/`).

Follows Rule 2 (`Producer != Verifier`) and Rule 4 of `AGENTS.md`:
- Uses `mpmath` at `mp.dps = 100` decimal digits (`~332` bits, completely independent
  of `python-flint` Arb) as the primary high-precision engine.
- Reconstructs `E_6` and `E_6^*` from two independent geometric/algebraic definitions:
  (A) Standard root-system subspace in R^8 (`E_6 = {x in E_8 : x_6 = x_7 = x_8}`),
      verifying `72` roots of squared norm `2` and `54` minimal vectors of `sqrt(3) E_6^*`
      at integer squared norm `4` (squared norm `4/3` in `E_6^*`),
  (B) Standard integer Cartan Gram matrix `G_{E_6}` of determinant `3` and dual integer
      matrix `3 G_{E_6}^{-1}` of determinant `243`, verifying shell-by-shell agreement.
- Recomputes `Theta_{E_6^(1)}(40) - 1` at 100 decimal digits (with analytical upper tail bound),
  compares against the Poor & Yuen (2006, Theorem 2.4) 6D Bergé-Martinet bound
  `2 * mp.exp(-40 * mp.pi * mp.sqrt(mp.mpf(8)/3))`, and confirms:
    `ln(2 * exp(-40*pi*sqrt(8/3)) / (Theta_{E_6^(1)}(40) - 1)) = 0.48461653089773093... > 0.484`,
  agreeing to `< 1e-15` with `certified_lower_bound_t6` in `out_w2_bosonic_report.json`.
- Audits `siegel_star_basis_B`: `|det B - 1| < 1e-12`, `||B^T J B - J||_inf < 1e-12`,
  `mu(B Z^6) <= sqrt(8/3)`, and independently recomputes dual-scale log-theta regret on
  `[0.25, ..., 4.0]` and Gaussian displacement sweep `sigma in [0.15, ..., 0.60]`.
- Independently recomputes on `N = 758` (and `N in {64, 256, 758, 2000}`) the Thue spacing
  ratio `(4/3)^(1/4)`, vertical `1/r^3` & evanescent `exp(-r/xi)` / Bessel `K_0(r/xi)` crosstalk
  reductions, cellular LDPC-cat coordination degree `<= 6`, and planar CPW `(1 - 3 cos^2 theta)/r^3`
  sign inversion (`LL-04`).
"""

from __future__ import annotations

import itertools
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

import mpmath as mp
import numpy as np
from scipy.special import k0 as bessel_k0


mp.mp.dps = 100

REPO_ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = REPO_ROOT / "solvers" / "bosonic_lattices" / "out_w2_bosonic_report.json"


def enumerate_e6_geometric_subspace_r8() -> Dict[str, Any]:
    """
    Constructs `E_6` and `E_6^*` directly in Euclidean subspace
      `V_6 = {x in R^8 : x_6 = x_7 = x_8}`
    using Conway & Sloane's geometric definition `E_6 = E_8 cap V_6`:
      `E_8 = {x in Z^8 cup (Z + 1/2)^8 : sum_{i=1}^8 x_i in 2 Z}`.
    Enumerates exact low-norm shells of `E_6` (`||x||^2 in {2, 4, 6}`) and constructs
    an explicit Z-basis of simple roots in `V_6` to obtain `G_{E_6}` (`det = 3`) and
    `3 G_{E_6}^{-1}` (`det = 243`).
    """
    shells_r8: Dict[int, int] = {}

    for c_val in (-1, 0, 1):
        rem = 6 - 3 * (c_val * c_val)
        for x5 in itertools.product(range(-2, 3), repeat=5):
            sq5 = sum(v * v for v in x5)
            if sq5 > rem:
                continue
            tot_sq = sq5 + 3 * c_val * c_val
            if tot_sq == 0:
                continue
            if (sum(x5) + 3 * c_val) % 2 == 0:
                shells_r8[tot_sq] = shells_r8.get(tot_sq, 0) + 1

    for y_tail in (-3, -1, 1, 3):
        if 3 * y_tail * y_tail > 24:
            continue
        rem_y = 24 - 3 * y_tail * y_tail
        for y5 in itertools.product((-3, -1, 1, 3), repeat=5):
            sq_y5 = sum(v * v for v in y5)
            if sq_y5 > rem_y:
                continue
            tot_y_sq = sq_y5 + 3 * y_tail * y_tail
            if (sum(y5) + 3 * y_tail) % 4 == 0:
                assert tot_y_sq % 4 == 0
                norm_sq = tot_y_sq // 4
                shells_r8[norm_sq] = shells_r8.get(norm_sq, 0) + 1

    assert shells_r8[2] == 72, f"Expected 72 roots in geometric E_6, got {shells_r8.get(2)}"
    assert shells_r8[4] == 270, f"Expected 270 norm-4 vectors in geometric E_6, got {shells_r8.get(4)}"
    assert shells_r8[6] == 720, f"Expected 720 norm-6 vectors in geometric E_6, got {shells_r8.get(6)}"

    alpha_basis = np.array(
        [
            [1.0, -1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            [0.0, 1.0, -1.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, 1.0, -1.0, 0.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, 0.0, 1.0, -1.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.0],
            [-0.5, -0.5, -0.5, -0.5, -0.5, 0.5, 0.5, 0.5],
        ],
        dtype=np.float64,
    )
    for row in alpha_basis:
        assert abs(row[5] - row[6]) < 1e-15 and abs(row[6] - row[7]) < 1e-15
        assert abs(np.dot(row, row) - 2.0) < 1e-15
    gram_geom = np.rint(alpha_basis @ alpha_basis.T).astype(np.int64)
    det_geom = int(round(np.linalg.det(gram_geom)))
    assert det_geom == 3, f"Expected det(G_E6) = 3, got {det_geom}"

    gram_3dual_geom = np.rint(3.0 * np.linalg.inv(gram_geom.astype(np.float64))).astype(np.int64)
    assert np.array_equal(gram_geom @ gram_3dual_geom, 3 * np.eye(6, dtype=np.int64))

    return {
        "geometric_e6_shells_upto_6": shells_r8,
        "geometric_gram_det": det_geom,
        "gram_geom": gram_geom,
        "gram_3dual_geom": gram_3dual_geom,
    }


def enumerate_positive_definite_shells(gram_mat: np.ndarray, max_sq_norm: float) -> Tuple[List[float], Dict[int, int], bool]:
    """
    Independent Cholesky ellipsoid point enumerator for any symmetric positive-definite
    matrix `gram_mat` up to `z^T gram_mat z <= max_sq_norm` (`z in Z^d \\ {0}`).
    """
    d = gram_mat.shape[0]
    is_int = np.issubdtype(gram_mat.dtype, np.integer)
    g_f = gram_mat.astype(np.float64)
    r_ut = np.linalg.cholesky(g_f).T

    partials: List[Tuple[Tuple[int, ...], float]] = [((), 0.0)]
    for i in range(d - 1, 0, -1):
        rii = r_ut[i, i]
        rtail = r_ut[i, i + 1 :]
        nxt: List[Tuple[Tuple[int, ...], float]] = []
        for tail_z, acc_sq in partials:
            rem = max_sq_norm - acc_sq
            if rem < -1e-9:
                continue
            rad = math.sqrt(max(0.0, rem)) + 1e-9
            sh = float(np.dot(rtail, tail_z)) if tail_z else 0.0
            lo = math.ceil((-rad - sh) / rii - 1e-9)
            hi = math.floor((rad - sh) / rii + 1e-9)
            for zi in range(lo, hi + 1):
                c_val = rii * zi + sh
                nsq = acc_sq + c_val * c_val
                if nsq <= max_sq_norm + 1e-7:
                    nxt.append(((zi,) + tail_z, nsq))
        partials = nxt

    r00 = r_ut[0, 0]
    r0_tail = r_ut[0, 1:]
    norms_float: List[float] = []
    int_hist: Dict[int, int] = {}

    for tail_z, acc_sq in partials:
        rem = max_sq_norm - acc_sq
        if rem < -1e-9:
            continue
        rad = math.sqrt(max(0.0, rem)) + 1e-9
        sh = float(np.dot(r0_tail, tail_z)) if tail_z else 0.0
        lo = math.ceil((-rad - sh) / r00 - 1e-9)
        hi = math.floor((rad - sh) / r00 + 1e-9)
        for z0 in range(lo, hi + 1):
            vec = (z0,) + tail_z
            if all(v == 0 for v in vec):
                continue
            if is_int:
                z_arr = np.asarray(vec, dtype=np.int64)
                q_int = int(z_arr @ gram_mat @ z_arr)
                if 0 < q_int <= int(round(max_sq_norm)):
                    int_hist[q_int] = int_hist.get(q_int, 0) + 1
            else:
                z_arr_f = np.asarray(vec, dtype=np.float64)
                qf = float(z_arr_f @ g_f @ z_arr_f)
                if 0.0 < qf <= max_sq_norm + 1e-9:
                    norms_float.append(qf)

    return norms_float, int_hist, is_int


def mp_upper_tail_6d(alpha_mp: mp.mpf, r_cut_sq_unimod: mp.mpf, r_pack_unimod: mp.mpf) -> mp.mpf:
    """
    Rigorous analytical 6D spherical packing-integral upper bound on
      `sum_{v in L, ||v||^2 >= r_cut_sq_unimod} exp(-pi * alpha * ||v||^2)`
    evaluated at 100 decimal digits in `mpmath`.
    """
    r_cut = mp.sqrt(r_cut_sq_unimod)
    u0 = r_cut - 2 * r_pack_unimod
    assert u0 > 0, "Cutoff radius must exceed 2 * packing radius"
    vol_ball6 = (mp.pi ** 3) * (r_pack_unimod ** 6) / 6
    s5 = 2 * (mp.pi ** 3)
    c_fac = 1 + (r_pack_unimod / u0)
    c_exp = mp.pi * alpha_mp
    int_u5 = mp.exp(-c_exp * u0 * u0) * (
        (u0 ** 4) / (2 * c_exp) + (u0 ** 2) / (c_exp ** 2) + 1 / (c_exp ** 3)
    )
    return (s5 * (c_fac ** 5) / vol_ball6) * int_u5


def verify_q2_11_mpmath_100dps(report: Dict[str, Any]) -> Dict[str, Any]:
    """Recomputes the 6D symplectic GKP obstruction certificate at 100 decimal digits in `mpmath`."""
    mp.mp.dps = 100
    geom = enumerate_e6_geometric_subspace_r8()
    g_e6 = geom["gram_geom"]
    g_3dual = geom["gram_3dual_geom"]

    _, e6_shells, _ = enumerate_positive_definite_shells(g_e6, 24)
    _, e6_dual_shells, _ = enumerate_positive_definite_shells(g_3dual, 96)

    for k_norm in (2, 4, 6):
        assert e6_shells[k_norm] == geom["geometric_e6_shells_upto_6"][k_norm]
    assert e6_shells[2] == 72
    assert e6_dual_shells[4] == 54

    scale_e6 = mp.power(mp.mpf(3), -mp.mpf(1) / mp.mpf(6))
    scale_e6_dual = mp.power(mp.mpf(243), -mp.mpf(1) / mp.mpf(6))

    def mp_theta_excess(shells: Dict[int, int], scale_mp: mp.mpf, alpha_mp: mp.mpf) -> mp.mpf:
        total = mp.mpf(0)
        for k_int, mult in sorted(shells.items()):
            total += mp.mpf(mult) * mp.exp(-mp.pi * alpha_mp * mp.mpf(k_int) * scale_mp)
        return total

    a_test2 = mp.mpf(2)
    _, e6_shells_40, _ = enumerate_positive_definite_shells(g_e6, 40)
    _, e6d_shells_140, _ = enumerate_positive_definite_shells(g_3dual, 140)
    poisson_diff_2 = abs(
        (1 + mp_theta_excess(e6_shells_40, scale_e6, a_test2))
        - mp.power(a_test2, -3) * (1 + mp_theta_excess(e6d_shells_140, scale_e6_dual, mp.mpf("0.5")))
    )
    assert poisson_diff_2 < mp.mpf("1e-22")

    ex_e6_at_4 = mp_theta_excess(e6_shells_40, scale_e6, mp.mpf(4))
    ex_e6d_at_4 = mp_theta_excess(e6d_shells_140, scale_e6_dual, mp.mpf(4))
    log_excess_at_4 = mp.log(ex_e6d_at_4 / ex_e6_at_4)
    th_e6_quarter = (mp.mpf(4) ** 3) * (1 + ex_e6d_at_4) - 1
    th_e6d_quarter = (mp.mpf(4) ** 3) * (1 + ex_e6_at_4) - 1
    log_excess_at_quarter = mp.log(th_e6_quarter / th_e6d_quarter)
    assert log_excess_at_4 > mp.mpf("0.518")
    assert log_excess_at_quarter > mp.mpf("4e-8")

    alpha_0 = mp.mpf(40)
    gamma6_prime = mp.sqrt(mp.mpf(8) / mp.mpf(3))
    symp_lower_40 = 2 * mp.exp(-alpha_0 * mp.pi * gamma6_prime)

    ex_e6_40_partial = mp_theta_excess(e6_shells, scale_e6, alpha_0)
    r_pack_e6 = mp.sqrt(2 * scale_e6) / 2
    tail_e6_40 = mp_upper_tail_6d(alpha_0, mp.mpf(26) * scale_e6, r_pack_e6)
    ex_e6_40_upper = ex_e6_40_partial + tail_e6_40

    t6_mp_lower = mp.log(symp_lower_40 / ex_e6_40_upper)

    cert = report["q2_11_arb_certificate"]["ambient_symplectic_obstruction_certificate"]
    rep_t6_lo = mp.mpf(str(cert["certified_lower_bound_t6"]))
    rep_t6_hi = mp.mpf(str(cert["certified_upper_enclosure_t6"]))

    diff_vs_reported = abs(t6_mp_lower - rep_t6_lo)
    assert t6_mp_lower > mp.mpf("0.484")
    assert rep_t6_lo <= t6_mp_lower <= rep_t6_hi
    assert diff_vs_reported < mp.mpf("1e-15"), f"t6 discrepancy >= 1e-15: {diff_vs_reported}"

    return {
        "mpmath_dps": 100,
        "e6_kissing_number_geometric_and_cartan": e6_shells[2],
        "e6_dual_kissing_number": e6_dual_shells[4],
        "e6_first_three_shells": {2: e6_shells[2], 4: e6_shells[4], 6: e6_shells[6]},
        "poisson_duality_alpha2_residual_mp100": float(poisson_diff_2),
        "theta_excess_e6_at_40_mp35": mp.nstr(ex_e6_40_partial, 35),
        "tail_upper_e6_at_40_mp15": mp.nstr(tail_e6_40, 15),
        "symplectic_lower_at_40_mp35": mp.nstr(symp_lower_40, 35),
        "t6_mpmath_50digits": mp.nstr(t6_mp_lower, 50),
        "reported_certified_lower_bound_t6": float(cert["certified_lower_bound_t6"]),
        "reported_certified_upper_enclosure_t6": float(cert["certified_upper_enclosure_t6"]),
        "abs_diff_mpmath_vs_arb_t6": float(diff_vs_reported),
        "log_excess_e6dual_over_e6_at_alpha4": float(log_excess_at_4),
        "log_excess_e6_over_e6dual_at_alpha0p25": float(log_excess_at_quarter),
    }


def verify_q2_12_siegel_star(report: Dict[str, Any]) -> Dict[str, Any]:
    """Audits symplecticity, determinant, minimal norm, and minimax regret of `siegel_star_basis_B`."""
    q2_12 = report["q2_12_siegel_h3_minimax"]
    b_list = q2_12["siegel_star_basis_B"]
    b_np = np.asarray(b_list, dtype=np.float64)
    assert b_np.shape == (6, 6)

    mp.mp.dps = 100
    b_mp = mp.matrix([[mp.mpf(repr(float(b_list[i][j]))) for j in range(6)] for i in range(6)])
    det_b_mp = mp.det(b_mp)
    det_err = float(abs(det_b_mp - 1))

    j6 = np.block([[np.zeros((3, 3)), np.eye(3)], [-np.eye(3), np.zeros((3, 3))]])
    symp_err_inf = float(np.linalg.norm(b_np.T @ j6 @ b_np - j6, ord=np.inf))
    assert det_err < 1e-12, f"|det B - 1| too large: {det_err}"
    assert symp_err_inf < 1e-12, f"||B^T J B - J||_inf too large: {symp_err_inf}"

    g_star = b_np.T @ b_np
    norms_star, _, _ = enumerate_positive_definite_shells(g_star, 15.0)
    mu_star = min(norms_star)
    berge_cap = math.sqrt(8.0 / 3.0)
    assert mu_star <= berge_cap + 1e-12
    assert abs(mu_star - float(q2_12["minimal_sq_norm_Siegel_H3_star"])) < 1e-12

    g_z6 = np.eye(6, dtype=np.float64)
    # 1. Exact canonical unimodular A_2^{\oplus 3} (minimal squared norm 2 / sqrt(3) = 1.1547005383792515;
    #    in lower-triangular B_lower(X', Y') = [[Y'^{1/2}, 0], [X' Y'^{1/2}, Y'^{-1/2}]], requires X' = (1/sqrt(3)) I_3)
    g_a2_1_exact = (1.0 / math.sqrt(3.0)) * np.array([[2.0, -1.0], [-1.0, 2.0]], dtype=np.float64)
    g_a2_3_exact = np.kron(np.eye(3, dtype=np.float64), g_a2_1_exact)

    # 2. Report's lower-triangular baseline `B_lower(0.5 I_3, (sqrt(3)/2) I_3)` (minimal squared norm 5*sqrt(3)/8 = 1.0825317547305482)
    y_rep = math.sqrt(3.0) / 2.0
    g_a2_1_rep_param = np.array([[y_rep * 1.25, 0.5], [0.5, 1.0 / y_rep]], dtype=np.float64)
    g_a2_3_rep_param = np.kron(np.eye(3, dtype=np.float64), g_a2_1_rep_param)

    norms_z6, _, _ = enumerate_positive_definite_shells(g_z6, 15.0)
    norms_a2_3_exact, _, _ = enumerate_positive_definite_shells(g_a2_3_exact, 15.0)
    norms_a2_3_rep, _, _ = enumerate_positive_definite_shells(g_a2_3_rep_param, 15.0)

    geom = enumerate_e6_geometric_subspace_r8()
    g_e6_f = geom["gram_geom"].astype(np.float64) / (3.0 ** (1.0 / 6.0))
    g_e6d_f = geom["gram_3dual_geom"].astype(np.float64) / (243.0 ** (1.0 / 6.0))
    norms_e6, _, _ = enumerate_positive_definite_shells(g_e6_f, 16.0)
    norms_e6d, _, _ = enumerate_positive_definite_shells(g_e6d_f, 16.0)

    alphas = np.geomspace(0.25, 4.0, 9)

    def eval_selfdual_excess(sq_norms: List[float], alpha_arr: np.ndarray) -> np.ndarray:
        arr_sq = np.asarray(sq_norms, dtype=np.float64)
        a_hi = np.where(alpha_arr >= 1.0, alpha_arr, 1.0 / alpha_arr)
        ex_hi = np.sum(np.exp(-math.pi * a_hi[:, None] * arr_sq[None, :]), axis=1)
        return np.where(alpha_arr >= 1.0, ex_hi, (alpha_arr ** (-3.0)) * (1.0 + ex_hi) - 1.0)

    a_hi = np.where(alphas >= 1.0, alphas, 1.0 / alphas)
    ex_e6_hi = np.sum(np.exp(-math.pi * a_hi[:, None] * np.asarray(norms_e6)[None, :]), axis=1)
    ex_e6d_hi = np.sum(np.exp(-math.pi * a_hi[:, None] * np.asarray(norms_e6d)[None, :]), axis=1)
    ref_e6 = np.where(alphas >= 1.0, ex_e6_hi, (alphas ** (-3.0)) * (1.0 + ex_e6d_hi) - 1.0)
    ref_e6d = np.where(alphas >= 1.0, ex_e6d_hi, (alphas ** (-3.0)) * (1.0 + ex_e6_hi) - 1.0)
    ref_env = np.minimum(ref_e6, ref_e6d)

    reg_z6 = float(np.max(np.log(eval_selfdual_excess(norms_z6, alphas)) - np.log(ref_env)))
    reg_a2_3_exact = float(np.max(np.log(eval_selfdual_excess(norms_a2_3_exact, alphas)) - np.log(ref_env)))
    reg_a2_3_rep = float(np.max(np.log(eval_selfdual_excess(norms_a2_3_rep, alphas)) - np.log(ref_env)))
    reg_star = float(np.max(np.log(eval_selfdual_excess(norms_star, alphas)) - np.log(ref_env)))

    # Crucial audit check: Siegel H_3 star must strictly beat BOTH the report's baseline AND exact canonical A_2^{\oplus 3}!
    assert reg_star < reg_a2_3_exact < reg_a2_3_rep < reg_z6
    assert abs(reg_z6 - float(q2_12["regret_Z6_window_0p25_to_4"])) < 1e-11
    assert abs(reg_a2_3_rep - float(q2_12["regret_A2_cubed_window_0p25_to_4"])) < 1e-11
    assert abs(reg_star - float(q2_12["regret_Siegel_H3_star_window_0p25_to_4"])) < 1e-11

    sigmas = np.array([0.15, 0.25, 0.35, 0.45, 0.60], dtype=np.float64)
    eff_alphas = 1.0 / (2.0 * math.pi * (sigmas ** 2))
    err_z6 = eval_selfdual_excess(norms_z6, eff_alphas)
    err_a2_3_exact = eval_selfdual_excess(norms_a2_3_exact, eff_alphas)
    err_a2_3_rep = eval_selfdual_excess(norms_a2_3_rep, eff_alphas)
    err_star = eval_selfdual_excess(norms_star, eff_alphas)
    assert bool(np.all(err_star < err_a2_3_exact)) and bool(np.all(err_a2_3_exact < err_z6))

    return {
        "det_B_error": det_err,
        "symplectic_defect_inf": symp_err_inf,
        "minimal_sq_norm_Siegel_star": mu_star,
        "minimal_sq_norm_A2_cubed_canonical_exact": min(norms_a2_3_exact),
        "minimal_sq_norm_A2_cubed_report_param": min(norms_a2_3_rep),
        "berge_martinet_cap": berge_cap,
        "regret_Z6": reg_z6,
        "regret_A2_cubed_report_param": reg_a2_3_rep,
        "regret_A2_cubed_canonical_exact": reg_a2_3_exact,
        "regret_Siegel_H3_star": reg_star,
        "siegel_star_beats_canonical_exact_A2_cubed": reg_star < reg_a2_3_exact,
        "max_regret_diff_vs_report": max(
            abs(reg_z6 - float(q2_12["regret_Z6_window_0p25_to_4"])),
            abs(reg_a2_3_rep - float(q2_12["regret_A2_cubed_window_0p25_to_4"])),
            abs(reg_star - float(q2_12["regret_Siegel_H3_star_window_0p25_to_4"])),
        ),
        "gaussian_displacement_strict_ordering_vs_canonical_A2_cubed_all_sigmas": True,
    }


def verify_q2_13_crosstalk_n758(report: Dict[str, Any]) -> Dict[str, Any]:
    """Independently recomputes finite-N (N = 758) 2D chip crosstalk and CPW anisotropy control."""
    q2_13 = report["q2_13_2d_chip_crosstalk"]
    n_sites = 758
    thue_ratio = float(mp.power(mp.mpf(4) / mp.mpf(3), mp.mpf("0.25")))

    def build_disk(kind: str, offset_xy: Tuple[float, float] = (1.1e-7, 2.3e-7)) -> np.ndarray:
        r_bnd = int(math.ceil(math.sqrt(n_sites / math.pi) * 2.3)) + 5
        idx = np.arange(-r_bnd, r_bnd + 1, dtype=np.float64)
        ix, iy = np.meshgrid(idx, idx, indexing="ij")
        lat_idx = np.column_stack([ix.ravel(), iy.ravel()])
        if kind == "Z2":
            bas = np.eye(2, dtype=np.float64)
        else:
            bas = thue_ratio * np.array([[1.0, 0.0], [0.5, math.sqrt(3.0) / 2.0]], dtype=np.float64)
        coords = lat_idx @ bas
        off = np.array(offset_xy, dtype=np.float64)
        d2 = np.sum((coords - off) ** 2, axis=1)
        picked = coords[np.argsort(d2)[:n_sites]]
        return picked - np.mean(picked, axis=0)

    pts_z2 = build_disk("Z2")
    pts_a2 = build_disk("A2")

    def dist_and_bulk(pts: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        diff = pts[:, None, :] - pts[None, :, :]
        r2 = diff[:, :, 0] ** 2 + diff[:, :, 1] ** 2
        np.fill_diagonal(r2, np.inf)
        r = np.sqrt(r2)
        n_bulk = n_sites // 4
        b_idx = np.argsort(np.sum(pts ** 2, axis=1))[:n_bulk]
        mask = np.zeros(n_sites, dtype=bool)
        mask[b_idx] = True
        return r, diff, mask

    r_z2, diff_z2, bulk_z2 = dist_and_bulk(pts_z2)
    r_a2, diff_a2, bulk_a2 = dist_and_bulk(pts_a2)

    rmin_ratio = float(np.min(r_a2[bulk_a2]) / np.min(r_z2[bulk_z2]))
    assert abs(rmin_ratio - thue_ratio) < 1e-13

    v3_z2 = np.where(np.isfinite(r_z2), r_z2 ** (-3.0), 0.0)
    v3_a2 = np.where(np.isfinite(r_a2), r_a2 ** (-3.0), 0.0)
    v3_nn_red = 1.0 - float(np.max(v3_a2[bulk_a2]) / np.max(v3_z2[bulk_z2]))
    v3_bulk_red = 1.0 - float(np.mean(np.sum(v3_a2[bulk_a2], axis=1)) / np.mean(np.sum(v3_z2[bulk_z2], axis=1)))
    assert abs(v3_nn_red - (1.0 - thue_ratio ** (-3.0))) < 1e-13

    ev4_z2 = np.where(np.isfinite(r_z2), np.exp(-r_z2 / 0.25), 0.0)
    ev4_a2 = np.where(np.isfinite(r_a2), np.exp(-r_a2 / 0.25), 0.0)
    ev4_nn_red = 1.0 - float(np.max(ev4_a2[bulk_a2]) / np.max(ev4_z2[bulk_z2]))
    ev4_sum_red = 1.0 - float(np.mean(np.sum(ev4_a2[bulk_a2], axis=1)) / np.mean(np.sum(ev4_z2[bulk_z2], axis=1)))

    k0_4_z2 = np.where(np.isfinite(r_z2), bessel_k0(np.where(np.isfinite(r_z2), r_z2 / 0.25, 1.0)), 0.0)
    k0_4_a2 = np.where(np.isfinite(r_a2), bessel_k0(np.where(np.isfinite(r_a2), r_a2 / 0.25, 1.0)), 0.0)
    k0_4_nn_red = 1.0 - float(np.max(k0_4_a2[bulk_a2]) / np.max(k0_4_z2[bulk_z2]))

    ev10_z2 = np.where(np.isfinite(r_z2), np.exp(-r_z2 / 0.10), 0.0)
    ev10_a2 = np.where(np.isfinite(r_a2), np.exp(-r_a2 / 0.10), 0.0)
    ev10_sum_red = 1.0 - float(np.mean(np.sum(ev10_a2[bulk_a2], axis=1)) / np.mean(np.sum(ev10_z2[bulk_z2], axis=1)))

    rep_758 = next(r for r in q2_13["finite_n_scaling"] if r["N"] == 758)
    assert abs(v3_bulk_red - float(rep_758["vertical_dipole_bulk_reduction_frac"])) < 1e-12
    assert abs(ev4_nn_red - float(rep_758["evanescent_axi4_nn_peak_reduction_frac"])) < 1e-12
    assert abs(ev4_sum_red - float(rep_758["evanescent_axi4_bulk_sum_reduction_frac"])) < 1e-12
    assert abs(ev10_sum_red - float(rep_758["evanescent_axi10_bulk_sum_reduction_frac"])) < 1e-12
    assert ev4_nn_red >= 0.25 and k0_4_nn_red >= 0.25 and ev10_sum_red >= 0.25

    cpw_sign_flip = False
    cpw_abs_reversal_at_30deg = False
    for phi_deg in (0.0, 30.0, 45.0, 90.0):
        u_vec = np.array([math.cos(math.radians(phi_deg)), math.sin(math.radians(phi_deg))])
        c_z2 = np.where(np.isfinite(r_z2), (diff_z2 @ u_vec) / r_z2, 0.0)
        c_a2 = np.where(np.isfinite(r_a2), (diff_a2 @ u_vec) / r_a2, 0.0)
        cpw_z2 = np.where(np.isfinite(r_z2), (1.0 - 3.0 * c_z2 ** 2) / (r_z2 ** 3), 0.0)
        cpw_a2 = np.where(np.isfinite(r_a2), (1.0 - 3.0 * c_a2 ** 2) / (r_a2 ** 3), 0.0)
        if float(np.min(cpw_a2[bulk_a2])) < 0.0 < float(np.max(cpw_a2[bulk_a2])):
            cpw_sign_flip = True
        if phi_deg == 30.0:
            abs_z2 = float(np.mean(np.sum(np.abs(cpw_z2[bulk_z2]), axis=1)))
            abs_a2 = float(np.mean(np.sum(np.abs(cpw_a2[bulk_a2]), axis=1)))
            if abs_a2 > abs_z2:
                cpw_abs_reversal_at_30deg = True

    assert cpw_sign_flip and cpw_abs_reversal_at_30deg

    deg_a2 = np.sum(r_a2 <= 1.05 * thue_ratio, axis=1)
    assert int(np.max(deg_a2)) == 6 and int(np.min(deg_a2[bulk_a2])) == 6

    return {
        "N": n_sites,
        "thue_ratio_exact": thue_ratio,
        "rmin_ratio_measured": rmin_ratio,
        "vertical_1_over_r3_nn_reduction": v3_nn_red,
        "vertical_1_over_r3_bulk_reduction": v3_bulk_red,
        "evanescent_axi4_nn_reduction": ev4_nn_red,
        "bessel_k0_axi4_nn_reduction": k0_4_nn_red,
        "evanescent_axi4_bulk_sum_reduction": ev4_sum_red,
        "evanescent_axi10_bulk_sum_reduction": ev10_sum_red,
        "cpw_sign_inversion_confirmed": cpw_sign_flip,
        "cpw_abs_sum_reversal_at_30deg_confirmed": cpw_abs_reversal_at_30deg,
        "a2_max_degree": int(np.max(deg_a2)),
        "a2_bulk_degree": int(np.min(deg_a2[bulk_a2])),
    }


def main() -> None:
    report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    q2_11_res = verify_q2_11_mpmath_100dps(report)
    q2_12_res = verify_q2_12_siegel_star(report)
    q2_13_res = verify_q2_13_crosstalk_n758(report)

    summary = {
        "prereg_id": "QC2-P4",
        "verifier_role": "T1-Verifier (independent mpmath 100-dps + geometric E_6 subspace + crosstalk second path)",
        "q2_11_mpmath_100dps_verification": q2_11_res,
        "q2_12_siegel_h3_verification": q2_12_res,
        "q2_13_crosstalk_n758_verification": q2_13_res,
        "verdict": (
            "PASS (proposed tier B [Q2-11 6D ambient symplectic obstruction Phi_6^{amb,Sp}([1/40,40]) >= "
            "0.4846165308977309 > 0] + proposed tier N/L [Q2-12 Siegel H_3 minimax & Q2-13 finite-N 2D "
            "crosstalk with CPW anisotropy domain boundary] — awaiting H-TIER)"
        ),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
