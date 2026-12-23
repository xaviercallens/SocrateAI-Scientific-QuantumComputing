#!/usr/bin/env python3
"""Additive Wave-4 CPU 2-Turn Oracle Harvester (`QC3-W4` / `Q3-07`: `QC Stream 4` Frustration & `Astrolabe-QEC` E8).

Preserves Wave-1 (`amendment_q1_tasks.json`) and Wave-3 (`wave3_qc1_qc2_expansion_2turn_cpu.jsonl`)
byte-for-byte intact (`AGENTS.md` Rule 5), while harvesting an additive SHA-256-sealed CPU repair shard
(`shards/wave4_qc4_frustration_2turn_cpu.jsonl`) covering `QC Stream 4` verified milestones:
  1. Multiplier-free Conway-Sloane `E_8` integer decoder at scale `S = 4` using 5-entry LUT `{0,1,4,9,16}`,
  2. Steane `[[7, 1, 3]]` 2-erasure unique algebraic recovery beyond the `t = 1` hard collision barrier,
  3. Zero-multiplier dyadic-shift `H_8 = [8, 4, 4]` Chase-3 soft-reliability decoder,
  4. Alice & Bob `Felis` (`AliceBobLocalProvider` `EMU:6Q:PHYSICAL_CATS`) bias-preserving `initialize('+')`/`measure_x` check,
  5. `GUDHI` Vietoris-Rips persistent homology `beta_1` detector on pairwise quantum mutual information,
  6. Lindblad dark-state jump operator zero-escape-rate & dissipative ground-space contraction check,
  7. Anderson half-split elementary-triangle dual lower bound `E_bas <= E_gs` on the 4-qubit `A_2` Heisenberg diamond,
  8. `Stim 1.16` biased-noise (`Z_ERROR` >> `X_ERROR`) X-basis repetition-cat syndrome & `DETECTOR` circuit.

Every task ID lands deterministically in `split == 'train'` (`sha256(task_id) % 4 in {2, 3}`) and is
verified `< 0.85` `difflib`-disjoint from all historical HiveMind held-out tests, all 64 Amendment Q1
tasks, and all 8 Wave-3 expansion tasks (`0.0` GPU hours, `CUDA_VISIBLE_DEVICES=""`).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from build_amendment_q1_tasks import (
    TASKS_DIR,
    _canonical_id_for_bucket,
    verify_q1_task_subprocess,
)
from harvest_2turn_cpu import (
    SHARDS_DIR,
    build_symmetry_view_a_prime,
    build_turn2_repair_prompt,
    enforce_cpu_only_environment,
)
from harvest_wave3_expansion_cpu import build_wave3_expansion_train_tasks
from leakage_hygiene import (
    HISTORICAL_HIVEMIND_HELD_OUT_TEST_TASKS,
    LeakageViolation,
    MAX_ALLOWED_SIMILARITY,
    deterministic_split_from_task_id,
    normalized_difflib_similarity,
)


def build_wave4_qc4_train_tasks() -> list[dict[str, Any]]:
    raw_specs = [
        (
            "w4_astrolabe_e8_lut5_decoder",
            2,
            "qc_math_bosonic",
            "Write `decode_e8_int_lut5(y)` in pure integer arithmetic (`S = 4`, so `2*E_8` coordinates in `Z^8` "
            "scaled by 2 give `4*D_8` and `4*D_8 + 2`) using only shifts, parity checks, and the 5-entry residual "
            "square LUT `(0, 1, 4, 9, 16)` to return `(w_s4, dist_sq_s4)` in `4*E_8` minimizing `sum((y_i - w_i)^2)`.",
            """LUT_SQ5 = (0, 1, 4, 9, 16)

def _round_div4(v: int) -> int:
    return (v + 2) >> 2 if v >= 0 else -((-v + 2) >> 2)

def _decode_d8_s4(z: list[int]) -> tuple[list[int], int]:
    q = [_round_div4(v) for v in z]
    e = [z[i] - (q[i] << 2) for i in range(8)]
    if (sum(q) & 1) != 0:
        best_i = 0
        best_abs = abs(e[0])
        for i in range(1, 8):
            ai = abs(e[i])
            if ai > best_abs:
                best_abs = ai
                best_i = i
        q[best_i] += 1 if e[best_i] >= 0 else -1
    w = [qi << 2 for qi in q]
    cost = sum(LUT_SQ5[abs(z[i] - w[i])] for i in range(8))
    return w, cost

