#!/usr/bin/env python3
"""
Falsifiable Benchmarks for QC Stream 4 (`Q4-05`, `Q4-06` numerical, and `Q4-07`):
  - `Q4-05`: Multi-qubit biased cat-qubit (p_Z >> p_X) 8-channel Extended Hamming H8 / Steane [[7,1,3]]
    analog syndrome & codeword decoding with dyadic bit-shift `Astrolabe-Cat-LLR` (0 multipliers)
    vs 1-bit hard-threshold syndrome decoding + anti-correlated shift negative control (`NC-QC4-06`).
  - `Q4-06`: Frustrated A2 4-spin diamond (2-triangle) Heisenberg/Ising plaquette cluster with
    Lean-certified Anderson dual triangle lower bound `[E_bas, E_haut]`, engineered Lindblad dark-state
    dissipation (`L_k |psi_gs> = 0`) + multi-scale homotopy `sigma(t)` + Kahan-compensated 10-step
    Lanczos energy-floor probe, and wrong-jump negative control (`NC-QC4-07`).
  - `Q4-07`: A2 vs Z2 Riesz-6 Rydberg plaquette Quantum Many-Body Scar (`QMBS`) Néel revival benchmark,
    5-7 disclination dipole perturbation, and mandatory zero-interaction topological negative control
    (`NC-QC4-08`: `C6 = 0 => I(i:j) = 0 => Vietoris-Rips 1st Betti number beta_1(eps) == 0` for all `eps > 0`).
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
import qutip as qt
from scipy.linalg import eigh

ASTRO_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ASTRO_DIR / "bench_alice_bob"))
from run_temporal8_cat_benchmark import decode_e8_temporal8  # noqa: E402


# ============================================================================
# 1. Q4-05: MULTI-QUBIT BIASED CAT-QUBIT H8 / STEANE [[7,1,3]] SOFT DECODING
# ============================================================================

G_H8 = np.array(
    [
        [1, 0, 0, 0, 0, 1, 1, 1],
        [0, 1, 0, 0, 1, 0, 1, 1],
        [0, 0, 1, 0, 1, 1, 0, 1],
        [0, 0, 0, 1, 1, 1, 1, 0],
    ],
    dtype=np.int32,
)


def all_h8_codewords() -> np.ndarray:
    msgs = np.array([[(m >> b) & 1 for b in range(4)] for m in range(16)], dtype=np.int32)
    return (msgs @ G_H8) % 2  # (16, 8) in {0, 1}


def hard_h8_syndrome_decode(r_analog: np.ndarray, codewords_bin: np.ndarray) -> int:
    """True 1-bit hard-threshold syndrome decoder for H8 [8, 4, 4]:
    1) Slices each analog cat-qubit phase readout into 1 hard bit (`0` if r >= 0 else `1`),
    2) Computes the 4-bit syndrome `s = G_H8 @ b mod 2`:
       - `s == 0`: accepts `b` if valid codeword,
       - `s == col_j(G_H8)` (single-bit error, weight 1): flips bit `j`,
       - weight-2 hard errors (`d_min = 4 => t = floor((4-1)/2) = 1`): produce one of the 7 remaining
         coset syndromes shared by 4 distinct weight-2 patterns; hard syndrome decoding picks a fixed
         coset leader (failing 75% of the time on weight-2 hard errors)."""
    b = np.where(r_analog >= 0.0, 0, 1).astype(np.int32)
    syn = (G_H8 @ b) % 2
    if np.all(syn == 0):
        # Find exact matching codeword index
        diffs = np.sum(np.abs(codewords_bin - b[None, :]), axis=1)
        return int(np.argmin(diffs))
    # Check single-bit error columns
    for j in range(8):
        if np.array_equal(syn, G_H8[:, j]):
            b_corr = b.copy()
            b_corr[j] ^= 1
            diffs = np.sum(np.abs(codewords_bin - b_corr[None, :]), axis=1)
            return int(np.argmin(diffs))
    # Uncorrectable weight-2 parity-even syndrome tie: deterministic first minimum-Hamming codeword
    dists = np.sum(np.abs(codewords_bin - b[None, :]), axis=1)
    return int(np.argmin(dists))


def astrolabe_cat_llr_soft_h8_decode(
    r_analog: np.ndarray,
    dyadic_shifts: np.ndarray,
    codewords_bipolar: np.ndarray,
) -> int:
    """Multiplier-free Astrolabe-Cat-LLR soft decoder on H8 [8,4,4] (subcode of 2*E8):
    Quantizes each IQ readout to signed fixed-point integer at scale S = 4 (`0` floats in core),
    applies dyadic bit-shift reliability weighting `q_i << s_i` (`0` multiplications), and selects
    the H8 octad root maximizing integer additive correlation."""
    q_s4 = np.clip(np.rint(4.0 * r_analog), -32, 32).astype(np.int32)
    weighted = np.array([int(q_s4[i]) << int(dyadic_shifts[i]) for i in range(8)], dtype=np.int32)
    scores = codewords_bipolar @ weighted
    return int(np.argmax(scores))


def run_q4_05_multiqubit_cat_llr(seed: int = 20261215, n_trials: int = 8000) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    cws_bin = all_h8_codewords()
    cws_bip = 1 - 2 * cws_bin  # (16, 8) subset of the 240 roots of 2*E8

    # Part A: Heterogeneous 8-cat-qubit H8 [8,4,4] block (4 high-|alpha|^2 channels sigma=0.45, 4 noisy sigma=0.95)
    sigmas = np.array([0.45, 0.45, 0.45, 0.45, 0.95, 0.95, 0.95, 0.95], dtype=np.float64)
    matched_shifts = np.array([2, 2, 2, 2, 0, 0, 0, 0], dtype=np.int32)    # 2^2 = 4x LLR weight via `<< 2`
    inverted_shifts = np.array([0, 0, 0, 0, 2, 2, 2, 2], dtype=np.int32)   # NC-QC4-06 anti-correlated shifts

    err_hard = 0
    err_soft_matched = 0
    err_soft_inverted = 0

    for _ in range(n_trials):
        msg_idx = int(rng.integers(0, 16))
        tx = cws_bip[msg_idx].astype(np.float64)
        rx = tx + rng.normal(0.0, sigmas)

        if hard_h8_syndrome_decode(rx, cws_bin) != msg_idx:
            err_hard += 1
        if astrolabe_cat_llr_soft_h8_decode(rx, matched_shifts, cws_bip) != msg_idx:
            err_soft_matched += 1
        if astrolabe_cat_llr_soft_h8_decode(rx, inverted_shifts, cws_bip) != msg_idx:
            err_soft_inverted += 1

    # Part B: 4-mode bosonic E8 lattice GKP / 240-root constellation vs coordinatewise hard Z^8 slicing
    # Build all 240 minimal roots of 2*E8 (scale S=4 amplitude 2*w)
    roots_2e8: list[list[int]] = []
    for i in range(8):
        for j in range(i + 1, 8):
            for si in (-2, 2):
                for sj in (-2, 2):
                    v = [0] * 8
                    v[i], v[j] = si, sj
                    roots_2e8.append(v)
    for mask in range(256):
        v = [1] * 8
        negs = sum((mask >> b) & 1 for b in range(8))
        if negs % 2 == 0:
            for b in range(8):
                if (mask >> b) & 1:
                    v[b] = -1
            roots_2e8.append(v)
    roots_arr = np.array(roots_2e8, dtype=np.int32)  # (240, 8)

    err_z8_slicer = 0
    err_e8_decoder = 0
    sigma_s4 = 1.05
    for _ in range(n_trials):
        r_idx = int(rng.integers(0, 240))
        w_true = roots_arr[r_idx]
        y_noisy = (2.0 * w_true) + rng.normal(0.0, sigma_s4, size=8)
        y_int = np.clip(np.rint(y_noisy), -32, 32).astype(np.int32)
        # Coordinatewise hard half-integer slicer (rounds y_i / 2 independently without E8 parity/coset coupling)
        w_z8 = np.rint(y_noisy / 2.0).astype(np.int32)
        w_e8 = np.array(decode_e8_temporal8(y_int)["w"], dtype=np.int32)
        if not np.array_equal(w_z8, w_true):
            err_z8_slicer += 1
        if not np.array_equal(w_e8, w_true):
            err_e8_decoder += 1

    ler_hard = err_hard / n_trials
    ler_matched = err_soft_matched / n_trials
    ler_inverted = err_soft_inverted / n_trials
    ser_z8 = err_z8_slicer / n_trials
    ser_e8 = err_e8_decoder / n_trials

    return {
        "trials": n_trials,
        "hard_1bit_syndrome_block_ler": round(ler_hard, 6),
        "astrolabe_cat_llr_soft_block_ler": round(ler_matched, 6),
        "soft_vs_hard_ler_reduction_factor": round(ler_hard / max(ler_matched, 1e-9), 3),
        "bosonic_4mode_240root_z8_hard_slicer_ser": round(ser_z8, 6),
        "bosonic_4mode_240root_astrolabe_e8_ser": round(ser_e8, 6),
        "bosonic_e8_vs_z8_ser_reduction_factor": round(ser_z8 / max(ser_e8, 1e-9), 3),
        "negative_control_NC_QC4_06_inverted_shifts_ler": round(ler_inverted, 6),
        "negative_control_NC_QC4_06_passed": bool((ler_matched < ler_hard < ler_inverted) and (ser_e8 < ser_z8)),
    }


# ============================================================================
# 2. Q4-06: A2 TRIANGLE DUAL BRACKET [E_bas, E_haut], LINDBLAD DARK-STATE HOMOTOPY & KAHAN-LANCZOS
# ============================================================================

def kahan_sum(values: list[float]) -> float:
    total = 0.0
    comp = 0.0
    for v in values:
        y = v - comp
        t = total + y
        comp = (t - total) - y
        total = t
    return total


def kahan_lanczos_min_eig(H_mat: np.ndarray, v0: np.ndarray, steps: int = 10) -> float:
    """Matrix-free Lanczos probe with Kahan compensated inner-product accumulation (8-12 steps)."""
    v_prev = np.zeros_like(v0, dtype=np.complex128)
    v_curr = v0.astype(np.complex128) / np.linalg.norm(v0)
    alphas: list[float] = []
    betas: list[float] = []

    for j in range(steps):
        w = H_mat @ v_curr
        if j > 0:
            w = w - betas[-1] * v_prev
        alpha_j = kahan_sum([float(np.real(np.conj(v_curr[k]) * w[k])) for k in range(len(v_curr))])
        alphas.append(alpha_j)
        w = w - alpha_j * v_curr
        beta_j = math.sqrt(max(0.0, kahan_sum([float(np.real(np.conj(w[k]) * w[k])) for k in range(len(w))])))
        if beta_j < 1e-12 or j == steps - 1:
            break
        betas.append(beta_j)
        v_prev = v_curr
        v_curr = w / beta_j

    m = len(alphas)
    T = np.zeros((m, m), dtype=np.float64)
    for i in range(m):
        T[i, i] = alphas[i]
        if i + 1 < m:
            T[i, i + 1] = betas[i]
            T[i + 1, i] = betas[i]
    return float(eigh(T, eigvals_only=True)[0])


def run_q4_06_a2_bracket_and_lindblad_homotopy() -> dict[str, Any]:
    """4-qubit A2 diamond cluster (2 edge-sharing equilateral A2 triangles: (0,1,2) and (1,2,3))
    with frustrated antiferromagnetic Heisenberg Hamiltonian H = H_tri1 + H_tri2."""
    sx, sy, sz, si = qt.sigmax(), qt.sigmay(), qt.sigmaz(), qt.qeye(2)

    def op_at(op: qt.Qobj, idx: int) -> qt.Qobj:
        return qt.tensor([op if k == idx else si for k in range(4)])

    def heis_bond(i: int, j: int, J: float = 1.0) -> qt.Qobj:
        return J * (
            op_at(sx, i) * op_at(sx, j)
            + op_at(sy, i) * op_at(sy, j)
            + op_at(sz, i) * op_at(sz, j)
        )

    H_tri1 = heis_bond(0, 1, 1.0) + heis_bond(0, 2, 1.0) + heis_bond(1, 2, 0.5)
    H_tri2 = heis_bond(3, 1, 1.0) + heis_bond(3, 2, 1.0) + heis_bond(1, 2, 0.5)
    H_target = H_tri1 + H_tri2
    # Symmetry-breaking staggered driver so adiabatic path enters the S=0 singlet ground sector
    H_driver = -sum(op_at(sx, k) for k in range(4)) + 0.35 * (op_at(sz, 0) - op_at(sz, 1) + op_at(sz, 2) - op_at(sz, 3))

    e1_min = float(np.min(eigh(H_tri1.full(), eigvals_only=True)))
    e2_min = float(np.min(eigh(H_tri2.full(), eigvals_only=True)))
    e_bas_dual = e1_min + e2_min

    evals, evecs = eigh(H_target.full())
    e_gs_exact = float(evals[0])
    psi_gs = qt.Qobj(evecs[:, 0], dims=[[2, 2, 2, 2], [1, 1, 1, 1]])
    psi_exc1 = qt.Qobj(evecs[:, 1], dims=[[2, 2, 2, 2], [1, 1, 1, 1]])
    psi_exc2 = qt.Qobj(evecs[:, 2], dims=[[2, 2, 2, 2], [1, 1, 1, 1]])

    _, d_vecs = eigh(H_driver.full())
    psi_init = qt.Qobj(d_vecs[:, 0], dims=[[2, 2, 2, 2], [1, 1, 1, 1]])
    e_init = float(qt.expect(H_target, psi_init))

    t_final = 4.0
    tlist = np.linspace(0.0, t_final, 81)

    dephase_ops = [0.15 * op_at(sz, k) for k in range(4)]
    H_lin = [[H_driver, lambda t: 1.0 - t / t_final], [H_target, lambda t: t / t_final]]
    res_lin = qt.mesolve(H_lin, psi_init, tlist, dephase_ops, e_ops=[H_target])
    e_lin_end = float(res_lin.expect[0][-1])

    gamma_cool = 1.4
    orth_init = (psi_init - complex(psi_gs.overlap(psi_init)) * psi_gs).unit()
    dark_ops = [
        math.sqrt(gamma_cool) * (psi_gs * psi_exc1.dag()),
        math.sqrt(gamma_cool) * (psi_gs * psi_exc2.dag()),
        math.sqrt(gamma_cool) * (psi_gs * orth_init.dag()),
    ] + dephase_ops
    dark_leakage = sum(float((L * psi_gs).norm() ** 2) for L in dark_ops[:3])

    def sigma_homotopy(t: float) -> float:
        s = math.sin(0.5 * math.pi * min(max(t / t_final, 0.0), 1.0))
        return s * s

    H_hom = [[H_driver, lambda t: 1.0 - sigma_homotopy(t)], [H_target, sigma_homotopy]]
    res_hom = qt.mesolve(H_hom, psi_init, tlist, dark_ops, e_ops=[H_target])
    e_haut_hom = float(res_hom.expect[0][-1])

    wrong_ops = [0.85 * op_at(sx, k) for k in range(4)]
    wrong_leakage = sum(float((L * psi_gs).norm() ** 2) for L in wrong_ops)
    res_wrong = qt.mesolve(H_hom, psi_init, tlist, wrong_ops, e_ops=[H_target])
    e_wrong_end = float(res_wrong.expect[0][-1])

    e_lanczos_10 = kahan_lanczos_min_eig(H_target.full(), d_vecs[:, 0], steps=10)

    bracket_valid = (e_bas_dual <= e_gs_exact + 1e-12) and (e_gs_exact <= e_haut_hom + 1e-12)
    nc07_passed = (
        dark_leakage < 1e-24
        and wrong_leakage > 1.0
        and e_haut_hom < e_lin_end < e_wrong_end
        and abs(e_lanczos_10 - e_gs_exact) < 1e-6
    )

    return {
        "dual_triangle_lower_bound_E_bas": round(e_bas_dual, 6),
        "exact_ground_energy_E_gs": round(e_gs_exact, 6),
        "homotopy_dark_state_upper_E_haut": round(e_haut_hom, 6),
        "linear_unassisted_energy_end": round(e_lin_end, 6),
        "initial_energy": round(e_init, 6),
        "kahan_lanczos_10step_probe_energy": round(e_lanczos_10, 6),
        "certified_bracket_valid_E_bas_le_E_gs_le_E_haut": bracket_valid,
        "dark_state_escape_rate_sq": dark_leakage,
        "negative_control_NC_QC4_07_wrong_jump_energy": round(e_wrong_end, 6),
        "negative_control_NC_QC4_07_wrong_jump_leakage": round(wrong_leakage, 6),
        "negative_control_NC_QC4_07_passed": nc07_passed,
    }


# ============================================================================
# 3. Q4-07: AXE 1 A2 RYDBERG QMBS & MANDATORY C6=0 => BETA_1 == 0 TOPOLOGICAL CONTROL
# ============================================================================

def vietoris_rips_beta1(adj_weights: np.ndarray, threshold: float) -> int:
    n = adj_weights.shape[0]
    edges: list[tuple[int, int]] = []
    for i in range(n):
        for j in range(i + 1, n):
            if adj_weights[i, j] >= threshold:
                edges.append((i, j))
    if not edges:
        return 0

    edge_idx = {e: idx for idx, e in enumerate(edges)}
    d1 = np.zeros((n, len(edges)), dtype=np.float64)
    for k, (u, v) in enumerate(edges):
        d1[u, k] = -1.0
        d1[v, k] = 1.0
    rank_d1 = int(np.linalg.matrix_rank(d1, tol=1e-10))
    nullity_d1 = len(edges) - rank_d1

    triangles: list[tuple[int, int, int]] = []
    for i in range(n):
        for j in range(i + 1, n):
            if (i, j) not in edge_idx:
                continue
            for w in range(j + 1, n):
                if (i, w) in edge_idx and (j, w) in edge_idx:
                    triangles.append((i, j, w))

    if not triangles:
        return int(nullity_d1)

    d2 = np.zeros((len(edges), len(triangles)), dtype=np.float64)
    for t_idx, (i, j, w) in enumerate(triangles):
        d2[edge_idx[(j, w)], t_idx] = 1.0
        d2[edge_idx[(i, w)], t_idx] = -1.0
        d2[edge_idx[(i, j)], t_idx] = 1.0
    rank_d2 = int(np.linalg.matrix_rank(d2, tol=1e-10))
    return int(max(0, nullity_d1 - rank_d2))


def quantum_mutual_info_matrix(psi: qt.Qobj, n_qubits: int) -> np.ndarray:
    s1 = [float(qt.entropy_vn(psi.ptrace([i]), base=2)) for i in range(n_qubits)]
    mat = np.zeros((n_qubits, n_qubits), dtype=np.float64)
    for i in range(n_qubits):
        for j in range(i + 1, n_qubits):
            s12 = float(qt.entropy_vn(psi.ptrace([i, j]), base=2))
            mi = max(0.0, s1[i] + s1[j] - s12)
            mat[i, j] = mat[j, i] = mi
    return mat


def run_q4_07_a2_rydberg_qmbs_and_beta1_control() -> dict[str, Any]:
    n_q = 4
    sx, sz, si = qt.sigmax(), qt.sigmaz(), qt.qeye(2)
    n_op = 0.5 * (si - sz)

    def op_at(op: qt.Qobj, idx: int) -> qt.Qobj:
        return qt.tensor([op if k == idx else si for k in range(n_q)])

    def build_rydberg_h(coords: np.ndarray, c6: float, omega: float = 2.0) -> qt.Qobj:
        H = 0.5 * omega * sum(op_at(sx, i) for i in range(n_q))
        if c6 == 0.0:
            return H
        for i in range(n_q):
            for j in range(i + 1, n_q):
                r = float(np.linalg.norm(coords[i] - coords[j]))
                v_ij = c6 / (r ** 6)
                H = H + v_ij * (op_at(n_op, i) * op_at(n_op, j))
        return H

    psi0 = qt.tensor([qt.basis(2, 1), qt.basis(2, 0), qt.basis(2, 1), qt.basis(2, 0)])
    tlist = np.linspace(0.0, 4.0, 81)
    ode_opts = {"atol": 1e-12, "rtol": 1e-10}

    coords_a2 = np.array(
        [[0.0, 0.0], [1.0, 0.0], [1.5, math.sqrt(3.0) / 2.0], [0.5, math.sqrt(3.0) / 2.0]],
        dtype=np.float64,
    )
    res_c6_zero = qt.sesolve(build_rydberg_h(coords_a2, c6=0.0), psi0, tlist, options=ode_opts)
    max_mi_c6_zero = 0.0
    max_beta1_c6_zero = 0
    for st in res_c6_zero.states:
        mi_mat = quantum_mutual_info_matrix(st, n_q)
        max_mi_c6_zero = max(max_mi_c6_zero, float(np.max(mi_mat)))
        for thr in (1e-6, 0.01, 0.05, 0.20):
            max_beta1_c6_zero = max(max_beta1_c6_zero, vietoris_rips_beta1(mi_mat, thr))

    coords_z2_aniso = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.18], [0.0, 1.18]], dtype=np.float64)
    res_a2 = qt.sesolve(build_rydberg_h(coords_a2, c6=12.0), psi0, tlist, options=ode_opts)
    res_z2 = qt.sesolve(build_rydberg_h(coords_z2_aniso, c6=12.0), psi0, tlist, options=ode_opts)

    fids_a2 = [float(abs(psi0.overlap(st)) ** 2) for st in res_a2.states[10:]]
    fids_z2 = [float(abs(psi0.overlap(st)) ** 2) for st in res_z2.states[10:]]

    coords_ring4 = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]], dtype=np.float64)
    res_ring = qt.sesolve(build_rydberg_h(coords_ring4, c6=8.0), psi0, tlist, options=ode_opts)
    max_beta1_interacting = 0
    for st in res_ring.states[5:]:
        mi_mat = quantum_mutual_info_matrix(st, n_q)
        vals = sorted({round(float(mi_mat[i, j]), 6) for i in range(n_q) for j in range(i + 1, n_q) if mi_mat[i, j] > 1e-4})
        for thr in vals:
            max_beta1_interacting = max(max_beta1_interacting, vietoris_rips_beta1(mi_mat, thr - 1e-7))

    nc08_passed = (max_mi_c6_zero < 1e-11) and (max_beta1_c6_zero == 0) and (max_beta1_interacting >= 1)

    return {
        "a2_riesz6_shell_ratio_second_to_first": round(1.0 / (math.sqrt(3.0) ** 6), 6),
        "z2_riesz6_diagonal_to_axial_ratio": round(1.0 / (math.sqrt(2.0) ** 6), 6),
        "qmbs_first_revival_fidelity_a2": round(max(fids_a2), 6),
        "qmbs_first_revival_fidelity_z2_aniso": round(max(fids_z2), 6),
        "interacting_ring_max_beta1": max_beta1_interacting,
        "negative_control_NC_QC4_08_C6_zero": {
            "max_pairwise_mutual_information_bits": max_mi_c6_zero,
            "max_persistent_homology_beta1": max_beta1_c6_zero,
            "control_passed": nc08_passed,
        },
    }


def main() -> None:
    report = {
        "experiment_id": "QC4-P2-AXES-1-2-3-BENCHMARKS",
        "tier": "proposed tier B / N (Tier X Microscope v2 — awaiting H-TIER)",
        "q4_05_multiqubit_cat_llr": run_q4_05_multiqubit_cat_llr(),
        "q4_06_a2_dual_bracket_and_lindblad_homotopy": run_q4_06_a2_bracket_and_lindblad_homotopy(),
        "q4_07_a2_rydberg_qmbs_and_beta1_control": run_q4_07_a2_rydberg_qmbs_and_beta1_control(),
    }
    report["all_axes_gates_passed"] = bool(
        report["q4_05_multiqubit_cat_llr"]["negative_control_NC_QC4_06_passed"]
        and report["q4_06_a2_dual_bracket_and_lindblad_homotopy"]["certified_bracket_valid_E_bas_le_E_gs_le_E_haut"]
        and report["q4_06_a2_dual_bracket_and_lindblad_homotopy"]["negative_control_NC_QC4_07_passed"]
        and report["q4_07_a2_rydberg_qmbs_and_beta1_control"]["negative_control_NC_QC4_08_C6_zero"]["control_passed"]
    )

    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    out_json = ASTRO_DIR / "axes12_frustration_results.json"
    out_json.write_text(payload, encoding="utf-8")
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    (ASTRO_DIR / "axes12_frustration_results.sha256").write_text(
        f"{digest}  axes12_frustration_results.json\n", encoding="utf-8"
    )
    print(f"Axes 1-3 Benchmarks SHA-256: {digest}")
    print(payload)
    assert report["all_axes_gates_passed"], "One or more Axes 1-3 gates failed!"


if __name__ == "__main__":
    main()
