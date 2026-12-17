"""Pytest suite for QC1-P6 (`Q1-P6`) 256-bit Arb A2 defect relaxation certificates."""

from __future__ import annotations

import hashlib
import json

from arb_a2_defect_relaxation import (
    RC_FACTOR_A2,
    REPORT_PATH,
    a2_supercell_geometry,
    certify_state_arb256_and_mp100,
    relax_configuration_f64_then_mp100,
)


def test_sealed_qc1_p6_report_integrity_and_arb_gates() -> None:
    data = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    saved_sha = data.pop("sha256_payload")
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")
    assert hashlib.sha256(canonical).hexdigest() == saved_sha
    assert data["all_qc1_p6_gates_passed"] is True
    assert data["epistemic_hygiene_rule7_note_c"]["vacancy_or_disclination_is_anyon"] is False
    assert data["epistemic_hygiene_rule7_note_c"]["fracton_elasticity_glide_annihilation_verified"] is True
    assert data["max_arb256_vs_mpmath100_abs_diff"] < 1e-55

    vac_rows = data["monovacancy_scaling_H1"]
    assert len(vac_rows) == 3
    for r in vac_rows:
        assert r["vac_relaxation_gain_lower_arb256"] > 0.4
        assert r["vac_relaxed_grad_inf_upper"] < 1e-40
        assert r["vac_hess_ldl_all_positive_arb256"] is True
        assert r["net_frank_charge"] == 0
    assert abs(vac_rows[2]["fixed_box_excess_per_particle_D3"]) < abs(
        vac_rows[0]["fixed_box_excess_per_particle_D3"]
    )

    sw = data["stone_wales_57_quadrupole_L8_N64_H2"]
    assert sw["excitation_above_A2_lower_arb256"] > 1.0
    assert sw["elastic_relaxation_gain_lower_arb256"] > 1.0
    assert sw["hess_ldl_all_positive_arb256"] is True
    assert sw["delaunay_coordination"] == {"5": 2, "6": 60, "7": 2}
    assert sw["net_frank_charge"] == 0

    nc = data["negative_controls"]
    assert nc["NC_QC1_P6_01_unrelaxed_vacancy_nonzero_force_L8"] > 1.0
    assert nc["NC_QC1_P6_02_square_Z2_L8_N64"]["Z2_strictly_above_defective_57_A2_arb256"] is True
    assert nc["NC_QC1_P6_02_square_Z2_L8_N64"]["Z2_hess_ldl_all_positive"] is False
    assert nc["NC_QC1_P6_02_square_Z2_L8_N64"]["Z2_shear_negative_pivot_upper_arb256"] < 0.0


def test_live_fast_arb256_l6_monovacancy_replay() -> None:
    import numpy as np

    a_lat, b_mat, b_inv, x_prist = a2_supercell_geometry(6)
    rc = RC_FACTOR_A2 * a_lat
    x_vac0 = np.delete(x_prist, 3 * 6 + 3, axis=0)
    x_rel_f64, x_rel_mp = relax_configuration_f64_then_mp100(
        x_vac0, b_mat, b_inv, rc, pinned_indices=[0], l_side=6, newton_steps_mp100=5
    )
    cert = certify_state_arb256_and_mp100(
        x_rel_mp, x_rel_f64, b_mat, b_inv, rc, pinned_indices=[0], l_side=6, check_ldl=True
    )
    assert cert.grad_free_inf_upper < 1e-40
    assert cert.hess_ldl_all_pivots_positive is True
    assert cert.mpmath_energy_diff < 1e-55
