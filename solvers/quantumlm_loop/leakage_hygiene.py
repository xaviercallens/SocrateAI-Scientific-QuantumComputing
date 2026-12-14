#!/usr/bin/env python3
"""Leakage hygiene & deterministic `sha256 % 4` split enforcement for QC Stream 3 (`QC3-Q1` / `Q3-01`).

Implements the lessons from `LL-06` (HiveMind Amendment B1 & QuantumLM 2026-12-13 audit):
  1. Purges contaminated task IDs / patterns (`parametric_quantum:rx_decomp_*`, `phi_minus_state`).
  2. Computes normalized `difflib.SequenceMatcher` similarity on both `reference_code` and `prompt`
     and enforces `< 0.85` against:
       (a) all 8 historical held-out HiveMind test tasks (`q_test_*`), and
       (b) every pair across `train` vs `{validation, test_ext}` (and distinct tasks within splits).
  3. Deterministically assigns splits via `int(sha256(task_id).hexdigest(), 16) % 4`:
       - `0` -> `"validation"` (minimum 16 tasks)
       - `1` -> `"test_ext"`   (minimum 16 tasks, frozen external test)
       - `2, 3` -> `"train"`   (minimum 32 tasks)
"""

from __future__ import annotations

from dataclasses import dataclass
import difflib
import hashlib
import re
from typing import Any


MAX_ALLOWED_SIMILARITY = 0.85

BANNED_ID_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"parametric_quantum:rx_decomp_", re.IGNORECASE),
    re.compile(r"\brx_decomp_", re.IGNORECASE),
    re.compile(r"\bphi_minus_state\b", re.IGNORECASE),
)

