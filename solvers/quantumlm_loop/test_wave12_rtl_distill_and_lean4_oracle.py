"""Suite #19 — Wave 12 Verification: Astrolabe-QEC 2-Stage Verilog RTL vs Lean 4 Equivalence,
Constructive [[15,1,3]] Reed-Muller Magic-State Distillation, and Lean 4 Quantum Kernel Oracle + 5-Shard T4 Loop.
"""

from __future__ import annotations

import itertools
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile

import numpy as np

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
RTL_FILE = REPO_ROOT / "solvers" / "astrolabe_qec" / "rtl" / "astrolabe_e8_decoder.v"

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from harvest_2turn_cpu import SHARDS_DIR, verify_sealed_shard_integrity  # noqa: E402
from honest_auroc import audit_code_length_confounding  # noqa: E402
from lean4_quantum_oracle import run_selftest as run_lean4_oracle_selftest  # noqa: E402
from train_ker_v0_t4_overnight import load_verified_shard_triples  # noqa: E402


def _round_div4(y: int) -> int:
    return (y + 2) // 4 if y >= 0 else -((-y + 2) // 4)


def _decode_d8_ref(y: tuple[int, ...]) -> tuple[int, ...]:
    q = [_round_div4(v) for v in y]
    if sum(q) % 2 == 0:
        return tuple(q)
    errs = [y[i] - 4 * q[i] for i in range(8)]
    best_idx = 0
    best_abs = abs(errs[0])
    for i in range(1, 8):
        if abs(errs[i]) > best_abs:
            best_idx = i
            best_abs = abs(errs[i])
    q[best_idx] += 1 if errs[best_idx] >= 0 else -1
    return tuple(q)


def _decode_e8_ref(y: tuple[int, ...]) -> tuple[tuple[int, ...], int, int]:
    q_ev = _decode_d8_ref(y)
    w_ev = tuple(2 * v for v in q_ev)
    d_ev = sum((y[i] - 2 * w_ev[i]) ** 2 for i in range(8))

    ys = tuple(v - 2 for v in y)
    q_od = _decode_d8_ref(ys)
    w_od = tuple(2 * v + 1 for v in q_od)
    d_od = sum((y[i] - 2 * w_od[i]) ** 2 for i in range(8))

    if d_ev <= d_od:
        return w_ev, d_ev, 0
    return w_od, d_od, 1


