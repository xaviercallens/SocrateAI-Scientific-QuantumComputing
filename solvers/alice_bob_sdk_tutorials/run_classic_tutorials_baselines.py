#!/usr/bin/env python3
"""Wave 8 (`QC2-P6`: `Q2-18` & `Q4-13`) — Comprehensive Reproduction & Analytical Cross-Verification
of Classic Alice & Bob SDK Tutorials (Felis All 7 Local Emulators + PyMatching + Qiskit-Algorithms + Dynamiqs CPU).

Preregistration: `prereg/QC2-P6.json` (`tag: prereg/qc2-P6`).
Strictly CPU-only (`CUDA_VISIBLE_DEVICES=""`, `JAX_PLATFORMS="cpu"`), zero paid remote QPU calls
(`AliceBobLocalProvider` only; `H-GCP` and `H-EXT` untouched).

Reproduces 7 classic official Alice & Bob SDK tutorial baselines + Helium 18Q QIR validation:
  - T1 (`EMU:1Q:LESCANNE_2020`, `arXiv:1907.11729`): Exponential bit-flip lifetime `T_bf(nbar)` with
    experimental ~1 ms saturation floor vs linear phase-flip rate `Gamma_pf(nbar)` (`nbar = 1..7`).
  - T2 (`EMU:6Q/40Q:PHYSICAL_CATS`, Guillaud/Les Houches): Continuous `R_Z(theta)` damped Ramsey
    oscillations, `nbar^{-3/2}` gate-duration scaling, and `nbar^{-1/2}` phase-flip damping (`nbar in {9,16,25}`).
  - T3 (`EMU:6Q` & `EMU:40Q:PHYSICAL_CATS` + `AerSimulator(method="stabilizer")` + `PyMatching 2.4.0`):
    Multi-round bias-preserving 1D repetition code (`d in {3, 5, 7, 9}`, `r = d` rounds) demonstrating
    sub-threshold exponential logical error suppression vs above-threshold distance inversion (`NC-AB-TUT-01`).
  - T4 (`EMU:40Q:LOGICAL_NOISELESS`, `LOGICAL_TARGET`, `EMU:15Q:LOGICAL_EARLY` + `qiskit_algorithms.Grover`):
    Official 5-clause 3-SAT & unique-winner 3-qubit Grover search compiled with native Toffoli `ccx`.
  - T5 (`EMU:40Q:LOGICAL_TARGET` & `EMU:15Q:LOGICAL_EARLY`): Dynamic-circuit quantum teleportation
    tomography (`{|0>, |1>, |+>, |->}`) with Qiskit 2.6 `if_test` classical feed-forward, feed-forward
    removal negative control (`NC-AB-TUT-02`), and 2D `(d, nbar)` bit-flip vs phase-flip landscape.
  - T6 (`EMU:40Q:LOGICAL_NOISELESS` & `LOGICAL_TARGET` + `SKSynthesisPlugin`): Continuous-rotation SWAP-test
    benchmarking (equal vs orthogonal control `NC-AB-TUT-03`) and 2D `(d, nbar)` U-valley optimal photon
    curve `nbar*(d)`.
  - T7 (`Dynamiqs 0.3.7` CPU `dq.mesolve` vs `QuTiP 5.3.1` + `EMU:18Q:HELIUM_NOISELESS` QIR):
    Vacuum `|0>` -> even cat `|C_alpha^+>` two-photon dissipative pumping, odd Fock `|1>` -> odd cat
    & single-photon loss parity decay (`NC-AB-TUT-04`), and Helium 18Q QIR validation (`NC-AB-TUT-05`).
"""

from __future__ import annotations

import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["JAX_PLATFORMS"] = "cpu"

import hashlib
import json
import math
from pathlib import Path
from typing import Any
import warnings

import dynamiqs as dq
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from pymatching import Matching
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister, transpile
from qiskit_aer import AerSimulator
from qiskit_algorithms import AmplificationProblem, Grover
from qiskit_alice_bob_provider import AliceBobLocalProvider
from qiskit_alice_bob_provider.errors import ProgramRefusedError
import qutip as qt
from scipy.optimize import curve_fit

dq.set_device("cpu")
dq.set_precision("double")

HERE = Path(__file__).resolve().parent
FIG_DIR = HERE / "figures"
REPORT_PATH = HERE / "out_alice_bob_sdk_tutorials_baselines.json"

SIM_SEED = 2026121608
TRANSPILER_SEED = 2026121609


def _exp_decay_offset(t: np.ndarray, tau: float, amp: float, offset: float) -> np.ndarray:
    return amp * np.exp(-t / tau) + offset


def _fit_relaxation_time(delays: np.ndarray, flip_probs: np.ndarray) -> tuple[float, float, float]:
    p0 = [float(np.median(delays)), float(flip_probs[0] - flip_probs[-1]), float(flip_probs[-1])]
    bounds = ([1e-4 * float(delays[0]), -1.2, 0.0], [50.0 * float(delays[-1]), 1.2, 1.0])
    p0_clipped = [
        min(max(p0[0], bounds[0][0] * 1.1), bounds[1][0] * 0.9),
        min(max(p0[1], bounds[0][1] * 0.9), bounds[1][1] * 0.9),
        min(max(p0[2], bounds[0][2] + 1e-3), bounds[1][2] - 1e-3),
    ]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        popt, _ = curve_fit(_exp_decay_offset, delays, flip_probs, p0=p0_clipped, bounds=bounds, method="trf", maxfev=8000)
    return float(popt[0]), float(popt[1]), float(popt[2])


# ==============================================================================
# T1: Lescanne 2020 Digital Twin (`EMU:1Q:LESCANNE_2020`, arXiv:1907.11729)
# ==============================================================================
def run_tutorial_1_lescanne_2020(provider: AliceBobLocalProvider) -> dict[str, Any]:
    nbars = [1, 2, 3, 4, 5, 6, 7]
    bf_delays_us = np.logspace(1, 3.8, 10)     # 10 us .. 6310 us
    pf_delays_us = np.logspace(-2, 1.4, 10)    # 0.01 us .. 25.1 us
    shots = 4000

    tbf_us_list: list[float] = []
    tpf_us_list: list[float] = []
    gamma_pf_mhz_list: list[float] = []
    rows: list[dict[str, Any]] = []

    for idx, nbar in enumerate(nbars):
        backend = provider.get_backend("EMU:1Q:LESCANNE_2020", average_nb_photons=float(nbar))

        bf_probs: list[float] = []
        for k_d, d_us in enumerate(bf_delays_us):
            qc_bf = QuantumCircuit(1, 1)
            qc_bf.initialize("0", 0)
            qc_bf.delay(float(d_us), 0, unit="us")
            qc_bf.measure(0, 0)
            tr_bf = transpile(qc_bf, backend, seed_transpiler=TRANSPILER_SEED)
            cnt = backend.run(tr_bf, shots=shots, seed_simulator=SIM_SEED + 100 * idx + k_d).result().get_counts()
            bf_probs.append(cnt.get("1", 0) / shots)

        tbf_us, _, _ = _fit_relaxation_time(bf_delays_us, np.array(bf_probs))

        pf_probs: list[float] = []
        for k_d, d_us in enumerate(pf_delays_us):
            qc_pf = QuantumCircuit(1, 1)
            qc_pf.initialize("+", 0)
            qc_pf.delay(float(d_us), 0, unit="us")
            qc_pf.measure_x(0, 0)
            tr_pf = transpile(qc_pf, backend, seed_transpiler=TRANSPILER_SEED)
            cnt = backend.run(tr_pf, shots=shots, seed_simulator=SIM_SEED + 500 + 100 * idx + k_d).result().get_counts()
            pf_probs.append(cnt.get("1", 0) / shots)

        tpf_us, _, _ = _fit_relaxation_time(pf_delays_us, np.array(pf_probs))
        # Official Tutorial 1 Cell 21 definition: 0.5 / T_pf (with T_pf in us -> MHz scale)
        gamma_pf_tut = 0.5 / tpf_us

        tbf_us_list.append(tbf_us)
        tpf_us_list.append(tpf_us)
        gamma_pf_mhz_list.append(gamma_pf_tut)
        rows.append(
            {
                "nbar": nbar,
                "fitted_T_bf_us": round(tbf_us, 4),
                "fitted_T_pf_us": round(tpf_us, 5),
                "fitted_gamma_pf_tutorial_mhz": round(gamma_pf_tut, 5),
            }
        )

    x_nb = np.array(nbars, dtype=float)
    y_g = np.array(gamma_pf_mhz_list, dtype=float)
    corr = float(np.corrcoef(x_nb, y_g)[0, 1])
    r2_linear = corr * corr
    slope, intercept = np.polyfit(x_nb, y_g, 1)

    presat_ratio_3_over_1 = tbf_us_list[2] / tbf_us_list[0]
    per_photon_factor_1_to_3 = math.sqrt(presat_ratio_3_over_1)
    sat_plateau_us = tbf_us_list[4:]  # nbar = 5, 6, 7

    assert presat_ratio_3_over_1 >= 10.0, f"Expected T_bf(3)/T_bf(1) >= 10, got {presat_ratio_3_over_1}"
    assert all(600.0 <= v <= 1500.0 for v in sat_plateau_us), f"Expected ~1ms saturation, got {sat_plateau_us}"
    assert r2_linear >= 0.98, f"Expected linear phase-flip R^2 >= 0.98, got {r2_linear}"

    return {
        "tutorial_id": "T1_LESCANNE_2020_SCALING",
        "backend": "EMU:1Q:LESCANNE_2020",
        "shots_per_point": shots,
        "sweep": rows,
        "presaturation_T_bf_ratio_nbar3_over_nbar1": round(presat_ratio_3_over_1, 4),
        "effective_multiplication_per_photon_nbar1_to_3": round(per_photon_factor_1_to_3, 4),
        "saturation_plateau_mean_us_nbar5_to_7": round(float(np.mean(sat_plateau_us)), 3),
        "phase_flip_linear_fit_slope_mhz_per_photon": round(float(slope), 5),
        "phase_flip_linear_fit_intercept_mhz": round(float(intercept), 5),
        "phase_flip_linear_r2": round(r2_linear, 6),
    }


