"""Unit and deterministic replay tests for QC2-P5 (`Q2-17`) Quantics-MPO + Krylov-Schur."""

from __future__ import annotations

import hashlib
import json

import numpy as np

from quantics_krylov_high_photon import (
    REPORT_PATH,
    apply_quantics_mpo_vec,
    arb_256bit_nojump_survival,
    build_single_mode_high_photon_cat,
    compress_operator_to_quantics_mpo,
    propagate_quantics_krylov_with_certified_bound,
)


def test_quantics_mpo_contraction_and_oseledets_bound() -> None:
    h_eff, _, psi0 = build_single_mode_high_photon_cat(alpha_sq=20.0, dim=128)
    mpo = compress_operator_to_quantics_mpo(h_eff, abs_svd_tol=1e-13)
    assert mpo.q_bits == 7 and mpo.dim == 128
    assert mpo.total_bytes < 0.25 * (3 * h_eff.nbytes)
    y_mpo = apply_quantics_mpo_vec(mpo, psi0)
    y_dense = h_eff @ psi0
    fp_margin = 64.0 * mpo.q_bits * np.finfo(np.float64).eps * float(np.linalg.norm(h_eff, ord="fro"))
    assert float(np.linalg.norm(y_mpo - y_dense)) <= mpo.tt_svd_frobenius_upper_bound + fp_margin


def test_sealed_qc2_p5_report_integrity_and_gates() -> None:
    data = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    saved_sha = data.pop("sha256_payload")
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")
    assert hashlib.sha256(canonical).hexdigest() == saved_sha
    assert data["all_qc2_p5_gates_passed"] is True
    assert len(data["cases"]) == 4
    for c in data["cases"]:
        assert c["combined_vs_dense_layer2_ratio"] < 0.25
        if c["fock_dim"] >= 256:
            assert c["combined_vs_dense_layer2_ratio"] < 0.15
        assert c["max_state_l2_err"] <= c["max_apost_state_bound"] + 1e-14
        assert c["max_apost_state_bound"] <= 1e-10
        assert c["krylov_orthonormality_defect_fro"] < 1e-13
    nc = data["negative_controls"]
    assert nc["NC_QC2_P5_01_chi1_mpo_truncation"]["detected_and_rejected_by_1e10_gate"] is True
    assert nc["NC_QC2_P5_01_m2_krylov_truncation"]["detected_and_rejected_by_1e10_gate"] is True


def test_live_d128_quantics_krylov_vs_arb256_replay() -> None:
    h_eff, _, psi0 = build_single_mode_high_photon_cat(alpha_sq=20.0, dim=128)
    mpo = compress_operator_to_quantics_mpo(h_eff, abs_svd_tol=1e-13, low_sector_mask=np.arange(128) < 68)
    seg = propagate_quantics_krylov_with_certified_bound(mpo, psi0, t=0.5, krylov_m=28, max_substep_dt=0.0125)
    arb_mid, _ = arb_256bit_nojump_survival(h_eff, psi0, t=0.5, order=32)
    assert abs(seg["survival_t"] - arb_mid) <= seg["apost_survival_bound"]
    assert seg["apost_state_bound"] <= 1e-10
    assert (mpo.total_bytes + seg["peak_subspace_bytes"]) / (3 * h_eff.nbytes) < 0.25
