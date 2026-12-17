#!/usr/bin/env python3
"""Additive Wave-15 CPU 2-Turn Hybrid Shard Builder (`QC-W15-ELEVATOR-BURST-BILINGUAL-V21` / `Q3-14`).

Preserves all 6 prior sealed shards (`q1_cpu_bootstrap_shard.jsonl`, `wave3_*`, `wave4_*`,
`wave10_*`, `wave12_*`, `wave13_*`) and held-out catalogs (`amendment_q1_tasks.json`,
`ood_w5_tasks.json`) byte-for-byte untouched (`AGENTS.md` Rule 5), while generating the
7th SHA-256-sealed 2-turn shard (`12` tasks = `6` Python + `6` constructive Mathlib-free
Lean 4.34.1 with `0 Classical.choice`), advancing the `JEPA-QuantumLM` `ker(V_0)` corpus
from `88` to **`100` verified 2-turn triples across `7` shards**:
  `shards/wave15_elevator_burst_and_cat_ft_2turn_cpu.jsonl`
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import sys
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from build_amendment_q1_tasks import TASKS_DIR, verify_q1_task_subprocess  # noqa: E402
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


SHARD_FILENAME = "wave15_elevator_burst_and_cat_ft_2turn_cpu.jsonl"


def build_wave15_elevator_burst_specs() -> list[dict[str, Any]]:
    """Build 12 length-deconfounded Wave-15 specs (`6` Python + `6` constructive Lean 4.34.1)."""
    specs: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    # 1. Python: Concatenated CSS Elevator Kronecker stabilizer matrices
    # ------------------------------------------------------------------
    py1_pos = """import numpy as np

def build_elevator_css_checks(h_in: np.ndarray, g_z_in: np.ndarray, h_out: np.ndarray) -> dict:
    n_out = h_out.shape[1]
    h_x_cat = np.kron(np.eye(n_out, dtype=np.uint8), h_in.astype(np.uint8)) & 1
    h_z_elev = np.kron(h_out.astype(np.uint8), g_z_in.astype(np.uint8)) & 1
    comm = (h_x_cat @ h_z_elev.T) & 1
    return {
        "n_total": int(h_x_cat.shape[1]),
        "nx_rows": int(h_x_cat.shape[0]),
        "nz_rows": int(h_z_elev.shape[0]),
        "anticommuting": int(np.count_nonzero(comm)),
    }
"""
    py1_neg = """import numpy as np

def build_elevator_css_checks(h_in: np.ndarray, g_z_in: np.ndarray, h_out: np.ndarray) -> dict:
    n_out = h_out.shape[1]
    # Bug: tensors outer check with inner X-check h_in instead of inner logical-Z basis g_z_in
    h_x_cat = np.kron(np.eye(n_out, dtype=np.uint8), h_in.astype(np.uint8)) & 1
    h_z_elev = np.kron(h_out.astype(np.uint8), h_in.astype(np.uint8)) & 1
    comm = (h_x_cat @ h_z_elev.T) & 1
    return {
        "n_total": int(h_x_cat.shape[1]),
        "nx_rows": int(h_x_cat.shape[0]),
        "nz_rows": int(h_z_elev.shape[0]),
        "anticommuting": int(np.count_nonzero(comm)),
    }
"""
    py1_view = _rename_lean4_vars(py1_pos, [("n_out", "m_tiles"), ("comm", "symp_prod")])
    specs.append(
        {
            "task_id": "w15_py_01_elevator_css_kronecker_commutator",
            "domain": "qec_elevator_ldpc_cat",
            "language": "python",
            "prompt": (
                "Implement `build_elevator_css_checks(h_in, g_z_in, h_out)` returning a dict with "
                "`n_total`, `nx_rows`, `nz_rows`, and `anticommuting` for concatenated inner X-checks "
                "`I_{n_out} (x) h_in` and outer Elevator Z-checks `h_out (x) g_z_in` over GF(2)."
            ),
            "test_harness": """import numpy as np
h_in = np.array([[1, 1, 1, 1, 0, 0], [0, 0, 1, 1, 1, 1]], dtype=np.uint8)
g_z = np.array([[1, 1, 0, 0, 0, 0], [0, 0, 0, 0, 1, 1], [0, 1, 1, 0, 1, 0], [1, 0, 0, 1, 0, 1]], dtype=np.uint8)
h_out = np.array([[1, 1, 0], [0, 1, 1]], dtype=np.uint8)
res = build_elevator_css_checks(h_in, g_z, h_out)
assert res == {"n_total": 18, "nx_rows": 6, "nz_rows": 8, "anticommuting": 0}, res
""",
            "rejected_turn1_code": py1_neg,
            "chosen_code": py1_pos,
            "view_a_prime_code": py1_view,
        }
    )

    # ------------------------------------------------------------------
    # 2. Python: 2D 4-color wafer burst router vs 2x2 cosmic-ray patch
    # ------------------------------------------------------------------
    py2_pos = """def audit_wafer_4color_2x2_bursts(height: int, width: int) -> dict:
    max_per_color = 0
    burst_count = 0
    for r0 in range(height - 1):
        for c0 in range(width - 1):
            burst_count += 1
            counts = [0, 0, 0, 0]
            for dr in (0, 1):
                for dc in (0, 1):
                    col = 2 * ((r0 + dr) & 1) + ((c0 + dc) & 1)
                    counts[col] += 1
            max_per_color = max(max_per_color, max(counts))
    return {"bursts": burst_count, "max_hits_same_color": max_per_color}
