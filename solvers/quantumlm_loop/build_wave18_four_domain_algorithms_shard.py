#!/usr/bin/env python3
"""Additive Wave-18 CPU 2-Turn Hybrid Shard Builder (`QC-W18-FOUR-DOMAIN-QUANTUM-ALGORITHMS-V24` / `Q3-17`).

Preserves all 9 prior sealed shards (`q1_cpu_bootstrap`, `wave3_*`, `wave4_*`, `wave10_*`,
`wave12_*`, `wave13_*`, `wave15_*`, `wave16_*`, `wave17_*`) and held-out catalogs (`amendment_q1_tasks.json`,
`ood_w5_tasks.json`) byte-for-byte untouched (`AGENTS.md` Rule 5), while generating the
10th SHA-256-sealed 2-turn shard (`12` tasks = `6` Python + `6` constructive Mathlib-free
Lean 4.34.1 with `0 Classical.choice`) across Decryption, Condensed-Matter Physics,
Quantum Biology, and Quantum Cosmology, advancing the `JEPA-QuantumLM` `ker(V_0)` corpus
from `124` to **`136` verified 2-turn triples across `10` shards**:
  `shards/wave18_four_domain_quantum_algorithms_2turn_cpu.jsonl`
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

SHARD_FILENAME = "wave18_four_domain_quantum_algorithms_2turn_cpu.jsonl"

PRIOR_9_SHARDS: tuple[str, ...] = (
    "q1_cpu_bootstrap_shard.jsonl",
    "wave3_qc1_qc2_expansion_2turn_cpu.jsonl",
    "wave4_qc4_frustration_2turn_cpu.jsonl",
    "wave10_alice_bob_sdk_examples_2turn_cpu.jsonl",
    "wave12_lean4_quantum_constructive_2turn_cpu.jsonl",
    "wave13_complex_kaggle_and_ab_e2e_2turn_cpu.jsonl",
    "wave15_elevator_burst_and_cat_ft_2turn_cpu.jsonl",
    "wave16_ca_rtl_and_dirty_selectswap_2turn_cpu.jsonl",
    "wave17_spacetime_magic_rtl_and_jepa_2turn_cpu.jsonl",
)


def build_wave18_four_domain_specs() -> list[dict[str, Any]]:
    """Build 12 length-deconfounded Wave-18 specs (`6` Python + `6` constructive Lean 4.34.1)."""
    specs: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    # 1. Python (Decryption): Greedy Zeckendorf non-adjacent Fibonacci modular exponentiation
    # ------------------------------------------------------------------
    py1_pos = """def zeckendorf_fib_modexp(base: int, exponent: int, modulus: int) -> tuple[list[int], int]:
    fibs = [1, 2]
    while fibs[-1] + fibs[-2] <= max(2, exponent):
        fibs.append(fibs[-1] + fibs[-2])
    rem = exponent
    bits_asc = [0] * len(fibs)
    for idx in range(len(fibs) - 1, -1, -1):
        if fibs[idx] <= rem:
            bits_asc[idx] = 1
            rem -= fibs[idx]
    u_prev, u_curr, acc = base % modulus, base % modulus, 1 % modulus
    for idx, bit in enumerate(bits_asc):
        if idx >= 1:
            u_prev, u_curr = u_curr, (u_prev * u_curr) % modulus
        if bit == 1:
            acc = (acc * u_curr) % modulus
    return bits_asc, acc
"""
    py1_neg = """def zeckendorf_fib_modexp(base: int, exponent: int, modulus: int) -> tuple[list[int], int]:
    fibs = [1, 2]
    while fibs[-1] + fibs[-2] <= max(2, exponent):
        fibs.append(fibs[-1] + fibs[-2])
    rem = exponent
    bits_asc = [0] * len(fibs)
    for idx in range(len(fibs) - 1, -1, -1):
        if fibs[idx] <= rem:
            bits_asc[idx] = 1
            rem -= fibs[idx]
    u_prev, u_curr, acc = base % modulus, base % modulus, 1 % modulus
    for idx, bit in enumerate(bits_asc):
        if idx >= 1:
            u_prev, u_curr = u_curr, (u_prev + u_curr) % modulus
        if bit == 1:
            acc = (acc * u_curr) % modulus
    return bits_asc, acc