# ==============================================================================
# T2: Physical Cat R_Z(theta) Oscillations & Duration Scaling (`EMU:40Q:PHYSICAL_CATS`)
# ==============================================================================
def run_tutorial_2_rz_oscillations(provider: AliceBobLocalProvider) -> dict[str, Any]:
    nbars = [9.0, 16.0, 25.0]
    # First part: damped Ramsey oscillation grid (exact Tutorial 3 Cell 24: k1=100, k2=10_000)
    k1_osc, k2_osc = 100.0, 10_000.0
    angles = np.linspace(0.0, 12.0 * math.pi, 37)  # step pi/3 -> includes exact multiples of pi and 2*pi
    shots = 4000

    osc_curves: dict[str, list[float]] = {}
    rz_gate_durations_12pi_us: dict[str, float] = {}

    for idx_n, nbar in enumerate(nbars):
        backend = provider.get_backend(
            "EMU:6Q:PHYSICAL_CATS", average_nb_photons=nbar, kappa_1=k1_osc, kappa_2=k2_osc
        )
        # Inspect exact native Rz instruction duration from processor description at theta = 12*pi
        proc = backend._processor
        app_12pi = proc.apply_instruction("rz", (0,), [12.0 * math.pi])
        rz_gate_durations_12pi_us[str(int(nbar))] = float(app_12pi.duration * 1e6)

        probs_minus: list[float] = []
        for k_a, theta in enumerate(angles):
            qc = QuantumCircuit(1, 1)
            qc.initialize("+", 0)
            qc.rz(float(theta), 0)
            qc.measure_x(0, 0)
            tr = transpile(qc, backend, optimization_level=0, seed_transpiler=TRANSPILER_SEED)
            cnt = backend.run(tr, shots=shots, seed_simulator=SIM_SEED + 2000 + 100 * idx_n + k_a).result().get_counts()
            probs_minus.append(cnt.get("1", 0) / shots)
        osc_curves[str(int(nbar))] = [round(v, 5) for v in probs_minus]

    # Verify exact nbar^{-3/2} gate-duration scaling: t(9)/t(25) == (25/9)^{3/2} = 125/27
    dur_ratio_9_over_25 = rz_gate_durations_12pi_us["9"] / rz_gate_durations_12pi_us["25"]
    exact_ratio = (25.0 / 9.0) ** 1.5
    assert abs(dur_ratio_9_over_25 - exact_ratio) / exact_ratio < 1e-6

    # Second part: low-SPAM regime (k1=100, k2=1_000_000 -> k1/k2 = 1e-4) isolating pure R_Z(12*pi) phase-flip error
    k1_low, k2_low = 100.0, 1_000_000.0
    theta_test = 12.0 * math.pi  # ideal R_Z(12*pi)|+> = |+>, so '1' measures pure phase-flip error!
    shots_prec = 12000
    pure_rz_err_by_nbar: dict[str, dict[str, float]] = {}

    for idx_n, nbar in enumerate(nbars):
        backend_low = provider.get_backend(
            "EMU:6Q:PHYSICAL_CATS", average_nb_photons=nbar, kappa_1=k1_low, kappa_2=k2_low
        )
        qc = QuantumCircuit(1, 1)
        qc.initialize("+", 0)
        qc.rz(theta_test, 0)
        qc.measure_x(0, 0)
        tr = transpile(qc, backend_low, optimization_level=0, seed_transpiler=TRANSPILER_SEED)
        cnt = backend_low.run(tr, shots=shots_prec, seed_simulator=SIM_SEED + 3000 + idx_n).result().get_counts()
        emp_p = cnt.get("1", 0) / shots_prec

        # Analytical composition: p_prep = nbar*k1/k2, p_mx = nbar*k1/k2, p_rz = 0.5*(1 - exp(-2*(theta/(2*sqrt(nbar))*sqrt(k1/k2))))
        p_spam = nbar * k1_low / k2_low
        p_rz = 0.5 * (1.0 - math.exp(-2.0 * (theta_test / (2.0 * math.sqrt(nbar))) * math.sqrt(k1_low / k2_low)))
        # Odd number of Z flips across (prep, rz, mx): 0.5 * (1 - (1 - 2*p_spam)^2 * (1 - 2*p_rz))
        p_analytic = 0.5 * (1.0 - ((1.0 - 2.0 * p_spam) ** 2) * (1.0 - 2.0 * p_rz))
        sigma_shot = math.sqrt(max(p_analytic * (1.0 - p_analytic), 1e-6) / shots_prec)
        assert abs(emp_p - p_analytic) <= 3.5 * sigma_shot, (
            f"R_Z analytical mismatch at nbar={nbar}: emp={emp_p}, ana={p_analytic}"
        )
        pure_rz_err_by_nbar[str(int(nbar))] = {
            "empirical_phase_flip_12pi": round(emp_p, 6),
            "analytical_phase_flip_12pi": round(p_analytic, 6),
            "z_score": round((emp_p - p_analytic) / sigma_shot, 3),
        }

    assert (
        pure_rz_err_by_nbar["25"]["empirical_phase_flip_12pi"]
        < pure_rz_err_by_nbar["16"]["empirical_phase_flip_12pi"]
        < pure_rz_err_by_nbar["9"]["empirical_phase_flip_12pi"]
    )

    return {
        "tutorial_id": "T2_PHYSICAL_CAT_RZ_OSCILLATIONS",
        "backend": "EMU:6Q:PHYSICAL_CATS",
        "angles_rad": [round(float(a), 5) for a in angles],
        "damped_ramsey_P_minus_k1_over_k2_1e2": osc_curves,
        "rz_12pi_gate_durations_us": rz_gate_durations_12pi_us,
        "duration_ratio_nbar9_over_nbar25": round(dur_ratio_9_over_25, 6),
        "exact_alpha_cube_ratio_125_over_27": round(exact_ratio, 6),
        "isolated_12pi_phase_flip_k1_over_k2_1e4": pure_rz_err_by_nbar,
    }


