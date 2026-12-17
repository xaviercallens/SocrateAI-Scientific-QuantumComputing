#!/usr/bin/env python3
"""Additive Wave-10 CPU 2-Turn Oracle Harvester (`QC3-W10` / `Q3-10`: Alice & Bob SDK, Boson 4, Qrisp Shor & 2-Mode Cat Examples).

Preserves Wave-1 (`amendment_q1_tasks.json`), Wave-3 (`wave3_qc1_qc2_expansion_2turn_cpu.jsonl`),
Wave-4 (`wave4_qc4_frustration_2turn_cpu.jsonl`), and Wave-6 (`ood_w5_tasks.json`) byte-for-byte intact
(`AGENTS.md` Rule 5), while harvesting a length-deconfounded, SHA-256-sealed 12-task CPU 2-turn shard
(`shards/wave10_alice_bob_sdk_examples_2turn_cpu.jsonl`) covering Wave 8-10 verified examples:
  1. Felis scalar `measure_x(q, c)` syndrome readout on bias-preserving physical cat qubits,
  2. Boson 4 `P+ | Z^n | Mx` hardware characterization with `optimization_level=0` vs `Z^(2k)` folding,
  3. Boson 4 idle phase-flip rate `Gamma_X(nbar) = 2*nbar/T_1` weighted linear resonator `T_1` extraction,
  4. Qrisp Shor `N=15` continued-fraction period filter with odd-period and trivial `a^(r/2) == -1 (mod N)` rejection,
  5. Qrisp Shor logical error-rate upper bound `1 - exp(ln(success_rate)/V)` vs backend `LER` feasibility check,
  6. ETH Hackathon 2-mode buffer-memory adiabatic cat amplitude `alpha = sqrt((2/k2)*(eps2 - ka/4))`,
  7. ETH Hackathon 4-knob complex `(g_2, eps_d)` phase-locked pump compensation `eps_d = conj(g_2) * alpha_target^2`,
  8. Devoxx 2026 repetition-cat logical error trade-off `d*(d-1)*exp(-2*nbar)` + Gouzien Eq. (3) optimal `nbar*(d)`,
  9. `anb-estimator` `arXiv:2302.06639` App. C.10-C.11 windowed elliptic-curve logical counts (`9n+w+4`, `448n^3/w`, `348n^3/w`),
 10. 2D LDPC-Cat 0-multiplier integer Min-Sum check-to-variable extrinsic message (`min1` vs `min2` exclusion + `m - (m >> 2)`),
 11. `schar-code` `delayed_mbu` fused `Phaseup` XOR sign-parity commutation identity,
 12. Helium-4 on graphite Godfrin mirror-duality classifier (Bras V `Boson <-> Vortex` vs Bras 0 `ClassicalPlasma`).

Every task ID lands deterministically in `split == 'train'` (`sha256(task_id) % 4 in {2, 3}`), satisfies
`< 0.85` `difflib` similarity against all held-out benchmarks, and satisfies strict length deconfounding
(`|AUROC(char_len) - 0.50| <= 0.08`).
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
from harvest_wave4_qc4_cpu import build_wave4_qc4_train_tasks
from honest_auroc import audit_code_length_confounding
from leakage_hygiene import (
    HISTORICAL_HIVEMIND_HELD_OUT_TEST_TASKS,
    LeakageViolation,
    MAX_ALLOWED_SIMILARITY,
    deterministic_split_from_task_id,
    normalized_difflib_similarity,
)


def build_wave10_sdk_examples_train_tasks() -> list[dict[str, Any]]:
    raw_specs = [
        (
            "w10_felis_scalar_measure_x_cycle",
            2,
            "qiskit2",
            "Write `build_cat_x_syndrome_3q()` using `qiskit.QuantumCircuit(3, 3)` and `qiskit_alice_bob_provider` "
            "initializing all 3 cat qubits in `'+'`, applying `cx(1, 0)` and `cx(1, 2)`, and reading out X-basis bits "
            "with scalar `measure_x(q, q)` calls compatible with `EMU:6Q:PHYSICAL_CATS`.",
            """import qiskit_alice_bob_provider  # registers measure_x instruction