"""
    py1_view_a = py1_pos.replace("bits_asc", "zeck_bits").replace("u_curr", "f_curr")
    specs.append({
        "task_id": "w18_py_01_zeckendorf_nonadjacent_modexp",
        "domain": "decryption_regev_factoring",
        "language": "python",
        "prompt": (
            "Write `zeckendorf_fib_modexp(base, exponent, modulus)` returning `(bits_asc, acc)` "
            "using greedy Zeckendorf Fibonacci weights `[1, 2, 3, 5, ...]` (zero adjacent active bits) "
            "and a 2-register multiplicative Fibonacci modular ladder `u_next = (u_prev * u_curr) % modulus`."
        ),
        "chosen_code": py1_pos,
        "rejected_turn1_code": py1_neg,
        "view_a_prime_code": py1_view_a,
        "test_harness": """
for e in (1, 6, 19, 42, 97):
    bits, val = zeckendorf_fib_modexp(5, e, 143)
    assert val == pow(5, e, 143)
    assert all(not (bits[i] == 1 and bits[i + 1] == 1) for i in range(len(bits) - 1))
""",
    })

    # ------------------------------------------------------------------
    # 2. Python (Decryption): Noise-robust Regev dual-lattice centered residual consensus filter
    # ------------------------------------------------------------------
    py2_pos = """def regev_dual_inlier_consensus(
    shots: list[tuple[int, ...]], cand_v: tuple[int, ...], grid_m: int, max_tol: int, min_inliers: int
) -> tuple[bool, int]:
    inliers = 0
    for y_vec in shots:
        raw_mod = sum(v_i * y_i for v_i, y_i in zip(cand_v, y_vec)) % grid_m
        centered_res = min(raw_mod, grid_m - raw_mod)
        if centered_res <= max_tol:
            inliers += 1
    return (inliers >= min_inliers), inliers
"""
    py2_neg = """def regev_dual_inlier_consensus(
    shots: list[tuple[int, ...]], cand_v: tuple[int, ...], grid_m: int, max_tol: int, min_inliers: int
) -> tuple[bool, int]:
    inliers = 0
    for y_vec in shots:
        raw_mod = sum(v_i * y_i for v_i, y_i in zip(cand_v, y_vec)) % grid_m
        centered_res = min(raw_mod, grid_m + raw_mod)
        if centered_res <= max_tol:
            inliers += 1
    return (inliers >= min_inliers), inliers
"""
    py2_view_a = py2_pos.replace("centered_res", "torus_dist").replace("raw_mod", "dot_mod")
    specs.append({
        "task_id": "w18_py_02_regev_subset_dual_residual_filter",
        "domain": "decryption_regev_factoring",
        "language": "python",
        "prompt": (
            "Implement `regev_dual_inlier_consensus(shots, cand_v, grid_m, max_tol, min_inliers)` "
            "counting how many multidimensional QFT dual shots satisfy centered modular congruence "
            "`min(r, grid_m - r) <= max_tol` with `r = sum(v_i * y_i) % grid_m`, returning `(ok, inliers)`."
        ),
        "chosen_code": py2_pos,
        "rejected_turn1_code": py2_neg,
        "view_a_prime_code": py2_view_a,
        "test_harness": """
shots = [(16, 0), (31, 32), (17, 31), (5, 7), (9, 11), (63, 32)]
ok, cnt = regev_dual_inlier_consensus(shots, (4, 2), 64, max_tol=4, min_inliers=4)
assert ok is True and cnt == 4
ok_bad, _ = regev_dual_inlier_consensus(shots, (1, 1), 64, max_tol=2, min_inliers=4)
assert ok_bad is False
""",
    })

    # ------------------------------------------------------------------
    # 3. Python (Physics): Boundary-fused palindromic Strang layer schedule on A_2 matchings
    # ------------------------------------------------------------------
    py3_pos = """def build_fused_strang_layer_schedule(n_colors: int, n_steps: int) -> list[tuple[int, float]]:
    raw_seq: list[tuple[int, float]] = []
    fwd = list(range(n_colors))
    rev = list(reversed(fwd))
    for _ in range(n_steps):
        for c in fwd:
            raw_seq.append((c, 0.5))
        for c in rev:
            raw_seq.append((c, 0.5))
    fused: list[tuple[int, float]] = []
    for color, weight in raw_seq:
        if fused and fused[-1][0] == color:
            fused[-1] = (color, fused[-1][1] + weight)
        else:
            fused.append((color, weight))
    return fused
"""
    py3_neg = """def build_fused_strang_layer_schedule(n_colors: int, n_steps: int) -> list[tuple[int, float]]:
    raw_seq: list[tuple[int, float]] = []
    fwd = list(range(n_colors))
    rev = list(fwd)
    for _ in range(n_steps):
        for c in fwd:
            raw_seq.append((c, 0.5))
        for c in rev:
            raw_seq.append((c, 0.5))
    fused: list[tuple[int, float]] = []
    for color, weight in raw_seq:
        if fused and fused[-1][0] == color:
            fused[-1] = (color, fused[-1][1] + weight)
        else:
            fused.append((color, weight))
    return fused