# ==============================================================================
# T3: Multi-Round Bias-Preserving Repetition Code + PyMatching (`EMU:6Q` & `EMU:40Q`)
# ==============================================================================
def _build_rep_qec_circuit(distance: int, repetitions: int) -> QuantumCircuit:
    """Build multi-round X-basis cat-qubit repetition code directly with native bias-preserving
    instructions (`initialize('+')`, `cx`, `measure_x`) so `.decompose()` is never needed
    (avoiding Qiskit's decomposition of `initialize('+')` into bias-breaking `reset + h`).
    """
    qc = QuantumCircuit(2 * distance - 1, distance + repetitions * (distance - 1))
    for i in range(distance):
        qc.initialize("+", 2 * i)
    qc.barrier()
    for r in range(repetitions):
        first_c = distance + r * (distance - 1)
        for i in range(distance - 1):
            qc.initialize("+", 2 * i + 1)
        for i in range(distance - 1):
            qc.cx(2 * i + 1, 2 * i + 2)
        for i in range(distance - 1):
            qc.cx(2 * i + 1, 2 * i)
        for i in range(distance - 1):
            qc.measure_x(2 * i + 1, first_c + i)
        qc.barrier()
    for i in range(distance):
        qc.measure_x(2 * i, i)
    return qc


def _decode_repetition_counts_pymatching(distance: int, repetitions: int, counts: dict[str, int]) -> float:
    h_chk = (np.eye(distance, dtype=np.uint8) + np.diag([1] * (distance - 1), 1).astype(np.uint8))[:-1]
    matcher = Matching(h_chk, repetitions=repetitions + 1)
    logical_errors = 0
    total_shots = 0
    for bitstr, cnt in counts.items():
        clean = bitstr.replace(" ", "")
        data_out = np.array([int(c) for c in reversed(clean[-distance:])], dtype=np.uint8)
        raw_syn = np.array([int(c) for c in reversed(clean[:-distance])], dtype=np.uint8)
        syn_rounds = raw_syn.reshape((repetitions, distance - 1)).T
        full_syn = np.zeros((distance - 1, repetitions + 1), dtype=np.uint8)
        full_syn[:, :-1] = syn_rounds
        full_syn[:, -1] = (data_out @ h_chk.T) % 2
        det_events = full_syn.copy()
        det_events[:, 1:] = (det_events[:, 1:] ^ det_events[:, :-1])
        corr = matcher.decode(det_events)
        if not bool(np.all(data_out == corr)):
            logical_errors += cnt
        total_shots += cnt
    return logical_errors / max(1, total_shots)


def run_tutorial_3_repetition_code_threshold(provider: AliceBobLocalProvider) -> dict[str, Any]:
    # 1. Official 5-qubit d=3, r=1 sanity check on EMU:6Q:PHYSICAL_CATS (circular_map(6), layout [0..4])
    b6 = provider.get_backend("EMU:6Q:PHYSICAL_CATS", average_nb_photons=16.0, kappa_1=100.0, kappa_2=1_000_000.0)
    qc_6q = _build_rep_qec_circuit(distance=3, repetitions=1)
    tr_6q = transpile(qc_6q, b6, initial_layout=[0, 1, 2, 3, 4], optimization_level=0, seed_transpiler=TRANSPILER_SEED)
    cnt_6q = b6.run(tr_6q, shots=8000, seed_simulator=SIM_SEED + 4000).result().get_counts()
    ler_6q_d3_r1 = _decode_repetition_counts_pymatching(3, 1, cnt_6q)

    # 2. Full d in {3, 5, 7, 9} (r = d rounds) sweep on EMU:40Q:PHYSICAL_CATS (5x8 snake Hamiltonian path)
    snake_40q = [
        0, 1, 2, 3, 4, 5, 6, 7,
        15, 14, 13, 12, 11, 10, 9, 8,
        16, 17, 18, 19, 20, 21, 22, 23,
    ]
    distances = [3, 5, 7, 9]
    k1 = 100.0
    nbar = 16.0
    ratios_k1_over_k2 = [1.0e-4, 3.0e-4, 1.0e-3, 5.0e-3]
    shots_stab = 6000

    grid_results: dict[str, dict[str, float]] = {}
    for d_idx, d in enumerate(distances):
        n_phys = 2 * d - 1
        qc_d = _build_rep_qec_circuit(distance=d, repetitions=d)
        layout_d = snake_40q[:n_phys]
        d_map: dict[str, float] = {}
        for r_idx, ratio in enumerate(ratios_k1_over_k2):
            k2 = k1 / ratio
            b40 = provider.get_backend(
                "EMU:40Q:PHYSICAL_CATS", average_nb_photons=nbar, kappa_1=k1, kappa_2=k2
            )
            b40._execution_backend = AerSimulator(method="stabilizer")
            tr_d = transpile(
                qc_d, b40, initial_layout=layout_d, optimization_level=0, seed_transpiler=TRANSPILER_SEED
            )
            cnt_d = b40.run(tr_d, shots=shots_stab, seed_simulator=SIM_SEED + 4100 + 20 * d_idx + r_idx).result().get_counts()
            ler = _decode_repetition_counts_pymatching(d, d, cnt_d)
            d_map[f"{ratio:.0e}"] = round(ler, 6)
        grid_results[str(d)] = d_map

    # Sub-threshold suppression check at k1/k2 = 3e-4 (where all d=3..9 have non-zero counts) and 1e-4:
    assert (
        grid_results["9"]["3e-04"]
        < grid_results["7"]["3e-04"]
        < grid_results["5"]["3e-04"]
        < grid_results["3"]["3e-04"]
    ), f"Sub-threshold monotonicity violated at 3e-4: {grid_results}"
    assert grid_results["9"]["1e-04"] <= grid_results["5"]["1e-04"] < grid_results["3"]["1e-04"]

    # Mandatory negative control NC-AB-TUT-01: above-threshold inversion at k1/k2 = 5e-3
    assert grid_results["9"]["5e-03"] > grid_results["3"]["5e-03"], (
        f"NC-AB-TUT-01 failed: above-threshold LER(9)={grid_results['9']['5e-03']} <= LER(3)={grid_results['3']['5e-03']}"
    )

    return {
        "tutorial_id": "T3_REPETITION_CODE_PYMATCHING_THRESHOLD",
        "emu_6q_d3_r1_ler_k1_k2_1e4": round(ler_6q_d3_r1, 6),
        "emu_40q_stabilizer_shots": shots_stab,
        "nbar": nbar,
        "k1_over_k2_grid": ratios_k1_over_k2,
        "ler_by_distance_and_ratio": grid_results,
        "nc_ab_tut_01_above_threshold_inversion_passed": bool(
            grid_results["9"]["5e-03"] > grid_results["3"]["5e-03"]
        ),
    }


# ==============================================================================
# T4: Grover's Search & 5-Clause 3-SAT on Logical Cat Qubits (`Grover` + `ccx`)
# ==============================================================================
def _build_official_5clause_3sat_phase_oracle() -> tuple[QuantumCircuit, set[str]]:
    """Exact 3-variable 5-clause DIMACS CNF from Alice & Bob's Grover tutorial Cell 7:
      (-x1 v -x2 v -x3) ^ (x1 v -x2 v x3) ^ (x1 v x2 v -x3) ^ (x1 v -x2 v -x3) ^ (-x1 v x2 v x3).
    Falsified assignments (1 per clause): '111', '010', '001', '011'? Let's compute exact truth table!
    In Qiskit bitstring convention `b2 b1 b0` (`q0 = x1`, `q1 = x2`, `q2 = x3`):
      - Clause 1 (-x1 -x2 -x3): false at (x1,x2,x3)=(1,1,1) -> bitstr '111'
      - Clause 2 ( x1 -x2  x3): false at (0,1,0) -> bitstr '010'
      - Clause 3 ( x1  x2 -x3): false at (0,0,1) -> bitstr '100'
      - Clause 4 ( x1 -x2 -x3): false at (0,1,1) -> bitstr '110'
      - Clause 5 (-x1  x2  x3): false at (1,0,0) -> bitstr '001'
    Satisfying states (`3` of `8`): `(0,0,0)->'000'`, `(1,1,0)->'011'`, `(1,0,1)->'101'`.
    We flip the phase `-1` on each satisfying assignment via native `h + ccx + h` (`ccz`).
    """
    clauses = [(-1, -2, -3), (1, -2, 3), (1, 2, -3), (1, -2, -3), (-1, 2, 3)]
    good_bitstrings: set[str] = set()
    qc = QuantumCircuit(3, name="dimacs_3sat_oracle")

    for mask in range(8):
        x = [(mask >> b) & 1 for b in range(3)]  # x[0]=q0=x1, x[1]=q1=x2, x[2]=q2=x3
        sat = True
        for c in clauses:
            clause_ok = False
            for lit in c:
                val = x[abs(lit) - 1]
                if (lit > 0 and val == 1) or (lit < 0 and val == 0):
                    clause_ok = True
                    break
            if not clause_ok:
                sat = False
                break
        if sat:
            bstr = f"{x[2]}{x[1]}{x[0]}"
            good_bitstrings.add(bstr)
            for q in range(3):
                if x[q] == 0:
                    qc.x(q)
            qc.h(2)
            qc.ccx(0, 1, 2)
            qc.h(2)
            for q in range(3):
                if x[q] == 0:
                    qc.x(q)

    assert good_bitstrings == {"000", "011", "101"}
    return qc, good_bitstrings


