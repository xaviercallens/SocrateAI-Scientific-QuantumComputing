#!/usr/bin/env python3
"""Additive Wave-17 CPU 2-Turn Hybrid Shard Builder (`QC-W17-SPACETIME-MAGIC-RTL-PROMPT-JEPA-V23` / `Q3-16`).

Preserves all 8 prior sealed shards (`q1_cpu_bootstrap`, `wave3_*`, `wave4_*`, `wave10_*`,
`wave12_*`, `wave13_*`, `wave15_*`, `wave16_*`) and held-out catalogs (`amendment_q1_tasks.json`,
`ood_w5_tasks.json`) byte-for-byte untouched (`AGENTS.md` Rule 5), while generating the
9th SHA-256-sealed 2-turn shard (`12` tasks = `6` Python + `6` constructive Mathlib-free
Lean 4.34.1 with `0 Classical.choice`), advancing the `JEPA-QuantumLM` `ker(V_0)` corpus
from `112` to **`124` verified 2-turn triples across `9` shards**:
  `shards/wave17_spacetime_magic_rtl_and_jepa_2turn_cpu.jsonl`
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

SHARD_FILENAME = "wave17_spacetime_magic_rtl_and_jepa_2turn_cpu.jsonl"

PRIOR_8_SHARDS: tuple[str, ...] = (
    "q1_cpu_bootstrap_shard.jsonl",
    "wave3_qc1_qc2_expansion_2turn_cpu.jsonl",
    "wave4_qc4_frustration_2turn_cpu.jsonl",
    "wave10_alice_bob_sdk_examples_2turn_cpu.jsonl",
    "wave12_lean4_quantum_constructive_2turn_cpu.jsonl",
    "wave13_complex_kaggle_and_ab_e2e_2turn_cpu.jsonl",
    "wave15_elevator_burst_and_cat_ft_2turn_cpu.jsonl",
    "wave16_ca_rtl_and_dirty_selectswap_2turn_cpu.jsonl",
)


def build_wave17_spacetime_magic_jepa_specs() -> list[dict[str, Any]]:
    """Build 12 length-deconfounded Wave-17 specs (`6` Python + `6` constructive Lean 4.34.1)."""
    specs: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    # 1. Python: 3-round space-time majority syndrome filter with bubble freeze
    # ------------------------------------------------------------------
    py1_pos = """def filter_spacetime_syndrome_stream(events: list[tuple[bool, int]]) -> list[tuple[bool, int]]:
    h1 = 0
    h2 = 0
    outputs: list[tuple[bool, int]] = []
    for is_valid, syn_meas in events:
        if not is_valid:
            outputs.append((False, 0))
            continue
        s = syn_meas & 0x3FF
        filt = (h2 & h1) | (h2 & s) | (h1 & s)
        h2 = h1
        h1 = s
        outputs.append((True, filt))
    return outputs
"""
    py1_neg = """def filter_spacetime_syndrome_stream(events: list[tuple[bool, int]]) -> list[tuple[bool, int]]:
    h1 = 0
    h2 = 0
    outputs: list[tuple[bool, int]] = []
    for is_valid, syn_meas in events:
        if not is_valid:
            h2, h1 = h1, 0
            continue
        s = syn_meas & 0x3FF
        filt = (h2 & h1) | (h2 & s) | (h1 & s)
        h2 = h1
        h1 = s
        outputs.append((True, filt))
    return outputs
"""
    py1_view_a = _rename_lean4_vars(py1_pos, [("syn_meas", "raw_syn"), ("filt", "maj_syn")])
    specs.append({
        "task_id": "w17_py_01_spacetime_d3_bubble_syndrome_filter",
        "domain": "qec_spacetime_fpga",
        "language": "python",
        "prompt": (
            "Write `filter_spacetime_syndrome_stream(events)` for a 10-bit QEC syndrome stream "
            "`(is_valid, syn_meas)` implementing 3-round bitwise temporal majority `maj3(h2, h1, s)` "
            "while strictly freezing `(h1, h2)` and appending `(False, 0)` on `is_valid == False` bubbles."
        ),
        "chosen_code": py1_pos,
        "rejected_turn1_code": py1_neg,
        "view_a_prime_code": py1_view_a,
        "test_harness": """
stream = [(True, 0x015), (False, 0x3FF), (True, 0x015), (True, 0x3EA)]
res = filter_spacetime_syndrome_stream(stream)
assert len(res) == 4
assert res[1] == (False, 0)
assert res[2] == (True, 0x015)
assert res[3] == (True, 0x015)
""",
    })

    # ------------------------------------------------------------------
    # 2. Python: [[15, 1, 3]] Reed-Muller dual-syndrome magic-state herald
    # ------------------------------------------------------------------
    py2_pos = """def rm15_dual_herald_accept(z_err15: int, x_err15: int) -> tuple[bool, int, int]:
    syn_x4 = 0
    syn_z10 = 0
    for j in range(15):
        v = j + 1
        x0, x1, x2, x3 = (v & 1), ((v >> 1) & 1), ((v >> 2) & 1), ((v >> 3) & 1)
        rows_z = (
            x0 & x1, x0 & x2, x0 & x3, x1 & x2, x1 & x3, x2 & x3,
            x0 & (1 - x1), x1 & (1 - x2), x2 & (1 - x3), x3 & (1 - x0),
        )
        col_z = sum((b << r) for r, b in enumerate(rows_z))
        if (z_err15 >> j) & 1:
            syn_x4 ^= v
        if (x_err15 >> j) & 1:
            syn_z10 ^= col_z
    return (syn_x4 == 0 and syn_z10 == 0), syn_x4, syn_z10
