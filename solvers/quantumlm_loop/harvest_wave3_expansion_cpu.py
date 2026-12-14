#!/usr/bin/env python3
"""Additive Wave-3 CPU 2-Turn Oracle Harvester (`QC3` Wave 2 + Wave 3 domain expansion).

Preserves Wave-1 sealed `tasks/amendment_q1_tasks.json` and `tasks/amendment_q1_manifest.sha256.json`
byte-for-byte intact (Rule 5), while harvesting an additive SHA-256-sealed CPU repair shard
(`shards/wave3_qc1_qc2_expansion_2turn_cpu.jsonl`) covering Wave 2 & Wave 3 advances:
  1. Ordered complex Schur unitary propagation near a non-normal Lindblad Exceptional Point (`QC2-P3`),
  2. 6D symplectic GKP Siegel upper-half-space Gram matrix construction (`QC2-P4`),
  3. Qiskit 2.6 `SparsePauliOp` + one-sided CM energy-floor ZNE overshoot guard (`QC1-P4`),
  4. 2-qubit Aquila 87Rb |70S_{1/2}> Riesz-6 Rydberg blockade midpoint Strang step (`QC1-P2`),
  5. Cancellation-free single-plane metallic gate Coulomb image kernel & Voronoi radial integral (`QC1-P3`),
  6. Rydberg-dressing soft-core non-CM second-derivative witness `g''(1/2) = -128/81 < 0` (`QC1-P1`),
  7. Integration-by-parts outer continuum tail for 2D screened Coulomb shear modulus `C_44` (`QC1-P3`),
  8. Stim 1.16 6-qubit hexagonal color-code plaquette `X^6`/`Z^6` stabilizer circuit (`QC1-P5` / `NOTE_C`).

Every task ID is deterministically placed in `split == 'train'` (`sha256(task_id) % 4 in {2, 3}`)
and verified `< 0.85` `difflib`-disjoint from all historical HiveMind held-out tests and all 64
Amendment Q1 tasks (`0.0` GPU hours, `CUDA_VISIBLE_DEVICES=""`).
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
from leakage_hygiene import (
    HISTORICAL_HIVEMIND_HELD_OUT_TEST_TASKS,
    LeakageViolation,
    MAX_ALLOWED_SIMILARITY,
    deterministic_split_from_task_id,
    normalized_difflib_similarity,
)


def build_wave3_expansion_train_tasks() -> list[dict[str, Any]]:
    raw_specs = [
        (
            "w3_dislou_schur_ep_step",
            2,
            "qutip5",
            "Write `propagate_non_normal_schur(h_eff, psi0, dt)` using `scipy.linalg.schur(h_eff, output='complex')` "
            "and `scipy.linalg.expm` so `psi(dt) = Z @ expm(-1j * dt * T) @ Z.conj().T @ psi0` avoids eigenvector "
            "conditioning blowup near a chiral Lindblad Exceptional Point.",
            """import numpy as np
from scipy.linalg import expm, schur

def propagate_non_normal_schur(h_eff: np.ndarray, psi0: np.ndarray, dt: float) -> np.ndarray:
    t_mat, z_mat = schur(h_eff, output="complex")
    psi_schur = z_mat.conj().T @ np.asarray(psi0, dtype=np.complex128)
    u_tri = expm(-1j * float(dt) * t_mat)
    return z_mat @ (u_tri @ psi_schur)
""",
            """import numpy as np

def propagate_non_normal_schur(h_eff: np.ndarray, psi0: np.ndarray, dt: float) -> np.ndarray:
    vals, vecs = np.linalg.eig(h_eff)
    return vecs @ (np.exp(+1j * float(dt) * vals) * (vecs.conj().T @ psi0))
""",
            """import numpy as np
from scipy.linalg import expm
g = 4.0
h_ep = np.array([[-0.5j * g, g], [0.0, -0.5j * g]], dtype=np.complex128)
psi0 = np.array([0.6, 0.8], dtype=np.complex128)
out = propagate_non_normal_schur(h_ep, psi0, 0.75)
ref = expm(-1j * 0.75 * h_ep) @ psi0
assert np.allclose(out, ref, atol=1e-12), f"mismatch: {out} vs {ref}"
""",
        ),
        (
            "w3_siegel_symplectic_gram6",
            3,
            "qc_math_bosonic",
            "Write `siegel_symplectic_gram6(x_mat, y_inv_half)` building the 6x6 symplectic GKP basis "
            "`B = [[Y^(1/2), 0], [Y^(-1/2) @ X, Y^(-1/2)]]` (`Y^(1/2) = inv(y_inv_half)`) for symmetric 3x3 `x_mat` "
            "and SPD 3x3 `y_inv_half`, returning `(B, B.T @ B)`.",
            """import numpy as np