def run_tutorial_4_grover_logical_cats(provider: AliceBobLocalProvider) -> dict[str, Any]:
    shots = 8000
    grov = Grover()

    # A. Official 5-clause 3-SAT instance (M=3 winners out of N=8; 1 Grover step -> P_ideal = 3/8 * (1 + ...))
    # Wait: for M=3, N=8, sin^2(theta/2) = 3/8 -> sin^2(3*theta/2) = 3/8 * (3 - 4*3/8)^2 = 3/8 * (1.5)^2 = 27/32 = 0.84375!
    sat_oracle, sat_winners = _build_official_5clause_3sat_phase_oracle()
    sat_prob = AmplificationProblem(sat_oracle, is_good_state=sorted(sat_winners))
    sat_circ = grov.construct_circuit(sat_prob, power=1, measurement=True)

    # B. Unique-target 3-qubit Grover instance ('111', M=1, N=8; 2 Grover steps -> P_ideal = 121/128 = 0.9453125)
    uniq_oracle = QuantumCircuit(3, name="unique_111_oracle")
    uniq_oracle.h(2)
    uniq_oracle.ccx(0, 1, 2)
    uniq_oracle.h(2)
    uniq_prob = AmplificationProblem(uniq_oracle, is_good_state=["111"])
    uniq_circ = grov.construct_circuit(uniq_prob, power=2, measurement=True)

    configs = [
        ("LOGICAL_NOISELESS", provider.get_backend("EMU:40Q:LOGICAL_NOISELESS", n_qubits=3)),
        ("LOGICAL_TARGET_d15_nbar19", provider.get_backend("EMU:40Q:LOGICAL_TARGET", n_qubits=3)),
        ("LOGICAL_EARLY_d13_nbar7", provider.get_backend("EMU:15Q:LOGICAL_EARLY", n_qubits=3)),
        (
            "LOGICAL_EARLY_DEGRADED_d5_nbar4",
            provider.get_backend("EMU:15Q:LOGICAL_EARLY", n_qubits=3, distance=5, average_nb_photons=4.0),
        ),
    ]

    sat_results: dict[str, Any] = {}
    uniq_results: dict[str, Any] = {}

    for idx, (label, backend) in enumerate(configs):
        tr_sat = transpile(sat_circ, backend, seed_transpiler=TRANSPILER_SEED)
        cnt_sat = backend.run(tr_sat, shots=shots, seed_simulator=SIM_SEED + 5000 + idx).result().get_counts()
        p_sat = sum(v for k, v in cnt_sat.items() if k.replace(" ", "") in sat_winners) / shots
        sat_results[label] = {
            "success_prob": round(p_sat, 5),
            "transpiled_ops": {str(k): int(v) for k, v in tr_sat.count_ops().items()},
        }

        tr_u = transpile(uniq_circ, backend, seed_transpiler=TRANSPILER_SEED)
        cnt_u = backend.run(tr_u, shots=shots, seed_simulator=SIM_SEED + 5100 + idx).result().get_counts()
        p_u = cnt_u.get("111", 0) / shots
        uniq_results[label] = {
            "success_prob_111": round(p_u, 5),
            "transpiled_ops": {str(k): int(v) for k, v in tr_u.count_ops().items()},
        }

    p_ideal_uniq = 121.0 / 128.0
    p_ideal_sat = 27.0 / 32.0
    assert abs(uniq_results["LOGICAL_NOISELESS"]["success_prob_111"] - p_ideal_uniq) <= 0.02
    assert abs(sat_results["LOGICAL_NOISELESS"]["success_prob"] - p_ideal_sat) <= 0.02
    assert uniq_results["LOGICAL_TARGET_d15_nbar19"]["success_prob_111"] >= 0.90
    assert (
        uniq_results["LOGICAL_TARGET_d15_nbar19"]["success_prob_111"]
        > uniq_results["LOGICAL_EARLY_d13_nbar7"]["success_prob_111"]
        > uniq_results["LOGICAL_EARLY_DEGRADED_d5_nbar4"]["success_prob_111"]
    )

    return {
        "tutorial_id": "T4_GROVER_3SAT_LOGICAL_CATS",
        "shots": shots,
        "dimacs_5clause_3sat_1step_ideal_27_over_32": p_ideal_sat,
        "dimacs_5clause_3sat_results": sat_results,
        "unique_111_2step_ideal_121_over_128": p_ideal_uniq,
        "unique_111_results": uniq_results,
    }


# ==============================================================================
# T5: Dynamic Quantum Teleportation Tomography & (d, nbar) Landscape
# ==============================================================================
def _build_teleportation_tomography_qiskit26(state_label: str, enable_feedforward: bool = True) -> QuantumCircuit:
    assert state_label in {"0", "1", "+", "-"}
    qc = QuantumCircuit(3, 3)
    qc.initialize(state_label, 0)
    qc.initialize("+", 1)
    qc.initialize("0", 2)
    qc.cx(1, 2)
    qc.cx(0, 1)
    qc.measure_x(0, 0)
    qc.measure(1, 1)
    if enable_feedforward:
        with qc.if_test((qc.clbits[1], 1)):
            qc.x(2)
        with qc.if_test((qc.clbits[0], 1)):
            qc.z(2)
    if state_label in {"+", "-"}:
        qc.measure_x(2, 2)
    else:
        qc.measure(2, 2)
    return qc


def _teleportation_error_from_counts(state_label: str, counts: dict[str, int], shots: int) -> float:
    expected_b2 = "0" if state_label in {"0", "+"} else "1"
    # In Qiskit 3-clbit bitstring `c2 c1 c0`, clbit 2 is clean[0]
    ok = sum(v for k, v in counts.items() if k.replace(" ", "")[0] == expected_b2)
    return 1.0 - (ok / shots)