# Verbatim 8 historical held-out test tasks from HiveMind `scripts/quantumlm_oracle_verifier.py`
# (`E_JEPAX_BQ_RESCORE_QUANTUM_2026-12-13.json`) used as immutable zero-leakage anchors.
HISTORICAL_HIVEMIND_HELD_OUT_TEST_TASKS: tuple[dict[str, str], ...] = (
    {
        "task_id": "q_test_bell_psi_minus",
        "prompt": (
            "Write `bell_psi_minus()` returning a 2-qubit Qiskit `QuantumCircuit` preparing the antisymmetric singlet "
            "`(|01> - |10>) / sqrt(2)` (up to global phase).\n```python\ndef bell_psi_minus():\n"
        ),
        "reference_code": (
            "def bell_psi_minus():\n"
            "    from qiskit import QuantumCircuit\n"
            "    qc = QuantumCircuit(2)\n"
            "    qc.x(0)\n"
            "    qc.x(1)\n"
            "    qc.h(0)\n"
            "    qc.cx(0, 1)\n"
            "    return qc\n"
        ),
    },
    {
        "task_id": "q_test_grover_2q_11",
        "prompt": (
            "Write `grover_2q_11()` returning a 2-qubit Qiskit `QuantumCircuit` performing uniform superposition "
            "+ phase oracle marking |11> + diffusion operator so final state is |11> with fidelity 1.0.\n"
            "```python\ndef grover_2q_11():\n"
        ),
        "reference_code": (
            "def grover_2q_11():\n"
            "    from qiskit import QuantumCircuit\n"
            "    qc = QuantumCircuit(2)\n"
            "    qc.h([0, 1])\n"
            "    qc.cz(0, 1)\n"
            "    qc.h([0, 1])\n"
            "    qc.z([0, 1])\n"
            "    qc.cz(0, 1)\n"
            "    qc.h([0, 1])\n"
            "    return qc\n"
        ),
    },
    {
        "task_id": "q_test_phase_kickback_bernstein_vazirani",
        "prompt": (
            "Write `bv_secret_10()` returning a 3-qubit Qiskit `QuantumCircuit` (2 input qubits 0,1 + 1 ancilla qubit 2 "
            "in |->) with oracle for `s='10'` (qubit 1 controls ancilla 2) + final Hadamards on qubits 0,1.\n"
            "```python\ndef bv_secret_10():\n"
        ),
        "reference_code": (
            "def bv_secret_10():\n"
            "    from qiskit import QuantumCircuit\n"
            "    qc = QuantumCircuit(3)\n"
            "    qc.x(2)\n"
            "    qc.h([0, 1, 2])\n"
            "    qc.cx(1, 2)\n"
            "    qc.h([0, 1])\n"
            "    return qc\n"
        ),
    },
    {
        "task_id": "q_test_rx_from_h_rz_h",
        "prompt": (
            "Write `rx_via_rz(theta: float)` returning a 1-qubit Qiskit `QuantumCircuit` equivalent to `rx(theta)` "
            "using only `h` and `rz` gates.\n```python\ndef rx_via_rz(theta: float):\n"
        ),
        "reference_code": (
            "def rx_via_rz(theta: float):\n"
            "    from qiskit import QuantumCircuit\n"
            "    qc = QuantumCircuit(1)\n"
            "    qc.h(0)\n"
            "    qc.rz(theta, 0)\n"
            "    qc.h(0)\n"
            "    return qc\n"
        ),
    },
    {
        "task_id": "q_test_stim_rep3_syndrome",
        "prompt": (
            "Write `detect_bitflip_syndrome(flip_qubit: int)` using `stim.Circuit` encoding 3 data qubits (0,1,2) "
            "in |000>, applying `X` on `flip_qubit` (0, 1, or 2, or -1 for no error), measuring Z0Z1 on ancilla 3 "
            "and Z1Z2 on ancilla 4, and returning `(s0, s1)` as tuple of ints (0 or 1).\n"
            "```python\ndef detect_bitflip_syndrome(flip_qubit: int) -> tuple[int, int]:\n"
        ),
        "reference_code": (
            "def detect_bitflip_syndrome(flip_qubit: int) -> tuple[int, int]:\n"
            "    import stim\n"
            "    lines = []\n"
            "    if flip_qubit in (0, 1, 2):\n"
            "        lines.append(f'X {flip_qubit}')\n"
            "    lines += ['CX 0 3', 'CX 1 3', 'CX 1 4', 'CX 2 4', 'M 3 4']\n"
            "    c = stim.Circuit('\\n'.join(lines))\n"
            "    s = c.compile_sampler().sample(shots=1)[0]\n"
            "    return (int(s[0]), int(s[1]))\n"
        ),
    },
    {
        "task_id": "q_test_qutip_cptp_depolarizing",
        "prompt": (
            "Write `depolarize_rho(rho, p: float)` applying the depolarizing channel "
            "`(1 - p)*rho + (p/3)*(X rho X + Y rho Y + Z rho Z)` to a 1-qubit QuTiP `Qobj` density matrix.\n"
            "```python\ndef depolarize_rho(rho, p: float):\n"
        ),
        "reference_code": (
            "def depolarize_rho(rho, p: float):\n"
            "    import qutip as qt\n"
            "    sx, sy, sz = qt.sigmax(), qt.sigmay(), qt.sigmaz()\n"
            "    return (1.0 - p) * rho + (p / 3.0) * (sx * rho * sx + sy * rho * sy + sz * rho * sz)\n"
        ),
    },
    {
        "task_id": "q_test_qutip_heisenberg_triplet_singlet",
        "prompt": (
            "Write `heisenberg_singlet_triplet_gap(j: float) -> float` using `qutip` for "
            "`H = j * (X x X + Y x Y + Z x Z)` returning `E_triplet - E_singlet` (should equal `4 * j` for `j > 0`).\n"
            "```python\ndef heisenberg_singlet_triplet_gap(j: float) -> float:\n"
        ),
        "reference_code": (
            "def heisenberg_singlet_triplet_gap(j: float) -> float:\n"
            "    import qutip as qt\n"
            "    sx, sy, sz = qt.sigmax(), qt.sigmay(), qt.sigmaz()\n"
            "    H = j * (qt.tensor(sx, sx) + qt.tensor(sy, sy) + qt.tensor(sz, sz))\n"
            "    eigs = H.eigenenergies()\n"
            "    return float(eigs[-1] - eigs[0])\n"
        ),
    },
    {
        "task_id": "q_test_triangular_lattice_density",
        "prompt": (
            "Write `triangular_vs_square_density_ratio() -> float` returning the ratio of optimal 2D triangular "
            "lattice circle packing density `pi / (2 * sqrt(3))` to square lattice density `pi / 4`.\n"
            "```python\ndef triangular_vs_square_density_ratio() -> float:\n"
        ),
        "reference_code": (
            "def triangular_vs_square_density_ratio() -> float:\n"
            "    import math\n"
            "    tri = math.pi / (2.0 * math.sqrt(3.0))\n"
            "    sq = math.pi / 4.0\n"
            "    return float(tri / sq)\n"
        ),
    },
)


class LeakageViolation(RuntimeError):
    """Fail-closed exception raised when a candidate task violates `< 0.85` similarity or split rules."""


def normalize_text(text: str) -> str:
    """Strip Python `#` comments and collapse whitespace runs to single spaces."""
    no_comments = re.sub(r"#[^\n]*", "", text)
    return re.sub(r"\s+", " ", no_comments).strip()