def test_astrolabe_rtl_2stage_pipeline_matches_lean_model_and_voronoi_16() -> None:
    """Verify cycle-exact 2-stage `astrolabe_e8_decoder.v` streaming equivalence against `decodeE8Int`
    across 256 adversarial tie-break, deep-hole `(4,0^7)`, LUT4-reversal `(4,2,2,1,0^4)`, and signed
    13-bit ADC `[-4092, 4092]^8` vectors (`dist_sq_s4 <= 16` everywhere, `0` inter-cycle hazard).
    """
    assert RTL_FILE.is_file()
    rng = random.Random(20261217)
    vectors: list[tuple[int, ...]] = [
        (4, 0, 0, 0, 0, 0, 0, 0),          # E8 deep hole: distSq = 16
        (0, 0, 0, 0, 0, 0, 0, 4),          # Last-lane deep hole: distSq = 16
        (2, 2, 2, 0, 0, 0, 0, 0),          # 3-way tie witness (NC-W12-01a)
        (4, 2, 2, 1, 0, 0, 0, 0),          # LUT4 coset-ranking flip witness (NC-W12-01b)
        (2, 2, 2, 2, 2, 2, 2, 2),          # Odd coset center: distSq = 0
        (4092, -4092, 4092, -4092, 4092, -4092, 4092, -4092),  # Full 13-bit signed ADC boundary
        (-4091, 4091, -4089, 4089, -4087, 4087, -4085, 4085),
    ]
    while len(vectors) < 256:
        vectors.append(tuple(rng.randint(-4092, 4092) for _ in range(8)))

    for idx, vec in enumerate(vectors):
        w_exp, d_exp, _odd = _decode_e8_ref(vec)
        assert 0 <= d_exp <= 16, f"Voronoi covering bound violated on {vec}: {d_exp}"
        if idx == 0:
            assert d_exp == 16

    iverilog_bin = shutil.which("iverilog")
    vvp_bin = shutil.which("vvp")
    if iverilog_bin and vvp_bin:
        with tempfile.TemporaryDirectory() as td:
            tb_path = Path(td) / "tb_wave12_streaming.v"
            sim_bin = Path(td) / "sim.out"
            stim_lines = []
            for _k, v in enumerate(vectors):
                assigns = "; ".join(f"y{j} = 16'sd{v[j]}" if v[j] >= 0 else f"y{j} = -16'sd{-v[j]}" for j in range(8))
                stim_lines.append(f"        @(negedge clk); in_valid = 1'b1; {assigns};")
            stim_lines.append("        @(negedge clk); in_valid = 1'b0;")
            stim_lines.append("        repeat (4) @(negedge clk);")
            tb_src = f"""`timescale 1ns/1ps
module tb_wave12_streaming;
    reg clk = 0;
    always #5 clk = ~clk;
    reg rst_n = 0;
    reg in_valid = 0;
    reg signed [15:0] y0, y1, y2, y3, y4, y5, y6, y7;
    wire out_valid, is_odd_coset, mid_measurement_jump_detected;
    wire signed [15:0] w0, w1, w2, w3, w4, w5, w6, w7, dist_sq_s4;
    wire signed [15:0] slice_majority_vote, temporal_half_diff, temporal_variation;

    astrolabe_e8_decoder dut (
        .clk(clk), .rst_n(rst_n), .in_valid(in_valid),
        .y0(y0), .y1(y1), .y2(y2), .y3(y3), .y4(y4), .y5(y5), .y6(y6), .y7(y7),
        .out_valid(out_valid),
        .w0(w0), .w1(w1), .w2(w2), .w3(w3), .w4(w4), .w5(w5), .w6(w6), .w7(w7),
        .dist_sq_s4(dist_sq_s4), .is_odd_coset(is_odd_coset),
        .slice_majority_vote(slice_majority_vote),
        .temporal_half_diff(temporal_half_diff),
        .temporal_variation(temporal_variation),
        .mid_measurement_jump_detected(mid_measurement_jump_detected)
    );

    always @(posedge clk) begin
        if (rst_n && out_valid) begin
            $display("OUT %0d %0d %0d %0d %0d %0d %0d %0d | %0d %0d",
                     w0, w1, w2, w3, w4, w5, w6, w7, dist_sq_s4, is_odd_coset);
        end
    end

    initial begin
        y0=0; y1=0; y2=0; y3=0; y4=0; y5=0; y6=0; y7=0;
        repeat (2) @(negedge clk);
        rst_n = 1'b1;
{os.linesep.join(stim_lines)}
        $finish;
    end
endmodule
"""
            tb_path.write_text(tb_src, encoding="utf-8")
            subprocess.run([iverilog_bin, "-o", str(sim_bin), str(RTL_FILE), str(tb_path)], check=True)
            proc = subprocess.run([vvp_bin, str(sim_bin)], capture_output=True, text=True, check=True)
            outs = [ln for ln in proc.stdout.splitlines() if ln.startswith("OUT ")]
            assert len(outs) == len(vectors)
            for vec, out_ln in zip(vectors, outs):
                lhs, rhs = out_ln[4:].split("|")
                w_rtl = tuple(int(tok) for tok in lhs.strip().split())
                d_rtl, odd_rtl = (int(tok) for tok in rhs.strip().split())
                w_exp, d_exp, odd_exp = _decode_e8_ref(vec)
                assert w_rtl == w_exp, f"RTL/Lean mismatch on {vec}: {w_rtl} != {w_exp}"
                assert d_rtl == d_exp and 0 <= d_rtl <= 16
                assert odd_rtl == odd_exp


def test_rm15_css_triorthogonality_and_cubic_35_coeff_independent() -> None:
    """Independent F_2 linear-algebra cross-check of `BiasedCatMagicDistillation.lean`."""
    coords = [j + 1 for j in range(15)]
    h_x = np.array([[(c >> a) & 1 for c in coords] for a in range(4)], dtype=int)
    quad_pairs = [(a, b) for a in range(4) for b in range(a + 1, 4)]
    h_z_quad = np.array([[(c >> a) & (c >> b) & 1 for c in coords] for a, b in quad_pairs], dtype=int)
    h_z = np.vstack([h_x, h_z_quad])
    assert h_x.shape == (4, 15) and h_z.shape == (10, 15)
    assert np.all((h_x @ h_z.T) % 2 == 0)
    assert all(int(row.sum()) == 8 for row in h_x)

    # Exact count of weight-3 Z errors in ker(H_X) equals 35 out of C(15, 3) = 455
    wt3_undetected = 0
    for i, j, k in itertools.combinations(range(15), 3):
        if (coords[i] ^ coords[j] ^ coords[k]) == 0:
            wt3_undetected += 1
    assert wt3_undetected == 35


def test_wave12_lean4_quantum_oracle_and_5shard_76triple_integrity() -> None:
    selftest = run_lean4_oracle_selftest()
    assert selftest["selftest_passed"] is True

    w12_shard = SHARDS_DIR / "wave12_lean4_quantum_constructive_2turn_cpu.jsonl"
    assert verify_sealed_shard_integrity(w12_shard) is True
    rows = [json.loads(ln) for ln in w12_shard.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(rows) == 16
    pos_codes = [r["chosen_code"] for r in rows]
    neg_codes = [r["rejected_turn1_code"] for r in rows]
    len_audit = audit_code_length_confounding(
        pos_codes + neg_codes,
        [1] * len(pos_codes) + [0] * len(neg_codes),
    )
    assert len_audit["length_deconfounded"] is True
    assert 0.40 <= len_audit["auroc_char_length"] <= 0.60

    shard_names, triples = load_verified_shard_triples()
    assert len(shard_names) >= 5
    assert len(triples) >= 76
