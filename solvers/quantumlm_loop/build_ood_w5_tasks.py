#!/usr/bin/env python3
"""QC3-W5 (`Q3-08`) — 16-Task Disjoint Out-of-Distribution (`OOD`) Quantum Benchmark
with Strictly Length-Matched Oracle-Rejected Hard Negatives (`CUDA_VISIBLE_DEVICES=""`).

Domains (`4` tasks each = `16` tasks total; `8` in `validation` bucket 0 + `8` in `test_ext` bucket 1,
`0` in `train` so `OOD_W5` is 100% unseen during training!):
  1. `felis_cat`: Alice & Bob `Felis` physical-cat noise scaling, X-basis repetition syndrome,
     dyadic LLR shift weighting, and Dual-Scale cat minimax optimal photon number.
  2. `gudhi_topology`: `GUDHI 3.13` Vietoris-Rips `H_0` merge scale, `H_1` cycle persistence
     (`persistence_dim_max=True`), Frank `5-7` disclination charge neutrality, and Aubry-Andre IPR.
  3. `stim_biased_qec`: `Stim 1.16` `[[4,2,2]]` CSS `MPP`/`DETECTOR`, multi-round measurement-error
     space-time detector, `Z_ERROR` observable flip, and Steane `[[7,1,3]]` `PauliString.commutes`.
  4. `arb_bridge`: `256`-bit `Arb` certified zero-false-rejection pruning, `acb` Kraus CPTP check,
     exact `Fraction` Dirichlet inverse multiplicativity defect, and `s*E_8` Lipschitz cell bound.

Every task's `wrong_code` is length-matched to `reference_code` so trivial `len(code)` and `token_count`
achieve `AUROC ~ 0.50` (`NC-AUROC-01`), and every task satisfies `difflib < 0.85` against all historical
HiveMind tests, all 64 Amendment Q1 tasks, and all Wave 3 / Wave 4 tasks (`NC-QC3-05`).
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
from harvest_2turn_cpu import enforce_cpu_only_environment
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


OOD_W5_CATALOG_PATH = TASKS_DIR / "ood_w5_tasks.json"
OOD_W5_MANIFEST_PATH = TASKS_DIR / "ood_w5_manifest.sha256.json"


def _raw_ood_w5_specs() -> list[tuple[str, int, str, str, str, str, str]]:
    """Return 16 tuples `(stem, bucket_0_or_1, domain, title, prompt, reference_code, wrong_code)`."""
    return [
        # ---------------- 1. FELIS_CAT (4 tasks: 2 val, 2 test_ext) ----------------
        (
            "ood5_felis_cat_bias_ratio",
            0,
            "felis_cat",
            "Analytical two-photon cat qubit Z/X error bias ratio p_Z / p_X",
            "Write `cat_bias_ratio(nbar, kappa_ratio, c_supp=2.0)` returning `(p_x, p_z, bias)` where "
            "`p_x = kappa_ratio * math.exp(-c_supp * nbar)`, `p_z = kappa_ratio * nbar`, and `bias = p_z / p_x`.",
            """def cat_bias_ratio(nbar: float, kappa_ratio: float, c_supp: float = 2.0) -> tuple[float, float, float]:
    import math
    p_x = float(kappa_ratio) * math.exp(-float(c_supp) * float(nbar))
    p_z = float(kappa_ratio) * float(nbar)
    bias = p_z / p_x
    return (p_x, p_z, bias)
""",
            """def cat_bias_ratio(nbar: float, kappa_ratio: float, c_supp: float = 2.0) -> tuple[float, float, float]:
    import math
    p_x = float(kappa_ratio) * math.exp(+float(c_supp) * float(nbar))
    p_z = float(kappa_ratio) / float(nbar)
    bias = p_x / p_z
    return (p_x, p_z, bias)
""",
            """px4, pz4, b4 = cat_bias_ratio(4.0, 1e-3, 2.0)
px8, pz8, b8 = cat_bias_ratio(8.0, 1e-3, 2.0)
assert px8 < px4 and pz8 > pz4
assert abs(b8 / b4 - 2.0 * 2980.9579870417283) < 1e-5
""",
        ),
        (
            "ood5_felis_xbasis_rep3_circuit",
            1,
            "felis_cat",
            "Bias-preserving 3-cat X-basis phase-flip syndrome circuit for Felis PhysicalCatProcessor",
            "Write `build_cat_rep3_x_syndrome(err_qubit=None)` returning a 5-qubit Qiskit `QuantumCircuit(5, 2)` "
            "using ONLY native Felis physical-cat primitives (`initialize('+')`, optional test `z`, `cx`): "
            "prepare all 5 cat qubits in `'+'`, if `err_qubit is not None` apply `qc.z(err_qubit)`, then apply "
            "CNOTs with ancillas `3, 4` as controls into data `(0,1)` and `(1,2)` so X-basis ancillas detect `Z` errors via phase kickback.",
            """def build_cat_rep3_x_syndrome(err_qubit: int | None = None):
    from qiskit import QuantumCircuit
    qc = QuantumCircuit(5, 2)
    for q in range(5):
        qc.initialize("+", q)
    if err_qubit is not None:
        qc.z(int(err_qubit))
    qc.cx(3, 0)
    qc.cx(3, 1)
    qc.cx(4, 1)
    qc.cx(4, 2)
    return qc
