#!/usr/bin/env python3
"""Additive Wave-16 CPU 2-Turn Hybrid Shard Builder (`QC-W16-CA-ELEVATOR-RTL-DIRTY-SELECTSWAP-V22` / `Q3-15`).

Preserves all 7 prior sealed shards (`q1_cpu_bootstrap_shard.jsonl`, `wave3_*`, `wave4_*`,
`wave10_*`, `wave12_*`, `wave13_*`, `wave15_*`) and held-out catalogs (`amendment_q1_tasks.json`,
`ood_w5_tasks.json`) byte-for-byte untouched (`AGENTS.md` Rule 5), while generating the
8th SHA-256-sealed 2-turn shard (`12` tasks = `6` Python + `6` constructive Mathlib-free
Lean 4.34.1 with `0 Classical.choice`), advancing the `JEPA-QuantumLM` `ker(V_0)` corpus
from `100` to **`112` verified 2-turn triples across `8` shards**:
  `shards/wave16_ca_rtl_and_dirty_selectswap_2turn_cpu.jsonl`
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from build_amendment_q1_tasks import TASKS_DIR, verify_q1_task_subprocess  # noqa: E402
from build_ood_w5_tasks import OOD_W5_CATALOG_PATH  # noqa: E402
from build_wave13_complex_e2e_shard import (  # noqa: E402
    _FORBIDDEN_LEXICAL_RE,
    _max_dual_difflib_similarity,
    _rename_lean4_vars,
)
from harvest_2turn_cpu import (  # noqa: E402
    SHARDS_DIR,
    build_turn2_repair_prompt,
    enforce_cpu_only_environment,
    verify_sealed_shard_integrity,
)
from honest_auroc import audit_code_length_confounding  # noqa: E402
from leakage_hygiene import (  # noqa: E402
    HISTORICAL_HIVEMIND_HELD_OUT_TEST_TASKS,
    LeakageViolation,
    MAX_ALLOWED_SIMILARITY,
)
from lean4_quantum_oracle import (  # noqa: E402
    build_lean4_turn2_repair_prompt,
    verify_lean4_quantum_candidate,
)

SHARD_FILENAME = "wave16_ca_rtl_and_dirty_selectswap_2turn_cpu.jsonl"

PRIOR_7_SHARDS: tuple[str, ...] = (
    "q1_cpu_bootstrap_shard.jsonl",
    "wave3_qc1_qc2_expansion_2turn_cpu.jsonl",
    "wave4_qc4_frustration_2turn_cpu.jsonl",
    "wave10_alice_bob_sdk_examples_2turn_cpu.jsonl",
    "wave12_lean4_quantum_constructive_2turn_cpu.jsonl",
    "wave13_complex_kaggle_and_ab_e2e_2turn_cpu.jsonl",
    "wave15_elevator_burst_and_cat_ft_2turn_cpu.jsonl",
)


def build_wave16_ca_rtl_selectswap_specs() -> list[dict[str, Any]]:
    """Build 12 length-deconfounded Wave-16 specs (`6` Python + `6` constructive Lean 4.34.1)."""
    specs: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    # 1. Python: Dual-mode CA [20, 10, 5] 211-syndrome FPGA fast-path
    # ------------------------------------------------------------------
    py1_pos = """def decode_ca20_dual_mode(syn10: int, col_masks: tuple[int, ...], allow_wt2: bool) -> tuple[int, bool]:
    if syn10 == 0:
        return 0, False
    for q, cm in enumerate(col_masks):
        if syn10 == cm:
            return (1 << q), False
    if allow_wt2:
        n_cols = len(col_masks)
        for p1 in range(n_cols):
            for p2 in range(p1 + 1, n_cols):
                if syn10 == (col_masks[p1] ^ col_masks[p2]):
                    return ((1 << p1) | (1 << p2)), False
    return 0, True
"""
    py1_neg = """def decode_ca20_dual_mode(syn10: int, col_masks: tuple[int, ...], allow_wt2: bool) -> tuple[int, bool]:
    if syn10 == 0:
        return 0, False
    for q, cm in enumerate(col_masks):
        if syn10 == cm:
            return (1 << q), False
    if not allow_wt2:
        n_cols = len(col_masks)
        for p1 in range(n_cols):
            for p2 in range(p1 + 1, n_cols):
                if syn10 == (col_masks[p1] ^ col_masks[p2]):
                    return ((1 << p1) | (1 << p2)), False
    return 0, True
"""
    py1_view = _rename_lean4_vars(py1_pos, [("syn10", "s_mask"), ("n_cols", "num_q")])
    specs.append({
        "task_id": "w16_py_01_ca20_dual_mode_syndrome_fastpath",
        "domain": "fpga_rtl_ca_fastpath",
        "language": "python",
        "prompt": (
            "Implement `decode_ca20_dual_mode(syn10, col_masks, allow_wt2)` returning `(corr_mask, escalate)` "
            "for the 0-DSP CA-[20,10,5] hardware fast-path: commit weight-0/1 syndromes always, commit "
            "2-column XOR syndromes only when `allow_wt2` is True, and return `(0, True)` otherwise."
        ),
        "test_harness": """cols = (0x003, 0x006, 0x00c, 0x018, 0x011, 0x222, 0x064, 0x0c8, 0x190, 0x301,
        0x041, 0x082, 0x104, 0x208, 0x030, 0x020, 0x040, 0x080, 0x100, 0x200)