"""
    py3_view_a = _rename_lean4_vars(py3_pos, [("raw_seq", "half_layers"), ("fused", "merged")])
    specs.append({
        "task_id": "w18_py_03_a2_boundary_fused_strang_schedule",
        "domain": "physics_a2_spin_liquid",
        "language": "python",
        "prompt": (
            "Write `build_fused_strang_layer_schedule(n_colors, n_steps)` returning `(color_id, dt_weight)` "
            "tuples for `n_steps` palindromic 2nd-order Strang sweeps (`0..n_colors-1` then `n_colors-1..0` "
            "at weight `0.5`), fusing adjacent identical boundary/turnaround color layers."
        ),
        "chosen_code": py3_pos,
        "rejected_turn1_code": py3_neg,
        "view_a_prime_code": py3_view_a,
        "test_harness": """
sched = build_fused_strang_layer_schedule(4, 3)
assert sched == [c for c in reversed(sched)]
assert len(sched) == 3 * 8 - 3 - 2
for cid in range(4):
    assert abs(sum(w for c, w in sched if c == cid) - 3.0) < 1e-12
""",
    })

    # ------------------------------------------------------------------
    # 4. Python (Physics): Certified Anderson triangle-cluster dual lower-bound ZNE gate
    # ------------------------------------------------------------------
    py4_pos = """def verify_anderson_triangle_bracket(
    triangle_min_eigs: list[float], edge_cover_multiplicity: int, e_reported: float, e_var_upper: float
) -> tuple[bool, float]:
    e_anderson_floor = sum(triangle_min_eigs) / float(edge_cover_multiplicity)
    admissible = (e_anderson_floor - 1e-12 <= e_reported <= e_var_upper + 1e-12)
    return admissible, e_anderson_floor
"""
    py4_neg = """def verify_anderson_triangle_bracket(
    triangle_min_eigs: list[float], edge_cover_multiplicity: int, e_reported: float, e_var_upper: float
) -> tuple[bool, float]:
    e_anderson_floor = sum(triangle_min_eigs) * float(edge_cover_multiplicity)
    admissible = (e_anderson_floor - 1e-12 <= e_reported <= e_var_upper + 1e-12)
    return admissible, e_anderson_floor
"""
    py4_view_a = py4_pos.replace("e_anderson_floor", "dual_floor").replace("admissible", "in_bracket")
    specs.append({
        "task_id": "w18_py_04_anderson_triangle_dual_bracket_gate",
        "domain": "physics_a2_spin_liquid",
        "language": "python",
        "prompt": (
            "Implement `verify_anderson_triangle_bracket(triangle_min_eigs, edge_cover_multiplicity, "
            "e_reported, e_var_upper)` computing the Anderson cluster lower bound "
            "`sum(triangle_min_eigs) / edge_cover_multiplicity` and rejecting unphysical ZNE energies outside `[e_floor, e_var_upper]`."
        ),
        "chosen_code": py4_pos,
        "rejected_turn1_code": py4_neg,
        "view_a_prime_code": py4_view_a,
        "test_harness": """
ok_phys, floor_val = verify_anderson_triangle_bracket([-3.0] * 18, 2, -21.0, -20.5)
assert ok_phys is True and abs(floor_val - (-27.0)) < 1e-12
ok_zne, _ = verify_anderson_triangle_bracket([-3.0] * 18, 2, -28.4, -20.5)
assert ok_zne is False
""",
    })

    # ------------------------------------------------------------------
    # 5. Python (Biology): Diagonal BLISS symmetry-shift Fock sector invariance check
    # ------------------------------------------------------------------
    py5_pos = """import numpy as np

def apply_diagonal_bliss_fock_shift(
    h_diag: np.ndarray, occ_matrix: np.ndarray, n_elec: int, alpha1: float, alpha2: float, betas: np.ndarray
) -> tuple[np.ndarray, float]:
    dn = np.sum(occ_matrix, axis=1) - float(n_elec)
    shift = alpha1 * dn + alpha2 * (dn ** 2) + dn * (occ_matrix @ betas)
    h_shifted = h_diag - shift
    mask = np.sum(occ_matrix, axis=1) == n_elec
    max_sector_drift = float(np.max(np.abs(h_shifted[mask] - h_diag[mask])))
    return h_shifted, max_sector_drift
"""
    py5_neg = """import numpy as np