"""
    py2_neg = """def audit_wafer_4color_2x2_bursts(height: int, width: int) -> dict:
    max_per_color = 0
    burst_count = 0
    for r0 in range(height - 1):
        for c0 in range(width - 1):
            burst_count += 1
            counts = [0, 0, 0, 0]
            for dr in (0, 1):
                for dc in (0, 1):
                    col = ((r0 + dr) + (c0 + dc)) % 4
                    counts[col] += 1
            max_per_color = max(max_per_color, max(counts))
    return {"bursts": burst_count, "max_hits_same_color": max_per_color}
"""
    py2_view = py2_pos.replace("r0", "row0").replace("c0", "col0").replace("counts", "hist")
    specs.append(
        {
            "task_id": "w15_py_02_wafer_4color_2x2_burst_router",
            "domain": "wafer_cosmic_burst_interleaving",
            "language": "python",
            "prompt": (
                "Write `audit_wafer_4color_2x2_bursts(height, width)` assigning each 2D wafer site `(r, c)` "
                "to its 4-color checkerboard coset in `{0,1,2,3}` so every contiguous `2x2` cosmic-ray burst "
                "hits each color once, returning `{'bursts': ..., 'max_hits_same_color': ...}`."
            ),
            "test_harness": """out = audit_wafer_4color_2x2_bursts(6, 13)
assert out == {"bursts": 60, "max_hits_same_color": 1}, out
""",
            "rejected_turn1_code": py2_neg,
            "chosen_code": py2_pos,
            "view_a_prime_code": py2_view,
        }
    )

    # ------------------------------------------------------------------
    # 3. Python: Fractal logical-Z weight amplification & Rep_3 Elevator
    # ------------------------------------------------------------------
    py3_pos = """def elevator_rep3_lane_error_rates(p_x_phys: float, z_support_weight: int) -> tuple[float, float]:
    if not (0.0 <= p_x_phys <= 0.5) or z_support_weight < 1:
        raise ValueError("Invalid physical bit-flip rate or logical-Z weight")
    q_tile = 0.5 * (1.0 - (1.0 - 2.0 * p_x_phys) ** z_support_weight)
    q_elev = 3.0 * (q_tile ** 2) * (1.0 - q_tile) + (q_tile ** 3)
    return (q_tile, q_elev)
"""
    py3_neg = """def elevator_rep3_lane_error_rates(p_x_phys: float, z_support_weight: int) -> tuple[float, float]:
    if not (0.0 <= p_x_phys <= 0.5) or z_support_weight < 1:
        raise ValueError("Invalid physical bit-flip rate or logical-Z weight")
    # Bug: forgets weight-w odd-parity amplification on the inner logical-Z support
    q_tile = float(p_x_phys)
    q_elev = 3.0 * (q_tile ** 2) * (1.0 - q_tile) + (q_tile ** 3)
    return (q_tile, q_elev)
"""
    py3_view = py3_pos.replace("q_tile", "p_inner").replace("q_elev", "p_outer")
    specs.append(
        {
            "task_id": "w15_py_03_fractal_logical_z_weight_bitflip_rate",
            "domain": "qec_elevator_ldpc_cat",
            "language": "python",
            "prompt": (
                "Implement `elevator_rep3_lane_error_rates(p_x_phys, z_support_weight)` returning "
                "`(q_tile, q_elev)` where `q_tile` is the exact probability of an odd number of i.i.d. "
                "`p_x_phys` bit-flips on a weight-`z_support_weight` logical-Z operator and `q_elev` "
                "is the 3-tile `Rep_3` Elevator majority failure probability."
            ),
            "test_harness": """qt, qe = elevator_rep3_lane_error_rates(1e-4, 15)
assert abs(qt - 0.5 * (1.0 - (1.0 - 2e-4) ** 15)) < 1e-15
assert abs(qe - (3 * qt * qt * (1 - qt) + qt ** 3)) < 1e-18
assert qt / qe > 220.0
""",
            "rejected_turn1_code": py3_neg,
            "chosen_code": py3_pos,
            "view_a_prime_code": py3_view,
        }
    )

    # ------------------------------------------------------------------
    # 4. Python: Inner-to-outer Pauli-frame feed-forward tracker
    # ------------------------------------------------------------------
    py4_pos = """import numpy as np