"""
    py2_neg = """def rm15_dual_herald_accept(z_err15: int, x_err15: int) -> tuple[bool, int, int]:
    syn_x4 = 0
    syn_z10 = 0
    for j in range(15):
        v = j + 1
        x0, x1, x2, x3 = (v & 1), ((v >> 1) & 1), ((v >> 2) & 1), ((v >> 3) & 1)
        rows_z = (
            x0 & x1, x0 & x2, x0 & x3, x1 & x2, x1 & x3, x2 & x3,
            x0 & (1 - x1), x1 & (1 - x2), x2 & (1 - x3), x3 & (1 - x0),
        )
        col_z = sum((b << r) for r, b in enumerate(rows_z))
        if (z_err15 >> j) & 1:
            syn_x4 ^= v
        if (x_err15 >> j) & 1:
            syn_z10 ^= col_z
    return (syn_x4 == 0 or syn_z10 == 0), syn_x4, syn_z10
"""
    py2_view_a = py2_pos.replace("col_z", "mask_z10").replace("rows_z", "facet_bits")
    specs.append({
        "task_id": "w17_py_02_rm15_dual_magic_state_herald",
        "domain": "magic_state_distillation",
        "language": "python",
        "prompt": (
            "Implement `rm15_dual_herald_accept(z_err15, x_err15)` returning `(accepted, syn_x4, syn_z10)` "
            "for the `[[15, 1, 3]]` punctured Reed-Muller magic-state code (`4` weight-8 `H_X` checks and "
            "`10` weight-4 `H_Z` quadratic/cube-facet checks), accepting iff BOTH syndromes vanish."
        ),
        "chosen_code": py2_pos,
        "rejected_turn1_code": py2_neg,
        "view_a_prime_code": py2_view_a,
        "test_harness": """
ok0, sx0, sz0 = rm15_dual_herald_accept(0, 0)
assert ok0 is True and sx0 == 0 and sz0 == 0
for q in range(15):
    assert rm15_dual_herald_accept(1 << q, 0)[0] is False
    assert rm15_dual_herald_accept(0, 1 << q)[0] is False
wt3_pass = sum(
    1 for a in range(15) for b in range(a + 1, 15) for c in range(b + 1, 15)
    if rm15_dual_herald_accept((1 << a) | (1 << b) | (1 << c), 0)[0]
)
assert wt3_pass == 35
""",
    })

    # ------------------------------------------------------------------
    # 3. Python: Multiplierless Z_8 reactive Clifford-S gate teleportation
    # ------------------------------------------------------------------
    py3_pos = """def z8_magic_teleport_step(target_k: int, meas_z: int) -> tuple[int, int, int]:
    k = target_k & 7
    mz = meas_z & 1
    raw_phase = ((8 - k) & 7) if mz == 1 else k
    clifford_fixup = ((k << 1) & 7) if mz == 1 else 0
    restored_phase = (raw_phase + clifford_fixup) & 7
    return raw_phase, clifford_fixup, restored_phase
"""
    py3_neg = """def z8_magic_teleport_step(target_k: int, meas_z: int) -> tuple[int, int, int]:
    k = target_k & 7
    mz = meas_z & 1
    raw_phase = ((8 - k) & 7) if mz == 1 else k
    clifford_fixup = (k & 7) if mz == 1 else 0
    restored_phase = (raw_phase + clifford_fixup) & 7
    return raw_phase, clifford_fixup, restored_phase
"""
    py3_view_a = py3_pos.replace("raw_phase", "post_meas_k").replace("clifford_fixup", "even_s_fix")
    specs.append({
        "task_id": "w17_py_03_z8_reactive_clifford_magic_teleport",
        "domain": "cat_circuits_z8",
        "language": "python",
        "prompt": (
            "Write `z8_magic_teleport_step(target_k, meas_z)` returning `(raw_phase, clifford_fixup, restored_phase)` "
            "modulo 8 for `CNOT(data -> magic)` + Z-basis measurement `meas_z` on `(|0> + exp(i*k*pi/4)|1>)/sqrt(2)`, "
            "using multiplierless reactive Clifford fixup `(2*k) mod 8 = (k << 1) & 7` when `meas_z == 1`."
        ),
        "chosen_code": py3_pos,
        "rejected_turn1_code": py3_neg,
        "view_a_prime_code": py3_view_a,
        "test_harness": """
for k in range(8):
    for mz in (0, 1):
        raw_p, fix_p, out_p = z8_magic_teleport_step(k, mz)
        assert (fix_p & 1) == 0
        assert out_p == k