def apply_diagonal_bliss_fock_shift(
    h_diag: np.ndarray, occ_matrix: np.ndarray, n_elec: int, alpha1: float, alpha2: float, betas: np.ndarray
) -> tuple[np.ndarray, float]:
    dn = np.sum(occ_matrix, axis=1) + float(n_elec)
    shift = alpha1 * dn + alpha2 * (dn ** 2) + dn * (occ_matrix @ betas)
    h_shifted = h_diag - shift
    mask = np.sum(occ_matrix, axis=1) == n_elec
    max_sector_drift = float(np.max(np.abs(h_shifted[mask] - h_diag[mask])))
    return h_shifted, max_sector_drift
"""
    py5_view_a = py5_pos.replace("h_shifted", "h_bliss").replace("max_sector_drift", "sector_err")
    specs.append({
        "task_id": "w18_py_05_bliss_fock_symmetry_shift_invariance",
        "domain": "biology_bliss_qubitization",
        "language": "python",
        "prompt": (
            "Write `apply_diagonal_bliss_fock_shift(h_diag, occ_matrix, n_elec, alpha1, alpha2, betas)` "
            "subtracting `S = alpha1*(N - n_elec) + alpha2*(N - n_elec)**2 + (N - n_elec)*(occ_matrix @ betas)` "
            "and returning `(h_shifted, max_sector_drift)` on the `N == n_elec` Fock subspace."
        ),
        "chosen_code": py5_pos,
        "rejected_turn1_code": py5_neg,
        "view_a_prime_code": py5_view_a,
        "test_harness": """
import numpy as np
occ = np.array([[(s >> b) & 1 for b in range(4)] for s in range(16)], dtype=float)
hd = occ @ np.array([-1.2, -1.2, -0.5, -0.5]) + 1.8 * np.sum(occ, axis=1) ** 2
hs, drift = apply_diagonal_bliss_fock_shift(hd, occ, 2, 0.9, 1.8, np.array([0.2, 0.2, -0.1, -0.1]))
assert drift < 1e-13
assert not np.allclose(hs, hd)
""",
    })

    # ------------------------------------------------------------------
    # 6. Python (Cosmology): 4-Majorana hypergraph Kobrin-Schuster-Yao odd-overlap scrambling gate
    # ------------------------------------------------------------------
    py6_pos = """def majorana_quartic_ksy_scrambling_gate(hyperedges: list[tuple[int, int, int, int]]) -> tuple[bool, int]:
    anticommuting_pairs = 0
    for i in range(len(hyperedges)):
        s_i = set(hyperedges[i])
        for j in range(i + 1, len(hyperedges)):
            overlap = len(s_i & set(hyperedges[j]))
            if (overlap % 2) == 1:
                anticommuting_pairs += 1
    return (anticommuting_pairs > 0), anticommuting_pairs
"""
    py6_neg = """def majorana_quartic_ksy_scrambling_gate(hyperedges: list[tuple[int, int, int, int]]) -> tuple[bool, int]:
    anticommuting_pairs = 0
    for i in range(len(hyperedges)):
        s_i = set(hyperedges[i])
        for j in range(i + 1, len(hyperedges)):
            overlap = len(s_i & set(hyperedges[j]))
            if (overlap % 4) != 0:
                anticommuting_pairs += 1
    return (anticommuting_pairs > 0), anticommuting_pairs
"""
    py6_view_a = py6_pos.replace("anticommuting_pairs", "odd_overlaps").replace("overlap", "n_shared")
    specs.append({
        "task_id": "w18_py_06_majorana_quartic_ksy_scrambling_gate",
        "domain": "cosmology_syk_wormhole",
        "language": "python",
        "prompt": (
            "Implement `majorana_quartic_ksy_scrambling_gate(hyperedges)` for 4-Majorana SYK interactions: "
            "two distinct 4-tuples anticommute iff their intersection size is odd (`overlap % 2 == 1`); "
            "return `(passes_ksy_gate, anticommuting_pairs)` so even-overlap `H_8` commuting traps are rejected."
        ),
        "chosen_code": py6_pos,
        "rejected_turn1_code": py6_neg,
        "view_a_prime_code": py6_view_a,
        "test_harness": """
h8_trap = [(0, 1, 2, 3), (0, 1, 4, 5), (2, 3, 6, 7), (0, 2, 4, 6), (1, 3, 4, 6), (0, 2, 5, 7)]
assert majorana_quartic_ksy_scrambling_gate(h8_trap) == (False, 0)
syk_valid = [(0, 1, 2, 3), (0, 1, 4, 5), (0, 1, 2, 4)]
ok, cnt = majorana_quartic_ksy_scrambling_gate(syk_valid)
assert ok is True and cnt == 2
""",
    })

    # ------------------------------------------------------------------
    # 7. Lean 4 (0 Classical.choice, Decryption): Reversible Kaliski-Fibonacci step bijection
    # ------------------------------------------------------------------
    ln1_pos = """def fibFwd (a b : Nat) : Nat × Nat :=
  (b, a + b)