""",
            """def build_cat_rep3_x_syndrome(err_qubit: int | None = None):
    from qiskit import QuantumCircuit
    qc = QuantumCircuit(5, 2)
    for q in range(5):
        qc.initialize("+", q)
    if err_qubit is not None:
        qc.z(int(err_qubit))
    qc.cx(0, 3)
    qc.cx(1, 3)
    qc.cx(1, 4)
    qc.cx(2, 4)
    return qc
""",
            """from qiskit.quantum_info import Statevector, Pauli
qc0 = build_cat_rep3_x_syndrome(None)
assert "h" not in [inst.operation.name for inst in qc0.data]
sv0 = Statevector(qc0)
assert abs(sv0.expectation_value(Pauli("IXIII")) - 1.0) < 1e-9
assert abs(sv0.expectation_value(Pauli("XIIII")) - 1.0) < 1e-9
sv1 = Statevector(build_cat_rep3_x_syndrome(1))
assert abs(sv1.expectation_value(Pauli("IXIII")) + 1.0) < 1e-9
assert abs(sv1.expectation_value(Pauli("XIIII")) + 1.0) < 1e-9
""",
        ),
        (
            "ood5_felis_dyadic_llr_shift",
            0,
            "felis_cat",
            "Zero-multiplier dyadic shift soft-LLR quantizer for heterogeneous cat channels",
            "Write `dyadic_cat_llr_weight(iq_int, p_z)` mapping channel phase-error probability `p_z in (0, 0.5)` "
            "to a multiplier-free shift weight: shift `<< 2` if `p_z < 0.03`, `<< 1` if `p_z < 0.12`, else `<< 0`, "
            "returning `iq_int << shift` using bitwise shifts only (no `*` operator).",
            """def dyadic_cat_llr_weight(iq_int: int, p_z: float) -> int:
    if p_z <= 0.0 or p_z >= 0.5:
        raise ValueError("p_z out of range (0, 0.5)")
    if p_z < 0.03:
        shift = 2
    elif p_z < 0.12:
        shift = 1
    else:
        shift = 0
    return int(iq_int) << shift
""",
            """def dyadic_cat_llr_weight(iq_int: int, p_z: float) -> int:
    if p_z <= 0.0 or p_z >= 0.5:
        raise ValueError("p_z out of range (0, 0.5)")
    if p_z < 0.03:
        shift = 0
    elif p_z < 0.12:
        shift = 1
    else:
        shift = 2
    return int(iq_int) >> shift
""",
            """assert dyadic_cat_llr_weight(5, 0.01) == 20
assert dyadic_cat_llr_weight(-3, 0.08) == -6
assert dyadic_cat_llr_weight(7, 0.25) == 7
""",
        ),
        (
            "ood5_felis_minimax_nbar_opt",
            1,
            "felis_cat",
            "Closed-form Dual-Scale cat-qubit total error minimizer nbar*",
            "Write `optimal_cat_nbar(c_supp, kappa_ratio, p_sat=0.0)` minimizing total single-step error "
            "`E(n) = exp(-c_supp * n) + p_sat + kappa_ratio * n` for `n > 0` (`c_supp > kappa_ratio > 0`), "
            "returning `(n_star, min_error)`.",
            """def optimal_cat_nbar(c_supp: float, kappa_ratio: float, p_sat: float = 0.0) -> tuple[float, float]:
    import math
    n_star = math.log(float(c_supp) / float(kappa_ratio)) / float(c_supp)
    err_min = math.exp(-float(c_supp) * n_star) + float(p_sat) + float(kappa_ratio) * n_star
    return (n_star, err_min)
""",
            """def optimal_cat_nbar(c_supp: float, kappa_ratio: float, p_sat: float = 0.0) -> tuple[float, float]:
    import math
    n_star = math.log(float(kappa_ratio) / float(c_supp)) * float(c_supp)
    err_min = math.exp(-float(c_supp) * n_star) - float(p_sat) + float(kappa_ratio) * n_star
    return (abs(n_star), err_min)
""",
            """ns, em = optimal_cat_nbar(2.0, 1e-5, 1e-12)
import math
for delta in (-0.2, -0.05, 0.05, 0.2):
    n_try = ns + delta
    e_try = math.exp(-2.0 * n_try) + 1e-12 + 1e-5 * n_try
    assert em < e_try
