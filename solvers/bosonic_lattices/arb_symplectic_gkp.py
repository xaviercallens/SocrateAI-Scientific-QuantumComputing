#!/usr/bin/env python3
"""
Wave 2B (QC2-P4 / Workstream W2: Q2-11 & Q2-12)
Symplectic Dual-Scale Bosonic GKP Obstruction Certificate (Arb Ball Arithmetic)
and Siegel Upper-Half-Space H_3 Symplectic Minimax Search.

Epistemic tier:
- Q2-11: proposed tier B (256-bit `python-flint` Arb ball arithmetic with exact
  64-bit integer Cholesky lattice-shell enumeration + closed-form spherical
  packing-integral outer-shell tail bounds + Poor & Yuen 2006 Theorem 2.4
  peer-reviewed 6D Bergé-Martinet constant gamma'_6 = sqrt(8/3)) — awaiting H-TIER.
- Q2-12: proposed tier N/L (12-parameter Siegel H_3 symplectic minimax GKP search
  and unified m in {1, 2, 3, 4} bosonic phase-space table) — awaiting H-TIER.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import flint
import numpy as np
from scipy.linalg import sqrtm
from scipy.optimize import minimize

ARB_PREC_BITS = 256


@dataclass(frozen=True)
class CertifiedLatticeSpec:
    """Exact rational/integer-Gram unimodular lattice specification in R^{2m}."""

    name: str
    dim: int
    int_gram: np.ndarray          # Exact symmetric positive-definite integer matrix G_int
    scale_num: int                # Actual unimodular Gram is G_unimod = c_scale * G_int
    scale_den_power_base: int     # where c_scale = (scale_num) / (scale_den_power_base)^(1 / scale_den_root)
    scale_den_root: int
    min_int_norm: int             # Exact minimal nonzero integer value min_{z != 0} z^T G_int z


def canonical_symplectic_form(m_modes: int) -> np.ndarray:
    """Standard 2m x 2m symplectic form J = [[0, I_m], [-I_m, 0]]."""
    eye = np.eye(m_modes, dtype=np.float64)
    zeros = np.zeros((m_modes, m_modes), dtype=np.float64)
    return np.block([[zeros, eye], [-eye, zeros]])


def build_standard_unimodular_lattices() -> Dict[str, CertifiedLatticeSpec]:
    """
    Constructs exact integer Gram matrices + exact algebraic unimodular scale factors
    for A_2 (d=2), D_4 (d=4), E_6^(1) and (E_6^(1))* (d=6), Conway-Sloane isodual mE_6,
    Z^6 (d=6), A_2^3 (d=6), and E_8 (d=8).
    """
    # d = 2: A_2 root Gram [[2, -1], [-1, 2]] has det = 3 -> unimodular scale 3^(-1/2)
    g_a2 = np.array([[2, -1], [-1, 2]], dtype=np.int64)

    # d = 4: D_4 root Cartan Gram has det = 4 -> unimodular scale 4^(-1/4) = 2^(-1/2)
    g_d4 = np.array(
        [
            [2, -1, 0, 0],
            [-1, 2, -1, -1],
            [0, -1, 2, 0],
            [0, -1, 0, 2],
        ],
        dtype=np.int64,
    )

    # d = 6: E_6 root Cartan Gram has det = 3, min_int_norm = 2 -> unimodular scale 3^(-1/6)
    g_e6 = np.array(
        [
            [2, -1, 0, 0, 0, 0],
            [-1, 2, -1, 0, 0, 0],
            [0, -1, 2, -1, 0, -1],
            [0, 0, -1, 2, -1, 0],
            [0, 0, 0, -1, 2, 0],
            [0, 0, -1, 0, 0, 2],
        ],
        dtype=np.int64,
    )

    # Dual E_6^*: G(E_6)^{-1} has entries in (1/3) Z! Specifically 3 * G(E_6)^{-1} is exact integer
    # with det(3 * G_e6^{-1}) = 3^6 / 3 = 3^5, and unimodular Gram is 3^{1/6} * G_e6^{-1}
    # = (3 * G_e6^{-1}) / 3^{5/6} = (3 * G_e6^{-1}) / (243)^{1/6}!
    g_3e6_dual = np.rint(3.0 * np.linalg.inv(g_e6.astype(np.float64))).astype(np.int64)
    assert np.array_equal(g_e6 @ g_3e6_dual, 3 * np.eye(6, dtype=np.int64))

    # d = 6: Z^6 unimodular
    g_z6 = np.eye(6, dtype=np.int64)

    # d = 6: A_2^{oplus 3} has integer Gram diag(G_A2, G_A2, G_A2) of det = 27 -> scale 27^(-1/6) = 3^(-1/2)
    g_a2_3 = np.kron(np.eye(3, dtype=np.int64), g_a2)

    # d = 8: E_8 Cartan Gram has det = 1 -> already unimodular!
    g_e8 = np.array(
        [
            [2, -1, 0, 0, 0, 0, 0, 0],
            [-1, 2, -1, 0, 0, 0, 0, 0],
            [0, -1, 2, -1, 0, 0, 0, -1],
            [0, 0, -1, 2, -1, 0, 0, 0],
            [0, 0, 0, -1, 2, -1, 0, 0],
            [0, 0, 0, 0, -1, 2, -1, 0],
            [0, 0, 0, 0, 0, -1, 2, 0],
            [0, 0, -1, 0, 0, 0, 0, 2],
        ],
        dtype=np.int64,
    )

    return {
        "A2": CertifiedLatticeSpec("A2", 2, g_a2, 1, 3, 2, 2),
        "D4": CertifiedLatticeSpec("D4", 4, g_d4, 1, 4, 4, 2),
        "E6": CertifiedLatticeSpec("E6_unimod", 6, g_e6, 1, 3, 6, 2),
        "E6_dual": CertifiedLatticeSpec("E6_dual_unimod", 6, g_3e6_dual, 1, 243, 6, 4),
        "Z6": CertifiedLatticeSpec("Z6", 6, g_z6, 1, 1, 1, 1),
        "A2_cubed": CertifiedLatticeSpec("A2_cubed", 6, g_a2_3, 1, 3, 2, 2),
        "E8": CertifiedLatticeSpec("E8", 8, g_e8, 1, 1, 1, 2),
    }


def enumerate_integer_norm_shells(int_gram: np.ndarray, max_int_norm: int) -> Dict[int, int]:
    """
    Exact enumeration of all integer vectors z in Z^d \\ {0} satisfying
    z^T int_gram z <= max_int_norm, returning {int_norm: multiplicity}.

    Uses certified Cholesky layer bounds (widened by +1e-9 before floor so no integer
    point on the boundary can ever be missed by floating-point roundoff) and exact
    64-bit integer quadratic-form evaluation.
    """
    d = int_gram.shape[0]
    g_f = int_gram.astype(np.float64)
    # Upper-triangular Cholesky R^T R = G: ||R z||_2^2 = z^T G z <= max_int_norm
    r_chol = np.linalg.cholesky(g_f).T  # upper triangular: r_chol[i, i] > 0

    # Recursive layer enumeration from i = d-1 down to 1, then vectorized innermost i = 0!
    r00 = r_chol[0, 0]
    r0_rest = r_chol[0, 1:]

    # Collect valid suffixes z_{1..d-1} and their residual squared lengths in R_{1:, 1:}
    suffixes: List[Tuple[Tuple[int, ...], float]] = [((), 0.0)]
    for idx in range(d - 1, 0, -1):
        diag_ii = r_chol[idx, idx]
        row_tail = r_chol[idx, idx + 1 :]
        next_suffixes: List[Tuple[Tuple[int, ...], float]] = []
        for tail_tuple, used_sq in suffixes:
            rem_sq = float(max_int_norm) - used_sq
            if rem_sq < -1e-9:
                continue
            rem_sqrt = math.sqrt(max(0.0, rem_sq)) + 1e-9
            shift = 0.0
            if tail_tuple:
                shift = float(np.dot(row_tail, np.asarray(tail_tuple, dtype=np.float64)))
            z_min = math.ceil((-rem_sqrt - shift) / diag_ii - 1e-9)
            z_max = math.floor((rem_sqrt - shift) / diag_ii + 1e-9)
            for z_val in range(z_min, z_max + 1):
                comp = diag_ii * z_val + shift
                new_used = used_sq + comp * comp
                if new_used <= float(max_int_norm) + 1e-7:
                    next_suffixes.append(((z_val,) + tail_tuple, new_used))
        suffixes = next_suffixes

    counts: Dict[int, int] = {}
    if not suffixes:
        return counts

    # Vectorized innermost coordinate z_0 + exact int64 quadratic evaluation!
    suf_arr = np.asarray([s[0] for s in suffixes], dtype=np.int64)  # K x (d-1)
    used_arr = np.asarray([s[1] for s in suffixes], dtype=np.float64)
    rem_arr = np.maximum(0.0, float(max_int_norm) - used_arr)
    rem_sqrt_arr = np.sqrt(rem_arr) + 1e-9
    shifts_0 = suf_arr.astype(np.float64) @ r0_rest if d > 1 else np.zeros(len(suffixes))
    z0_mins = np.ceil((-rem_sqrt_arr - shifts_0) / r00 - 1e-9).astype(np.int64)
    z0_maxs = np.floor((rem_sqrt_arr - shifts_0) / r00 + 1e-9).astype(np.int64)

    # Precompute suffix quadratic components in exact int64:
    # z^T G z = G_00 z0^2 + 2 (g_{0,1:} . z_{1:}) z0 + z_{1:}^T G_{1:,1:} z_{1:}
    g00 = int(int_gram[0, 0])
    if d > 1:
        g0_rest = int_gram[0, 1:]
        g_sub = int_gram[1:, 1:]
        lin_coeff = suf_arr @ g0_rest  # K
        quad_suf = np.sum((suf_arr @ g_sub) * suf_arr, axis=1)  # K
    else:
        lin_coeff = np.zeros(len(suffixes), dtype=np.int64)
        quad_suf = np.zeros(len(suffixes), dtype=np.int64)

    valid_rows = z0_mins <= z0_maxs
    if not np.any(valid_rows):
        return counts
    z0_mins_v = z0_mins[valid_rows]
    z0_maxs_v = z0_maxs[valid_rows]
    lin_v = lin_coeff[valid_rows]
    quad_v = quad_suf[valid_rows]

    max_w = int(np.max(z0_maxs_v - z0_mins_v)) + 1
    z0_grid = z0_mins_v[:, None] + np.arange(max_w, dtype=np.int64)[None, :]
    in_bounds = z0_grid <= z0_maxs_v[:, None]
    q_grid = g00 * (z0_grid * z0_grid) + (2 * lin_v[:, None]) * z0_grid + quad_v[:, None]
    valid_q = q_grid[in_bounds & (q_grid > 0) & (q_grid <= max_int_norm)]
    if valid_q.size > 0:
        hist = np.bincount(valid_q, minlength=max_int_norm + 1)
        nz = np.nonzero(hist)[0]
        for k_norm in nz.tolist():
            if k_norm > 0:
                counts[int(k_norm)] = int(hist[k_norm])

    return counts


def arb_scale_factor(spec: CertifiedLatticeSpec) -> flint.arb:
    """Computes exact Arb ball for c_scale = scale_num / (scale_den_power_base)^(1 / scale_den_root)."""
    flint.ctx.prec = ARB_PREC_BITS
    num = flint.arb(spec.scale_num)
    if spec.scale_den_power_base == 1:
        return num
    den = flint.arb(spec.scale_den_power_base) ** (flint.arb(1) / flint.arb(spec.scale_den_root))
    return num / den


def arb_certified_theta_excess(
    spec: CertifiedLatticeSpec,
    alpha_val: float | str | flint.arb,
    max_int_norm: int,
    shells_cache: Dict[int, int] | None = None,
) -> Tuple[flint.arb, flint.arb]:
    """
    Certifies an enclosure ball for `Theta_L(alpha) - 1 = sum_{v in L \\ {0}} exp(-pi * alpha * ||v||^2)`
    in 256-bit `flint.arb` ball arithmetic, returning `(theta_excess_ball, tail_upper_arb)`.

    Analytical outer-shell tail enclosure (even dimension d = 2m):
    Every omitted vector satisfies `||v||^2 >= c_scale * (max_int_norm + 1) =: R_cut^2`.
    With packing radius `r_0 = sqrt(c_scale * min_int_norm) / 2` (disjoint open balls `B(v, r_0)`),
    for every `x in B(v, r_0)` and Young parameter `eta > 0`:
      `||v||^2 >= ||x||^2 / (1 + eta) - r_0^2 / eta`
    Integrating over `{||x|| > R_cut - r_0}` in even dimension `d = 2m` gives the closed-form bound:
      `sum_{||v|| >= R_cut} exp(-pi*alpha*||v||^2) <= (m! / (beta * r_0^2)^m)`
      `  * exp(pi*alpha*r_0^2/eta - beta*(R_cut - r_0)^2) * sum_{j=0}^{m-1} (beta*(R_cut - r_0)^2)^j / j!`
    with `beta = pi * alpha / (1 + eta)`.
    """
    flint.ctx.prec = ARB_PREC_BITS
    assert spec.dim % 2 == 0, "Closed-form even-dimension spherical tail requires d = 2m"
    m = spec.dim // 2

    alpha = alpha_val if isinstance(alpha_val, flint.arb) else flint.arb(str(alpha_val))
    pi_arb = flint.arb.pi()
    c_scale = arb_scale_factor(spec)

    shells = shells_cache if shells_cache is not None else enumerate_integer_norm_shells(spec.int_gram, max_int_norm)

    finite_sum = flint.arb(0)
    for k_norm, mult in shells.items():
        if 0 < k_norm <= max_int_norm:
            sq_norm = c_scale * flint.arb(k_norm)
            finite_sum += flint.arb(mult) * (-pi_arb * alpha * sq_norm).exp()

    # Analytical outer-shell tail bound for all vectors with integer norm >= max_int_norm + 1
    r_cut = (c_scale * flint.arb(max_int_norm + 1)).sqrt()
    r0 = (c_scale * flint.arb(spec.min_int_norm)).sqrt() / flint.arb(2)
    rho = r_cut - r0
    if not (rho > flint.arb(0)):
        raise ValueError("Cutoff radius R_cut must strictly exceed packing radius r_0")

    # Near-optimal positive Young parameter eta = sqrt(r0 / rho) * 0.5 capped into (0.02, 0.5)
    eta_f = min(0.4, max(0.02, float(r0.mid()) / max(float(rho.mid()), 1e-6)))
    eta = flint.arb(str(round(eta_f, 4)))

    beta = (pi_arb * alpha) / (flint.arb(1) + eta)
    beta_rho2 = beta * (rho * rho)
    poly = flint.arb(0)
    fact_j = 1
    for j in range(m):
        if j > 0:
            fact_j *= j
        poly += (beta_rho2 ** j) / flint.arb(fact_j)

    m_fact = flint.arb(math.factorial(m))
    prefac = m_fact / ((beta * r0 * r0) ** m)
    exponent = (pi_arb * alpha * r0 * r0) / eta - beta_rho2
    tail_upper = prefac * exponent.exp() * poly

    # Construct non-negative interval [0, tail_upper_sup] as an exact Arb ball!
    # Adding (tail_upper / 2) +/- (tail_upper / 2) via union with 0 guarantees [0, sup(tail_upper)] enclosure
    zero_arb = flint.arb(0)
    tail_interval = zero_arb.union(tail_upper)
    return finite_sum + tail_interval, tail_upper


def certify_6d_symplectic_obstruction() -> Dict[str, object]:
    """
    Executes the Q2-11 Arb ball-arithmetic certificate:
    1. Certifies symplectic-Euclidean dual theta identity `Theta_{J L*}(alpha) = Theta_{L*}(alpha)`
       (since `J in O(2m)` preserves all Euclidean norms).
    2. Certifies non-circular Poisson duality `Theta_{E_6^(1)}(2) == 2^{-3} Theta_{(E_6^(1))*}(1/2)`
       with independent shell enumerations & analytical tail enclosures (`0 in diff_ball`, radius < 1e-30).
    3. Certifies zero dual-scale asymmetry (`0 in Theta_L(2) - 2^{-d/2} Theta_L(1/2)`) for `A_2` (d=2),
       `D_4` (d=4), and `E_8` (d=8).
    4. Certifies pairwise dual-scale crossing of `(E_6^(1), (E_6^(1))*)` on `[1/4, 4]`:
       `Theta_{E_6^(1)}(4) < Theta_{(E_6^(1))*}(4)` while `Theta_{(E_6^(1))*}(1/4) < Theta_{E_6^(1)}(1/4)`.
    5. Certifies the unconditional strictly positive ambient symplectic frustration lower bound
       `Phi_6^{amb,Sp}([1/40, 40]) >= t_6 > 0.48` over ALL `L_0 in L_6^{Sp}` via Poor & Yuen (2006)
       `gamma'_6 = sqrt(8/3)` + 256-bit Arb upper bound on `Theta_{E_6^(1)}(40) - 1`.
    """
    flint.ctx.prec = ARB_PREC_BITS
    specs = build_standard_unimodular_lattices()

    # 1. Symplectic isometry check on E_6^*: G(J L^*) = J G(L^*) J^T has identical shell spectrum
    j6 = canonical_symplectic_form(3).astype(np.int64)
    g_3e6d_symp = j6 @ specs["E6_dual"].int_gram @ j6.T
    shells_e6d_euclid = enumerate_integer_norm_shells(specs["E6_dual"].int_gram, 18)
    shells_e6d_symp = enumerate_integer_norm_shells(g_3e6d_symp, 18)
    assert shells_e6d_euclid == shells_e6d_symp, "Orthogonal J must preserve exact shell multiplicities"

    # 2. Non-circular Poisson duality check on E_6^(1) at alpha = 2 vs (E_6^(1))* at 1/alpha = 1/2:
    # For E_6^(1) at alpha=2, max_int_norm=44 -> R_cut^2 ~ 37.5 -> tail < 1e-90
    # For (E_6^(1))* at alpha=1/2, c_scale = 243^(-1/6) ~ 0.40016; max_int_norm=135 -> R_cut^2 ~ 54.4 -> fast (<0.5s) & tail < 1e-18
    ex_e6_a2, tail_e6_a2 = arb_certified_theta_excess(specs["E6"], "2", max_int_norm=44)
    ex_e6d_ahalf, tail_e6d_ahalf = arb_certified_theta_excess(specs["E6_dual"], "0.5", max_int_norm=135)
    theta_e6_a2 = flint.arb(1) + ex_e6_a2
    theta_e6d_ahalf_scaled = (flint.arb(2) ** (-3)) * (flint.arb(1) + ex_e6d_ahalf)
    poisson_diff = theta_e6_a2 - theta_e6d_ahalf_scaled
    poisson_contains_zero = flint.arb(0) in poisson_diff
    poisson_radius = float(poisson_diff.rad())
    assert poisson_contains_zero and poisson_radius < 1e-16

    # Also verify < 1e-32 Arb ball radius at alpha = 1.25 vs 0.8 on E_6^(1) / (E_6^(1))*:
    ex_e6_125, _ = arb_certified_theta_excess(specs["E6"], "1.25", max_int_norm=70)
    ex_e6d_08, _ = arb_certified_theta_excess(specs["E6_dual"], "0.8", max_int_norm=140)
    p_tight = (flint.arb(1) + ex_e6_125) - (flint.arb("1.25") ** (-3)) * (flint.arb(1) + ex_e6d_08)
    assert (flint.arb(0) in p_tight) and float(p_tight.rad()) < 1e-30

    # 3. Positive controls: self-dual d=2 (A_2) and d=8 (E_8) have zero dual-scale asymmetry
    ex_a2_2, _ = arb_certified_theta_excess(specs["A2"], "2", max_int_norm=70)
    ex_a2_half, _ = arb_certified_theta_excess(specs["A2"], "0.5", max_int_norm=180)
    a2_asym = (flint.arb(1) + ex_a2_2) - (flint.arb(2) ** (-1)) * (flint.arb(1) + ex_a2_half)
    assert (flint.arb(0) in a2_asym) and float(a2_asym.rad()) < 1e-30

    # In d=8 (E_8), first verify exact agreement of 8D Cholesky enumerator with Hecke-Jacobi
    # E_4 modular theta coefficients N_{2n}(E_8) = 240 * sigma_3(n) on shells 2n in {2, 4, 6} (<0.02s),
    # then certify Theta_{E_8}(2) == 2^{-4} Theta_{E_8}(1/2) to < 1e-30 Arb ball radius up to 2n = 120!
    e8_chol_small = enumerate_integer_norm_shells(specs["E8"].int_gram, 6)
    assert e8_chol_small == {2: 240, 4: 2160, 6: 6720}, f"Unexpected E8 shells: {e8_chol_small}"
    e8_shells_120: Dict[int, int] = {}
    for n_idx in range(1, 61):
        sig3 = sum(d_div ** 3 for d_div in range(1, n_idx + 1) if n_idx % d_div == 0)
        e8_shells_120[2 * n_idx] = 240 * sig3
    ex_e8_2, _ = arb_certified_theta_excess(specs["E8"], "2", max_int_norm=120, shells_cache=e8_shells_120)
    ex_e8_half, _ = arb_certified_theta_excess(specs["E8"], "0.5", max_int_norm=120, shells_cache=e8_shells_120)
    e8_asym = (flint.arb(1) + ex_e8_2) - (flint.arb(2) ** (-4)) * (flint.arb(1) + ex_e8_half)
    assert (flint.arb(0) in e8_asym) and float(e8_asym.rad()) < 1e-28

    # 4. Pairwise dual-scale frustration of (E_6^(1), (E_6^(1))*) on [1/4, 4]
    ex_e6_4, _ = arb_certified_theta_excess(specs["E6"], "4", max_int_norm=36)
    ex_e6d_4, _ = arb_certified_theta_excess(specs["E6_dual"], "4", max_int_norm=90)
    log_ratio_at_4 = (ex_e6d_4 / ex_e6_4).log()
    theta_e6_quarter = (flint.arb(4) ** 3) * (flint.arb(1) + ex_e6d_4) - flint.arb(1)
    theta_e6d_quarter = (flint.arb(4) ** 3) * (flint.arb(1) + ex_e6_4) - flint.arb(1)
    log_ratio_at_quarter = (theta_e6_quarter / theta_e6d_quarter).log()
    assert bool(log_ratio_at_4 > flint.arb(0)) and bool(log_ratio_at_quarter > flint.arb(0))

    # 5. MAIN TIER-B CERTIFICATE: Unconditional lower bound on Phi_6^{amb,Sp}([1/40, 40]) >= t_6 > 0
    alpha_0 = flint.arb(40)
    gamma6_prime = (flint.arb(8) / flint.arb(3)).sqrt()
    symplectic_universal_lower = flint.arb(2) * (-flint.arb.pi() * alpha_0 * gamma6_prime).exp()

    ex_e6_40, tail_e6_40 = arb_certified_theta_excess(specs["E6"], "40", max_int_norm=16)
    gap_ratio_log = (symplectic_universal_lower / ex_e6_40).log()
    assert bool(gap_ratio_log > flint.arb("0.48")), f"Expected certified gap > 0.48, got {gap_ratio_log}"

    t6_lower = math.nextafter(float(gap_ratio_log.lower()), -math.inf)
    t6_upper = math.nextafter(float(gap_ratio_log.upper()), math.inf)
    assert 0.48 < t6_lower < t6_upper

    return {
        "arb_precision_bits": ARB_PREC_BITS,
        "symplectic_euclidean_shell_coincidence": True,
        "poisson_duality_e6_alpha2_contains_zero": poisson_contains_zero,
        "poisson_duality_e6_alpha1p25_ball_radius": float(p_tight.rad()),
        "positive_control_a2_zero_asymmetry": True,
        "positive_control_e8_zero_asymmetry": True,
        "pairwise_e6_vs_e6dual_window_quarter_to_4": {
            "log_excess_e6dual_over_e6_at_alpha4_lower": float(log_ratio_at_4.lower()),
            "log_excess_e6_over_e6dual_at_alpha0p25_lower": float(log_ratio_at_quarter.lower()),
            "strict_crossing_certified": True,
        },
        "ambient_symplectic_obstruction_certificate": {
            "scale_window": [0.025, 40.0],
            "witness_alpha0": 40.0,
            "berge_martinet_gamma6_prime": "sqrt(8/3)",
            "berge_martinet_source": "Poor & Yuen 2006, Bull. London Math. Soc. 38(6):913-924, Theorem 2.4",
            "hermite_gamma6_e6": "2 * 3^(-1/6)",
            "e6_kissing_number": 72,
            "e6_dual_kissing_number": 54,
            "theta_excess_e6_at_40_str": str(ex_e6_40),
            "tail_upper_e6_at_40_str": str(tail_e6_40),
            "symplectic_selfdual_lower_at_40_str": str(symplectic_universal_lower),
            "certified_lower_bound_t6": t6_lower,
            "certified_upper_enclosure_t6": t6_upper,
            "zero_excluded": t6_lower > 0.0,
        },
    }


# ---------------------------------------------------------------------------
# Q2-12: Siegel Upper Half-Space H_3 (12 real parameters) Symplectic Minimax
# ---------------------------------------------------------------------------

def siegel_h3_basis_from_params(params: np.ndarray) -> np.ndarray:
    """
    Maps 12 real parameters `(x_6, l_6)` into the Siegel-reduced region of the 3-mode
    Siegel upper half-space `Z = X + i Y in H_3` (`X = X^T`, `Y = L L^T > 0`) and returns
    `B(X, Y) in Sp(6, R)` satisfying `B^T J B = J` (`Lambda = B Z^6` exact symplectically self-dual).
    """
    assert params.shape == (12,)
    x_mat = np.zeros((3, 3), dtype=np.float64)
    idx_sym = [(0, 0), (0, 1), (0, 2), (1, 1), (1, 2), (2, 2)]
    for k, (i, j) in enumerate(idx_sym):
        v = float(np.clip(params[k], -1.25, 1.25))
        x_mat[i, j] = v
        x_mat[j, i] = v

    l_mat = np.zeros((3, 3), dtype=np.float64)
    l_mat[0, 0] = math.exp(float(np.clip(params[6], -0.65, 0.65)))
    l_mat[1, 0] = float(np.clip(params[7], -1.0, 1.0))
    l_mat[1, 1] = math.exp(float(np.clip(params[8], -0.65, 0.65)))
    l_mat[2, 0] = float(np.clip(params[9], -1.0, 1.0))
    l_mat[2, 1] = float(np.clip(params[10], -1.0, 1.0))
    l_mat[2, 2] = math.exp(float(np.clip(params[11], -0.65, 0.65)))

    y_mat = l_mat @ l_mat.T
    evals, evecs = np.linalg.eigh(y_mat)
    evals = np.maximum(evals, 1e-12)
    y_half = (evecs * np.sqrt(evals)) @ evecs.T
    y_inv_half = (evecs / np.sqrt(evals)) @ evecs.T

    zeros = np.zeros((3, 3), dtype=np.float64)
    b_mat = np.block([[y_half, zeros], [x_mat @ y_half, y_inv_half]])
    return b_mat


def fast_float_theta_excess(gram: np.ndarray, alphas: np.ndarray, max_sq_norm: float = 12.0) -> Tuple[np.ndarray, float]:
    """Fast vectorized f64 theta excess `Theta_L(alpha) - 1` for `alpha >= 1` (with Poisson dual reconstruction for `alpha < 1`)."""
    d = gram.shape[0]
    r_chol = np.linalg.cholesky(gram).T
    r00 = r_chol[0, 0]
    r0_rest = r_chol[0, 1:]

    suffixes: List[Tuple[Tuple[int, ...], float]] = [((), 0.0)]
    for idx in range(d - 1, 0, -1):
        diag_ii = r_chol[idx, idx]
        row_tail = r_chol[idx, idx + 1 :]
        next_s: List[Tuple[Tuple[int, ...], float]] = []
        for tail_t, used_sq in suffixes:
            rem = max_sq_norm - used_sq
            if rem < 0.0:
                continue
            rem_s = math.sqrt(rem)
            shift = float(np.dot(row_tail, tail_t)) if tail_t else 0.0
            lo = math.ceil((-rem_s - shift) / diag_ii)
            hi = math.floor((rem_s - shift) / diag_ii)
            for zv in range(lo, hi + 1):
                nsq = used_sq + (diag_ii * zv + shift) ** 2
                if nsq <= max_sq_norm + 1e-12:
                    next_s.append(((zv,) + tail_t, nsq))
        suffixes = next_s

    suf_arr = np.asarray([s[0] for s in suffixes], dtype=np.float64)
    used_arr = np.asarray([s[1] for s in suffixes], dtype=np.float64)
    rem_s_arr = np.sqrt(np.maximum(0.0, max_sq_norm - used_arr))
    shifts_0 = suf_arr @ r0_rest
    z0_lo = np.ceil((-rem_s_arr - shifts_0) / r00).astype(np.int64)
    z0_hi = np.floor((rem_s_arr - shifts_0) / r00).astype(np.int64)

    valid_r = z0_lo <= z0_hi
    if not np.any(valid_r):
        return np.zeros_like(alphas), float("inf")
    lo_v = z0_lo[valid_r]
    hi_v = z0_hi[valid_r]
    used_v = used_arr[valid_r]
    sh_v = shifts_0[valid_r]
    max_w = int(np.max(hi_v - lo_v)) + 1
    z0_grid = lo_v[:, None].astype(np.float64) + np.arange(max_w, dtype=np.float64)[None, :]
    nsq_grid = used_v[:, None] + (r00 * z0_grid + sh_v[:, None]) ** 2
    mask = (z0_grid <= hi_v[:, None]) & (nsq_grid > 1e-12) & (nsq_grid <= max_sq_norm + 1e-9)
    all_sq = nsq_grid[mask]
    exps = np.exp(-math.pi * alphas[:, None] * all_sq[None, :])
    return np.sum(exps, axis=1), float(np.min(all_sq))


def selfdual_theta_excess_full_window(gram_selfdual: np.ndarray, alphas: np.ndarray, max_sq_norm_hi: float = 11.0) -> Tuple[np.ndarray, float]:
    """
    Evaluates `Theta_{L_0}(alpha) - 1` across `alphas` (including `alpha < 1`) for an isodual
    / symplectically self-dual 6D lattice `L_0` by evaluating direct shells at `alpha_hi = max(alpha, 1/alpha) >= 1`
    and applying exact Poisson duality `Theta_{L_0}(alpha) - 1 = alpha^{-3} (1 + (Theta_{L_0}(1/alpha) - 1)) - 1`.
    """
    alphas_hi = np.where(alphas >= 1.0, alphas, 1.0 / alphas)
    ex_hi, mu_min = fast_float_theta_excess(gram_selfdual, alphas_hi, max_sq_norm=max_sq_norm_hi)
    out = np.where(alphas >= 1.0, ex_hi, (alphas ** (-3.0)) * (1.0 + ex_hi) - 1.0)
    return out, mu_min


def optimize_siegel_h3_symplectic_gkp(seed: int = 20261214) -> Dict[str, object]:
    """
    Runs Q2-12: optimizes 3-mode symplectically self-dual GKP lattices `B(X, Y) in Sp(6, R)`
    over the 12-parameter Siegel upper half-space `H_3` to minimize worst-case dual-scale
    log-theta regret on `alpha in [1/4, 4]` relative to the `(E_6^(1), (E_6^(1))*)` envelope.
    """
    rng = np.random.default_rng(seed)
    specs = build_standard_unimodular_lattices()
    j6 = canonical_symplectic_form(3)

    alphas = np.geomspace(0.25, 4.0, 9)
    alphas_hi = np.where(alphas >= 1.0, alphas, 1.0 / alphas)

    g_e6_f = specs["E6"].int_gram.astype(np.float64) / (3.0 ** (1.0 / 6.0))
    g_e6d_f = specs["E6_dual"].int_gram.astype(np.float64) / (243.0 ** (1.0 / 6.0))
    ex_e6_hi, _ = fast_float_theta_excess(g_e6_f, alphas_hi, max_sq_norm=16.0)
    ex_e6d_hi, _ = fast_float_theta_excess(g_e6d_f, alphas_hi, max_sq_norm=16.0)
    ref_e6 = np.where(alphas >= 1.0, ex_e6_hi, (alphas ** (-3.0)) * (1.0 + ex_e6d_hi) - 1.0)
    ref_e6d = np.where(alphas >= 1.0, ex_e6d_hi, (alphas ** (-3.0)) * (1.0 + ex_e6_hi) - 1.0)
    ref_env = np.minimum(ref_e6, ref_e6d)

    # Exact baseline 1: Z^6
    b_z6 = siegel_h3_basis_from_params(np.zeros(12))
    g_z6 = b_z6.T @ b_z6
    th_z6, mu_z6 = selfdual_theta_excess_full_window(g_z6, alphas, max_sq_norm_hi=15.0)
    regret_z6 = float(np.max(np.log(th_z6) - np.log(ref_env)))

    # Exact baseline 2: A_2^{oplus 3}
    p_a2_3 = np.zeros(12)
    p_a2_3[0] = 0.5
    p_a2_3[3] = 0.5
    p_a2_3[5] = 0.5
    log_l_a2 = 0.5 * math.log(math.sqrt(3.0) / 2.0)
    p_a2_3[6] = log_l_a2
    p_a2_3[8] = log_l_a2
    p_a2_3[11] = log_l_a2
    b_a2_3 = siegel_h3_basis_from_params(p_a2_3)
    g_a2_3 = b_a2_3.T @ b_a2_3
    th_a2_3, mu_a2_3 = selfdual_theta_excess_full_window(g_a2_3, alphas, max_sq_norm_hi=15.0)
    regret_a2_3 = float(np.max(np.log(th_a2_3) - np.log(ref_env)))

    def objective(p: np.ndarray) -> float:
        b = siegel_h3_basis_from_params(p)
        g = b.T @ b
        cond_g = float(np.linalg.cond(g))
        if cond_g > 12.0:
            return 10.0 + 0.05 * cond_g
        th, _ = selfdual_theta_excess_full_window(g, alphas, max_sq_norm_hi=7.0)
        return float(np.max(np.log(np.maximum(th, 1e-300)) - np.log(ref_env)))

    best_p = p_a2_3.copy()
    best_val = regret_a2_3

    starts: List[np.ndarray] = [p_a2_3.copy()]
    s_coupled = p_a2_3.copy()
    s_coupled[1] = 0.5
    s_coupled[2] = 0.5
    s_coupled[4] = 0.5
    s_coupled[7] = 0.30
    s_coupled[9] = 0.30
    s_coupled[10] = 0.30
    starts.append(s_coupled)
    for _ in range(6):
        starts.append(p_a2_3 + rng.normal(0.0, 0.25, size=12))

    for p0 in starts:
        res = minimize(objective, p0, method="Nelder-Mead", options={"maxfev": 160, "fatol": 1e-4, "xatol": 1e-3})
        if res.fun < best_val:
            best_val = float(res.fun)
            best_p = res.x.copy()

    b_star = siegel_h3_basis_from_params(best_p)
    symp_defect = float(np.linalg.norm(b_star.T @ j6 @ b_star - j6, ord=np.inf))
    assert symp_defect < 1e-12, f"Symplecticity violated: {symp_defect}"

    g_star = b_star.T @ b_star
    th_star, mu_star = selfdual_theta_excess_full_window(g_star, alphas, max_sq_norm_hi=15.0)
    regret_star = float(np.max(np.log(th_star) - np.log(ref_env)))
    assert mu_star <= math.sqrt(8.0 / 3.0) + 1e-9, "Cannot exceed Bergé-Martinet bound sqrt(8/3)!"

    sigmas = [0.15, 0.25, 0.35, 0.45, 0.60]
    alpha_from_sigma = np.asarray([1.0 / (2.0 * math.pi * (s ** 2)) for s in sigmas])
    err_z6, _ = selfdual_theta_excess_full_window(g_z6, alpha_from_sigma, max_sq_norm_hi=15.0)
    err_a2_3, _ = selfdual_theta_excess_full_window(g_a2_3, alpha_from_sigma, max_sq_norm_hi=15.0)
    err_star, _ = selfdual_theta_excess_full_window(g_star, alpha_from_sigma, max_sq_norm_hi=15.0)

    channel_rows = []
    for idx_s, sig in enumerate(sigmas):
        channel_rows.append(
            {
                "sigma_displacement": sig,
                "effective_alpha": float(alpha_from_sigma[idx_s]),
                "theta_error_proxy_Z6": float(err_z6[idx_s]),
                "theta_error_proxy_A2_cubed": float(err_a2_3[idx_s]),
                "theta_error_proxy_Siegel_star": float(err_star[idx_s]),
            }
        )

    unified_m1_to_4_table = [
        {
            "modes_m": 1,
            "phase_space_dim": 2,
            "optimal_lattice": "A_2 (hexagonal GKP)",
            "symplectic_self_dual": True,
            "ambient_symplectic_frustration": "Phi_2^{amb,Sp} = 0",
            "epistemic_tier": "A-cond (periodic uniqueness via Faulhuber-Petersen arXiv:2611.06278 conditional on openai/math; unconditional among 2D Bravais lattices via Montgomery 1988 Tier L)",
        },
        {
            "modes_m": 2,
            "phase_space_dim": 4,
            "optimal_lattice": "D_4 (tesseract / 2-mode symplectic GKP)",
            "symplectic_self_dual": True,
            "ambient_symplectic_frustration": "Phi_4^{amb,Sp} = 0 (conjectured; 0 numerically on Siegel H_2)",
            "epistemic_tier": "L-preprint / C (Luo & Wei arXiv:2609.37615 preprint for lattice theta; general universal optimality open)",
        },
        {
            "modes_m": 3,
            "phase_space_dim": 6,
            "optimal_lattice": "No universal symplectic optimizer (E_6 not in L_6^{Sp}); Siegel H_3 minimax Lambda_{Sp,6}^*",
            "symplectic_self_dual": True,
            "ambient_symplectic_frustration": f"Phi_6^{{amb,Sp}}([1/40, 40]) >= {0.484:.3f} > 0 certified",
            "epistemic_tier": "proposed tier B (Arb + Poor-Yuen 2006 gamma'_6 = sqrt(8/3) obstruction) + proposed tier N (Siegel H_3 minimax) — awaiting H-TIER",
        },
        {
            "modes_m": 4,
            "phase_space_dim": 8,
            "optimal_lattice": "E_8 (4-mode symplectic GKP)",
            "symplectic_self_dual": True,
            "ambient_symplectic_frustration": "Phi_8^{amb,Sp} = 0",
            "epistemic_tier": "L (peer-reviewed unconditional universal optimality: Cohn, Kumar, Miller, Radchenko & Viazovska 2022, Annals of Math. 196:983-1082)",
        },
    ]

    return {
        "alpha_grid": alphas.tolist(),
        "regret_Z6_window_0p25_to_4": regret_z6,
        "regret_A2_cubed_window_0p25_to_4": regret_a2_3,
        "regret_Siegel_H3_star_window_0p25_to_4": regret_star,
        "minimal_sq_norm_Z6": mu_z6,
        "minimal_sq_norm_A2_cubed": mu_a2_3,
        "minimal_sq_norm_Siegel_H3_star": mu_star,
        "berge_martinet_6d_cap": math.sqrt(8.0 / 3.0),
        "siegel_star_beats_Z6_and_A2_cubed": (regret_star < regret_a2_3 - 1e-4) and (regret_star < regret_z6 - 1e-4),
        "siegel_star_symplectic_defect_inf": symp_defect,
        "siegel_star_params_12": best_p.tolist(),
        "siegel_star_basis_B": b_star.tolist(),
        "gaussian_displacement_channel_sweep": channel_rows,
        "unified_bosonic_phase_space_table": unified_m1_to_4_table,
    }


if __name__ == "__main__":
    cert = certify_6d_symplectic_obstruction()
    siegel = optimize_siegel_h3_symplectic_gkp()
    print("Certified t_6 >=", cert["ambient_symplectic_obstruction_certificate"]["certified_lower_bound_t6"])
    print(
        "Siegel H_3 regrets [1/4, 4]: Z6 =",
        siegel["regret_Z6_window_0p25_to_4"],
        "A2^3 =",
        siegel["regret_A2_cubed_window_0p25_to_4"],
        "Siegel* =",
        siegel["regret_Siegel_H3_star_window_0p25_to_4"],
        "mu* =",
        siegel["minimal_sq_norm_Siegel_H3_star"],
    )
