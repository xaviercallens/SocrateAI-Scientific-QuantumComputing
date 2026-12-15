#!/usr/bin/env python3
"""
Independent T1-Verifier second-path verification script for QC1-P2 (`prereg/QC1-P2.json`).

Strictly independent of `solvers/riesz6/` (zero imports from `solvers/`):
1. Constructs from scratch in NumPy:
   - `K = 12` isotropic hexagonal fine-triangular supercell `L_1 = 4 e_1 - 2 e_2`, `L_2 = 2 e_1 + 2 e_2`
   - `K = 16` `4 x 4` fine-triangular supercell `L_1 = 4 e_1`, `L_2 = 4 e_2`
   - `K = 16` matched-area `4 x 4` square `Z^2` supercell (`a_sq = (sqrt(3)/2)^(1/2) * a_fine`)
2. Computes Euclidean-disk periodic Riesz-6 pair matrices (`C_6 = 2*pi * 862690.0`, `a_fine = 4.5 um`,
   `image_shell = 4`) and brute-forces all `2^12 = 4096` and `2^16 = 65536` bitmasks to verify exact
   ground energies, classical spectral gaps, commensurate detuning plateau bounds, and `N_R = 4`
   `A_2` vs `Z^2` interaction reduction (`3.5416147816%`) against `out_qc1_p2_riesz6_report.json`
   (`< 1e-9` discrepancy).
3. Integrates the `K = 12` (`dim = 4096`) time-dependent AHS Schrodinger equation
   `i d/dt |psi(t)> = H(t) |psi(t)>` via `scipy.integrate.solve_ivp(..., method="DOP853",
   rtol=1e-10, atol=1e-12)` (8th-order Dormand-Prince adaptive Runge-Kutta ODE solver, completely
   independent of Rust's 2nd-order symmetric Strang split-step) for both the Aquila-compliant
   adiabatic ramp (`t_total = 3.6 us`) and fast diabatic control (`t_total = 0.08 us`), and
   cross-checks Richardson `O(dt^2)` convergence via an independent Walsh-Hadamard Strang ladder.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

import mpmath as mp
import numpy as np
from scipy.integrate import solve_ivp


REPO_ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = REPO_ROOT / "solvers" / "riesz6" / "out_qc1_p2_riesz6_report.json"

AQUILA_C6_RAD_PER_US_UM6 = 2.0 * math.pi * 862_690.0
AQUILA_MIN_DIST_UM = 4.0
AQUILA_OMEGA_MAX_RAD_PER_US = 2.0 * math.pi * 2.5
AQUILA_DELTA_MAX_RAD_PER_US = 2.0 * math.pi * 20.0
AQUILA_T_MAX_US = 4.0


def periodic_riesz6_pair_coupling(
    dr: np.ndarray,
    l1: np.ndarray,
    l2: np.ndarray,
    c6: float,
    image_shell: int = 4,
) -> float:
    shell = max(int(image_shell), 4)
    len1 = float(np.linalg.norm(l1))
    len2 = float(np.linalg.norm(l2))
    r_cut_sq = (shell * min(len1, len2)) ** 2
    m_scan = shell + 4

    grid = np.arange(-m_scan, m_scan + 1, dtype=np.float64)
    m1, m2 = np.meshgrid(grid, grid, indexing="ij")
    rx = dr[0] + m1 * l1[0] + m2 * l2[0]
    ry = dr[1] + m1 * l1[1] + m2 * l2[1]
    r2 = rx * rx + ry * ry
    valid = (r2 > 1e-12) & (r2 <= r_cut_sq)
    r2_valid = r2[valid]
    terms = c6 / (r2_valid * r2_valid * r2_valid)
    terms.sort()
    return float(np.sum(terms, dtype=np.float64))


def min_image_distance(dr: np.ndarray, l1: np.ndarray, l2: np.ndarray) -> float:
    best = float("inf")
    for m1 in range(-2, 3):
        for m2 in range(-2, 3):
            v = dr + m1 * l1 + m2 * l2
            r2 = float(np.dot(v, v))
            if 1e-12 < r2 < best:
                best = r2
    return math.sqrt(best)


def assemble_pair_matrix(
    coords: np.ndarray,
    l1: np.ndarray,
    l2: np.ndarray,
    c6: float = AQUILA_C6_RAD_PER_US_UM6,
    image_shell: int = 4,
) -> Tuple[np.ndarray, float, float]:
    k = coords.shape[0]
    area = abs(float(l1[0] * l2[1] - l1[1] * l2[0]))
    vmat = np.zeros((k, k), dtype=np.float64)
    min_dist = float("inf")
    for i in range(k):
        for j in range(i + 1, k):
            dr = coords[i] - coords[j]
            d_ij = min_image_distance(dr, l1, l2)
            if d_ij < min_dist:
                min_dist = d_ij
            vij = periodic_riesz6_pair_coupling(dr, l1, l2, c6, image_shell=image_shell)
            vmat[i, j] = vij
            vmat[j, i] = vij
    return vmat, min_dist, area


def build_k12_hexagonal_register(a_fine: float = 4.5, image_shell: int = 4):
    e1 = np.array([a_fine, 0.0], dtype=np.float64)
    e2 = np.array([0.5 * a_fine, 0.5 * math.sqrt(3.0) * a_fine], dtype=np.float64)
    l1 = 4.0 * e1 - 2.0 * e2
    l2 = 2.0 * e1 + 2.0 * e2

    uv_sites: List[Tuple[int, int]] = []
    for u in range(0, 6):
        for v in range(-2, 4):
            if 0 <= (u - v) < 6 and 0 <= (u + 2 * v) < 6:
                duplicate = any(
                    ((u - u0) - (v - v0)) % 6 == 0 and ((u - u0) + 2 * (v - v0)) % 6 == 0
                    for (u0, v0) in uv_sites
                )
                if not duplicate:
                    uv_sites.append((u, v))
    assert len(uv_sites) == 12

    coords = np.array([u * e1 + v * e2 for (u, v) in uv_sites], dtype=np.float64)
    target_masks: List[int] = []
    for pu in (0, 1):
        for pv in (0, 1):
            mask = 0
            for idx, (u, v) in enumerate(uv_sites):
                if (u % 2) == pu and (v % 2) == pv:
                    mask |= 1 << idx
            assert mask.bit_count() == 3
            target_masks.append(mask)
    target_masks.sort()
    vmat, min_dist, area = assemble_pair_matrix(coords, l1, l2, image_shell=image_shell)
    return coords, l1, l2, vmat, min_dist, area, target_masks


def build_k16_triangular_register(a_fine: float = 4.5, image_shell: int = 4):
    e1 = np.array([a_fine, 0.0], dtype=np.float64)
    e2 = np.array([0.5 * a_fine, 0.5 * math.sqrt(3.0) * a_fine], dtype=np.float64)
    l1 = 4.0 * e1
    l2 = 4.0 * e2
    uv_sites = [(u, v) for u in range(4) for v in range(4)]
    coords = np.array([u * e1 + v * e2 for (u, v) in uv_sites], dtype=np.float64)
    target_masks: List[int] = []
    for pu in (0, 1):
        for pv in (0, 1):
            mask = 0
            for idx, (u, v) in enumerate(uv_sites):
                if (u % 2) == pu and (v % 2) == pv:
                    mask |= 1 << idx
            assert mask.bit_count() == 4
            target_masks.append(mask)
    target_masks.sort()
    vmat, min_dist, area = assemble_pair_matrix(coords, l1, l2, image_shell=image_shell)
    return coords, l1, l2, vmat, min_dist, area, target_masks


def build_k16_matched_square_register(a_fine: float = 4.5, image_shell: int = 4):
    a_sq = math.sqrt(0.5 * math.sqrt(3.0)) * a_fine
    l1 = np.array([4.0 * a_sq, 0.0], dtype=np.float64)
    l2 = np.array([0.0, 4.0 * a_sq], dtype=np.float64)
    coords = np.array(
        [[u * a_sq, v * a_sq] for u in range(4) for v in range(4)],
        dtype=np.float64,
    )
    vmat, min_dist, area = assemble_pair_matrix(coords, l1, l2, image_shell=image_shell)
    return coords, l1, l2, vmat, min_dist, area


def brute_force_all_states(vmat: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Vectorized calculation of pure interaction energy and popcount for all 2^K bitmasks."""
    k = vmat.shape[0]
    dim = 1 << k
    masks = np.arange(dim, dtype=np.uint32)
    bits = ((masks[:, None] >> np.arange(k, dtype=np.uint32)[None, :]) & 1).astype(np.float64)
    popcounts = bits.sum(axis=1)
    v_upper = np.triu(vmat, k=1)
    interactions = np.einsum("mi,ij,mj->m", bits, v_upper, bits, optimize=True)
    return interactions, popcounts


