"""Pytest verification suite for QC Stream 3 CPU closed-loop preparation (`QC3-Q1`: `Q3-01` & `Q3-02`)."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import pytest

from build_amendment_q1_tasks import TASKS_DIR, verify_q1_task_subprocess
from harvest_2turn_cpu import (
    harvest_2turn_cpu_shard,
    load_verified_train_tasks,
    verify_sealed_shard_integrity,
)
from leakage_hygiene import (
    HISTORICAL_HIVEMIND_HELD_OUT_TEST_TASKS,
    LeakageViolation,
    audit_task_catalog_hygiene,
    deterministic_split_from_task_id,
)
from real_local_checks import run_real_executed_local_checks


HERE = Path(__file__).resolve().parent


def test_sealed_amendment_q1_catalog_and_splits() -> None:
    manifest_path = TASKS_DIR / "amendment_q1_manifest.sha256.json"
    catalog_path = TASKS_DIR / "amendment_q1_tasks.json"
    assert manifest_path.is_file() and catalog_path.is_file()

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    tasks = json.loads(catalog_path.read_text(encoding="utf-8"))

    assert manifest["total_tasks"] == 64
    assert manifest["splits"]["train"] >= 32
    assert manifest["splits"]["validation"] >= 16
    assert manifest["splits"]["test_ext"] >= 16
    assert manifest["leakage_audit"]["max_similarity_vs_historical_test"] < 0.85
    assert manifest["leakage_audit"]["max_similarity_any_pair"] < 0.85

    summary = audit_task_catalog_hygiene(tasks)
    assert summary.total_tasks == 64
    assert summary.validation_count >= 16
    assert summary.test_ext_count >= 16
    assert summary.train_count >= 32


def test_negative_controls_leakage_hygiene_rejects_clones_and_contaminated_ids() -> None:
    tasks = json.loads((TASKS_DIR / "amendment_q1_tasks.json").read_text(encoding="utf-8"))

    # 1. Planted near-duplicate of historical held-out `q_test_rx_from_h_rz_h` -> must fail closed
    clone_tasks = copy.deepcopy(tasks)
    hist_rx = next(h for h in HISTORICAL_HIVEMIND_HELD_OUT_TEST_TASKS if h["task_id"] == "q_test_rx_from_h_rz_h")
    clone_tasks[0]["reference_code"] = hist_rx["reference_code"]
    with pytest.raises(LeakageViolation, match="Historical test leakage"):
        audit_task_catalog_hygiene(clone_tasks)

    # 2. Planted banned `parametric_quantum:rx_decomp_*` ID -> must fail closed
    banned_tasks = copy.deepcopy(tasks)
    bad_id = "parametric_quantum:rx_decomp_07"
    banned_tasks[0]["task_id"] = bad_id
    banned_tasks[0]["split"] = deterministic_split_from_task_id(bad_id)
    with pytest.raises(LeakageViolation, match="Banned contaminated task_id"):
        audit_task_catalog_hygiene(banned_tasks)

    # 3. Planted split tampering violating `sha256 % 4` -> must fail closed
    tampered = copy.deepcopy(tasks)
    tampered[0]["split"] = "train" if tampered[0]["split"] != "train" else "validation"
    with pytest.raises(LeakageViolation, match="violates sha256 % 4"):
        audit_task_catalog_hygiene(tampered)


def test_2turn_cpu_harvester_and_shard_sha256_integrity(tmp_path: Path) -> None:
    receipt = harvest_2turn_cpu_shard(
        mode="bootstrap-selftest",
        shard_name="test_shard.jsonl",
        shards_dir=tmp_path,
    )
    assert receipt["cpu_only_enforced"] is True
    assert receipt["gpu_hours_used"] == 0.0
    assert receipt["train_tasks_evaluated"] == 32
    assert receipt["turn1_passes"] == 0
    assert receipt["turn2_repairs"] == 32
    assert receipt["sealed_records_count"] == 32

    shard_file = tmp_path / "test_shard.jsonl"
    assert verify_sealed_shard_integrity(shard_file) is True

    # Negative control: 1-byte tampering of sealed shard must fail closed
    shard_file.write_text(shard_file.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Shard SHA-256 integrity failure"):
        verify_sealed_shard_integrity(shard_file)


def test_declarative_t4_spec_guards() -> None:
    spec = json.loads((HERE / "configs" / "t4_amendment_q1_spec.json").read_text(encoding="utf-8"))
    assert spec["requires_human_gate"] == "H-GCP"
    t4 = spec["gpu_profiles"]["t4"]
    assert t4["bf16"] is False
    assert t4["fp16_grad_scaler"] is True
    assert t4["nf4_base_quantization"] is True
    assert t4["precompute_ref_logprobs_offline"] is True
    assert t4["vram_ceiling_gb"] <= 13.5
    stage_c = spec["training_stages"]["stage_c_offline_dpo_dapo"]
    assert stage_c["online_grpo_enabled"] is False
    assert stage_c["kl_beta"] >= 0.25
    assert stage_c["val_min_tasks"] >= 16
    assert spec["serving_and_safety"]["exit_trap_auto_shutdown"] is True


def test_wave3_additive_expansion_shard_and_zero_leakage(tmp_path: Path) -> None:
    from harvest_wave3_expansion_cpu import harvest_wave3_expansion_shard

    rec = harvest_wave3_expansion_shard(
        shard_name="test_wave3_expansion.jsonl",
        shards_dir=tmp_path,
    )
    assert rec["preserves_wave1_amendment_q1_untouched"] is True
    assert rec["cpu_only_enforced"] is True
    assert rec["gpu_hours_used"] == 0.0
    assert rec["tasks_evaluated"] == 8
    assert rec["turn1_rejections"] == 8
    assert rec["turn2_repairs"] == 8
    assert rec["sealed_records_count"] == 8
    assert rec["leakage_audit"]["max_similarity_vs_historical_test"] < 0.85
    assert rec["leakage_audit"]["max_similarity_vs_q1_val_and_test_ext"] < 0.85
    assert verify_sealed_shard_integrity(tmp_path / "test_wave3_expansion.jsonl") is True


def test_wave4_qc4_additive_shard_and_zero_leakage(tmp_path: Path) -> None:
    from harvest_wave4_qc4_cpu import harvest_wave4_qc4_shard

    rec = harvest_wave4_qc4_shard(
        shard_name="test_wave4_qc4.jsonl",
        shards_dir=tmp_path,
    )
    assert rec["preserves_wave1_amendment_q1_untouched"] is True
    assert rec["preserves_wave3_shard_untouched"] is True
    assert rec["cpu_only_enforced"] is True
    assert rec["gpu_hours_used"] == 0.0
    assert rec["tasks_evaluated"] == 8
    assert rec["turn1_rejections"] == 8
    assert rec["turn2_repairs"] == 8
    assert rec["sealed_records_count"] == 8
    assert rec["leakage_audit"]["max_similarity_vs_historical_test"] < 0.85
    assert rec["leakage_audit"]["max_similarity_vs_q1_val_and_test_ext"] < 0.85
    assert rec["leakage_audit"]["max_similarity_vs_wave3_shard"] < 0.85
    assert verify_sealed_shard_integrity(tmp_path / "test_wave4_qc4.jsonl") is True


def test_honest_auroc_dual_path_and_ood_w5_hygiene() -> None:
    import hashlib
    from honest_auroc import audit_code_length_confounding, dual_verified_auroc, evaluate_honest_auroc
    from jepa_ker_v0_auroc_goal_loop import OUT_REPORT_PATH
    from train_ker_v0_t4_overnight import enforce_budget_fuse, run_dry_run_cpu_smoke

    # 1. Exact tie-handling equivalence between Mann-Whitney U and ROC trapezoidal area
    y = [1, 0, 1, 1, 0, 0, 1, 0]
    s = [0.8, 0.2, 0.5, 0.5, 0.5, 0.1, 0.9, 0.5]
    mw, roc, gap = dual_verified_auroc(y, s)
    assert gap < 1e-13
    rep = evaluate_honest_auroc(y, s, probs=s, n_boot=200)
    assert rep.auroc_mann_whitney == rep.auroc_roc_trapezoid

    # 2. Verify OOD_W5 sealed manifest & length-deconfounding (`NC-AUROC-01`, `NC-QC3-05`)
    ood_man = json.loads((TASKS_DIR / "ood_w5_manifest.sha256.json").read_text(encoding="utf-8"))
    ood_raw = (TASKS_DIR / "ood_w5_tasks.json").read_bytes()
    assert hashlib.sha256(ood_raw).hexdigest() == ood_man["catalog_sha256"]
    assert ood_man["total_tasks"] == 16
    assert ood_man["splits"] == {"train": 0, "validation": 8, "test_ext": 8}
    assert ood_man["length_confounding_audit"]["length_deconfounded"] is True
    assert ood_man["leakage_audit"]["max_similarity_vs_amendment_q1"] < 0.85

    # 3. Verify sealed closed-loop honest AUROC receipt (`out_qc3_honest_auroc_loop_report.json`)
    auroc_rep = json.loads(OUT_REPORT_PATH.read_text(encoding="utf-8"))
    saved_sha = auroc_rep.pop("sha256_payload")
    assert hashlib.sha256(json.dumps(auroc_rep, indent=2, sort_keys=True).encode("utf-8")).hexdigest() == saved_sha
    assert auroc_rep["all_negative_controls_passed"] is True
    assert auroc_rep["nullspace_orthogonality_ker_v0"]["selected_bav0t_norm"] < 1e-5
    assert auroc_rep["blind_heldout_results"]["ood_w5_selected_honest_auroc"]["auroc_mann_whitney"] >= 0.70

    # 4. Verify `< $12.00 << 15 EUR / $15` Spot T4 budget fuse (`NC-GCP-01`)
    b_ok = enforce_budget_fuse(max_hours=2.5, max_usd_cap=3.00)
    assert b_ok["estimated_worst_case_usd"] < 1.00
    with pytest.raises(ValueError, match="exceeds hard safety fuse"):
        enforce_budget_fuse(max_hours=2.5, max_usd_cap=15.50)
    with pytest.raises(ValueError, match="NC-GCP-01 REFUSAL"):
        enforce_budget_fuse(max_hours=30.0, max_usd_cap=3.00)

    smoke = run_dry_run_cpu_smoke(max_hours=2.5, max_usd=3.00, max_cycles=3)
    assert smoke["ker_v0_12layer_projection_smoke"]["passed"] is True


def test_qc3_w7_cpu_wire_dag_auroc_hygiene() -> None:
    import hashlib
    import numpy as np
    from cpu_wire_dag_ker_v0_auroc import (
        OUT_REPORT_PATH as W7_REPORT_PATH,
        extract_wire_dag_feature_vector,
        permute_qubit_wires,
    )

    # 1. Verify exact canonical qubit-relabeling invariance on entangling vs reversed-CNOT circuits
    prompt = "Build a 2-qubit QuantumCircuit preparing the Bell state |Phi+> using H and CNOT."
    c_good = "def f():\n    qc = QuantumCircuit(2)\n    qc.h(0)\n    qc.cx(0, 1)\n    return qc\n"
    c_perm = permute_qubit_wires(c_good, seed=3)
    c_bad = "def f():\n    qc = QuantumCircuit(2)\n    qc.h(0)\n    qc.cx(1, 0)\n    return qc\n"
    f_good = extract_wire_dag_feature_vector(prompt, c_good)
    f_perm = extract_wire_dag_feature_vector(prompt, c_perm)
    f_bad = extract_wire_dag_feature_vector(prompt, c_bad)
    assert float(np.linalg.norm(f_good[8:] - f_perm[8:])) == 0.0
    assert f_good[8] == 0.0 and f_bad[8] < 0.0  # vacuous control on |0> caught!

    # 2. Verify sealed Wave 7 CPU wire-DAG AUROC receipt (honest blind evaluation, zero post-blind p-hacking)
    rep = json.loads(W7_REPORT_PATH.read_text(encoding="utf-8"))
    saved_sha = rep.pop("sha256_payload")
    canonical = json.dumps(rep, sort_keys=True, separators=(",", ":")).encode("utf-8")
    assert hashlib.sha256(canonical).hexdigest() == saved_sha
    assert rep["nullspace_orthogonality_ker_v0"]["selected_bav0t_norm"] < 1e-5
    assert rep["negative_controls"]["NC_W7_DAG_03_unprojected_leakage_rejected"] is True
    assert rep["qubit_wire_relabeling_invariance_H1"]["passed_H1_relabeling_invariance"] is True
    assert rep["qubit_wire_relabeling_invariance_H1"]["abs_auroc_delta"] == 0.0
    assert rep["selected_on_validation"]["gain_over_wave6_validation_0_6401"] > 0.05
    nc1 = rep["negative_controls"]["NC_W7_DAG_01_wire_direction_erasure"]
    assert nc1["directed_minus_erased_val_gain"] > 0.10
    assert nc1["directed_minus_erased_test_ext_gain"] > 0.02


def test_wave10_sdk_examples_additive_shard_and_zero_leakage(tmp_path: Path) -> None:
    from harvest_wave10_sdk_examples_cpu import harvest_wave10_sdk_examples_shard

    rec = harvest_wave10_sdk_examples_shard(
        shard_name="test_wave10_sdk.jsonl",
        shards_dir=tmp_path,
    )
    assert rec["preserves_wave1_amendment_q1_untouched"] is True
    assert rec["preserves_wave3_shard_untouched"] is True
    assert rec["preserves_wave4_shard_untouched"] is True
    assert rec["preserves_ood_w5_untouched"] is True
    assert rec["cpu_only_enforced"] is True
    assert rec["gpu_hours_used"] == 0.0
    assert rec["tasks_evaluated"] == 12
    assert rec["turn1_rejections"] == 12
    assert rec["turn2_repairs"] == 12
    assert rec["sealed_records_count"] == 12
    assert rec["leakage_audit"]["max_similarity_vs_historical_test"] < 0.85
    assert rec["leakage_audit"]["max_similarity_vs_q1_val_and_test_ext"] < 0.85
    assert rec["leakage_audit"]["max_similarity_vs_ood_w5"] < 0.85
    assert rec["leakage_audit"]["length_deconfounding_audit"]["length_deconfounded"] is True
    assert verify_sealed_shard_integrity(tmp_path / "test_wave10_sdk.jsonl") is True


def test_real_executed_local_checks_pass() -> None:
    res = run_real_executed_local_checks()
    assert res["replaces_legacy_static_dir_presence"] is True
    assert res["all_passed"] is True
    assert res["passed_checks"] == res["total_checks"]
    assert res["total_checks"] >= 19
    assert res["honest_local_pass_rate"] == 1.0
