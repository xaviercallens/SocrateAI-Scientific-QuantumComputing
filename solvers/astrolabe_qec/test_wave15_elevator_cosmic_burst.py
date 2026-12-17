"""Suite #23 — Wave 15 Concatenated Elevator-CA-LDPC-Cat & 2x2 Cosmic-Ray Wafer Burst Verification."""

from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from elevator_concat_and_cosmic_burst_e2e import (  # noqa: E402
    OUT_JSON,
    build_concatenated_elevator_ca_css,
    exact_lane_flip_prob_under_iid_bitflip,
    run_wave15_elevator_cosmic_burst_benchmark,
)


def test_elevator_ca_css_orthogonality_and_exact_dimension() -> None:
    c1 = build_concatenated_elevator_ca_css("code1_20_10_5", d_x_outer=3)
    assert (c1["n_total"], c1["k_css_verified"], c1["d_x_outer"], c1["d_z_inner"]) == (60, 10, 3, 5)
    assert c1["anticommuting_pairs"] == 0
    assert c1["css_stabilizer_pairs_checked"] == 30 * 20

    c3 = build_concatenated_elevator_ca_css("code3_78_26_12", d_x_outer=3)
    assert (c3["n_total"], c3["k_css_verified"], c3["d_x_outer"], c3["d_z_inner"]) == (234, 26, 3, 12)
    assert c3["anticommuting_pairs"] == 0
    assert c3["css_stabilizer_pairs_checked"] == 156 * 52


def test_dual_path_exact_rational_vs_float_and_sealed_receipt() -> None:
    if not OUT_JSON.is_file():
        run_wave15_elevator_cosmic_burst_benchmark()
    data = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    assert data["all_w15_elevator_burst_gates_passed"] is True

    # Independent exact Fraction cross-check of odd-parity logical-Z flip probability and Rep_3 majority
    c3 = build_concatenated_elevator_ca_css("code3_78_26_12", d_x_outer=3)
    assert c3["lane_z_weights"] == [15] * 26
    p = Fraction(5, 10_000)
    exact_lane_qs = [Fraction(1, 2) * (1 - (1 - 2 * p) ** w) for w in c3["lane_z_weights"]]
    exact_elev = [3 * (q**2) * (1 - q) + q**3 for q in exact_lane_qs]
    mean_q_exact = float(sum(exact_lane_qs) / len(exact_lane_qs))
    mean_elev_exact = float(sum(exact_elev) / len(exact_elev))

    row_c1_5e4 = next(
        r
        for r in data["code_reports"]["code1_20_10_5"]["finite_tx_saturation_sweep"]
        if r["p_x_phys_sat"] == 5e-4
    )
    assert row_c1_5e4["analytical_lane_suppression_factor_x"] > 130.0

    row_1e4 = next(
        r
        for r in data["code_reports"]["code3_78_26_12"]["finite_tx_saturation_sweep"]
        if r["p_x_phys_sat"] == 1e-4
    )
    assert row_1e4["analytical_lane_suppression_factor_x"] > 220.0
    assert row_1e4["mc_block_ler_elevator_dx3"] < row_1e4["mc_block_ler_unconcat_dx1"] / 100.0

    row_5e4 = next(
        r
        for r in data["code_reports"]["code3_78_26_12"]["finite_tx_saturation_sweep"]
        if r["p_x_phys_sat"] == 5e-4
    )
    assert abs(row_5e4["analytical_mean_lane_ler_unconcat_dx1"] - mean_q_exact) < 1e-11
    assert abs(row_5e4["analytical_mean_lane_ler_elevator_dx3"] - mean_elev_exact) < 1e-13
    assert row_5e4["analytical_lane_suppression_factor_x"] > 44.0
    assert row_5e4["mc_block_ler_elevator_dx3"] < row_5e4["mc_block_ler_unconcat_dx1"] / 20.0


def test_exhaustive_2x2_cosmic_ray_wafer_bursts_and_negative_controls() -> None:
    data = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    for key in ("code1_20_10_5", "code3_78_26_12"):
        audit = data["code_reports"][key]["cosmic_ray_2x2_wafer_burst_audit"]
        assert audit["color4_bijection_100pct_verified"] is True
        assert audit["strided_guarded_layout"]["max_outer_tiles_hit_per_burst"] == 1
        assert audit["strided_guarded_layout"]["logical_bitflip_failures"] == 0
        assert audit["nc_w15_01a_naive_adjacent_mux_layout"]["logical_failure_rate"] >= 0.50
        assert audit["nc_w15_01b_pauli_frame_feedforward"]["errors_with_feedforward"] == 0
        assert audit["nc_w15_01b_pauli_frame_feedforward"]["errors_without_feedforward_nc_01b"] == 512

    lat = data["code_reports"]["code3_78_26_12"]["sub_microsecond_two_tier_latency"]
    assert abs(lat["concatenated_total_us_at_pz_15e4"] - 0.2014) < 1e-6
    assert lat["keeps_pace_1us_clock_p15"] is True