def fibInv (u v : Nat) : Nat × Nat :=
  (v - u, u)

theorem fibInv_left_inverse_fin32 :
    ∀ a b : Fin 32, fibInv (fibFwd a.val b.val).1 (fibFwd a.val b.val).2 = (a.val, b.val) := by
  decide
"""
    ln1_neg = """def fibFwd (a b : Nat) : Nat × Nat :=
  (b, a + b)

def fibInv (u v : Nat) : Nat × Nat :=
  (u - v, u)

theorem fibInv_left_inverse_fin32 :
    ∀ a b : Fin 32, fibInv (fibFwd a.val b.val).1 (fibFwd a.val b.val).2 = (a.val, b.val) := by
  decide
"""
    ln1_view_a = _rename_lean4_vars(ln1_pos, [("a", "xPrev"), ("b", "xCurr")])
    specs.append({
        "task_id": "w18_lean4_01_reversible_fib_kaliski_inverse",
        "domain": "lean4_decryption_regev",
        "language": "lean4",
        "prompt": (
            "In Mathlib-free Lean 4 (`0 Classical.choice`), define `fibFwd (a b : Nat) := (b, a + b)` "
            "and `fibInv (u v : Nat) := (v - u, u)`, and prove `fibInv_left_inverse_fin32` for all `a b : Fin 32`."
        ),
        "required_theorems": ["fibInv_left_inverse_fin32"],
        "extra_harness_lean": "example : fibInv 8 13 = (5, 8) := rfl\n",
        "chosen_code": ln1_pos,
        "rejected_turn1_code": ln1_neg,
        "view_a_prime_code": ln1_view_a,
    })

    # ------------------------------------------------------------------
    # 8. Lean 4 (0 Classical.choice, Decryption): 5-weight Zeckendorf non-adjacency on Fin 13
    # ------------------------------------------------------------------
    ln2_pos = """def zeck5 (n : Nat) : List Bool :=
  let b0 := decide (8 ≤ n); let r0 := if b0 then n - 8 else n
  let b1 := decide (5 ≤ r0); let r1 := if b1 then r0 - 5 else r0
  let b2 := decide (3 ≤ r1); let r2 := if b2 then r1 - 3 else r1
  let b3 := decide (2 ≤ r2); let r3 := if b3 then r2 - 2 else r2
  [b0, b1, b2, b3, decide (1 ≤ r3)]

def noAdjTrue : List Bool → Bool
  | true :: true :: _ => false
  | _ :: xs => noAdjTrue xs
  | [] => true

theorem zeck5_all_nonadjacent_fin13 :
    ∀ n : Fin 13, noAdjTrue (zeck5 n.val) = true := by
  decide
"""
    ln2_neg = """def zeck5 (n : Nat) : List Bool :=
  let b0 := decide (8 ≤ n); let r0 := if b0 then n - 8 else n
  let b1 := decide (4 ≤ r0); let r1 := if b1 then r0 - 4 else r0
  let b2 := decide (3 ≤ r1); let r2 := if b2 then r1 - 3 else r1
  let b3 := decide (2 ≤ r2); let r3 := if b3 then r2 - 2 else r2
  [b0, b1, b2, b3, decide (1 ≤ r3)]

def noAdjTrue : List Bool → Bool
  | true :: true :: _ => false
  | _ :: xs => noAdjTrue xs
  | [] => true

theorem zeck5_all_nonadjacent_fin13 :
    ∀ n : Fin 13, noAdjTrue (zeck5 n.val) = true := by
  decide
"""
    ln2_view_a = _rename_lean4_vars(ln2_pos, [("n", "expVal"), ("xs", "rest")])
    specs.append({
        "task_id": "w18_lean4_02_zeckendorf5_no_adjacent_ones",
        "domain": "lean4_decryption_regev",
        "language": "lean4",
        "prompt": (
            "In Mathlib-free Lean 4 (`0 Classical.choice`), define greedy `zeck5 (n : Nat) : List Bool` "
            "over Fibonacci weights `[8, 5, 3, 2, 1]` and `noAdjTrue`, and prove `zeck5_all_nonadjacent_fin13` "
            "across all `n : Fin 13`."
        ),
        "required_theorems": ["zeck5_all_nonadjacent_fin13"],
        "extra_harness_lean": "example : zeck5 12 = [true, false, true, false, true] := rfl\n",
        "chosen_code": ln2_pos,
        "rejected_turn1_code": ln2_neg,
        "view_a_prime_code": ln2_view_a,
    })

    # ------------------------------------------------------------------
    # 9. Lean 4 (0 Classical.choice, Physics): Anderson triangle floor rejection gate
    # ------------------------------------------------------------------
    ln3_pos = """def andersonFloorAccept (eFloor eReported : Int) : Bool :=
  decide (eFloor ≤ eReported)

