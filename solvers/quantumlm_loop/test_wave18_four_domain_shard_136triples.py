"""Suite #30 — Wave 18 (`Q3-17`) 10th Sealed Hybrid Shard (`136` Cumulative Verified Triples) Verification."""

from __future__ import annotations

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
from build_wave18_four_domain_algorithms_shard import (  # noqa: E402
    PRIOR_9_SHARDS,
    SHARD_FILENAME,
    audit_wave18_disjointness_and_length,
    build_wave18_four_domain_specs,
)
from harvest_2turn_cpu import SHARDS_DIR, verify_sealed_shard_integrity  # noqa: E402
from honest_auroc import audit_code_length_confounding  # noqa: E402
from lean4_quantum_oracle import verify_lean4_quantum_candidate  # noqa: E402
from train_ker_v0_t4_overnight import load_verified_shard_triples  # noqa: E402


def test_wave18_prior_9_shards_untouched_and_10th_shard_sealed() -> None:
    for prior_name in PRIOR_9_SHARDS:
        assert verify_sealed_shard_integrity(SHARDS_DIR / prior_name) is True
    git_diff = subprocess.check_output(
        ["git", "status", "--porcelain"] + [f"solvers/quantumlm_loop/shards/{s}" for s in PRIOR_9_SHARDS],
        cwd=str(REPO_ROOT),
        text=True,
    ).strip()
    assert git_diff == "", f"Prior sealed shards were modified: {git_diff}"

    w18_path = SHARDS_DIR / SHARD_FILENAME
    assert verify_sealed_shard_integrity(w18_path) is True
    rows = [json.loads(ln) for ln in w18_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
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

    specs = build_wave18_four_domain_specs()
    hygiene = audit_wave18_disjointness_and_length(specs)
    assert hygiene["max_similarity_overall"] < 0.85

    forbidden = re.compile(
        r"(z[ée]ro axiomes?|zero axioms?|enti[èe]rement v[ée]rifi[ée]s?|fully verified|"
        r"prouve l['’]avantage quantique|proves quantum advantage|\bgarant[a-z]*\b|\bguarante[a-z]*\b)",
        re.IGNORECASE,
    )
    assert forbidden.search(w18_path.read_text(encoding="utf-8")) is None


def test_wave18_live_python_and_lean4_oracles_and_136_total_triples() -> None:
    w18_path = SHARDS_DIR / SHARD_FILENAME
    rows = [json.loads(ln) for ln in w18_path.read_text(encoding="utf-8").splitlines() if ln.strip()]

    for py_rec in (rows[0], rows[4], rows[5]):
        task_obj = {
            "task_id": py_rec["task_id"],
            "domain": py_rec["domain"],
            "prompt": py_rec["prompt"],
            "test_harness": py_rec["test_harness"],
        }
        assert verify_q1_task_subprocess(task_obj, py_rec["rejected_turn1_code"])["passed"] is False
        assert verify_q1_task_subprocess(task_obj, py_rec["chosen_code"])["passed"] is True
        assert verify_q1_task_subprocess(task_obj, py_rec["view_a_prime_code"])["passed"] is True

    for ln_rec in (rows[6], rows[9], rows[10]):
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
    assert len(shard_names) >= 10
    assert len(triples) >= 136

    smoke = json.loads((HERE / "out_t4_overnight_smoke_receipt.json").read_text(encoding="utf-8"))
    assert smoke["verified_inputs"]["total_2turn_records"] >= 136
    assert len(smoke["verified_inputs"]["verified_shards"]) >= 10