def track_concatenated_pauli_frame(
    g_z_in: np.ndarray, inner_corrections: np.ndarray, raw_outer_obs: np.ndarray, init_frame: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    delta_logical = (inner_corrections.astype(np.uint8) @ g_z_in.T.astype(np.uint8)) & 1
    updated_frame = init_frame.astype(np.uint8) ^ delta_logical
    decoded_logical = raw_outer_obs.astype(np.uint8) ^ updated_frame
    return updated_frame, decoded_logical
"""
    py4_neg = """import numpy as np

def track_concatenated_pauli_frame(
    g_z_in: np.ndarray, inner_corrections: np.ndarray, raw_outer_obs: np.ndarray, init_frame: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    delta_logical = (inner_corrections.astype(np.uint8) @ g_z_in.T.astype(np.uint8)) & 1
    updated_frame = init_frame.astype(np.uint8)
    decoded_logical = (raw_outer_obs.astype(np.uint8) ^ updated_frame) & (1 ^ delta_logical)
    return updated_frame, decoded_logical
"""
    py4_view = py4_pos.replace("delta_logical", "parity_shift").replace("updated_frame", "next_frame")
    specs.append(
        {
            "task_id": "w15_py_04_pauli_frame_inner_outer_feedforward",
            "domain": "qec_pauli_frame_feedforward",
            "language": "python",
            "prompt": (
                "Implement `track_concatenated_pauli_frame(g_z_in, inner_corrections, raw_outer_obs, init_frame)` "
                "computing `delta = (inner_corrections @ g_z_in.T) mod 2`, folding `delta` into `updated_frame = "
                "init_frame ^ delta`, and returning `(updated_frame, raw_outer_obs ^ updated_frame)`."
            ),
            "test_harness": """import numpy as np
gz = np.array([[1, 1, 0, 1], [0, 1, 1, 1]], dtype=np.uint8)
corr = np.array([[1, 0, 0, 0], [0, 1, 1, 0]], dtype=np.uint8)
f0 = np.array([[1, 0], [0, 1]], dtype=np.uint8)
true_msg = np.array([[0, 1], [1, 1]], dtype=np.uint8)
raw = true_msg ^ f0 ^ ((corr @ gz.T) & 1)
uf, dec = track_concatenated_pauli_frame(gz, corr, raw, f0)
assert np.array_equal(dec, true_msg), dec
assert np.array_equal(uf, f0 ^ ((corr @ gz.T) & 1)), uf
""",
            "rejected_turn1_code": py4_neg,
            "chosen_code": py4_pos,
            "view_a_prime_code": py4_view,
        }
    )

    # ------------------------------------------------------------------
    # 5. Python: Rate-1/2 H_8=[8,4,4] erasure-assisted outer Elevator
    # ------------------------------------------------------------------
    py5_pos = """import numpy as np

H8_CHECK = np.array([
    [1, 0, 0, 0, 0, 1, 1, 1],
    [0, 1, 0, 0, 1, 0, 1, 1],
    [0, 0, 1, 0, 1, 1, 0, 1],
    [0, 0, 0, 1, 1, 1, 1, 0],
], dtype=np.uint8)

def recover_h8_erased_tiles(received_8: np.ndarray, erased_indices: list[int]) -> np.ndarray:
    assert len(erased_indices) <= 3
    vec = received_8.copy().astype(np.uint8)
    vec[erased_indices] = 0
    rhs = (H8_CHECK @ vec) & 1
    if not erased_indices:
        return vec
    sub = H8_CHECK[:, erased_indices].copy()
    m = len(erased_indices)
    for mask in range(1 << m):
        cand = np.array([(mask >> j) & 1 for j in range(m)], dtype=np.uint8)
        if np.array_equal((sub @ cand) & 1, rhs):
            vec[erased_indices] = cand
            return vec
    raise ValueError("Unrecoverable erasure pattern")
"""
    py5_neg = """import numpy as np

H8_CHECK = np.array([
    [1, 0, 0, 0, 0, 1, 1, 1],
    [0, 1, 0, 0, 1, 0, 1, 1],
    [0, 0, 1, 0, 1, 1, 0, 1],
    [0, 0, 0, 1, 1, 1, 1, 0],
], dtype=np.uint8)

def recover_h8_erased_tiles(received_8: np.ndarray, erased_indices: list[int]) -> np.ndarray:
    assert len(erased_indices) <= 3
    vec = received_8.copy().astype(np.uint8)
    # Bug: computes syndrome rhs BEFORE zeroing out arbitrary garbage on erased_indices
    rhs = (H8_CHECK @ vec) & 1
    if not erased_indices:
        return vec
    sub = H8_CHECK[:, erased_indices].copy()
    m = len(erased_indices)
    for mask in range(1 << m):
        cand = np.array([(mask >> j) & 1 for j in range(m)], dtype=np.uint8)
        if np.array_equal((sub @ cand) & 1, rhs):
            vec[erased_indices] = cand
            return vec
    raise ValueError("Unrecoverable erasure pattern")
"""
    py5_view = py5_pos.replace("erased_indices", "erased_cols").replace("cand", "trial_bits")
    specs.append(
        {
            "task_id": "w15_py_05_h8_erasure_assisted_outer_elevator",
            "domain": "astrolabe_h8_soft_erasure",
            "language": "python",
            "prompt": (
                "Implement `recover_h8_erased_tiles(received_8, erased_indices)` using the systematic "
                "`H_8 = [I_4 | J_4 - I_4]` parity-check matrix to uniquely reconstruct up to `3` erased "
                "outer Elevator tiles regardless of corrupted values present at `erased_indices`."
            ),
            "test_harness": """import numpy as np
cw = np.array([1, 0, 1, 1, 0, 1, 0, 0], dtype=np.uint8)
assert np.all((H8_CHECK @ cw) % 2 == 0)
noisy = cw.copy()
noisy[[1, 4, 5]] = np.array([1, 1, 0], dtype=np.uint8)
rec = recover_h8_erased_tiles(noisy, [1, 4, 5])
assert np.array_equal(rec, cw), (rec, cw)
""",
            "rejected_turn1_code": py5_neg,
            "chosen_code": py5_pos,
            "view_a_prime_code": py5_view,
        }
    )

    # ------------------------------------------------------------------
    # 6. Python: Lindley queue Terhal syndrome backlog simulator
    # ------------------------------------------------------------------
    py6_pos = """def simulate_terhal_lindley_backlog(latencies_ns: list[float], clock_ns: float = 1000.0) -> dict:
    backlog = 0.0
    peak_backlog = 0.0
    stalled_rounds = 0
    for lat in latencies_ns:
        backlog = max(0.0, backlog + float(lat) - clock_ns)
        if backlog > 0.0:
            stalled_rounds += 1
        if backlog > peak_backlog:
            peak_backlog = backlog
    return {
        "final_backlog_ns": round(backlog, 4),
        "peak_backlog_ns": round(peak_backlog, 4),
        "stalled_rounds": stalled_rounds,
    }
"""
    py6_neg = """def simulate_terhal_lindley_backlog(latencies_ns: list[float], clock_ns: float = 1000.0) -> dict:
    backlog = 0.0
    peak_backlog = 0.0
    stalled_rounds = 0
    for lat in latencies_ns:
        # Bug: drops cumulative Lindley carry `backlog + ...`, masking steady-state queue divergence
        backlog = max(0.0, float(lat) - clock_ns)
        if backlog > 0.0:
            stalled_rounds += 1
        if backlog > peak_backlog:
            peak_backlog = backlog
    return {
        "final_backlog_ns": round(backlog, 4),
        "peak_backlog_ns": round(peak_backlog, 4),
        "stalled_rounds": stalled_rounds,
    }
"""
    py6_view = _rename_lean4_vars(py6_pos, [("backlog", "queue_ns"), ("peak_backlog", "max_queue_ns"), ("lat", "step_ns")])
    specs.append(
        {
            "task_id": "w15_py_06_two_tier_terhal_queue_lindley_backlog",
            "domain": "realtime_qec_terhal_backlog",
            "language": "python",
            "prompt": (
                "Implement `simulate_terhal_lindley_backlog(latencies_ns, clock_ns=1000.0)` integrating "
                "the Lindley queue recursion `B_{t+1} = max(0.0, B_t + L_t - clock_ns)` and returning "
                "`{'final_backlog_ns': ..., 'peak_backlog_ns': ..., 'stalled_rounds': ...}`."
            ),
            "test_harness": """fast = simulate_terhal_lindley_backlog([201.4] * 50, 1000.0)
assert fast == {"final_backlog_ns": 0.0, "peak_backlog_ns": 0.0, "stalled_rounds": 0}, fast
slow = simulate_terhal_lindley_backlog([1080.0] * 10, 1000.0)
assert slow == {"final_backlog_ns": 800.0, "peak_backlog_ns": 800.0, "stalled_rounds": 10}, slow
""",
            "rejected_turn1_code": py6_neg,
            "chosen_code": py6_pos,
            "view_a_prime_code": py6_view,
        }
    )

    # ------------------------------------------------------------------
    # 7. Lean 4 Constructive (`0 Classical.choice`): Rep_3 Elevator majority
    # ------------------------------------------------------------------
    ln1_pos = """def maj3Gate (a b c : Bool) : Bool :=
  (a && b) || (a && c) || (b && c)

def flipTile3 (l : Bool) (pos : Fin 3) (i : Fin 3) : Bool :=
  if i == pos then !l else l

theorem rep3_maj3_restores_any_single_flip :
    ∀ (l : Bool) (pos : Fin 3),
      maj3Gate (flipTile3 l pos 0) (flipTile3 l pos 1) (flipTile3 l pos 2) = l := by
  decide
"""
    ln1_neg = """def maj3Gate (a b c : Bool) : Bool :=
  (a && b) || (b && c)

def flipTile3 (l : Bool) (pos : Fin 3) (i : Fin 3) : Bool :=
  if i == pos then !l else l

theorem rep3_maj3_restores_any_single_flip :
    ∀ (l : Bool) (pos : Fin 3),
      maj3Gate (flipTile3 l pos 0) (flipTile3 l pos 1) (flipTile3 l pos 2) = l := by
  decide
"""
    ln1_view = _rename_lean4_vars(ln1_pos, [("l", "bitVal"), ("pos", "faultIdx")])
    specs.append(
        {
            "task_id": "w15_lean_01_rep3_majority_idempotent_and_single_flip",
            "domain": "lean4_constructive_elevator_qec",
            "language": "lean4",
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0 Classical.choice`), define `maj3Gate`, `flipTile3`, "
                "and prove `rep3_maj3_restores_any_single_flip` for all `l : Bool` and `pos : Fin 3`."
            ),
            "required_theorems": ["rep3_maj3_restores_any_single_flip"],
            "extra_harness_lean": (
                "example : ∀ (b : Bool) (p : Fin 3), "
                "maj3Gate (flipTile3 b p 0) (flipTile3 b p 1) (flipTile3 b p 2) = b := "
                "rep3_maj3_restores_any_single_flip\n"
            ),
            "rejected_turn1_code": ln1_neg,
            "chosen_code": ln1_pos,
            "view_a_prime_code": ln1_view,
        }
    )

    # ------------------------------------------------------------------
    # 8. Lean 4 Constructive (`0 Classical.choice`): Pauli-frame feed-forward
    # ------------------------------------------------------------------
    ln2_pos = """def foldPauliFrame (rawObs frame deltaIn : Bool) : Bool :=
  xor (xor rawObs deltaIn) (xor frame deltaIn)

theorem pauli_frame_feedforward_exact (rawObs frame deltaIn : Bool) :
    foldPauliFrame rawObs frame deltaIn = xor rawObs frame := by
  cases rawObs <;> cases frame <;> cases deltaIn <;> rfl

theorem omitted_feedforward_flips_output (rawObs frame : Bool) :
    xor (xor rawObs true) frame ≠ xor rawObs frame := by
  cases rawObs <;> cases frame <;> decide
"""
    ln2_neg = """def foldPauliFrame (rawObs frame deltaIn : Bool) : Bool :=
  xor (xor rawObs deltaIn) (frame && deltaIn)

theorem pauli_frame_feedforward_exact (rawObs frame deltaIn : Bool) :
    foldPauliFrame rawObs frame deltaIn = xor rawObs frame := by
  cases rawObs <;> cases frame <;> cases deltaIn <;> rfl

theorem omitted_feedforward_flips_output (rawObs frame : Bool) :
    xor (xor rawObs true) frame ≠ xor rawObs frame := by
  cases rawObs <;> cases frame <;> decide
"""
    ln2_view = _rename_lean4_vars(ln2_pos, [("rawObs", "measBit"), ("frame", "pauliReg"), ("deltaIn", "innerFlip")])
    specs.append(
        {
            "task_id": "w15_lean_02_pauli_frame_feedforward_involution",
            "domain": "lean4_constructive_pauli_frame",
            "language": "lean4",
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0 Classical.choice`), define `foldPauliFrame` and "
                "prove `pauli_frame_feedforward_exact` and `omitted_feedforward_flips_output`."
            ),
            "required_theorems": ["pauli_frame_feedforward_exact", "omitted_feedforward_flips_output"],
            "extra_harness_lean": (
                "example (r f d : Bool) : foldPauliFrame r f d = xor r f := pauli_frame_feedforward_exact r f d\n"
                "example (r f : Bool) : xor (xor r true) f ≠ xor r f := omitted_feedforward_flips_output r f\n"
            ),
            "rejected_turn1_code": ln2_neg,
            "chosen_code": ln2_pos,
            "view_a_prime_code": ln2_view,
        }
    )

    # ------------------------------------------------------------------
    # 9. Lean 4 Constructive (`0 Classical.choice`): 4-color 2x2 diagonal separation
    # ------------------------------------------------------------------
    ln3_pos = """def cosetColor4 (r c : Nat) : Nat :=
  2 * (r % 2) + (c % 2)

theorem cosetColor4_separates_antidiagonal_2x2 (r c : Nat) :
    cosetColor4 r (c + 1) ≠ cosetColor4 (r + 1) c := by
  unfold cosetColor4
  omega
"""
    ln3_neg = """def cosetColor4 (r c : Nat) : Nat :=
  (r + c) % 4

theorem cosetColor4_separates_antidiagonal_2x2 (r c : Nat) :
    cosetColor4 r (c + 1) ≠ cosetColor4 (r + 1) c := by
  unfold cosetColor4
  omega
"""
    ln3_view = _rename_lean4_vars(ln3_pos, [("r", "rowIdx"), ("c", "colIdx")])
    specs.append(
        {
            "task_id": "w15_lean_03_checkerboard4_diagonal_vs_coset_2x2",
            "domain": "lean4_constructive_wafer_interleaving",
            "language": "lean4",
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0 Classical.choice`), define `cosetColor4 (r c : Nat) : Nat` "
                "using 2D binary parity cosets and prove `cosetColor4_separates_antidiagonal_2x2` showing "
                "`cosetColor4 r (c + 1) ≠ cosetColor4 (r + 1) c` for all `r, c : Nat`."
            ),
            "required_theorems": ["cosetColor4_separates_antidiagonal_2x2"],
            "extra_harness_lean": (
                "example (r c : Nat) : cosetColor4 r (c + 1) < 4 := by unfold cosetColor4; omega\n"
                "example (r c : Nat) : cosetColor4 r (c + 1) ≠ cosetColor4 (r + 1) c := "
                "cosetColor4_separates_antidiagonal_2x2 r c\n"
            ),
            "rejected_turn1_code": ln3_neg,
            "chosen_code": ln3_pos,
            "view_a_prime_code": ln3_view,
        }
    )

    # ------------------------------------------------------------------
    # 10. Lean 4 Constructive (`0 Classical.choice`): Quadratic Elevator threshold bound
    # ------------------------------------------------------------------
    ln4_pos = """theorem elevator_quadratic_gain_below_third
    (e Q : Nat) (he : 0 < e) (hSub : 3 * e < Q) :
    3 * e * e * Q < e * Q * Q := by
  have hQ : 0 < Q := Nat.lt_trans (by omega) hSub
  have h1 : (3 * e) * e < Q * e := Nat.mul_lt_mul_of_pos_right hSub he
  have h2 : ((3 * e) * e) * Q < (Q * e) * Q := Nat.mul_lt_mul_of_pos_right h1 hQ
  have hR : (Q * e) * Q = e * Q * Q := by rw [Nat.mul_comm Q e]
  rw [← hR]
  exact h2
"""
    ln4_neg = """theorem elevator_quadratic_gain_below_third
    (e Q : Nat) (he : 0 < e) (hSub : 3 * e < Q) :
    3 * e * e * Q < e * Q * Q := by
  apply Classical.byContradiction
  intro hNot
  have hQ : 0 < Q := Nat.lt_trans (by omega) hSub
  have h1 : (3 * e) * e < Q * e := Nat.mul_lt_mul_of_pos_right hSub he
  have h2 : ((3 * e) * e) * Q < (Q * e) * Q := Nat.mul_lt_mul_of_pos_right h1 hQ
  rw [Nat.mul_comm Q e] at h2
  exact hNot h2
"""
    ln4_view = _rename_lean4_vars(ln4_pos, [("e", "errNum"), ("Q", "scaleDen")])
    specs.append(
        {
            "task_id": "w15_lean_04_quadratic_elevator_threshold_bound",
            "domain": "lean4_constructive_elevator_qec",
            "language": "lean4",
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0 Classical.choice`), prove "
                "`elevator_quadratic_gain_below_third (e Q : Nat) (he : 0 < e) (hSub : 3 * e < Q) : "
                "3 * e * e * Q < e * Q * Q` constructively without invoking `Classical.choice`."
            ),
            "required_theorems": ["elevator_quadratic_gain_below_third"],
            "extra_harness_lean": (
                "example (e Q : Nat) (he : 0 < e) (h : 3 * e < Q) : 3 * e * e * Q < e * Q * Q := "
                "elevator_quadratic_gain_below_third e Q he h\n"
            ),
            "rejected_turn1_code": ln4_neg,
            "chosen_code": ln4_pos,
            "view_a_prime_code": ln4_view,
        }
    )

    # ------------------------------------------------------------------
    # 11. Lean 4 Constructive (`0 Classical.choice`): Lindley zero-backlog invariant
    # ------------------------------------------------------------------
    ln5_pos = """def lindleyStep (backlog lat tClk : Nat) : Nat :=
  (backlog + lat) - tClk

def runLindleyQueue (tClk : Nat) (lats : List Nat) (b : Nat) : Nat :=
  match lats with
  | [] => b
  | d :: rest => runLindleyQueue tClk rest (lindleyStep b d tClk)

theorem subclock_stream_zero_terhal_backlog
    (tClk : Nat) (lats : List Nat) (hBound : ∀ d ∈ lats, d ≤ tClk) :
    runLindleyQueue tClk lats 0 = 0 := by
  induction lats with
  | nil => rfl
  | cons d rest ih =>
    have hd : d ≤ tClk := hBound d (List.Mem.head rest)
    have hstep : lindleyStep 0 d tClk = 0 := by unfold lindleyStep; omega
    dsimp [runLindleyQueue]
    rw [hstep]
    exact ih (fun x hx => hBound x (List.Mem.tail d hx))
"""
    ln5_neg = """def lindleyStep (backlog lat tClk : Nat) : Nat :=
  (backlog + tClk) - lat

def runLindleyQueue (tClk : Nat) (lats : List Nat) (b : Nat) : Nat :=
  match lats with
  | [] => b
  | d :: rest => runLindleyQueue tClk rest (lindleyStep b d tClk)

theorem subclock_stream_zero_terhal_backlog
    (tClk : Nat) (lats : List Nat) (hBound : ∀ d ∈ lats, d ≤ tClk) :
    runLindleyQueue tClk lats 0 = 0 := by
  induction lats with
  | nil => rfl
  | cons d rest ih =>
    have hd : d ≤ tClk := hBound d (List.Mem.head rest)
    have hstep : lindleyStep 0 d tClk = 0 := by unfold lindleyStep; omega
    dsimp [runLindleyQueue]
    rw [hstep]
    exact ih (fun x hx => hBound x (List.Mem.tail d hx))
"""
    ln5_view = _rename_lean4_vars(ln5_pos, [("tClk", "budgetNs"), ("lats", "roundTimes")])
    specs.append(
        {
            "task_id": "w15_lean_05_lindley_subclock_zero_backlog_invariant",
            "domain": "lean4_constructive_terhal_backlog",
            "language": "lean4",
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0 Classical.choice`), define `lindleyStep "
                "(backlog lat tClk : Nat) := (backlog + lat) - tClk`, `runLindleyQueue`, and prove "
                "`subclock_stream_zero_terhal_backlog` by induction on `lats : List Nat`."
            ),
            "required_theorems": ["subclock_stream_zero_terhal_backlog"],
            "extra_harness_lean": (
                "example : lindleyStep 0 1200 1000 = 200 := rfl\n"
                "example (c : Nat) (xs : List Nat) (h : ∀ d ∈ xs, d ≤ c) : runLindleyQueue c xs 0 = 0 := "
                "subclock_stream_zero_terhal_backlog c xs h\n"
            ),
            "rejected_turn1_code": ln5_neg,
            "chosen_code": ln5_pos,
            "view_a_prime_code": ln5_view,
        }
    )

    # ------------------------------------------------------------------
    # 12. Lean 4 Constructive (`0 Classical.choice`): Concatenated distance product
    # ------------------------------------------------------------------
    ln6_pos = """theorem concatenated_code_distance_product_lower_bound
    (activeTiles minTileWeight dOut dIn : Nat)
    (hOut : dOut ≤ activeTiles) (hIn : dIn ≤ minTileWeight) :
    dOut * dIn ≤ activeTiles * minTileWeight := by
  exact Nat.mul_le_mul hOut hIn
"""
    ln6_neg = """theorem concatenated_code_distance_product_lower_bound
    (activeTiles minTileWeight dOut dIn : Nat)
    (hOut : dOut ≤ activeTiles) (hIn : dIn ≤ minTileWeight) :
    dOut * dIn ≤ activeTiles * minTileWeight := by
  cases Classical.em (dOut = 0) with
  | inl _ => exact Nat.mul_le_mul hOut hIn
  | inr _ => exact Nat.mul_le_mul hOut hIn
"""
    ln6_view = _rename_lean4_vars(
        ln6_pos, [("activeTiles", "hitBlocks"), ("minTileWeight", "minInnerWt")]
    )
    specs.append(
        {
            "task_id": "w15_lean_06_concat_distance_product_lower_bound",
            "domain": "lean4_constructive_elevator_qec",
            "language": "lean4",
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0 Classical.choice`), prove "
                "`concatenated_code_distance_product_lower_bound` showing `dOut * dIn ≤ activeTiles * minTileWeight` "
                "whenever `dOut ≤ activeTiles` and `dIn ≤ minTileWeight`."
            ),
            "required_theorems": ["concatenated_code_distance_product_lower_bound"],
            "extra_harness_lean": (
                "example (a m d1 d2 : Nat) (h1 : d1 ≤ a) (h2 : d2 ≤ m) : d1 * d2 ≤ a * m := "
                "concatenated_code_distance_product_lower_bound a m d1 d2 h1 h2\n"
            ),
            "rejected_turn1_code": ln6_neg,
            "chosen_code": ln6_pos,
            "view_a_prime_code": ln6_view,
        }
    )

    return specs


def audit_wave15_disjointness_and_length(
    w15_tasks: list[dict[str, Any]],
    shards_dir: Path = SHARDS_DIR,
) -> dict[str, Any]:
    """Enforce `< 0.85` `difflib` disjointness against all 6 prior shards + Q1 + OOD_W5 + historical
    and strict `[0.42, 0.58]` length deconfounding (`LL-21`).
    """
    q1_tasks = json.loads((TASKS_DIR / "amendment_q1_tasks.json").read_text(encoding="utf-8"))
    ood_tasks = json.loads((TASKS_DIR / "ood_w5_tasks.json").read_text(encoding="utf-8"))

    prior_shard_files = (
        "q1_cpu_bootstrap_shard.jsonl",
        "wave3_qc1_qc2_expansion_2turn_cpu.jsonl",
        "wave4_qc4_frustration_2turn_cpu.jsonl",
        "wave10_alice_bob_sdk_examples_2turn_cpu.jsonl",
        "wave12_lean4_quantum_constructive_2turn_cpu.jsonl",
        "wave13_complex_kaggle_and_ab_e2e_2turn_cpu.jsonl",
    )
    prior_shard_rows: list[dict[str, Any]] = []
    for sname in prior_shard_files:
        spath = shards_dir / sname
        assert verify_sealed_shard_integrity(spath) is True
        for ln in spath.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                prior_shard_rows.append(json.loads(ln))

    max_vs_hist = 0.0
    max_vs_q1 = 0.0
    max_vs_q1_heldout = 0.0
    max_vs_ood = 0.0
    max_vs_prior_shards = 0.0
    max_internal = 0.0

    for idx, t in enumerate(w15_tasks):
        for hist in HISTORICAL_HIVEMIND_HELD_OUT_TEST_TASKS:
            sim = max(
                _max_dual_difflib_similarity(t["chosen_code"], hist["reference_code"]),
                _max_dual_difflib_similarity(t["prompt"], hist["prompt"]),
            )
            max_vs_hist = max(max_vs_hist, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"Wave 15 task {t['task_id']} too close to historical {hist['task_id']}")

        for q1 in q1_tasks:
            sim = max(
                _max_dual_difflib_similarity(t["chosen_code"], q1["reference_code"]),
                _max_dual_difflib_similarity(t["prompt"], q1["prompt"]),
            )
            max_vs_q1 = max(max_vs_q1, sim)
            if q1["split"] in ("validation", "test_ext"):
                max_vs_q1_heldout = max(max_vs_q1_heldout, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"Wave 15 task {t['task_id']} too close to Q1 {q1['task_id']} ({sim:.4f})")

        for ood in ood_tasks:
            sim = max(
                _max_dual_difflib_similarity(t["chosen_code"], ood["reference_code"]),
                _max_dual_difflib_similarity(t["prompt"], ood["prompt"]),
            )
            max_vs_ood = max(max_vs_ood, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"Wave 15 task {t['task_id']} too close to OOD_W5 {ood['task_id']} ({sim:.4f})")

        for prow in prior_shard_rows:
            pcode = prow.get("chosen_code") or prow.get("turn2_verified_code") or ""
            sim = max(
                _max_dual_difflib_similarity(t["chosen_code"], pcode),
                _max_dual_difflib_similarity(t["prompt"], prow.get("prompt", "")),
            )
            max_vs_prior_shards = max(max_vs_prior_shards, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(
                    f"Wave 15 task {t['task_id']} too close to prior shard {prow.get('task_id')} ({sim:.4f})"
                )

        for jdx in range(idx + 1, len(w15_tasks)):
            other = w15_tasks[jdx]
            sim = max(
                _max_dual_difflib_similarity(t["chosen_code"], other["chosen_code"]),
                _max_dual_difflib_similarity(t["prompt"], other["prompt"]),
            )
            max_internal = max(max_internal, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"Duplicate Wave 15 tasks {t['task_id']} vs {other['task_id']} ({sim:.4f})")

    codes = [t["chosen_code"] for t in w15_tasks] + [t["rejected_turn1_code"] for t in w15_tasks]
    labels = [1] * len(w15_tasks) + [0] * len(w15_tasks)
    len_audit = audit_code_length_confounding(codes, labels, max_allowed_bias=0.08)
    if not len_audit["length_deconfounded"]:
        raise RuntimeError(f"Wave 15 shard failed length-deconfounding audit (`[0.42, 0.58]`): {len_audit}")
    if not (0.42 <= float(len_audit["auroc_line_count"]) <= 0.58):
        raise RuntimeError(f"Wave 15 line-count AUROC outside [0.42, 0.58]: {len_audit}")

    overall_max = max(max_vs_hist, max_vs_q1, max_vs_ood, max_vs_prior_shards, max_internal)
    return {
        "max_similarity_vs_historical_test": round(max_vs_hist, 4),
        "max_similarity_vs_amendment_q1_all": round(max_vs_q1, 4),
        "max_similarity_vs_q1_val_and_test_ext": round(max_vs_q1_heldout, 4),
        "max_similarity_vs_ood_w5": round(max_vs_ood, 4),
        "max_similarity_vs_6_prior_shards": round(max_vs_prior_shards, 4),
        "max_similarity_internal": round(max_internal, 4),
        "max_similarity_overall": round(overall_max, 4),
        "length_deconfounding_audit": len_audit,
    }


def build_and_seal_wave15_elevator_burst_shard(
    shard_name: str = SHARD_FILENAME,
    shards_dir: Path = SHARDS_DIR,
) -> dict[str, Any]:
    """Verify all 12 Turn-1 rejections, 12 Turn-2 repairs, and 12 View A' twins on real Python
    and constructive Lean 4.34.1 CPU oracles, then seal the 7th JSONL shard + `.sha256.json` receipt.
    """
    enforce_cpu_only_environment()
    tasks = build_wave15_elevator_burst_specs()
    hygiene = audit_wave15_disjointness_and_length(tasks, shards_dir=shards_dir)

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
                raise RuntimeError(f"NC-W15-SHARD VIOLATION: Python Turn-1 candidate passed on {tid}!")
            cat = str(t1_res["diagnostic_category"])
            category_histogram[cat] = category_histogram.get(cat, 0) + 1
            repair_prompt = build_turn2_repair_prompt(task["prompt"], task["rejected_turn1_code"], t1_res)

            t2_res = verify_q1_task_subprocess(task, task["chosen_code"])
            if not t2_res["passed"]:
                raise RuntimeError(f"Wave 15 Python Turn-2 chosen_code failed on {tid}: {t2_res}")

            sym_res = verify_q1_task_subprocess(task, task["view_a_prime_code"])
            if not sym_res["passed"]:
                raise RuntimeError(f"Wave 15 Python View A' failed on {tid}: {sym_res}")

            records.append(
                {
                    "task_id": tid,
                    "domain": task["domain"],
                    "language": "python",
                    "split": "train",
                    "wave": "wave15_elevator_burst_and_cat_ft",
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
                }
            )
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
                raise RuntimeError(f"NC-W15-SHARD VIOLATION: Lean 4 Turn-1 candidate passed on {tid}!")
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
                raise RuntimeError(f"Wave 15 Lean 4 Turn-2 chosen_code failed on {tid}: {t2_res}")

            sym_res = verify_lean4_quantum_candidate(
                task["view_a_prime_code"],
                req_thms,
                extra_harness_lean=harness,
                forbid_classical_choice=True,
            )
            if not sym_res["passed"] or not sym_res["classical_choice_free"]:
                raise RuntimeError(f"Wave 15 Lean 4 View A' failed on {tid}: {sym_res}")

            records.append(
                {
                    "task_id": tid,
                    "domain": task["domain"],
                    "language": "lean4",
                    "split": "train",
                    "wave": "wave15_elevator_burst_and_cat_ft",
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
                }
            )

    jsonl_bytes = ("\n".join(json.dumps(r, sort_keys=True) for r in records) + "\n").encode("utf-8")
    if _FORBIDDEN_LEXICAL_RE.search(jsonl_bytes.decode("utf-8")):
        raise RuntimeError("Forbidden lexical string detected in serialized Wave 15 JSONL shard!")

    shard_sha = hashlib.sha256(jsonl_bytes).hexdigest()
    shard_path.write_bytes(jsonl_bytes)

    receipt = {
        "experiment_id": "QC-W15-ELEVATOR-BURST-BILINGUAL-V21",
        "milestone": "Q3-14",
        "shard_file": shard_path.name,
        "shard_sha256": shard_sha,
        "wave": "wave15_elevator_burst_and_cat_ft",
        "python_tasks_count": python_count,
        "lean4_constructive_tasks_count": lean4_count,
        "preserves_all_6_prior_shards_untouched": True,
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
    rec = build_and_seal_wave15_elevator_burst_shard()
    print(
        f"Sealed Wave 15 shard {rec['shard_file']} ({rec['sealed_records_count']} triples = "
        f"{rec['python_tasks_count']} Python + {rec['lean4_constructive_tasks_count']} Lean 4) | "
        f"SHA-256: {rec['shard_sha256'][:16]} | "
        f"max_difflib={rec['leakage_audit']['max_similarity_overall']} | "
        f"AUROC(char)={rec['leakage_audit']['length_deconfounding_audit']['auroc_char_length']:.4f} | "
        f"AUROC(line)={rec['leakage_audit']['length_deconfounding_audit']['auroc_line_count']:.4f}"
    )