theorem andersonFloorAccept_rejects_unphysical (eFloor eZne : Int)
    (hBelow : eZne < eFloor) :
    andersonFloorAccept eFloor eZne = false := by
  unfold andersonFloorAccept
  exact decide_eq_false (Int.not_le.mpr hBelow)
"""
    ln3_neg = """def andersonFloorAccept (eFloor eReported : Int) : Bool :=
  decide (eReported ≤ eFloor)

theorem andersonFloorAccept_rejects_unphysical (eFloor eZne : Int)
    (hBelow : eZne < eFloor) :
    andersonFloorAccept eFloor eZne = false := by
  unfold andersonFloorAccept
  exact decide_eq_false (Int.not_le.mpr hBelow)
"""
    ln3_view_a = _rename_lean4_vars(ln3_pos, [("eFloor", "dualFloor"), ("eZne", "zneEst")])
    specs.append({
        "task_id": "w18_lean4_03_anderson_triangle_zne_floor_gate",
        "domain": "lean4_physics_a2",
        "language": "lean4",
        "prompt": (
            "In Mathlib-free Lean 4 (`0 Classical.choice`), define `andersonFloorAccept (eFloor eReported : Int) : Bool` "
            "as `decide (eFloor ≤ eReported)` and prove `andersonFloorAccept_rejects_unphysical`: "
            "whenever `eZne < eFloor`, `andersonFloorAccept eFloor eZne = false`."
        ),
        "required_theorems": ["andersonFloorAccept_rejects_unphysical"],
        "extra_harness_lean": "example : andersonFloorAccept (-27) (-29) = false := rfl\n",
        "chosen_code": ln3_pos,
        "rejected_turn1_code": ln3_neg,
        "view_a_prime_code": ln3_view_a,
    })

    # ------------------------------------------------------------------
    # 10. Lean 4 (0 Classical.choice, Biology): BLISS symmetry shift N_e-sector invariance
    # ------------------------------------------------------------------
    ln4_pos = """def blissQuadShift (a1 a2 nTot nTarget : Int) : Int :=
  let dn := nTot - nTarget
  a1 * dn + a2 * (dn * dn)

theorem blissQuadShift_zero_on_sector (a1 a2 n : Int) :
    blissQuadShift a1 a2 n n = 0 := by
  simp [blissQuadShift, Int.sub_self, Int.mul_zero, Int.add_zero]
"""
    ln4_neg = """def blissQuadShift (a1 a2 nTot nTarget : Int) : Int :=
  let dn := nTot + nTarget
  a1 * dn + a2 * (dn * dn)

theorem blissQuadShift_zero_on_sector (a1 a2 n : Int) :
    blissQuadShift a1 a2 n n = 0 := by
  simp [blissQuadShift, Int.sub_self, Int.mul_zero, Int.add_zero]
"""
    ln4_view_a = _rename_lean4_vars(ln4_pos, [("a1", "mu1"), ("a2", "mu2")])
    specs.append({
        "task_id": "w18_lean4_04_bliss_number_shift_sector_invariance",
        "domain": "lean4_biology_bliss",
        "language": "lean4",
        "prompt": (
            "In Mathlib-free Lean 4 (`0 Classical.choice`), define `blissQuadShift (a1 a2 nTot nTarget : Int) : Int` "
            "as `a1 * (nTot - nTarget) + a2 * ((nTot - nTarget) * (nTot - nTarget))` and prove "
            "`blissQuadShift_zero_on_sector`: `blissQuadShift a1 a2 n n = 0` for all `a1 a2 n : Int`."
        ),
        "required_theorems": ["blissQuadShift_zero_on_sector"],
        "extra_harness_lean": "example : blissQuadShift 17 (-5) 63 63 = 0 := rfl\n",
        "chosen_code": ln4_pos,
        "rejected_turn1_code": ln4_neg,
        "view_a_prime_code": ln4_view_a,
    })

    # ------------------------------------------------------------------
    # 11. Lean 4 (0 Classical.choice, Cosmology): Quartic Majorana H_8 commuting trap vs SYK scrambler
    # ------------------------------------------------------------------
    ln5_pos = """def majoranaOverlapOdd (maskA maskB : Fin 8 → Bool) : Bool :=
  let shared := ((List.finRange 8).filter (fun k => maskA k && maskB k)).length
  shared % 2 == 1