assert decode_ca20_dual_mode(0, cols, False) == (0, False)
assert decode_ca20_dual_mode(0x041, cols, False) == (1 << 10, False)
assert decode_ca20_dual_mode(0x003 ^ 0x200, cols, False) == (0, True)
assert decode_ca20_dual_mode(0x003 ^ 0x200, cols, True) == ((1 << 0) | (1 << 19), False)
assert decode_ca20_dual_mode(0x003 ^ 0x00c ^ 0x200, cols, False) == (0, True)
""",
        "rejected_turn1_code": py1_neg,
        "chosen_code": py1_pos,
        "view_a_prime_code": py1_view,
    })

    # ------------------------------------------------------------------
    # 2. Python: Beryllium interior dead-resonator 9-bit super-stabilizer
    # ------------------------------------------------------------------
    py2_pos = """def beryllium_merge_ca20_syndrome(raw_syn10: int, dead_col: int) -> int:
    r0 = dead_col % 5
    r1 = 5 + ((r0 + 1) % 5)
    b0 = (raw_syn10 >> r0) & 1
    b1 = (raw_syn10 >> r1) & 1
    merged = b0 ^ b1
    cleared = raw_syn10 & ~((1 << r0) | (1 << r1))
    return (cleared | (merged << r0)) & 0x3FF
"""
    py2_neg = """def beryllium_merge_ca20_syndrome(raw_syn10: int, dead_col: int) -> int:
    r0 = dead_col % 5
    r1 = 5 + ((r0 + 1) % 5)
    b0 = (raw_syn10 >> r0) & 1
    b1 = (raw_syn10 >> r1) & 1
    merged = b0 & b1
    cleared = raw_syn10 & ~((1 << r0) | (1 << r1))
    return (cleared & (merged << r0)) & 0x3FF
"""
    py2_view = _rename_lean4_vars(py2_pos, [("raw_syn10", "syn_in"), ("cleared", "masked_syn")])
    specs.append({
        "task_id": "w16_py_02_beryllium_interior_super_stabilizer_9bit",
        "domain": "beryllium_wafer_qec",
        "language": "python",
        "prompt": (
            "Write `beryllium_merge_ca20_syndrome(raw_syn10, dead_col)` merging incident checks "
            "`r0 = dead_col % 5` and `r1 = 5 + ((r0 + 1) % 5)` into bit `r0` via XOR while clearing "
            "bit `r1` so dead resonator `10 + r0` vanishes and all 19 live columns stay distinct."
        ),
        "test_harness": """cols = (0x003, 0x006, 0x00c, 0x018, 0x011, 0x222, 0x064, 0x0c8, 0x190, 0x301,
        0x041, 0x082, 0x104, 0x208, 0x030, 0x020, 0x040, 0x080, 0x100, 0x200)
for d in range(5):
    assert beryllium_merge_ca20_syndrome(cols[10 + d], d) == 0
    live = [beryllium_merge_ca20_syndrome(cols[q], d) for q in range(20) if q != 10 + d]
    assert all(s != 0 for s in live) and len(set(live)) == 19