""",
        ),
        # ---------------- 2. GUDHI_TOPOLOGY (4 tasks: 2 val, 2 test_ext) ----------------
        (
            "ood5_gudhi_h0_merge_scale",
            0,
            "gudhi_topology",
            "GUDHI Vietoris-Rips H0 maximum finite merge filtration value",
            "Write `max_finite_h0_death(dist_matrix)` using `gudhi.RipsComplex(distance_matrix=dist_matrix, max_edge_length=10.0)` "
            "to return the largest FINITE death value among `H_0` persistence intervals (`0.0` if <= 1 point).",
            """def max_finite_h0_death(dist_matrix: list[list[float]]) -> float:
    import math
    import gudhi
    if len(dist_matrix) <= 1:
        return 0.0
    rips = gudhi.RipsComplex(distance_matrix=dist_matrix, max_edge_length=10.0)
    st = rips.create_simplex_tree(max_dimension=1)
    st.persistence(persistence_dim_max=True)
    finite_deaths = [float(d) for b, d in st.persistence_intervals_in_dimension(0) if math.isfinite(d)]
    return max(finite_deaths) if finite_deaths else 0.0
""",
            """def max_finite_h0_death(dist_matrix: list[list[float]]) -> float:
    import math
    import gudhi
    if len(dist_matrix) <= 1:
        return 0.0
    rips = gudhi.RipsComplex(distance_matrix=dist_matrix, max_edge_length=10.0)
    st = rips.create_simplex_tree(max_dimension=1)
    st.persistence(persistence_dim_max=True)
    finite_deaths = [float(b) for b, d in st.persistence_intervals_in_dimension(1) if math.isfinite(d)]
    return min(finite_deaths) if finite_deaths else 0.0
""",
            """dm = [[0.0, 0.4, 2.5], [0.4, 0.0, 2.1], [2.5, 2.1, 0.0]]
assert abs(max_finite_h0_death(dm) - 2.1) < 1e-9
""",
        ),
        (
            "ood5_gudhi_square_ring_h1",
            1,
            "gudhi_topology",
            "GUDHI Vietoris-Rips H1 birth and death interval of a 4-site quantum ring",
            "Write `ring4_h1_interval(side_d, diag_d)` building the 4x4 distance matrix of a 4-site cycle "
            "(adjacent distance `side_d`, diagonal chord distance `diag_d > side_d`), computing Vietoris-Rips "
            "up to `max_dimension=2` with `persistence_dim_max=True`, and returning `(birth, death)` of the `H_1` loop.",
            """def ring4_h1_interval(side_d: float, diag_d: float) -> tuple[float, float]:
    import gudhi
    dm = [
        [0.0, side_d, diag_d, side_d],
        [side_d, 0.0, side_d, diag_d],
        [diag_d, side_d, 0.0, side_d],
        [side_d, diag_d, side_d, 0.0],
    ]
    st = gudhi.RipsComplex(distance_matrix=dm, max_edge_length=diag_d + 1.0).create_simplex_tree(max_dimension=2)
    st.persistence(persistence_dim_max=True)
    bars = st.persistence_intervals_in_dimension(1)
    assert len(bars) == 1
    return (float(bars[0][0]), float(bars[0][1]))
""",
            """def ring4_h1_interval(side_d: float, diag_d: float) -> tuple[float, float]:
    import gudhi
    dm = [
        [0.0, diag_d, side_d, diag_d],
        [diag_d, 0.0, diag_d, side_d],
        [side_d, diag_d, 0.0, diag_d],
        [diag_d, side_d, diag_d, 0.0],
    ]
    st = gudhi.RipsComplex(distance_matrix=dm, max_edge_length=diag_d + 1.0).create_simplex_tree(max_dimension=1)
    st.persistence(persistence_dim_max=False)
    bars = st.persistence_intervals_in_dimension(0)
    return (float(bars[0][0]), float(bars[0][1]))
""",
            """b, d = ring4_h1_interval(1.0, 1.41421356)
assert abs(b - 1.0) < 1e-7 and abs(d - 1.41421356) < 1e-7
""",
        ),
        (
            "ood5_frank_disclination_charge",
            0,
            "gudhi_topology",
            "Topological Frank disclination charge audit on A2 5-7 defect dipole",
            "Write `audit_frank_dipole(coordinations)` given interior site coordination numbers `z_v` on a "
            "perturbed `A_2` patch (`q_v = 6 - z_v`), returning `(total_charge, n_pentagons, n_heptagons, is_neutral_57_dipole)` "
            "where `is_neutral_57_dipole` holds iff `total_charge == 0` and `n_pentagons == 1` and `n_heptagons == 1`.",
            """def audit_frank_dipole(coordinations: list[int]) -> tuple[int, int, int, bool]:
    charges = [6 - int(z) for z in coordinations]
    total_q = sum(charges)
    n_pent = sum(1 for z in coordinations if int(z) == 5)
    n_hept = sum(1 for z in coordinations if int(z) == 7)
    ok = (total_q == 0) and (n_pent == 1) and (n_hept == 1)
    return (total_q, n_pent, n_hept, ok)
