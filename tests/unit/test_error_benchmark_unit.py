"""Unit, ScaLER stratified-QEC, and optimization-loop tests for solvers/error_benchmark/."""

from __future__ import annotations

import hashlib
import json
import math
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "solvers" / "error_benchmark"))
import bench_error_sims as B  # noqa: E402
import bench_w24_loop as W  # noqa: E402
import bench_w24_opt_iter2 as I2  # noqa: E402


def test_exact_tail_and_validation() -> None:
    assert B.exact_tail(3, 0.0) == 0.0
    assert B.exact_tail(3, 1.0) == 1.0
    assert math.isclose(B.exact_tail(1, 0.17), 0.17, rel_tol=1e-12)
    for args in ((0, 0.1), (3, -0.01), (3, 1.01), (3, float("nan"))):
        with pytest.raises(ValueError):
            B.exact_tail(*args)


def test_mc_zscore_slope_validation() -> None:
    rng = random.Random(7)
    with pytest.raises(ValueError):
        B.mc_ler(3, 0.1, 0, rng)
    with pytest.raises(ValueError):
        B.mc_ler(3, 0.1, 10, rng, decoder="unknown")
    with pytest.raises(ValueError):
        B.zscore(0.1, 0.1, 0)
    with pytest.raises(ValueError):
        B.slope([1.0], [1.0])
    with pytest.raises(ValueError):
        B.slope([2.0, 2.0], [1.0, 3.0])


def test_h2_scaler_stratified_matches_exact_and_prevents_false_zero() -> None:
    """Ye & Palsberg (2026) arXiv:2602.04921v1 stratified fault-weight decomposition."""
    for d in (3, 5, 7, 9):
        t = (d - 1) // 2
        for p in (1e-4, 1e-3, 0.05, 0.2):
            strat, per_w = B.stratified_rep_ler(d, p, decoder="majority")
            assert math.isclose(strat, B.exact_tail(d, p), rel_tol=1e-12)
            assert all(per_w[w] == 0.0 for w in range(t + 1))
            assert all(per_w[w] == 1.0 for w in range(t + 1, d + 1))
            # Metamorphic identity: first_bit decoder has exact LER = p
            strat_fb, _ = B.stratified_rep_ler(d, p, decoder="first_bit")
            assert math.isclose(strat_fb, p, rel_tol=1e-12)

    # Low-p rare-event pitfall: at d=7, p=1e-3, exact LER ~ 3.5e-11
    rng_raw = random.Random(20261220)
    raw_mc = B.mc_ler(7, 1e-3, 1000, rng_raw, decoder="majority")
    assert raw_mc == 0.0  # Unstratified MC falsely yields 0!

    rng_st = random.Random(20261220)
    st_mc, st_w = B.stratified_mc_ler(7, 1e-3, 80, rng_st, decoder="majority")
    assert st_mc > 0.0
    assert math.isclose(st_mc, B.exact_tail(7, 1e-3), rel_tol=1e-12)
    assert st_w[3] == 0.0 and st_w[4] == 1.0

    # Stratified MC for first_bit decoder
    st_fb, _ = B.stratified_mc_ler(5, 0.1, 200, random.Random(9), decoder="first_bit")
    assert abs(st_fb - 0.1) < 0.03

    # Validation errors on stratified helpers
    with pytest.raises(ValueError):
        B.stratified_rep_ler(0, 0.1)
    with pytest.raises(ValueError):
        B.stratified_rep_ler(3, 0.1, decoder="bad")
    with pytest.raises(ValueError):
        B.stratified_mc_ler(3, 0.1, 0, rng_st)
    with pytest.raises(ValueError):
        B.stratified_mc_ler(3, 0.1, 10, rng_st, decoder="bad")


def test_bench_error_sims_main_writes_sealed_receipt(tmp_path: Path) -> None:
    out_file = tmp_path / "out_err.json"
    rc = B.main(out_path=out_file, shots=25000)
    assert rc == 0
    assert out_file.exists()
    sha = out_file.with_suffix(".sha256").read_text(encoding="utf-8").strip()
    assert hashlib.sha256(out_file.read_bytes()).hexdigest() == sha


def test_bench_w24_loop_helpers_and_main_isolated(tmp_path: Path) -> None:
    # Edge cases: above threshold & infeasible minimax
    assert W.worst_case_ler(5, 8.0, (1.0, 1.0), (0.0, 0.0)) is None
    a_none, w_inf = W.golden_min_alpha(5, (1.0, 1.0), (0.0, 0.0))
    assert a_none is None and math.isinf(w_inf)
    infeas = W.optimize_minimax_for_target(1e-20, k_box=(1.0, 1.0), px_sat_box=(0.0, 0.0))
    assert infeas["minimax_d"] is None and not infeas["passed"]
    assert W._prime_factors(1) == {}
    assert W._prime_factors(36) == {2: 2, 3: 2}

    # Full 5-loop main() with fast shot counts into tmp_path
    out_file = tmp_path / "out_w24.json"
    rc = W.main(out_path=out_file, l1_shots=2500, l3_shots=1500, l4_cal_shots=600, l4_test_shots=1200)
    assert rc == 0
    data = json.loads(out_file.read_text(encoding="utf-8"))
    assert data["all_passed"] is True
    sha = out_file.with_suffix(".sha256").read_text(encoding="utf-8").strip()
    assert hashlib.sha256(out_file.read_bytes()).hexdigest() == sha


def test_bench_w24_opt_iter2_isolated(tmp_path: Path) -> None:
    out_file = tmp_path / "out_iter2.json"
    rc = I2.run_iter2(cal_shots=800, test_shots=1600, out_path=out_file)
    assert rc == 0
    data = json.loads(out_file.read_text(encoding="utf-8"))
    assert data["all_improved_or_matched"] is True
    sha = out_file.with_suffix(".sha256").read_text(encoding="utf-8").strip()
    assert hashlib.sha256(out_file.read_bytes()).hexdigest() == sha