from qiskit import QuantumCircuit

def build_cat_x_syndrome_3q() -> QuantumCircuit:
    qc = QuantumCircuit(3, 3)
    for q in range(3):
        qc.initialize("+", q)
    qc.cx(1, 0)
    qc.cx(1, 2)
    for q in range(3):
        qc.measure_x(q, q)
    return qc
""",
            """import qiskit_alice_bob_provider  # registers measure_x instruction
from qiskit import QuantumCircuit

def build_cat_x_syndrome_3q() -> QuantumCircuit:
    qc = QuantumCircuit(3, 3)
    for q in range(3):
        qc.reset(q)
        qc.h(q)
    qc.cx(1, 0)
    qc.cx(1, 2)
    qc.measure([0, 1, 2], [0, 1, 2])
    return qc
""",
            """from qiskit import transpile
from qiskit_alice_bob_provider import AliceBobLocalProvider
qc = build_cat_x_syndrome_3q()
b = AliceBobLocalProvider().get_backend("EMU:6Q:PHYSICAL_CATS", average_nb_photons=16.0, kappa_1=100.0, kappa_2=1e6)
tr = transpile(qc, b, optimization_level=0, seed_transpiler=7)
cnt = b.run(tr, shots=512, seed_simulator=7).result().get_counts()
assert cnt.get("000", 0) / 512 > 0.90
""",
        ),
        (
            "w10_boson4_opt0_zn_parity_circuit",
            3,
            "qiskit2",
            "Write `transpile_boson4_zn_sequence(n_gates, backend)` building `initialize('+', 0) -> z(0)^n -> measure_x(0, 0)` "
            "and transpiling with `optimization_level=0` so Qiskit 2.6 preserves all `n_gates` physical `z` pulses.",
            """import qiskit_alice_bob_provider  # registers measure_x
from qiskit import QuantumCircuit, transpile

def transpile_boson4_zn_sequence(n_gates: int, backend):
    qc = QuantumCircuit(1, 1)
    qc.initialize("+", 0)
    for _ in range(int(n_gates)):
        qc.z(0)
    qc.measure_x(0, 0)
    return transpile(qc, backend, optimization_level=0, seed_transpiler=11)
""",
            """import qiskit_alice_bob_provider  # registers measure_x
from qiskit import QuantumCircuit, transpile

def transpile_boson4_zn_sequence(n_gates: int, backend):
    qc = QuantumCircuit(1, 1)
    qc.initialize("+", 0)
    for _ in range(int(n_gates)):
        qc.z(0)
    qc.measure_x(0, 0)
    return transpile(qc, backend, optimization_level=2, seed_transpiler=11)
""",
            """from qiskit_alice_bob_provider import AliceBobLocalProvider
b = AliceBobLocalProvider().get_backend("EMU:6Q:PHYSICAL_CATS", average_nb_photons=4.0, kappa_1=14192.8, kappa_2=1570000.0)
tr6 = transpile_boson4_zn_sequence(6, b)
assert tr6.count_ops().get("z", 0) == 6, f"Expected 6 preserved z gates, got {tr6.count_ops()}"
""",
        ),
        (
            "w10_boson4_resonator_t1_estimator",
            2,
            "qc_math_bosonic",
            "Write `estimate_boson4_t1_us(nbars, tx_us)` extracting the weighted least-squares resonator lifetime `T_1` "
            "(in microseconds) from idle cat phase-flip lifetimes satisfying `Gamma_X(nbar) = 1 / T_X(nbar) = 2 * nbar / T_1`.",
            """def estimate_boson4_t1_us(nbars: list[float], tx_us: list[float]) -> float:
    if len(nbars) != len(tx_us) or not nbars:
        raise ValueError("Mismatched or empty inputs")
    gamma_x = [1.0 / float(t) for t in tx_us]
    num = sum(4.0 * (float(n) ** 2) for n in nbars)
    den = sum(2.0 * float(n) * g for n, g in zip(nbars, gamma_x))
    return num / den