assert z8_magic_teleport_step(1, 1) == (7, 2, 1)
""",
    })

    # ------------------------------------------------------------------
    # 4. Python: 4-lane bounded magic-state factory FIFO controller
    # ------------------------------------------------------------------
    py4_pos = """def step_magic_factory_fifo(cap: int, fifo_cnt: int, lane_accepts4: int, consume_req: bool) -> tuple[bool, int]:
    m = lane_accepts4 & 0xF
    acc = (m & 1) + ((m >> 1) & 1) + ((m >> 2) & 1) + ((m >> 3) & 1)
    grant = bool(consume_req) and (fifo_cnt > 0)
    after_pop = (fifo_cnt - 1) if grant else fifo_cnt
    next_cnt = min(cap, after_pop + acc)
    return grant, next_cnt
"""
    py4_neg = """def step_magic_factory_fifo(cap: int, fifo_cnt: int, lane_accepts4: int, consume_req: bool) -> tuple[bool, int]:
    m = lane_accepts4 & 0xF
    acc = (m & 1) + ((m >> 1) & 1) + ((m >> 2) & 1) + ((m >> 3) & 1)
    grant = bool(consume_req) and (fifo_cnt >= 0)
    after_pop = max(0, fifo_cnt - 1) if grant else fifo_cnt
    next_cnt = min(cap, after_pop + acc)
    return grant, next_cnt
"""
    py4_view_a = py4_pos.replace("after_pop", "post_drain").replace("next_cnt", "bounded_cnt")
    specs.append({
        "task_id": "w17_py_04_four_lane_magic_factory_fifo",
        "domain": "magic_factory_rtl",
        "language": "python",
        "prompt": (
            "Implement `step_magic_factory_fifo(cap, fifo_cnt, lane_accepts4, consume_req)` returning "
            "`(grant, next_cnt)` for a synchronous 4-lane magic-state factory buffer: grant iff "
            "`consume_req` and `fifo_cnt > 0` (before new arrivals), then saturate `after_pop + acc` at `cap`."
        ),
        "chosen_code": py4_pos,
        "rejected_turn1_code": py4_neg,
        "view_a_prime_code": py4_view_a,
        "test_harness": """
assert step_magic_factory_fifo(8, 0, 0b0101, True) == (False, 2)
assert step_magic_factory_fifo(8, 1, 0b0000, True) == (True, 0)
assert step_magic_factory_fifo(8, 7, 0b1111, True) == (True, 8)
assert step_magic_factory_fifo(8, 6, 0b1111, False) == (False, 8)
""",
    })

    # ------------------------------------------------------------------
    # 5. Python: Stim 3-round repetition-cat space-time detector circuit
    # ------------------------------------------------------------------
    py5_pos = """import stim

def build_spacetime_rep3_cat_circuit(p_data: float, p_meas: float) -> stim.Circuit:
    c = stim.Circuit()
    c.append("RX", [0, 2, 4])
    c.append("R", [1, 3])
    for r in range(3):
        c.append("Z_ERROR", [0, 2, 4], p_data)
        c.append("H", [1, 3])
        c.append("CX", [1, 0, 1, 2, 3, 2, 3, 4])
        c.append("H", [1, 3])
        c.append("X_ERROR", [1, 3], p_meas)
        c.append("MR", [1, 3])
        if r == 0:
            c.append("DETECTOR", [stim.target_rec(-2)])
            c.append("DETECTOR", [stim.target_rec(-1)])
        else:
            c.append("DETECTOR", [stim.target_rec(-2), stim.target_rec(-4)])
            c.append("DETECTOR", [stim.target_rec(-1), stim.target_rec(-3)])
    c.append("MX", [0, 2, 4])
    c.append("DETECTOR", [stim.target_rec(-3), stim.target_rec(-2), stim.target_rec(-5)])
    c.append("DETECTOR", [stim.target_rec(-2), stim.target_rec(-1), stim.target_rec(-4)])
    c.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 0)
    return c
"""
    py5_neg = """import stim

def build_spacetime_rep3_cat_circuit(p_data: float, p_meas: float) -> stim.Circuit:
    c = stim.Circuit()
    c.append("RX", [0, 2, 4])
    c.append("R", [1, 3])
    for r in range(3):
        c.append("Z_ERROR", [0, 2, 4], p_data)
        c.append("H", [1, 3])
        c.append("CX", [1, 0, 1, 2, 3, 2, 3, 4])
        c.append("H", [1, 3])
        c.append("X_ERROR", [1, 3], p_meas)
        c.append("MR", [1, 3])
        if r == 0:
            c.append("DETECTOR", [stim.target_rec(-2)])
            c.append("DETECTOR", [stim.target_rec(-1)])
        else:
            c.append("DETECTOR", [stim.target_rec(-2), stim.target_rec(-4)])
            c.append("DETECTOR", [stim.target_rec(-1), stim.target_rec(-3)])
    c.append("M", [0, 2, 4])
    c.append("DETECTOR", [stim.target_rec(-3), stim.target_rec(-2), stim.target_rec(-5)])
    c.append("DETECTOR", [stim.target_rec(-2), stim.target_rec(-1), stim.target_rec(-4)])
    c.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 0)
    return c