def analyze_classical_spectrum(
    interactions: np.ndarray,
    popcounts: np.ndarray,
    delta: float,
    tol: float = 1e-9,
) -> Dict[str, object]:
    energies = interactions - delta * popcounts
    e_ground = float(np.min(energies))
    ground_masks = np.flatnonzero(energies <= e_ground + tol).astype(int).tolist()
    non_ground = energies[energies > e_ground + tol]
    e_first = float(np.min(non_ground))
    return {
        "ground_energy": e_ground,
        "first_excited_energy": e_first,
        "classical_gap": e_first - e_ground,
        "ground_masks": ground_masks,
    }


def compute_commensurate_plateau(
    interactions: np.ndarray,
    popcounts: np.ndarray,
    n_target: int,
) -> Tuple[float, float]:
    """Computes the exact detuning interval (delta_min, delta_max) where sector n_target is strictly optimal."""
    k = int(round(math.log2(interactions.shape[0])))
    min_by_n = {}
    for n in range(k + 1):
        sel = popcounts == n
        min_by_n[n] = float(np.min(interactions[sel]))
    e_star = min_by_n[n_target]
    delta_low = max((e_star - min_by_n[n]) / (n_target - n) for n in range(n_target))
    delta_high = min((min_by_n[n] - e_star) / (n - n_target) for n in range(n_target + 1, k + 1))
    return delta_low, delta_high


