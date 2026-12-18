"""Suite #29 — Wave 18 (`Q4-25`) End-to-End Verification of Four Complex Quantum Algorithms
Across Decryption, Condensed-Matter Physics, Quantum Biology, and Quantum Cosmology (`v2.4.0`)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from run_four_domain_quantum_algorithms import (  # noqa: E402
    DEFAULT_OUT_JSON,
    build_jw_majorana_8,
    build_zeckendorf_weights,
    reversible_zeckendorf_modexp,
    zeckendorf_encode,
)


def test_wave18_report_sha256_and_all_prereg_gates() -> None:
    assert DEFAULT_OUT_JSON.is_file(), f"Missing report {DEFAULT_OUT_JSON}"
    rep = json.loads(DEFAULT_OUT_JSON.read_text(encoding="utf-8"))
    payload_copy = dict(rep)
    recorded_sha = payload_copy.pop("report_sha256")
    canon = json.dumps(payload_copy, sort_keys=True, separators=(",", ":")).encode("utf-8")
    assert hashlib.sha256(canon).hexdigest() == recorded_sha
    assert rep["prereg_id"] == "QC-W18-FOUR-DOMAIN-QUANTUM-ALGORITHMS-V24"
    assert rep["version"] == "v2.4.0"
    assert rep["all_prereg_hypotheses_and_negative_controls_passed"] is True


def test_p1_decryption_zeckendorf_regev_and_subset_consensus_lll() -> None:
    rep = json.loads(DEFAULT_OUT_JSON.read_text(encoding="utf-8"))
    p1 = rep["problems"]["P1_decryption_zeckendorf_regev_lll"]
    ta = p1["track_A_pure_algorithmic"]
    tb = p1["track_B_lean4_qec_fpga_codesign"]

    assert ta["adjacent_active_bit_violations"] == 0
    assert ta["reversible_uncomputation_verified"] is True
    assert ta["active_multiply_stage_reduction_pct"] >= 20.0
    assert ta["rsa2048_regev_square_tree_logical_qubits"] == 100352
    assert ta["rsa2048_fibonacci_regev_logical_qubits"] == 14400
    assert ta["rsa2048_logical_space_reduction_factor"] > 6.9
    assert ta["semiprime_qft_clean_recovery_rate"] == "3/3"
    assert ta["nc_w18_p1_full_batch_25pct_corrupt_recovery_rate"] == "0/3"
    assert ta["subset_consensus_25pct_corrupt_recovery_rate"] == "3/3"

    # Live reversible Zeckendorf arithmetic verification
    weights = build_zeckendorf_weights(256)
    for val in (1, 17, 42, 139, 233):
        bits = zeckendorf_encode(val, weights)
        assert sum(b * w for b, w in zip(bits, weights)) == val
        assert all(not (bits[i] == 1 and bits[i + 1] == 1) for i in range(len(bits) - 1))
        mod_res = reversible_zeckendorf_modexp(5, val, 143)
        assert mod_res["result"] == pow(5, val, 143)
        assert mod_res["uncomputed_clean"] is True

    assert tb["ldpc_cat_d16_physical_data_qubits"] == 50426
    assert tb["fpga_reaction_speedup_factor"] > 500.0


def test_p2_physics_a2_commutator_strang_and_anderson_dual_bracket() -> None:
    rep = json.loads(DEFAULT_OUT_JSON.read_text(encoding="utf-8"))
    p2 = rep["problems"]["P2_physics_a2_commutator_strang_anderson"]
    ta = p2["track_A_pure_algorithmic"]

    assert ta["n_sites"] == 9 and ta["n_bonds"] == 27 and ta["n_triangles"] == 18
    assert ta["max_intra_matching_commutator_fro"] == 0.0
    assert ta["nested_commutator_alpha2_optimized"] < ta["nested_commutator_alpha2_worst_sampled"]
    assert ta["boundary_fused_strang_bond_gates"] < ta["matched_unfused_bond_gate_budget"]
    assert ta["unitary_spectral_error_reduction_factor"] >= 10.0
    assert ta["anderson_dual_lower_bound_J"] == -27.0
    assert ta["exact_ground_energy_J"] == -21.0
    assert ta["bracket_valid"] is True
    assert ta["nc_w18_p2b_rejected_by_anderson_gate"] is True


def test_p3_biology_bliss_qubitization_and_cytochrome_p450() -> None:
    rep = json.loads(DEFAULT_OUT_JSON.read_text(encoding="utf-8"))
    p3 = rep["problems"]["P3_biology_bliss_qubitization_p450"]
    ta = p3["track_A_pure_algorithmic"]
    tb = p3["track_B_lean4_qec_fpga_codesign"]

    assert ta["target_sector_determinants"] == 70
    assert ta["lcu_1norm_reduction_factor"] >= 2.0
    assert ta["max_target_sector_eigenvalue_drift_eh"] < 1e-12
    assert ta["nc_w18_p3_rejected"] is True
    assert ta["qubitized_walk_unitarity_error"] < 1e-13
    assert ta["walk_phase_energy_error_eh"] < 1e-13
    assert ta["qpe_walk_queries_at_1_6mHa_bliss"] < ta["qpe_walk_queries_at_1_6mHa_raw"] // 5

    p450 = ta["cytochrome_p450_63e_58o_verified_literature"]
    assert p450["BLISS_THC_arXiv_2501_06165"]["logical_memory_qubits"] == 999
    assert p450["BLISS_THC_arXiv_2501_06165"]["l1_norm_eh"] == 130.9
    assert tb["p450_ldpc_cat_d16_physical_memory_cats"] == 3526


def test_p4_cosmology_sparse_syk_wormhole_and_desitter_squeezing() -> None:
    rep = json.loads(DEFAULT_OUT_JSON.read_text(encoding="utf-8"))
    p4 = rep["problems"]["P4_cosmology_sparse_syk_wormhole_desitter"]
    ta = p4["track_A_pure_algorithmic"]
    tb = p4["track_B_lean4_qec_fpga_codesign"]

    # Live Clifford anticommutation check on 8 Majoranas
    gammas = build_jw_majorana_8()
    i16 = np.eye(16, dtype=np.complex128)
    for a in range(8):
        for b in range(8):
            anticomm = gammas[a] @ gammas[b] + gammas[b] @ gammas[a]
            expected = (2.0 * i16) if a == b else np.zeros((16, 16), dtype=np.complex128)
            assert np.allclose(anticomm, expected, atol=1e-14)

    assert ta["inter_clique_commutator_fro_norm"] > 5.0
    assert ta["nc_w18_p4a_h8_trap_max_commutator_fro"] == 0.0
    assert ta["nc_w18_p4a_late_time_otoc_revival_commuting_trap"] > 0.90
    assert ta["nc_w18_p4a_commuting_trap_rejected"] is True
    assert ta["peak_channel_capacity_driver_neg_dot_otoc"] > 1.0
    assert ta["nc_w18_p4b_wormhole_mutual_info_g0_causal_bits"] == 0.0
    assert ta["causal_sign_asymmetry_bits"] >= 0.05
    assert ta["desitter_max_occupation_error"] < 1e-12
    assert ta["desitter_max_entropy_error_nats"] < 1e-12
    assert tb["ca_elevator_60_10_3_5_physical_cats_for_10q_wormhole"] == 60
