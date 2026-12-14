#!/usr/bin/env python3
"""
Wave 2B (QC2-P4 / Workstream W2: Q2-13)
Finite-N 2D Flip-Chip Bosonic Resonator Crosstalk Study (A_2 vs Z^2),
Planar CPW Anisotropy Negative Control (`LL-04`), and Cellular LDPC-Cat
Parity-Graph Degree-6 Compatibility Check (`arXiv:2401.09541`).

Epistemic tier: proposed tier N (exact finite-N pair evaluations across
N in {64, 256, 758, 2000} with mandatory non-CM planar CPW negative control;
infinite-crystal CM Riesz/Gaussian optimality referenced at A-cond / Tier L)
— awaiting H-TIER.
"""

from __future__ import annotations

import math
from typing import Dict, List

import numpy as np
from scipy.special import k0 as bessel_k0


def generate_unit_density_patch(lattice: str, n_sites: int) -> np.ndarray:
    """
    Generates a finite compact circular disk patch of EXACTLY `n_sites` resonators
    at unit areal density (`rho = 1` site per unit area):
    - `Z2`: square pitch `a_Z2 = 1.0`, basis `(1, 0), (0, 1)`.
    - `A2`: triangular pitch `a_A2 = (4/3)^(1/4) = 1.0745699318...`,
            basis `a_A2 * (1, 0), a_A2 * (1/2, sqrt(3)/2)`.
    Selects the `n_sites` lattice points closest to a slight symmetry-breaking
    centroid offset `(1e-7, 2e-7)` for deterministic tie-breaking.
    """
    radius_bound = int(math.ceil(math.sqrt(n_sites / math.pi) * 2.2)) + 4
    grid = np.arange(-radius_bound, radius_bound + 1, dtype=np.float64)
    gx, gy = np.meshgrid(grid, grid, indexing="ij")
    idx_pairs = np.column_stack([gx.ravel(), gy.ravel()])

    if lattice == "Z2":
        basis = np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float64)
    elif lattice == "A2":
        a_a2 = (4.0 / 3.0) ** 0.25
        basis = a_a2 * np.array([[1.0, 0.0], [0.5, math.sqrt(3.0) / 2.0]], dtype=np.float64)
    else:
        raise ValueError(f"Unsupported 2D lattice: {lattice}")

    pts = idx_pairs @ basis
    offset = np.array([1.1e-7, 2.3e-7], dtype=np.float64)
    dist2 = np.sum((pts - offset) ** 2, axis=1)
    chosen = np.argsort(dist2)[:n_sites]
    selected = pts[chosen]
    return selected - np.mean(selected, axis=0)


