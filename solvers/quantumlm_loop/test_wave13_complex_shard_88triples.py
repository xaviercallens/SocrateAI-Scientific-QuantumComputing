"""Suite #21 — Wave 13 Closed-Loop 6th Sealed Shard (`88` Triples across `6` Shards) Verification.

Verifies:
  1. SHA-256 integrity of `shards/wave13_complex_kaggle_and_ab_e2e_2turn_cpu.jsonl` (`12` tasks =
     `8` Python + `4` constructive Mathlib-free Lean 4 with `0 Classical.choice`).
  2. Strict length deconfounding (`|AUROC(len) - 0.50| <= 0.08`) and `< 0.85` `difflib` disjointness
     against historical held-out tasks, `amendment_q1_tasks.json`, `ood_w5_tasks.json`, and all 5 prior shards.
  3. Live subprocess verification on Wave 13 Python + Lean 4 constructive tasks (both Turn-1 rejection
     and Turn-2 + `View A'` acceptance).
  4. `load_verified_shard_triples()` loads all `6` sealed shards (`88` verified triples) with updated
     T4 smoke receipts (`out_t4_overnight_smoke_receipt.json` and `out_agora_t4_quantum_gpu_receipt.json`).
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from build_amendment_q1_tasks import verify_q1_task_subprocess  # noqa: E402
from build_wave13_complex_e2e_shard import (  # noqa: E402
    SHARD_FILENAME,
    audit_wave13_disjointness_and_length,
    build_wave13_complex_e2e_specs,
)
from harvest_2turn_cpu import SHARDS_DIR, verify_sealed_shard_integrity  # noqa: E402
from honest_auroc import audit_code_length_confounding  # noqa: E402
from lean4_quantum_oracle import verify_lean4_quantum_candidate  # noqa: E402
from train_ker_v0_t4_overnight import load_verified_shard_triples  # noqa: E402


def test_wave13_hybrid_12task_shard_integrity_disjointness_and_length_deconfounding() -> None:
    w13_path = SHARDS_DIR / SHARD_FILENAME
    assert verify_sealed_shard_integrity(w13_path) is True
    rows = [json.loads(ln) for ln in w13_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(rows) == 12

    py_rows = [r for r in rows if r["language"] == "python"]
    lean_rows = [r for r in rows if r["language"] == "lean4"]
    assert len(py_rows) == 8
    assert len(lean_rows) == 4
    assert all(r["classical_choice_free"] is True for r in lean_rows)

    pos_codes = [r["chosen_code"] for r in rows]
    neg_codes = [r["rejected_turn1_code"] for r in rows]
    len_audit = audit_code_length_confounding(pos_codes + neg_codes, [1] * 12 + [0] * 12)
    assert len_audit["length_deconfounded"] is True
    assert 0.42 <= len_audit["auroc_char_length"] <= 0.58
    assert 0.42 <= len_audit["auroc_line_count"] <= 0.58

    specs = build_wave13_complex_e2e_specs()
    hygiene = audit_wave13_disjointness_and_length(specs)
    assert hygiene["max_similarity_overall"] < 0.85

    forbidden = re.compile(
        r"(z[ée]ro axiomes?|zero axioms?|enti[èe]rement v[ée]rifi[ée]s?|fully verified|"
        r"prouve l['’]avantage quantique|proves quantum advantage|\bgarantit\b|\bgaranti\b)",
        re.IGNORECASE,
    )
    assert forbidden.search(w13_path.read_text(encoding="utf-8")) is None


def test_wave13_live_python_and_constructive_lean4_oracle_replay_and_88_triples() -> None:
    w13_path = SHARDS_DIR / SHARD_FILENAME
    rows = [json.loads(ln) for ln in w13_path.read_text(encoding="utf-8").splitlines() if ln.strip()]

    # Replay 2 Python tasks (Kickmix Gidney HMR + ETH25 Smolin spectraplex) and 2 constructive Lean 4 tasks
    for py_rec in (rows[0], rows[7]):
        task_obj = {
            "task_id": py_rec["task_id"],
            "domain": py_rec["domain"],
            "prompt": py_rec["prompt"],
            "test_harness": py_rec["test_harness"],
        }
        assert verify_q1_task_subprocess(task_obj, py_rec["rejected_turn1_code"])["passed"] is False
        assert verify_q1_task_subprocess(task_obj, py_rec["chosen_code"])["passed"] is True
        assert verify_q1_task_subprocess(task_obj, py_rec["view_a_prime_code"])["passed"] is True

    for ln_rec in (rows[8], rows[10]):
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
    assert len(shard_names) >= 6
    assert len(triples) >= 88

    smoke = json.loads((HERE / "out_t4_overnight_smoke_receipt.json").read_text(encoding="utf-8"))
    assert smoke["verified_inputs"]["total_2turn_records"] >= 88
    assert len(smoke["verified_inputs"]["verified_shards"]) >= 6