def run_tutorial_5_teleportation_tomography(provider: AliceBobLocalProvider) -> dict[str, Any]:
    shots = 4000
    b_target = provider.get_backend("EMU:40Q:LOGICAL_TARGET", n_qubits=3)
    cardinal_fidelities_target: dict[str, float] = {}
    nc02_no_feedforward_fidelities: dict[str, float] = {}

    for idx_s, st in enumerate(("0", "1", "+", "-")):
        qc_ff = _build_teleportation_tomography_qiskit26(st, enable_feedforward=True)
        tr_ff = transpile(qc_ff, b_target, seed_transpiler=TRANSPILER_SEED)
        cnt_ff = b_target.run(tr_ff, shots=shots, seed_simulator=SIM_SEED + 6000 + idx_s).result().get_counts()
        fid_ff = 1.0 - _teleportation_error_from_counts(st, cnt_ff, shots)
        cardinal_fidelities_target[st] = round(fid_ff, 6)
        assert fid_ff >= 0.995

        # Negative Control NC-AB-TUT-02: disable classical feed-forward if_test -> collapses to ~0.50!
        qc_noff = _build_teleportation_tomography_qiskit26(st, enable_feedforward=False)
        tr_noff = transpile(qc_noff, b_target, seed_transpiler=TRANSPILER_SEED)
        cnt_noff = b_target.run(tr_noff, shots=shots, seed_simulator=SIM_SEED + 6100 + idx_s).result().get_counts()
        fid_noff = 1.0 - _teleportation_error_from_counts(st, cnt_noff, shots)
        nc02_no_feedforward_fidelities[st] = round(fid_noff, 5)
        assert 0.45 <= fid_noff <= 0.55

    # 2D (d, nbar) landscape at k1=100, k2=100_000 (k1/k2 = 1e-3, exact Tutorial 3 Cell 18)
    distances = [3, 5, 7, 9, 11]
    nbars = [4.0, 8.0, 12.0, 16.0, 20.0]
    k1, k2 = 100.0, 100_000.0
    shots_grid = 5000

    qc_zero = _build_teleportation_tomography_qiskit26("0", enable_feedforward=True)
    qc_plus = _build_teleportation_tomography_qiskit26("+", enable_feedforward=True)

    bf_landscape: dict[str, dict[str, float]] = {}
    pf_landscape: dict[str, dict[str, float]] = {}

    for j, d in enumerate(distances):
        bf_row: dict[str, float] = {}
        pf_row: dict[str, float] = {}
        for i, nb in enumerate(nbars):
            b_custom = provider.get_backend(
                "EMU:40Q:LOGICAL_TARGET",
                n_qubits=3,
                distance=d,
                average_nb_photons=nb,
                kappa_1=k1,
                kappa_2=k2,
            )
            tr0 = transpile(qc_zero, b_custom, seed_transpiler=TRANSPILER_SEED)
            trp = transpile(qc_plus, b_custom, seed_transpiler=TRANSPILER_SEED)
            c0 = b_custom.run(tr0, shots=shots_grid, seed_simulator=SIM_SEED + 6200 + 20 * j + i).result().get_counts()
            cp = b_custom.run(trp, shots=shots_grid, seed_simulator=SIM_SEED + 6500 + 20 * j + i).result().get_counts()
            bf_row[str(int(nb))] = round(_teleportation_error_from_counts("0", c0, shots_grid), 6)
            pf_row[str(int(nb))] = round(_teleportation_error_from_counts("+", cp, shots_grid), 6)
        bf_landscape[str(d)] = bf_row
        pf_landscape[str(d)] = pf_row

    # Bit-flip drops sharply from nbar=4 to nbar=12 at every distance; phase-flip at nbar=4 drops with d!
    for d in distances:
        assert bf_landscape[str(d)]["12"] < bf_landscape[str(d)]["4"]
    assert pf_landscape["11"]["4"] < pf_landscape["3"]["4"]

    return {
        "tutorial_id": "T5_DYNAMIC_TELEPORTATION_TOMOGRAPHY",
        "logical_target_cardinal_fidelities": cardinal_fidelities_target,
        "nc_ab_tut_02_no_feedforward_fidelities": nc02_no_feedforward_fidelities,
        "landscape_k1_over_k2_1e3_shots": shots_grid,
        "bit_flip_error_by_d_and_nbar": bf_landscape,
        "phase_flip_error_by_d_and_nbar": pf_landscape,
    }


# ==============================================================================
# T6: SWAP-Test Logical Processor Benchmark & Optimal Photon Curve nbar*(d)
# ==============================================================================
def _build_swap_test_circuit(n_state_qubits: int = 2, equal: bool = True) -> QuantumCircuit:
    ctrl = QuantumRegister(1, "ctrl")
    q1 = QuantumRegister(n_state_qubits, "q")
    q2 = QuantumRegister(n_state_qubits, "r")
    c = ClassicalRegister(1, "c")
    qc = QuantumCircuit(ctrl, q1, q2, c)
    if equal:
        qc.rx(0.3, q1[0])
        qc.rz(0.3, q1[0])
        if n_state_qubits >= 2:
            qc.rx(0.1, q1[1])
        qc.rx(0.3, q2[0])
        qc.rz(0.3, q2[0])
        if n_state_qubits >= 2:
            qc.rx(0.1, q2[1])
    else:
        for i in range(n_state_qubits):
            qc.x(q1[i])
    qc.h(ctrl[0])
    for i in range(n_state_qubits):
        qc.cswap(ctrl[0], q1[i], q2[i])
    qc.h(ctrl[0])
    qc.measure(ctrl[0], c[0])
    return qc


def run_tutorial_6_swap_test_benchmark(provider: AliceBobLocalProvider) -> dict[str, Any]:
    n_swap_qubits = 5  # 1 ctrl + 2 q1 + 2 q2
    b_noiseless = provider.get_backend("EMU:40Q:LOGICAL_NOISELESS", n_qubits=n_swap_qubits)
    shots_ref = 4000

    # Transpile equal and orthogonal SWAP-test circuits ONCE through Solovay-Kitaev SKSynthesisPlugin (recursion_degree=2)
    sk_cfg = {"recursion_degree": 2}
    qc_eq = _build_swap_test_circuit(n_state_qubits=2, equal=True)
    qc_orth = _build_swap_test_circuit(n_state_qubits=2, equal=False)
    synth_eq = transpile(qc_eq, b_noiseless, unitary_synthesis_plugin_config=sk_cfg, seed_transpiler=TRANSPILER_SEED)
    synth_orth = transpile(qc_orth, b_noiseless, unitary_synthesis_plugin_config=sk_cfg, seed_transpiler=TRANSPILER_SEED)

    cnt_eq_nl = b_noiseless.run(synth_eq, shots=shots_ref, seed_simulator=SIM_SEED + 7000).result().get_counts()
    cnt_orth_nl = b_noiseless.run(synth_orth, shots=shots_ref, seed_simulator=SIM_SEED + 7001).result().get_counts()
    p0_eq_noiseless = cnt_eq_nl.get("0", 0) / shots_ref
    p0_orth_noiseless = cnt_orth_nl.get("0", 0) / shots_ref

    assert p0_eq_noiseless >= 0.99
    # Negative Control NC-AB-TUT-03: orthogonal states yield P(0) ~ 0.50
    assert 0.46 <= p0_orth_noiseless <= 0.54

    # Keep strictly the 5 active qubits (NEVER pad to 40 noisy non-Clifford qubits!)
    gate_only_eq = QuantumCircuit(n_swap_qubits, 1)
    for ci in synth_eq.data:
        if ci.operation.name not in {"delay", "initialize"}:
            q_idx = [synth_eq.find_bit(q).index for q in ci.qubits]
            c_idx = [synth_eq.find_bit(cb).index for cb in ci.clbits]
            if all(q < n_swap_qubits for q in q_idx):
                gate_only_eq.append(ci.operation, q_idx, c_idx)

    # 2D (d, nbar) U-curve sweep at k1=100, k2=1_000_000 (k1/k2 = 1e-4, Tutorial 4 Cell 43-49)
    distances = [3, 5, 7, 9, 11, 13]
    nbars = [4.0, 6.0, 8.0, 10.0, 12.0, 14.0, 16.0]
    k1, k2 = 100.0, 1_000_000.0
    shots_grid = 2000

    err_matrix: dict[str, dict[str, float]] = {}
    optimal_nbar_by_d: dict[str, float] = {}
    min_err_by_d: dict[str, float] = {}

    for i_d, d in enumerate(distances):
        row: dict[str, float] = {}
        best_nb = nbars[0]
        best_err = 2.0
        for i_n, nb in enumerate(nbars):
            b_log = provider.get_backend(
                "EMU:40Q:LOGICAL_TARGET",
                n_qubits=n_swap_qubits,
                distance=d,
                average_nb_photons=nb,
                kappa_1=k1,
                kappa_2=k2,
            )
            b_log._translation_stage_plugin = "state_preparation"
            tr_cell = transpile(gate_only_eq, b_log, optimization_level=0, seed_transpiler=TRANSPILER_SEED)
            cnt_cell = b_log.run(
                tr_cell, shots=shots_grid, seed_simulator=SIM_SEED + 7100 + 20 * i_d + i_n
            ).result().get_counts()
            err_rate = 1.0 - (cnt_cell.get("0", 0) / shots_grid)
            row[str(int(nb))] = round(err_rate, 6)
            if err_rate < best_err:
                best_err = err_rate
                best_nb = nb
        err_matrix[str(d)] = row
        optimal_nbar_by_d[str(d)] = best_nb
        min_err_by_d[str(d)] = round(best_err, 6)

    assert optimal_nbar_by_d["13"] > optimal_nbar_by_d["3"], (
        f"Expected optimal nbar*(13) > nbar*(3), got {optimal_nbar_by_d}"
    )
    assert min_err_by_d["13"] < min_err_by_d["3"]

    return {
        "tutorial_id": "T6_SWAP_TEST_LOGICAL_BENCHMARK",
        "sk_synthesized_gate_counts": {str(k): int(v) for k, v in gate_only_eq.count_ops().items()},
        "noiseless_equal_P0": round(p0_eq_noiseless, 6),
        "nc_ab_tut_03_noiseless_orthogonal_P0": round(p0_orth_noiseless, 6),
        "sweep_k1_over_k2_1e4_shots": shots_grid,
        "circuit_error_by_d_and_nbar": err_matrix,
        "optimal_nbar_by_distance": optimal_nbar_by_d,
        "min_circuit_error_by_distance": min_err_by_d,
    }