"""
    py5_view_a = _rename_lean4_vars(py5_pos, [("p_data", "pz_rate"), ("p_meas", "pm_rate")])
    specs.append({
        "task_id": "w17_py_05_stim_spacetime_rep3_cat_detectors",
        "domain": "stim_qec",
        "language": "python",
        "prompt": (
            "Write `build_spacetime_rep3_cat_circuit(p_data, p_meas)` returning a `stim.Circuit` on "
            "phase-flip repetition-cat data qubits `[0, 2, 4]` (`RX` init, `H + CX(anc->data) + H` X-checks "
            "on ancillas `[1, 3]`) over 3 rounds with time-like difference `DETECTOR`s (`rec(-2)^rec(-4)` "
            "and `rec(-1)^rec(-3)`), final `MX` boundary detectors (`8` total), and logical observable `rec(-1)`."
        ),
        "chosen_code": py5_pos,
        "rejected_turn1_code": py5_neg,
        "view_a_prime_code": py5_view_a,
        "test_harness": """
circ = build_spacetime_rep3_cat_circuit(0.0, 0.0)
assert circ.num_detectors == 8
assert circ.num_observables == 1
dem = circ.detector_error_model(decompose_errors=True)
sampler = circ.compile_detector_sampler()
dets, obs = sampler.sample(shots=64, separate_observables=True)
assert int(dets.sum()) == 0 and int(obs.sum()) == 0
noisy = build_spacetime_rep3_cat_circuit(0.01, 0.01)
assert len(noisy.detector_error_model(decompose_errors=True)) > 0
""",
    })

    # ------------------------------------------------------------------
    # 6. Python: Prompt-conditioned task-midpoint ker(V_0) domain centering
    # ------------------------------------------------------------------
    py6_pos = """import numpy as np

def fit_prompt_midpoint_baseline(psi_tasks: np.ndarray, x_pos: np.ndarray, x_neg: np.ndarray, ridge: float) -> np.ndarray:
    midpoints = 0.5 * (x_pos + x_neg)
    gram = (psi_tasks.T @ psi_tasks) + ridge * np.eye(psi_tasks.shape[1], dtype=float)
    rhs = psi_tasks.T @ midpoints
    return np.linalg.solve(gram, rhs)
"""
    py6_neg = """import numpy as np

def fit_prompt_midpoint_baseline(psi_tasks: np.ndarray, x_pos: np.ndarray, x_neg: np.ndarray, ridge: float) -> np.ndarray:
    midpoints = 0.5 * (x_pos - x_neg)
    gram = (psi_tasks.T @ psi_tasks) + ridge * np.eye(psi_tasks.shape[1], dtype=float)
    rhs = psi_tasks.T @ midpoints
    return np.linalg.solve(gram, rhs)
"""
    py6_view_a = py6_pos.replace("midpoints", "task_centers").replace("gram", "reg_gram")
    specs.append({
        "task_id": "w17_py_06_jepa_prompt_midpoint_domain_centering",
        "domain": "jepa_ker_v0",
        "language": "python",
        "prompt": (
            "Write `fit_prompt_midpoint_baseline(psi_tasks, x_pos, x_neg, ridge)` solving the ridge regression "
            "`(Psi^T Psi + ridge * I)^{-1} Psi^T M` that predicts the label-neutral task midpoint "
            "`M = 0.5 * (x_pos + x_neg)` from prompt-domain indicators `psi_tasks`."
        ),
        "chosen_code": py6_pos,
        "rejected_turn1_code": py6_neg,
        "view_a_prime_code": py6_view_a,
        "test_harness": """
import numpy as np
psi = np.array([[1.0, 0.0], [1.0, 0.0], [0.0, 1.0], [0.0, 1.0]], dtype=float)
xp = np.array([[1.2, 0.4], [1.2, 0.4], [-0.2, 0.9], [-0.2, 0.9]], dtype=float)
xn = np.array([[0.8, 0.0], [0.8, 0.0], [-0.6, 0.5], [-0.6, 0.5]], dtype=float)
m_hat = fit_prompt_midpoint_baseline(psi, xp, xn, ridge=1e-6)
pred = psi @ m_hat
assert np.allclose(pred[0], [1.0, 0.2], atol=1e-4)
assert np.allclose(pred[2], [-0.4, 0.7], atol=1e-4)
""",
    })

    # ------------------------------------------------------------------
    # 7. Lean 4 (0 Classical.choice): Boolean 3-round space-time majority absorption
    # ------------------------------------------------------------------
    ln1_pos = """def maj3Bit (a b c : Bool) : Bool :=
  (a && b) || (a && c) || (b && c)

theorem maj3Bit_absorbs_middle_burst (s m : Bool) :
    maj3Bit s (xor s m) s = s := by
  cases s <;> cases m <;> rfl
"""
    ln1_neg = """def maj3Bit (a b c : Bool) : Bool :=
  (a && b) || (a && !c) || (b && c)

theorem maj3Bit_absorbs_middle_burst (s m : Bool) :
    maj3Bit s (xor s m) s = s := by
  cases s <;> cases m <;> rfl