""",
            """def audit_frank_dipole(coordinations: list[int]) -> tuple[int, int, int, bool]:
    charges = [4 - int(z) for z in coordinations]
    total_q = sum(charges)
    n_pent = sum(1 for z in coordinations if int(z) == 7)
    n_hept = sum(1 for z in coordinations if int(z) == 5)
    ok = (total_q == 0) or (n_pent == 1)
    return (total_q, n_pent, n_hept, ok)
""",
            """assert audit_frank_dipole([6, 6, 5, 7, 6]) == (0, 1, 1, True)
assert audit_frank_dipole([6, 5, 6, 6])[3] is False
assert audit_frank_dipole([6, 6, 6, 6])[3] is False
""",
        ),
        (
            "ood5_aubry_andre_ipr_selfdual",
            1,
            "gudhi_topology",
            "Single-particle Aubry-Andre self-dual lambda = 2J ground-state IPR transition",
            "Write `aubry_andre_ground_ipr(n_sites, j_hop, lam)` building the 1D tight-binding Hamiltonian "
            "`H_{k,k+1} = H_{k+1,k} = -j_hop` and `H_{k,k} = lam * cos(2*pi*beta*k)` (`beta = (sqrt(5)-1)/2`), "
            "returning the ground-state Inverse Participation Ratio `sum_k |psi_k|^4`.",
            """def aubry_andre_ground_ipr(n_sites: int, j_hop: float, lam: float) -> float:
    import math
    import numpy as np
    beta = 0.5 * (math.sqrt(5.0) - 1.0)
    h = np.zeros((n_sites, n_sites), dtype=float)
    for k in range(n_sites):
        h[k, k] = float(lam) * math.cos(2.0 * math.pi * beta * k)
        if k + 1 < n_sites:
            h[k, k + 1] = -float(j_hop)
            h[k + 1, k] = -float(j_hop)
    _, vecs = np.linalg.eigh(h)
    gs = vecs[:, 0]
    return float(np.sum(np.abs(gs) ** 4))
""",
            """def aubry_andre_ground_ipr(n_sites: int, j_hop: float, lam: float) -> float:
    import math
    import numpy as np
    beta = 0.5 * (math.sqrt(4.0) - 1.0)
    h = np.zeros((n_sites, n_sites), dtype=float)
    for k in range(n_sites):
        h[k, k] = float(j_hop) * math.cos(2.0 * math.pi * beta * k)
        if k + 1 < n_sites:
            h[k, k + 1] = -float(lam)
            h[k + 1, k] = -float(lam)
    _, vecs = np.linalg.eigh(h)
    gs = vecs[:, 0]
    return float(np.sum(np.abs(gs) ** 2))
""",
            """ipr_ext = aubry_andre_ground_ipr(55, 1.0, 0.5)
ipr_loc = aubry_andre_ground_ipr(55, 1.0, 4.5)
assert ipr_ext < 0.12 and ipr_loc > 0.45
""",
        ),
        # ---------------- 3. STIM_BIASED_QEC (4 tasks: 2 val, 2 test_ext) ----------------
        (
            "ood5_stim_422_css_detector",
            0,
            "stim_biased_qec",
            "Stim 1.16 [[4,2,2]] CSS error-detecting code MPP and DETECTOR circuit",
            "Write `stim_422_detect_z(p_z)` building a `stim.Circuit` that prepares the 4-qubit GHZ/[[4,2,2]] "
            "stabilizer state (`H 0`, `CX 0 1 0 2 0 3`, stabilized by `XXXX` and `ZZZZ`), injects `Z_ERROR(p_z) 0 1 2 3`, "
            "measures `MPP X0*X1*X2*X3` and `MPP Z0*Z1*Z2*Z3`, and declares `DETECTOR rec[-2]` and `DETECTOR rec[-1]`.",
            """def stim_422_detect_z(p_z: float):
    import stim
    c = stim.Circuit()
    c.append("H", [0])
    c.append("CX", [0, 1, 0, 2, 0, 3])
    if p_z > 0.0:
        c.append("Z_ERROR", [0, 1, 2, 3], float(p_z))
    c.append_from_stim_program_text("MPP X0*X1*X2*X3\\nMPP Z0*Z1*Z2*Z3\\nDETECTOR rec[-2]\\nDETECTOR rec[-1]\\n")
    return c
