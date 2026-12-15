#!/usr/bin/env python3
"""Pytest verification suite for `QC4-P4` (`Q4-12`: 2D LDPC-Cat BP + Astrolabe-Cat-LLR & Honest QEC AUROC)."""

from __future__ import annotations

import hashlib
import json

from ldpccat_2d_bp_astrolabe_felis import (
    OUT_PATH,
    build_5x8_product_parity_checks,
    integer_min_sum_bp_decode,
    project_2d_h8_rep5_logical_word,
    run_qc4_p4_benchmark,
)
import numpy as np


def test_sealed_qc4_p4_report_sha256_and_gates() -> None:
    assert OUT_PATH.is_file()
    rep = json.loads(OUT_PATH.read_text(encoding="utf-8"))
    saved_sha = rep.pop("sha256_payload")
    recomputed_sha = hashlib.sha256(
        json.dumps(rep, indent=2, sort_keys=True).encode("utf-8")
    ).hexdigest()
    assert saved_sha == recomputed_sha
    assert rep["all_qc4_p4_gates_passed"] is True
    assert rep["code_parameters"]["floating_point_multiplies_in_bp_core"] == 0
    assert rep["code_parameters"]["integer_multiplies_in_bp_core"] == 0

    ler = rep["heldout_logical_error_rates_3000_blocks"]
    assert ler["astrolabe_cat_llr_soft_minsum_bp_ler"] < ler["hard_1bit_minsum_bp_ler"]
    assert ler["ler_reduction_vs_1bit_bp_factor"] > 2.5
    assert ler["nc_qc4_12_shuffled_parity_graph_ler"] > ler["hard_1bit_minsum_bp_ler"]

    blk_auroc = rep["honest_auroc_post_decoding_logical_failure_detection"]["astrolabe_soft_risk_auroc"]
    assert blk_auroc["dual_path_discrepancy"] < 1e-12
    assert blk_auroc["auroc_mann_whitney"] > 0.90
    assert 0.46 <= blk_auroc["shuffled_label_auroc_control"] <= 0.54


def test_live_2d_bp_noiseless_and_multi_error_recovery() -> None:
    checks = build_5x8_product_parity_checks()
    assert len(checks) == 60
    # Valid codeword for message 0 (all zeros) -> +16 LLR everywhere except 4 flipped positions with weak -3 LLR
    llr = np.full(40, 16, dtype=np.int64)
    for bad_q in (0, 9, 18, 27):
        llr[bad_q] = -3
    post, unsat = integer_min_sum_bp_decode(llr, checks, n_iters=6)
    msg, margin = project_2d_h8_rep5_logical_word(post)
    assert unsat == 0
    assert np.array_equal(msg, np.zeros(4, dtype=np.int64))
    assert margin > 100


def test_live_fast_qc4_p4_felis_replay() -> None:
    rep = run_qc4_p4_benchmark(n_test_blocks=160, write_json=False)
    assert rep["all_qc4_p4_gates_passed"] is True