def normalized_difflib_similarity(a: str, b: str) -> float:
    na = normalize_text(a)
    nb = normalize_text(b)
    if not na and not nb:
        return 1.0
    return float(difflib.SequenceMatcher(None, na, nb).ratio())


def deterministic_split_from_task_id(task_id: str) -> str:
    """Deterministic `sha256(task_id) % 4` split assignment (`prereg/QC3-Q1.json`)."""
    bucket = int(hashlib.sha256(task_id.encode("utf-8")).hexdigest(), 16) % 4
    if bucket == 0:
        return "validation"
    if bucket == 1:
        return "test_ext"
    return "train"


@dataclass(frozen=True)
class LeakageAuditSummary:
    total_tasks: int
    train_count: int
    validation_count: int
    test_ext_count: int
    max_similarity_vs_historical_test: float
    max_similarity_train_vs_eval: float
    max_similarity_any_pair: float
    worst_pair_ids: tuple[str, str]


def audit_task_catalog_hygiene(
    tasks: list[dict[str, Any]],
    *,
    threshold: float = MAX_ALLOWED_SIMILARITY,
    min_train: int = 32,
    min_val: int = 16,
    min_test_ext: int = 16,
) -> LeakageAuditSummary:
    """Fail-closed audit of an Amendment Q1 task list against all leakage and split constraints."""
    seen_ids: set[str] = set()
    counts = {"train": 0, "validation": 0, "test_ext": 0}

    for t in tasks:
        tid = str(t["task_id"])
        if tid in seen_ids:
            raise LeakageViolation(f"Duplicate task_id: {tid!r}")
        seen_ids.add(tid)

        for pat in BANNED_ID_PATTERNS:
            if pat.search(tid):
                raise LeakageViolation(f"Banned contaminated task_id pattern matched: {tid!r}")

        expected_split = deterministic_split_from_task_id(tid)
        if t.get("split") != expected_split:
            raise LeakageViolation(
                f"Task {tid!r} split={t.get('split')!r} violates sha256 % 4 rule (expected {expected_split!r})"
            )
        counts[expected_split] += 1

    if counts["train"] < min_train or counts["validation"] < min_val or counts["test_ext"] < min_test_ext:
        raise LeakageViolation(
            f"Split counts {counts} below preregistered minimums "
            f"(train>={min_train}, validation>={min_val}, test_ext>={min_test_ext})"
        )

    max_hist = 0.0
    for t in tasks:
        tid = str(t["task_id"])
        for hist in HISTORICAL_HIVEMIND_HELD_OUT_TEST_TASKS:
            sim_code = normalized_difflib_similarity(t["reference_code"], hist["reference_code"])
            sim_prompt = normalized_difflib_similarity(t["prompt"], hist["prompt"])
            sim = max(sim_code, sim_prompt)
            if sim > max_hist:
                max_hist = sim
            if sim >= threshold:
                raise LeakageViolation(
                    f"Historical test leakage detected: {tid!r} vs {hist['task_id']!r} "
                    f"(similarity={sim:.4f} >= {threshold})"
                )

    max_cross = 0.0
    max_any = 0.0
    worst_pair = ("", "")
    for i in range(len(tasks)):
        for j in range(i + 1, len(tasks)):
            ti, tj = tasks[i], tasks[j]
            sim_code = normalized_difflib_similarity(ti["reference_code"], tj["reference_code"])
            sim_prompt = normalized_difflib_similarity(ti["prompt"], tj["prompt"])
            sim = max(sim_code, sim_prompt)
            if sim > max_any:
                max_any = sim
                worst_pair = (str(ti["task_id"]), str(tj["task_id"]))
            is_cross = (ti["split"] == "train") != (tj["split"] == "train") or (
                ti["split"] != tj["split"]
            )
            if is_cross and sim > max_cross:
                max_cross = sim
            if sim >= threshold:
                raise LeakageViolation(
                    f"Near-duplicate tasks detected: {ti['task_id']!r} ({ti['split']}) vs "
                    f"{tj['task_id']!r} ({tj['split']}) similarity={sim:.4f} >= {threshold}"
                )

    return LeakageAuditSummary(
        total_tasks=len(tasks),
        train_count=counts["train"],
        validation_count=counts["validation"],
        test_ext_count=counts["test_ext"],
        max_similarity_vs_historical_test=round(max_hist, 4),
        max_similarity_train_vs_eval=round(max_cross, 4),
        max_similarity_any_pair=round(max_any, 4),
        worst_pair_ids=worst_pair,
    )