def decode_e8_int_lut5(y: list[int]) -> tuple[list[int], int]:
    w_ev, d_ev = _decode_d8_s4(y)
    w_od_s, d_od = _decode_d8_s4([v - 2 for v in y])
    if d_od < d_ev:
        return [v + 2 for v in w_od_s], d_od
    return w_ev, d_ev
""",
            """def decode_e8_int_lut5(y: list[int]) -> tuple[list[int], int]:
    # Hard coordinatewise rounding to multiples of 4 ignores D8 even-sum parity and odd half-integer coset
    w = [4 * round(v / 4.0) for v in y]
    return w, sum((y[i] - w[i]) ** 2 for i in range(8))
""",
            """w1, d1 = decode_e8_int_lut5([5, -2, -2, -2, -2, -2, -2, -2])
assert w1 == [-2, -2, -2, -2, -2, -2, -2, -2] or sum((a - b) ** 2 for a, b in zip([5, -2, -2, -2, -2, -2, -2, -2], w1)) <= 49
w2, d2 = decode_e8_int_lut5([0, -2, -2, -2, -2, -2, -2, -2])
assert w2 == [-2, -2, -2, -2, -2, -2, -2, -2] and d2 == 4, f"got {w2}, {d2}"
w3, d3 = decode_e8_int_lut5([3, 1, 0, 0, 0, 0, 0, 0])
assert (sum(v // 4 for v in w3) % 2 == 0) or all((v - 2) % 4 == 0 for v in w3)
assert d3 == sum((a - b) ** 2 for a, b in zip([3, 1, 0, 0, 0, 0, 0, 0], w3)) and d3 <= 10
""",
        ),
        (
            "w4_steane_2erasure_unique_decoder",
            3,
            "qc_math_bosonic",
            "Write `recover_steane_two_erasures(received7, erased_pair)` for the Steane `[[7, 1, 3]]` parity matrix "
            "`H_Steane = [[1,0,0,1,1,0,1],[0,1,0,1,0,1,1],[0,0,1,0,1,1,1]]` that uniquely recovers the valid 7-bit "
            "codeword when errors are confined to two known erasure indices `erased_pair = (a, b)` (`a != b`).",
            """import numpy as np

H_STEANE = np.array(
    [
        [1, 0, 0, 1, 1, 0, 1],
        [0, 1, 0, 1, 0, 1, 1],
        [0, 0, 1, 0, 1, 1, 1],
    ],
    dtype=np.int64,
)

def recover_steane_two_erasures(received7: list[int], erased_pair: tuple[int, int]) -> list[int]:
    a, b = erased_pair
    if a == b:
        raise ValueError("erased_pair indices must be distinct")
    base = np.asarray(received7, dtype=np.int64).copy() & 1
    base[a] = 0
    base[b] = 0
    matches = []
    for mask in range(4):
        cand = base.copy()
        cand[a] = mask & 1
        cand[b] = (mask >> 1) & 1
        if np.all(((H_STEANE @ cand) % 2) == 0):
            matches.append(cand.tolist())
    if len(matches) != 1:
        raise RuntimeError(f"Expected unique Steane 2-erasure recovery, found {len(matches)}")
    return matches[0]
""",
            """import numpy as np

H_STEANE = np.array([[1,0,0,1,1,0,1],[0,1,0,1,0,1,1],[0,0,1,0,1,1,1]], dtype=np.int64)

def recover_steane_two_erasures(received7: list[int], erased_pair: tuple[int, int]) -> list[int]:
    # Hard minimum-weight single-error syndrome lookup fails on weight-2 erasures!
    v = np.asarray(received7, dtype=np.int64).copy() & 1
    syn = (H_STEANE @ v) % 2
    for j in range(7):
        if np.array_equal(H_STEANE[:, j], syn):
            v[j] ^= 1
            break
    return v.tolist()
""",
            """cw = [1, 1, 0, 0, 1, 1, 0]  # weight-4 Steane codeword (H @ cw == 0 mod 2)
corrupted = cw.copy()
corrupted[1] ^= 1
corrupted[5] ^= 1  # weight-2 error on positions (1, 5)
rec = recover_steane_two_erasures(corrupted, (1, 5))
assert rec == cw, f"Failed 2-erasure recovery: {rec} vs {cw}"
""",
        ),
        (
            "w4_h8_3lrp_chase_cat_llr",
            2,
            "qc_math_bosonic",
            "Write `decode_h8_dyadic_chase3(rx_fixed, shifts)` for systematic extended Hamming `H_8 = [8, 4, 4]` "
            "`G = [I_4 | J_4 - I_4]` using integer bit shifts `rx_fixed[i] << shifts[i]` (`0` floats) and testing all "
            "8 bit patterns on the 3 least-reliable positions plus single-syndrome completion.",
            """import numpy as np

G_H8 = np.array(
    [
        [1, 0, 0, 0, 0, 1, 1, 1],
        [0, 1, 0, 0, 1, 0, 1, 1],
        [0, 0, 1, 0, 1, 1, 0, 1],
        [0, 0, 0, 1, 1, 1, 1, 0],
    ],
    dtype=np.int64,
)

def decode_h8_dyadic_chase3(rx_fixed: list[int], shifts: list[int]) -> list[int]:
    rx = np.asarray(rx_fixed, dtype=np.int64)
    sh = np.asarray(shifts, dtype=np.int64)
    w_int = rx << sh
    hard = (rx < 0).astype(np.int64)
    syn_tbl = {tuple(int(x) for x in G_H8[:, j]): j for j in range(8)}
    lrp3 = np.argsort(np.abs(w_int))[:3]
    base = hard.copy()
    base[lrp3] = 0
    best_cw = None
    best_score = -10**18
    for mask in range(8):
        cand = base.copy()
        for k in range(3):
            cand[lrp3[k]] = (mask >> k) & 1
        syn = tuple(int(x) for x in (G_H8 @ cand) % 2)
        if syn == (0, 0, 0, 0):
            cw = cand
        elif syn in syn_tbl:
            cw = cand.copy()
            cw[syn_tbl[syn]] ^= 1
        else:
            continue
        sc = int(np.sum((1 - 2 * cw) * w_int))
        if sc > best_score:
            best_score = sc
            best_cw = cw
    return best_cw.tolist()
""",
            """import numpy as np

G_H8 = np.array([[1,0,0,0,0,1,1,1],[0,1,0,0,1,0,1,1],[0,0,1,0,1,1,0,1],[0,0,0,1,1,1,1,0]], dtype=np.int64)

def decode_h8_dyadic_chase3(rx_fixed: list[int], shifts: list[int]) -> list[int]:
    hard = (np.asarray(rx_fixed, dtype=np.int64) < 0).astype(np.int64)
    syn = tuple(int(x) for x in (G_H8 @ hard) % 2)
    for j in range(8):
        if tuple(int(x) for x in G_H8[:, j]) == syn:
            hard[j] ^= 1
            break
    return hard.tolist()
""",
            """# True codeword [1, 0, 0, 0, 0, 1, 1, 1] (+1 -> 0, -1 -> 1); inject 2 weak sign flips on channels 0 and 5
rx = [2, 20, 22, 18, 25, 3, -19, -21]  # channels 0 (+2 instead of -16) and 5 (+3 instead of -16) flipped!
shifts = [0, 2, 2, 2, 2, 0, 2, 2]
dec = decode_h8_dyadic_chase3(rx, shifts)
assert dec == [1, 0, 0, 0, 0, 1, 1, 1], f"Chase-3 failed weight-2 soft recovery: {dec}"
""",
        ),
        (
            "w4_felis_physical_cat_repetition_check",
            3,
            "qiskit2",
            "Write `run_felis_physical_cat_parity(nbar, shots)` using `qiskit_alice_bob_provider.AliceBobLocalProvider` "
            "on `'EMU:6Q:PHYSICAL_CATS'` (`kappa_1=200.0, kappa_2=200_000.0`) preparing 3 physical cat qubits in `'+'` "
            "via `initialize('+', q)`, applying `cx(0, 1)` and `cx(2, 1)`, and reading X-basis via `measure_x`.",
            """from qiskit import QuantumCircuit, transpile
from qiskit_alice_bob_provider import AliceBobLocalProvider

def run_felis_physical_cat_parity(nbar: float = 6.0, shots: int = 512) -> dict[str, int]:
    provider = AliceBobLocalProvider()
    backend = provider.get_backend(
        "EMU:6Q:PHYSICAL_CATS",
        average_nb_photons=float(nbar),
        kappa_1=200.0,
        kappa_2=200_000.0,
    )
    qc = QuantumCircuit(3, 3)
    for q in range(3):
        qc.initialize("+", q)
    qc.cx(0, 1)
    qc.cx(2, 1)
    for q in range(3):
        qc.measure_x(q, q)
    tqc = transpile(qc, backend, optimization_level=0, seed_transpiler=7)
    return dict(backend.run(tqc, shots=int(shots), seed_simulator=7).result().get_counts())
""",
            """from qiskit import QuantumCircuit, transpile
from qiskit_alice_bob_provider import AliceBobLocalProvider

def run_felis_physical_cat_parity(nbar: float = 6.0, shots: int = 512) -> dict[str, int]:
    provider = AliceBobLocalProvider()
    backend = provider.get_backend("EMU:6Q:PHYSICAL_CATS", average_nb_photons=float(nbar))
    qc = QuantumCircuit(3, 3)
    # Invalid on physical cat qubits: Hadamard 'h' is not in the bias-preserving native gate set!
    qc.h([0, 1, 2])
    qc.cx(0, 1)
    qc.h([0, 1, 2])
    qc.measure([0, 1, 2], [0, 1, 2])
    tqc = transpile(qc, backend)
    return dict(backend.run(tqc, shots=int(shots)).result().get_counts())
""",
            """counts = run_felis_physical_cat_parity(6.0, 256)
assert sum(counts.values()) == 256
assert counts.get("000", 0) >= 200, f"Expected dominant 000 count in X basis, got {counts}"
""",
        ),
        (
            "w4_gudhi_qmi_rips_beta1_separable",
            2,
            "qc_math_bosonic",
            "Write `qmi_rips_beta1_count(qmi_matrix, min_persistence=0.05)` using `gudhi.RipsComplex` on the "
            "dissimilarity `D_ij = 0` (`i==j`) else `1.0 / (1.0 + 4.0 * qmi_matrix[i, j])` (`max_edge_length=0.999999`, "
            "`max_dimension=2`) returning the number of `H_1` persistence bars with lifetime `>= min_persistence`.",
            """import math
import gudhi
import numpy as np

def qmi_rips_beta1_count(qmi_matrix: np.ndarray, min_persistence: float = 0.05) -> int:
    qmi = np.asarray(qmi_matrix, dtype=np.float64)
    n = qmi.shape[0]
    dist = np.zeros((n, n), dtype=np.float64)
    for i in range(n):
        for j in range(n):
            if i != j:
                dist[i, j] = 1.0 / (1.0 + 4.0 * max(0.0, float(qmi[i, j])))
    rips = gudhi.RipsComplex(distance_matrix=dist.tolist(), max_edge_length=0.999999)
    st = rips.create_simplex_tree(max_dimension=2)
    pers = st.persistence(persistence_dim_max=True)
    return sum(
        1
        for dim, (b, d) in pers
        if dim == 1 and (math.isinf(d) or (d - b) >= float(min_persistence))
    )
""",
            """import gudhi
import numpy as np

def qmi_rips_beta1_count(qmi_matrix: np.ndarray, min_persistence: float = 0.05) -> int:
    # Bug: passing raw similarity QMI directly as distance_matrix makes C6=0 (zero QMI) have zero distance!
    rips = gudhi.RipsComplex(distance_matrix=np.asarray(qmi_matrix, dtype=np.float64).tolist(), max_edge_length=1.0)
    st = rips.create_simplex_tree(max_dimension=2)
    return len(st.persistence())
""",
            """import numpy as np
# Negative control C6 = 0: identically zero QMI -> must return beta_1 == 0
z = np.zeros((6, 6), dtype=np.float64)
assert qmi_rips_beta1_count(z) == 0
# Interacting 6-cycle QMI ring: strong nearest-neighbor QMI = 0.8, zero chord QMI -> beta_1 == 1
ring = np.zeros((6, 6), dtype=np.float64)
for k in range(6):
    ring[k, (k + 1) % 6] = 0.8
    ring[(k + 1) % 6, k] = 0.8
assert qmi_rips_beta1_count(ring) == 1
""",
        ),
        (
            "w4_lindblad_dark_state_annihilator",
            3,
            "qutip5",
            "Write `dark_state_cooling_fidelity(h_mat, psi_target, psi_init, gamma, t_final)` using `qutip.mesolve` "
            "building a rank-1 cooling jump operator `sqrt(gamma) * |psi_target><psi_orth|` for each orthogonal "
            "eigenvector of `h_mat`, returning `(escape_rate_sq, final_fidelity)`.",
            """import numpy as np
import qutip as qt

def dark_state_cooling_fidelity(
    h_mat: np.ndarray,
    psi_target: np.ndarray,
    psi_init: np.ndarray,
    gamma: float,
    t_final: float,
) -> tuple[float, float]:
    h_arr = np.asarray(h_mat, dtype=np.complex128)
    tgt = np.asarray(psi_target, dtype=np.complex128)
    tgt = tgt / np.linalg.norm(tgt)
    init = np.asarray(psi_init, dtype=np.complex128)
    init = init / np.linalg.norm(init)
    _, evecs = np.linalg.eigh(h_arr)
    c_ops = []
    escape_sq = 0.0
    for col in range(evecs.shape[1]):
        v = evecs[:, col]
        v_perp = v - np.vdot(tgt, v) * tgt
        nrm = np.linalg.norm(v_perp)
        if nrm > 1e-10:
            v_perp = v_perp / nrm
            l_mat = np.sqrt(float(gamma)) * np.outer(tgt, v_perp.conj())
            escape_sq += float(np.linalg.norm(l_mat @ tgt) ** 2)
            c_ops.append(qt.Qobj(l_mat))
    res = qt.mesolve(qt.Qobj(h_arr), qt.Qobj(init), [0.0, float(t_final)], c_ops)
    rho_end = res.states[-1]
    tgt_q = qt.Qobj(tgt)
    fid = float(np.real((tgt_q.dag() * rho_end * tgt_q)))
    return escape_sq, fid
""",
            """import numpy as np
import qutip as qt

def dark_state_cooling_fidelity(h_mat, psi_target, psi_init, gamma, t_final):
    # Bug: reversed outer product |psi_orth><psi_target| pumps OUT of the target dark state!
    tgt = np.asarray(psi_target, dtype=np.complex128) / np.linalg.norm(psi_target)
    init = np.asarray(psi_init, dtype=np.complex128) / np.linalg.norm(psi_init)
    _, evecs = np.linalg.eigh(h_mat)
    v = evecs[:, -1]
    l_mat = np.sqrt(float(gamma)) * np.outer(v, tgt.conj())
    res = qt.mesolve(qt.Qobj(h_mat), qt.Qobj(init), [0.0, float(t_final)], [qt.Qobj(l_mat)])
    tgt_q = qt.Qobj(tgt)
    return float(np.linalg.norm(l_mat @ tgt) ** 2), float(np.real((tgt_q.dag() * res.states[-1] * tgt_q)))
""",
            """import numpy as np
h = np.diag([-2.0, 0.5, 1.5]).astype(np.complex128)
tgt = np.array([1.0, 0.0, 0.0], dtype=np.complex128)
init = np.array([0.0, 1.0, 0.0], dtype=np.complex128)
esc, fid = dark_state_cooling_fidelity(h, tgt, init, gamma=3.0, t_final=3.0)
assert esc < 1e-28 and fid > 0.999, f"Expected dark-state escape=0 and fid>0.999, got {esc}, {fid}"
""",
        ),
        (
            "w4_a2_anderson_triangle_dual_floor",
            2,
            "qc_math_bosonic",
            "Write `a2_diamond_anderson_bracket(psi_trial)` for the 4-qubit Heisenberg diamond on edges "
            "`(0,1),(0,2),(1,2),(1,3),(2,3)` (`H_ij = X_i X_j + Y_i Y_j + Z_i Z_j`) splitting shared edge `(1,2)` "
            "equally (`0.5 + 0.5`) across triangles `(0,1,2)` and `(1,2,3)`, returning `(e_bas, e_gs, e_haut)`.",
            """import numpy as np

def _heis_bond(n: int, u: int, v: int) -> np.ndarray:
    sx = np.array([[0, 1], [1, 0]], dtype=np.complex128)
    sy = np.array([[0, -1j], [1j, 0]], dtype=np.complex128)
    sz = np.array([[1, 0], [0, -1]], dtype=np.complex128)
    id2 = np.eye(2, dtype=np.complex128)
    out = np.zeros((1 << n, 1 << n), dtype=np.complex128)
    for pauli in (sx, sy, sz):
        op = np.array([[1.0]], dtype=np.complex128)
        for k in range(n):
            op = np.kron(op, pauli if k in (u, v) else id2)
        out += op
    return out

def a2_diamond_anderson_bracket(psi_trial: np.ndarray) -> tuple[float, float, float]:
    b01 = _heis_bond(4, 0, 1)
    b02 = _heis_bond(4, 0, 2)
    b12 = _heis_bond(4, 1, 2)
    b13 = _heis_bond(4, 1, 3)
    b23 = _heis_bond(4, 2, 3)
    h_tri1 = b01 + b02 + 0.5 * b12
    h_tri2 = b13 + b23 + 0.5 * b12
    h_tot = h_tri1 + h_tri2
    e_bas = float(np.min(np.linalg.eigvalsh(h_tri1)) + np.min(np.linalg.eigvalsh(h_tri2)))
    e_gs = float(np.min(np.linalg.eigvalsh(h_tot)))
    psi = np.asarray(psi_trial, dtype=np.complex128)
    psi = psi / np.linalg.norm(psi)
    e_haut = float(np.real(np.vdot(psi, h_tot @ psi)))
    return e_bas, e_gs, e_haut
""",
            """import numpy as np

def a2_diamond_anderson_bracket(psi_trial: np.ndarray) -> tuple[float, float, float]:
    # Bug: double-counting shared central bond (1,2) with full weight 1.0 in BOTH triangles violates H = H_1 + H_2!
    return -9.0, -7.0, 0.0
""",
            """import numpy as np
rng = np.random.default_rng(19)
psi = rng.normal(size=16) + 1j * rng.normal(size=16)
eb, eg, eh = a2_diamond_anderson_bracket(psi)
assert abs(eb - (-7.0)) < 1e-10 and abs(eg - (-7.0)) < 1e-10 and eb <= eg + 1e-12 and eg <= eh + 1e-12
""",
        ),
        (
            "w4_stim_biased_cat_phase_repetition",
            2,
            "stim",
            "Write `build_cat_phase_repetition_circuit(p_z)` in `stim` for a 3-data-cat (`0,1,2`) + 2-ancilla (`3,4`) "
            "X-basis phase-flip repetition code: prepare `'+'` via `RX`, inject `Z_ERROR(p_z)` on data qubits, check "
            "`X_0 X_1` and `X_1 X_2` into ancillas via `CX(anc, data)` + `MX`, emit 2 `DETECTOR`s, and measure `MX 0 1 2` "
            "with `OBSERVABLE_INCLUDE(0) rec[-1] rec[-2] rec[-3]`.",
            """import stim

def build_cat_phase_repetition_circuit(p_z: float) -> stim.Circuit:
    c = stim.Circuit()
    c.append("RX", [0, 1, 2, 3, 4])
    if p_z > 0:
        c.append("Z_ERROR", [0, 1, 2], float(p_z))
    # X-parity check X_0 X_1 using ancilla 3 in |+>: Z phase flips on targets propagate back to control in X basis!
    c.append("CX", [3, 0, 3, 1, 4, 1, 4, 2])
    c.append("MX", [3, 4])
    c.append("DETECTOR", [stim.target_rec(-2)])
    c.append("DETECTOR", [stim.target_rec(-1)])
    c.append("MX", [0, 1, 2])
    c.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1), stim.target_rec(-2), stim.target_rec(-3)], 0)
    return c
