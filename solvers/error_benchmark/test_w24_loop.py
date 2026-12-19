"""QC-W24 tests: second-path checks on the 5-loop benchmark report (does not promote any tier)."""
import itertools
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bench_w24_loop as W  # noqa: E402


def _report():
    return json.loads((HERE / "out_w24_loop_report.json").read_text(encoding="utf-8"))


def test_w24_report_all_passed_and_sealed():
    import hashlib
    p = HERE / "out_w24_loop_report.json"
    s = (HERE / "out_w24_loop_report.sha256").read_text(encoding="utf-8").strip()
    assert hashlib.sha256(p.read_bytes()).hexdigest() == s
    r = _report()
    assert r["all_passed"] is True
    for k in (
        "loop1_biased_shor_allocation",
        "loop2_minimax_cat_sizing",
        "loop3_burst_interleaving",
        "loop4_h8_dyadic_shift_opt",
        "loop5_caspar_klug_a2_exact",
    ):
        assert r[k]["passed"] is True, k


def test_loop1_parity_matches_exhaustive_enumeration_small():
    # Second path for exact_shor_ler on (dx=3, dz=3): sum over all 2^9 X patterns and 2^9 Z patterns
    px, pz = 0.08, 0.2
    p_x_enum = 0.0
    for xs in itertools.product((0, 1), repeat=9):
        row_par = sum(sum(xs[3 * r : 3 * r + 3]) % 2 for r in range(3))
        if row_par >= 2:
            p_x_enum += math.prod(px if b else 1.0 - px for b in xs)
    p_z_enum = 0.0
    for zs in itertools.product((0, 1), repeat=9):
        if any(sum(zs[3 * r : 3 * r + 3]) >= 2 for r in range(3)):
            p_z_enum += math.prod(pz if b else 1.0 - pz for b in zs)
    plx, plz, plt = W.exact_shor_ler(3, 3, px, pz)
    assert math.isclose(plx, p_x_enum, rel_tol=1e-12)
    assert math.isclose(plz, p_z_enum, rel_tol=1e-12)
    assert math.isclose(plt, p_x_enum + p_z_enum - p_x_enum * p_z_enum, rel_tol=1e-12)


def test_loop4_h8_min_distance_4_exhaustive():
    cws = W.build_h8_codewords()
    assert len(cws) == 16
    min_d = min(
        sum(a != b for a, b in zip(c1, c2))
        for i, c1 in enumerate(cws)
        for j, c2 in enumerate(cws)
        if i < j
    )
    assert min_d == 4


def test_loop5_caspar_klug_first_values():
    r = _report()["loop5_caspar_klug_a2_exact"]
    assert r["three_way_equivalence"] is True
    assert r["NC5_all_rejected"] is True
    assert r["first_15_T"][:8] == [1, 3, 4, 7, 9, 12, 13, 16]
    assert r["a2_shell_counts_first_10"]["1"] == 6
    assert r["a2_shell_counts_first_10"]["3"] == 6
    assert r["a2_shell_counts_first_10"]["4"] == 6
    assert r["a2_shell_counts_first_10"]["7"] == 12
