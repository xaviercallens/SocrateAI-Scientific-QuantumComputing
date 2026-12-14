#!/usr/bin/env python3
"""
Independent T1-Verifier Second-Path Verification Script for QC4-P1
(Astrolabe-QEC E8 — Niveau 1 : 8 Temporal Slices on Single Dissipative Cat Qubit).

Compliance with AGENTS.md Rule 2 (Producer != Verifier) & Section 2 hygiene:
  1. Independent brute-force / floating-point nearest-lattice-point solver on 2*E8:
     Does NOT copy or call SQ_LUT5, round_div4, round_err4, or argmaxAbsErr.
     Enumerates the complete 3^8 = 6,561 local integer cube {-1, 0, 1}^8 around
     floating-point centers floor(y / 4.0) and floor((y - 2.0) / 4.0), filters
     strictly by the lattice parity definition of 2*E8, and minimizes the exact
     quadratic Euclidean distance sum_{i=0..7} (y_i - 2 * w_i)^2.
     Tests 5,000 random vectors in [-12, 12]^8 + 9,600 single-slice-glitched E8 roots.
  2. Independent pure NumPy / SciPy Liouvillian superoperator matrix-exponential
     check (scipy.linalg.expm, zero QuTiP calls) of the 2-photon dissipative cat-qubit
     master equation (L_2 = sqrt(kappa_2)*(a^2 - alpha^2), L_1 = sqrt(kappa_1)*a,
     alpha = 2.0) at Fock truncations N = 24 and N = 36.
  3. Deterministic in-memory replay of run_temporal8_cat_benchmark.py confirming
     bit-identical SHA-256 (f0d55b5f33afda72f8f35139784460891ff5cf7d5a59c401dcfc6d1ea1bcba20),
     mandatory negative controls NC-QC4-02 and NC-QC4-03, plus a 5-seed unseen
     verifier generalization test.
"""

from __future__ import annotations

import hashlib
import importlib.util
import itertools
import json
import math
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from scipy.linalg import expm


REPO_ROOT = Path("/home/antigravity/xaviercallens/SocrateAI-Scientific-QuantumComputing")
BENCH_SCRIPT = REPO_ROOT / "solvers/astrolabe_qec/bench_alice_bob/run_temporal8_cat_benchmark.py"
BENCH_JSON = REPO_ROOT / "solvers/astrolabe_qec/bench_alice_bob/temporal8_cat_benchmark_results.json"
STANDALONE_JSON = Path("/home/antigravity/quantum-frustration-piste3/bench_alice_bob/temporal8_cat_benchmark_results.json")
EXPECTED_SHA256 = "f0d55b5f33afda72f8f35139784460891ff5cf7d5a59c401dcfc6d1ea1bcba20"