# ==============================================================================
# T7: Dynamiqs 0.3.7 CPU 2-Photon Cat Stabilization + QuTiP Cross-Check + Helium 18Q QIR
# ==============================================================================
def _trace_distance(rho_a: np.ndarray, rho_b: np.ndarray) -> float:
    diff = 0.5 * ((rho_a - rho_b) + (rho_a - rho_b).conj().T)
    eigs = np.linalg.eigvalsh(diff)
    return 0.5 * float(np.sum(np.abs(eigs)))


def run_tutorial_7_dynamiqs_and_helium_qir(provider: AliceBobLocalProvider) -> dict[str, Any]:
    na = 24
    alpha = 2.0
    kappa_2 = 1.0
    kappa_1 = 0.02
    tsave = np.linspace(0.0, 4.0, 41)

    # 1. Dynamiqs CPU coherent-state free rotation (Tutorial__Dynamiqs.ipynb)
    dq_method = dq.method.Tsit5(rtol=1e-8, atol=1e-9)
    qt_opts = {"rtol": 1e-8, "atol": 1e-10}
    a_dq = dq.destroy(na)
    omega = 1.0
    res_se = dq.sesolve(
        -omega * dq.dag(a_dq) @ a_dq,
        dq.coherent(na, alpha),
        np.linspace(0.0, math.pi / omega, 25),
        method=dq_method,
        progress_meter=False,
    )
    target_minus = dq.coherent(na, -alpha)
    psi_final_se = np.asarray(res_se.states[-1]).reshape(-1)
    psi_target_se = np.asarray(target_minus).reshape(-1)
    fid_se = float(abs(np.vdot(psi_target_se, psi_final_se)) ** 2)
    assert fid_se >= 1.0 - 1e-5

    # 2. Vacuum |0> -> Even Cat |C_alpha^+> pure 2-photon pumping (Tutorial__Introduction_to_Cats.ipynb)
    l2_dq = math.sqrt(kappa_2) * (a_dq @ a_dq - (alpha**2) * dq.eye(na))
    res_pump_even = dq.mesolve(dq.zeros(na), [l2_dq], dq.fock(na, 0), tsave, method=dq_method, progress_meter=False)
    cat_even_dq = dq.unit(dq.coherent(na, alpha) + dq.coherent(na, -alpha))
    cat_odd_dq = dq.unit(dq.coherent(na, alpha) - dq.coherent(na, -alpha))
    parity_mat = np.diag([(-1.0) ** n for n in range(na)])

    rho_even_dq = np.asarray(res_pump_even.states[-1])
    ket_even = np.asarray(cat_even_dq).reshape(-1)
    ket_odd = np.asarray(cat_odd_dq).reshape(-1)
    fid_even_from_vac = float(np.real(ket_even.conj() @ rho_even_dq @ ket_even))
    parity_even = float(np.real(np.trace(parity_mat @ rho_even_dq)))

    # Independent QuTiP 5.3.1 mesolve cross-check (QuTiP 5 API: c_ops passed by keyword / 4th arg, no 5th positional [])
    a_qt = qt.destroy(na)
    l2_qt = math.sqrt(kappa_2) * (a_qt * a_qt - (alpha**2) * qt.qeye(na))
    res_qt_even = qt.mesolve(0.0 * a_qt.dag() * a_qt, qt.fock_dm(na, 0), tsave, c_ops=[l2_qt], options=qt_opts)
    rho_even_qt = res_qt_even.states[-1].full()
    td_even_dq_vs_qt = _trace_distance(rho_even_dq, rho_even_qt)

    assert fid_even_from_vac >= 0.999
    assert parity_even >= 0.9999
    assert td_even_dq_vs_qt <= 1e-5

    # 3. Negative Control NC-AB-TUT-04a: Odd Fock |1> -> Odd Cat |C_alpha^-> (0 overlap with even cat!)
    res_pump_odd = dq.mesolve(dq.zeros(na), [l2_dq], dq.fock(na, 1), tsave, method=dq_method, progress_meter=False)
    rho_odd_dq = np.asarray(res_pump_odd.states[-1])
    fid_odd_from_fock1 = float(np.real(ket_odd.conj() @ rho_odd_dq @ ket_odd))
    overlap_with_even_from_fock1 = float(np.real(ket_even.conj() @ rho_odd_dq @ ket_even))
    assert fid_odd_from_fock1 >= 0.999
    assert overlap_with_even_from_fock1 <= 1e-6

    # 4. NC-AB-TUT-04b: 2-photon stabilization + 1-photon loss L_1 = sqrt(kappa_1) a starting from |C_alpha^+>
    l1_dq = math.sqrt(kappa_1) * a_dq
    res_loss_dq = dq.mesolve(dq.zeros(na), [l2_dq, l1_dq], cat_even_dq, tsave, method=dq_method, progress_meter=False)
    l1_qt = math.sqrt(kappa_1) * a_qt
    cat_even_qt = (qt.coherent(na, alpha) + qt.coherent(na, -alpha)).unit()
    res_loss_qt = qt.mesolve(0.0 * a_qt.dag() * a_qt, qt.ket2dm(cat_even_qt), tsave, c_ops=[l2_qt, l1_qt], options=qt_opts)

    rho_loss_dq_end = np.asarray(res_loss_dq.states[-1])
    rho_loss_qt_end = res_loss_qt.states[-1].full()
    td_loss_dq_vs_qt = _trace_distance(rho_loss_dq_end, rho_loss_qt_end)
    assert td_loss_dq_vs_qt <= 1e-5

    parity_curve = [float(np.real(np.trace(parity_mat @ np.asarray(st)))) for st in res_loss_dq.states]
    # Parity <P>(t) ~ exp(-2 * Gamma_pf * t) with Gamma_pf ~ kappa_1 * |alpha|^2 = 0.08 -> 2*Gamma_pf ~ 0.16
    assert parity_curve[-1] < 0.70  # substantial parity decay under kappa_1 > 0
    cat_subspace_pop_end = float(
        np.real(ket_even.conj() @ rho_loss_dq_end @ ket_even) + np.real(ket_odd.conj() @ rho_loss_dq_end @ ket_odd)
    )
    assert cat_subspace_pop_end >= 0.98  # stays stabilized inside cat manifold!

    # 5. EMU:18Q:HELIUM_NOISELESS QIR compilation, bias-preserving Bell state & NC-AB-TUT-05
    b_helium = provider.get_backend("EMU:18Q:HELIUM_NOISELESS")
    qc_bell_bp = QuantumCircuit(2, 2)
    qc_bell_bp.initialize("+", 0)
    qc_bell_bp.initialize("0", 1)
    qc_bell_bp.cx(0, 1)
    qc_bell_bp.measure(0, 0)
    qc_bell_bp.measure(1, 1)
    with warnings.catch_warnings(record=True) as w_bp:
        warnings.simplefilter("always")
        tr_bp = transpile(qc_bell_bp, b_helium, seed_transpiler=TRANSPILER_SEED)
        cnt_bp = b_helium.run(tr_bp, shots=2000).result().get_counts()
    bp_qgate_warnings = [str(w.message) for w in w_bp if "breaks the noise bias" in str(w.message)]
    bell_corr_prob = (cnt_bp.get("00", 0) + cnt_bp.get("11", 0)) / 2000.0
    assert len(bp_qgate_warnings) == 0
    assert bell_corr_prob == 1.0

    # NC-AB-TUT-05a: inserting sx triggers bias-breaking Q-gate warning
    qc_sx = QuantumCircuit(1, 1)
    qc_sx.sx(0)
    qc_sx.measure(0, 0)
    with warnings.catch_warnings(record=True) as w_sx:
        warnings.simplefilter("always")
        tr_sx = transpile(qc_sx, b_helium, seed_transpiler=TRANSPILER_SEED)
        _ = b_helium.run(tr_sx, shots=100).result().get_counts()
    sx_bias_warnings = [str(w.message) for w in w_sx if "breaks the noise bias" in str(w.message)]
    assert len(sx_bias_warnings) >= 1

    # NC-AB-TUT-05b: untranspiled unsupported instruction (`swap`) strictly refused by Helium QIR
    qc_bad = QuantumCircuit(2, 1)
    qc_bad.swap(0, 1)
    qc_bad.measure(0, 0)
    helium_refused = False
    try:
        b_helium.run(qc_bad, shots=10).result()
    except ProgramRefusedError as exc:
        helium_refused = "__quantum__qis__swap__body" in str(exc)
    assert helium_refused is True

    return {
        "tutorial_id": "T7_DYNAMIQS_CPU_2PHOTON_CAT_AND_HELIUM_QIR",
        "dynamiqs_version": dq.__version__,
        "qutip_version": qt.__version__,
        "sesolve_coherent_pi_rotation_fidelity": round(fid_se, 8),
        "vacuum_to_even_cat_fidelity_t4": round(fid_even_from_vac, 8),
        "vacuum_to_even_cat_parity_t4": round(parity_even, 8),
        "trace_distance_dynamiqs_vs_qutip_pure_2photon": td_even_dq_vs_qt,
        "nc_ab_tut_04_fock1_to_odd_cat_fidelity": round(fid_odd_from_fock1, 8),
        "nc_ab_tut_04_fock1_overlap_with_even_cat": overlap_with_even_from_fock1,
        "lossy_2photon_plus_1photon_trace_distance_vs_qutip": td_loss_dq_vs_qt,
        "lossy_parity_decay_curve_t0_to_t4": [round(v, 6) for v in parity_curve[::5]],
        "lossy_cat_manifold_population_t4": round(cat_subspace_pop_end, 6),
        "helium_18q_bias_preserving_bell_P00_plus_P11": bell_corr_prob,
        "helium_18q_bias_preserving_qgate_warnings": len(bp_qgate_warnings),
        "nc_ab_tut_05_sx_bias_warning_triggered": len(sx_bias_warnings) >= 1,
        "nc_ab_tut_05_unsupported_gate_refused": helium_refused,
    }