def siegel_symplectic_gram6(x_mat: np.ndarray, y_inv_half: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    x_sym = 0.5 * (np.asarray(x_mat, dtype=np.float64) + np.asarray(x_mat, dtype=np.float64).T)
    ym = np.asarray(y_inv_half, dtype=np.float64)
    yp = np.linalg.inv(ym)
    z3 = np.zeros((3, 3), dtype=np.float64)
    b_mat = np.block([[yp, z3], [ym @ x_sym, ym]])
    return b_mat, b_mat.T @ b_mat
""",
            """import numpy as np

def siegel_symplectic_gram6(x_mat: np.ndarray, y_inv_half: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    z3 = np.zeros((3, 3), dtype=np.float64)
    b_mat = np.block([[y_inv_half, x_mat], [z3, y_inv_half]])
    return b_mat, b_mat.T @ b_mat
""",
            """import numpy as np
x_m = np.array([[0.3, 0.1, 0.0], [0.1, -0.2, 0.05], [0.0, 0.05, 0.4]])
y_ih = np.diag([1.2, 0.9, 1.1])
b_mat, g_mat = siegel_symplectic_gram6(x_m, y_ih)
z3, i3 = np.zeros((3, 3)), np.eye(3)
omega6 = np.block([[z3, i3], [-i3, z3]])
assert np.allclose(b_mat.T @ omega6 @ b_mat, omega6, atol=1e-11)
assert np.isclose(np.linalg.det(g_mat), 1.0, atol=1e-11)
""",
        ),
        (
            "w3_qiskit2_floor_zne_guard",
            2,
            "qiskit2",
            "Write `audit_ising_state_against_floor(theta, j_zz, e_floor, zne_shift, std_err, k_sigma=3.0)` "
            "constructing a 2-qubit Qiskit 2.6 circuit (`ry(theta, 0); cx(0, 1)`), evaluating `<Z0 Z1>` with "
            "`SparsePauliOp('ZZ')` and `Statevector`, adding `zne_shift`, and returning `'VIOLATION_HARD'` iff "
            "`e_reported + k_sigma * std_err < e_floor` else `'OK'`.",
            """from qiskit import QuantumCircuit
from qiskit.quantum_info import SparsePauliOp, Statevector

def audit_ising_state_against_floor(
    theta: float,
    j_zz: float,
    e_floor: float,
    zne_shift: float,
    std_err: float,
    k_sigma: float = 3.0,
) -> tuple[float, str]:
    qc = QuantumCircuit(2)
    qc.ry(float(theta), 0)
    qc.cx(0, 1)
    sv = Statevector.from_instruction(qc)
    ham = SparsePauliOp.from_list([("ZZ", float(j_zz))])
    e_exact = float(sv.expectation_value(ham).real)
    e_rep = e_exact + float(zne_shift)
    status = "VIOLATION_HARD" if (e_rep + float(k_sigma) * float(std_err) < float(e_floor)) else "OK"
    return e_rep, status
""",
            """from qiskit import QuantumCircuit
from qiskit.quantum_info import SparsePauliOp, Statevector

def audit_ising_state_against_floor(
    theta: float,
    j_zz: float,
    e_floor: float,
    zne_shift: float,
    std_err: float,
    k_sigma: float = 3.0,
) -> tuple[float, str]:
    qc = QuantumCircuit(2)
    qc.ry(float(theta), 0)
    sv = Statevector.from_instruction(qc)
    ham = SparsePauliOp.from_list([("ZZ", float(j_zz))])
    e_rep = float(sv.expectation_value(ham).real) + float(zne_shift)
    status = "VIOLATION_HARD" if (e_rep - float(k_sigma) * float(std_err) > float(e_floor)) else "OK"
    return e_rep, status
""",
            """import math
e_ok, st_ok = audit_ising_state_against_floor(math.pi, 1.5, -1.5, 0.0, 0.02, 3.0)
assert st_ok == "OK" and abs(e_ok - 1.5) < 1e-9
e_bad, st_bad = audit_ising_state_against_floor(0.5, -1.0, -1.0, -0.35, 0.02, 3.0)
assert st_bad == "VIOLATION_HARD"
""",
        ),
        (
            "w3_rydberg_strang_2atom_step",
            3,
            "qc_math_bosonic",
            "Write `aquila_strang_step_2q(psi0, r_um, omega, delta, dt)` advancing a 2-atom 87Rb |70S_{1/2}> "
            "statevector by one midpoint Strang step with `C6 = 2 * pi * 862690.0` (`rad/us * um^6`), diagonal "
            "energies `[0, -delta, -delta, V - 2*delta]` (`V = C6 / r_um^6`), and transverse `(omega / 2) * (X0 + X1)`.",
            """import math
import numpy as np

def aquila_strang_step_2q(
    psi0: np.ndarray,
    r_um: float,
    omega: float,
    delta: float,
    dt: float,
) -> np.ndarray:
    c6 = 2.0 * math.pi * 862690.0
    v_int = c6 / (float(r_um) ** 6)
    diag = np.array([0.0, -float(delta), -float(delta), v_int - 2.0 * float(delta)], dtype=np.float64)
    half_phase = np.exp(-0.5j * float(dt) * diag)
    alpha = 0.5 * float(omega) * float(dt)
    rx = np.array(
        [[math.cos(alpha), -1j * math.sin(alpha)], [-1j * math.sin(alpha), math.cos(alpha)]],
        dtype=np.complex128,
    )
    ux2 = np.kron(rx, rx)
    psi = half_phase * np.asarray(psi0, dtype=np.complex128)
    psi = ux2 @ psi
    return half_phase * psi
""",
            """import math
import numpy as np

def aquila_strang_step_2q(
    psi0: np.ndarray,
    r_um: float,
    omega: float,
    delta: float,
    dt: float,
) -> np.ndarray:
    v_int = 862690.0 / (float(r_um) ** 3)
    diag = np.array([0.0, float(delta), float(delta), v_int], dtype=np.float64)
    return np.exp(-1j * float(dt) * diag) * np.asarray(psi0, dtype=np.complex128)
""",
            """import math
import numpy as np
from scipy.linalg import expm
psi0 = np.array([0.5, 0.5, 0.5, 0.5], dtype=np.complex128)
out = aquila_strang_step_2q(psi0, 4.5, 10.0, 40.0, 1e-4)
c6 = 2.0 * math.pi * 862690.0
h_diag = np.diag([0.0, -40.0, -40.0, c6 / (4.5 ** 6) - 80.0])
x1 = np.array([[0, 1], [1, 0]], dtype=np.complex128)
h_full = h_diag + 5.0 * (np.kron(x1, np.eye(2)) + np.kron(np.eye(2), x1))
ref = expm(-1j * 1e-4 * h_full) @ psi0
assert abs(np.linalg.norm(out) - 1.0) < 1e-13
assert np.allclose(out, ref, atol=1e-6)
""",
        ),
        (
            "w3_gated_coulomb_voronoi_tail",
            2,
            "qc_math_bosonic",
            "Write `gated_coulomb_kernel_and_radial_tail(r, d, r_cut)` returning `(v_r, i1_tail)` where "
            "`v_r = 4*d^2 / (r * sqrt(r^2 + 4*d^2) * (r + sqrt(r^2 + 4*d^2)))` (cancellation-free form of "
            "`1/r - 1/sqrt(r^2 + 4*d^2)`) and `i1_tail = int_{r_cut}^inf V(u; d) u du = 4*d^2 / (sqrt(r_cut^2 + 4*d^2) + r_cut)`.",
            """import math

def gated_coulomb_kernel_and_radial_tail(r: float, d: float, r_cut: float) -> tuple[float, float]:
    rf = float(r)
    df = float(d)
    rc = float(r_cut)
    four_d2 = 4.0 * df * df
    sr = math.sqrt(rf * rf + four_d2)
    src = math.sqrt(rc * rc + four_d2)
    v_r = four_d2 / (rf * sr * (rf + sr))
    i1_tail = four_d2 / (src + rc)
    return v_r, i1_tail
""",
            """import math

def gated_coulomb_kernel_and_radial_tail(r: float, d: float, r_cut: float) -> tuple[float, float]:
    v_r = 1.0 / r + 1.0 / math.sqrt(r * r + d * d)
    i1_tail = 2.0 * d * d / (r_cut * r_cut)
    return v_r, i1_tail
""",
            """import math
v_val, tail_val = gated_coulomb_kernel_and_radial_tail(1.5, 0.8, 50.0)
assert abs(v_val - (1.0 / 1.5 - 1.0 / math.sqrt(1.5 ** 2 + 4.0 * 0.64))) < 1e-14
assert abs(tail_val - (math.sqrt(2500.0 + 2.56) - 50.0)) < 1e-12
v_far, _ = gated_coulomb_kernel_and_radial_tail(1e5, 0.5, 50.0)
assert v_far > 0.0 and abs(v_far - 2.0 * 0.25 / (1e15)) / (0.5e-15) < 1e-6
""",
        ),
        (
            "w3_rydberg_dressing_non_cm_witness",
            3,
            "qc_math_bosonic",
            "Write `rydberg_dressing_second_deriv(u)` returning the exact second derivative `g''(u)` in `u = (r / r_c)^2` "
            "of the Rydberg-dressing soft-core potential `g(u) = 1 / (1 + u^3)`, namely `6 * u * (2 * u^3 - 1) / (1 + u^3)^3`, "
            "together with a boolean `is_cm_compatible_at_u` (`g''(u) >= 0`).",
            """def rydberg_dressing_second_deriv(u: float) -> tuple[float, bool]:
    uf = float(u)
    u3 = uf * uf * uf
    d2 = (6.0 * uf * (2.0 * u3 - 1.0)) / ((1.0 + u3) ** 3)
    return d2, (d2 >= 0.0)
""",
            """def rydberg_dressing_second_deriv(u: float) -> tuple[float, bool]:
    uf = float(u)
    d2 = 12.0 / ((1.0 + uf ** 3) ** 3)
    return d2, True
""",
            """d2_half, ok_half = rydberg_dressing_second_deriv(0.5)
assert abs(d2_half - (-128.0 / 81.0)) < 1e-13
assert ok_half is False
d2_far, ok_far = rydberg_dressing_second_deriv(2.0)
assert d2_far > 0.0 and ok_far is True
""",
        ),
        (
            "w3_gated_shear_ibp_tail",
            2,
            "qc_math_bosonic",
            "Write `screened_coulomb_c44_ibp_tail(r_cut, d)` returning the exact integration-by-parts continuum "
            "outer-shell tail `-(pi / 4) * u_c^2 * phi'(u_c)` (`u_c = r_cut^2`) for the 2D shear modulus `C_44`, "
            "where `phi(u) = u^(-1/2) - (u + 4*d^2)^(-1/2)` so `phi'(u) = -0.5 * (u^(-3/2) - (u + 4*d^2)^(-3/2))`.",
            """import math

def screened_coulomb_c44_ibp_tail(r_cut: float, d: float) -> float:
    uc = float(r_cut) ** 2
    c_shift = 4.0 * (float(d) ** 2)
    phi1 = -0.5 * (uc ** (-1.5) - (uc + c_shift) ** (-1.5))
    return -0.25 * math.pi * (uc * uc) * phi1
""",
            """import math

def screened_coulomb_c44_ibp_tail(r_cut: float, d: float) -> float:
    uc = float(r_cut) ** 2
    return -0.25 * math.pi * (uc ** (-0.5))
""",
            """import math
t_val = screened_coulomb_c44_ibp_tail(60.0, 5.0)
assert 0.94 < t_val < 0.96, f"unexpected IBP tail at rc=60, d=5: {t_val}"
t_large = screened_coulomb_c44_ibp_tail(600.0, 5.0)
assert 0.0 < t_large < 0.11
""",
        ),
        (
            "w3_stim_hex_color_plaquette",
            3,
            "stim_qec",
            "Write `build_hex_color_plaquette_circuit(p_depol)` returning a 2-round Stim 1.16 circuit on 6 data qubits "
            "`0..5` (and 2 ancillas `6, 7`) measuring both the weight-6 `X^{\\otimes 6}` and `Z^{\\otimes 6}` stabilizers "
            "of a hexagonal color-code plaquette with `DEPOLARIZE1(p_depol)` between rounds and 2 time-like `DETECTOR`s.",
            """import stim

def build_hex_color_plaquette_circuit(p_depol: float) -> stim.Circuit:
    c = stim.Circuit()
    c.append("R", [0, 1, 2, 3, 4, 5, 6, 7])
    for rnd in range(2):
        if rnd == 1 and float(p_depol) > 0.0:
            c.append("DEPOLARIZE1", [0, 1, 2, 3, 4, 5], float(p_depol))
        c.append("R", [6, 7])
        c.append("H", [6])
        for q in range(6):
            c.append("CX", [6, q])
        c.append("H", [6])
        for q in range(6):
            c.append("CX", [q, 7])
        c.append("M", [6, 7])
    c.append("DETECTOR", [stim.target_rec(-2), stim.target_rec(-4)])
    c.append("DETECTOR", [stim.target_rec(-1), stim.target_rec(-3)])
    return c
""",
            """import stim

def build_hex_color_plaquette_circuit(p_depol: float) -> stim.Circuit:
    c = stim.Circuit()
    c.append("R", [0, 1, 2, 3, 4, 5, 6, 7])
    for q in range(6):
        c.append("CX", [q, 6])
    c.append("M", [6, 7])
    return c
""",
            """import numpy as np
c0 = build_hex_color_plaquette_circuit(0.0)
assert c0.num_detectors == 2
samp0 = c0.compile_detector_sampler().sample(shots=128)
assert int(np.sum(samp0)) == 0
c_noisy = build_hex_color_plaquette_circuit(0.02)
dem = c_noisy.detector_error_model(decompose_errors=False)
assert len(dem) >= 2
""",
        ),
    ]

    tasks: list[dict[str, Any]] = []
    for slug, bucket, domain, prompt, ref_code, wrong_code, harness in raw_specs:
        tid = _canonical_id_for_bucket(slug, bucket)
        split = deterministic_split_from_task_id(tid)
        if split != "train":
            raise RuntimeError(f"Wave 3 expansion task {tid} must land in train split, got {split}")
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


def audit_wave3_expansion_disjointness(expansion_tasks: list[dict[str, Any]]) -> dict[str, float]:
    """Fail-closed `< 0.85` leakage check against ALL 64 Amendment Q1 tasks and historical held-out tests."""
    q1_tasks = json.loads((TASKS_DIR / "amendment_q1_tasks.json").read_text(encoding="utf-8"))
    max_vs_hist = 0.0
    max_vs_q1_heldout = 0.0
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
                    f"Wave 3 task {t['task_id']} leaked historical test {hist['task_id']} (sim={sim:.4f})"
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
                    f"Wave 3 task {t['task_id']} too close to Amendment Q1 {q1['task_id']} "
                    f"[{q1['split']}] (sim={sim:.4f})"
                )
        for jdx in range(idx + 1, len(expansion_tasks)):
            sim = max(
                normalized_difflib_similarity(t["reference_code"], expansion_tasks[jdx]["reference_code"]),
                normalized_difflib_similarity(t["prompt"], expansion_tasks[jdx]["prompt"]),
            )
            max_internal = max(max_internal, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(
                    f"Duplicate Wave 3 tasks {t['task_id']} vs {expansion_tasks[jdx]['task_id']} (sim={sim:.4f})"
                )

    return {
        "max_similarity_vs_historical_test": round(max_vs_hist, 4),
        "max_similarity_vs_q1_val_and_test_ext": round(max_vs_q1_heldout, 4),
        "max_similarity_internal": round(max_internal, 4),
    }


def harvest_wave3_expansion_shard(
    shard_name: str = "wave3_qc1_qc2_expansion_2turn_cpu.jsonl",
    shards_dir: Path = SHARDS_DIR,
) -> dict[str, Any]:
    """Harvests, oracle-verifies, and SHA-256-seals the additive Wave 3 CPU 2-turn repair shard."""
    enforce_cpu_only_environment()
    tasks = build_wave3_expansion_train_tasks()
    leakage_metrics = audit_wave3_expansion_disjointness(tasks)

    shards_dir.mkdir(parents=True, exist_ok=True)
    shard_path = shards_dir / shard_name
    receipt_path = shards_dir / f"{shard_name}.sha256.json"

    records: list[dict[str, Any]] = []
    for idx, task in enumerate(tasks):
        t1_res = verify_q1_task_subprocess(task, task["wrong_code"])
        if t1_res["passed"]:
            raise RuntimeError(f"Wave 3 hard negative unexpectedly passed oracle on {task['task_id']}")

        repair_prompt = build_turn2_repair_prompt(task["prompt"], task["wrong_code"], t1_res)
        t2_res = verify_q1_task_subprocess(task, task["reference_code"])
        if not t2_res["passed"]:
            raise RuntimeError(f"Wave 3 reference repair failed oracle on {task['task_id']}: {t2_res}")

        sym_view = build_symmetry_view_a_prime(task["reference_code"], seed=idx + 1)
        sym_res = verify_q1_task_subprocess(task, sym_view)
        if not sym_res["passed"]:
            raise RuntimeError(f"Wave 3 symmetry View A' failed oracle on {task['task_id']}: {sym_res}")

        records.append(
            {
                "task_id": task["task_id"],
                "domain": task["domain"],
                "split": "train",
                "wave": "wave3_qc1_qc2_expansion",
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
        "wave": "wave3_qc1_qc2_expansion",
        "preserves_wave1_amendment_q1_untouched": True,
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
    rec = harvest_wave3_expansion_shard()
    print(json.dumps(rec, indent=2))