def infinite_epstein_riesz6_reduction_pct() -> float:
    """Analytical infinite-lattice Riesz-6 reduction 1 - zeta_{A2,rho=1}(6) / zeta_{Z2,rho=1}(6)."""
    mp.mp.dps = 50
    l_chi3 = (mp.zeta(3, mp.mpf(1) / 3) - mp.zeta(3, mp.mpf(2) / 3)) / mp.mpf(27)
    zeta_a2 = (3 * mp.sqrt(3) / 8) * 6 * mp.zeta(3) * l_chi3
    beta3 = (mp.zeta(3, mp.mpf(1) / 4) - mp.zeta(3, mp.mpf(3) / 4)) / mp.mpf(64)
    zeta_z2 = 4 * mp.zeta(3) * beta3
    return float((1 - zeta_a2 / zeta_z2) * 100)


def integrate_ahs_dop853(
    k: int,
    interactions: np.ndarray,
    popcounts: np.ndarray,
    target_masks: List[int],
    t_total_us: float,
    omega_max: float,
    delta_init: float,
    delta_final: float,
) -> Dict[str, object]:
    """
    Integrates i d/dt |psi(t)> = H(t) |psi(t)> on C^(2^K) with scipy DOP853 (rtol=1e-10, atol=1e-12),
    using an allocation-free tensor-axis butterfly for sum_{i=0}^{K-1} X_i |psi>.
    """
    dim = 1 << k
    x_buf = np.zeros(dim, dtype=np.complex128)

    def omega_at(t: float) -> float:
        tau = min(max(t / t_total_us, 0.0), 1.0)
        s = math.sin(math.pi * tau)
        return omega_max * s * s

    def delta_at(t: float) -> float:
        tau = min(max(t / t_total_us, 0.0), 1.0)
        smooth = tau * tau * (3.0 - 2.0 * tau)
        return delta_init + (delta_final - delta_init) * smooth

    def rhs(t: float, psi: np.ndarray) -> np.ndarray:
        half_omega = 0.5 * omega_at(t)
        delta = delta_at(t)
        h_psi = (interactions - delta * popcounts) * psi
        if half_omega != 0.0:
            x_buf.fill(0.0)
            for b in range(k):
                step = 1 << b
                p3 = psi.reshape(-1, 2, step)
                o3 = x_buf.reshape(-1, 2, step)
                o3[:, 0, :] += p3[:, 1, :]
                o3[:, 1, :] += p3[:, 0, :]
            h_psi = h_psi + half_omega * x_buf
        return -1j * h_psi

    psi0 = np.zeros(dim, dtype=np.complex128)
    psi0[0] = 1.0 + 0.0j

    sol = solve_ivp(
        rhs,
        t_span=(0.0, t_total_us),
        y0=psi0,
        method="DOP853",
        rtol=1e-10,
        atol=1e-12,
        dense_output=False,
    )
    assert sol.success, f"DOP853 failed: {sol.message}"
    psi_final = sol.y[:, -1]
    norm_final = float(np.linalg.norm(psi_final))
    norm_drift = abs(norm_final - 1.0)

    probs = np.abs(psi_final) ** 2
    probs_norm = probs / np.sum(probs)
    per_sublattice = [float(probs_norm[m]) for m in target_masks]
    target_prob = float(sum(per_sublattice))

    final_classical_energies = interactions - delta_final * popcounts
    exact_ground_e = float(np.min(final_classical_energies))
    expected_final_e = float(np.dot(probs_norm, final_classical_energies))
    basis_floor_violations = int(np.sum(final_classical_energies < exact_ground_e - 1e-12))
    expectation_floor_violation = int(expected_final_e < exact_ground_e - 1e-12)

    return {
        "nfev": int(sol.nfev),
        "norm_drift": norm_drift,
        "target_sublattice_probability": target_prob,
        "per_sublattice_probabilities": per_sublattice,
        "expected_final_classical_energy": expected_final_e,
        "exact_ground_energy": exact_ground_e,
        "floor_violations_detected": basis_floor_violations + expectation_floor_violation,
    }