def m0123 (k : Fin 8) : Bool := k.val < 4
def m0246 (k : Fin 8) : Bool := k.val % 2 == 0
def m0124 (k : Fin 8) : Bool := k.val == 0 || k.val == 1 || k.val == 2 || k.val == 4

theorem majorana_h8_trap_vs_odd_scrambler :
    majoranaOverlapOdd m0123 m0246 = false ∧ majoranaOverlapOdd m0123 m0124 = true := by
  decide
"""
    ln5_neg = """def majoranaOverlapOdd (maskA maskB : Fin 8 → Bool) : Bool :=
  let shared := ((List.finRange 8).filter (fun k => maskA k && maskB k)).length
  shared % 2 == 0

def m0123 (k : Fin 8) : Bool := k.val < 4
def m0246 (k : Fin 8) : Bool := k.val % 2 == 0
def m0124 (k : Fin 8) : Bool := k.val == 0 || k.val == 1 || k.val == 2 || k.val == 4

theorem majorana_h8_trap_vs_odd_scrambler :
    majoranaOverlapOdd m0123 m0246 = false ∧ majoranaOverlapOdd m0123 m0124 = true := by
  decide
"""
    ln5_view_a = _rename_lean4_vars(ln5_pos, [("maskA", "qA"), ("maskB", "qB")])
    specs.append({
        "task_id": "w18_lean4_05_majorana_quartic_parity_ksy_trap",
        "domain": "lean4_cosmology_syk",
        "language": "lean4",
        "prompt": (
            "In Mathlib-free Lean 4 (`0 Classical.choice`), define `majoranaOverlapOdd (maskA maskB : Fin 8 → Bool) : Bool` "
            "returning `true` iff the shared support cardinality is odd, and prove `majorana_h8_trap_vs_odd_scrambler` "
            "distinguishing even-overlap `m0246` (`false`) from odd-overlap `m0124` (`true`) against `m0123`."
        ),
        "required_theorems": ["majorana_h8_trap_vs_odd_scrambler"],
        "extra_harness_lean": "example : majoranaOverlapOdd m0123 m0123 = false := by decide\n",
        "chosen_code": ln5_pos,
        "rejected_turn1_code": ln5_neg,
        "view_a_prime_code": ln5_view_a,
    })

    # ------------------------------------------------------------------
    # 12. Lean 4 (0 Classical.choice, Co-Design): 20 ns FPGA reaction latency 500x faster than 10 us
    # ------------------------------------------------------------------
    ln6_pos = """def serialReactionNs (layers latNs : Nat) : Nat :=
  layers * latNs

theorem fpga20ns_500x_under_10us_fin64 :
    ∀ k : Fin 64, 500 * serialReactionNs (k.val + 1) 20 ≤ serialReactionNs (k.val + 1) 10000 := by
  decide
"""
    ln6_neg = """def serialReactionNs (layers latNs : Nat) : Nat :=
  layers * latNs

theorem fpga20ns_500x_under_10us_fin64 :
    ∀ k : Fin 64, 500 * serialReactionNs (k.val + 1) 40 ≤ serialReactionNs (k.val + 1) 10000 := by
  decide
