"""Suite #20 — Wave 13 End-to-End Complex Challenge Verification:
  1. Google Quantum AI Kaggle `kickmix` (`arXiv:2610.23832`) + Alice & Bob `53q` 2D *Unfolded Distillation*
     (`arXiv:2507.12511`) & `FeMoco` `SelectSwap` QROM co-design (`Q2-24`).
  2. `OPX1000 / NVQLink` continuous 1,000-round sliding-window 2D pointed cellular-automaton LDPC-cat
     stream `[20,10,5]`, `[55,22,9]`, `[78,26,12]` + `Beryllium` dead-qubit super-stabilizer detours (`Q4-17`).
  3. `ETH25` Bosonic Wigner Tomography challenge (`Dynamiqs 0.3.7` vs `QuTiP 5.3.1` 80D dissipative cat,
     `50%` missing pixels, blind affine IQ registration, Kaggle 5-fold OOF FISTA spectraplex projection, `Q2-25`).
  4. `< 60 s` single-command 3-card surgical demonstrator receipt (`Q3-13`).
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]

for rel in (
    "solvers/kickmix_kaggle_benchmarks",
    "solvers/astrolabe_qec",
    "solvers/alice_bob_sdk_tutorials",
):
    p = str(REPO_ROOT / rel)
    if p not in sys.path:
        sys.path.insert(0, p)

from kickmix_e2e_benchmarks import KickmixCircuit, wrap_phase_diff  # noqa: E402
import pytest

# run_eth25_wigner_tomography_challenge imports jax at module level, and the roadmap loop does not
# install jax. Without this guard the module errors during collection and takes the whole loop down
# with exit 2, which is how dynamiqs behaved one layer up. Same remedy, same reason.
pytest.importorskip("jax", reason="jax is not installed; the ETH25 Wigner runner needs it")

from run_eth25_wigner_tomography_challenge import (  # noqa: E402
    project_quantum_spectraplex,
    uhlmann_fidelity,
)
from sliding_window_ca_ldpccat_nvqlink import (  # noqa: E402
    CA_CODE_SPECS,
    build_pointed_ca_code,
    exact_quasi_cyclic_ca_distance,
    gf2_rank,
)


def _verify_canonical_sha256(json_path: Path) -> dict:
    assert json_path.is_file(), f"Missing sealed JSON report: {json_path}"
    data = json.loads(json_path.read_text(encoding="utf-8"))
    claimed = data["artifact_sha256"]
    view = {k: v for k, v in data.items() if k != "artifact_sha256"}
    actual = hashlib.sha256(json.dumps(view, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    assert actual == claimed, f"SHA-256 mismatch in {json_path.name}: {actual} != {claimed}"
    return data


def test_kickmix_kaggle_benchmarks_and_gidney_hmr_negative_controls() -> None:
    rep = _verify_canonical_sha256(HERE / "out_kickmix_kaggle_e2e_report.json")
    assert rep["all_w13_kickmix_gates_passed"] is True
    assert rep["benchmark_1_fusion_coulomb_inv_sqrt"]["toffoli_compression_pct"] >= 35.0
    assert rep["benchmark_2_dqi_gf16_syndrome_decoder"]["toffoli_compression_pct"] >= 35.0
    assert rep["benchmark_3_femoco_selectswap_and_unfolded_codesign"]["toffoli_compression_pct"] >= 35.0

    unfolded = rep["benchmark_3_femoco_selectswap_and_unfolded_codesign"]["unfolded_distillation_and_cat_factories"]
    assert unfolded["unfolded_19q_reinterpreted_logical_qubits"] == 5
    assert unfolded["unfolded_19q_stabilizer_rank"] == 14
    assert unfolded["unfolded_commutes_all_14_checks"] is True
    assert unfolded["weight1_undetected_faults"] == 0
    assert unfolded["weight2_undetected_faults"] == 0
    assert unfolded["weight3_undetected_faults"] == 35
    assert (
        unfolded["factory_spacetime_qubit_rounds_for_subroutine"][
            "volume_reduction_unfolded53q_vs_surface15to1_x"
        ]
        > 500.0
    )

    assert rep["negative_controls"]["NC_W13_01a_missing_cz_fixup"]["control_passed"] is True
    assert rep["negative_controls"]["NC_W13_01b_rare_carry_boundary_4095"]["control_passed"] is True

    # Live SIMD64 check of Gidney TEMP_AND + HMR vs missing CZ fixup (NC-W13-01a)
    ckt_ok = KickmixCircuit("test_hmr_ok", 3, (0, 1), (0, 1), (2,))
    ckt_ok.temp_and(0, 1, 2)
    ckt_ok.z(2)
    ckt_ok.hmr_uncompute_and(0, 1, 2, omit_cz_fixup=False)

    ckt_bug = KickmixCircuit("test_hmr_bug", 3, (0, 1), (0, 1), (2,))
    ckt_bug.temp_and(0, 1, 2)
    ckt_bug.z(2)
    ckt_bug.hmr_uncompute_and(0, 1, 2, omit_cz_fixup=True)

    c0_mask = 0xFFFFFFFFFFFFFFFF
    c1_mask = 0xFFFFFFFFFFFFFFFF
    w_ok, phi_ok = ckt_ok.simulate_simd64([c0_mask, c1_mask, 0], np.random.default_rng(42))
    w_bug, phi_bug = ckt_bug.simulate_simd64([c0_mask, c1_mask, 0], np.random.default_rng(42))
    assert w_ok[2] == 0 and w_bug[2] == 0
    assert float(np.max(wrap_phase_diff(phi_ok, np.full(64, math.pi)))) < 1e-12
    assert int(np.sum(wrap_phase_diff(phi_bug, np.full(64, math.pi)) > 1.0)) > 15


def test_ca_ldpccat_table_ii_nvqlink_stream_and_beryllium_wafer_detour() -> None:
    rep = _verify_canonical_sha256(REPO_ROOT / "solvers" / "astrolabe_qec" / "out_w13_ca_ldpccat_nvqlink_stream.json")
    assert rep["all_w13_nvqlink_wafer_gates_passed"] is True

    # Live independent GF(2) verification of [20, 10, 5], [55, 22, 9], [78, 26, 12]
    for _name, spec in CA_CODE_SPECS.items():
        h_mat, g_mat = build_pointed_ca_code(spec["H"], spec["L"], spec["row_shapes"])
        assert h_mat.shape[1] == spec["expected_n"]
        assert h_mat.shape[1] - gf2_rank(h_mat) == spec["expected_k"]
        assert exact_quasi_cyclic_ca_distance(g_mat, spec["L"]) == spec["expected_d"]
        assert bool(np.all(h_mat.sum(axis=1) == 4))

    c3 = rep["continuous_1000round_sliding_window_streams"][-1]
    assert c3["code"] == "code3_78_26_12" and c3["physical_error_p"] == 0.0015
    assert c3["single_tier_hard_d2_lookahead"]["timing"]["mean_us_per_committed_round"] > 1.0
    assert c3["two_tier_astrolabe_fpga_nvqlink_d2"]["timing"]["mean_us_per_committed_round"] < 0.40
    assert c3["two_tier_astrolabe_fpga_nvqlink_d2"]["timing"]["final_terhal_backlog_us_after_1000r"] == 0.0
    assert c3["two_tier_astrolabe_fpga_nvqlink_d2"]["fpga_fastpath_hit_rate"] >= 0.90

    wafer = rep["beryllium_dead_qubit_wafer_detour_code3"]
    assert wafer["super_stabilizer_detour"]["undetected_weight1_faults"] == 0
    assert wafer["nc_w13_02a_naive_check_drop"]["undetected_weight1_faults"] > 0
    assert wafer["ler_improvement_factor_x"] >= 50.0


def test_eth25_wigner_tomography_kaggle_oof_and_60s_showcase_receipt() -> None:
    rep = _verify_canonical_sha256(
        REPO_ROOT / "solvers" / "alice_bob_sdk_tutorials" / "out_eth25_wigner_tomography_e2e.json"
    )
    assert rep["all_eth25_wigner_gates_passed"] is True
    assert rep["task_a_dynamiqs_vs_qutip_generation"]["dynamiqs_vs_qutip_80d_trace_distance"] < 1e-8
    for _state, s_rep in rep["task_b_noisy_50pct_missing_reconstructions"].items():
        assert s_rep["spectraplex_fista_fidelity"] >= 0.94
        assert s_rep["nc_w13_03a_unconstrained_min_eigenvalue"] < -0.03
        assert s_rep["nc_w13_03a_sigma0p08_min_eigenvalue"] < -0.03

    aff = rep["task_c_noise_sweep_and_affine_iq_calibration"]["affine_distorted_dissipative_cat"]
    assert aff["affine_calibrated_oof_fista_fidelity"] >= 0.94
    assert aff["fidelity_gain_from_affine_calibration"] >= 0.25

    # Live Smolin Euclidean spectraplex projection vs naive clip-and-divide optimality check
    x_unphys = np.diag([0.8, 0.6, -0.4]).astype(np.complex128)
    rho_proj = project_quantum_spectraplex(x_unphys)
    rho_naive = np.diag([0.8 / 1.4, 0.6 / 1.4, 0.0]).astype(np.complex128)
    assert np.allclose(rho_proj, np.diag([0.6, 0.4, 0.0]), atol=1e-12)
    assert np.linalg.norm(x_unphys - rho_proj, "fro") < np.linalg.norm(x_unphys - rho_naive, "fro")
    assert abs(uhlmann_fidelity(rho_proj, rho_proj) - 1.0) < 1e-12

    demo = _verify_canonical_sha256(
        REPO_ROOT / "examples" / "alice_bob_60s_demo" / "out_alice_bob_60s_demo_receipt.json"
    )
    assert demo["all_3_surgical_cards_passed"] is True
    assert demo["under_60s_wall_clock_budget"] is True
    assert demo["total_elapsed_seconds"] < 60.0