""",
            """def stim_422_detect_z(p_z: float):
    import stim
    c = stim.Circuit()
    c.append("H", [0, 1, 2, 3])
    c.append("CX", [0, 1, 2, 3])
    if p_z > 0.0:
        c.append("X_ERROR", [0, 1, 2, 3], float(p_z))
    c.append_from_stim_program_text("MPP X0*X1*X2*X3\\nMPP Z0*Z1*Z2*Z3\\nDETECTOR rec[-2]\\nDETECTOR rec[-1]\\n")
    return c
""",
            """import numpy as np
c0 = stim_422_detect_z(0.0)
s0 = c0.compile_detector_sampler().sample(64)
assert int(np.sum(s0)) == 0
c1 = stim_422_detect_z(0.15)
s1 = c1.compile_detector_sampler().sample(512)
assert int(np.sum(s1[:, 0])) > 40 and int(np.sum(s1[:, 1])) == 0
""",
        ),
        (
            "ood5_stim_spacetime_rep_cat",
            1,
            "stim_biased_qec",
            "Two-round Stim repetition-cat circuit with space-time difference DETECTOR",
            "Write `stim_rep3_two_round(p_z)` building a 2-round X-basis 3-data-qubit (`0,1,2`) + 2-ancilla (`3,4`) "
            "`stim.Circuit`: initialize data with `RX 0 1 2`, in each round run `RX 3 4`, `CX 3 0 3 1 4 1 4 2`, "
            "`Z_ERROR(p_z) 0 1 2`, `MX 3 4`, with round-1 detectors `rec[-2], rec[-1]` and round-2 difference "
            "detectors `DETECTOR rec[-2] rec[-4]` and `DETECTOR rec[-1] rec[-3]`.",
            """def stim_rep3_two_round(p_z: float):
    import stim
    c = stim.Circuit()
    c.append("RX", [0, 1, 2])
    for rnd in range(2):
        c.append("RX", [3, 4])
        c.append("CX", [3, 0, 3, 1, 4, 1, 4, 2])
        if p_z > 0.0:
            c.append("Z_ERROR", [0, 1, 2], float(p_z))
        c.append("MX", [3, 4])
        if rnd == 0:
            c.append_from_stim_program_text("DETECTOR rec[-2]\\nDETECTOR rec[-1]\\n")
        else:
            c.append_from_stim_program_text("DETECTOR rec[-2] rec[-4]\\nDETECTOR rec[-1] rec[-3]\\n")
    return c
""",
            """def stim_rep3_two_round(p_z: float):
    import stim
    c = stim.Circuit()
    c.append("RZ", [0, 1, 2])
    for rnd in range(2):
        c.append("RZ", [3, 4])
        c.append("CX", [0, 3, 1, 3, 1, 4, 2, 4])
        if p_z > 0.0:
            c.append("Z_ERROR", [0, 1, 2], float(p_z))
        c.append("MZ", [3, 4])
        if rnd == 0:
            c.append_from_stim_program_text("DETECTOR rec[-2]\\nDETECTOR rec[-1]\\n")
        else:
            c.append_from_stim_program_text("DETECTOR rec[-2] rec[-4]\\nDETECTOR rec[-1] rec[-3]\\n")
    return c
""",
            """import numpy as np
s0 = stim_rep3_two_round(0.0).compile_detector_sampler().sample(64)
assert int(np.sum(s0)) == 0
dem = stim_rep3_two_round(0.05).detector_error_model()
assert dem.num_detectors == 4 and dem.num_errors >= 3
""",
        ),
        (
            "ood5_stim_steane_commutation",
            0,
            "stim_biased_qec",
            "Stim PauliString CSS commutation verifier on Steane [[7,1,3]] generators",
            "Write `verify_css_pauli_commutation(h_rows)` taking binary parity rows (list of 0/1 lists of length `n`), "
            "building `stim.PauliString` X-generators and Z-generators, and returning `True` iff all X-generators "
            "commute with all Z-generators (`gx.commutes(gz)`).",
            """def verify_css_pauli_commutation(h_rows: list[list[int]]) -> bool:
    import stim
    x_gens = [stim.PauliString("".join("X" if b else "_" for b in row)) for row in h_rows]
    z_gens = [stim.PauliString("".join("Z" if b else "_" for b in row)) for row in h_rows]
    for gx in x_gens:
        for gz in z_gens:
            if not gx.commutes(gz):
                return False
    return True
""",
            """def verify_css_pauli_commutation(h_rows: list[list[int]]) -> bool:
    import stim
    x_gens = [stim.PauliString("".join("X" if b else "Z" for b in row)) for row in h_rows]
    z_gens = [stim.PauliString("".join("Z" if b else "X" for b in row)) for row in h_rows]
    for gx in x_gens:
        for gz in z_gens:
            if gx.commutes(gz):
                return False
    return True
""",
            """steane = [[1,0,0,1,1,0,1],[0,1,0,1,0,1,1],[0,0,1,0,1,1,1]]