def _render_6panel_summary_figure(
    t1: dict[str, Any],
    t2: dict[str, Any],
    t3: dict[str, Any],
    t4: dict[str, Any],
    t6: dict[str, Any],
    t7: dict[str, Any],
) -> dict[str, str]:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 3, figsize=(16.5, 9.5), dpi=300)
    fig.suptitle(
        "Alice & Bob Open-Source SDK Classic Tutorials — Reproduced Reference Baselines (Felis + PyMatching + Dynamiqs CPU)",
        fontsize=13.5,
        fontweight="bold",
    )

    # Panel (a): T1 Lescanne 2020 T_bf & Gamma_pf
    ax = axes[0, 0]
    nb1 = [r["nbar"] for r in t1["sweep"]]
    tbf1 = [r["fitted_T_bf_us"] for r in t1["sweep"]]
    gpf1 = [r["fitted_gamma_pf_tutorial_mhz"] for r in t1["sweep"]]
    ax.semilogy(nb1, tbf1, "o-", color="#1b5e20", lw=2.0, label=r"$T_{\mathrm{bf}}(\bar{n})$ [$\mu$s]")
    ax.axhline(1000.0, color="#1b5e20", ls="--", lw=1.1, label="1 ms saturation floor")
    ax2 = ax.twinx()
    ax2.plot(nb1, gpf1, "s--", color="#b71c1c", lw=1.8, label=r"$0.5/T_{\mathrm{pf}}$ [MHz]")
    ax.set_title("(a) T1: Lescanne 2020 Digital Twin", fontsize=11, fontweight="bold")
    ax.set_xlabel(r"Photon number $\bar{n} = |\alpha|^2$")
    ax.set_ylabel(r"Bit-flip time $T_{\mathrm{bf}}$ [$\mu$s]", color="#1b5e20")
    ax2.set_ylabel(r"Phase-flip rate $0.5/T_{\mathrm{pf}}$ [MHz]", color="#b71c1c")
    ax.grid(True, alpha=0.3)

    # Panel (b): T2 R_Z(theta) damped Ramsey oscillations
    ax = axes[0, 1]
    ang = np.array(t2["angles_rad"]) / math.pi
    for nb_k, col in (("9", "#c62828"), ("16", "#ef6c00"), ("25", "#1565c0")):
        ax.plot(ang, t2["damped_ramsey_P_minus_k1_over_k2_1e2"][nb_k], "o-", ms=3, lw=1.3, color=col, label=rf"$\bar{{n}}={nb_k}$")
    ax.set_title(r"(b) T2: Physical Cat $R_Z(\theta)$ Oscillations", fontsize=11, fontweight="bold")
    ax.set_xlabel(r"Rotation angle $\theta / \pi$")
    ax.set_ylabel(r"Measured $P(|-\rangle)$")
    ax.legend(fontsize=8.5)
    ax.grid(True, alpha=0.3)

    # Panel (c): T3 Multi-round Repetition Code Threshold
    ax = axes[0, 2]
    ratios = [1e-4, 3e-4, 1e-3, 5e-3]
    r_keys = ["1e-04", "3e-04", "1e-03", "5e-03"]
    for d_k, col in (("3", "#6a1b9a"), ("5", "#1565c0"), ("7", "#2e7d32"), ("9", "#ef6c00")):
        vals = [max(t3["ler_by_distance_and_ratio"][d_k][rk], 2e-5) for rk in r_keys]
        ax.loglog(ratios, vals, "o-", lw=1.8, color=col, label=f"d={d_k} ({2*int(d_k)-1} cats)")
    ax.set_title("(c) T3: 40Q Repetition Code + PyMatching", fontsize=11, fontweight="bold")
    ax.set_xlabel(r"Dissipation ratio $\kappa_1 / \kappa_2$ ($\bar{n}=16$)")
    ax.set_ylabel("Logical phase-flip error rate")
    ax.legend(fontsize=8.5)
    ax.grid(True, which="both", alpha=0.3)

    # Panel (d): T4 Grover 3-SAT & Unique-111 across Logical Backends
    ax = axes[1, 0]
    labels_g = ["Noiseless", "Target\n(d=15,n=19)", "Early\n(d=13,n=7)", "Degraded\n(d=5,n=4)"]
    keys_g = [
        "LOGICAL_NOISELESS",
        "LOGICAL_TARGET_d15_nbar19",
        "LOGICAL_EARLY_d13_nbar7",
        "LOGICAL_EARLY_DEGRADED_d5_nbar4",
    ]
    x_pos = np.arange(len(labels_g))
    u_vals = [t4["unique_111_results"][k]["success_prob_111"] for k in keys_g]
    s_vals = [t4["dimacs_5clause_3sat_results"][k]["success_prob"] for k in keys_g]
    ax.bar(x_pos - 0.17, u_vals, width=0.33, color="#1565c0", label="Grover |111> (2 steps)")
    ax.bar(x_pos + 0.17, s_vals, width=0.33, color="#00897b", label="5-Clause 3-SAT (1 step)")
    ax.set_xticks(x_pos)
    ax.set_xticklabels(labels_g, fontsize=8.5)
    ax.set_ylim(0.0, 1.05)
    ax.set_title("(d) T4: Grover Search on Logical Cats", fontsize=11, fontweight="bold")
    ax.set_ylabel("Success probability")
    ax.legend(fontsize=8.5)
    ax.grid(True, axis="y", alpha=0.3)

    # Panel (e): T6 SWAP-Test U-Curve & Optimal Photon Curve
    ax = axes[1, 1]
    nb6 = [4, 6, 8, 10, 12, 14, 16]
    for d_k, col in (("3", "#c62828"), ("7", "#ef6c00"), ("11", "#1565c0"), ("13", "#1b5e20")):
        y6 = [max(t6["circuit_error_by_d_and_nbar"][d_k][str(n)], 1e-4) for n in nb6]
        ax.semilogy(nb6, y6, "o-", lw=1.7, color=col, label=f"d={d_k} (opt n*={int(t6['optimal_nbar_by_distance'][d_k])})")
    ax.set_title(r"(e) T6: SWAP-Test Dual-Scale U-Curve ($\kappa_1/\kappa_2=10^{-4}$)", fontsize=11, fontweight="bold")
    ax.set_xlabel(r"Photon number $\bar{n}$")
    ax.set_ylabel("SWAP-test circuit error `1 - P(0)`")
    ax.legend(fontsize=8)
    ax.grid(True, which="both", alpha=0.3)

    # Panel (f): T7 Dynamiqs 2-Photon Cat Parity Decay & Manifold Stabilization
    ax = axes[1, 2]
    t_grid = np.linspace(0.0, 4.0, len(t7["lossy_parity_decay_curve_t0_to_t4"]))
    ax.plot(t_grid, t7["lossy_parity_decay_curve_t0_to_t4"], "o-", color="#283593", lw=2.0, label=r"Dynamiqs $\langle \Pi \rangle(t)$ ($\kappa_1/\kappa_2=0.02$)")
    ax.plot(t_grid, np.exp(-2.0 * 0.02 * 4.0 * t_grid), "--", color="#d84315", lw=1.6, label=r"Asymptotic $e^{-2\kappa_1|\alpha|^2 t}$")
    ax.set_ylim(0.0, 1.05)
    ax.set_title("(f) T7: Dynamiqs CPU 2-Photon Cat Dynamics", fontsize=11, fontweight="bold")
    ax.set_xlabel(r"Dimensionless time $\kappa_2 t$")
    ax.set_ylabel(r"Photon parity $\langle (-1)^{a^\dagger a} \rangle$")
    ax.legend(fontsize=8.5)
    ax.grid(True, alpha=0.3)

    plt.tight_layout(rect=(0, 0, 1, 0.955))
    png_path = FIG_DIR / "alice_bob_sdk_classic_tutorials_baselines.png"
    svg_path = FIG_DIR / "alice_bob_sdk_classic_tutorials_baselines.svg"
    fig.savefig(png_path, dpi=300)
    fig.savefig(svg_path)
    plt.close(fig)
    return {
        "png_300dpi": str(png_path.relative_to(HERE.parent.parent)),
        "svg": str(svg_path.relative_to(HERE.parent.parent)),
    }


