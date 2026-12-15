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


def test_real_executed_local_checks_pass() -> None:
    res = run_real_executed_local_checks()
    assert res["replaces_legacy_static_dir_presence"] is True
    assert res["all_passed"] is True
    assert res["passed_checks"] == 11
    assert res["total_checks"] == 11
    assert res["honest_local_pass_rate"] == 1.0