bad = [[1,1,0],[0,1,1]]
assert verify_css_pauli_commutation(steane) is True
assert verify_css_pauli_commutation(bad) is False
""",
        ),
        (
            "ood5_stim_biased_logical_obs",
            1,
            "stim_biased_qec",
            "Stim logical X observable flip probability under physical Z_ERROR on 3-cat code",
            "Write `rep3_majority_logical_error(p_z, shots=4000, seed=7)` building a noiseless `RX 0 1 2`, "
            "`Z_ERROR(p_z) 0 1 2`, `MX 0 1 2` `stim.Circuit`, decoding by 3-bit majority vote on the sampled "
            "`MX` bits, and returning empirical logical failure rate.",
            """def rep3_majority_logical_error(p_z: float, shots: int = 4000, seed: int = 7) -> float:
    import numpy as np
    import stim
    c = stim.Circuit()
    c.append("RX", [0, 1, 2])
    if p_z > 0.0:
        c.append("Z_ERROR", [0, 1, 2], float(p_z))
    c.append("MX", [0, 1, 2])
    samples = c.compile_sampler(seed=seed).sample(shots)
    failures = np.sum(samples, axis=1) >= 2
    return float(np.mean(failures))
""",
            """def rep3_majority_logical_error(p_z: float, shots: int = 4000, seed: int = 7) -> float:
    import numpy as np
    import stim
    c = stim.Circuit()
    c.append("RX", [0, 1, 2])
    if p_z > 0.0:
        c.append("X_ERROR", [0, 1, 2], float(p_z))
    c.append("MX", [0, 1, 2])
    samples = c.compile_sampler(seed=seed).sample(shots)
    failures = np.sum(samples, axis=1) >= 1
    return float(np.mean(failures))
""",
            """p = 0.10
theory = 3 * (p ** 2) * (1 - p) + (p ** 3)
emp = rep3_majority_logical_error(p, shots=8000, seed=11)
assert abs(emp - theory) < 0.012
""",
        ),
        # ---------------- 4. ARB_BRIDGE (4 tasks: 2 val, 2 test_ext) ----------------
        (
            "ood5_arb_certified_floor_prune",
            0,
            "arb_bridge",
            "256-bit Arb zero-false-rejection energy-floor branch pruner (QC-BRIDGE-1)",
            "Write `arb_prune_below_floor(h_hats, e_floor, eps)` using `flint.arb` (`ctx.prec = 256`) to return "
            "a list of booleans where `True` means the branch is certifiably non-physical (`arb(h_hat, eps) < arb(e_floor)`).",
            """def arb_prune_below_floor(h_hats: list[float], e_floor: float, eps: float) -> list[bool]:
    from flint import arb, ctx
    ctx.prec = 256
    floor_b = arb(str(e_floor))
    rad_s = str(eps)
    out: list[bool] = []
    for val in h_hats:
        ball = arb(str(val), rad_s)
        out.append(bool(ball < floor_b))
    return out
""",
            """def arb_prune_below_floor(h_hats: list[float], e_floor: float, eps: float) -> list[bool]:
    from flint import arb, ctx
    ctx.prec = 256
    floor_b = arb(str(e_floor))
    rad_s = str(eps / 10.0)
    out: list[bool] = []
    for val in h_hats:
        ball = arb(str(val), rad_s)
        out.append(bool(ball > floor_b))
    return out
""",
            """res = arb_prune_below_floor([-2.35, -2.08, -2.00, -1.50], -2.0, 0.15)
assert res == [True, False, False, False]
""",
        ),
        (
            "ood5_arb_kraus_cptp_audit",
            1,
            "arb_bridge",
            "256-bit acb_mat ball-arithmetic CPTP completeness audit for amplitude damping",
            "Write `arb_verify_amp_damping_cptp(gamma_str)` constructing `K_0 = [[1, 0], [0, sqrt(1-g)]]` and "
            "`K_1 = [[0, sqrt(g)], [0, 0]]` in 256-bit `flint.acb_mat` and returning `True` iff every entry of "
            "`K_0^H K_0 + K_1^H K_1 - I_2` contains `0`.",
            """def arb_verify_amp_damping_cptp(gamma_str: str) -> bool:
    from flint import acb, acb_mat, arb, ctx
    ctx.prec = 256
    g = arb(gamma_str)
    s0 = acb((arb(1) - g).sqrt())
    s1 = acb(g.sqrt())
    k0 = acb_mat([[acb(1), acb(0)], [acb(0), s0]])
    k1 = acb_mat([[acb(0), s1], [acb(0), acb(0)]])
    diff = k0.conjugate().transpose() * k0 + k1.conjugate().transpose() * k1 - acb_mat([[1, 0], [0, 1]])
    return all(acb(0) in diff[r, c] for r in range(2) for c in range(2))