"""
    ln6_view_a = _rename_lean4_vars(ln6_pos, [("layers", "nSteps"), ("latNs", "tReact")])
    specs.append({
        "task_id": "w18_lean4_06_fpga_20ns_reaction_beats_10us_by_500x",
        "domain": "lean4_fpga_codesign",
        "language": "lean4",
        "prompt": (
            "In Mathlib-free Lean 4 (`0 Classical.choice`), define `serialReactionNs (layers latNs : Nat) := layers * latNs` "
            "and prove `fpga20ns_500x_under_10us_fin64`: `500 * serialReactionNs (k.val + 1) 20 ≤ serialReactionNs (k.val + 1) 10000` "
            "for all `k : Fin 64`."
        ),
        "required_theorems": ["fpga20ns_500x_under_10us_fin64"],
        "extra_harness_lean": "example : serialReactionNs 10 20 = 200 := rfl\n",
        "chosen_code": ln6_pos,
        "rejected_turn1_code": ln6_neg,
        "view_a_prime_code": ln6_view_a,
    })

    return specs


def audit_wave18_disjointness_and_length(specs: list[dict[str, Any]]) -> dict[str, Any]:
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
    for sname in PRIOR_9_SHARDS:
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
            f"Wave 18 shard similarity {max_overall:.4f} >= {MAX_ALLOWED_SIMILARITY} "
            f"(q1={max_q1:.4f}, ood={max_ood:.4f}, hist={max_hist:.4f}, prior={max_prior:.4f})"
        )

    pos_codes = [s["chosen_code"] for s in specs]
    neg_codes = [s["rejected_turn1_code"] for s in specs]
    len_audit = audit_code_length_confounding(pos_codes + neg_codes, [1] * len(specs) + [0] * len(specs))
    if not len_audit["length_deconfounded"]:
        raise RuntimeError(f"Wave 18 shard length confounding audit failed: {len_audit}")

    return {
        "max_similarity_vs_q1_heldout": round(max_q1, 4),
        "max_similarity_vs_ood_w5": round(max_ood, 4),
        "max_similarity_vs_historical_test": round(max_hist, 4),
        "max_similarity_vs_prior_9_shards": round(max_prior, 4),
        "max_similarity_overall": max_overall,
        "threshold": MAX_ALLOWED_SIMILARITY,
        "length_deconfounding_audit": len_audit,
    }


def build_and_seal_wave18_four_domain_shard() -> dict[str, Any]:
    enforce_cpu_only_environment()
    specs = build_wave18_four_domain_specs()
    hygiene = audit_wave18_disjointness_and_length(specs)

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
                raise RuntimeError(f"NC-W18-SHARD VIOLATION: Python Turn-1 candidate passed on {tid}!")
            cat = str(t1_res["diagnostic_category"])
            category_histogram[cat] = category_histogram.get(cat, 0) + 1
            repair_prompt = build_turn2_repair_prompt(task["prompt"], task["rejected_turn1_code"], t1_res)

            t2_res = verify_q1_task_subprocess(t_obj, task["chosen_code"])
            if not t2_res["passed"]:
                raise RuntimeError(f"Wave 18 Python Turn-2 chosen_code failed on {tid}: {t2_res}")

            sym_res = verify_q1_task_subprocess(t_obj, task["view_a_prime_code"])
            if not sym_res["passed"]:
                raise RuntimeError(f"Wave 18 Python View A' failed on {tid}: {sym_res}")

            records.append({
                "task_id": tid,
                "domain": task["domain"],
                "language": "python",
                "split": "train",
                "wave": "wave18_four_domain_quantum_algorithms",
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
                raise RuntimeError(f"NC-W18-SHARD VIOLATION: Lean 4 Turn-1 candidate passed on {tid}!")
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
                raise RuntimeError(f"Wave 18 Lean 4 Turn-2 chosen_code failed on {tid}: {t2_res}")

            sym_res = verify_lean4_quantum_candidate(
                task["view_a_prime_code"],
                req_thms,
                extra_harness_lean=harness,
                forbid_classical_choice=True,
            )
            if not sym_res["passed"] or not sym_res["classical_choice_free"]:
                raise RuntimeError(f"Wave 18 Lean 4 View A' failed on {tid}: {sym_res}")

            records.append({
                "task_id": tid,
                "domain": task["domain"],
                "language": "lean4",
                "split": "train",
                "wave": "wave18_four_domain_quantum_algorithms",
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
        raise RuntimeError("Forbidden lexical string detected in serialized Wave 18 JSONL shard!")

    shard_sha = hashlib.sha256(jsonl_bytes).hexdigest()
    shard_path.write_bytes(jsonl_bytes)

    receipt = {
        "experiment_id": "QC-W18-FOUR-DOMAIN-QUANTUM-ALGORITHMS-V24",
        "milestone": "Q3-17",
        "shard_file": shard_path.name,
        "shard_sha256": shard_sha,
        "wave": "wave18_four_domain_quantum_algorithms",
        "python_tasks_count": python_count,
        "lean4_constructive_tasks_count": lean4_count,
        "preserves_all_9_prior_shards_untouched": True,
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
    rec = build_and_seal_wave18_four_domain_shard()
    print(
        f"Sealed Wave 18 shard {rec['shard_file']} ({rec['sealed_records_count']} triples = "
        f"{rec['python_tasks_count']} Python + {rec['lean4_constructive_tasks_count']} Lean 4) | "
        f"SHA-256: {rec['shard_sha256'][:16]} | "
        f"max_difflib={rec['leakage_audit']['max_similarity_overall']} | "
        f"AUROC(char)={rec['leakage_audit']['length_deconfounding_audit']['auroc_char_length']:.4f} | "
        f"AUROC(line)={rec['leakage_audit']['length_deconfounding_audit']['auroc_line_count']:.4f}"
    )
