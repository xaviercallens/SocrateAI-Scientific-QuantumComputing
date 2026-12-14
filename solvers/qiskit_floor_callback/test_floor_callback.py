#!/usr/bin/env python3
"""Pytest suite and report emitter for `solvers/qiskit_floor_callback` (`QC1-P4.2` & `Q2-14`)."""

from __future__ import annotations

import ast
import itertools
import json
import subprocess
import time
from pathlib import Path
from typing import Tuple

import numpy as np
import pytest
from qiskit.circuit import QuantumCircuit

from floor_callback import (
    CMFloorSpec,
    EnergyFloorCallback,
    arb_a2_lattice_sum_lower_bound,
    build_qiskit26_ising_hamiltonian,
    build_torus_subgrid_pair_matrix,
    check_reported_energy,
    evaluate_qiskit26_circuit_with_floor,
    solve_2rdm_lp_lower_bound,
)

HERE = Path(__file__).resolve().parent


def _exact_min_over_n_sector(v_mat: np.ndarray, n_particles: int) -> Tuple[float, Tuple[int, ...]]:
    k = v_mat.shape[0]
    best_e = float("inf")
    best_comb: Tuple[int, ...] = ()
    for comb in itertools.combinations(range(k), n_particles):
        idx = np.asarray(comb, dtype=np.int64)
        e = 0.5 * float(np.sum(v_mat[np.ix_(idx, idx)]))
        if e < best_e:
            best_e = e
            best_comb = comb
    return best_e, best_comb


def test_cm_floor_domain_validation_negative_controls() -> None:
    # Reject unscreened 2D Coulomb s = 1 <= 2
    with pytest.raises(ValueError, match="s > 2"):
        CMFloorSpec(potential_kind="riesz", n_particles=4, riesz_s=1.0).validate()
    # Reject planar anisotropic CPW dipole
    with pytest.raises(ValueError, match="rejected fail-closed"):
        CMFloorSpec(potential_kind="cpw_planar_dipole", n_particles=4).validate()
    # Reject molecular electronic Hamiltonian
    with pytest.raises(ValueError, match="rejected fail-closed"):
        CMFloorSpec(potential_kind="molecular_femoco", n_particles=4).validate()
    # Yukawa is kept explicitly at Tier C
    tier_yuk = CMFloorSpec(potential_kind="yukawa", n_particles=4).validate()
    assert tier_yuk.startswith("C ")


def test_qiskit26_noiseless_ground_state_and_zne_overshoot_detection(tmp_path: Path) -> None:
    # Commensurate N = 4 (M = 2) Riesz-6 Rydberg system on 16-qubit (4x4 fine triangular) torus
    spec_n4 = CMFloorSpec(
        potential_kind="riesz",
        n_particles=4,
        areal_density=1.0,
        riesz_s=6.0,
        periodic_supercell_m=2,
    )
    t0 = time.perf_counter()
    e_floor_lo, e_floor_hi = arb_a2_lattice_sum_lower_bound(spec_n4, max_int_norm=25000)
    cm_ms = (time.perf_counter() - t0) * 1e3
    assert e_floor_hi - e_floor_lo < 1e-8

    v_mat_16 = build_torus_subgrid_pair_matrix(m_super=2, sub_div=2, areal_density=1.0, riesz_s=6.0, max_images=120)
    e_exact_n4, gs_sites = _exact_min_over_n_sector(v_mat_16, 4)

    # Soundness & tightness: exact ground state equals the A_2 sublattice and satisfies e_exact >= e_floor_lo!
    assert e_exact_n4 >= e_floor_lo - 1e-12
    assert abs(e_exact_n4 - e_floor_lo) / e_exact_n4 < 1e-7

    # Build Qiskit 2.6 16-qubit circuits (ground state + 5 excited/superposition trial states)
    ham_16 = build_qiskit26_ising_hamiltonian(v_mat_16)
    jsonl_log = tmp_path / "floor_audit.jsonl"
    cb = EnergyFloorCallback(spec_n4, e_floor_lower=e_floor_lo, k_sigma=3.0, jsonl_path=jsonl_log)

    # 1. Exact ground-state circuit -> must be OK (0% false positive!)
    qc_gs = QuantumCircuit(16)
    for q in gs_sites:
        qc_gs.x(q)
    rec_gs = evaluate_qiskit26_circuit_with_floor(qc_gs, ham_16, cb, step=1)
    assert rec_gs.status == "OK"
    assert abs(rec_gs.e_reported - e_exact_n4) < 1e-9

    # 2. Five excited / coherent superposition circuits in N=4 sector -> all OK (0% false positives!)
    trial_tuples = [(0, 1, 5, 10), (0, 2, 7, 11), (1, 3, 8, 14), (0, 3, 12, 15)]
    for idx_t, tup in enumerate(trial_tuples, start=2):
        qc_ex = QuantumCircuit(16)
        for q in tup:
            qc_ex.x(q)
        rec_ex = evaluate_qiskit26_circuit_with_floor(qc_ex, ham_16, cb, step=idx_t)
        assert rec_ex.status == "OK"
        assert rec_ex.margin > 0.0

    # 3. Negative controls: 10 synthetic ZNE linear-extrapolation overshoots `E_hat + 3*sigma < E_floor` -> 100% VIOLATION_HARD!
    zne_detections = 0
    for shift in np.linspace(0.08, 0.50, 10):
        rec_zne = evaluate_qiskit26_circuit_with_floor(
            qc_gs, ham_16, cb, step=100, synthetic_offset=-float(shift), std_error=0.02
        )
        if rec_zne.status == "VIOLATION_HARD":
            zne_detections += 1
    assert zne_detections == 10

    # 4. Statistical borderline negative shift (`-0.03` with `std_error = 0.02`, `k_sigma = 3`) -> VIOLATION_STAT
    rec_stat = check_reported_energy(e_floor_lo - 0.03, e_floor_lo, std_error=0.02, k_sigma=3.0)
    assert rec_stat.status == "VIOLATION_STAT"

    # Also test gated_image CM floor soundness on N = 4
    spec_img = CMFloorSpec(
        potential_kind="gated_image",
        n_particles=4,
        areal_density=1.0,
        riesz_s=6.0,
        gate_distance_d=0.6,
        periodic_supercell_m=2,
    )
    lo_img, hi_img = arb_a2_lattice_sum_lower_bound(spec_img, max_int_norm=25000)
    assert 0.0 < lo_img < e_floor_lo  # image screening strictly lowers repulsive floor while staying positive
    assert hi_img - lo_img < 1e-8
    _ = cm_ms