""",
            """def arb_verify_amp_damping_cptp(gamma_str: str) -> bool:
    from flint import acb, acb_mat, arb, ctx
    ctx.prec = 256
    g = arb(gamma_str)
    s0 = acb(arb(1) - g)
    s1 = acb(g)
    k0 = acb_mat([[acb(1), acb(0)], [acb(0), s0]])
    k1 = acb_mat([[acb(0), s1], [acb(0), acb(0)]])
    diff = k0.conjugate().transpose() * k0 + k1.conjugate().transpose() * k1 - acb_mat([[1, 0], [0, 1]])
    return all(acb(0) in diff[r, c] for r in range(2) for c in range(2))
""",
            """assert arb_verify_amp_damping_cptp("0.25") is True
assert arb_verify_amp_damping_cptp("0.73") is True
""",
        ),
        (
            "ood5_dirichlet_mobius_defect",
            0,
            "arb_bridge",
            "Exact Fraction Dirichlet inverse and coprime multiplicativity defect (Frustration Mobius)",
            "Write `dirichlet_mobius_defect_2_3(a1, a2, a3, a6)` using `fractions.Fraction` (`a1 == 1`) to "
            "compute the Dirichlet inverse values `(mu1, mu2, mu3, mu6)` of `[0, 1, a2, a3, 0, 0, a6]` on "
            "divisors of `6`, returning `(float(mu2), float(mu3), float(mu6), float(abs(mu6 - mu2 * mu3)))`.",
            """def dirichlet_mobius_defect_2_3(a1: int, a2: int, a3: int, a6: int) -> tuple[float, float, float, float]:
    from fractions import Fraction
    if a1 != 1:
        raise ValueError("a1 must equal 1")
    mu1 = Fraction(1, 1)
    mu2 = -Fraction(a2, 1) * mu1
    mu3 = -Fraction(a3, 1) * mu1
    mu6 = -(Fraction(a2, 1) * mu3 + Fraction(a3, 1) * mu2 + Fraction(a6, 1) * mu1)
    return (float(mu2), float(mu3), float(mu6), float(abs(mu6 - mu2 * mu3)))
""",
            """def dirichlet_mobius_defect_2_3(a1: int, a2: int, a3: int, a6: int) -> tuple[float, float, float, float]:
    from fractions import Fraction
    if a1 != 1:
        raise ValueError("a1 must equal 1")
    mu1 = Fraction(1, 1)
    mu2 = +Fraction(a2, 1) * mu1
    mu3 = +Fraction(a3, 1) * mu1
    mu6 = -(Fraction(a2, 1) * mu3 + Fraction(a3, 1) * mu2 + Fraction(a6, 1) * mu1)
    return (float(mu2), float(mu3), float(mu6), float(abs(mu6 - mu2 * mu3)))
""",
            """assert dirichlet_mobius_defect_2_3(1, 9, 28, 252) == (-9.0, -28.0, 252.0, 0.0)
assert dirichlet_mobius_defect_2_3(1, 9, 28, 250) == (-9.0, -28.0, 254.0, 2.0)
""",
        ),
        (
            "ood5_e8_lipschitz_cell_bound",
            1,
            "arb_bridge",
            "Certified s*E8 Voronoi covering-radius trajectory bound L^t * (2*s)",
            "Write `verify_e8_cell_trajectory_bound(dists_t, scale_s, lip_l)` where `dists_t[t]` (`t = 0..T`) "
            "is the Euclidean distance at step `t` between two trajectories starting in the same `s * E_8` "
            "Voronoi cell (`R_cov(E_8) = 1`), returning `True` iff `dists_t[t] <= (lip_l ** t) * (2.0 * scale_s) + 1e-12` for all `t`.",
            """def verify_e8_cell_trajectory_bound(dists_t: list[float], scale_s: float, lip_l: float) -> bool:
    two_s = 2.0 * float(scale_s)
    for t, dt in enumerate(dists_t):
        bound = (float(lip_l) ** t) * two_s
        if float(dt) > bound + 1e-12:
            return False
    return True
""",
            """def verify_e8_cell_trajectory_bound(dists_t: list[float], scale_s: float, lip_l: float) -> bool:
    two_s = 0.5 * float(scale_s)
    for t, dt in enumerate(dists_t):
        bound = (float(lip_l) ** (t + 1)) * two_s
        if float(dt) < bound - 1e-12:
            return False
    return True
""",
            """assert verify_e8_cell_trajectory_bound([0.42, 0.38, 0.35], 0.25, 0.92) is True