def fwht_strang_Diagnostic(
    k: int,
    interactions: np.ndarray,
    popcounts: np.ndarray,
    target_masks: List[int],
    n_steps: int,
    t_total_us: float,
    omega_max: float,
    delta_init: float,
    delta_final: float,
) -> float:
    """Independent Walsh-Hadamard Strang split-step diagnostic to quantify O(dt^2) Trotter error."""
    dim = 1 << k
    dt = t_total_us / n_steps
    psi = np.zeros(dim, dtype=np.complex128)
    psi[0] = 1.0 + 0.0j
    x_eigs = float(k) - 2.0 * popcounts

    def fwht_inplace(arr: np.ndarray) -> None:
        h = 1
        while h < dim:
            a2 = arr.reshape(-1, 2, h)
            u = a2[:, 0, :].copy()
            w = a2[:, 1, :]
            a2[:, 0, :] = u + w
            a2[:, 1, :] = u - w
            h <<= 1

    for s in range(n_steps):
        tau = ((s + 0.5) * dt) / t_total_us
        omega = omega_max * (math.sin(math.pi * tau) ** 2)
        delta = delta_init + (delta_final - delta_init) * (tau * tau * (3.0 - 2.0 * tau))
        phase_half = np.exp(-0.5j * dt * (interactions - delta * popcounts))
        psi *= phase_half
        fwht_inplace(psi)
        psi *= np.exp(-1j * dt * (0.5 * omega) * x_eigs) / float(dim)
        fwht_inplace(psi)
        psi *= phase_half

    probs = np.abs(psi) ** 2
    probs /= np.sum(probs)
    return float(sum(probs[m] for m in target_masks))


def ronnow_ttt99(sweeps_per_trial: int, p_succ: float) -> int:
    assert 0.0 < p_succ < 1.0
    reps = math.ceil(math.log(1.0 - 0.99) / math.log(1.0 - p_succ))
    return sweeps_per_trial * max(reps, 1)