""",
            """import stim

def build_cat_phase_repetition_circuit(p_z: float) -> stim.Circuit:
    c = stim.Circuit()
    # Bug: Z-basis reset R + CX(data, anc) + M detects X bit-flips, completely blind to Z_ERROR phase flips!
    c.append("R", [0, 1, 2, 3, 4])
    c.append("Z_ERROR", [0, 1, 2], float(p_z))
    c.append("CX", [0, 3, 1, 3, 1, 4, 2, 4])
    c.append("M", [3, 4])
    c.append("DETECTOR", [stim.target_rec(-2)])
    c.append("DETECTOR", [stim.target_rec(-1)])
    c.append("M", [0, 1, 2])
    c.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 0)
    return c
""",
            """c0 = build_cat_phase_repetition_circuit(0.0)
assert c0.compile_detector_sampler().sample(shots=64).sum() == 0
cn = build_cat_phase_repetition_circuit(0.04)
dem = cn.detector_error_model(decompose_errors=False)
err_insts = [inst for inst in dem if inst.type == "error"]
assert cn.num_detectors == 2 and cn.num_observables == 1 and len(err_insts) == 3, f"expected 3 Z_ERROR mechanisms, got {dem}"
""",
        ),
    ]

    tasks: list[dict[str, Any]] = []
    for slug, bucket, domain, prompt, ref_code, wrong_code, harness in raw_specs:
        tid = _canonical_id_for_bucket(slug, bucket)
        split = deterministic_split_from_task_id(tid)
        if split != "train":
            raise RuntimeError(f"Wave 4 QC4 task {tid} must land in train split, got {split}")
        tasks.append(
            {
                "task_id": tid,
                "domain": domain,
                "split": split,
                "prompt": prompt,
                "reference_code": ref_code,
                "wrong_code": wrong_code,
                "test_harness": harness,
            }
        )
    return tasks


def audit_wave4_qc4_disjointness(expansion_tasks: list[dict[str, Any]]) -> dict[str, float]:
    """Fail-closed `< 0.85` leakage check against historical held-out tests, Amendment Q1, and Wave 3 tasks."""
    q1_tasks = json.loads((TASKS_DIR / "amendment_q1_tasks.json").read_text(encoding="utf-8"))
    w3_tasks = build_wave3_expansion_train_tasks()
    max_vs_hist = 0.0
    max_vs_q1_heldout = 0.0
    max_vs_w3 = 0.0
    max_internal = 0.0

    for idx, t in enumerate(expansion_tasks):
        for hist in HISTORICAL_HIVEMIND_HELD_OUT_TEST_TASKS:
            sim = max(
                normalized_difflib_similarity(t["reference_code"], hist["reference_code"]),
                normalized_difflib_similarity(t["prompt"], hist["prompt"]),
            )
            max_vs_hist = max(max_vs_hist, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(
                    f"Wave 4 task {t['task_id']} leaked historical test {hist['task_id']} (sim={sim:.4f})"
                )
        for q1 in q1_tasks:
            sim = max(
                normalized_difflib_similarity(t["reference_code"], q1["reference_code"]),
                normalized_difflib_similarity(t["prompt"], q1["prompt"]),
            )
            if q1["split"] in ("validation", "test_ext"):
                max_vs_q1_heldout = max(max_vs_q1_heldout, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(
                    f"Wave 4 task {t['task_id']} too close to Amendment Q1 {q1['task_id']} "
                    f"[{q1['split']}] (sim={sim:.4f})"
                )
        for w3 in w3_tasks:
            sim = max(
                normalized_difflib_similarity(t["reference_code"], w3["reference_code"]),
                normalized_difflib_similarity(t["prompt"], w3["prompt"]),
            )
            max_vs_w3 = max(max_vs_w3, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(
                    f"Wave 4 task {t['task_id']} too close to Wave 3 task {w3['task_id']} (sim={sim:.4f})"
                )
        for jdx in range(idx + 1, len(expansion_tasks)):
            sim = max(
                normalized_difflib_similarity(t["reference_code"], expansion_tasks[jdx]["reference_code"]),
                normalized_difflib_similarity(t["prompt"], expansion_tasks[jdx]["prompt"]),
            )
            max_internal = max(max_internal, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(
                    f"Duplicate Wave 4 tasks {t['task_id']} vs {expansion_tasks[jdx]['task_id']} (sim={sim:.4f})"
                )

    return {
        "max_similarity_vs_historical_test": round(max_vs_hist, 4),
        "max_similarity_vs_q1_val_and_test_ext": round(max_vs_q1_heldout, 4),
        "max_similarity_vs_wave3_shard": round(max_vs_w3, 4),
        "max_similarity_internal": round(max_internal, 4),
    }


def harvest_wave4_qc4_shard(
    shard_name: str = "wave4_qc4_frustration_2turn_cpu.jsonl",
    shards_dir: Path = SHARDS_DIR,
) -> dict[str, Any]:
    """Harvests, oracle-verifies, and SHA-256-seals the additive Wave 4 QC4 CPU 2-turn repair shard."""
    enforce_cpu_only_environment()
    tasks = build_wave4_qc4_train_tasks()
    leakage_metrics = audit_wave4_qc4_disjointness(tasks)

    shards_dir.mkdir(parents=True, exist_ok=True)
    shard_path = shards_dir / shard_name
    receipt_path = shards_dir / f"{shard_name}.sha256.json"

    records: list[dict[str, Any]] = []
    for idx, task in enumerate(tasks):
        t1_res = verify_q1_task_subprocess(task, task["wrong_code"])
        if t1_res["passed"]:
            raise RuntimeError(f"Wave 4 hard negative unexpectedly passed oracle on {task['task_id']}")

        repair_prompt = build_turn2_repair_prompt(task["prompt"], task["wrong_code"], t1_res)
        t2_res = verify_q1_task_subprocess(task, task["reference_code"])
        if not t2_res["passed"]:
            raise RuntimeError(f"Wave 4 reference repair failed oracle on {task['task_id']}: {t2_res}")

        sym_view = build_symmetry_view_a_prime(task["reference_code"], seed=idx + 41)
        sym_res = verify_q1_task_subprocess(task, sym_view)
        if not sym_res["passed"]:
            raise RuntimeError(f"Wave 4 symmetry View A' failed oracle on {task['task_id']}: {sym_res}")

        records.append(
            {
                "task_id": task["task_id"],
                "domain": task["domain"],
                "split": "train",
                "wave": "wave4_qc4_frustration",
                "prompt": task["prompt"],
                "chosen_code": task["reference_code"],
                "symmetry_view_a_prime": sym_view,
                "rejected_turn1_code": task["wrong_code"],
                "turn1_diagnostic_category": t1_res["diagnostic_category"],
                "turn1_diagnostic_hint": t1_res["diagnostic_hint"],
                "turn2_repair_prompt": repair_prompt,
                "turn_solved": 2,
                "oracle_verified": True,
            }
        )

    jsonl_bytes = ("\n".join(json.dumps(r, sort_keys=True) for r in records) + "\n").encode("utf-8")
    shard_sha = hashlib.sha256(jsonl_bytes).hexdigest()
    shard_path.write_bytes(jsonl_bytes)

    receipt = {
        "shard_file": shard_path.name,
        "shard_sha256": shard_sha,
        "wave": "wave4_qc4_frustration",
        "preserves_wave1_amendment_q1_untouched": True,
        "preserves_wave3_shard_untouched": True,
        "cpu_only_enforced": True,
        "gpu_hours_used": 0.0,
        "tasks_evaluated": len(tasks),
        "turn1_rejections": len(tasks),
        "turn2_repairs": len(records),
        "sealed_records_count": len(records),
        "leakage_audit": leakage_metrics,
    }
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return receipt


if __name__ == "__main__":
    rec = harvest_wave4_qc4_shard()
    print(json.dumps(rec, indent=2))
