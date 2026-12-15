"""Pytest verification suite for `QC1-P3` (`solvers/gated_envelope/gated_envelope_arb.py`)."""

from __future__ import annotations

import pytest

from gated_envelope_arb import (
    arb_to_interval_record,
    certified_gated_lattice_energy_arb,
    evaluate_gated_operating_envelope,
    generate_qc1_p3_certificate_report,
)


def test_disjoint_arb_ordering_and_shear_stability_all_d() -> None:
    report = generate_qc1_p3_certificate_report(d_grid=(0.2, 0.5, 1.0, 2.0, 5.0), r_cut_int=90)

    for section_key in ("coulomb_image_certificates", "dipolar_image_certificates"):
        entries = report[section_key]
        assert len(entries) == 5
        for row in entries:
            assert row["strictly_disjoint_A2_lt_Z2_lt_HC"] is True
            assert row["certified_gap_Z2_minus_A2_lower"] > 0.0
            assert row["certified_gap_HC_minus_Z2_lower"] > 0.0

            # Positive shear stiffness on A_2 vs negative C_44 saddle instability on Z^2 (Negative Control 1)
            assert row["shear_A2"]["min_shear_eigenvalue"] > 0.0
            assert row["shear_Z2_negative_control"]["c44_simple_shear"] < 0.0


def test_voronoi_tail_enclosure_soundness_across_cutoffs() -> None:
    # Doubling R_cut from 45 to 90 must tighten the Arb ball while intersecting / nesting cleanly
    for kernel in ("coulomb_image", "dipolar_image"):
        for crystal in ("A2", "Z2", "honeycomb"):
            coarse = arb_to_interval_record(
                certified_gated_lattice_energy_arb(crystal, 2.0, kernel=kernel, r_cut_int=45)
            )
            fine = arb_to_interval_record(
                certified_gated_lattice_energy_arb(crystal, 2.0, kernel=kernel, r_cut_int=90)
            )
            assert fine.rad < coarse.rad
            assert coarse.contains_interval(fine, slack=1e-12)


def test_shifted_force_short_cutoff_distortion_negative_control() -> None:
    # At d = 2.0, r_c = 1.6 shifted-force truncation without tail bounds severely distorts (> 40% relative error)
    # the true certified gap E_Z2 - E_A2 (Zenodo 23293429 lesson).
    report = generate_qc1_p3_certificate_report(d_grid=(2.0,), r_cut_int=90, write_output=False)
    row = report["coulomb_image_certificates"][0]
    true_gap_mid = row["E_Z2"]["mid"] - row["E_A2"]["mid"]
    sf_gap = row["shifted_force_short_cutoff_control"]["sf_gap_z2_minus_a2"]
    rel_err = abs(sf_gap - true_gap_mid) / abs(true_gap_mid)
    assert rel_err > 0.40


def test_lindemann_melting_crossover_and_single_electron_exclusion() -> None:
    # F11 negative control: single-electron neon/helium traps rejected fail-closed
    with pytest.raises(ValueError, match="F11"):
        evaluate_gated_operating_envelope("single_electron_neon_trap", gate_ratio_d_over_a=1.0, r_s=50.0)

    # 2D Wigner crystal regimes (Tanatar-Ceperley 1989 / Drummond-Needs 2009)
    melted = evaluate_gated_operating_envelope("2d_electron_wigner_crystal", gate_ratio_d_over_a=2.0, r_s=20.0)
    assert melted.within_safe_triangular_envelope is False
    assert melted.status == "QUANTUM_MELTED_FERMI_LIQUID"

    crossover = evaluate_gated_operating_envelope("2d_electron_wigner_crystal", gate_ratio_d_over_a=5.0, r_s=34.0)
    assert crossover.within_safe_triangular_envelope is False
    assert crossover.status == "MELTING_CROSSOVER_CAUTION"

    crystal = evaluate_gated_operating_envelope("2d_electron_wigner_crystal", gate_ratio_d_over_a=5.0, r_s=45.0)
    assert crystal.within_safe_triangular_envelope is True
    assert crystal.status == "SAFE_TRIANGULAR_CRYSTAL"

    # Gated dipolar exciton regimes (QuantumFluids Zenodo 23297479: d / a_M >= 49)
    exc_fluid = evaluate_gated_operating_envelope(
        "gated_dipolar_exciton_crystal", gate_ratio_d_over_a=1.0, d_over_a_m=30.0
    )
    assert exc_fluid.within_safe_triangular_envelope is False

    exc_crystal = evaluate_gated_operating_envelope(
        "gated_dipolar_exciton_crystal", gate_ratio_d_over_a=1.0, d_over_a_m=60.0
    )
    assert exc_crystal.within_safe_triangular_envelope is True