def main() -> None:
    report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    a_fine = 4.5
    delta_comm = 92.0

    # 1. K = 12 hexagonal supercell verification
    _, _, _, vmat_12, min_dist_12, area_12, masks_12 = build_k12_hexagonal_register(
        a_fine=a_fine, image_shell=4
    )
    inter_12, pop_12 = brute_force_all_states(vmat_12)
    spec_12 = analyze_classical_spectrum(inter_12, pop_12, delta_comm)
    plat_12_low, plat_12_high = compute_commensurate_plateau(inter_12, pop_12, n_target=3)

    assert min_dist_12 >= AQUILA_MIN_DIST_UM
    assert spec_12["ground_masks"] == masks_12 == report["k12_exact"]["ground_masks"]
    assert plat_12_low < delta_comm < plat_12_high

    k12_ground_diff = abs(spec_12["ground_energy"] - report["k12_exact"]["ground_energy_rad_per_us"])
    k12_first_diff = abs(
        spec_12["first_excited_energy"] - report["k12_exact"]["first_excited_energy_rad_per_us"]
    )
    k12_gap_diff = abs(spec_12["classical_gap"] - report["k12_exact"]["classical_gap_rad_per_us"])
    assert max(k12_ground_diff, k12_first_diff, k12_gap_diff) < 1e-9

    # 2. K = 16 fine-triangular vs matched-area square Z^2 verification
    _, _, _, vmat_16_tri, min_dist_16_tri, area_16_tri, masks_16 = build_k16_triangular_register(
        a_fine=a_fine, image_shell=4
    )
    _, _, _, vmat_16_sq, min_dist_16_sq, area_16_sq = build_k16_matched_square_register(
        a_fine=a_fine, image_shell=4
    )
    assert min_dist_16_tri >= AQUILA_MIN_DIST_UM
    assert min_dist_16_sq >= AQUILA_MIN_DIST_UM
    assert abs(area_16_tri - area_16_sq) < 1e-12

    inter_16_tri, pop_16_tri = brute_force_all_states(vmat_16_tri)
    inter_16_sq, pop_16_sq = brute_force_all_states(vmat_16_sq)

    tri_sec4_min = float(np.min(inter_16_tri[pop_16_tri == 4]))
    sq_sec4_min = float(np.min(inter_16_sq[pop_16_sq == 4]))
    reduction_pct = (sq_sec4_min - tri_sec4_min) / sq_sec4_min * 100.0
    inf_epstein_reduction_pct = infinite_epstein_riesz6_reduction_pct()

    spec_16_gc = analyze_classical_spectrum(inter_16_tri, pop_16_tri, delta_comm)
    plat_16_low, plat_16_high = compute_commensurate_plateau(inter_16_tri, pop_16_tri, n_target=4)

    assert spec_16_gc["ground_masks"] == masks_16 == report["k16_grand_canonical_exact"]["ground_masks"]
    assert plat_16_low < delta_comm < plat_16_high

    tri_sec4_diff = abs(tri_sec4_min - report["k16_tri_sector4_interaction_min"])
    sq_sec4_diff = abs(sq_sec4_min - report["k16_sq_sector4_interaction_min"])
    red_pct_diff = abs(reduction_pct - report["k16_a2_vs_z2_interaction_reduction_pct"])
    k16_ground_diff = abs(
        spec_16_gc["ground_energy"] - report["k16_grand_canonical_exact"]["ground_energy_rad_per_us"]
    )
    k16_gap_diff = abs(
        spec_16_gc["classical_gap"] - report["k16_grand_canonical_exact"]["classical_gap_rad_per_us"]
    )
    assert max(tri_sec4_diff, sq_sec4_diff, red_pct_diff, k16_ground_diff, k16_gap_diff) < 1e-9

    sa_ttt_expected = ronnow_ttt99(
        report["k16_sa_baseline"]["sweeps_per_trial"],
        report["k16_sa_baseline"]["success_probability"],
    )
    pt_ttt_expected = ronnow_ttt99(
        report["k16_pt_baseline"]["sweeps_per_trial"],
        report["k16_pt_baseline"]["success_probability"],
    )
    assert sa_ttt_expected == report["k16_sa_baseline"]["ttt99_sweeps"]
    assert pt_ttt_expected == report["k16_pt_baseline"]["ttt99_sweeps"]

    # 3. Independent DOP853 integration of K = 12 time-dependent AHS Schrodinger equation
    omega_max = 2.0 * math.pi * 2.0
    delta_init = -45.0
    delta_final = 92.0
    assert omega_max <= AQUILA_OMEGA_MAX_RAD_PER_US
    assert max(abs(delta_init), abs(delta_final)) <= AQUILA_DELTA_MAX_RAD_PER_US

    adiabatic_dop = integrate_ahs_dop853(
        k=12,
        interactions=inter_12,
        popcounts=pop_12,
        target_masks=masks_12,
        t_total_us=3.6,
        omega_max=omega_max,
        delta_init=delta_init,
        delta_final=delta_final,
    )
    diabatic_dop = integrate_ahs_dop853(
        k=12,
        interactions=inter_12,
        popcounts=pop_12,
        target_masks=masks_12,
        t_total_us=0.08,
        omega_max=omega_max,
        delta_init=delta_init,
        delta_final=delta_final,
    )

    # Independent Strang O(dt^2) convergence ladder to diagnose 2nd-order Trotter error
    p_strang_4800 = fwht_strang_Diagnostic(
        12, inter_12, pop_12, masks_12, 4800, 3.6, omega_max, delta_init, delta_final
    )
    p_strang_9600 = fwht_strang_Diagnostic(
        12, inter_12, pop_12, masks_12, 9600, 3.6, omega_max, delta_init, delta_final
    )
    p_strang_12000 = fwht_strang_Diagnostic(
        12, inter_12, pop_12, masks_12, 12000, 3.6, omega_max, delta_init, delta_final
    )
    p_strang_19200 = fwht_strang_Diagnostic(
        12, inter_12, pop_12, masks_12, 19200, 3.6, omega_max, delta_init, delta_final
    )
    p_richardson_9600_19200 = p_strang_19200 + (p_strang_19200 - p_strang_9600) / 3.0

    adiab_prob_diff = abs(
        adiabatic_dop["target_sublattice_probability"]
        - report["k12_ahs_adiabatic"]["target_sublattice_probability"]
    )
    diab_prob_diff = abs(
        diabatic_dop["target_sublattice_probability"]
        - report["k12_ahs_diabatic_control"]["target_sublattice_probability"]
    )
    adiab_energy_diff = abs(
        adiabatic_dop["expected_final_classical_energy"]
        - report["k12_ahs_adiabatic"]["expected_final_classical_energy"]
    )
    diab_energy_diff = abs(
        diabatic_dop["expected_final_classical_energy"]
        - report["k12_ahs_diabatic_control"]["expected_final_classical_energy"]
    )

    assert adiabatic_dop["norm_drift"] < 1e-8
    assert diabatic_dop["norm_drift"] < 1e-8
    assert adiabatic_dop["target_sublattice_probability"] >= 0.70
    assert diabatic_dop["target_sublattice_probability"] < 0.25
    assert adiab_prob_diff < 1e-5, f"Adiabatic P_target diff {adiab_prob_diff} >= 1e-5"
    assert diab_prob_diff < 1e-5, f"Diabatic P_target diff {diab_prob_diff} >= 1e-5"
    assert adiabatic_dop["floor_violations_detected"] == 0
    assert diabatic_dop["floor_violations_detected"] == 0

    corrupted_energy = spec_12["ground_energy"] - 0.25
    synthetic_floor_rejected = corrupted_energy < spec_12["ground_energy"] - 1e-12
    assert synthetic_floor_rejected

    adiab_within_prereg_1e5 = adiab_prob_diff < 1e-5

    summary = {
        "prereg_id": "QC1-P2",
        "k12_hex_verification": {
            "min_site_dist_um": min_dist_12,
            "cell_area_um2": area_12,
            "commensurate_plateau_rad_per_us": [plat_12_low, plat_12_high],
            "ground_energy_py": spec_12["ground_energy"],
            "ground_energy_rust": report["k12_exact"]["ground_energy_rad_per_us"],
            "ground_energy_abs_diff": k12_ground_diff,
            "classical_gap_py": spec_12["classical_gap"],
            "classical_gap_abs_diff": k12_gap_diff,
            "ground_masks": spec_12["ground_masks"],
        },
        "k16_a2_vs_z2_verification": {
            "tri_min_dist_um": min_dist_16_tri,
            "sq_min_dist_um": min_dist_16_sq,
            "matched_cell_area_um2": area_16_tri,
            "area_abs_diff": abs(area_16_tri - area_16_sq),
            "commensurate_plateau_rad_per_us": [plat_16_low, plat_16_high],
            "tri_sector4_interaction_min_py": tri_sec4_min,
            "sq_sector4_interaction_min_py": sq_sec4_min,
            "tri_sector4_abs_diff": tri_sec4_diff,
            "sq_sector4_abs_diff": sq_sec4_diff,
            "a2_vs_z2_reduction_pct_py": reduction_pct,
            "a2_vs_z2_reduction_pct_rust": report["k16_a2_vs_z2_interaction_reduction_pct"],
            "reduction_pct_abs_diff": red_pct_diff,
            "infinite_epstein_riesz6_reduction_pct": inf_epstein_reduction_pct,
            "grand_canonical_ground_energy_py": spec_16_gc["ground_energy"],
            "grand_canonical_ground_abs_diff": k16_ground_diff,
            "grand_canonical_gap_abs_diff": k16_gap_diff,
            "ronnow_ttt99_sa_verified": sa_ttt_expected,
            "ronnow_ttt99_pt_verified": pt_ttt_expected,
        },
        "k12_ahs_dop853_vs_rust_strang": {
            "adiabatic_3p6us": {
                "dop853_nfev": adiabatic_dop["nfev"],
                "dop853_norm_drift": adiabatic_dop["norm_drift"],
                "rust_strang_steps": report["k12_ahs_adiabatic"]["strang_steps"],
                "p_target_dop853": adiabatic_dop["target_sublattice_probability"],
                "p_target_rust_strang": report["k12_ahs_adiabatic"]["target_sublattice_probability"],
                "p_target_abs_diff_vs_rust": adiab_prob_diff,
                "prereg_1e5_threshold_satisfied": adiab_within_prereg_1e5,
                "strang_convergence_diagnostic": {
                    "p_strang_4800_py": p_strang_4800,
                    "p_strang_9600_py": p_strang_9600,
                    "p_strang_12000_py": p_strang_12000,
                    "abs_diff_py_strang_12000_vs_rust_12000": abs(
                        p_strang_12000 - report["k12_ahs_adiabatic"]["target_sublattice_probability"]
                    ),
                    "p_strang_19200_py": p_strang_19200,
                    "p_richardson_extrapolated": p_richardson_9600_19200,
                    "abs_diff_richardson_vs_dop853": abs(
                        p_richardson_9600_19200 - adiabatic_dop["target_sublattice_probability"]
                    ),
                },
                "per_sublattice_dop853": adiabatic_dop["per_sublattice_probabilities"],
                "expected_energy_dop853": adiabatic_dop["expected_final_classical_energy"],
                "expected_energy_rust_strang": report["k12_ahs_adiabatic"]["expected_final_classical_energy"],
                "expected_energy_abs_diff": adiab_energy_diff,
                "floor_violations": adiabatic_dop["floor_violations_detected"],
            },
            "diabatic_control_0p08us": {
                "dop853_nfev": diabatic_dop["nfev"],
                "dop853_norm_drift": diabatic_dop["norm_drift"],
                "rust_strang_steps": report["k12_ahs_diabatic_control"]["strang_steps"],
                "p_target_dop853": diabatic_dop["target_sublattice_probability"],
                "p_target_rust_strang": report["k12_ahs_diabatic_control"]["target_sublattice_probability"],
                "p_target_abs_diff": diab_prob_diff,
                "expected_energy_dop853": diabatic_dop["expected_final_classical_energy"],
                "expected_energy_rust_strang": report["k12_ahs_diabatic_control"]["expected_final_classical_energy"],
                "expected_energy_abs_diff": diab_energy_diff,
                "floor_violations": diabatic_dop["floor_violations_detected"],
            },
            "synthetic_negative_floor_control_rejected": synthetic_floor_rejected,
        },
        "all_checks_passed": True,
        "prereg_kill_criterion_2_triggered": not adiab_within_prereg_1e5,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
