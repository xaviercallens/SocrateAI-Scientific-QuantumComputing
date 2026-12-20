"""Unit and negative-control tests for solvers/quantumlm_loop/ core modules."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "solvers" / "quantumlm_loop"))
import build_w21_hardneg_shard as B21  # noqa: E402
import build_w22_hardneg_v2_shard as B22  # noqa: E402
import check_equivalent_mutants_w21 as CEM  # noqa: E402
import independent_leakage_w21 as IL  # noqa: E402
import leakage_hygiene as LH  # noqa: E402


def _make_clean_catalog() -> list[dict[str, str]]:
    """Build a small syntactically distinct task catalog hitting train, validation, and test_ext."""
    buckets: dict[str, list[dict[str, str]]] = {"train": [], "validation": [], "test_ext": []}
    idx = 0
    while any(len(v) < 2 for v in buckets.values()):
        tid = f"w25_unit_task_{idx}"
        sp = LH.deterministic_split_from_task_id(tid)
        if len(buckets[sp]) < 2:
            buckets[sp].append({
                "task_id": tid,
                "split": sp,
                "prompt": f"Distinct prompt number {idx} with alpha_{idx * 17} and beta_{idx * 31}.",
                "reference_code": f"def fn_{idx}(v_{idx}):\n    return (v_{idx} * {idx + 3} + {idx * 11}) % {idx + 97}\n",
            })
        idx += 1
    return buckets["train"] + buckets["validation"] + buckets["test_ext"]


def test_leakage_hygiene_helpers_and_full_audit() -> None:
    assert LH.normalize_text("x = 1 # comment\n  y = 2") == "x = 1 y = 2"
    assert LH.normalized_difflib_similarity("# only comment", "   ") == 1.0
    assert LH.normalized_difflib_similarity("abc", "xyz") == 0.0

    # Audit real Amendment Q1 catalog (full happy path with production minimums 32/16/16)
    real_tasks = json.loads((ROOT / "solvers/quantumlm_loop/tasks/amendment_q1_tasks.json").read_text(encoding="utf-8"))
    summary = LH.audit_task_catalog_hygiene(real_tasks)
    assert summary.train_count >= 32
    assert summary.validation_count >= 16
    assert summary.test_ext_count >= 16
    assert summary.max_similarity_vs_historical_test < 0.85
    assert summary.max_similarity_any_pair < 0.85


def test_leakage_hygiene_rejects_every_violation_mode() -> None:
    base = _make_clean_catalog()

    # 1. Duplicate task_id
    with pytest.raises(LH.LeakageViolation, match="Duplicate"):
        LH.audit_task_catalog_hygiene([*base, base[0]], min_train=2, min_val=2, min_test_ext=2)

    # 2. Banned pattern
    banned_tid = "parametric_quantum:rx_decomp_99"
    banned = {**base[0], "task_id": banned_tid, "split": LH.deterministic_split_from_task_id(banned_tid)}
    with pytest.raises(LH.LeakageViolation, match="Banned"):
        LH.audit_task_catalog_hygiene([*base, banned], min_train=2, min_val=2, min_test_ext=2)

    # 3. Wrong split
    wrong_split = {**base[0], "split": "train" if base[0]["split"] != "train" else "validation"}
    with pytest.raises(LH.LeakageViolation, match="sha256 % 4"):
        LH.audit_task_catalog_hygiene([wrong_split, *base[1:]], min_train=2, min_val=2, min_test_ext=2)

    # 4. Split counts below minimum
    with pytest.raises(LH.LeakageViolation, match="below preregistered minimums"):
        LH.audit_task_catalog_hygiene(base, min_train=10, min_val=10, min_test_ext=10)

    # 5. NC-4: Historical HiveMind held-out leakage
    hist = LH.HISTORICAL_HIVEMIND_HELD_OUT_TEST_TASKS[0]
    leaked = {**base[0], "reference_code": hist["reference_code"]}
    with pytest.raises(LH.LeakageViolation, match="Historical test leakage"):
        LH.audit_task_catalog_hygiene([leaked, *base[1:]], min_train=2, min_val=2, min_test_ext=2)

    # 6. Near-duplicate tasks across splits
    dup = {**base[1], "reference_code": base[0]["reference_code"]}
    with pytest.raises(LH.LeakageViolation, match="Near-duplicate"):
        LH.audit_task_catalog_hygiene([base[0], dup, *base[2:]], min_train=2, min_val=2, min_test_ext=2)


def test_independent_leakage_norm_sim_and_main(tmp_path: Path) -> None:
    # AST normalization strips docstrings (module + function + docstring-only body -> Pass) & renames identifiers
    a = '"""mod doc"""\ndef foo(x: int) -> int:\n    """fn doc"""\n    return x + 1\n'
    b = "def bar(y):\n    return y + 1\n"
    assert IL.norm(a) == IL.norm(b)
    assert "Pass" in IL.norm('def empty():\n    """only doc"""\n')

    # Lean / syntax-error fallback strips comments
    lean_norm = IL.norm("/- block -/ theorem t : True := trivial -- line\n")
    assert "block" not in lean_norm and "line" not in lean_norm and "theorem t" in lean_norm

    # sim() with ratio=True (>=0.5 and <0.5) and ratio=False
    pa, pb = IL.prep(a), IL.prep(b)
    pc = IL.prep("def z(q):\n    return [i * i for i in range(q) if i % 3 == 0]\n")
    assert IL.sim(pa, pb, ratio=True) == 1.0
    assert IL.sim(pa, pb, ratio=False) == 1.0
    assert IL.sim(pa, pc, ratio=True) < 0.5

    # texts() extracts all non-empty code fields
    ts = IL.texts({"chosen_code": a, "rejected_turn1_code": "   ", "view_a_prime_code": b})
    assert len(ts) == 2

    # main() passing on a clean candidate shard in tmp_path
    clean_shard = tmp_path / "clean.jsonl"
    clean_shard.write_text(
        json.dumps({"task_id": "t1", "chosen_code": "def f1(a):\n    return a * 13 + 7\n", "rejected_turn1_code": "def f1(a):\n    return a * 13 + 6\n"}) + "\n"
        + json.dumps({"task_id": "t2", "chosen_code": "def f2(b):\n    return [x ^ 1 for x in b]\n", "rejected_turn1_code": "def f2(b):\n    return [x for x in b]\n"}) + "\n",
        encoding="utf-8",
    )
    assert IL.main(shard_paths=[clean_shard]) == 0

    # NC-4: injected copy of a real held-out task must fail (exit 1)
    q1 = json.loads((ROOT / "solvers/quantumlm_loop/tasks/amendment_q1_tasks.json").read_text(encoding="utf-8"))
    val_task = next(t for t in q1 if t["split"] == "validation")
    leaked_shard = tmp_path / "leaked.jsonl"
    leaked_shard.write_text(
        json.dumps({"task_id": "leak1", "chosen_code": val_task["reference_code"], "rejected_turn1_code": "def z():\n    return 0\n"}) + "\n",
        encoding="utf-8",
    )
    assert IL.main(shard_paths=[leaked_shard]) == 1


def test_shard_builders_and_equivalent_mutant_checker(tmp_path: Path) -> None:
    # Full task list counts
    assert len(B21.all_tasks()) == 32
    assert len(B22.V1_tasks()) == 32

    # Representative 4-family mini-build for W21 and W22 in tmp_path (fast + exercises full write/seal path)
    mini_v1 = [B21.fam_carry(1), B21.fam_hamming(1), B21.fam_window(3), B21.fam_frame(4)]
    out_v1 = tmp_path / "v1.jsonl"
    assert B21.main(out_path=out_v1, tasks=mini_v1) == 0
    assert Path(str(out_v1) + ".sha256.json").exists()

    mini_v2 = [B21.fam_carry(2), B21.fam_hamming_offbyone(), B22.fam_window_v2(4), B21.fam_frame(5)]
    out_v2 = tmp_path / "v2.jsonl"
    assert B22.main(out_path=out_v2, tasks=mini_v2) == 0
    assert Path(str(out_v2) + ".sha256.json").exists()

    # Oracle failure branch on both builders (rejected identical to chosen -> passes harness -> exit 1)
    bad_task = ("bad_id", "carry_chain", "p", "def f(): return 1", "def f(): return 1", "assert f() == 1")
    assert B21.main(out_path=tmp_path / "fail1.jsonl", tasks=[bad_task]) == 1
    assert B22.main(out_path=tmp_path / "fail2.jsonl", tasks=[bad_task]) == 1

    # check_equivalent_mutants_w21: passes on mini_v2 (4 families), fails on injected equivalent mutant (NC-4)
    assert CEM.main(shard_path=out_v2, n_trials=60) == 0

    eq_shard = tmp_path / "eq_mutant.jsonl"
    row = json.loads(out_v2.read_text(encoding="utf-8").splitlines()[0])
    row["rejected_turn1_code"] = row["chosen_code"]
    eq_shard.write_text(json.dumps(row) + "\n\n", encoding="utf-8")
    assert CEM.main(shard_path=eq_shard, n_trials=30) == 1
