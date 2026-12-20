"""End-to-end cross-module integration tests for SocrateAI-Scientific-QuantumComputing (CPU, pure stdlib + Cargo)."""

from __future__ import annotations

import hashlib
import json
import math
import random
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for sub in (
    "scripts",
    "solvers/cat_noise_models",
    "solvers/error_benchmark",
    "solvers/astrolabe_qec/tools",
    "solvers/quantumlm_loop",
):
    p = str(ROOT / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

import audit_and_coverage_workflow as AWF  # noqa: E402
import bench_error_sims as BES  # noqa: E402
import bench_w24_loop as W24  # noqa: E402
import build_w22_hardneg_v2_shard as B22  # noqa: E402
import cat_noise_models as CNM  # noqa: E402
import check_equivalent_mutants_w21 as CEM  # noqa: E402
import independent_leakage_w21 as IL  # noqa: E402
import lint_forbidden_wording as LFW  # noqa: E402
import repro_ab_claims as RAC  # noqa: E402
import sorry_grep as SG  # noqa: E402
import statement_lock as SL  # noqa: E402


def test_integration_rust_cat_minimax_to_python_minimax_sizing() -> None:
    """Cross-language Rust -> Python noise-model parity followed by W24 minimax sizing optimization."""
    proc = subprocess.run(
        ["/opt/cargo/bin/cargo", "run", "--release", "--quiet", "--example", "dump_grid"],
        cwd=ROOT / "solvers" / "cat_minimax",
        text=True,
        capture_output=True,
        check=True,
    )
    rows = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    assert len(rows) == 120
    for r in rows:
        py_val = CNM.rep_cat_ler_2302_06639(r["d"], r["alpha_sq"], r["k1_k2"], r["px_sat"])
        if r["ler"] is None:
            assert py_val is None
        else:
            assert py_val is not None and math.isclose(py_val, r["ler"], rel_tol=1e-12)

    # Feed verified reference model into minimax sizing loop
    opt = W24.optimize_minimax_for_target(1e-6, k_box=(1e-5, 1e-4), px_sat_box=(0.0, 0.0))
    assert opt["passed"] is True
    assert opt["NC2_nominal_fails_worst_case"] is True
    assert opt["minimax_d"] == 9


def test_integration_shard_build_seal_mutant_and_leakage_pipeline(tmp_path: Path) -> None:
    """End-to-end pipeline: build W22 shard -> verify SHA-256 -> mutant check -> independent leakage audit."""
    import build_w21_hardneg_shard as B21

    tasks = [B21.fam_carry(3), B21.fam_hamming(4), B22.fam_window_v2(5), B21.fam_frame(6)]
    shard_out = tmp_path / "integration_w22.jsonl"
    assert B22.main(out_path=shard_out, tasks=tasks) == 0

    seal = json.loads(Path(str(shard_out) + ".sha256.json").read_text(encoding="utf-8"))
    assert hashlib.sha256(shard_out.read_bytes()).hexdigest() == seal["sha256"]
    assert seal["n_tasks"] == 4

    mut = CEM.evaluate_shard(shard_path=shard_out, n_trials=200, seed=20261220)
    assert mut["zero_diff_tasks"] == []
    assert mut["per_task"]["w22_window_fold_v2_k5"] < 200  # rare boundary bug, not 100%

    ok, rep = IL.run_leakage_audit(shard_paths=[shard_out])
    assert ok is True
    assert rep["shards"][shard_out.name]["max_vs_heldout"] < 0.85


def test_integration_lean_formal_gates_on_live_catcircuits_and_counterfactual(tmp_path: Path) -> None:
    """Run sorry_grep and statement_lock on all 19 live Lean files + counterfactual mutated copy."""
    assert SG.scan([str(ROOT / "lean")]) == []
    lean_files = sorted(str(p) for p in (ROOT / "lean" / "CatCircuits").glob("*.lean"))
    assert len(lean_files) == 19
    assert SL.main(["--check", *lean_files], root=ROOT / "lean", lock_path=ROOT / "lean/docs/statement_lock.json") == 0

    # Counterfactual: copy one Lean file into tmp_path, lock it, then inject sorry + weaken statement
    sample = ROOT / "lean" / "CatCircuits" / "A2TriangleBracket.lean"
    tmp_lean = tmp_path / "A2Copy.lean"
    tmp_lock = tmp_path / "lock.json"
    orig_src = sample.read_text(encoding="utf-8")
    tmp_lean.write_text(orig_src, encoding="utf-8")
    assert SL.main(["--update", str(tmp_lean)], root=tmp_path, lock_path=tmp_lock) == 0
    assert SG.scan([str(tmp_path)]) == []

    # Mutate: append a sorry theorem and alter an existing theorem signature
    mutated = orig_src.replace("theorem ", "theorem mutated_", 1) + "\ntheorem bad_ct : False := by sorry\n"
    tmp_lean.write_text(mutated, encoding="utf-8")
    assert len(SG.scan([str(tmp_path)])) >= 1
    assert SL.main(["--check", str(tmp_lean)], root=tmp_path, lock_path=tmp_lock) == 1


def test_integration_receipts_papers_hygiene_and_repo_inventory() -> None:
    """Verify live receipts align with EN/FR papers, forbidden-wording lint is clean, and inventory matches."""
    assert RAC.main(root=ROOT) == 0
    assert LFW.main(root=ROOT) == 0
    inv = AWF.classify_python_repo(ROOT)
    assert inv["tier1_active_core_modules"] == len(AWF.ACTIVE_CORE_MODULES) == 14
    assert inv["tier2_optional_dep_gated_files"] >= 50


def test_integration_scaler_stratified_qec_cross_check() -> None:
    """Cross-verify exact tail, ScaLER stratified exact, stratified MC, and standard MC."""
    rng = random.Random(20261220)
    for d, p in ((3, 0.05), (5, 0.08), (7, 0.05)):
        ex = BES.exact_tail(d, p)
        st_ex, _ = BES.stratified_rep_ler(d, p)
        st_mc, _ = BES.stratified_mc_ler(d, p, 100, rng)
        raw_mc = BES.mc_ler(d, p, 20000, rng)
        assert math.isclose(ex, st_ex, rel_tol=1e-12)
        assert math.isclose(ex, st_mc, rel_tol=1e-12)
        assert abs(BES.zscore(raw_mc, ex, 20000)) < 4.0