""",
        "rejected_turn1_code": py2_neg,
        "chosen_code": py2_pos,
        "view_a_prime_code": py2_view,
    })

    # ------------------------------------------------------------------
    # 3. Python: 4x17 guarded stride-2 wafer de-interleaver + Rep_3 majority
    # ------------------------------------------------------------------
    py3_pos = """def deinterleave_4x17_and_rep3_majority(wafer68_x: int, g_masks: tuple[int, ...]) -> int:
    tile_x = [0, 0, 0]
    for t in range(3):
        word20 = 0
        for q in range(20):
            w_idx = (q // 5) * 17 + (6 * t + (q % 5))
            if (wafer68_x >> w_idx) & 1:
                word20 |= (1 << q)
        flips10 = 0
        for b, gm in enumerate(g_masks):
            if (bin(word20 & gm).count("1") & 1) == 1:
                flips10 |= (1 << b)
        tile_x[t] = flips10
    return (tile_x[0] & tile_x[1]) | (tile_x[0] & tile_x[2]) | (tile_x[1] & tile_x[2])
"""
    py3_neg = """def deinterleave_4x17_and_rep3_majority(wafer68_x: int, g_masks: tuple[int, ...]) -> int:
    tile_x = [0, 0, 0]
    for t in range(3):
        word20 = 0
        for q in range(20):
            w_idx = (q // 5) * 15 + (3 * (q % 5) + t)
            if (wafer68_x >> w_idx) & 1:
                word20 |= (1 << q)
        flips10 = 0
        for b, gm in enumerate(g_masks):
            if (bin(word20 & gm).count("1") & 1) == 1:
                flips10 |= (1 << b)
        tile_x[t] = flips10
    return (tile_x[0] & tile_x[1]) | (tile_x[0] & tile_x[2]) | (tile_x[1] & tile_x[2])
"""
    py3_view = _rename_lean4_vars(py3_pos, [("word20", "t_bits"), ("flips10", "lane_mask")])
    specs.append({
        "task_id": "w16_py_03_wafer_4x17_deinterleaver_and_elevator_maj",
        "domain": "wafer_cosmic_burst_rtl",
        "language": "python",
        "prompt": (
            "Implement `deinterleave_4x17_and_rep3_majority(wafer68_x, g_masks)` extracting the three "
            "20-qubit CA tiles at guarded `4x17` coordinates `row = q // 5, col = 6 * t + (q % 5)` "
            "and returning the 10-bit `Rep_3` Elevator bitwise majority across `(tile_0, tile_1, tile_2)`."
        ),
        "test_harness": """gm = (0x30c01, 0x61802, 0xc3004, 0x8e008, 0x1c410, 0xa8820, 0x59040, 0xb2080, 0x6c100, 0xd0600)
for r0 in range(3):
    for c0 in range(16):
        burst = sum(1 << ((r0 + dr) * 17 + (c0 + dc)) for dr in (0, 1) for dc in (0, 1))
        assert deinterleave_4x17_and_rep3_majority(burst, gm) == 0
hit_two = (1 << 0) | (1 << 6)
assert deinterleave_4x17_and_rep3_majority(hit_two, gm) == 1
""",
        "rejected_turn1_code": py3_neg,
        "chosen_code": py3_pos,
        "view_a_prime_code": py3_view,
    })

    # ------------------------------------------------------------------
    # 4. Python: FeMoco 2x-Lookup + 2x-Swap dirty-ancilla SelectSwap
    # ------------------------------------------------------------------
    py4_pos = """def dirty_select_swap_2x2(bank0: list[int], bank1: list[int], addr: int, sel: int, target: int, g0: int, g1: int) -> tuple[int, int, int]:
    s0, s1 = (g1, g0) if sel else (g0, g1)
    t1 = target ^ s0
    u0, u1 = (s1, s0) if sel else (s0, s1)
    v0 = u0 ^ bank0[addr]
    v1 = u1 ^ bank1[addr]
    r0, r1 = (v1, v0) if sel else (v0, v1)
    t2 = t1 ^ r0
    x0, x1 = (r1, r0) if sel else (r0, r1)
    return t2, (x0 ^ bank0[addr]), (x1 ^ bank1[addr])
"""
    py4_neg = """def dirty_select_swap_2x2(bank0: list[int], bank1: list[int], addr: int, sel: int, target: int, g0: int, g1: int) -> tuple[int, int, int]:
    s0, s1 = (g1, g0) if sel else (g0, g1)
    t1 = target ^ s0
    u0, u1 = (s1, s0) if sel else (s0, s1)
    v0 = u0 ^ bank0[addr]
    v1 = u1 ^ bank1[addr]
    r0, r1 = (v1, v0) if sel else (v0, v1)
    t2 = target ^ r0
    x0, x1 = (r1, r0) if sel else (r0, r1)
    return t2, x0, x1
"""
    py4_view = _rename_lean4_vars(py4_pos, [("t1", "mid_t"), ("t2", "out_t")])
    specs.append({
        "task_id": "w16_py_04_dirty_selectswap_2x2_commutator_sim",
        "domain": "femoco_dirty_selectswap",
        "language": "python",
        "prompt": (
            "Implement `dirty_select_swap_2x2(bank0, bank1, addr, sel, target, g0, g1)` executing the "
            "4-stage `2x Lookup + 2x SwapNetwork` dirty-ancilla SelectSwap commutator returning "
            "`(target ^ (bank1[addr] if sel else bank0[addr]), g0, g1)` for arbitrary dirty `(g0, g1)`."
        ),
        "test_harness": """b0 = [0x15, 0x2a, 0x3c, 0x09]
b1 = [0x33, 0x0f, 0x1e, 0x27]
for a in range(4):
    for sel in (0, 1):
        for g0, g1 in ((0x3f, 0x12), (0x00, 0x2d), (0x19, 0x38)):
            t_out, g0_out, g1_out = dirty_select_swap_2x2(b0, b1, a, sel, 0x05, g0, g1)
            assert t_out == (0x05 ^ (b1[a] if sel else b0[a]))
            assert (g0_out, g1_out) == (g0, g1)
""",
        "rejected_turn1_code": py4_neg,
        "chosen_code": py4_pos,
        "view_a_prime_code": py4_view,
    })

    # ------------------------------------------------------------------
    # 5. Python: Shrinking-address stepwise OuterPrep† adjoint MBU
    # ------------------------------------------------------------------
    py5_pos = """def stepwise_shrinking_adjoint_mbu(t_inner: dict[tuple[int, int], int], t_outer: dict[int, int], m_in: int, m_out: int, a_hi: int, a_lo: int) -> tuple[int, tuple[int, int]]:
    phase_acc = (m_in & t_inner[(a_hi, a_lo)]) & 1
    shrunk_addr = (a_hi, 0)
    phase_acc ^= (m_out & t_outer[shrunk_addr[0]]) & 1
    return phase_acc, shrunk_addr
"""
    py5_neg = """def stepwise_shrinking_adjoint_mbu(t_inner: dict[tuple[int, int], int], t_outer: dict[int, int], m_in: int, m_out: int, a_hi: int, a_lo: int) -> tuple[int, tuple[int, int]]:
    shrunk_addr = (a_hi, 0)
    phase_acc = (m_in & t_inner[shrunk_addr]) & 1
    phase_acc ^= (m_out & t_outer[shrunk_addr[0]]) & 1
    return phase_acc, shrunk_addr
"""
    py5_view = _rename_lean4_vars(py5_pos, [("phase_acc", "z_sign"), ("shrunk_addr", "final_reg")])
    specs.append({
        "task_id": "w16_py_05_shrinking_address_stepwise_adjoint_mbu",
        "domain": "femoco_adjoint_mbu",
        "language": "python",
        "prompt": (
            "Implement `stepwise_shrinking_adjoint_mbu(t_inner, t_outer, m_in, m_out, a_hi, a_lo)` "
            "for `OuterPrep†` reverse uncomputation: apply `m_in & t_inner[(a_hi, a_lo)]` BEFORE "
            "shrinking `(a_hi, a_lo) -> (a_hi, 0)`, then XOR `m_out & t_outer[a_hi]`."
        ),
        "test_harness": """ti = {(0, 0): 0, (0, 1): 1, (1, 0): 1, (1, 1): 0}
to = {0: 1, 1: 0}
for hi in (0, 1):
    for lo in (0, 1):
        for mi in (0, 1):
            for mo in (0, 1):
                ph, adr = stepwise_shrinking_adjoint_mbu(ti, to, mi, mo, hi, lo)
                assert adr == (hi, 0)
                assert ph == ((mi & ti[(hi, lo)]) ^ (mo & to[hi]))
""",
        "rejected_turn1_code": py5_neg,
        "chosen_code": py5_pos,
        "view_a_prime_code": py5_view,
    })

    # ------------------------------------------------------------------
    # 6. Python: 2-stage synchronous RTL pipeline bubble & escalation trace
    # ------------------------------------------------------------------
    py6_pos = """def simulate_2stage_rtl_stream(stream: list[tuple[bool, int]], valid_syns: set[int]) -> list[tuple[bool, bool]]:
    s1_valid, s1_syn = False, 0
    outputs: list[tuple[bool, bool]] = []
    for in_valid, syn_bus in stream:
        raw_esc = (s1_syn != 0) and (s1_syn not in valid_syns)
        out_valid = s1_valid
        out_esc = bool(s1_valid and raw_esc)
        outputs.append((out_valid, out_esc))
        s1_valid, s1_syn = bool(in_valid), int(syn_bus)
    return outputs
"""
    py6_neg = """def simulate_2stage_rtl_stream(stream: list[tuple[bool, int]], valid_syns: set[int]) -> list[tuple[bool, bool]]:
    s1_valid, s1_syn = False, 0
    outputs: list[tuple[bool, bool]] = []
    for in_valid, syn_bus in stream:
        raw_esc = (s1_syn != 0) and (s1_syn not in valid_syns)
        out_valid = s1_valid
        out_esc = bool(in_valid or raw_esc)
        outputs.append((out_valid, out_esc))
        s1_valid, s1_syn = bool(in_valid), int(syn_bus)
    return outputs
"""
    py6_view = _rename_lean4_vars(py6_pos, [("raw_esc", "need_gpu"), ("outputs", "trace_out")])
    specs.append({
        "task_id": "w16_py_06_two_stage_rtl_pipeline_bubble_trace",
        "domain": "fpga_rtl_pipeline",
        "language": "python",
        "prompt": (
            "Write `simulate_2stage_rtl_stream(stream, valid_syns)` stepping a 2-stage synchronous "
            "decoder where `(in_valid, syn_bus)` latches into Stage 1 and outputs `(out_valid, out_esc)` "
            "on the next clock edge, suppressing `out_esc` (`False`) whenever `s1_valid` is `False`."
        ),
        "test_harness": """vs = {0x003, 0x006, 0x041}
seq = [(False, 0x3ff), (True, 0x041), (False, 0x1ff), (True, 0x2aa), (False, 0x0)]
out = simulate_2stage_rtl_stream(seq, vs)
assert out == [(False, False), (False, False), (True, False), (False, False), (True, True)], out
""",
        "rejected_turn1_code": py6_neg,
        "chosen_code": py6_pos,
        "view_a_prime_code": py6_view,
    })

    # ------------------------------------------------------------------
    # 7. Lean 4: Dirty-ancilla XOR commutator cancellation (0 Classical.choice)
    # ------------------------------------------------------------------
    l1_pos = """def dirtyCommutatorBit (sel t g0 g1 b0 b1 : Bool) : Bool × Bool × Bool :=
  let gSel := if sel then g1 else g0
  let t1 := xor t gSel
  let v0 := xor g0 b0
  let v1 := xor g1 b1
  let vSel := if sel then v1 else v0
  (xor t1 vSel, xor v0 b0, xor v1 b1)

theorem dirtyCommutator_exact_and_restores (sel t g0 g1 b0 b1 : Bool) :
    dirtyCommutatorBit sel t g0 g1 b0 b1 =
      (xor t (if sel then b1 else b0), g0, g1) := by
  unfold dirtyCommutatorBit
  cases sel <;> cases t <;> cases g0 <;> cases g1 <;> cases b0 <;> cases b1 <;> rfl
"""
    l1_neg = """def dirtyCommutatorBit (sel t g0 g1 b0 b1 : Bool) : Bool × Bool × Bool :=
  let v0 := xor g0 b0
  let v1 := xor g1 b1
  let vSel := if sel then v1 else v0
  (xor t vSel, v0, v1)

theorem dirtyCommutator_exact_and_restores (sel t g0 g1 b0 b1 : Bool) :
    dirtyCommutatorBit sel t g0 g1 b0 b1 =
      (xor t (if sel then b1 else b0), g0, g1) := by
  unfold dirtyCommutatorBit
  cases sel <;> cases t <;> cases g0 <;> cases g1 <;> cases b0 <;> cases b1 <;> rfl
"""
    l1_view = _rename_lean4_vars(l1_pos, [("gSel", "ancSel"), ("vSel", "postSel")])
    specs.append({
        "task_id": "w16_lean_01_dirty_selectswap_ancilla_restoration",
        "domain": "lean4_dirty_selectswap",
        "language": "lean4",
        "prompt": (
            "In Mathlib-free Lean 4.34.1 without `Classical.choice`, define `dirtyCommutatorBit` "
            "for 2-bank dirty SelectSwap and prove `dirtyCommutator_exact_and_restores`."
        ),
        "required_theorems": ["dirtyCommutator_exact_and_restores"],
        "extra_harness_lean": """example : ∀ s t g0 g1 b0 b1 : Bool,
    dirtyCommutatorBit s t g0 g1 b0 b1 = (xor t (if s then b1 else b0), g0, g1) :=
  dirtyCommutator_exact_and_restores
""",
        "rejected_turn1_code": l1_neg,
        "chosen_code": l1_pos,
        "view_a_prime_code": l1_view,
    })

    # ------------------------------------------------------------------
    # 8. Lean 4: Stepwise shrinking-address adjoint MBU phase equivalence
    # ------------------------------------------------------------------
    l2_pos = """def immediateShrinkMbu (fIn : Bool → Bool → Bool) (fOut : Bool → Bool)
    (mIn mOut hi lo : Bool) : Bool :=
  xor (mIn && fIn hi lo) (mOut && fOut hi)

def stepwiseShrinkMbu (fIn : Bool → Bool → Bool) (fOut : Bool → Bool)
    (mIn mOut hi lo : Bool) : Bool :=
  let p1 := mIn && fIn hi lo
  let hiAfterErase := hi
  xor p1 (mOut && fOut hiAfterErase)

theorem stepwise_shrink_mbu_equiv (fIn : Bool → Bool → Bool) (fOut : Bool → Bool)
    (mIn mOut hi lo : Bool) :
    stepwiseShrinkMbu fIn fOut mIn mOut hi lo = immediateShrinkMbu fIn fOut mIn mOut hi lo :=
  rfl
"""
    l2_neg = """def immediateShrinkMbu (fIn : Bool → Bool → Bool) (fOut : Bool → Bool)
    (mIn mOut hi lo : Bool) : Bool :=
  xor (mIn && fIn hi lo) (mOut && fOut hi)

def stepwiseShrinkMbu (fIn : Bool → Bool → Bool) (fOut : Bool → Bool)
    (mIn mOut hi _lo : Bool) : Bool :=
  let p1 := mIn && fIn hi false
  xor p1 (mOut && fOut hi)

theorem stepwise_shrink_mbu_equiv (fIn : Bool → Bool → Bool) (fOut : Bool → Bool)
    (mIn mOut hi lo : Bool) :
    stepwiseShrinkMbu fIn fOut mIn mOut hi lo = immediateShrinkMbu fIn fOut mIn mOut hi lo :=
  rfl
"""
    l2_view = _rename_lean4_vars(l2_pos, [("p1", "phaseLo"), ("hiAfterErase", "keptHi")])
    specs.append({
        "task_id": "w16_lean_02_shrinking_address_stepwise_phaseup",
        "domain": "lean4_adjoint_mbu",
        "language": "lean4",
        "prompt": (
            "In Mathlib-free Lean 4.34.1 without `Classical.choice`, formalize `immediateShrinkMbu` "
            "and `stepwiseShrinkMbu` (applying inner Phaseup before erasing `lo`) and prove `stepwise_shrink_mbu_equiv`."
        ),
        "required_theorems": ["stepwise_shrink_mbu_equiv"],
        "extra_harness_lean": """example (f1 : Bool → Bool → Bool) (f2 : Bool → Bool) (m1 m2 h l : Bool) :
    stepwiseShrinkMbu f1 f2 m1 m2 h l = xor (m1 && f1 h l) (m2 && f2 h) :=
  stepwise_shrink_mbu_equiv f1 f2 m1 m2 h l
""",
        "rejected_turn1_code": l2_neg,
        "chosen_code": l2_pos,
        "view_a_prime_code": l2_view,
    })

    # ------------------------------------------------------------------
    # 9. Lean 4: 2-stage RTL pipeline bubble escalation suppression
    # ------------------------------------------------------------------
    l3_pos = """structure Pipe2State where
  s1Valid : Bool
  s1Esc   : Bool
  outValid : Bool
  outEsc   : Bool
  deriving DecidableEq

def pipe2Step (st : Pipe2State) (inValid rawEsc : Bool) : Pipe2State :=
  { s1Valid := inValid
    s1Esc := rawEsc
    outValid := st.s1Valid
    outEsc := st.s1Valid && st.s1Esc }

theorem pipe2_bubble_suppresses_outEsc (st0 : Pipe2State) (eA vB eB : Bool) :
    let st1 := pipe2Step st0 false eA
    let st2 := pipe2Step st1 vB eB
    st2.outValid = false ∧ st2.outEsc = false :=
  ⟨rfl, rfl⟩
"""
    l3_neg = """structure Pipe2State where
  s1Valid : Bool
  s1Esc   : Bool
  outValid : Bool
  outEsc   : Bool
  deriving DecidableEq

def pipe2Step (st : Pipe2State) (inValid rawEsc : Bool) : Pipe2State :=
  { s1Valid := inValid
    s1Esc := rawEsc
    outValid := st.s1Valid
    outEsc := st.s1Valid || st.s1Esc }

theorem pipe2_bubble_suppresses_outEsc (st0 : Pipe2State) (eA vB eB : Bool) :
    let st1 := pipe2Step st0 false eA
    let st2 := pipe2Step st1 vB eB
    st2.outValid = false ∧ st2.outEsc = false :=
  ⟨rfl, rfl⟩
"""
    l3_view = _rename_lean4_vars(l3_pos, [("st0", "initSt"), ("rawEsc", "escFlag")])
    specs.append({
        "task_id": "w16_lean_03_pipeline_2stage_bubble_gate",
        "domain": "lean4_fpga_pipeline",
        "language": "lean4",
        "prompt": (
            "In Mathlib-free Lean 4.34.1 without `Classical.choice`, define `Pipe2State` and `pipe2Step` "
            "gating `outEsc` by `st.s1Valid`, and prove `pipe2_bubble_suppresses_outEsc`."
        ),
        "required_theorems": ["pipe2_bubble_suppresses_outEsc"],
        "extra_harness_lean": """example (s : Pipe2State) (ea vb eb : Bool) :
    (pipe2Step (pipe2Step s false ea) vb eb).outEsc = false :=
  (pipe2_bubble_suppresses_outEsc s ea vb eb).2
""",
        "rejected_turn1_code": l3_neg,
        "chosen_code": l3_pos,
        "view_a_prime_code": l3_view,
    })

    # ------------------------------------------------------------------
    # 10. Lean 4: Beryllium XOR check merger cancels dead resonator & keeps top neighbor
    # ------------------------------------------------------------------
    l4_pos = """def mergedSuperCheck {n : Nat} (r0 r1 : Fin n → Bool) (q : Fin n) : Bool :=
  xor (r0 q) (r1 q)

theorem superCheck_cancels_dead_and_keeps_top {n : Nat}
    (r0 r1 : Fin n → Bool) (qDead qTop : Fin n)
    (h0Dead : r0 qDead = true) (h1Dead : r1 qDead = true)
    (h0Top : r0 qTop = false) (h1Top : r1 qTop = true) :
    mergedSuperCheck r0 r1 qDead = false ∧ mergedSuperCheck r0 r1 qTop = true := by
  unfold mergedSuperCheck
  rw [h0Dead, h1Dead, h0Top, h1Top]
  exact ⟨rfl, rfl⟩
"""
    l4_neg = """def mergedSuperCheck {n : Nat} (r0 r1 : Fin n → Bool) (q : Fin n) : Bool :=
  (r0 q) || (r1 q)

theorem superCheck_cancels_dead_and_keeps_top {n : Nat}
    (r0 r1 : Fin n → Bool) (qDead qTop : Fin n)
    (h0Dead : r0 qDead = true) (h1Dead : r1 qDead = true)
    (h0Top : r0 qTop = false) (h1Top : r1 qTop = true) :
    mergedSuperCheck r0 r1 qDead = false ∧ mergedSuperCheck r0 r1 qTop = true := by
  unfold mergedSuperCheck
  rw [h0Dead, h1Dead, h0Top, h1Top]
  exact ⟨rfl, rfl⟩
"""
    l4_view = _rename_lean4_vars(l4_pos, [("qDead", "deadIdx"), ("qTop", "topIdx")])
    specs.append({
        "task_id": "w16_lean_04_beryllium_xor_check_cancels_dead_bit",
        "domain": "lean4_beryllium_qec",
        "language": "lean4",
        "prompt": (
            "In Mathlib-free Lean 4.34.1 without `Classical.choice`, define `mergedSuperCheck` as the "
            "pointwise `xor` of incident checks `r0` and `r1`, and prove `superCheck_cancels_dead_and_keeps_top`."
        ),
        "required_theorems": ["superCheck_cancels_dead_and_keeps_top"],
        "extra_harness_lean": """example (r0 r1 : Fin 4 → Bool) (qd qt : Fin 4)
    (h1 : r0 qd = true) (h2 : r1 qd = true) (h3 : r0 qt = false) (h4 : r1 qt = true) :
    mergedSuperCheck r0 r1 qd = false ∧ mergedSuperCheck r0 r1 qt = true :=
  superCheck_cancels_dead_and_keeps_top r0 r1 qd qt h1 h2 h3 h4
""",
        "rejected_turn1_code": l4_neg,
        "chosen_code": l4_pos,
        "view_a_prime_code": l4_view,
    })

    # ------------------------------------------------------------------
    # 11. Lean 4: Strict guard d_Z = 5 weight-3 + weight-1 < 5 bound
    # ------------------------------------------------------------------
    l5_pos = """theorem strict_guard_residual_below_dist5 (wtDiff wtErr wtCorr : Nat)
    (hSub : wtDiff ≤ wtErr + wtCorr) (hErr : wtErr ≤ 3) (hCorr : wtCorr ≤ 1) :
    wtDiff < 5 := by
  have hSum : wtErr + wtCorr ≤ 4 := Nat.add_le_add hErr hCorr
  have hLe4 : wtDiff ≤ 4 := Nat.le_trans hSub hSum
  exact Nat.lt_succ_of_le hLe4
"""
    l5_neg = """theorem strict_guard_residual_below_dist5 (wtDiff wtErr wtCorr : Nat)
    (hSub : wtDiff ≤ wtErr + wtCorr) (hErr : wtErr ≤ 3) (hCorr : wtCorr ≤ 1) :
    wtDiff < 5 := by
  cases Classical.em (wtDiff < 5) with
  | inl hOk => exact hOk
  | inr hBad =>
    have hSum : wtErr + wtCorr ≤ 4 := Nat.add_le_add hErr hCorr
    exact False.elim (hBad (Nat.lt_succ_of_le (Nat.le_trans hSub hSum)))
"""
    l5_view = _rename_lean4_vars(l5_pos, [("hSum", "hAdd4"), ("hLe4", "hBound4")])
    specs.append({
        "task_id": "w16_lean_05_strict_guard_distance5_no_collision",
        "domain": "lean4_strict_guard_qec",
        "language": "lean4",
        "prompt": (
            "In Mathlib-free Lean 4.34.1 strictly without `Classical.choice`, prove "
            "`strict_guard_residual_below_dist5`: if `wtDiff <= wtErr + wtCorr`, `wtErr <= 3`, and "
            "`wtCorr <= 1`, then `wtDiff < 5`."
        ),
        "required_theorems": ["strict_guard_residual_below_dist5"],
        "extra_harness_lean": """example (d e c : Nat) (h1 : d ≤ e + c) (h2 : e ≤ 3) (h3 : c ≤ 1) : d < 5 :=
  strict_guard_residual_below_dist5 d e c h1 h2 h3
""",
        "rejected_turn1_code": l5_neg,
        "chosen_code": l5_pos,
        "view_a_prime_code": l5_view,
    })

    # ------------------------------------------------------------------
    # 12. Lean 4: Rep_3 Elevator bitwise majority single-tile fault immunity
    # ------------------------------------------------------------------
    l6_pos = """def rep3Maj (b0 b1 b2 : Bool) : Bool :=
  (b0 && b1) || (b0 && b2) || (b1 && b2)

def atMostOneTrue3 (b0 b1 b2 : Bool) : Bool :=
  (!b0 || !b1) && (!b0 || !b2) && (!b1 || !b2)

theorem rep3Maj_false_of_atMostOneTrue3 (b0 b1 b2 : Bool)
    (h : atMostOneTrue3 b0 b1 b2 = true) :
    rep3Maj b0 b1 b2 = false := by
  revert b0 b1 b2
  decide
"""
    l6_neg = """def rep3Maj (b0 b1 b2 : Bool) : Bool :=
  (b0 || b1) || (b1 && b2)

def atMostOneTrue3 (b0 b1 b2 : Bool) : Bool :=
  (!b0 || !b1) && (!b0 || !b2) && (!b1 || !b2)

theorem rep3Maj_false_of_atMostOneTrue3 (b0 b1 b2 : Bool)
    (h : atMostOneTrue3 b0 b1 b2 = true) :
    rep3Maj b0 b1 b2 = false := by
  revert b0 b1 b2
  decide
"""
    l6_view = _rename_lean4_vars(l6_pos, [("b0", "x0"), ("b1", "x1"), ("b2", "x2")])
    specs.append({
        "task_id": "w16_lean_06_rep3_bitwise_majority_single_tile_fault",
        "domain": "lean4_elevator_majority",
        "language": "lean4",
        "prompt": (
            "In Mathlib-free Lean 4.34.1 without `Classical.choice`, define `rep3Maj` and `atMostOneTrue3` "
            "on three Booleans and prove `rep3Maj_false_of_atMostOneTrue3`."
        ),
        "required_theorems": ["rep3Maj_false_of_atMostOneTrue3"],
        "extra_harness_lean": """example (a b c : Bool) (h : atMostOneTrue3 a b c = true) : rep3Maj a b c = false :=
  rep3Maj_false_of_atMostOneTrue3 a b c h
""",
        "rejected_turn1_code": l6_neg,
        "chosen_code": l6_pos,
        "view_a_prime_code": l6_view,
    })

    return specs


def audit_wave16_disjointness_and_length(
    w16_tasks: list[dict[str, Any]],
    shards_dir: Path = SHARDS_DIR,
) -> dict[str, Any]:
    q1_tasks = json.loads((TASKS_DIR / "amendment_q1_tasks.json").read_text(encoding="utf-8"))
    ood_tasks = json.loads(OOD_W5_CATALOG_PATH.read_text(encoding="utf-8"))

    prior_shard_rows: list[dict[str, Any]] = []
    for sname in PRIOR_7_SHARDS:
        sp = shards_dir / sname
        assert verify_sealed_shard_integrity(sp) is True
        for ln in sp.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                prior_shard_rows.append(json.loads(ln))

    max_vs_hist = 0.0
    max_vs_q1 = 0.0
    max_vs_q1_heldout = 0.0
    max_vs_ood = 0.0
    max_vs_prior_shards = 0.0
    max_internal = 0.0

    for idx, t in enumerate(w16_tasks):
        for blob in (t["prompt"], t["chosen_code"], t["rejected_turn1_code"]):
            if _FORBIDDEN_LEXICAL_RE.search(blob):
                raise RuntimeError(f"Forbidden lexical term in Wave 16 task {t['task_id']}")

        for h in HISTORICAL_HIVEMIND_HELD_OUT_TEST_TASKS:
            sim = max(
                _max_dual_difflib_similarity(t["chosen_code"], h["reference_code"]),
                _max_dual_difflib_similarity(t["prompt"], h["prompt"]),
            )
            max_vs_hist = max(max_vs_hist, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"Wave 16 task {t['task_id']} too close to historical {h['task_id']} ({sim:.4f})")

        for q1 in q1_tasks:
            sim = max(
                _max_dual_difflib_similarity(t["chosen_code"], q1["reference_code"]),
                _max_dual_difflib_similarity(t["prompt"], q1["prompt"]),
            )
            max_vs_q1 = max(max_vs_q1, sim)
            if q1["split"] in ("validation", "test_ext"):
                max_vs_q1_heldout = max(max_vs_q1_heldout, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"Wave 16 task {t['task_id']} too close to Q1 {q1['task_id']} ({sim:.4f})")

        for ood in ood_tasks:
            sim = max(
                _max_dual_difflib_similarity(t["chosen_code"], ood["reference_code"]),
                _max_dual_difflib_similarity(t["prompt"], ood["prompt"]),
            )
            max_vs_ood = max(max_vs_ood, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"Wave 16 task {t['task_id']} too close to OOD_W5 {ood['task_id']} ({sim:.4f})")

        for prow in prior_shard_rows:
            pcode = prow.get("chosen_code") or prow.get("turn2_verified_code") or ""
            sim = max(
                _max_dual_difflib_similarity(t["chosen_code"], pcode),
                _max_dual_difflib_similarity(t["prompt"], prow.get("prompt", "")),
            )
            max_vs_prior_shards = max(max_vs_prior_shards, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(
                    f"Wave 16 task {t['task_id']} too close to prior shard {prow.get('task_id')} ({sim:.4f})"
                )

        for jdx in range(idx + 1, len(w16_tasks)):
            other = w16_tasks[jdx]
            sim = max(
                _max_dual_difflib_similarity(t["chosen_code"], other["chosen_code"]),
                _max_dual_difflib_similarity(t["prompt"], other["prompt"]),
            )
            max_internal = max(max_internal, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"Duplicate Wave 16 tasks {t['task_id']} vs {other['task_id']} ({sim:.4f})")

    codes = [t["chosen_code"] for t in w16_tasks] + [t["rejected_turn1_code"] for t in w16_tasks]
    labels = [1] * len(w16_tasks) + [0] * len(w16_tasks)
    len_audit = audit_code_length_confounding(codes, labels, max_allowed_bias=0.08)
    if not len_audit["length_deconfounded"]:
        raise RuntimeError(f"Wave 16 shard failed length-deconfounding audit (`[0.42, 0.58]`): {len_audit}")
    if not (0.42 <= float(len_audit["auroc_line_count"]) <= 0.58):
        raise RuntimeError(f"Wave 16 line-count AUROC outside [0.42, 0.58]: {len_audit}")

    overall_max = max(max_vs_hist, max_vs_q1, max_vs_ood, max_vs_prior_shards, max_internal)
    return {
        "max_similarity_vs_historical_test": round(max_vs_hist, 4),
        "max_similarity_vs_amendment_q1_all": round(max_vs_q1, 4),
        "max_similarity_vs_q1_val_and_test_ext": round(max_vs_q1_heldout, 4),
        "max_similarity_vs_ood_w5": round(max_vs_ood, 4),
        "max_similarity_vs_7_prior_shards": round(max_vs_prior_shards, 4),
        "max_similarity_internal": round(max_internal, 4),
        "max_similarity_overall": round(overall_max, 4),
        "length_deconfounding_audit": len_audit,
    }


def build_and_seal_wave16_ca_rtl_selectswap_shard(
    shard_name: str = SHARD_FILENAME,
    shards_dir: Path = SHARDS_DIR,
) -> dict[str, Any]:
    enforce_cpu_only_environment()
    tasks = build_wave16_ca_rtl_selectswap_specs()
    hygiene = audit_wave16_disjointness_and_length(tasks, shards_dir=shards_dir)

    shards_dir.mkdir(parents=True, exist_ok=True)
    shard_path = shards_dir / shard_name
    receipt_path = shards_dir / f"{shard_name}.sha256.json"

    records: list[dict[str, Any]] = []
    category_histogram: dict[str, int] = {}
    python_count = 0
    lean4_count = 0

    for task in tasks:
        tid = task["task_id"]
        if task["language"] == "python":
            python_count += 1
            t1_res = verify_q1_task_subprocess(task, task["rejected_turn1_code"])
            if t1_res["passed"]:
                raise RuntimeError(f"NC-W16-SHARD VIOLATION: Python Turn-1 candidate passed on {tid}!")
            cat = str(t1_res["diagnostic_category"])
            category_histogram[cat] = category_histogram.get(cat, 0) + 1
            repair_prompt = build_turn2_repair_prompt(task["prompt"], task["rejected_turn1_code"], t1_res)

            t2_res = verify_q1_task_subprocess(task, task["chosen_code"])
            if not t2_res["passed"]:
                raise RuntimeError(f"Wave 16 Python Turn-2 chosen_code failed on {tid}: {t2_res}")

            sym_res = verify_q1_task_subprocess(task, task["view_a_prime_code"])
            if not sym_res["passed"]:
                raise RuntimeError(f"Wave 16 Python View A' failed on {tid}: {sym_res}")

            records.append({
                "task_id": tid,
                "domain": task["domain"],
                "language": "python",
                "split": "train",
                "wave": "wave16_ca_rtl_and_dirty_selectswap",
                "prompt": task["prompt"],
                "test_harness": task["test_harness"],
                "rejected_turn1_code": task["rejected_turn1_code"],
                "turn1_diagnostic_category": cat,
                "turn1_diagnostic_hint": t1_res["diagnostic_hint"],
                "turn2_repair_prompt": repair_prompt,
                "chosen_code": task["chosen_code"],
                "view_a_prime_code": task["view_a_prime_code"],
                "symmetry_view_a_prime": task["view_a_prime_code"],
                "turn_solved": 2,
                "oracle_verified": True,
            })
        else:
            lean4_count += 1
            req_thms = task["required_theorems"]
            harness = task["extra_harness_lean"]
            t1_res = verify_lean4_quantum_candidate(
                task["rejected_turn1_code"],
                req_thms,
                extra_harness_lean=harness,
                forbid_classical_choice=True,
            )
            if t1_res["passed"]:
                raise RuntimeError(f"NC-W16-SHARD VIOLATION: Lean 4 Turn-1 candidate passed on {tid}!")
            cat = str(t1_res["diagnostic_category"])
            category_histogram[cat] = category_histogram.get(cat, 0) + 1
            repair_prompt = build_lean4_turn2_repair_prompt(task["prompt"], task["rejected_turn1_code"], t1_res)

            t2_res = verify_lean4_quantum_candidate(
                task["chosen_code"],
                req_thms,
                extra_harness_lean=harness,
                forbid_classical_choice=True,
            )
            if not t2_res["passed"] or not t2_res["classical_choice_free"]:
                raise RuntimeError(f"Wave 16 Lean 4 Turn-2 chosen_code failed on {tid}: {t2_res}")

            sym_res = verify_lean4_quantum_candidate(
                task["view_a_prime_code"],
                req_thms,
                extra_harness_lean=harness,
                forbid_classical_choice=True,
            )
            if not sym_res["passed"] or not sym_res["classical_choice_free"]:
                raise RuntimeError(f"Wave 16 Lean 4 View A' failed on {tid}: {sym_res}")

            records.append({
                "task_id": tid,
                "domain": task["domain"],
                "language": "lean4",
                "split": "train",
                "wave": "wave16_ca_rtl_and_dirty_selectswap",
                "prompt": task["prompt"],
                "required_theorems": req_thms,
                "extra_harness_lean": harness,
                "rejected_turn1_code": task["rejected_turn1_code"],
                "turn1_diagnostic_category": cat,
                "turn1_diagnostic_hint": t1_res["diagnostic_hint"],
                "turn2_repair_prompt": repair_prompt,
                "chosen_code": task["chosen_code"],
                "view_a_prime_code": task["view_a_prime_code"],
                "symmetry_view_a_prime": task["view_a_prime_code"],
                "axioms_by_theorem": t2_res["axioms_by_theorem"],
                "classical_choice_free": True,
                "turn_solved": 2,
                "oracle_verified": True,
            })

    jsonl_bytes = ("\n".join(json.dumps(r, sort_keys=True) for r in records) + "\n").encode("utf-8")
    if _FORBIDDEN_LEXICAL_RE.search(jsonl_bytes.decode("utf-8")):
        raise RuntimeError("Forbidden lexical string detected in serialized Wave 16 JSONL shard!")

    shard_sha = hashlib.sha256(jsonl_bytes).hexdigest()
    shard_path.write_bytes(jsonl_bytes)

    receipt = {
        "experiment_id": "QC-W16-CA-ELEVATOR-RTL-DIRTY-SELECTSWAP-V22",
        "milestone": "Q3-15",
        "shard_file": shard_path.name,
        "shard_sha256": shard_sha,
        "wave": "wave16_ca_rtl_and_dirty_selectswap",
        "python_tasks_count": python_count,
        "lean4_constructive_tasks_count": lean4_count,
        "preserves_all_7_prior_shards_untouched": True,
        "preserves_amendment_q1_and_ood_w5_untouched": True,
        "cpu_only_enforced": True,
        "gpu_hours_used": 0.0,
        "tasks_evaluated": len(records),
        "turn1_rejections": len(records),
        "turn2_repairs": len(records),
        "view_a_prime_verified": len(records),
        "lean4_classical_choice_count": 0,
        "sealed_records_count": len(records),
        "turn1_diagnostic_category_counts": category_histogram,
        "leakage_audit": hygiene,
    }
    receipt_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    assert verify_sealed_shard_integrity(shard_path) is True
    return receipt


if __name__ == "__main__":
    rec = build_and_seal_wave16_ca_rtl_selectswap_shard()
    print(
        f"Sealed Wave 16 shard {rec['shard_file']} ({rec['sealed_records_count']} triples = "
        f"{rec['python_tasks_count']} Python + {rec['lean4_constructive_tasks_count']} Lean 4) | "
        f"SHA-256: {rec['shard_sha256'][:16]} | "
        f"max_difflib={rec['leakage_audit']['max_similarity_overall']} | "
        f"AUROC(char)={rec['leakage_audit']['length_deconfounding_audit']['auroc_char_length']:.4f} | "
        f"AUROC(line)={rec['leakage_audit']['length_deconfounding_audit']['auroc_line_count']:.4f}"
    )
