"""Suite #26 — Wave 16 Unified Multi-Domain `ker(V_0)` Blind AUROC (`Q3-15`) & 8th Sealed Shard (`112` Triples) Verification."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from build_amendment_q1_tasks import verify_q1_task_subprocess  # noqa: E402
from build_wave16_ca_rtl_selectswap_shard import (  # noqa: E402
    SHARD_FILENAME,
    audit_wave16_disjointness_and_length,
    build_wave16_ca_rtl_selectswap_specs,
)
from harvest_2turn_cpu import SHARDS_DIR, verify_sealed_shard_integrity  # noqa: E402
from honest_auroc import audit_code_length_confounding  # noqa: E402
from lean4_quantum_oracle import verify_lean4_quantum_candidate  # noqa: E402
from train_ker_v0_t4_overnight import load_verified_shard_triples  # noqa: E402


def test_wave16_unified_multidomain_dag_ker_v0_blind_auroc_and_negative_controls() -> None:
    report_path = HERE / "out_qc3_w16_unified_dag_ker_v0_auroc.json"
    assert report_path.is_file()
    rep = json.loads(report_path.read_text(encoding="utf-8"))

    # Verify canonical SHA-256 payload digest
    payload_copy = dict(rep)
    recorded_sha = payload_copy.pop("sha256_payload")
    canon = json.dumps(payload_copy, sort_keys=True, separators=(",", ":")).encode("utf-8")
    assert hashlib.sha256(canon).hexdigest() == recorded_sha

    assert rep["milestone"] == "Q3-15"
    assert rep["cpu_only_enforced"] is True
    assert rep["gpu_hours_used"] == 0.0

    # Prior Wave 6 and Wave 7 receipts must remain untouched in git
    git_diff = subprocess.check_output(
        [
            "git",
            "status",
            "--porcelain",
            "solvers/quantumlm_loop/out_qc3_honest_auroc_loop_report.json",
            "solvers/quantumlm_loop/out_qc3_w7_cpu_wire_dag_auroc_report.json",
        ],
        cwd=str(REPO_ROOT),
        text=True,
    ).strip()
    assert git_diff == "", f"Historical Wave 6/7 AUROC receipts were modified: {git_diff}"

    # Strict length deconfounding across all 4 splits
    for split_key, audit in rep["deconfounded_split_length_audits"].items():
        assert audit["length_deconfounded"] is True, f"Length confounding in {split_key}: {audit}"
        assert 0.42 <= audit["auroc_char_length"] <= 0.58
        assert 0.42 <= audit["auroc_line_count"] <= 0.58
        assert 0.42 <= audit["auroc_token_count"] <= 0.58

    # Exact ker(V_0) null-space orthogonality & NC-W16-03c unprojected rejection
    ns = rep["nullspace_orthogonality_ker_v0"]
    assert ns["selected_bav0t_norm"] < 1e-12
    assert ns["nc_w16_03c_unprojected_leak_norm"] >= 0.99
    assert ns["nc_w16_03c_rejected"] is True

    # Validation selection & blind test_ext / OOD_W5 dual-path AUROC consistency
    sel = rep["selected_hyperparameters"]
    assert sel["validation_auroc_mann_whitney"] >= 0.78
    assert sel["validation_dual_path_discrepancy"] <= 1e-12

    blind = rep["blind_heldout_results"]
    for block_key in (
        "test_ext_honest_auroc",
        "ood_w5_honest_auroc",
        "combined_blind_test_plus_ood_honest_auroc",
    ):
        blk = blind[block_key]
        assert blk["dual_path_discrepancy"] <= 1e-12
        assert blk["brier_score"] is not None and 0.0 < blk["brier_score"] < 0.35
        assert blk["ece_10bin"] is not None and 0.0 <= blk["ece_10bin"] < 0.30
        assert 0.42 <= blk["shuffled_label_auroc_control"] <= 0.58

    # Blind test_ext beats both Wave 6 (0.611328) and Wave 7 (0.589844); combined blind beats Wave 7 (0.624023)
    assert blind["test_ext_honest_auroc"]["auroc_mann_whitney"] > 0.611328
    assert blind["test_ext_within_task_group_auroc"] >= 0.67
    assert blind["ood_w5_within_task_group_auroc"] >= 0.74
    assert blind["combined_blind_test_plus_ood_honest_auroc"]["auroc_mann_whitney"] > 0.624023

    # Exact qubit-wire + identifier alpha-renaming invariance
    inv = rep["qubit_wire_and_alpha_relabeling_invariance"]
    assert inv["exact_invariance_verified"] is True
    assert inv["abs_auroc_delta"] <= 1e-12
    assert inv["mean_abs_prob_drift"] <= 1e-12

    # Negative control NC-W16-03a (direction & sign erasure degrades val and blind AUROC)
    nc_a = rep["negative_controls"]["NC_W16_03a_direction_and_sign_erasure"]
    assert nc_a["full_minus_erased_val_gain"] >= 0.15
    assert nc_a["full_minus_erased_blind_gain"] >= 0.05


def test_wave16_8th_shard_integrity_live_oracle_and_112_total_triples() -> None:
    w16_path = SHARDS_DIR / SHARD_FILENAME
    assert verify_sealed_shard_integrity(w16_path) is True
    rows = [json.loads(ln) for ln in w16_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(rows) == 12

    py_rows = [r for r in rows if r["language"] == "python"]
    lean_rows = [r for r in rows if r["language"] == "lean4"]
    assert len(py_rows) == 6
    assert len(lean_rows) == 6
    assert all(r["classical_choice_free"] is True for r in lean_rows)

    pos_codes = [r["chosen_code"] for r in rows]
    neg_codes = [r["rejected_turn1_code"] for r in rows]
    len_audit = audit_code_length_confounding(pos_codes + neg_codes, [1] * 12 + [0] * 12)
    assert len_audit["length_deconfounded"] is True
    assert 0.42 <= len_audit["auroc_char_length"] <= 0.58
    assert 0.42 <= len_audit["auroc_line_count"] <= 0.58

    specs = build_wave16_ca_rtl_selectswap_specs()
    hygiene = audit_wave16_disjointness_and_length(specs)
    assert hygiene["max_similarity_overall"] < 0.85

    forbidden = re.compile(
        r"(z[ée]ro axiomes?|zero axioms?|enti[èe]rement v[ée]rifi[ée]s?|fully verified|"
        r"prouve l['’]avantage quantique|proves quantum advantage|\bgarant[a-z]*\b|\bguarante[a-z]*\b)",
        re.IGNORECASE,
    )
    assert forbidden.search(w16_path.read_text(encoding="utf-8")) is None

    # Live replay 2 Python tasks (CA-20 fastpath + FeMoco dirty SelectSwap) and 2 constructive Lean 4 tasks
    for py_rec in (rows[0], rows[4]):
        task_obj = {
            "task_id": py_rec["task_id"],
            "domain": py_rec["domain"],
            "prompt": py_rec["prompt"],
            "test_harness": py_rec["test_harness"],
        }
        assert verify_q1_task_subprocess(task_obj, py_rec["rejected_turn1_code"])["passed"] is False
        assert verify_q1_task_subprocess(task_obj, py_rec["chosen_code"])["passed"] is True
        assert verify_q1_task_subprocess(task_obj, py_rec["view_a_prime_code"])["passed"] is True

    for ln_rec in (rows[6], rows[10]):
        res_neg = verify_lean4_quantum_candidate(
            ln_rec["rejected_turn1_code"],
            ln_rec["required_theorems"],
            extra_harness_lean=ln_rec["extra_harness_lean"],
            forbid_classical_choice=True,
        )
        res_pos = verify_lean4_quantum_candidate(
            ln_rec["chosen_code"],
            ln_rec["required_theorems"],
            extra_harness_lean=ln_rec["extra_harness_lean"],
            forbid_classical_choice=True,
        )
        assert res_neg["passed"] is False
        assert res_pos["passed"] is True and res_pos["classical_choice_free"] is True

    shard_names, triples = load_verified_shard_triples()
    assert len(shard_names) >= 8
    assert len(triples) >= 112

    smoke = json.loads((HERE / "out_t4_overnight_smoke_receipt.json").read_text(encoding="utf-8"))
    assert smoke["verified_inputs"]["total_2turn_records"] >= 112
    assert len(smoke["verified_inputs"]["verified_shards"]) >= 8