def run_all_classic_tutorials(write_outputs: bool = True) -> dict[str, Any]:
    import time

    t0 = time.perf_counter()
    provider = AliceBobLocalProvider()
    avail_backends = [b.name for b in provider.backends()]
    assert len(avail_backends) == 7

    t1 = run_tutorial_1_lescanne_2020(provider)
    print(f"[T1 Lescanne 2020] PASS ({time.perf_counter() - t0:.1f}s)", flush=True)
    t2 = run_tutorial_2_rz_oscillations(provider)
    print(f"[T2 R_Z Oscillations] PASS ({time.perf_counter() - t0:.1f}s)", flush=True)
    t3 = run_tutorial_3_repetition_code_threshold(provider)
    print(f"[T3 Repetition Code + PyMatching] PASS ({time.perf_counter() - t0:.1f}s)", flush=True)
    t4 = run_tutorial_4_grover_logical_cats(provider)
    print(f"[T4 Grover Logical Cats] PASS ({time.perf_counter() - t0:.1f}s)", flush=True)
    t5 = run_tutorial_5_teleportation_tomography(provider)
    print(f"[T5 Dynamic Teleportation] PASS ({time.perf_counter() - t0:.1f}s)", flush=True)
    t6 = run_tutorial_6_swap_test_benchmark(provider)
    print(f"[T6 SWAP-Test Dual-Scale] PASS ({time.perf_counter() - t0:.1f}s)", flush=True)
    t7 = run_tutorial_7_dynamiqs_and_helium_qir(provider)
    print(f"[T7 Dynamiqs CPU + Helium QIR] PASS ({time.perf_counter() - t0:.1f}s)", flush=True)

    fig_paths = _render_6panel_summary_figure(t1, t2, t3, t4, t6, t7) if write_outputs else {}

    report: dict[str, Any] = {
        "experiment_id": "QC2-P6",
        "milestones": ["Q2-18", "Q4-13"],
        "epistemic_tier": "proposed tier N [Tier X] / B (awaiting H-TIER)",
        "cpu_only_enforced": True,
        "gpu_hours_used": 0.0,
        "remote_qpu_calls": 0,
        "fixed_seeds": {"simulator_seed": SIM_SEED, "transpiler_seed": TRANSPILER_SEED},
        "exercised_felis_backends": avail_backends,
        "tutorials": {
            "T1_lescanne_2020": t1,
            "T2_rz_oscillations": t2,
            "T3_repetition_code_pymatching": t3,
            "T4_grover_logical_cats": t4,
            "T5_teleportation_tomography": t5,
            "T6_swap_test_dual_scale": t6,
            "T7_dynamiqs_2photon_and_helium_qir": t7,
        },
        "figures": fig_paths,
        "all_7_tutorials_and_5_negative_controls_passed": True,
    }
    canonical = json.dumps(report, sort_keys=True, separators=(",", ":")).encode("utf-8")
    report["sha256_payload"] = hashlib.sha256(canonical).hexdigest()
    if write_outputs:
        REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run_all_classic_tutorials(write_outputs=True)
    print("All 7 Alice & Bob SDK classic tutorials reproduced! SHA-256:", rep["sha256_payload"])
    print("  T1 Lescanne 2020: T_bf(3)/T_bf(1) =", rep["tutorials"]["T1_lescanne_2020"]["presaturation_T_bf_ratio_nbar3_over_nbar1"],
          "sat_us =", rep["tutorials"]["T1_lescanne_2020"]["saturation_plateau_mean_us_nbar5_to_7"],
          "Gamma_pf R^2 =", rep["tutorials"]["T1_lescanne_2020"]["phase_flip_linear_r2"])
    print("  T2 R_Z(theta): dur_ratio(9/25) =", rep["tutorials"]["T2_rz_oscillations"]["duration_ratio_nbar9_over_nbar25"],
          "12pi err =", rep["tutorials"]["T2_rz_oscillations"]["isolated_12pi_phase_flip_k1_over_k2_1e4"])
    print("  T3 RepCode PyMatching LER(d=3..9 @ 3e-4):",
          {d: rep["tutorials"]["T3_repetition_code_pymatching"]["ler_by_distance_and_ratio"][str(d)]["3e-04"] for d in (3, 5, 7, 9)})
    print("  T4 Grover |111> probs:",
          {k: v["success_prob_111"] for k, v in rep["tutorials"]["T4_grover_logical_cats"]["unique_111_results"].items()})
    print("  T5 Teleportation target fidelities:", rep["tutorials"]["T5_teleportation_tomography"]["logical_target_cardinal_fidelities"])
    print("  T6 SWAP-test optimal nbar*(d):", rep["tutorials"]["T6_swap_test_dual_scale"]["optimal_nbar_by_distance"])
    print("  T7 Dynamiqs even-cat fidelity =", rep["tutorials"]["T7_dynamiqs_2photon_and_helium_qir"]["vacuum_to_even_cat_fidelity_t4"],
          "TD vs QuTiP =", rep["tutorials"]["T7_dynamiqs_2photon_and_helium_qir"]["trace_distance_dynamiqs_vs_qutip_pure_2photon"])
