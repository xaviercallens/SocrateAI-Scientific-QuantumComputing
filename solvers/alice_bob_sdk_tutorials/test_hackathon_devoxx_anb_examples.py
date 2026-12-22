"""Pytest verification suite for Wave 10 (`QC2-P8`: `Q2-20`) Extended Alice & Bob Quantum Ecosystem Examples."""

from __future__ import annotations

import hashlib
import json

import pytest

# These three suites drive the Alice&Bob tutorial runners, which import dynamiqs at module level.
# dynamiqs pulls in JAX and is not installed by the roadmap loop, so collection used to error and
# take the whole run down with exit 2. Skipping is what the repository's own W20 audit asks for
# ("test de fumée de la démo en CI (skip si qutip/dynamiqs absents)"): a demo dependency that is
# absent should not read as a failing gate. Install dynamiqs to run them.
pytest.importorskip("dynamiqs", reason="dynamiqs (JAX) is not installed; the tutorial runners need it")

from run_hackathon_devoxx_anb_examples import (
    REPORT_PATH,
    WAVE8_REPORT_PATH,
    WAVE9_REPORT_PATH,
    run_tutorial_13_devoxx_landscape_and_anb_estimator,
)


def test_sealed_wave10_hackathon_devoxx_anb_report_and_gates() -> None:
    # Rule 5: verify Wave 8 & Wave 9 sealed reports remain untouched
    w8 = json.loads(WAVE8_REPORT_PATH.read_text(encoding="utf-8"))
    w8_sha = w8.pop("sha256_payload")
    assert hashlib.sha256(json.dumps(w8, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest() == w8_sha
    assert w8_sha == "1fc67040a9b16d249918887a374f1b0aa8be312463b079cb4855cb645066e998"

    w9 = json.loads(WAVE9_REPORT_PATH.read_text(encoding="utf-8"))
    w9_sha = w9.pop("sha256_payload")
    assert hashlib.sha256(json.dumps(w9, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest() == w9_sha
    assert w9_sha == "ae4be6f36c59938db619390e2852127aa7ee9d39cae38f0cb0c7c4f8da658a12"

    data = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    saved_sha = data.pop("sha256_payload")
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")
    assert hashlib.sha256(canonical).hexdigest() == saved_sha

    assert data["cpu_only_enforced"] is True
    assert data["gpu_hours_used"] == 0.0
    assert data["remote_qpu_calls"] == 0
    assert data["wave8_sealed_report_sha256_preserved"] == w8_sha
    assert data["wave9_sealed_report_sha256_preserved"] == w9_sha
    assert data["all_wave10_examples_and_negative_controls_passed"] is True

    repo_root = REPORT_PATH.parent.parent.parent
    assert (repo_root / data["figures"]["png_300dpi"]).is_file()
    assert (repo_root / data["figures"]["svg"]).is_file()

    tut = data["tutorials"]

    # T11: Online pi-pulse calibration under sinusoidal drift + NC-AB-TUT-09
    t11 = tut["T11_eth_hackathon_pi_pulse_drift"]
    assert t11["median_tracked_pi_infidelity"] <= 2e-3
    assert t11["nc_ab_tut_09_frozen_mean_pi_infidelity"] > 0.15
    assert t11["drift_suppression_ratio_frozen_over_tracked"] >= 25.0
    assert t11["nc_ab_tut_09_passed"] is True

    # T12: 75D 2-mode buffer-memory cat stabilization, T_Z/T_X bias, 4-knob drift challenge + NC-AB-TUT-10
    t12 = tut["T12_eth_hackathon_2mode_buffer_cat_challenge"]
    assert t12["hilbert_dims"] == {"N_a": 15, "N_b": 5, "total_dim": 75}
    assert t12["lossless_cat_stabilization_ka0"]["even_cat_fidelity_t9us"] >= 0.96
    assert t12["lossless_cat_stabilization_ka0"]["trace_distance_75d_dynamiqs_vs_qutip"] <= 1e-5
    assert t12["nominal_ka1MHz_lifetimes"]["bias_eta_TZ_over_TX"] >= 15.0
    ch = t12["core_challenge_4knob_drift_compensation"]["calibrated_4knob_compensated"]
    assert ch["relative_bias_error_vs_nominal"] <= 0.12
    assert ch["bias_recovery_ratio_vs_uncompensated"] >= 5.0
    assert t12["nc_ab_tut_10_pi2_pump_phase_mismatch"]["passed"] is True

    # T13: Devoxx 2026 4-corner failure map + anb-estimator secp256k1 Dual-Scale comparison
    t13 = tut["T13_devoxx_2026_and_anb_estimator_dual_scale"]
    assert t13["devoxx_100cycle_failure_landscape"]["four_physical_corners_verified_at_5e4"]["all_4_corners_passed"] is True
    anb = t13["anb_estimator_elliptic_curve_256_dual_scale"]
    assert (anb["logical_qubits"], anb["cx_count"], anb["ccx_count"]) == (2326, 417566265, 324359510)
    assert (
        anb["dual_scale_minimax_1e5_to_1e4_with_psat"]["worst_case_total_error_across_regimes"]
        < anb["single_regime_k1_k2_1e5_optimum"]["degraded_regime_1e4_failure_prob"]
    )


def test_live_devoxx_4corners_and_anb_secp256k1_replay() -> None:
    live = run_tutorial_13_devoxx_landscape_and_anb_estimator()
    assert live["devoxx_100cycle_failure_landscape"]["four_physical_corners_verified_at_5e4"]["all_4_corners_passed"] is True
    assert live["anb_estimator_elliptic_curve_256_dual_scale"]["logical_qubits"] == 2326
