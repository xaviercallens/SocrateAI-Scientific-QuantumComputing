#!/usr/bin/env python3
"""Pytest verification suite for `QC-BRIDGE-1` (`solvers/frustration_bridge/`)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from flint import arb, ctx

from frustration_vector_and_pruning import (
    OUT_PATH,
    certify_leech_dominance_sigma_star,
    certify_niemeier_complex_zero_krawczyk,
    compute_euler_and_mobius_defects,
    compute_indicative_self_dual_curvatures,
    ramanujan_tau_table,
    run_certified_branch_pruning_benchmarks,
    run_e8_trajectory_grouping_benchmarks,
    verify_niemeier_24_table,
)


TAU_1800 = ramanujan_tau_table(1800)


def test_sealed_report_sha256_and_all_24_niemeier_present() -> None:
    assert OUT_PATH.is_file(), f"Missing archived receipt: {OUT_PATH}"
    rep = json.loads(OUT_PATH.read_text(encoding="utf-8"))
    saved_sha = rep.pop("sha256_payload")
    recomputed_sha = hashlib.sha256(
        json.dumps(rep, indent=2, sort_keys=True).encode("utf-8")
    ).hexdigest()
    assert saved_sha == recomputed_sha
    assert rep["all_negative_controls_passed"] is True
    assert len(rep["niemeier_24_certification"]["niemeier_24_summary"]) == 24
    cert_12a2 = rep["niemeier_24_certification"][
        "sub_threshold_explicit_krawczyk_certificates"
    ]["Niemeier_12A2_LLL_12primes"]
    assert cert_12a2["certified_unique_simple_zero_in_box"] is True
    assert cert_12a2["certified_phi_lower_bound"] > 0.0195


def test_leech_sigma_star_arb_vs_mpmath_kill_criterion_nc_qb_01() -> None:
    res = certify_leech_dominance_sigma_star(TAU_1800, n_trunc=1600)
    assert res["nc_qb_01_passed"] is True
    assert res["arb_vs_mpmath_abs_diff_Z"] < 1e-18
    assert res["arb_vs_mpmath_abs_diff_P"] < 1e-18
    assert 1.411 < res["phi_leech_upper_bound_Z"] < 1.412
    assert 1.411 < res["phi_leech_upper_bound_primitive_P"] < 1.412


def test_niemeier_krawczyk_zeros_and_anti_phase_bound_nc_qb_02() -> None:
    rows = verify_niemeier_24_table()
    assert len(rows) == 24
    c_leech = certify_niemeier_complex_zero_krawczyk(
        0, "12.459000083847189515", "147.95231934886357862", "1e-6", TAU_1800, n_trunc=600
    )
    c_24a1 = certify_niemeier_complex_zero_krawczyk(
        48, "12.366224027671574", "14.008192766564362", "1e-6", TAU_1800, n_trunc=600
    )
    assert c_leech["certified_phi_lower_bound"] > 0.45899
    assert c_24a1["certified_phi_lower_bound"] > 0.36622

    ctx.prec = 256
    assert arb("1.045").zeta().log() < arb.pi() - arb("0.007").asin()


def test_exact_euler_and_frustration_mobius_defects_nc_qb_03() -> None:
    res = compute_euler_and_mobius_defects(TAU_1800, n_max=128, max_pair=32)
    assert res["nc_qb_03_passed"] is True
    for eig in ("A2", "D4", "E8"):
        assert res["eigenform_lattices"][eig]["euler_defect_delta"] == 0.0
        assert res["eigenform_lattices"][eig]["mobius_defect_mu"] == 0.0
    assert res["eigenform_lattices"]["Leech_Lambda24"]["dirichlet_invertible"] is False
    assert res["eigenform_lattices"]["Leech_Lambda24"]["minimal_shell_odd_coprime_3_5_defect"] > 0.0
    assert len(res["rooted_niemeier_defects"]) == 23
    assert res["min_rooted_niemeier_euler_defect"] > 0.0
    assert res["min_rooted_niemeier_mobius_defect"] > 0.0


def test_self_dual_curvature_and_voronoi_g_hygiene() -> None:
    from frustration_vector_and_pruning import d4_normalized_shells

    # Direct 4D lattice enumeration regression check on D4 = {x in Z^4 : sum x_i even}
    counts_2n = {1: 0, 2: 0, 3: 0}
    for x0 in range(-3, 4):
        for x1 in range(-3, 4):
            for x2 in range(-3, 4):
                for x3 in range(-3, 4):
                    if ((x0 + x1 + x2 + x3) & 1) == 0:
                        nsq = x0 * x0 + x1 * x1 + x2 * x2 + x3 * x3
                        if nsq in (2, 4, 6):
                            counts_2n[nsq // 2] += 1
    d4_s = d4_normalized_shells(6)
    assert [24 * d4_s[k] for k in (1, 2, 3)] == [counts_2n[1], counts_2n[2], counts_2n[3]]

    res = compute_indicative_self_dual_curvatures(TAU_1800)
    assert res["a2_self_dual_symmetry_gap_at_u_0_25"] < 1e-40
    assert res["d4_self_dual_symmetry_gap_at_u_0_25"] < 1e-40
    assert abs(res["kappa_D4"] - 2.559312749) < 1e-6
    assert abs(res["kappa_E8"] - 6.982113249) < 1e-6
    assert abs(res["kappa_Leech"] - 41.471773817) < 1e-6
    assert res["keep_4_component_vector_not_scalar"] is True
    assert len(res["voronoi_G_10_lattices_literature"]) == 10


def test_certified_pruning_and_e8_trajectory_grouping_nc_qb_04_05() -> None:
    p_res = run_certified_branch_pruning_benchmarks()
    assert p_res["nc_qb_04_passed"] is True
    assert p_res["rational_harmonic_oscillator_20k"]["false_rejections_certified"] == 0
    assert p_res["rational_harmonic_oscillator_20k"]["pruned_fraction"] > 0.85
    assert p_res["quantum_two_stage_a2_anderson_pruner_4k"]["false_rejections_certified"] == 0
    assert p_res["quantum_two_stage_a2_anderson_pruner_4k"]["nc_qb_04_quantum_false_rejections_eps_div_10"] > 0

    g_res = run_e8_trajectory_grouping_benchmarks(n_pairs=500, steps=6, scale_s=0.25)
    assert g_res["nc_qb_05_passed"] is True
    assert g_res["quantum_cptp_qutrit_bloch8_contractive"]["violations_vs_2s"] == 0
    assert g_res["quantum_cptp_qutrit_bloch8_contractive"]["violations_vs_Lt_2s"] == 0
    assert g_res["nc_qb_05_linear_dilation_negative_control"]["false_L1_violations_detected"] > 0