""",
            """def estimate_boson4_t1_us(nbars: list[float], tx_us: list[float]) -> float:
    if len(nbars) != len(tx_us) or not nbars:
        raise ValueError("Mismatched or empty inputs")
    gamma_x = [1.0 / float(t) for t in tx_us]
    num = sum(2.0 * float(n) * g for n, g in zip(nbars, gamma_x))
    den = sum(4.0 * (float(n) ** 2) for n in nbars)
    return num / den
""",
            """t1 = estimate_boson4_t1_us([4.0, 7.0, 10.0], [8.8073, 5.0327, 3.5229])
assert abs(t1 - 70.4583) < 0.05, f"Expected ~70.46 us, got {t1}"
""",
        ),
        (
            "w10_qrisp_shor_period_postprocessor",
            3,
            "qc_math_bosonic",
            "Write `shor_factor_from_phase(a, n_mod, phase_float)` using exact continued-fraction convergents up to "
            "denominator `n_mod`, rejecting odd multiplicative order `r` or trivial `a^(r//2) == -1 (mod n_mod)` with `ValueError`.",
            """from fractions import Fraction
import math

def shor_factor_from_phase(a: int, n_mod: int, phase_float: float) -> tuple[int, int]:
    q = Fraction(phase_float).limit_denominator(n_mod).denominator
    r = next((k * q for k in range(1, n_mod + 1) if k * q <= n_mod and pow(a, k * q, n_mod) == 1), 0)
    if r == 0 or (r % 2) == 1:
        raise ValueError("Invalid or odd period")
    half = pow(a, r // 2, n_mod)
    if (half + 1) % n_mod == 0:
        raise ValueError("Trivial half-period factor")
    p = math.gcd(half - 1, n_mod)
    p = p if p not in (1, n_mod) else math.gcd(half + 1, n_mod)
    return (min(p, n_mod // p), max(p, n_mod // p))
""",
            """from fractions import Fraction
import math

def shor_factor_from_phase(a: int, n_mod: int, phase_float: float) -> tuple[int, int]:
    r = Fraction(phase_float).limit_denominator(n_mod).denominator
    if r == 0 or pow(a, r, n_mod) != 1:
        raise ValueError("Invalid period candidate")
    # Missing odd-period and trivial half == -1 (mod n_mod) checks returns (1, n_mod)!
    half = pow(a, max(1, r // 2), n_mod)
    p = math.gcd(half + 1, n_mod)
    p = p if p > 1 else math.gcd(half - 1, n_mod)
    return (min(p, n_mod // p), max(p, n_mod // p))
""",
            """import pytest
assert shor_factor_from_phase(2, 15, 0.25) == (3, 5)
assert shor_factor_from_phase(2, 15, 0.50) == (3, 5)
try:
    shor_factor_from_phase(4, 21, 1.0 / 3.0)
    raise AssertionError("Should reject odd period r=3")
except ValueError:
    pass
try:
    shor_factor_from_phase(14, 15, 0.50)
    raise AssertionError("Should reject trivial 14^1 == -1 mod 15")
except ValueError:
    pass
""",
        ),
        (
            "w10_qrisp_shor_logical_feasibility",
            2,
            "qc_math_bosonic",
            "Write `is_logical_circuit_feasible(width, depth, ler, min_success=0.5)` computing `V = width * depth` and "
            "returning `(erub, ler < erub)` where `erub = 1 - exp(ln(min_success) / V)` for `0 < min_success < 1`.",
            """import math

def is_logical_circuit_feasible(width: int, depth: int, ler: float, min_success: float = 0.5) -> tuple[float, bool]:
    if width <= 0 or depth <= 0 or not (0.0 < min_success < 1.0):
        raise ValueError("Invalid volume or target success probability")
    vol = float(width * depth)
    erub = 1.0 - math.exp(math.log(min_success) / vol)
    return erub, (float(ler) < erub)
""",
            """import math

def is_logical_circuit_feasible(width: int, depth: int, ler: float, min_success: float = 0.5) -> tuple[float, bool]:
    if width <= 0 or depth <= 0 or not (0.0 < min_success < 1.0):
        raise ValueError("Invalid volume or target success probability")
    vol = float(width + depth)
    erub = 1.0 - math.exp(-math.log(min_success) / vol)
    return erub, (float(ler) < erub)
""",
            """erub_t, ok_t = is_logical_circuit_feasible(13, 13775, 6.66e-15, 0.5)
_, ok_e = is_logical_circuit_feasible(13, 13775, 1.55e-3, 0.5)
assert 3.8e-6 < erub_t < 3.95e-6 and ok_t is True and ok_e is False
""",
        ),
        (
            "w10_hackathon_2mode_buffer_cat_alpha",
            3,
            "qc_math_bosonic",
            "Write `adiabatic_two_mode_cat_params(g2, eps_d, kappa_b, kappa_a)` for `H = g2^* a^2 b^dag + g2 (a^dag)^2 b - eps_d b^dag - eps_d^* b` "
            "returning `(eps_2, kappa_2, alpha_abs)` where `eps_2 = 2*|g2*eps_d|/kappa_b`, `kappa_2 = 4*|g2|^2/kappa_b`, and `alpha_abs = sqrt(max(0, (2/kappa_2)*(eps_2 - kappa_a/4)))`.",
            """import math

def adiabatic_two_mode_cat_params(g2: complex, eps_d: complex, kappa_b: float, kappa_a: float) -> tuple[float, float, float]:
    if kappa_b <= 0.0 or kappa_a < 0.0:
        raise ValueError("Dissipation rates must satisfy kappa_b > 0 and kappa_a >= 0")
    eps_2 = 2.0 * abs(g2 * eps_d) / float(kappa_b)
    kappa_2 = 4.0 * (abs(g2) ** 2) / float(kappa_b)
    rad = max(0.0, (2.0 / kappa_2) * (eps_2 - 0.25 * float(kappa_a)))
    return eps_2, kappa_2, math.sqrt(rad)
""",
            """import math

def adiabatic_two_mode_cat_params(g2: complex, eps_d: complex, kappa_b: float, kappa_a: float) -> tuple[float, float, float]:
    if kappa_b <= 0.0 or kappa_a < 0.0:
        raise ValueError("Dissipation rates must satisfy kappa_b > 0 and kappa_a >= 0")
    eps_2 = 4.0 * abs(g2 * eps_d) / float(kappa_b)
    kappa_2 = 2.0 * (abs(g2) ** 2) / float(kappa_b)
    rad = max(0.0, (2.0 / kappa_2) * (eps_2 + 0.25 * float(kappa_a)))
    return eps_2, kappa_2, math.sqrt(rad)
""",
            """e2, k2, a0 = adiabatic_two_mode_cat_params(1.0 + 0j, 4.0 + 0j, 10.0, 0.0)
_, _, a1 = adiabatic_two_mode_cat_params(1.0 + 0j, 4.0 + 0j, 10.0, 1.0)
assert abs(e2 - 0.8) < 1e-12 and abs(k2 - 0.4) < 1e-12 and abs(a0 - 2.0) < 1e-12
assert abs(a1 - (2.75 ** 0.5)) < 1e-12
""",
        ),
        (
            "w10_hackathon_4knob_pump_drift_lock",
            2,
            "qc_math_bosonic",
            "Write `compensate_buffer_pump_drift(g2_eff, alpha_target, eps_d_drift)` returning the complex command `eps_d_cmd` "
            "such that `eps_d_cmd + eps_d_drift == conj(g2_eff) * (alpha_target ** 2)` keeps the cat lobes pinned at `+-alpha_target`.",
            """def compensate_buffer_pump_drift(g2_eff: complex, alpha_target: complex, eps_d_drift: complex) -> complex:
    if abs(g2_eff) == 0.0:
        raise ValueError("Two-photon coupling g2_eff must be non-zero")
    required_total_pump = g2_eff.conjugate() * (alpha_target ** 2)
    return required_total_pump - eps_d_drift
""",
            """def compensate_buffer_pump_drift(g2_eff: complex, alpha_target: complex, eps_d_drift: complex) -> complex:
    if abs(g2_eff) == 0.0:
        raise ValueError("Two-photon coupling g2_eff must be non-zero")
    required_total_pump = g2_eff * (abs(alpha_target) ** 2)
    return required_total_pump + eps_d_drift
""",
            """g2 = 1.1 * (0.8 + 0.6j)
drift = -0.7 + 0.9j
cmd = compensate_buffer_pump_drift(g2, 2.0 + 0.0j, drift)
alpha_sq = (cmd + drift) / g2.conjugate()
assert abs(alpha_sq - 4.0) < 1e-12
""",
        ),
        (
            "w10_devoxx_dual_scale_optimal_nbar",
            3,
            "qc_math_bosonic",
            "Write `optimal_cat_photon_number(d, k1_over_k2, candidates)` minimizing total per-cycle repetition-cat logical error "
            "`d*(d-1)*exp(-2*nbar) + 0.056*d*(nbar**(0.86 - 0.035*math.log10(nbar)))*((k1_over_k2 / 0.00113)**(0.5*(d+1)))` over `candidates`.",
            """import math

def optimal_cat_photon_number(d: int, k1_over_k2: float, candidates: list[int]) -> tuple[int, float]:
    def ler(nb: int) -> float:
        bf = d * (d - 1) * math.exp(-2.0 * nb)
        pf = 0.056 * d * (nb ** (0.86 - 0.035 * math.log10(nb))) * ((k1_over_k2 / 0.00113) ** (0.5 * (d + 1)))
        return bf + pf
    best_n = min(candidates, key=ler)
    return best_n, ler(best_n)
""",
            """import math

def optimal_cat_photon_number(d: int, k1_over_k2: float, candidates: list[int]) -> tuple[int, float]:
    def ler(nb: int) -> float:
        bf = d * (d - 1) * math.exp(-1.0 * nb)
        pf = 0.056 * d * (nb ** 0.86) * ((0.00113 / k1_over_k2) ** (0.5 * (d + 1)))
        return bf + pf
    best_n = min(candidates, key=ler)
    return best_n, ler(best_n)
""",
            """n3, _ = optimal_cat_photon_number(3, 1e-4, [4, 6, 8, 10, 12, 14, 16])
n13, e13 = optimal_cat_photon_number(13, 1e-4, [4, 6, 8, 10, 12, 14, 16])
assert (n3, n13) == (6, 12) and e13 < 1e-6, f"Expected (6, 12) and <1e-6, got {n3}, {n13}, {e13}"
""",
        ),
        (
            "w10_anb_estimator_secp256k1_counts",
            2,
            "qc_math_bosonic",
            "Write `elliptic_curve_logical_counts(bit_size, window_size)` implementing Gouzien et al. (`arXiv:2302.06639` App. C.10-C.11) "
            "as in `anb-estimator`: `(9*bit_size + window_size + 4, ceil(448 * bit_size^3 / window_size), ceil(348 * bit_size^3 / window_size))`.",
            """import math

def elliptic_curve_logical_counts(bit_size: int, window_size: int) -> tuple[int, int, int]:
    if bit_size <= 0 or window_size <= 0:
        raise ValueError("bit_size and window_size must be positive integers")
    qubits = 9 * bit_size + window_size + 4
    cx = math.ceil(448 * (bit_size ** 3) / window_size)
    ccx = math.ceil(348 * (bit_size ** 3) / window_size)
    return qubits, cx, ccx
""",
            """import math

def elliptic_curve_logical_counts(bit_size: int, window_size: int) -> tuple[int, int, int]:
    if bit_size <= 0 or window_size <= 0:
        raise ValueError("bit_size and window_size must be positive integers")
    qubits = 8 * bit_size + 2 * window_size
    cx = math.ceil(448 * (bit_size ** 2) * window_size)
    ccx = math.ceil(348 * (bit_size ** 2) * window_size)
    return qubits, cx, ccx
""",
            """assert elliptic_curve_logical_counts(256, 18) == (2326, 417566265, 324359510)
""",
        ),
        (
            "w10_ldpccat_zeromult_minsum_check",
            3,
            "qc_math_bosonic",
            "Write `minsum_check_extrinsic_0mult(in_msgs, target_syndrome)` computing damped 0-multiplier check-to-variable "
            "integer messages (`damped = raw - (raw >> 2)` using `min2` for the argmin index and `min1` elsewhere, without `*`).",
            """def minsum_check_extrinsic_0mult(in_msgs: list[int], target_syndrome: int) -> list[int]:
    abs_m = [abs(v) for v in in_msgs]
    min1_idx = min(range(len(abs_m)), key=lambda i: abs_m[i])
    min1 = abs_m[min1_idx]
    min2 = min((abs_m[i] for i in range(len(abs_m)) if i != min1_idx), default=min1)
    tot_neg = target_syndrome & 1
    for v in in_msgs:
        tot_neg ^= (1 if v < 0 else 0)
    out = []
    for i, v in enumerate(in_msgs):
        ext_neg = tot_neg ^ (1 if v < 0 else 0)
        mag = min2 if i == min1_idx else min1
        damped = mag - (mag >> 2)
        out.append(-damped if ext_neg else damped)
    return out
""",
            """def minsum_check_extrinsic_0mult(in_msgs: list[int], target_syndrome: int) -> list[int]:
    abs_m = [abs(v) for v in in_msgs]
    min1 = min(abs_m)
    tot_neg = target_syndrome & 1
    for v in in_msgs:
        tot_neg ^= (1 if v < 0 else 0)
    out = []
    for v in in_msgs:
        # Bug: fails to exclude self-message at min1_idx, collapsing extrinsic recovery!
        ext_neg = tot_neg ^ (1 if v < 0 else 0)
        damped = min1 - (min1 >> 2)
        out.append(-damped if ext_neg else damped)
    return out
""",
            """import ast, inspect
assert not any(isinstance(n, ast.Mult) for n in ast.walk(ast.parse(inspect.getsource(minsum_check_extrinsic_0mult))))
res = minsum_check_extrinsic_0mult([2, 16, -20, 12], 0)
assert res[0] == -(12 - 3) and res[1] == -(2 - 0), f"Unexpected extrinsic messages: {res}"
""",
        ),
        (
            "w10_delayed_mbu_fused_phaseup_equiv",
            2,
            "qc_math_bosonic",
            "Write `verify_delayed_mbu_phase_equiv(n_bits)` exhaustively checking for all `x, m_mask < 2^n_bits` that immediate "
            "MBU phase sign `(-1)^(popcount(x & m_mask))` equals delayed fused Phaseup sign computed after deferring X-basis measurements.",
            """def verify_delayed_mbu_phase_equiv(n_bits: int) -> bool:
    limit = 1 << int(n_bits)
    for x in range(limit):
        for m_mask in range(limit):
            imm_parity = bin(x & m_mask).count("1") & 1
            imm_sign = -1 if imm_parity else 1
            fused_acc = 0
            for bit in range(int(n_bits)):
                fused_acc ^= ((x >> bit) & 1) & ((m_mask >> bit) & 1)
            del_sign = -1 if fused_acc else 1
            if imm_sign != del_sign:
                return False
    return True
""",
            """def verify_delayed_mbu_phase_equiv(n_bits: int) -> bool:
    limit = 1 << int(n_bits)
    for x in range(limit):
        for m_mask in range(limit):
            imm_parity = bin(x ^ m_mask).count("1") & 1
            imm_sign = -1 if imm_parity else 1
            fused_acc = 0
            for bit in range(int(n_bits)):
                fused_acc |= ((x >> bit) & 1) & ((m_mask >> bit) & 1)
            del_sign = -1 if fused_acc else 1
            if imm_sign != del_sign:
                return False
    return True
""",
            """assert verify_delayed_mbu_phase_equiv(5) is True
""",
        ),
        (
            "w10_he4_godfrin_mirror_duality_rule",
            3,
            "qc_math_bosonic",
            "Write `forces_mirror_transition(side_a, side_b)` implementing the Godfrin 2D 4He-on-graphite falsifiable duality rule: "
            "`True` iff `{side_a, side_b} == {'BosonCondensate', 'VortexCondensate'}` (Bras V), and `False` for `'ClassicalPlasma'` (Bras 0) or self-duality.",
            """VALID_PHASES = {"BosonCondensate", "VortexCondensate", "ClassicalPlasma"}

def forces_mirror_transition(side_a: str, side_b: str) -> bool:
    if side_a not in VALID_PHASES or side_b not in VALID_PHASES:
        raise ValueError(f"Unknown phase label: {side_a}, {side_b}")
    return {side_a, side_b} == {"BosonCondensate", "VortexCondensate"}
""",
            """VALID_PHASES = {"BosonCondensate", "VortexCondensate", "ClassicalPlasma"}

def forces_mirror_transition(side_a: str, side_b: str) -> bool:
    if side_a not in VALID_PHASES or side_b not in VALID_PHASES:
        raise ValueError(f"Unknown phase label: {side_a}, {side_b}")
    return side_a != side_b
""",
            """assert forces_mirror_transition("BosonCondensate", "VortexCondensate") is True
assert forces_mirror_transition("VortexCondensate", "BosonCondensate") is True
assert forces_mirror_transition("BosonCondensate", "ClassicalPlasma") is False
assert forces_mirror_transition("BosonCondensate", "BosonCondensate") is False
""",
        ),
    ]

    tasks: list[dict[str, Any]] = []
    for prefix, bucket, domain, prompt, ref_code, wrong_code, verifier_code in raw_specs:
        cid = _canonical_id_for_bucket(prefix, bucket)
        assert deterministic_split_from_task_id(cid) == "train"
        tasks.append(
            {
                "task_id": cid,
                "domain": domain,
                "split": "train",
                "prompt": prompt,
                "reference_code": ref_code,
                "wrong_code": wrong_code,
                "test_harness": verifier_code,
            }
        )
    return tasks


def audit_wave10_disjointness_and_length(expansion_tasks: list[dict[str, Any]]) -> dict[str, Any]:
    q1_tasks = json.loads((TASKS_DIR / "amendment_q1_tasks.json").read_text(encoding="utf-8"))
    ood_tasks = json.loads((TASKS_DIR / "ood_w5_tasks.json").read_text(encoding="utf-8"))
    w3_tasks = build_wave3_expansion_train_tasks()
    w4_tasks = build_wave4_qc4_train_tasks()

    max_vs_hist = 0.0
    max_vs_q1_heldout = 0.0
    max_vs_ood = 0.0
    max_vs_prior_waves = 0.0
    max_internal = 0.0

    for idx, t in enumerate(expansion_tasks):
        for hist in HISTORICAL_HIVEMIND_HELD_OUT_TEST_TASKS:
            sim = max(
                normalized_difflib_similarity(t["reference_code"], hist["reference_code"]),
                normalized_difflib_similarity(t["prompt"], hist["prompt"]),
            )
            max_vs_hist = max(max_vs_hist, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"Wave 10 task {t['task_id']} leaked historical {hist['task_id']} ({sim:.4f})")

        for q1 in q1_tasks:
            sim = max(
                normalized_difflib_similarity(t["reference_code"], q1["reference_code"]),
                normalized_difflib_similarity(t["prompt"], q1["prompt"]),
            )
            if q1["split"] in ("validation", "test_ext"):
                max_vs_q1_heldout = max(max_vs_q1_heldout, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"Wave 10 task {t['task_id']} too close to Q1 {q1['task_id']} ({sim:.4f})")

        for ood in ood_tasks:
            sim = max(
                normalized_difflib_similarity(t["reference_code"], ood["reference_code"]),
                normalized_difflib_similarity(t["prompt"], ood["prompt"]),
            )
            max_vs_ood = max(max_vs_ood, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"Wave 10 task {t['task_id']} too close to OOD_W5 {ood['task_id']} ({sim:.4f})")

        for pw in w3_tasks + w4_tasks:
            sim = max(
                normalized_difflib_similarity(t["reference_code"], pw["reference_code"]),
                normalized_difflib_similarity(t["prompt"], pw["prompt"]),
            )
            max_vs_prior_waves = max(max_vs_prior_waves, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"Wave 10 task {t['task_id']} too close to {pw['task_id']} ({sim:.4f})")

        for jdx in range(idx + 1, len(expansion_tasks)):
            sim = max(
                normalized_difflib_similarity(t["reference_code"], expansion_tasks[jdx]["reference_code"]),
                normalized_difflib_similarity(t["prompt"], expansion_tasks[jdx]["prompt"]),
            )
            max_internal = max(max_internal, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"Duplicate Wave 10 tasks {t['task_id']} vs {expansion_tasks[jdx]['task_id']}")

    codes = [t["reference_code"] for t in expansion_tasks] + [t["wrong_code"] for t in expansion_tasks]
    labels = [1] * len(expansion_tasks) + [0] * len(expansion_tasks)
    len_audit = audit_code_length_confounding(codes, labels)
    if not len_audit["length_deconfounded"]:
        raise RuntimeError(f"Wave 10 shard failed length-deconfounding audit: {len_audit}")

    return {
        "max_similarity_vs_historical_test": round(max_vs_hist, 4),
        "max_similarity_vs_q1_val_and_test_ext": round(max_vs_q1_heldout, 4),
        "max_similarity_vs_ood_w5": round(max_vs_ood, 4),
        "max_similarity_vs_wave3_wave4": round(max_vs_prior_waves, 4),
        "max_similarity_internal": round(max_internal, 4),
        "length_deconfounding_audit": len_audit,
    }


def harvest_wave10_sdk_examples_shard(
    shard_name: str = "wave10_alice_bob_sdk_examples_2turn_cpu.jsonl",
    shards_dir: Path = SHARDS_DIR,
) -> dict[str, Any]:
    enforce_cpu_only_environment()
    tasks = build_wave10_sdk_examples_train_tasks()
    hygiene = audit_wave10_disjointness_and_length(tasks)

    shards_dir.mkdir(parents=True, exist_ok=True)
    shard_path = shards_dir / shard_name
    receipt_path = shards_dir / f"{shard_name}.sha256.json"

    records: list[dict[str, Any]] = []
    for idx, task in enumerate(tasks):
        t1_res = verify_q1_task_subprocess(task, task["wrong_code"])
        if t1_res["passed"]:
            raise RuntimeError(f"Wave 10 hard negative unexpectedly passed oracle on {task['task_id']}")

        repair_prompt = build_turn2_repair_prompt(task["prompt"], task["wrong_code"], t1_res)
        t2_res = verify_q1_task_subprocess(task, task["reference_code"])
        if not t2_res["passed"]:
            raise RuntimeError(f"Wave 10 reference repair failed oracle on {task['task_id']}: {t2_res}")

        sym_view = build_symmetry_view_a_prime(task["reference_code"], seed=idx + 101)
        sym_res = verify_q1_task_subprocess(task, sym_view)
        if not sym_res["passed"]:
            raise RuntimeError(f"Wave 10 symmetry View A' failed oracle on {task['task_id']}: {sym_res}")

        records.append(
            {
                "task_id": task["task_id"],
                "domain": task["domain"],
                "split": "train",
                "wave": "wave10_alice_bob_sdk_examples",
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
        "wave": "wave10_alice_bob_sdk_examples",
        "preserves_wave1_amendment_q1_untouched": True,
        "preserves_wave3_shard_untouched": True,
        "preserves_wave4_shard_untouched": True,
        "preserves_ood_w5_untouched": True,
        "cpu_only_enforced": True,
        "gpu_hours_used": 0.0,
        "tasks_evaluated": len(tasks),
        "turn1_rejections": len(tasks),
        "turn2_repairs": len(records),
        "sealed_records_count": len(records),
        "leakage_audit": hygiene,
    }
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return receipt


if __name__ == "__main__":
    rec = harvest_wave10_sdk_examples_shard()
    print(json.dumps(rec, indent=2))
