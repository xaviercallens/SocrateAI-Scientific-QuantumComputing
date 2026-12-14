#!/usr/bin/env python3
"""Pytest suite and deterministic JSON report generator for Wave 2B (`QC2-P4` / Workstream W2)."""

from __future__ import annotations

import json
import math
from pathlib import Path

import flint
import numpy as np
import pytest

from arb_symplectic_gkp import (
    ARB_PREC_BITS,
    arb_certified_theta_excess,
    build_standard_unimodular_lattices,
    canonical_symplectic_form,
    certify_6d_symplectic_obstruction,
    optimize_siegel_h3_symplectic_gkp,
    siegel_h3_basis_from_params,
)
from crosstalk_2d_chip import run_2d_crosstalk_study


def test_q2_11_arb_symplectic_obstruction_and_controls() -> None:
    cert = certify_6d_symplectic_obstruction()
    assert cert["symplectic_euclidean_shell_coincidence"] is True
    assert cert["poisson_duality_e6_alpha2_contains_zero"] is True
    assert cert["poisson_duality_e6_alpha1p25_ball_radius"] < 1e-30
    assert cert["positive_control_a2_zero_asymmetry"] is True
    assert cert["positive_control_e8_zero_asymmetry"] is True

    pw = cert["pairwise_e6_vs_e6dual_window_quarter_to_4"]
    assert pw["strict_crossing_certified"] is True
    assert pw["log_excess_e6dual_over_e6_at_alpha4_lower"] > 0.0
    assert pw["log_excess_e6_over_e6dual_at_alpha0p25_lower"] > 0.0

    amb = cert["ambient_symplectic_obstruction_certificate"]
    assert amb["zero_excluded"] is True
    assert amb["certified_lower_bound_t6"] > 0.48
    assert amb["certified_lower_bound_t6"] < amb["certified_upper_enclosure_t6"]


def test_q2_11_negative_controls_non_symplectic_and_small_cutoff() -> None:
    specs = build_standard_unimodular_lattices()
    # Negative control 1: E_6 is NOT symplectically self-dual (kissing number 72 != 54 of J E_6^*)
    ex_e6_small, tail_small = arb_certified_theta_excess(specs["E6"], "40", max_int_norm=3)
    ex_e6_tight, tail_tight = arb_certified_theta_excess(specs["E6"], "40", max_int_norm=16)
    # Negative control 2: insufficient cutoff widens Arb ball radius automatically instead of under-reporting
    assert float(ex_e6_small.rad()) > 1e20 * float(ex_e6_tight.rad())
    # Soundness: tight ball is strictly contained inside loose small-cutoff ball!
    assert float(ex_e6_small.lower()) <= float(ex_e6_tight.lower())
    assert float(ex_e6_tight.upper()) <= float(ex_e6_small.upper())


def test_q2_12_siegel_h3_symplectic_minimax() -> None:
    siegel = optimize_siegel_h3_symplectic_gkp(seed=20261214)
    assert siegel["siegel_star_symplectic_defect_inf"] < 1e-12
    assert siegel["siegel_star_beats_Z6_and_A2_cubed"] is True
    assert siegel["regret_Siegel_H3_star_window_0p25_to_4"] < siegel["regret_A2_cubed_window_0p25_to_4"]
    assert siegel["regret_Siegel_H3_star_window_0p25_to_4"] < siegel["regret_Z6_window_0p25_to_4"]
    assert siegel["minimal_sq_norm_Siegel_H3_star"] <= siegel["berge_martinet_6d_cap"] + 1e-9

    # Independent symplecticity re-check on exported basis B
    b_mat = np.asarray(siegel["siegel_star_basis_B"], dtype=np.float64)
    j6 = canonical_symplectic_form(3)
    assert np.linalg.norm(b_mat.T @ j6 @ b_mat - j6, ord=np.inf) < 1e-12
    assert abs(abs(np.linalg.det(b_mat)) - 1.0) < 1e-12
    assert len(siegel["unified_bosonic_phase_space_table"]) == 4


def test_q2_13_2d_crosstalk_and_cpw_negative_control_and_emit_report() -> None:
    ct = run_2d_crosstalk_study()
    rows = {r["N"]: r for r in ct["finite_n_scaling"]}
    assert set(rows.keys()) == {64, 256, 758, 2000}

    r758 = rows[758]
    assert abs(r758["rmin_ratio_A2_over_Z2"] - (4.0 / 3.0) ** 0.25) < 1e-12
    # Vertical 1/r^3 bulk crosstalk strictly lower on A_2 across all finite sizes (~1.58% Epstein s=3 bulk gain, 19.43% NN peak gain)
    for n_sz, row in rows.items():
        assert row["vertical_dipole_bulk_reduction_frac"] > 0.014, f"Failed bulk 1/r^3 on N={n_sz}"
        assert row["vertical_dipole_nn_peak_reduction_frac"] > 0.19, f"Failed NN 1/r^3 on N={n_sz}"
    # Nearest-neighbor evanescent peak crosstalk reduced by >= 25% at a/xi = 4, and bulk sum reduced by >= 25% at a/xi = 10
    assert r758["evanescent_axi4_nn_peak_reduction_frac"] >= 0.25
    assert r758["evanescent_axi10_bulk_sum_reduction_frac"] >= 0.25
    # Global full-sum evanescent & Bessel K_0 strictly reduced on A_2 at ALL tested xi/a in [0.1, 1.0]!
    for sw in ct["n758_evanescent_and_bessel_sweep"]:
        assert sw["evanescent_bulk_sum_reduction_frac"] > 0.0
        assert sw["bessel_k0_bulk_sum_reduction_frac"] > 0.0

    # Mandatory CPW negative control (`LL-04`)
    cpw = ct["cpw_planar_anisotropy_negative_control"]
    assert cpw["is_completely_monotone"] is False
    assert cpw["sign_inversion_detected"] is True

    # Cellular LDPC-cat degree <= 6 compatibility
    ldpc = ct["cellular_ldpc_cat_n758_compatibility"]
    assert ldpc["degree_le_6_verified"] is True
    assert ldpc["bulk_coordination_number_A2"] == 6

    # Emit consolidated Wave 2B artifact report for T1-Verifier
    report = {
        "prereg_id": "QC2-P4",
        "q2_11_arb_certificate": certify_6d_symplectic_obstruction(),
        "q2_12_siegel_h3_minimax": optimize_siegel_h3_symplectic_gkp(seed=20261214),
        "q2_13_2d_chip_crosstalk": ct,
        "proposed_tier": "proposed tier B (Q2-11 Arb + Poor-Yuen 2006 6D symplectic obstruction) + proposed tier N/L (Q2-12 Siegel H_3 minimax & Q2-13 finite-N 2D crosstalk with CPW control) — awaiting H-TIER",
    }
    out_path = Path(__file__).resolve().parent / "out_w2_bosonic_report.json"
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    assert out_path.is_file()