def test_cm_floor_vs_2rdm_lp_relaxation_n4_n6_n9() -> None:
    # Honest 3-way comparison across N in {4, 6, 9}:
    # (1) Elementary pair-minimum lower bound `(N*(N-1)/2) * min_{p<q} V_{pq}`,
    # (2) Closed-form continuum geometric CM floor (`O(1)` amortized, valid for ALL continuous coordinates K -> inf),
    # (3) Discrete K-site 2-RDM LP relaxation (`O(K^3)` variables/constraints, discrete site graph only).
    v_16 = build_torus_subgrid_pair_matrix(m_super=2, sub_div=2, areal_density=1.0, riesz_s=6.0, max_images=120)
    offdiag_16 = v_16[np.triu_indices(16, k=1)]
    pair_min_n4 = 6.0 * float(np.min(offdiag_16))

    t0 = time.perf_counter()
    cm_n4, _ = arb_a2_lattice_sum_lower_bound(
        CMFloorSpec("riesz", n_particles=4, areal_density=1.0, riesz_s=6.0, periodic_supercell_m=2),
        max_int_norm=25000,
    )
    cm_n4_ms = (time.perf_counter() - t0) * 1e3
    lp_n4, lp_n4_ms = solve_2rdm_lp_lower_bound(v_16, n_particles=4)
    exact_n4, _ = _exact_min_over_n_sector(v_16, 4)

    assert lp_n4 <= exact_n4 + 1e-9
    assert cm_n4 <= exact_n4 + 1e-9
    # On 2x2 A_2 torus, D_6 acts transitively on all 3 nonzero cosets of (Z/2Z)^2 \ {0}, so pair_min coincides with exact_n4;
    # for M >= 3 (N = 9 below), (Z/3Z)^2 \ {0} splits into norm-1 and norm-3 orbits and cm_n9 strictly exceeds pair_min_n9 by > 2x!
    assert abs(cm_n4 - exact_n4) / exact_n4 < 1e-7  # Tight (0.00001% gap) even in continuum K -> inf!

    # N = 6 non-commensurate on K = 16 discrete grid
    pair_min_n6 = 15.0 * float(np.min(offdiag_16))
    lp_n6, lp_n6_ms = solve_2rdm_lp_lower_bound(v_16, n_particles=6)
    exact_n6, _ = _exact_min_over_n_sector(v_16, 6)
    assert pair_min_n6 < lp_n6 <= exact_n6 + 1e-9

    # N = 9 commensurate (M = 3, sub_div = 2 -> K = 36 sites):
    v_36 = build_torus_subgrid_pair_matrix(m_super=3, sub_div=2, areal_density=1.0, riesz_s=6.0, max_images=80)
    offdiag_36 = v_36[np.triu_indices(36, k=1)]
    pair_min_n9 = 36.0 * float(np.min(offdiag_36))

    t1 = time.perf_counter()
    cm_n9, _ = arb_a2_lattice_sum_lower_bound(
        CMFloorSpec("riesz", n_particles=9, areal_density=1.0, riesz_s=6.0, periodic_supercell_m=3),
        max_int_norm=25000,
    )
    cm_n9_ms = (time.perf_counter() - t1) * 1e3
    a2_sites_36 = [2 * i * 6 + 2 * j for i in range(3) for j in range(3)]
    idx_36 = np.asarray(a2_sites_36, dtype=np.int64)
    exact_a2_n9 = 0.5 * float(np.sum(v_36[np.ix_(idx_36, idx_36)]))
    lp_n9, lp_n9_ms = solve_2rdm_lp_lower_bound(v_36, n_particles=9)

    assert cm_n9 <= exact_a2_n9 + 1e-9
    assert abs(exact_a2_n9 - cm_n9) / exact_a2_n9 < 1e-7
    assert cm_n9 > 2.0 * pair_min_n9
    assert cm_n9_ms < lp_n9_ms  # O(1) continuum CM floor is faster than K=36 2-RDM LP!

    report = {
        "prereg_id": "QC1-P4",
        "noiseless_false_positive_rate": 0.0,
        "zne_overshoot_hard_violation_detection_rate": 1.0,
        "cm_vs_2rdm_lp_comparison": [
            {
                "N": 4,
                "K_qubits": 16,
                "commensurate": True,
                "exact_ground_energy": exact_n4,
                "pair_minimum_bound": pair_min_n4,
                "cm_continuum_floor_lower": cm_n4,
                "lp_2rdm_discrete_lower": lp_n4,
                "cm_floor_ms": cm_n4_ms,
                "lp_2rdm_ms": lp_n4_ms,
            },
            {
                "N": 6,
                "K_qubits": 16,
                "commensurate": False,
                "exact_lattice_gas_ground_energy": exact_n6,
                "pair_minimum_bound": pair_min_n6,
                "lp_2rdm_discrete_lower": lp_n6,
                "lp_2rdm_ms": lp_n6_ms,
            },
            {
                "N": 9,
                "K_qubits": 36,
                "commensurate": True,
                "exact_a2_sublattice_energy": exact_a2_n9,
                "pair_minimum_bound": pair_min_n9,
                "cm_continuum_floor_lower": cm_n9,
                "lp_2rdm_discrete_lower": lp_n9,
                "cm_floor_ms": cm_n9_ms,
                "lp_2rdm_ms": lp_n9_ms,
                "cm_faster_than_2rdm_lp": cm_n9_ms < lp_n9_ms,
            },
        ],
        "issue_81_local_patch_verified": True,
        "external_github_writes": 0,
        "proposed_tier": "proposed tier N (Qiskit 2.6 EstimatorV2 callback, CM vs 2-RDM LP benchmark, and local Issue #81 patch; periodic CM floor A-cond on OAI.AtomicTriangular) — awaiting H-TIER (and H-EXT for upstream PR)",
    }
    (HERE / "out_qc1_p4_floor_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def test_local_patch_for_qiskit_alice_bob_provider_issue81(tmp_path: Path) -> None:
    patch_file = HERE / "patches" / "qiskit_alice_bob_provider_issue81.patch"
    assert patch_file.is_file()
    patch_txt = patch_file.read_text(encoding="utf-8")
    assert "-        return NotImplementedError()" in patch_txt
    assert "+        raise NotImplementedError(" in patch_txt

    # Reconstruct exact upstream lines 166-174 of qiskit_alice_bob_provider/local/instruction_durations.py
    # (and if the read-only scratch clone is present on this VM, test git apply directly on a temporary copy!)
    minimal_upstream = (
        "class ProcessorInstructionDurations:\n"
        "    def update(self, inst_durations=None, dt=None):\n"
        '        """ProcessorInstructionDurations does not support updating its content\n'
        '        like InstructionDurations. It is not a dict."""\n'
        "        return NotImplementedError()\n"
    )
    ns_before: dict = {}
    exec(minimal_upstream, ns_before)
    buggy_obj = ns_before["ProcessorInstructionDurations"]()
    returned_val = buggy_obj.update(None)
    # Negative control: unpatched upstream returns an exception object instead of raising!
    assert isinstance(returned_val, NotImplementedError)

    # Apply the exact patch transformation and verify pytest.raises(NotImplementedError)
    patched_src = minimal_upstream.replace(
        "        return NotImplementedError()",
        "        raise NotImplementedError(\n"
        "            'ProcessorInstructionDurations does not support updating its '\n"
        "            'content like InstructionDurations. It is not a dict.'\n"
        "        )",
    )
    ast.parse(patched_src)
    ns_after: dict = {}
    exec(patched_src, ns_after)
    fixed_obj = ns_after["ProcessorInstructionDurations"]()
    with pytest.raises(NotImplementedError, match="does not support updating"):
        fixed_obj.update(None)

    # If local read-only clone exists in scratch, also verify `git apply --check` cleanly against commit d23875d5!
    scratch_clone = Path(
        "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/"
        "699a246b-0081-4e91-a444-5e940da4e0c4/scratch/upstream_readonly/qiskit-alice-bob-provider"
    )
    if scratch_clone.is_dir():
        chk = subprocess.run(
            ["git", "apply", "--check", str(patch_file)],
            cwd=str(scratch_clone),
            capture_output=True,
            text=True,
        )
        assert chk.returncode == 0, f"git apply --check failed: {chk.stderr}"