def load_producer_module():
    spec = importlib.util.spec_from_file_location("producer_temporal8_bench", BENCH_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load producer benchmark script at {BENCH_SCRIPT}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ============================================================================
# 1. INDEPENDENT BRUTE-FORCE / FLOATING-POINT 2*E8 SOLVER
# ============================================================================

# Precompute all 3^8 = 6,561 integer coordinate offsets in {-1, 0, 1}^8.
# Mathematical completeness proof:
# For any real coordinate c_i and any integer u_i outside {floor(c_i)-1, floor(c_i), floor(c_i)+1},
# there exists u_tilde_i in {floor(c_i), floor(c_i)+1} congruent to u_i (mod 2) with
# strictly smaller squared distance (c_i - u_tilde_i)^2 < (c_i - u_i)^2.
# Hence EVERY global minimizer on D8 (and therefore on both cosets of 2*E8) lies inside
# floor(c) + {-1, 0, 1}^8.
CUBE_OFFSETS_3P8 = np.array(list(itertools.product((-1, 0, 1), repeat=8)), dtype=np.int64)


def is_in_2e8_half(w: np.ndarray) -> bool:
    """Direct algebraic definition of w in 2*E8: all coordinates share parity mod 2, sum(w) == 0 mod 4."""
    if w.shape != (8,):
        return False
    parities = np.mod(w, 2)
    if not np.all(parities == parities[0]):
        return False
    return int(np.sum(w)) % 4 == 0


def brute_force_nearest_2e8_batch(y_batch: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """
    Independent floating-point + brute-force 2*E8 nearest-lattice-point solver.
    Input:
      y_batch: shape (B, 8) integer vectors at scale S = 4.
    Returns:
      min_dist_sq: shape (B,) minimum exact Euclidean squared distance sum((y_i - 2*w_i)^2)
      sample_opt_w: shape (B, 8) an optimal 2*E8 vector achieving min_dist_sq.
    """
    bsz = y_batch.shape[0]
    min_dist_sq = np.empty(bsz, dtype=np.int64)
    sample_opt_w = np.empty((bsz, 8), dtype=np.int64)

    # Process in moderate chunks so peak memory stays < 60 MB
    chunk_size = 100
    for start in range(0, bsz, chunk_size):
        end = min(start + chunk_size, bsz)
        yb = y_batch[start:end].astype(np.int64)  # (C, 8)

        # Floating-point centers y/4.0 and (y-2.0)/4.0
        base_even = np.floor(yb.astype(np.float64) / 4.0).astype(np.int64)          # (C, 8)
        base_odd = np.floor((yb.astype(np.float64) - 2.0) / 4.0).astype(np.int64)   # (C, 8)

        for idx in range(end - start):
            y_vec = yb[idx]  # (8,)

            # Coset 0: w = 2 * u with u in D8 (sum(u) % 2 == 0)
            u_even_all = base_even[idx][None, :] + CUBE_OFFSETS_3P8  # (6561, 8)
            mask_even = (np.sum(u_even_all, axis=1) % 2) == 0
            w_even_cands = 2 * u_even_all[mask_even]

            # Coset 1: w = 2 * u + 1 with u in D8 (sum(u) % 2 == 0)
            u_odd_all = base_odd[idx][None, :] + CUBE_OFFSETS_3P8    # (6561, 8)
            mask_odd = (np.sum(u_odd_all, axis=1) % 2) == 0
            w_odd_cands = 2 * u_odd_all[mask_odd] + 1

            w_all = np.vstack([w_even_cands, w_odd_cands])  # (6561, 8)
            diffs = y_vec[None, :] - 2 * w_all
            d2 = np.sum(diffs * diffs, axis=1)
            best_pos = int(np.argmin(d2))

            min_dist_sq[start + idx] = int(d2[best_pos])
            sample_opt_w[start + idx] = w_all[best_pos]

    return min_dist_sq, sample_opt_w


def enumerate_240_e8_roots_half() -> list[np.ndarray]:
    """Constructs all 240 minimal roots of 2*E8 (squared norm 8 in half-integer coordinates)."""
    roots: list[np.ndarray] = []
    # 112 roots in 2*D8: (±2, ±2, 0^6)
    for i in range(8):
        for j in range(i + 1, 8):
            for si in (-2, 2):
                for sj in (-2, 2):
                    v = np.zeros(8, dtype=np.int64)
                    v[i] = si
                    v[j] = sj
                    assert is_in_2e8_half(v)
                    roots.append(v)
    # 128 roots in 2*D8 + 1: (±1)^8 with sum divisible by 4 (even count of -1s)
    for signs in itertools.product((-1, 1), repeat=8):
        v = np.array(signs, dtype=np.int64)
        if int(np.sum(v)) % 4 == 0:
            assert is_in_2e8_half(v)
            roots.append(v)
    assert len(roots) == 240
    return roots


def verify_e8_decoder_independent(prod_mod) -> dict[str, Any]:
    t0 = time.perf_counter()
    rng = np.random.default_rng(14122026)  # Independent verifier seed
    n_random = 5000
    y_rand = rng.integers(-12, 13, size=(n_random, 8), dtype=np.int64)

    bf_min_d2, bf_sample_w = brute_force_nearest_2e8_batch(y_rand)

    dist_agreements = 0
    lut_exact_agreements = 0
    valid_lattice_outputs = 0
    exact_vector_ties = 0

    for idx in range(n_random):
        y_vec = y_rand[idx]
        assert is_in_2e8_half(bf_sample_w[idx])
        prod_out = prod_mod.decode_e8_temporal8(y_vec)
        w_prod = np.array(prod_out["w"], dtype=np.int64)

        if is_in_2e8_half(w_prod):
            valid_lattice_outputs += 1

        true_quad_d2 = int(np.sum((y_vec - 2 * w_prod) ** 2))
        if true_quad_d2 == int(prod_out["dist_sq_s4"]):
            lut_exact_agreements += 1

        if true_quad_d2 == int(bf_min_d2[idx]):
            dist_agreements += 1
        else:
            raise AssertionError(
                f"Optimality mismatch at idx={idx}, y={y_vec.tolist()}: "
                f"producer w={w_prod.tolist()} (d2={true_quad_d2}) vs brute-force min d2={bf_min_d2[idx]}"
            )

        if not np.array_equal(w_prod, bf_sample_w[idx]):
            exact_vector_ties += 1

    assert valid_lattice_outputs == n_random
    assert lut_exact_agreements == n_random
    assert dist_agreements == n_random

    # Also test all 240 minimal E8 roots under all 8 * 5 = 40 single-slice glitches |delta| <= 2
    roots = enumerate_240_e8_roots_half()
    root_glitch_trials = 0
    root_glitch_restored = 0
    for r in roots:
        for k in range(8):
            for delta in (-2, -1, 0, 1, 2):
                y_pert = 2 * r.copy()
                y_pert[k] += delta
                out = prod_mod.decode_e8_temporal8(y_pert)
                root_glitch_trials += 1
                if np.array_equal(np.array(out["w"], dtype=np.int64), r):
                    root_glitch_restored += 1

    assert root_glitch_restored == root_glitch_trials == 9600

    return {
        "random_vectors_tested": n_random,
        "coordinate_range": [-12, 12],
        "valid_2e8_membership_count": valid_lattice_outputs,
        "lut5_vs_true_quadratic_distance_exact_matches": lut_exact_agreements,
        "min_euclidean_distance_agreements": dist_agreements,
        "equidistant_voronoi_boundary_ties_observed": exact_vector_ties,
        "single_slice_glitch_240_roots_x_40_restored": f"{root_glitch_restored}/{root_glitch_trials}",
        "elapsed_s": round(time.perf_counter() - t0, 3),
    }


# ============================================================================
# 2. INDEPENDENT PURE NUMPY / SCIPY LIOUVILLIAN CHECK OF 2-PHOTON CAT LINDBLAD
# ============================================================================

def independent_numpy_cat_lindblad(
    alpha: float = 2.0,
    kappa_2_mhz: float = 1.0,
    kappa_1_khz: float = 1.0,
    t_meas_us: float = 0.80,
    fock_dim: int = 24,
) -> dict[str, Any]:
    """
    Pure NumPy / SciPy superoperator matrix-exponential integration (zero QuTiP calls)
    of d(rho)/dt = sum_{j=1,2} (L_j rho L_j^dag - 1/2 {L_j^dag L_j, rho}),
    using column-stacking convention vec(A rho B) = (B^T kron A) vec(rho).
    """
    # Annihilation operator a_{n, n+1} = sqrt(n + 1)
    a = np.zeros((fock_dim, fock_dim), dtype=np.complex128)
    for n in range(fock_dim - 1):
        a[n, n + 1] = math.sqrt(n + 1)
    adag = a.conj().T
    ident = np.eye(fock_dim, dtype=np.complex128)
    x_op = 0.5 * (a + adag)
    n_op = adag @ a

    kappa_2 = 2.0 * math.pi * kappa_2_mhz
    kappa_1 = 2.0 * math.pi * (kappa_1_khz * 1e-3)

    l2 = math.sqrt(kappa_2) * (a @ a - (alpha ** 2) * ident)
    l1 = math.sqrt(kappa_1) * a

    # Build N^2 x N^2 Liouvillian superoperator (column-major vectorization)
    liouv = np.zeros((fock_dim * fock_dim, fock_dim * fock_dim), dtype=np.complex128)
    for jump in (l2, l1):
        jd_j = jump.conj().T @ jump
        # vec(L rho L^dag) = ((L^dag)^T kron L) vec(rho) = (L.conj() kron L) vec(rho)
        # vec(L^dag L rho) = (I kron (L^dag L)) vec(rho)
        # vec(rho L^dag L) = ((L^dag L)^T kron I) vec(rho)
        liouv += (
            np.kron(jump.conj(), jump)
            - 0.5 * np.kron(ident, jd_j)
            - 0.5 * np.kron(jd_j.T, ident)
        )

    def coherent_dm(amp: float) -> np.ndarray:
        # Construct coherent state in elevated Fock dimension (80) then project/renormalize to fock_dim
        # to match standard truncated coherent state convention, or direct truncated series normalized:
        n_hi = max(80, fock_dim + 20)
        coeffs = np.zeros(n_hi, dtype=np.complex128)
        log_pref = -0.5 * (amp * amp)
        log_fact = 0.0
        for n in range(n_hi):
            if n > 0:
                log_fact += math.log(n)
            if amp == 0.0:
                coeffs[n] = 1.0 if n == 0 else 0.0
            else:
                mag = math.exp(log_pref + n * math.log(abs(amp)) - 0.5 * log_fact)
                sign = (-1.0) ** n if amp < 0 else 1.0
                coeffs[n] = sign * mag
        psi = coeffs[:fock_dim].copy()
        psi /= np.linalg.norm(psi)
        return np.outer(psi, psi.conj())

    rho_plus_0 = coherent_dm(alpha)
    rho_minus_0 = coherent_dm(-alpha)

    # Check pure 2-photon dark-state residual Tr(L_2^dag L_2 |+alpha><+alpha|)
    dark_state_residual = float(np.real(np.trace((l2.conj().T @ l2) @ rho_plus_0)))

    dt = t_meas_us / 8.0
    prop_step = expm(dt * liouv)

    vec_p = rho_plus_0.reshape(-1, order="F")
    vec_m = rho_minus_0.reshape(-1, order="F")

    x_plus = np.empty(9, dtype=np.float64)
    x_minus = np.empty(9, dtype=np.float64)
    n_plus = np.empty(9, dtype=np.float64)

    for step in range(9):
        rp = vec_p.reshape((fock_dim, fock_dim), order="F")
        rm = vec_m.reshape((fock_dim, fock_dim), order="F")
        x_plus[step] = float(np.real(np.trace(x_op @ rp)))
        x_minus[step] = float(np.real(np.trace(x_op @ rm)))
        n_plus[step] = float(np.real(np.trace(n_op @ rp)))
        if step < 8:
            vec_p = prop_step @ vec_p
            vec_m = prop_step @ vec_m

    slices_plus = 0.5 * (x_plus[:-1] + x_plus[1:])
    slices_minus = 0.5 * (x_minus[:-1] + x_minus[1:])
    gain_s4 = 2.0 / float(np.mean(np.abs(slices_plus)))

    return {
        "fock_dim": fock_dim,
        "dark_state_l2_residual": dark_state_residual,
        "x_expect_t0_plus": float(x_plus[0]),
        "x_expect_tend_plus": float(x_plus[-1]),
        "nbar_end": float(n_plus[-1]),
        "gain_s4": gain_s4,
        "s4_means_plus": (slices_plus * gain_s4).tolist(),
        "s4_means_minus": (slices_minus * gain_s4).tolist(),
        "antisymmetry_max_abs_err": float(np.max(np.abs(slices_plus + slices_minus))),
    }


def verify_lindblad_and_benchmark_replay(prod_mod) -> dict[str, Any]:
    # 1. Pure NumPy/SciPy Liouvillian check at N=24 and N=36
    np24 = independent_numpy_cat_lindblad(fock_dim=24)
    np36 = independent_numpy_cat_lindblad(fock_dim=36)
    prod_calib = prod_mod.calibrate_two_photon_cat_lindblad()

    max_diff_s4_24_vs_qutip = float(
        np.max(np.abs(np.array(np24["s4_means_plus"]) - np.array(prod_calib["calibrated_s4_means_plus"])))
    )
    max_diff_s4_24_vs_36 = float(
        np.max(np.abs(np.array(np24["s4_means_plus"]) - np.array(np36["s4_means_plus"])))
    )
    nbar_diff_24_vs_qutip = abs(np24["nbar_end"] - prod_calib["physical_parameters"]["mean_photon_number_nbar_end"])
    nbar_diff_24_vs_36 = abs(np24["nbar_end"] - np36["nbar_end"])

    assert np24["antisymmetry_max_abs_err"] < 1e-13
    assert max_diff_s4_24_vs_qutip < 5e-5, f"Liouvillian expm vs QuTiP diff too large: {max_diff_s4_24_vs_qutip}"
    assert max_diff_s4_24_vs_36 < 5e-5, f"Fock truncation N=24 vs N=36 diff too large: {max_diff_s4_24_vs_36}"
    assert nbar_diff_24_vs_qutip < 5e-5
    assert nbar_diff_24_vs_36 < 1e-4
    assert np36["dark_state_l2_residual"] < 1e-14

    # 2. Deterministic replay of run_benchmark(seed=20261214, n_trials=6000)
    replayed_report = prod_mod.run_benchmark(seed=20261214, n_trials=6000)
    replayed_payload = json.dumps(replayed_report, indent=2, sort_keys=True) + "\n"
    replayed_sha256 = hashlib.sha256(replayed_payload.encode("utf-8")).hexdigest()

    disk_payload = BENCH_JSON.read_text(encoding="utf-8")
    disk_sha256 = hashlib.sha256(disk_payload.encode("utf-8")).hexdigest()
    standalone_sha256 = hashlib.sha256(STANDALONE_JSON.read_bytes()).hexdigest()

    assert replayed_sha256 == EXPECTED_SHA256, (
        f"Replay SHA-256 mismatch: got {replayed_sha256}, expected {EXPECTED_SHA256}"
    )
    assert disk_sha256 == EXPECTED_SHA256
    assert standalone_sha256 == EXPECTED_SHA256

    # Verify negative controls NC-QC4-02 & NC-QC4-03 explicitly
    jump_sec = replayed_report["mid_measurement_jump_detection"]
    nc02 = jump_sec["negative_control_NC_QC4_02_randomly_permuted_slices"]
    f1_ord = jump_sec["active_astrolabe_e8_ordered_slices"]["f1"]
    f1_perm = nc02["f1"]
    assert nc02["mean_threshold_permutation_mismatches"] == 0
    assert f1_ord >= 0.80 and f1_perm < 0.25 and (f1_ord - f1_perm) >= 0.60
    assert nc02["control_passed"] is True

    nc03 = replayed_report["negative_control_NC_QC4_03_zero_signal_pure_noise"]
    three_sigma = 3.0 * math.sqrt(0.25 / 6000)
    assert abs(nc03["astrolabe_e8_accuracy"] - 0.5) <= three_sigma
    assert abs(nc03["mean_threshold_accuracy"] - 0.5) <= three_sigma
    assert nc03["control_passed"] is True

    # 3. Multi-seed generalization check on 5 unseen verifier seeds
    unseen_seeds = [101, 202, 303, 404, 505]
    unseen_summaries = []
    for s in unseen_seeds:
        rep_s = prod_mod.run_benchmark(seed=s, n_trials=2000)
        assert rep_s["all_acceptance_gates_passed"] is True
        unseen_summaries.append(
            {
                "seed": s,
                "stress_100pct_ler_e8": rep_s["readout_glitch_regimes"]["stress_100pct_single_slice_glitch"]["astrolabe_e8_temporal8_ler"],
                "stress_100pct_ler_mean": rep_s["readout_glitch_regimes"]["stress_100pct_single_slice_glitch"]["mean_hard_threshold_ler"],
                "f1_jump_ordered": rep_s["mid_measurement_jump_detection"]["active_astrolabe_e8_ordered_slices"]["f1"],
                "f1_jump_permuted_nc02": rep_s["mid_measurement_jump_detection"]["negative_control_NC_QC4_02_randomly_permuted_slices"]["f1"],
                "zero_signal_acc_e8_nc03": rep_s["negative_control_NC_QC4_03_zero_signal_pure_noise"]["astrolabe_e8_accuracy"],
            }
        )

    return {
        "lindblad_expm_vs_qutip": {
            "numpy_N24_x_t0": round(np24["x_expect_t0_plus"], 6),
            "numpy_N24_x_tend": round(np24["x_expect_tend_plus"], 6),
            "numpy_N24_nbar_end": round(np24["nbar_end"], 6),
            "numpy_N36_nbar_end": round(np36["nbar_end"], 6),
            "numpy_N36_l2_dark_residual": np36["dark_state_l2_residual"],
            "max_s4_diff_expm24_vs_qutip": max_diff_s4_24_vs_qutip,
            "max_s4_diff_expm24_vs_expm36": max_diff_s4_24_vs_36,
            "antisymmetry_max_abs_err": np24["antisymmetry_max_abs_err"],
        },
        "deterministic_replay": {
            "replayed_sha256": replayed_sha256,
            "expected_sha256": EXPECTED_SHA256,
            "repo_disk_sha256_match": disk_sha256 == EXPECTED_SHA256,
            "standalone_disk_sha256_match": standalone_sha256 == EXPECTED_SHA256,
            "nc02_f1_ordered": f1_ord,
            "nc02_f1_permuted": f1_perm,
            "nc02_f1_collapse_delta": nc02["f1_collapse_delta"],
            "nc03_zero_signal_e8_acc": nc03["astrolabe_e8_accuracy"],
            "nc03_three_sigma_band": nc03["three_sigma_band"],
        },
        "unseen_5_seeds_generalization": unseen_summaries,
    }


def main() -> int:
    print("=== T1-Verifier Independent Second-Path Verification (QC4-P1) ===")
    prod_mod = load_producer_module()

    print("[1/2] Running brute-force / floating-point 2*E8 optimality check (5,000 random vectors in [-12,12]^8 + 9,600 glitched roots)...")
    e8_summary = verify_e8_decoder_independent(prod_mod)
    print(json.dumps(e8_summary, indent=2))

    print("[2/2] Running independent NumPy/SciPy Liouvillian expm check, SHA-256 replay & 5-seed generalization...")
    phys_summary = verify_lindblad_and_benchmark_replay(prod_mod)
    print(json.dumps(phys_summary, indent=2))

    print("VERIFICATION VERDICT: ALL INDEPENDENT SECOND-PATH CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