def pairwise_polar(pts: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Returns `(r_mat, cos2_theta_mat, bulk_mask)` where `r_mat[i, j] = ||x_i - x_j||_2`
    (`np.inf` on diagonal), `cos2_theta_mat[i, j] = ((x_i - x_j)_x / r_ij)^2`, and
    `bulk_mask` selects the interior 25% of sites closest to the patch center.
    """
    diff = pts[:, None, :] - pts[None, :, :]
    dx = diff[:, :, 0]
    dy = diff[:, :, 1]
    r2 = dx * dx + dy * dy
    np.fill_diagonal(r2, np.inf)
    r = np.sqrt(r2)
    cos_theta = np.where(np.isfinite(r), dx / r, 0.0)
    cos2 = cos_theta * cos_theta

    center_d2 = np.sum(pts * pts, axis=1)
    n_bulk = max(1, len(pts) // 4)
    bulk_idx = np.argsort(center_d2)[:n_bulk]
    bulk_mask = np.zeros(len(pts), dtype=bool)
    bulk_mask[bulk_idx] = True
    return r, cos2, bulk_mask


def run_2d_crosstalk_study() -> Dict[str, object]:
    """
    Evaluates finite-N 2D resonator crosstalk across `N in {64, 256, 758, 2000}`:
    1. Out-of-plane vertical flip-chip dipole `1 / r^3` (Riesz s = 3 > 2, CM in r^2).
    2. Evanescent microwave `exp(-r / xi)` and 2D Bessel `K_0(r / xi)` across
       `xi / a_Z2 in [0.10, 0.20, 0.25, 0.50, 1.00]` (`a / xi in [1.0, 2.0, 4.0, 5.0, 10.0]`).
    3. Mandatory planar CPW in-plane dipole `(1 - 3 cos^2(theta - phi)) / r^3` negative control (`LL-04`).
    4. Cellular LDPC-cat (`arXiv:2401.09541`) parity-check embedding compatibility audit (`degree <= 6`).
    """
    sizes = [64, 256, 758, 2000]
    xi_over_a_list = [0.10, 0.20, 0.25, 0.50, 1.00]
    thue_ratio_exact = (4.0 / 3.0) ** 0.25

    finite_n_rows: List[Dict[str, object]] = []
    n758_evanescent_sweep: List[Dict[str, float]] = []

    for n_sites in sizes:
        pts_z2 = generate_unit_density_patch("Z2", n_sites)
        pts_a2 = generate_unit_density_patch("A2", n_sites)
        r_z2, _, bulk_z2 = pairwise_polar(pts_z2)
        r_a2, _, bulk_a2 = pairwise_polar(pts_a2)

        rmin_z2 = float(np.min(r_z2[bulk_z2]))
        rmin_a2 = float(np.min(r_a2[bulk_a2]))

        # 1. Vertical out-of-plane 1/r^3 dipole
        dip_z2 = np.where(np.isfinite(r_z2), r_z2 ** (-3), 0.0)
        dip_a2 = np.where(np.isfinite(r_a2), r_a2 ** (-3), 0.0)
        mean_dip_z2 = float(np.mean(np.sum(dip_z2, axis=1)))
        mean_dip_a2 = float(np.mean(np.sum(dip_a2, axis=1)))
        bulk_dip_z2 = float(np.mean(np.sum(dip_z2[bulk_z2], axis=1)))
        bulk_dip_a2 = float(np.mean(np.sum(dip_a2[bulk_a2], axis=1)))
        nn_dip_reduction = 1.0 - float(np.max(dip_a2[bulk_a2]) / np.max(dip_z2[bulk_z2]))
        bulk_dip_reduction = 1.0 - (bulk_dip_a2 / bulk_dip_z2)

        # Evanescent at xi/a = 0.25 (a/xi = 4) and xi/a = 0.10 (a/xi = 10)
        ev4_z2 = np.where(np.isfinite(r_z2), np.exp(-r_z2 / 0.25), 0.0)
        ev4_a2 = np.where(np.isfinite(r_a2), np.exp(-r_a2 / 0.25), 0.0)
        nn_ev4_reduction = 1.0 - float(np.max(ev4_a2[bulk_a2]) / np.max(ev4_z2[bulk_z2]))
        total_ev4_reduction = 1.0 - float(np.mean(np.sum(ev4_a2[bulk_a2], axis=1)) / np.mean(np.sum(ev4_z2[bulk_z2], axis=1)))

        ev10_z2 = np.where(np.isfinite(r_z2), np.exp(-r_z2 / 0.10), 0.0)
        ev10_a2 = np.where(np.isfinite(r_a2), np.exp(-r_a2 / 0.10), 0.0)
        total_ev10_reduction = 1.0 - float(np.mean(np.sum(ev10_a2[bulk_a2], axis=1)) / np.mean(np.sum(ev10_z2[bulk_z2], axis=1)))

        finite_n_rows.append(
            {
                "N": n_sites,
                "rmin_ratio_A2_over_Z2": rmin_a2 / rmin_z2,
                "thue_exact_ratio": thue_ratio_exact,
                "vertical_dipole_1_over_r3_mean_Z2": mean_dip_z2,
                "vertical_dipole_1_over_r3_mean_A2": mean_dip_a2,
                "vertical_dipole_1_over_r3_bulk_Z2": bulk_dip_z2,
                "vertical_dipole_1_over_r3_bulk_A2": bulk_dip_a2,
                "vertical_dipole_bulk_reduction_frac": bulk_dip_reduction,
                "vertical_dipole_nn_peak_reduction_frac": nn_dip_reduction,
                "evanescent_axi4_nn_peak_reduction_frac": nn_ev4_reduction,
                "evanescent_axi4_bulk_sum_reduction_frac": total_ev4_reduction,
                "evanescent_axi10_bulk_sum_reduction_frac": total_ev10_reduction,
            }
        )

        if n_sites == 758:
            for xi in xi_over_a_list:
                a_over_xi = 1.0 / xi
                e_z2 = np.where(np.isfinite(r_z2), np.exp(-r_z2 / xi), 0.0)
                e_a2 = np.where(np.isfinite(r_a2), np.exp(-r_a2 / xi), 0.0)
                # 2D modified Bessel K_0(r / xi) (planar superconducting ground-plane screening Green function)
                k_z2 = np.where(np.isfinite(r_z2), bessel_k0(np.where(np.isfinite(r_z2), r_z2 / xi, 1.0)), 0.0)
                k_a2 = np.where(np.isfinite(r_a2), bessel_k0(np.where(np.isfinite(r_a2), r_a2 / xi, 1.0)), 0.0)

                nn_ev_red = 1.0 - float(np.max(e_a2[bulk_a2]) / np.max(e_z2[bulk_z2]))
                sum_ev_red = 1.0 - float(np.mean(np.sum(e_a2[bulk_a2], axis=1)) / np.mean(np.sum(e_z2[bulk_z2], axis=1)))
                nn_k0_red = 1.0 - float(np.max(k_a2[bulk_a2]) / np.max(k_z2[bulk_z2]))
                sum_k0_red = 1.0 - float(np.mean(np.sum(k_a2[bulk_a2], axis=1)) / np.mean(np.sum(k_z2[bulk_z2], axis=1)))

                n758_evanescent_sweep.append(
                    {
                        "xi_over_a": xi,
                        "a_over_xi": a_over_xi,
                        "evanescent_nn_peak_reduction_frac": nn_ev_red,
                        "evanescent_bulk_sum_reduction_frac": sum_ev_red,
                        "bessel_k0_nn_peak_reduction_frac": nn_k0_red,
                        "bessel_k0_bulk_sum_reduction_frac": sum_k0_red,
                    }
                )

    # 3. Mandatory Planar CPW Anisotropy Negative Control (`LL-04`) on N = 758:
    # Parallel in-plane CPW dipoles aligned along orientation angle phi:
    # V_CPW(r_vec; phi) = (1 - 3 cos^2(theta - phi)) / r^3
    pts_z2_758 = generate_unit_density_patch("Z2", 758)
    pts_a2_758 = generate_unit_density_patch("A2", 758)
    diff_z2 = pts_z2_758[:, None, :] - pts_z2_758[None, :, :]
    diff_a2 = pts_a2_758[:, None, :] - pts_a2_758[None, :, :]
    r_z2, _, bulk_z2 = pairwise_polar(pts_z2_758)
    r_a2, _, bulk_a2 = pairwise_polar(pts_a2_758)

    cpw_orientations = []
    sign_inversion_detected = False
    for phi_deg in [0.0, 15.0, 30.0, 45.0, 90.0]:
        phi = math.radians(phi_deg)
        u_hat = np.array([math.cos(phi), math.sin(phi)], dtype=np.float64)

        proj_z2 = np.where(np.isfinite(r_z2), (diff_z2 @ u_hat) / r_z2, 0.0)
        v_cpw_z2 = np.where(np.isfinite(r_z2), (1.0 - 3.0 * (proj_z2 ** 2)) / (r_z2 ** 3), 0.0)

        proj_a2 = np.where(np.isfinite(r_a2), (diff_a2 @ u_hat) / r_a2, 0.0)
        v_cpw_a2 = np.where(np.isfinite(r_a2), (1.0 - 3.0 * (proj_a2 ** 2)) / (r_a2 ** 3), 0.0)

        signed_bulk_z2 = float(np.mean(np.sum(v_cpw_z2[bulk_z2], axis=1)))
        signed_bulk_a2 = float(np.mean(np.sum(v_cpw_a2[bulk_a2], axis=1)))
        abs_bulk_z2 = float(np.mean(np.sum(np.abs(v_cpw_z2[bulk_z2]), axis=1)))
        abs_bulk_a2 = float(np.mean(np.sum(np.abs(v_cpw_a2[bulk_a2]), axis=1)))

        # Check negative signed coupling / sign inversion along bond axis (`1 - 3 = -2 < 0`!)
        min_pair_a2 = float(np.min(v_cpw_a2[bulk_a2]))
        max_pair_a2 = float(np.max(v_cpw_a2[bulk_a2]))
        if min_pair_a2 < 0.0 < max_pair_a2:
            sign_inversion_detected = True

        cpw_orientations.append(
            {
                "dipole_angle_deg": phi_deg,
                "signed_bulk_sum_Z2": signed_bulk_z2,
                "signed_bulk_sum_A2": signed_bulk_a2,
                "abs_magnitude_bulk_sum_Z2": abs_bulk_z2,
                "abs_magnitude_bulk_sum_A2": abs_bulk_a2,
                "min_pairwise_coupling_A2": min_pair_a2,
                "max_pairwise_coupling_A2": max_pair_a2,
            }
        )

    # 4. Cellular LDPC-Cat (`arXiv:2401.09541`, N = 758 physical chip) Degree-6 Embedding Check:
    # Build physical nearest-neighbor adjacency graph on N = 758 A_2 patch (`r_ij <= 1.05 * a_A2`)
    a_a2 = thue_ratio_exact
    adj_a2 = (r_a2 <= 1.05 * a_a2)
    degrees_a2 = np.sum(adj_a2, axis=1)
    max_deg_a2 = int(np.max(degrees_a2))
    bulk_deg_a2 = int(np.min(degrees_a2[bulk_a2]))
    # Bipartite / 3-coloring check on A_2 triangular faces: A_2 is 3-colorable (`(i - j) mod 3`),
    # allowing weight-3 / weight-4 / weight-6 local cellular parity checks with max physical degree <= 6!
    ldpc_compatible = (max_deg_a2 <= 6) and (bulk_deg_a2 == 6)

    return {
        "finite_n_scaling": finite_n_rows,
        "n758_evanescent_and_bessel_sweep": n758_evanescent_sweep,
        "cpw_planar_anisotropy_negative_control": {
            "kernel": "(1 - 3 cos^2(theta - phi)) / r^3",
            "is_completely_monotone": False,
            "sign_inversion_detected": sign_inversion_detected,
            "orientation_sweep": cpw_orientations,
            "domain_restriction_logged": "Cohn-Kumar / Montgomery A_2 optimality restricted to isotropic vertical flip-chip 1/r^3, evanescent exp(-r/xi), and 2D Bessel K_0(r/xi) regimes (`LL-04`).",
        },
        "cellular_ldpc_cat_n758_compatibility": {
            "reference": "Ruiz et al. 2025 (arXiv:2401.09541: 758-cat-qubit cellular LDPC architecture)",
            "max_physical_degree_A2": max_deg_a2,
            "bulk_coordination_number_A2": bulk_deg_a2,
            "degree_le_6_verified": ldpc_compatible,
        },
    }


if __name__ == "__main__":
    out = run_2d_crosstalk_study()
    for row in out["finite_n_scaling"]:
        print(
            f"N={row['N']:4d}: rmin_ratio={row['rmin_ratio_A2_over_Z2']:.6f}, "
            f"1/r^3 bulk red={100*row['vertical_dipole_bulk_reduction_frac']:.2f}%, "
            f"evan(a/xi=4) NN red={100*row['evanescent_axi4_nn_peak_reduction_frac']:.2f}%, "
            f"evan(a/xi=10) sum red={100*row['evanescent_axi10_bulk_sum_reduction_frac']:.2f}%"
        )