assert verify_e8_cell_trajectory_bound([0.40, 0.68], 0.25, 1.0) is False
""",
        ),
    ]


def build_and_verify_ood_w5_tasks(write_files: bool = True) -> dict[str, Any]:
    """Build, subprocess-verify, length-audit, and leakage-audit all 16 OOD_W5 tasks."""
    enforce_cpu_only_environment()

    q1_tasks = json.loads((TASKS_DIR / "amendment_q1_tasks.json").read_text(encoding="utf-8"))
    w3_tasks = build_wave3_expansion_train_tasks()
    w4_tasks = build_wave4_qc4_train_tasks()

    tasks: list[dict[str, Any]] = []
    for stem, bucket, domain, title, prompt, ref_code, wrong_code, harness in _raw_ood_w5_specs():
        assert bucket in (0, 1), "OOD_W5 tasks must strictly inhabit validation (0) or test_ext (1)"
        tid = _canonical_id_for_bucket(stem, bucket)
        split = deterministic_split_from_task_id(tid)
        assert split in ("validation", "test_ext")
        task = {
            "task_id": tid,
            "split": split,
            "domain": domain,
            "title": title,
            "prompt": prompt,
            "reference_code": ref_code,
            "wrong_code": wrong_code,
            "test_harness": harness,
        }
        r_pass = verify_q1_task_subprocess(task, ref_code)
        if not r_pass["passed"]:
            raise RuntimeError(f"OOD_W5 reference_code failed for {tid}: {r_pass}")
        r_fail = verify_q1_task_subprocess(task, wrong_code)
        if r_fail["passed"]:
            raise RuntimeError(f"OOD_W5 wrong_code unexpectedly passed for {tid}!")
        tasks.append(task)

    # Leakage audit (`NC-QC3-05`: difflib < 0.85 against historical, Q1, Wave 3, Wave 4, and self)
    max_vs_hist = 0.0
    max_vs_q1 = 0.0
    max_vs_w34 = 0.0
    max_self = 0.0

    for i, t in enumerate(tasks):
        code_i = t["reference_code"]
        for h in HISTORICAL_HIVEMIND_HELD_OUT_TEST_TASKS:
            sim = normalized_difflib_similarity(code_i, h["reference_code"])
            max_vs_hist = max(max_vs_hist, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"OOD_W5 {t['task_id']} leaked vs historical {h['task_id']}: {sim}")
        for q in q1_tasks:
            sim = normalized_difflib_similarity(code_i, q["reference_code"])
            max_vs_q1 = max(max_vs_q1, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"OOD_W5 {t['task_id']} leaked vs Q1 {q['task_id']}: {sim}")
        for prev in w3_tasks + w4_tasks:
            sim = normalized_difflib_similarity(code_i, prev["reference_code"])
            max_vs_w34 = max(max_vs_w34, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"OOD_W5 {t['task_id']} leaked vs W3/W4 {prev['task_id']}: {sim}")
        for j in range(i + 1, len(tasks)):
            sim = normalized_difflib_similarity(code_i, tasks[j]["reference_code"])
            max_self = max(max_self, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"OOD_W5 self-duplicate {t['task_id']} vs {tasks[j]['task_id']}: {sim}")

    # Length-deconfounding audit (`NC-AUROC-01`)
    all_codes = [t["reference_code"] for t in tasks] + [t["wrong_code"] for t in tasks]
    all_labels = [1] * len(tasks) + [0] * len(tasks)
    len_audit = audit_code_length_confounding(all_codes, all_labels, max_allowed_bias=0.08)
    if not len_audit["length_deconfounded"]:
        raise RuntimeError(f"NC-AUROC-01 failed on OOD_W5: {len_audit}")

    raw_bytes = (json.dumps(tasks, indent=2) + "\n").encode("utf-8")
    cat_sha = hashlib.sha256(raw_bytes).hexdigest()

    manifest = {
        "milestone": "Q3-08",
        "catalog_file": OOD_W5_CATALOG_PATH.name,
        "catalog_sha256": cat_sha,
        "total_tasks": len(tasks),
        "splits": {
            "train": sum(1 for t in tasks if t["split"] == "train"),
            "validation": sum(1 for t in tasks if t["split"] == "validation"),
            "test_ext": sum(1 for t in tasks if t["split"] == "test_ext"),
        },
        "oracle_passes": len(tasks),
        "oracle_hard_negative_rejections": len(tasks),
        "length_confounding_audit": len_audit,
        "leakage_audit": {
            "max_similarity_vs_historical_test": round(max_vs_hist, 4),
            "max_similarity_vs_amendment_q1": round(max_vs_q1, 4),
            "max_similarity_vs_wave3_wave4": round(max_vs_w34, 4),
            "max_similarity_any_ood_pair": round(max_self, 4),
            "threshold": MAX_ALLOWED_SIMILARITY,
        },
        "cpu_only_enforced": True,
        "gpu_hours_used": 0.0,
    }

    if write_files:
        OOD_W5_CATALOG_PATH.write_bytes(raw_bytes)
        OOD_W5_MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    return manifest


if __name__ == "__main__":
    man = build_and_verify_ood_w5_tasks(write_files=True)
    print(json.dumps(man, indent=2))