"""
    ln1_view_a = _rename_lean4_vars(ln1_pos, [("s", "sTrue"), ("m", "mNoise")])
    specs.append({
        "task_id": "w17_lean4_01_spacetime_maj3_middle_burst",
        "domain": "lean4_spacetime_qec",
        "language": "lean4",
        "prompt": (
            "In Mathlib-free Lean 4 (`0 Classical.choice`), define `maj3Bit (a b c : Bool) : Bool` as "
            "`(a && b) || (a && c) || (b && c)` and prove `maj3Bit_absorbs_middle_burst`: "
            "`maj3Bit s (xor s m) s = s` for all `s m : Bool`."
        ),
        "required_theorems": ["maj3Bit_absorbs_middle_burst"],
        "extra_harness_lean": "example : maj3Bit false true false = false := rfl\n",
        "chosen_code": ln1_pos,
        "rejected_turn1_code": ln1_neg,
        "view_a_prime_code": ln1_view_a,
    })

    # ------------------------------------------------------------------
    # 8. Lean 4 (0 Classical.choice): Clean-data 3-round readout burst zero output
    # ------------------------------------------------------------------
    ln2_pos = """def maj3CleanWindow (m : Bool) (r : Fin 3) : Bool :=
  match r.val with
  | 0 => (m && false) || (m && false) || (false && false)
  | 1 => (false && m) || (false && false) || (m && false)
  | _ => (false && false) || (false && m) || (false && m)

theorem clean_window_zero_on_all_rounds :
    ∀ (m : Bool) (r : Fin 3), maj3CleanWindow m r = false := by
  decide
"""
    ln2_neg = """def maj3CleanWindow (m : Bool) (r : Fin 3) : Bool :=
  match r.val with
  | 0 => (m && false) || (m && false) || (false && false)
  | 1 => (false && m) || (false || m) || (m && false)
  | _ => (false && false) || (false && m) || (false && m)

theorem clean_window_zero_on_all_rounds :
    ∀ (m : Bool) (r : Fin 3), maj3CleanWindow m r = false := by
  decide
"""
    ln2_view_a = _rename_lean4_vars(ln2_pos, [("m", "mBit"), ("r", "rIdx")])
    specs.append({
        "task_id": "w17_lean4_02_clean_spacetime_window_zero",
        "domain": "lean4_spacetime_qec",
        "language": "lean4",
        "prompt": (
            "In Mathlib-free Lean 4 (`0 Classical.choice`), define `maj3CleanWindow (m : Bool) (r : Fin 3) : Bool` "
            "evaluating 3-round majority when only round `r` has ancilla readout bit `m` on clean data (`false`), "
            "and prove `clean_window_zero_on_all_rounds`: `∀ (m : Bool) (r : Fin 3), maj3CleanWindow m r = false`."
        ),
        "required_theorems": ["clean_window_zero_on_all_rounds"],
        "extra_harness_lean": "example : maj3CleanWindow true ⟨1, by decide⟩ = false := rfl\n",
        "chosen_code": ln2_pos,
        "rejected_turn1_code": ln2_neg,
        "view_a_prime_code": ln2_view_a,
    })

    # ------------------------------------------------------------------
    # 9. Lean 4 (0 Classical.choice): [[15, 1, 3]] 4-bit H_X weight-2 Z-fault rejection
    # ------------------------------------------------------------------
    ln3_pos = """def rm15ColX4 (j : Fin 15) : Nat :=
  j.val + 1

theorem rm15_hx_distinct_nonzero_all_pairs :
    ∀ i j : Fin 15, i.val < j.val → Nat.xor (rm15ColX4 i) (rm15ColX4 j) ≠ 0 := by
  decide
"""
    ln3_neg = """def rm15ColX4 (j : Fin 15) : Nat :=
  j.val % 8

theorem rm15_hx_distinct_nonzero_all_pairs :
    ∀ i j : Fin 15, i.val < j.val → Nat.xor (rm15ColX4 i) (rm15ColX4 j) ≠ 0 := by
  decide
"""
    ln3_view_a = _rename_lean4_vars(ln3_pos, [("i", "qA"), ("j", "qB")])
    specs.append({
        "task_id": "w17_lean4_03_rm15_hx_all_105_pairs_nonzero",
        "domain": "lean4_magic_distillation",
        "language": "lean4",
        "prompt": (
            "In Mathlib-free Lean 4 (`0 Classical.choice`), define `rm15ColX4 (j : Fin 15) : Nat := j.val + 1` "
            "and prove `rm15_hx_distinct_nonzero_all_pairs`: for all `i j : Fin 15` with `i.val < j.val`, "
            "`Nat.xor (rm15ColX4 i) (rm15ColX4 j) ≠ 0`."
        ),
        "required_theorems": ["rm15_hx_distinct_nonzero_all_pairs"],
        "extra_harness_lean": "example : rm15ColX4 ⟨14, by decide⟩ = 15 := rfl\n",
        "chosen_code": ln3_pos,
        "rejected_turn1_code": ln3_neg,
        "view_a_prime_code": ln3_view_a,
    })

    # ------------------------------------------------------------------
    # 10. Lean 4 (0 Classical.choice): Reactive Z_8 Clifford-S teleportation exactness
    # ------------------------------------------------------------------
    ln4_pos = """def rawPhaseZ8 (k : Fin 8) (mZ : Bool) : Nat :=
  if mZ then (8 - k.val) % 8 else k.val

def cliffordFixZ8 (k : Fin 8) (mZ : Bool) : Nat :=
  if mZ then (2 * k.val) % 8 else 0

theorem z8_reactive_teleport_restores_all :
    ∀ (k : Fin 8) (mZ : Bool), (rawPhaseZ8 k mZ + cliffordFixZ8 k mZ) % 8 = k.val := by
  decide
"""
    ln4_neg = """def rawPhaseZ8 (k : Fin 8) (mZ : Bool) : Nat :=
  if mZ then (8 - k.val) % 8 else k.val

def cliffordFixZ8 (k : Fin 8) (mZ : Bool) : Nat :=
  if mZ then (3 * k.val) % 8 else 0

theorem z8_reactive_teleport_restores_all :
    ∀ (k : Fin 8) (mZ : Bool), (rawPhaseZ8 k mZ + cliffordFixZ8 k mZ) % 8 = k.val := by
  decide
"""
    ln4_view_a = _rename_lean4_vars(ln4_pos, [("k", "angK"), ("mZ", "measBit")])
    specs.append({
        "task_id": "w17_lean4_04_z8_reactive_clifford_teleport",
        "domain": "lean4_magic_distillation",
        "language": "lean4",
        "prompt": (
            "In Mathlib-free Lean 4 (`0 Classical.choice`), define `rawPhaseZ8` (`(8 - k.val) % 8` on `mZ = true`, "
            "else `k.val`) and `cliffordFixZ8` (`(2 * k.val) % 8` on `mZ = true`, else `0`), and prove "
            "`z8_reactive_teleport_restores_all`: `∀ (k : Fin 8) (mZ : Bool), (rawPhaseZ8 k mZ + cliffordFixZ8 k mZ) % 8 = k.val`."
        ),
        "required_theorems": ["z8_reactive_teleport_restores_all"],
        "extra_harness_lean": "example : cliffordFixZ8 ⟨1, by decide⟩ true = 2 := rfl\n",
        "chosen_code": ln4_pos,
        "rejected_turn1_code": ln4_neg,
        "view_a_prime_code": ln4_view_a,
    })

    # ------------------------------------------------------------------
    # 11. Lean 4 (0 Classical.choice): Bounded 4-lane magic-state FIFO safety
    # ------------------------------------------------------------------
    ln5_pos = """def fifoGrant (cnt : Nat) (req : Bool) : Bool :=
  req && !(cnt == 0)

def fifoStep8 (cnt acc : Nat) (req : Bool) : Nat :=
  let pop := if fifoGrant cnt req then 1 else 0
  Nat.min 8 ((cnt - pop) + acc)

theorem fifoStep8_safe_and_bounded :
    ∀ (c : Fin 9) (a : Fin 5) (req : Bool),
      fifoStep8 c.val a.val req ≤ 8 ∧ (fifoGrant c.val req = true → 1 ≤ c.val) := by
  decide
"""
    ln5_neg = """def fifoGrant (cnt : Nat) (req : Bool) : Bool :=
  req || !(cnt == 0)

def fifoStep8 (cnt acc : Nat) (req : Bool) : Nat :=
  let pop := if fifoGrant cnt req then 1 else 0
  Nat.min 8 ((cnt - pop) + acc)

theorem fifoStep8_safe_and_bounded :
    ∀ (c : Fin 9) (a : Fin 5) (req : Bool),
      fifoStep8 c.val a.val req ≤ 8 ∧ (fifoGrant c.val req = true → 1 ≤ c.val) := by
  decide
"""
    ln5_view_a = _rename_lean4_vars(ln5_pos, [("cnt", "occ"), ("req", "cReq")])
    specs.append({
        "task_id": "w17_lean4_05_magic_fifo_bounded_non_underflow",
        "domain": "lean4_magic_factory_rtl",
        "language": "lean4",
        "prompt": (
            "In Mathlib-free Lean 4 (`0 Classical.choice`), define `fifoGrant (cnt : Nat) (req : Bool)` "
            "(`req && !(cnt == 0)`) and `fifoStep8 (cnt acc : Nat) (req : Bool)` capped at `8`, and prove "
            "`fifoStep8_safe_and_bounded` across all `c : Fin 9`, `a : Fin 5`, and `req : Bool`."
        ),
        "required_theorems": ["fifoStep8_safe_and_bounded"],
        "extra_harness_lean": "example : fifoGrant 0 true = false := rfl\n",
        "chosen_code": ln5_pos,
        "rejected_turn1_code": ln5_neg,
        "view_a_prime_code": ln5_view_a,
    })

    # ------------------------------------------------------------------
    # 12. Lean 4 (0 Classical.choice): Architectural bubble invariance in RTL state step
    # ------------------------------------------------------------------
    ln6_pos = """structure MiniArch where
  h1 : UInt32
  h2 : UInt32
  fifo : Nat
  deriving DecidableEq, Repr

def stepMiniArch (st : MiniArch) (inValid : Bool) (syn : UInt32) (fNext : Nat) : MiniArch :=
  if inValid then { h1 := syn, h2 := st.h1, fifo := fNext } else st

theorem stepMiniArch_bubble_invariant (st : MiniArch) (syn : UInt32) (fNext : Nat) :
    stepMiniArch st false syn fNext = st :=
  rfl
"""
    ln6_neg = """structure MiniArch where
  h1 : UInt32
  h2 : UInt32
  fifo : Nat
  deriving DecidableEq, Repr

def stepMiniArch (st : MiniArch) (inValid : Bool) (syn : UInt32) (fNext : Nat) : MiniArch :=
  if inValid then { h1 := syn, h2 := st.h1, fifo := fNext } else { st with h1 := 0 }

theorem stepMiniArch_bubble_invariant (st : MiniArch) (syn : UInt32) (fNext : Nat) :
    stepMiniArch st false syn fNext = st :=
  rfl
"""
    ln6_view_a = _rename_lean4_vars(ln6_pos, [("st", "archSt"), ("syn", "measSyn")])
    specs.append({
        "task_id": "w17_lean4_06_rtl_bubble_arch_invariance",
        "domain": "lean4_spacetime_rtl",
        "language": "lean4",
        "prompt": (
            "In Mathlib-free Lean 4 (`0 Classical.choice`), define `MiniArch` (`h1 h2 : UInt32`, `fifo : Nat`) "
            "and `stepMiniArch (st : MiniArch) (inValid : Bool) (syn : UInt32) (fNext : Nat)` updating state iff "
            "`inValid = true`, and prove `stepMiniArch_bubble_invariant`: `stepMiniArch st false syn fNext = st`."
        ),
        "required_theorems": ["stepMiniArch_bubble_invariant"],
        "extra_harness_lean": "example (s : MiniArch) : (stepMiniArch s true 7 3).h1 = 7 := rfl\n",
        "chosen_code": ln6_pos,
        "rejected_turn1_code": ln6_neg,
        "view_a_prime_code": ln6_view_a,
    })

    return specs


def audit_wave17_disjointness_and_length(specs: list[dict[str, Any]]) -> dict[str, Any]:
    q1_all = json.loads((TASKS_DIR / "amendment_q1_tasks.json").read_text(encoding="utf-8"))
    ood_all = json.loads(OOD_W5_CATALOG_PATH.read_text(encoding="utf-8"))

    q1_held = [t for t in q1_all if t["split"] in ("validation", "test_ext")]
    q1_prompts = [t["prompt"] for t in q1_held]
    q1_codes = [t["reference_code"] for t in q1_held]

    ood_prompts = [t["prompt"] for t in ood_all]
    ood_codes = [t["reference_code"] for t in ood_all]

    hist_prompts = [t["prompt"] for t in HISTORICAL_HIVEMIND_HELD_OUT_TEST_TASKS]
    hist_codes = [t["reference_code"] for t in HISTORICAL_HIVEMIND_HELD_OUT_TEST_TASKS]

    prior_prompts: list[str] = []
    prior_codes: list[str] = []
    for sname in PRIOR_8_SHARDS:
        spath = SHARDS_DIR / sname
        assert verify_sealed_shard_integrity(spath) is True
        for ln in spath.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            prior_prompts.append(r["prompt"])
            prior_codes.append(r.get("chosen_code") or r.get("turn2_verified_code") or "")

    max_q1 = 0.0
    max_ood = 0.0
    max_hist = 0.0
    max_prior = 0.0

    def _max_vs_list(txt: str, corpus: list[str]) -> float:
        return max((_max_dual_difflib_similarity(txt, ref) for ref in corpus), default=0.0)

    for sp in specs:
        p, c = sp["prompt"], sp["chosen_code"]
        max_q1 = max(max_q1, _max_vs_list(p, q1_prompts), _max_vs_list(c, q1_codes))
        max_ood = max(max_ood, _max_vs_list(p, ood_prompts), _max_vs_list(c, ood_codes))
        max_hist = max(max_hist, _max_vs_list(p, hist_prompts), _max_vs_list(c, hist_codes))
        max_prior = max(max_prior, _max_vs_list(p, prior_prompts), _max_vs_list(c, prior_codes))

    max_overall = round(max(max_q1, max_ood, max_hist, max_prior), 4)
    if max_overall >= MAX_ALLOWED_SIMILARITY:
        raise LeakageViolation(
            f"Wave 17 shard similarity {max_overall:.4f} >= {MAX_ALLOWED_SIMILARITY} "
            f"(q1={max_q1:.4f}, ood={max_ood:.4f}, hist={max_hist:.4f}, prior={max_prior:.4f})"
        )

    pos_codes = [s["chosen_code"] for s in specs]
    neg_codes = [s["rejected_turn1_code"] for s in specs]
    len_audit = audit_code_length_confounding(pos_codes + neg_codes, [1] * len(specs) + [0] * len(specs))
    if not len_audit["length_deconfounded"]:
        raise RuntimeError(f"Wave 17 shard length confounding audit failed: {len_audit}")

    return {
        "max_similarity_vs_q1_heldout": round(max_q1, 4),
        "max_similarity_vs_ood_w5": round(max_ood, 4),
        "max_similarity_vs_historical_test": round(max_hist, 4),
        "max_similarity_vs_prior_8_shards": round(max_prior, 4),
        "max_similarity_overall": max_overall,
        "threshold": MAX_ALLOWED_SIMILARITY,
        "length_deconfounding_audit": len_audit,
    }


def build_and_seal_wave17_spacetime_magic_jepa_shard() -> dict[str, Any]:
    enforce_cpu_only_environment()
    specs = build_wave17_spacetime_magic_jepa_specs()
    hygiene = audit_wave17_disjointness_and_length(specs)

    shard_path = SHARDS_DIR / SHARD_FILENAME
    receipt_path = SHARDS_DIR / f"{SHARD_FILENAME}.sha256.json"

    records: list[dict[str, Any]] = []
    category_histogram: dict[str, int] = {}
    python_count = 0
    lean4_count = 0

    for task in specs:
        tid = task["task_id"]
        lang = task["language"]
        if lang == "python":
            python_count += 1
            t_obj = {
                "task_id": tid,
                "domain": task["domain"],
                "prompt": task["prompt"],
                "test_harness": task["test_harness"],
            }
            t1_res = verify_q1_task_subprocess(t_obj, task["rejected_turn1_code"])
            if t1_res["passed"]:
                raise RuntimeError(f"NC-W17-SHARD VIOLATION: Python Turn-1 candidate passed on {tid}!")
            cat = str(t1_res["diagnostic_category"])
            category_histogram[cat] = category_histogram.get(cat, 0) + 1
            repair_prompt = build_turn2_repair_prompt(task["prompt"], task["rejected_turn1_code"], t1_res)

            t2_res = verify_q1_task_subprocess(t_obj, task["chosen_code"])
            if not t2_res["passed"]:
                raise RuntimeError(f"Wave 17 Python Turn-2 chosen_code failed on {tid}: {t2_res}")

            sym_res = verify_q1_task_subprocess(t_obj, task["view_a_prime_code"])
            if not sym_res["passed"]:
                raise RuntimeError(f"Wave 17 Python View A' failed on {tid}: {sym_res}")

            records.append({
                "task_id": tid,
                "domain": task["domain"],
                "language": "python",
                "split": "train",
                "wave": "wave17_spacetime_magic_rtl_and_jepa",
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
            req_thms = list(task["required_theorems"])
            harness = str(task.get("extra_harness_lean", ""))
            t1_res = verify_lean4_quantum_candidate(
                task["rejected_turn1_code"],
                req_thms,
                extra_harness_lean=harness,
                forbid_classical_choice=True,
            )
            if t1_res["passed"]:
                raise RuntimeError(f"NC-W17-SHARD VIOLATION: Lean 4 Turn-1 candidate passed on {tid}!")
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
                raise RuntimeError(f"Wave 17 Lean 4 Turn-2 chosen_code failed on {tid}: {t2_res}")

            sym_res = verify_lean4_quantum_candidate(
                task["view_a_prime_code"],
                req_thms,
                extra_harness_lean=harness,
                forbid_classical_choice=True,
            )
            if not sym_res["passed"] or not sym_res["classical_choice_free"]:
                raise RuntimeError(f"Wave 17 Lean 4 View A' failed on {tid}: {sym_res}")

            records.append({
                "task_id": tid,
                "domain": task["domain"],
                "language": "lean4",
                "split": "train",
                "wave": "wave17_spacetime_magic_rtl_and_jepa",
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
        raise RuntimeError("Forbidden lexical string detected in serialized Wave 17 JSONL shard!")

    shard_sha = hashlib.sha256(jsonl_bytes).hexdigest()
    shard_path.write_bytes(jsonl_bytes)

    receipt = {
        "experiment_id": "QC-W17-SPACETIME-MAGIC-RTL-PROMPT-JEPA-V23",
        "milestone": "Q3-16",
        "shard_file": shard_path.name,
        "shard_sha256": shard_sha,
        "wave": "wave17_spacetime_magic_rtl_and_jepa",
        "python_tasks_count": python_count,
        "lean4_constructive_tasks_count": lean4_count,
        "preserves_all_8_prior_shards_untouched": True,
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
    rec = build_and_seal_wave17_spacetime_magic_jepa_shard()
    print(
        f"Sealed Wave 17 shard {rec['shard_file']} ({rec['sealed_records_count']} triples = "
        f"{rec['python_tasks_count']} Python + {rec['lean4_constructive_tasks_count']} Lean 4) | "
        f"SHA-256: {rec['shard_sha256'][:16]} | "
        f"max_difflib={rec['leakage_audit']['max_similarity_overall']} | "
        f"AUROC(char)={rec['leakage_audit']['length_deconfounding_audit']['auroc_char_length']:.4f} | "
        f"AUROC(line)={rec['leakage_audit']['length_deconfounding_audit']['auroc_line_count']:.4f}"
    )
