#!/usr/bin/env python3
"""Build, oracle-verify, and SHA-256-seal the 64-task Amendment Q1 catalog (`QC3-Q1` / `Q3-01`).

Covers 4 balanced domains (16 tasks each = 64 tasks total):
  1. `qiskit2` (16 tasks): modern Qiskit 2.6 circuits, `Operator.equiv`, `Statevector`, `SparsePauliOp`,
     W-state, Toffoli/Fredkin/iSWAP synthesis, 3q-QFT, cluster states, Trotter steps, teleportation.
  2. `stim_qec` (16 tasks): Stim 1.16 stabilizer QEC, `DETECTOR`, `OBSERVABLE_INCLUDE`, `[[4,2,2]]`,
     `[[5,1,3]]`, Steane `[[7,1,3]]`, Shor `[[9,1,3]]`, DEM analysis, biased cat-repetition, MBU gadget.
  3. `qutip5` (16 tasks): QuTiP 5.3 two-photon cat dissipation `D[a^2 - alpha^2]`, even/odd cat photon-loss
     phase flip, Kerr-cat splitting, Choi positivity, Kraus completeness, PPT negativity, HOM, squeezing.
  4. `qc_math_bosonic` (16 tasks): QC1-QC2 universal optimality (`A_2` vs `Z^2` Riesz-6, Thue crosstalk,
     image-charge screening, CPW dipole anisotropy control, Siegel symplectic Gram matrix, `E_6 != E_6*`,
     continuous `anb-estimator` LER, LDPC-cat Eq. 129, Elevator Eqs. 153-154, Dual-Scale Minimax Regret,
     `phaseup_merge_xor`, `underflow_xor_phasefix_equiv`, DiSLOU Schur conditioning, Krawczyk survival root).

Split rule (`prereg/QC3-Q1.json`):
  `int(sha256(task_id).hexdigest(), 16) % 4` -> `0: validation (16)`, `1: test_ext (16)`, `2,3: train (32)`.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from typing import Any

from leakage_hygiene import (
    audit_task_catalog_hygiene,
    deterministic_split_from_task_id,
)


HERE = Path(__file__).resolve().parent
TASKS_DIR = HERE / "tasks"


def _canonical_id_for_bucket(slug: str, target_bucket: int) -> str:
    """Deterministic `task_id` construction landing in `target_bucket in {0,1,2,3}` under `sha256 % 4`."""
    if int(hashlib.sha256(slug.encode("utf-8")).hexdigest(), 16) % 4 == target_bucket:
        return slug
    for idx in range(1, 200):
        cand = f"{slug}_r{idx}"
        if int(hashlib.sha256(cand.encode("utf-8")).hexdigest(), 16) % 4 == target_bucket:
            return cand
    raise RuntimeError(f"Could not place {slug} in bucket {target_bucket}")


def extract_python_code(raw_text: str, prompt: str) -> str:
    text = raw_text
    m = re.search(r"```(?:python|py)?\s*\n(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    if m:
        text = m.group(1)
    elif "```" in text:
        text = text.split("```", 1)[0]
    text = text.rstrip()
    sigs = re.findall(r"(def\s+([A-Za-z_][A-Za-z0-9_]*)\([^)]*\)[^:\n]*:)", prompt)
    if sigs:
        sig_full, fn_name = sigs[-1]
        if not re.search(rf"^def\s+{re.escape(fn_name)}\b", text, flags=re.MULTILINE):
            body_lines = [
                ln if (ln.startswith("    ") or ln.startswith("\t") or not ln.strip()) else ("    " + ln)
                for ln in text.splitlines()
            ]
            return sig_full + "\n" + "\n".join(body_lines) + "\n"
    return text + "\n"


def classify_oracle_failure(candidate_code: str, stderr_text: str, domain: str) -> dict[str, str]:
    """Structured diagnostic classifier powering Turn-2 repair prompts (`HM-S36-01` / `Q3-02`)."""
    low_code = candidate_code.lower()
    low_err = stderr_text.lower()
    if any(dep in low_code for dep in ("aer.get_backend", "from qiskit import execute", "qiskit.aer")):
        return {
            "category": "deprecated_qiskit0x_api",
            "hint": (
                "Do NOT use deprecated Qiskit 0.x `execute` or `Aer.get_backend`. Use Qiskit 2.6 "
                "`QuantumCircuit` and `qiskit.quantum_info.{Operator, Statevector, SparsePauliOp}`."
            ),
        }
    if domain == "stim_qec" and ("detector" in low_err or "observable" in low_err or "rec[" in low_err):
        return {
            "category": "stim_detector_or_rec_indexing",
            "hint": (
                "Check `stim.Circuit` `DETECTOR rec[-k]` negative measurement record offsets and "
                "`OBSERVABLE_INCLUDE(0) rec[...]` instructions."
            ),
        }
    if domain == "qutip5" and ("tr" in low_err or "herm" in low_err or "cptp" in low_err):
        return {
            "category": "qutip_cptp_trace_or_positivity",
            "hint": (
                "Ensure QuTiP 5 Kraus operators satisfy `sum(K.dag() * K) == I` so `rho_out.tr() == 1.0` "
                "and `rho_out.isherm` holds."
            ),
        }
    if "equiv" in low_err or "statevector" in low_err or "operator" in low_err:
        return {
            "category": "unitary_or_statevector_mismatch",
            "hint": (
                "Unitary / statevector mismatch (note Qiskit uses little-endian qubit ordering `|q_{n-1}...q_0>` "
                "and checks equivalence up to global phase via `.equiv(..., atol=1e-6)`)."
            ),
        }
    return {
        "category": "assertion_or_runtime_failure",
        "hint": f"Fix the runtime or mathematical assertion failure: {stderr_text.strip()[-180:]}",
    }


def verify_q1_task_subprocess(
    task: dict[str, Any],
    candidate_text: str,
    *,
    python_bin: str | None = None,
    timeout_s: float = 30.0,
) -> dict[str, Any]:
    """Execute candidate Python code against the task's deterministic physics/math oracle on CPU."""
    t0 = time.perf_counter()
    py = python_bin or sys.executable
    code = extract_python_code(candidate_text, task["prompt"])
    env = dict(os.environ)
    env["CUDA_VISIBLE_DEVICES"] = ""
    env["OMP_NUM_THREADS"] = "1"
    env["OPENBLAS_NUM_THREADS"] = "1"

    with tempfile.TemporaryDirectory(prefix="qc3_q1_") as td:
        script_path = Path(td) / "candidate_check.py"
        script_path.write_text(code + "\n" + task["test_harness"] + "\n", encoding="utf-8")
        try:
            comp = subprocess.run(
                [py, "-I", "-m", "py_compile", str(script_path)],
                env=env,
                capture_output=True,
                text=True,
                timeout=15.0,
            )
            if comp.returncode != 0:
                err_tail = (comp.stderr or "")[-260:]
                return {
                    "task_id": task["task_id"],
                    "passed": False,
                    "dense_reward": 0.0,
                    "stage": "syntax_error",
                    "diagnostic_category": "syntax_error",
                    "diagnostic_hint": f"Python syntax error: {err_tail}",
                    "elapsed_s": round(time.perf_counter() - t0, 3),
                }
            run = subprocess.run(
                [py, "-I", str(script_path)],
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout_s,
            )
        except subprocess.TimeoutExpired:
            return {
                "task_id": task["task_id"],
                "passed": False,
                "dense_reward": 0.2,
                "stage": "timeout",
                "diagnostic_category": "timeout",
                "diagnostic_hint": "Candidate exceeded CPU oracle timeout; remove infinite loops or exponential blowup.",
                "elapsed_s": round(time.perf_counter() - t0, 3),
            }

        if run.returncode == 0:
            return {
                "task_id": task["task_id"],
                "passed": True,
                "dense_reward": 1.0,
                "stage": "oracle_passed",
                "diagnostic_category": "none",
                "diagnostic_hint": "",
                "elapsed_s": round(time.perf_counter() - t0, 3),
            }

        err_tail = (run.stderr or "")[-300:]
        diag = classify_oracle_failure(code, err_tail, task["domain"])
        return {
            "task_id": task["task_id"],
            "passed": False,
            "dense_reward": 0.35,
            "stage": "oracle_assertion_failed",
            "diagnostic_category": diag["category"],
            "diagnostic_hint": diag["hint"],
            "stderr_tail": err_tail,
            "elapsed_s": round(time.perf_counter() - t0, 3),
        }


def _raw_domain_specs() -> list[dict[str, str]]:
    """Return 64 distinct, domain-balanced raw task specifications (16 per domain)."""
    specs: list[dict[str, str]] = [
        # ======================== DOMAIN 1: QISKIT 2.6 (16 tasks) ========================
        {
            "slug": "q1_qiskit_w3_state",
            "domain": "qiskit2",
            "title": "Prepare symmetric 3-qubit W state (|001> + |010> + |100>)/sqrt(3) in Qiskit 2.6",
            "prompt": "Write `prepare_w3_state()` returning a 3-qubit Qiskit `QuantumCircuit` preparing `(|001> + |010> + |100>)/sqrt(3)` from `|000>`.\n```python\ndef prepare_w3_state():\n",
            "reference_code": (
                "def prepare_w3_state():\n"
                "    import math\n"
                "    from qiskit import QuantumCircuit\n"
                "    qc = QuantumCircuit(3)\n"
                "    qc.ry(2.0 * math.acos(1.0 / math.sqrt(3.0)), 0)\n"
                "    qc.ch(0, 1)\n"
                "    qc.cx(1, 2)\n"
                "    qc.cx(0, 1)\n"
                "    qc.x(0)\n"
                "    return qc\n"
            ),
            "wrong_code": "def prepare_w3_state():\n    from qiskit import QuantumCircuit\n    w = QuantumCircuit(3); w.h([0,1,2]); return w\n",
            "test_harness": (
                "import numpy as np\n"
                "from qiskit.quantum_info import Statevector\n"
                "sv = Statevector.from_instruction(prepare_w3_state())\n"
                "t = np.zeros(8, dtype=complex); t[1] = t[2] = t[4] = 1.0 / np.sqrt(3.0)\n"
                "assert sv.equiv(Statevector(t), atol=1e-6)\n"
            ),
        },
        {
            "slug": "q1_qiskit_toffoli_clifford_t",
            "domain": "qiskit2",
            "title": "Decompose 3-qubit Toffoli (CCX) strictly into {h, t, tdg, cx}",
            "prompt": "Write `toffoli_clifford_t()` returning a 3-qubit Qiskit `QuantumCircuit` equivalent to `ccx(0, 1, 2)` using only `{'h', 't', 'tdg', 'cx'}` gates.\n```python\ndef toffoli_clifford_t():\n",
            "reference_code": (
                "def toffoli_clifford_t():\n"
                "    from qiskit import QuantumCircuit\n"
                "    c = QuantumCircuit(3)\n"
                "    c.h(2)\n"
                "    c.cx(1, 2); c.tdg(2)\n"
                "    c.cx(0, 2); c.t(2)\n"
                "    c.cx(1, 2); c.tdg(2)\n"
                "    c.cx(0, 2); c.t(1); c.t(2); c.h(2)\n"
                "    c.cx(0, 1); c.t(0); c.tdg(1); c.cx(0, 1)\n"
                "    return c\n"
            ),
            "wrong_code": "def toffoli_clifford_t():\n    from qiskit import QuantumCircuit\n    c = QuantumCircuit(3); c.cx(0, 2); c.cx(1, 2); return c\n",
            "test_harness": (
                "from qiskit import QuantumCircuit\n"
                "from qiskit.quantum_info import Operator\n"
                "u = toffoli_clifford_t()\n"
                "assert set(u.count_ops().keys()).issubset({'h', 't', 'tdg', 'cx'})\n"
                "ref = QuantumCircuit(3); ref.ccx(0, 1, 2)\n"
                "assert Operator(u).equiv(Operator(ref), atol=1e-6)\n"
            ),
        },
        {
            "slug": "q1_qiskit_cy_from_s_sdg_cx",
            "domain": "qiskit2",
            "title": "Synthesize 2-qubit controlled-Y (CY) gate strictly from S, Sdg, and CX",
            "prompt": "Write `cy_gadget()` returning a 2-qubit Qiskit `QuantumCircuit` equivalent to `cy(0, 1)` using only `{'s', 'sdg', 'cx'}`.\n```python\ndef cy_gadget():\n",
            "reference_code": (
                "def cy_gadget():\n"
                "    from qiskit import QuantumCircuit\n"
                "    ckt = QuantumCircuit(2)\n"
                "    ckt.sdg(1)\n"
                "    ckt.cx(0, 1)\n"
                "    ckt.s(1)\n"
                "    return ckt\n"
            ),
            "wrong_code": "def cy_gadget():\n    from qiskit import QuantumCircuit\n    ckt = QuantumCircuit(2); ckt.s(1); ckt.cx(0, 1); ckt.sdg(1); return ckt\n",
            "test_harness": (
                "from qiskit import QuantumCircuit\n"
                "from qiskit.quantum_info import Operator\n"
                "g = cy_gadget()\n"
                "assert set(g.count_ops().keys()).issubset({'s', 'sdg', 'cx'})\n"
                "ref = QuantumCircuit(2); ref.cy(0, 1)\n"
                "assert Operator(g).equiv(Operator(ref), atol=1e-6)\n"
            ),
        },
        {
            "slug": "q1_qiskit_rzz_ising_gadget",
            "domain": "qiskit2",
            "title": "Implement 2-qubit RZZ(angle) longitudinal parity rotation from CX and RZ",
            "prompt": "Write `build_rzz_pair(angle: float)` returning a 2-qubit Qiskit `QuantumCircuit` equivalent to `rzz(angle, 0, 1)` using only `cx` and `rz`.\n```python\ndef build_rzz_pair(angle: float):\n",
            "reference_code": (
                "def build_rzz_pair(angle: float):\n"
                "    from qiskit import QuantumCircuit\n"
                "    net = QuantumCircuit(2)\n"
                "    net.cx(0, 1)\n"
                "    net.rz(float(angle), 1)\n"
                "    net.cx(0, 1)\n"
                "    return net\n"
            ),
            "wrong_code": "def build_rzz_pair(angle: float):\n    from qiskit import QuantumCircuit\n    net = QuantumCircuit(2); net.rz(angle, 0); net.rz(angle, 1); return net\n",
            "test_harness": (
                "from qiskit import QuantumCircuit\n"
                "from qiskit.quantum_info import Operator\n"
                "cand = build_rzz_pair(0.73)\n"
                "assert set(cand.count_ops().keys()).issubset({'cx', 'rz'})\n"
                "ref = QuantumCircuit(2); ref.rzz(0.73, 0, 1)\n"
                "assert Operator(cand).equiv(Operator(ref), atol=1e-6)\n"
            ),
        },
        {
            "slug": "q1_qiskit_rxx_transverse_coupler",
            "domain": "qiskit2",
            "title": "Implement 2-qubit RXX(phi) transverse coupler using H, CX, and RZ",
            "prompt": "Write `rxx_coupler(phi: float)` returning a 2-qubit Qiskit `QuantumCircuit` equivalent to `rxx(phi, 0, 1)` using only `{'h', 'cx', 'rz'}`.\n```python\ndef rxx_coupler(phi: float):\n",
            "reference_code": (
                "def rxx_coupler(phi: float):\n"
                "    from qiskit import QuantumCircuit\n"
                "    circ = QuantumCircuit(2)\n"
                "    circ.h([0, 1])\n"
                "    circ.cx(0, 1)\n"
                "    circ.rz(float(phi), 1)\n"
                "    circ.cx(0, 1)\n"
                "    circ.h([0, 1])\n"
                "    return circ\n"
            ),
            "wrong_code": "def rxx_coupler(phi: float):\n    from qiskit import QuantumCircuit\n    circ = QuantumCircuit(2); circ.cx(0, 1); circ.rz(phi, 1); return circ\n",
            "test_harness": (
                "from qiskit import QuantumCircuit\n"
                "from qiskit.quantum_info import Operator\n"
                "u = rxx_coupler(-1.15)\n"
                "assert set(u.count_ops().keys()).issubset({'h', 'cx', 'rz'})\n"
                "ref = QuantumCircuit(2); ref.rxx(-1.15, 0, 1)\n"
                "assert Operator(u).equiv(Operator(ref), atol=1e-6)\n"
            ),
        },
        {
            "slug": "q1_qiskit_imag_ghz3_phase",
            "domain": "qiskit2",
            "title": "Prepare 3-qubit relative-i GHZ state (|000> + i|111>)/sqrt(2)",
            "prompt": "Write `imag_ghz3()` returning a 3-qubit Qiskit `QuantumCircuit` preparing `(|000> + 1j*|111>)/sqrt(2)`.\n```python\ndef imag_ghz3():\n",
            "reference_code": (
                "def imag_ghz3():\n"
                "    from qiskit import QuantumCircuit\n"
                "    g = QuantumCircuit(3)\n"
                "    g.h(0)\n"
                "    g.s(0)\n"
                "    g.cx(0, 1)\n"
                "    g.cx(1, 2)\n"
                "    return g\n"
            ),
            "wrong_code": "def imag_ghz3():\n    from qiskit import QuantumCircuit\n    g = QuantumCircuit(3); g.h(0); g.cx(0,1); g.cx(1,2); return g\n",
            "test_harness": (
                "import numpy as np\n"
                "from qiskit.quantum_info import Statevector\n"
                "sv = Statevector.from_instruction(imag_ghz3())\n"
                "v = np.zeros(8, dtype=complex); v[0] = 1/np.sqrt(2); v[7] = 1j/np.sqrt(2)\n"
                "assert sv.equiv(Statevector(v), atol=1e-6)\n"
            ),
        },
        {
            "slug": "q1_qiskit_qft3_exact",
            "domain": "qiskit2",
            "title": "3-qubit Quantum Fourier Transform matching QFTGate(3)",
            "prompt": "Write `qft3_explicit()` returning a 3-qubit Qiskit `QuantumCircuit` matching `QFTGate(3)` up to global phase without calling `QFT` or `QFTGate`.\n```python\ndef qft3_explicit():\n",
            "reference_code": (
                "def qft3_explicit():\n"
                "    import math\n"
                "    from qiskit import QuantumCircuit\n"
                "    f = QuantumCircuit(3)\n"
                "    f.h(2)\n"
                "    f.cp(math.pi / 2.0, 1, 2)\n"
                "    f.cp(math.pi / 4.0, 0, 2)\n"
                "    f.h(1)\n"
                "    f.cp(math.pi / 2.0, 0, 1)\n"
                "    f.h(0)\n"
                "    f.swap(0, 2)\n"
                "    return f\n"
            ),
            "wrong_code": "def qft3_explicit():\n    from qiskit import QuantumCircuit\n    f = QuantumCircuit(3); f.h([0,1,2]); return f\n",
            "test_harness": (
                "from qiskit.circuit.library import QFTGate\n"
                "from qiskit.quantum_info import Operator\n"
                "u = qft3_explicit()\n"
                "assert 'qft' not in set(u.count_ops().keys())\n"
                "assert Operator(u).equiv(Operator(QFTGate(3)), atol=1e-6)\n"
            ),
        },
        {
            "slug": "q1_qiskit_star4_cluster_stabilizers",
            "domain": "qiskit2",
            "title": "4-qubit star graph state verifying all 4 graph-state stabilizers == +1",
            "prompt": "Write `star4_graph_state()` returning a 4-qubit Qiskit `QuantumCircuit` for the star graph centered at qubit 0 (edges (0,1), (0,2), (0,3), prepared via `H` on all qubits then `CZ` on each edge).\n```python\ndef star4_graph_state():\n",
            "reference_code": (
                "def star4_graph_state():\n"
                "    from qiskit import QuantumCircuit\n"
                "    st = QuantumCircuit(4)\n"
                "    st.h([0, 1, 2, 3])\n"
                "    for leaf in (1, 2, 3):\n"
                "        st.cz(0, leaf)\n"
                "    return st\n"
            ),
            "wrong_code": "def star4_graph_state():\n    from qiskit import QuantumCircuit\n    st = QuantumCircuit(4); st.h([0,1,2,3]); return st\n",
            "test_harness": (
                "from qiskit.quantum_info import SparsePauliOp, Statevector\n"
                "sv = Statevector.from_instruction(star4_graph_state())\n"
                "for lbl in ('ZZZX', 'IIXZ', 'IXIZ', 'XIIZ'):\n"
                "    val = float(sv.expectation_value(SparsePauliOp(lbl)).real)\n"
                "    assert abs(val - 1.0) < 1e-6\n"
            ),
        },
        {
            "slug": "q1_qiskit_iswap_decomposition",
            "domain": "qiskit2",
            "title": "Decompose 2-qubit iSWAP gate strictly into {s, h, cx}",
            "prompt": "Write `iswap_from_clifford()` returning a 2-qubit Qiskit `QuantumCircuit` equivalent to `iSwapGate()` using only `{'s', 'h', 'cx'}`.\n```python\ndef iswap_from_clifford():\n",
            "reference_code": (
                "def iswap_from_clifford():\n"
                "    from qiskit import QuantumCircuit\n"
                "    sw = QuantumCircuit(2)\n"
                "    sw.s(0); sw.s(1)\n"
                "    sw.h(0)\n"
                "    sw.cx(0, 1)\n"
                "    sw.cx(1, 0)\n"
                "    sw.h(1)\n"
                "    return sw\n"
            ),
            "wrong_code": "def iswap_from_clifford():\n    from qiskit import QuantumCircuit\n    sw = QuantumCircuit(2); sw.cx(0,1); sw.cx(1,0); sw.cx(0,1); return sw\n",
            "test_harness": (
                "from qiskit.circuit.library import iSwapGate\n"
                "from qiskit.quantum_info import Operator\n"
                "cand = iswap_from_clifford()\n"
                "assert set(cand.count_ops().keys()).issubset({'s', 'h', 'cx'})\n"
                "assert Operator(cand).equiv(Operator(iSwapGate()), atol=1e-6)\n"
            ),
        },
        {
            "slug": "q1_qiskit_euler_zyz_bloch",
            "domain": "qiskit2",
            "title": "Prepare arbitrary Bloch polar state cos(theta/2)|0> + e^(i*phi)*sin(theta/2)|1>",
            "prompt": "Write `bloch_ket_circuit(theta: float, phi: float)` returning a 1-qubit Qiskit `QuantumCircuit` preparing `cos(theta/2)|0> + exp(1j*phi)*sin(theta/2)|1>` from `|0>` using `ry` and `rz`.\n```python\ndef bloch_ket_circuit(theta: float, phi: float):\n",
            "reference_code": (
                "def bloch_ket_circuit(theta: float, phi: float):\n"
                "    from qiskit import QuantumCircuit\n"
                "    b = QuantumCircuit(1)\n"
                "    b.ry(float(theta), 0)\n"
                "    b.rz(float(phi), 0)\n"
                "    return b\n"
            ),
            "wrong_code": "def bloch_ket_circuit(theta: float, phi: float):\n    from qiskit import QuantumCircuit\n    b = QuantumCircuit(1); b.rz(phi, 0); b.ry(theta, 0); return b\n",
            "test_harness": (
                "import cmath, math\n"
                "from qiskit.quantum_info import Statevector\n"
                "th, ph = 1.1, 0.65\n"
                "sv = Statevector.from_instruction(bloch_ket_circuit(th, ph))\n"
                "target = Statevector([math.cos(th/2), cmath.exp(1j*ph)*math.sin(th/2)])\n"
                "assert sv.equiv(target, atol=1e-6)\n"
            ),
        },
        {
            "slug": "q1_qiskit_fredkin_from_cx_ccx",
            "domain": "qiskit2",
            "title": "Synthesize 3-qubit Fredkin (CSWAP) gate from 2 CX and 1 CCX",
            "prompt": "Write `fredkin_via_toffoli()` returning a 3-qubit Qiskit `QuantumCircuit` equivalent to `cswap(0, 1, 2)` using only `cx` and `ccx`.\n```python\ndef fredkin_via_toffoli():\n",
            "reference_code": (
                "def fredkin_via_toffoli():\n"
                "    from qiskit import QuantumCircuit\n"
                "    fr = QuantumCircuit(3)\n"
                "    fr.cx(2, 1)\n"
                "    fr.ccx(0, 1, 2)\n"
                "    fr.cx(2, 1)\n"
                "    return fr\n"
            ),
            "wrong_code": "def fredkin_via_toffoli():\n    from qiskit import QuantumCircuit\n    fr = QuantumCircuit(3); fr.ccx(0, 1, 2); return fr\n",
            "test_harness": (
                "from qiskit import QuantumCircuit\n"
                "from qiskit.quantum_info import Operator\n"
                "cand = fredkin_via_toffoli()\n"
                "assert set(cand.count_ops().keys()).issubset({'cx', 'ccx'})\n"
                "ref = QuantumCircuit(3); ref.cswap(0, 1, 2)\n"
                "assert Operator(cand).equiv(Operator(ref), atol=1e-6)\n"
            ),
        },
        {
            "slug": "q1_qiskit_ising_trotter_step",
            "domain": "qiskit2",
            "title": "1st-order 2-qubit transverse Ising Trotter step exp(-i*dt*(-ZZ - h*(XI+IX)))",
            "prompt": "Write `trotter_ising_step(dt: float, h_field: float)` returning a 2-qubit Qiskit `QuantumCircuit` implementing `exp(i*dt*Z0*Z1)` followed by `exp(i*dt*h_field*(X0 + X1))` (`rzz(-2*dt)` then `rx(-2*dt*h_field)` on 0,1).\n```python\ndef trotter_ising_step(dt: float, h_field: float):\n",
            "reference_code": (
                "def trotter_ising_step(dt: float, h_field: float):\n"
                "    from qiskit import QuantumCircuit\n"
                "    tr = QuantumCircuit(2)\n"
                "    tr.rzz(-2.0 * float(dt), 0, 1)\n"
                "    tr.rx(-2.0 * float(dt) * float(h_field), 0)\n"
                "    tr.rx(-2.0 * float(dt) * float(h_field), 1)\n"
                "    return tr\n"
            ),
            "wrong_code": "def trotter_ising_step(dt: float, h_field: float):\n    from qiskit import QuantumCircuit\n    tr = QuantumCircuit(2); tr.rzz(2.0*dt, 0, 1); return tr\n",
            "test_harness": (
                "import numpy as np\n"
                "from scipy.linalg import expm\n"
                "from qiskit.quantum_info import Operator, SparsePauliOp\n"
                "dt, hf = 0.01, 0.7\n"
                "H = SparsePauliOp.from_list([('ZZ', -1.0), ('XI', -hf), ('IX', -hf)]).to_matrix()\n"
                "exact = expm(-1j * dt * H)\n"
                "approx = Operator(trotter_ising_step(dt, hf)).data\n"
                "assert np.linalg.norm(approx - exact, ord=2) < 2e-4\n"
            ),
        },
        {
            "slug": "q1_qiskit_sparsepauliop_singlet_energy",
            "domain": "qiskit2",
            "title": "Evaluate 2-qubit Heisenberg XXX expectation value via Qiskit 2.6 SparsePauliOp",
            "prompt": "Write `singlet_xxx_expectation() -> float` in Qiskit 2.6 building `(|01> - |10>)/sqrt(2)` as a `Statevector` and evaluating `<XX + YY + ZZ>` with `SparsePauliOp` (must return `-3.0`).\n```python\ndef singlet_xxx_expectation() -> float:\n",
            "reference_code": (
                "def singlet_xxx_expectation() -> float:\n"
                "    import numpy as np\n"
                "    from qiskit.quantum_info import SparsePauliOp, Statevector\n"
                "    psi = Statevector([0.0, 1.0 / np.sqrt(2.0), -1.0 / np.sqrt(2.0), 0.0])\n"
                "    op = SparsePauliOp.from_list([('XX', 1.0), ('YY', 1.0), ('ZZ', 1.0)])\n"
                "    return float(psi.expectation_value(op).real)\n"
            ),
            "wrong_code": "def singlet_xxx_expectation() -> float:\n    return 1.0\n",
            "test_harness": "assert abs(singlet_xxx_expectation() - (-3.0)) < 1e-9\n",
        },
        {
            "slug": "q1_qiskit_deutsch_jozsa_xor_balanced",
            "domain": "qiskit2",
            "title": "Deutsch-Jozsa 2-input balanced parity oracle circuit yielding P(|00>) == 0",
            "prompt": "Write `dj_balanced_xor()` returning a 3-qubit Qiskit `QuantumCircuit` (inputs 0,1; phase ancilla 2 prepared in `|->`, oracle `f(x0,x1) = x0 ^ x1` via `cx(0,2); cx(1,2)`, final `H` on 0,1).\n```python\ndef dj_balanced_xor():\n",
            "reference_code": (
                "def dj_balanced_xor():\n"
                "    from qiskit import QuantumCircuit\n"
                "    dj = QuantumCircuit(3)\n"
                "    dj.x(2); dj.h(2)\n"
                "    dj.h([0, 1])\n"
                "    dj.cx(0, 2); dj.cx(1, 2)\n"
                "    dj.h([0, 1])\n"
                "    return dj\n"
            ),
            "wrong_code": "def dj_balanced_xor():\n    from qiskit import QuantumCircuit\n    dj = QuantumCircuit(3); dj.h([0, 1]); return dj\n",
            "test_harness": (
                "from qiskit.quantum_info import Statevector\n"
                "sv = Statevector.from_instruction(dj_balanced_xor())\n"
                "pd = sv.probabilities_dict()\n"
                "p00 = sum(v for k, v in pd.items() if k[1:] == '00')\n"
                "p11 = sum(v for k, v in pd.items() if k[1:] == '11')\n"
                "assert p00 < 1e-9 and abs(p11 - 1.0) < 1e-6\n"
            ),
        },
        {
            "slug": "q1_qiskit_xy_number_conserving_brick",
            "domain": "qiskit2",
            "title": "Particle-number-conserving 2-qubit XX+YY excitation-exchange gate",
            "prompt": "Write `xy_exchange_gate(theta: float)` returning a 2-qubit Qiskit `QuantumCircuit` implementing `exp(-i * (theta/2) * (X0*X1 + Y0*Y1))` using `rxx(theta, 0, 1)` and `ryy(theta, 0, 1)`.\n```python\ndef xy_exchange_gate(theta: float):\n",
            "reference_code": (
                "def xy_exchange_gate(theta: float):\n"
                "    from qiskit import QuantumCircuit\n"
                "    ex = QuantumCircuit(2)\n"
                "    ex.rxx(float(theta), 0, 1)\n"
                "    ex.ryy(float(theta), 0, 1)\n"
                "    return ex\n"
            ),
            "wrong_code": "def xy_exchange_gate(theta: float):\n    from qiskit import QuantumCircuit\n    ex = QuantumCircuit(2); ex.rxx(theta, 0, 1); return ex\n",
            "test_harness": (
                "import math, numpy as np\n"
                "from qiskit.quantum_info import Operator\n"
                "U = Operator(xy_exchange_gate(math.pi / 2.0)).data\n"
                "assert abs(U[0, 0] - 1.0) < 1e-9 and abs(U[3, 3] - 1.0) < 1e-9\n"
                "assert abs(abs(U[1, 2]) - 1.0) < 1e-9 and abs(U[1, 1]) < 1e-9\n"
            ),
        },
        {
            "slug": "q1_qiskit_coherent_teleportation_ptrace",
            "domain": "qiskit2",
            "title": "Coherent deferred-measurement quantum teleportation recovering arbitrary 1-qubit state",
            "prompt": "Write `coherent_teleport(theta: float, phi: float)` returning a 3-qubit Qiskit `QuantumCircuit` preparing `ry(theta); rz(phi)` on qubit 0, Bell pair on (1,2), Bell uncompute on (0,1), and coherent `cx(1,2); cz(0,2)` recovery onto qubit 2.\n```python\ndef coherent_teleport(theta: float, phi: float):\n",
            "reference_code": (
                "def coherent_teleport(theta: float, phi: float):\n"
                "    from qiskit import QuantumCircuit\n"
                "    tp = QuantumCircuit(3)\n"
                "    tp.ry(float(theta), 0)\n"
                "    tp.rz(float(phi), 0)\n"
                "    tp.h(1); tp.cx(1, 2)\n"
                "    tp.cx(0, 1); tp.h(0)\n"
                "    tp.cx(1, 2); tp.cz(0, 2)\n"
                "    return tp\n"
            ),
            "wrong_code": "def coherent_teleport(theta: float, phi: float):\n    from qiskit import QuantumCircuit\n    return QuantumCircuit(3)\n",
            "test_harness": (
                "import numpy as np\n"
                "from qiskit import QuantumCircuit\n"
                "from qiskit.quantum_info import DensityMatrix, Statevector, partial_trace\n"
                "sv3 = Statevector.from_instruction(coherent_teleport(0.9, -0.4))\n"
                "rho2 = partial_trace(sv3, [0, 1])\n"
                "ref1 = QuantumCircuit(1); ref1.ry(0.9, 0); ref1.rz(-0.4, 0)\n"
                "assert np.allclose(rho2.data, DensityMatrix.from_instruction(ref1).data, atol=1e-6)\n"
            ),
        },

        # ======================== DOMAIN 2: STIM 1.16 QEC (16 tasks) ========================
        {
            "slug": "q1_stim_phaseflip_rep3_syndrome",
            "domain": "stim_qec",
            "title": "3-qubit phase-flip repetition code X-basis stabilizer syndrome in Stim",
            "prompt": "Write `phaseflip_rep3_syndrome(z_fault_qubit: int) -> tuple[int, int]` using `stim.Circuit` encoding 3 cat/data qubits (0,1,2) in `|+++>`, applying `Z` on `z_fault_qubit` (`0,1,2` or `-1` for none), measuring `X0*X1` onto ancilla 3 and `X1*X2` onto ancilla 4, returning `(d0, d1)`.\n```python\ndef phaseflip_rep3_syndrome(z_fault_qubit: int) -> tuple[int, int]:\n",
            "reference_code": (
                "def phaseflip_rep3_syndrome(z_fault_qubit: int) -> tuple[int, int]:\n"
                "    import stim\n"
                "    c = stim.Circuit()\n"
                "    c.append('H', [0, 1, 2])\n"
                "    if z_fault_qubit in (0, 1, 2):\n"
                "        c.append('Z', [z_fault_qubit])\n"
                "    c.append('H', [3, 4])\n"
                "    c.append('CX', [3, 0, 3, 1, 4, 1, 4, 2])\n"
                "    c.append('H', [3, 4])\n"
                "    c.append('M', [3, 4])\n"
                "    out = c.compile_sampler().sample(shots=1)[0]\n"
                "    return (int(out[0]), int(out[1]))\n"
            ),
            "wrong_code": "def phaseflip_rep3_syndrome(z_fault_qubit: int) -> tuple[int, int]:\n    return (0, 0)\n",
            "test_harness": (
                "assert phaseflip_rep3_syndrome(-1) == (0, 0)\n"
                "assert phaseflip_rep3_syndrome(0) == (1, 0)\n"
                "assert phaseflip_rep3_syndrome(1) == (1, 1)\n"
                "assert phaseflip_rep3_syndrome(2) == (0, 1)\n"
            ),
        },
        {
            "slug": "q1_stim_2round_timelike_detector",
            "domain": "stim_qec",
            "title": "2-round Stim repetition memory with time-difference DETECTOR and OBSERVABLE_INCLUDE",
            "prompt": "Write `build_2round_rep3_memory(p_err: float)` returning a `stim.Circuit` on data 0,1,2 and ancillas 3,4 performing 2 rounds of Z-parity checks (`MR 3 4` each round), time-difference `DETECTOR`s between rounds, final data `M 0 1 2`, space-time `DETECTOR`s, and `OBSERVABLE_INCLUDE(0) rec[-1]`.\n```python\ndef build_2round_rep3_memory(p_err: float):\n",
            "reference_code": (
                "def build_2round_rep3_memory(p_err: float):\n"
                "    import stim\n"
                "    p = float(p_err)\n"
                "    return stim.Circuit(f'''\n"
                "        R 0 1 2 3 4\n"
                "        X_ERROR({p}) 0 1 2\n"
                "        CX 0 3 1 3 1 4 2 4\n"
                "        MR 3 4\n"
                "        DETECTOR rec[-2]\n"
                "        DETECTOR rec[-1]\n"
                "        X_ERROR({p}) 0 1 2\n"
                "        CX 0 3 1 3 1 4 2 4\n"
                "        MR 3 4\n"
                "        DETECTOR rec[-2] rec[-4]\n"
                "        DETECTOR rec[-1] rec[-3]\n"
                "        M 0 1 2\n"
                "        DETECTOR rec[-3] rec[-2] rec[-5]\n"
                "        DETECTOR rec[-2] rec[-1] rec[-4]\n"
                "        OBSERVABLE_INCLUDE(0) rec[-1]\n"
                "    ''')\n"
            ),
            "wrong_code": "def build_2round_rep3_memory(p_err: float):\n    import stim\n    return stim.Circuit('M 0 1 2')\n",
            "test_harness": (
                "c0 = build_2round_rep3_memory(0.0)\n"
                "assert c0.num_detectors == 6 and c0.num_observables == 1\n"
                "dets, obs = c0.compile_detector_sampler().sample(shots=64, separate_observables=True)\n"
                "assert int(dets.sum()) == 0 and int(obs.sum()) == 0\n"
                "dem = build_2round_rep3_memory(0.02).detector_error_model()\n"
                "assert len(dem) >= 4\n"
            ),
        },
        {
            "slug": "q1_stim_422_error_detecting_code",
            "domain": "stim_qec",
            "title": "[[4, 2, 2]] stabilizer code detecting single X and Z faults in Stim",
            "prompt": "Write `check_422_detection(pauli: str, target_q: int) -> tuple[int, int]` preparing `(|0000> + |1111>)/sqrt(2)` on qubits 0..3, injecting `pauli in {'I','X','Z'}` on `target_q`, measuring `XXXX` (ancilla 4) and `ZZZZ` (ancilla 5), returning `(s_x, s_z)`.\n```python\ndef check_422_detection(pauli: str, target_q: int) -> tuple[int, int]:\n",
            "reference_code": (
                "def check_422_detection(pauli: str, target_q: int) -> tuple[int, int]:\n"
                "    import stim\n"
                "    c = stim.Circuit()\n"
                "    c.append('H', [0])\n"
                "    c.append('CX', [0, 1, 1, 2, 2, 3])\n"
                "    if pauli in ('X', 'Z', 'Y'):\n"
                "        c.append(pauli, [target_q])\n"
                "    c.append('H', [4])\n"
                "    for q in range(4):\n"
                "        c.append('CX', [4, q])\n"
                "    c.append('H', [4])\n"
                "    for q in range(4):\n"
                "        c.append('CX', [q, 5])\n"
                "    c.append('M', [4, 5])\n"
                "    r = c.compile_sampler().sample(shots=1)[0]\n"
                "    return (int(r[0]), int(r[1]))\n"
            ),
            "wrong_code": "def check_422_detection(pauli: str, target_q: int) -> tuple[int, int]:\n    return (0, 0)\n",
            "test_harness": (
                "assert check_422_detection('I', 0) == (0, 0)\n"
                "assert check_422_detection('X', 2) == (0, 1)\n"
                "assert check_422_detection('Z', 3) == (1, 0)\n"
                "assert check_422_detection('Y', 1) == (1, 1)\n"
            ),
        },
        {
            "slug": "q1_stim_513_perfect_code_commutation",
            "domain": "stim_qec",
            "title": "Verify [[5, 1, 3]] Laflamme perfect code stabilizer commutation & distance-3 detection via Stim",
            "prompt": "Write `five_qubit_code_syndromes(pauli_err: str) -> tuple[int, int, int, int]` using `stim.PauliString` for the 4 cyclic generators `['XZZXI', 'IXZZX', 'XIXZZ', 'ZXIXZ']` and returning the 4-bit anticommutation syndrome `(0 or 1)` against a 5-qubit `pauli_err` string (e.g. `'IIXII'`).\n```python\ndef five_qubit_code_syndromes(pauli_err: str) -> tuple[int, int, int, int]:\n",
            "reference_code": (
                "def five_qubit_code_syndromes(pauli_err: str) -> tuple[int, int, int, int]:\n"
                "    import stim\n"
                "    gens = [stim.PauliString(g) for g in ('XZZXI', 'IXZZX', 'XIXZZ', 'ZXIXZ')]\n"
                "    err = stim.PauliString(pauli_err)\n"
                "    return tuple(0 if g.commutes(err) else 1 for g in gens)\n"
            ),
            "wrong_code": "def five_qubit_code_syndromes(pauli_err: str) -> tuple[int, int, int, int]:\n    return (0, 0, 0, 0)\n",
            "test_harness": (
                "assert five_qubit_code_syndromes('IIIII') == (0, 0, 0, 0)\n"
                "seen = set()\n"
                "for q in range(5):\n"
                "    for p in ('X', 'Y', 'Z'):\n"
                "        s = ['I']*5; s[q] = p\n"
                "        syn = five_qubit_code_syndromes(''.join(s))\n"
                "        assert syn != (0, 0, 0, 0)\n"
                "        seen.add(syn)\n"
                "assert len(seen) == 15\n"
            ),
        },
        {
            "slug": "q1_stim_steane7_css_syndrome",
            "domain": "stim_qec",
            "title": "Steane [[7, 1, 3]] CSS code distinct 1-qubit X/Y/Z syndromes via Stim PauliString",
            "prompt": "Write `steane7_css_syndrome(err_str: str) -> tuple[tuple[int, int, int], tuple[int, int, int]]` returning `(x_checks_syndrome, z_checks_syndrome)` for the Hamming `[7,4,3]` parity supports `{0,2,4,6}`, `{1,2,5,6}`, `{3,4,5,6}` using `stim.PauliString`.\n```python\ndef steane7_css_syndrome(err_str: str) -> tuple[tuple[int, int, int], tuple[int, int, int]]:\n",
            "reference_code": (
                "def steane7_css_syndrome(err_str: str) -> tuple[tuple[int, int, int], tuple[int, int, int]]:\n"
                "    import stim\n"
                "    supports = [(0, 2, 4, 6), (1, 2, 5, 6), (3, 4, 5, 6)]\n"
                "    err = stim.PauliString(err_str)\n"
                "    sx, sz = [], []\n"
                "    for sup in supports:\n"
                "        gx = stim.PauliString(7); gz = stim.PauliString(7)\n"
                "        for idx in sup:\n"
                "            gx[idx] = 'X'; gz[idx] = 'Z'\n"
                "        sx.append(0 if gx.commutes(err) else 1)\n"
                "        sz.append(0 if gz.commutes(err) else 1)\n"
                "    return (tuple(sx), tuple(sz))\n"
            ),
            "wrong_code": "def steane7_css_syndrome(err_str: str):\n    return ((0,0,0), (0,0,0))\n",
            "test_harness": (
                "for q in range(7):\n"
                "    s_x = ['I']*7; s_x[q] = 'X'\n"
                "    sx, sz = steane7_css_syndrome(''.join(s_x))\n"
                "    assert sx == (0, 0, 0) and (sz[0] + 2*sz[1] + 4*sz[2]) == (q + 1)\n"
            ),
        },
        {
            "slug": "q1_stim_shor9_code_tableau",
            "domain": "stim_qec",
            "title": "Shor [[9, 1, 3]] logical |0_L> stabilizer expectations via Stim TableauSimulator",
            "prompt": "Write `prepare_shor9_zero_sim()` returning a `stim.TableauSimulator` initialized to the 9-qubit Shor `[[9, 1, 3]]` logical `|0_L> = (|000>+|111>)^(x3)/2sqrt(2)` state (blocks `(0,1,2)`, `(3,4,5)`, `(6,7,8)`).\n```python\ndef prepare_shor9_zero_sim():\n",
            "reference_code": (
                "def prepare_shor9_zero_sim():\n"
                "    import stim\n"
                "    sim = stim.TableauSimulator()\n"
                "    for lead in (0, 3, 6):\n"
                "        sim.h(lead)\n"
                "        sim.cx(lead, lead + 1)\n"
                "        sim.cx(lead, lead + 2)\n"
                "    return sim\n"
            ),
            "wrong_code": "def prepare_shor9_zero_sim():\n    import stim\n    return stim.TableauSimulator()\n",
            "test_harness": (
                "import stim\n"
                "sim = prepare_shor9_zero_sim()\n"
                "for stab in ('ZZIIIIIII', 'IZZIIIIII', 'IIIZZIIII', 'IIIIZZIII', 'IIIIIIZZI', 'IIIIIIIZZ', 'XXXXXXIII', 'IIIXXXXXX', 'XXXXXXXXX'):\n"
                "    assert sim.peek_observable_expectation(stim.PauliString(stab)) == 1\n"
            ),
        },
        {
            "slug": "q1_stim_dem_error_count",
            "domain": "stim_qec",
            "title": "Extract DetectorErrorModel error-instruction count from noisy Stim circuit",
            "prompt": "Write `count_dem_errors(p: float) -> int` building a 3-qubit Z-syndrome Stim circuit with `X_ERROR(p) 0 1 2`, ancilla checks `CX 0 3 1 3 1 4 2 4`, `M 3 4`, `DETECTOR rec[-2]`, `DETECTOR rec[-1]`, and returning the number of `'error'` instructions in `detector_error_model()`.\n```python\ndef count_dem_errors(p: float) -> int:\n",
            "reference_code": (
                "def count_dem_errors(p: float) -> int:\n"
                "    import stim\n"
                "    c = stim.Circuit(f'''\n"
                "        X_ERROR({float(p)}) 0 1 2\n"
                "        CX 0 3 1 3 1 4 2 4\n"
                "        M 3 4\n"
                "        DETECTOR rec[-2]\n"
                "        DETECTOR rec[-1]\n"
                "    ''')\n"
                "    dem = c.detector_error_model()\n"
                "    return sum(1 for inst in dem if inst.type == 'error')\n"
            ),
            "wrong_code": "def count_dem_errors(p: float) -> int:\n    return 0\n",
            "test_harness": "assert count_dem_errors(0.01) == 3\n",
        },
        {
            "slug": "q1_stim_tableau_cz_conjugation",
            "domain": "stim_qec",
            "title": "Compute Clifford conjugation T * P * T^-1 of X0 under CZ via stim.Tableau",
            "prompt": "Write `conjugate_x0_by_cz() -> str` using `stim.Circuit('CZ 0 1').to_tableau()` to conjugate `stim.PauliString('XI')` and return its string representation (`'+XZ'`).\n```python\ndef conjugate_x0_by_cz() -> str:\n",
            "reference_code": (
                "def conjugate_x0_by_cz() -> str:\n"
                "    import stim\n"
                "    tab = stim.Circuit('CZ 0 1').to_tableau()\n"
                "    out = tab(stim.PauliString('XI'))\n"
                "    return str(out)\n"
            ),
            "wrong_code": "def conjugate_x0_by_cz() -> str:\n    return '+XI'\n",
            "test_harness": "assert conjugate_x0_by_cz() == '+XZ'\n",
        },
        {
            "slug": "q1_stim_biased_cat_pauli_channel",
            "domain": "stim_qec",
            "title": "Simulate biased cat-qubit PAULI_CHANNEL_1(px, 0, pz) logical X-basis survival in Stim",
            "prompt": "Write `cat_majority_phaseflip_rate(pz: float, shots: int = 4096) -> float` encoding `|+_L> = |+++>` in `stim.Circuit`, applying `PAULI_CHANNEL_1(0.0, 0.0, pz) 0 1 2`, measuring in the X basis (`MX 0 1 2`), and returning the majority-vote logical error rate (`sum(m) >= 2`, seeded with `seed=17`).\n```python\ndef cat_majority_phaseflip_rate(pz: float, shots: int = 4096) -> float:\n",
            "reference_code": (
                "def cat_majority_phaseflip_rate(pz: float, shots: int = 4096) -> float:\n"
                "    import stim\n"
                "    c = stim.Circuit(f'''\n"
                "        RX 0 1 2\n"
                "        PAULI_CHANNEL_1(0, 0, {float(pz)}) 0 1 2\n"
                "        MX 0 1 2\n"
                "    ''')\n"
                "    s = c.compile_sampler(seed=17).sample(shots=shots)\n"
                "    logical_flips = (s.sum(axis=1) >= 2)\n"
                "    return float(logical_flips.mean())\n"
            ),
            "wrong_code": "def cat_majority_phaseflip_rate(pz: float, shots: int = 4096) -> float:\n    return float(pz)\n",
            "test_harness": (
                "p = 0.05\n"
                "theory = 3 * (p**2) * (1 - p) + p**3\n"
                "emp = cat_majority_phaseflip_rate(p, 8192)\n"
                "assert abs(emp - theory) < 0.008\n"
            ),
        },
        {
            "slug": "q1_stim_meas_fault_timelike_pair",
            "domain": "stim_qec",
            "title": "Verify single measurement error triggers exactly 2 consecutive time-step detectors in Stim",
            "prompt": "Write `meas_fault_detector_pattern() -> tuple[int, int, int]` running a 3-round 2-data-qubit parity check on ancilla 2 (`CX 0 2 1 2; MR 2` repeated 3 times) with a deterministic `X_ERROR(1.0) 2` injected right before round-1 `MR 2`, and returning the 3 detector bits `(d0, d1, d2)` (`d0=rec[-3]`, `d1=rec[-2]^rec[-3]`, `d2=rec[-1]^rec[-2]`).\n```python\ndef meas_fault_detector_pattern() -> tuple[int, int, int]:\n",
            "reference_code": (
                "def meas_fault_detector_pattern() -> tuple[int, int, int]:\n"
                "    import stim\n"
                "    c = stim.Circuit('''\n"
                "        CX 0 2 1 2\n"
                "        X_ERROR(1.0) 2\n"
                "        MR 2\n"
                "        CX 0 2 1 2\n"
                "        MR 2\n"
                "        CX 0 2 1 2\n"
                "        MR 2\n"
                "        DETECTOR rec[-3]\n"
                "        DETECTOR rec[-2] rec[-3]\n"
                "        DETECTOR rec[-1] rec[-2]\n"
                "    ''')\n"
                "    d = c.compile_detector_sampler().sample(shots=1)[0]\n"
                "    return (int(d[0]), int(d[1]), int(d[2]))\n"
            ),
            "wrong_code": "def meas_fault_detector_pattern() -> tuple[int, int, int]:\n    return (1, 0, 0)\n",
            "test_harness": "assert meas_fault_detector_pattern() == (1, 1, 0)\n",
        },
        {
            "slug": "q1_stim_delayed_mbu_clifford_gadget",
            "domain": "stim_qec",
            "title": "Verify Clifford MBU uncomputation with classically-controlled Z phaseup in Stim",
            "prompt": "Write `stim_mbu_uncompute_check() -> int` preparing `|+>` on address qubit 0, copying `CX 0 1` onto target qubit 1, measuring target 1 in X basis (`MX 1`), applying classically controlled `CX rec[-1] ...`? (in Stim: `CZ rec[-1] 0` phaseup!), and measuring `MX 0` with `DETECTOR rec[-1]` (must return 0 defects across 256 shots).\n```python\ndef stim_mbu_uncompute_check() -> int:\n",
            "reference_code": (
                "def stim_mbu_uncompute_check() -> int:\n"
                "    import stim\n"
                "    c = stim.Circuit('''\n"
                "        RX 0\n"
                "        CX 0 1\n"
                "        MX 1\n"
                "        CZ rec[-1] 0\n"
                "        MX 0\n"
                "        DETECTOR rec[-1]\n"
                "    ''')\n"
                "    return int(c.compile_detector_sampler(seed=3).sample(shots=256).sum())\n"
            ),
            "wrong_code": "def stim_mbu_uncompute_check() -> int:\n    import stim\n    c = stim.Circuit('RX 0\\nCX 0 1\\nMX 1\\nMX 0\\nDETECTOR rec[-1]')\n    return int(c.compile_detector_sampler(seed=3).sample(shots=256).sum())\n",
            "test_harness": "assert stim_mbu_uncompute_check() == 0\n",
        },
        {
            "slug": "q1_stim_entanglement_swapping",
            "domain": "stim_qec",
            "title": "Entanglement swapping across two Bell pairs (0,1) and (2,3) in Stim",
            "prompt": "Write `stim_bell_swap_corr() -> int` preparing Bell pairs `(0,1)` and `(2,3)`, performing Bell measurement on `(1,2)` (`CX 1 2; H 1; M 1 2`), applying Pauli corrections `CZ rec[-2] 3` and `CX rec[-1] 3`, and verifying `MXX 0 3` + `MZZ 0 3` have 0 parity errors over 128 shots.\n```python\ndef stim_bell_swap_corr() -> int:\n",
            "reference_code": (
                "def stim_bell_swap_corr() -> int:\n"
                "    import stim\n"
                "    c = stim.Circuit('''\n"
                "        H 0 2\n"
                "        CX 0 1 2 3\n"
                "        CX 1 2\n"
                "        H 1\n"
                "        M 1 2\n"
                "        CZ rec[-2] 3\n"
                "        CX rec[-1] 3\n"
                "        MXX 0 3\n"
                "        MZZ 0 3\n"
                "        DETECTOR rec[-2]\n"
                "        DETECTOR rec[-1]\n"
                "    ''')\n"
                "    return int(c.compile_detector_sampler(seed=9).sample(shots=128).sum())\n"
            ),
            "wrong_code": "def stim_bell_swap_corr() -> int:\n    return 64\n",
            "test_harness": "assert stim_bell_swap_corr() == 0\n",
        },
        {
            "slug": "q1_stim_2x2_plaquette_commutation",
            "domain": "stim_qec",
            "title": "2-round commuting 4-qubit XXXX and ZZZZ plaquette check in Stim",
            "prompt": "Write `plaquette_2round_defects() -> int` running 2 noiseless QEC rounds measuring `X0*X1*X2*X3` (via ancilla 4) and `Z0*Z1*Z2*Z3` (via ancilla 5) with time-difference `DETECTOR`s between round 1 and round 2, returning total detector events over 128 shots (must be 0).\n```python\ndef plaquette_2round_defects() -> int:\n",
            "reference_code": (
                "def plaquette_2round_defects() -> int:\n"
                "    import stim\n"
                "    c = stim.Circuit('''\n"
                "        H 4\n"
                "        CX 4 0 4 1 4 2 4 3\n"
                "        H 4\n"
                "        CX 0 5 1 5 2 5 3 5\n"
                "        MR 4 5\n"
                "        H 4\n"
                "        CX 4 0 4 1 4 2 4 3\n"
                "        H 4\n"
                "        CX 0 5 1 5 2 5 3 5\n"
                "        MR 4 5\n"
                "        DETECTOR rec[-2] rec[-4]\n"
                "        DETECTOR rec[-1] rec[-3]\n"
                "    ''')\n"
                "    return int(c.compile_detector_sampler(seed=5).sample(shots=128).sum())\n"
            ),
            "wrong_code": "def plaquette_2round_defects() -> int:\n    return 32\n",
            "test_harness": "assert plaquette_2round_defects() == 0\n",
        },
        {
            "slug": "q1_stim_hook_error_weight",
            "domain": "stim_qec",
            "title": "Measure data hook-error weight from mid-syndrome ancilla fault via Stim Tableau",
            "prompt": "Write `ancilla_hook_data_weight() -> int` propagating an `X` fault on X-syndrome ancilla 4 placed *after* `CX 4 0; CX 4 1` and *before* `CX 4 2; CX 4 3` through the remaining `CX 4 2; CX 4 3` gates via `stim.Circuit('CX 4 2 4 3').to_tableau()`, returning the Pauli weight restricted to data qubits `0..3`.\n```python\ndef ancilla_hook_data_weight() -> int:\n",
            "reference_code": (
                "def ancilla_hook_data_weight() -> int:\n"
                "    import stim\n"
                "    tab = stim.Circuit('CX 4 2 4 3').to_tableau()\n"
                "    prop = tab(stim.PauliString('IIIIX'))\n"
                "    return sum(1 for q in range(4) if prop[q] != 0)\n"
            ),
            "wrong_code": "def ancilla_hook_data_weight() -> int:\n    return 1\n",
            "test_harness": "assert ancilla_hook_data_weight() == 2\n",
        },
        {
            "slug": "q1_stim_transversal_cnot_rep3",
            "domain": "stim_qec",
            "title": "Transversal logical CNOT between two 3-qubit repetition code blocks in Stim",
            "prompt": "Write `transversal_rep3_cnot(ctrl_bit: int, targ_bit: int) -> tuple[int, int]` encoding `ctrl_bit` on `(0,1,2)` and `targ_bit` on `(3,4,5)` (`X 0 1 2` if 1), applying transversal `CX 0 3 1 4 2 5`, verifying internal Z-stabilizers `(0^1, 1^2, 3^4, 4^5)` are 0, and returning decoded logical `(c_out, t_out)`.\n```python\ndef transversal_rep3_cnot(ctrl_bit: int, targ_bit: int) -> tuple[int, int]:\n",
            "reference_code": (
                "def transversal_rep3_cnot(ctrl_bit: int, targ_bit: int) -> tuple[int, int]:\n"
                "    import stim\n"
                "    c = stim.Circuit()\n"
                "    if ctrl_bit:\n"
                "        c.append('X', [0, 1, 2])\n"
                "    if targ_bit:\n"
                "        c.append('X', [3, 4, 5])\n"
                "    c.append('CX', [0, 3, 1, 4, 2, 5])\n"
                "    c.append('M', [0, 1, 2, 3, 4, 5])\n"
                "    m = [int(x) for x in c.compile_sampler().sample(shots=1)[0]]\n"
                "    assert (m[0] ^ m[1]) == 0 and (m[1] ^ m[2]) == 0\n"
                "    assert (m[3] ^ m[4]) == 0 and (m[4] ^ m[5]) == 0\n"
                "    return (m[0], m[3])\n"
            ),
            "wrong_code": "def transversal_rep3_cnot(ctrl_bit: int, targ_bit: int) -> tuple[int, int]:\n    return (ctrl_bit, targ_bit)\n",
            "test_harness": (
                "for cb in (0, 1):\n"
                "    for tb in (0, 1):\n"
                "        assert transversal_rep3_cnot(cb, tb) == (cb, cb ^ tb)\n"
            ),
        },
        {
            "slug": "q1_stim_graph_stabilizer_rank",
            "domain": "stim_qec",
            "title": "Construct canonical 3-qubit ring graph-state Tableau in Stim",
            "prompt": "Write `ring3_graph_expectations() -> tuple[int, int, int]` preparing the 3-qubit triangle graph state (`H 0 1 2; CZ 0 1 1 2 2 0`) in `stim.TableauSimulator` and returning `<X0 Z1 Z2>, <Z0 X1 Z2>, <Z0 Z1 X2>`.\n```python\ndef ring3_graph_expectations() -> tuple[int, int, int]:\n",
            "reference_code": (
                "def ring3_graph_expectations() -> tuple[int, int, int]:\n"
                "    import stim\n"
                "    sim = stim.TableauSimulator()\n"
                "    sim.h(0); sim.h(1); sim.h(2)\n"
                "    sim.cz(0, 1); sim.cz(1, 2); sim.cz(2, 0)\n"
                "    return tuple(int(sim.peek_observable_expectation(stim.PauliString(s))) for s in ('XZZ', 'ZXZ', 'ZZX'))\n"
            ),
            "wrong_code": "def ring3_graph_expectations() -> tuple[int, int, int]:\n    return (0, 0, 0)\n",
            "test_harness": "assert ring3_graph_expectations() == (1, 1, 1)\n",
        },

        # ======================== DOMAIN 3: QUTIP 5.3 (16 tasks) ========================
        {
            "slug": "q1_qutip_two_photon_cat_parity_conservation",
            "domain": "qutip5",
            "title": "Two-photon cat dissipation D[a^2 - alpha^2] preserving photon-number parity in QuTiP 5",
            "prompt": "Write `evolve_two_photon_cat_parity(alpha: float, t_end: float) -> float` evolving initial state `|0>` under `H = 0` and collapse operator `L = a*a - alpha**2 * I` in Fock dimension `N = 20` using `qutip.mesolve`, returning final even-parity expectation `<(-1)^(a^dag a)>` (must stay `+1.0`).\n```python\ndef evolve_two_photon_cat_parity(alpha: float, t_end: float) -> float:\n",
            "reference_code": (
                "def evolve_two_photon_cat_parity(alpha: float, t_end: float) -> float:\n"
                "    import numpy as np\n"
                "    import qutip as qt\n"
                "    n_dim = 20\n"
                "    a = qt.destroy(n_dim)\n"
                "    c_op = a * a - (float(alpha) ** 2) * qt.qeye(n_dim)\n"
                "    parity = (1j * np.pi * a.dag() * a).expm()\n"
                "    res = qt.mesolve(qt.qzero(n_dim), qt.basis(n_dim, 0), [0.0, float(t_end)], [c_op])\n"
                "    return float(qt.expect(parity, res.states[-1]).real)\n"
            ),
            "wrong_code": "def evolve_two_photon_cat_parity(alpha: float, t_end: float) -> float:\n    return 0.0\n",
            "test_harness": "assert abs(evolve_two_photon_cat_parity(1.4, 2.0) - 1.0) < 1e-5\n",
        },
        {
            "slug": "q1_qutip_even_odd_cat_photon_number",
            "domain": "qutip5",
            "title": "Even vs odd coherent cat states orthogonality and <n> = |alpha|^2 tanh(|alpha|^2) in QuTiP",
            "prompt": "Write `even_cat_mean_photons(alpha: float, n_dim: int = 32) -> tuple[float, float]` constructing normalized even/odd cat states `(|alpha> +/- |-alpha>).unit()` in `qutip` and returning `(abs_inner_product, even_mean_photons)`.\n```python\ndef even_cat_mean_photons(alpha: float, n_dim: int = 32) -> tuple[float, float]:\n",
            "reference_code": (
                "def even_cat_mean_photons(alpha: float, n_dim: int = 32) -> tuple[float, float]:\n"
                "    import qutip as qt\n"
                "    cp = qt.coherent(n_dim, float(alpha))\n"
                "    cm = qt.coherent(n_dim, -float(alpha))\n"
                "    cat_e = (cp + cm).unit()\n"
                "    cat_o = (cp - cm).unit()\n"
                "    n_op = qt.num(n_dim)\n"
                "    return (float(abs(cat_e.overlap(cat_o))), float(qt.expect(n_op, cat_e).real))\n"
            ),
            "wrong_code": "def even_cat_mean_photons(alpha: float, n_dim: int = 32):\n    return (1.0, 0.0)\n",
            "test_harness": (
                "import math\n"
                "ov, nbar = even_cat_mean_photons(1.5, 36)\n"
                "assert ov < 1e-12\n"
                "assert abs(nbar - (2.25 * math.tanh(2.25))) < 1e-6\n"
            ),
        },
        {
            "slug": "q1_qutip_cat_single_photon_loss_phaseflip",
            "domain": "qutip5",
            "title": "Single-photon loss jump `a` maps even cat state to odd cat state (cat phase flip)",
            "prompt": "Write `photon_loss_cat_flip_fidelity(alpha: float, n_dim: int = 32) -> float` applying `(a * cat_even).unit()` in `qutip` and returning `qt.fidelity` against `cat_odd`.\n```python\ndef photon_loss_cat_flip_fidelity(alpha: float, n_dim: int = 32) -> float:\n",
            "reference_code": (
                "def photon_loss_cat_flip_fidelity(alpha: float, n_dim: int = 32) -> float:\n"
                "    import qutip as qt\n"
                "    a = qt.destroy(n_dim)\n"
                "    cp = qt.coherent(n_dim, float(alpha))\n"
                "    cm = qt.coherent(n_dim, -float(alpha))\n"
                "    cat_e = (cp + cm).unit()\n"
                "    cat_o = (cp - cm).unit()\n"
                "    jumped = (a * cat_e).unit()\n"
                "    return float(qt.fidelity(jumped, cat_o))\n"
            ),
            "wrong_code": "def photon_loss_cat_flip_fidelity(alpha: float, n_dim: int = 32) -> float:\n    return 0.0\n",
            "test_harness": "assert abs(photon_loss_cat_flip_fidelity(1.8, 36) - 1.0) < 1e-6\n",
        },
        {
            "slug": "q1_qutip_gad_kraus_completeness",
            "domain": "qutip5",
            "title": "Generalized amplitude damping Kraus completeness and CPTP trace preservation in QuTiP",
            "prompt": "Write `apply_gad_channel(rho, p_th: float, gamma: float)` applying the 4 generalized amplitude-damping Kraus operators (`p_th in [0,1]`, `gamma in [0,1]`) to a 1-qubit `Qobj` density matrix and verifying `sum(K.dag()*K) == I`.\n```python\ndef apply_gad_channel(rho, p_th: float, gamma: float):\n",
            "reference_code": (
                "def apply_gad_channel(rho, p_th: float, gamma: float):\n"
                "    import math\n"
                "    import qutip as qt\n"
                "    p, g = float(p_th), float(gamma)\n"
                "    k0 = math.sqrt(p) * qt.Qobj([[1.0, 0.0], [0.0, math.sqrt(1.0 - g)]])\n"
                "    k1 = math.sqrt(p) * qt.Qobj([[0.0, math.sqrt(g)], [0.0, 0.0]])\n"
                "    k2 = math.sqrt(1.0 - p) * qt.Qobj([[math.sqrt(1.0 - g), 0.0], [0.0, 1.0]])\n"
                "    k3 = math.sqrt(1.0 - p) * qt.Qobj([[0.0, 0.0], [math.sqrt(g), 0.0]])\n"
                "    ks = (k0, k1, k2, k3)\n"
                "    comp = sum((k.dag() * k for k in ks), qt.qzero(2))\n"
                "    assert (comp - qt.qeye(2)).norm() < 1e-9\n"
                "    return sum((k * rho * k.dag() for k in ks), qt.qzero(2))\n"
            ),
            "wrong_code": "def apply_gad_channel(rho, p_th: float, gamma: float):\n    return 0.5 * rho\n",
            "test_harness": (
                "import qutip as qt\n"
                "r_in = qt.ket2dm((qt.basis(2, 0) + 1j * qt.basis(2, 1)).unit())\n"
                "r_out = apply_gad_channel(r_in, 0.7, 1.0)\n"
                "assert abs(r_out.tr() - 1.0) < 1e-9 and r_out.isherm\n"
                "assert abs(float(r_out.full()[0, 0].real) - 0.7) < 1e-9\n"
            ),
        },
        {
            "slug": "q1_qutip_choi_cp_positivity_audit",
            "domain": "qutip5",
            "title": "Distinguish completely positive channel from transpose map via Choi eigenvalues in QuTiP",
            "prompt": "Write `choi_min_eigenvalue(map_fn) -> float` constructing the unnormalized 2-qubit Choi matrix `sum_{i,j=0}^1 |i><j| x map_fn(|i><j|)` in `qutip` for a 1-qubit linear map `map_fn(Qobj) -> Qobj` and returning its minimum eigenvalue.\n```python\ndef choi_min_eigenvalue(map_fn) -> float:\n",
            "reference_code": (
                "def choi_min_eigenvalue(map_fn) -> float:\n"
                "    import qutip as qt\n"
                "    choi = qt.tensor(qt.qzero(2), qt.qzero(2))\n"
                "    for i in range(2):\n"
                "        for j in range(2):\n"
                "            e_ij = qt.basis(2, i) * qt.basis(2, j).dag()\n"
                "            choi = choi + qt.tensor(e_ij, map_fn(e_ij))\n"
                "    return float(min(choi.eigenenergies()))\n"
            ),
            "wrong_code": "def choi_min_eigenvalue(map_fn) -> float:\n    return 1.0\n",
            "test_harness": (
                "assert choi_min_eigenvalue(lambda x: x) >= -1e-12\n"
                "assert abs(choi_min_eigenvalue(lambda x: x.trans()) - (-1.0)) < 1e-9\n"
            ),
        },
        {
            "slug": "q1_qutip_jaynes_cummings_rabi",
            "domain": "qutip5",
            "title": "Jaynes-Cummings vacuum Rabi pi-pulse |e,0> -> |g,1> transfer in QuTiP",
            "prompt": "Write `jc_vacuum_pi_transfer(g: float) -> float` solving `H = g * (a^dag * sigma_- + a * sigma_+)` in `qutip.sesolve` (`N_cav=4`, qubit `|e>=basis(2,0), |g>=basis(2,1)`) from `|e,0>` to `t = pi / (2*g)`, returning population `|<g,1|psi(t)>|^2`.\n```python\ndef jc_vacuum_pi_transfer(g: float) -> float:\n",
            "reference_code": (
                "def jc_vacuum_pi_transfer(g: float) -> float:\n"
                "    import math\n"
                "    import qutip as qt\n"
                "    sm = qt.tensor(qt.basis(2, 1) * qt.basis(2, 0).dag(), qt.qeye(4))\n"
                "    a = qt.tensor(qt.qeye(2), qt.destroy(4))\n"
                "    H = float(g) * (a.dag() * sm + a * sm.dag())\n"
                "    psi0 = qt.tensor(qt.basis(2, 0), qt.basis(4, 0))\n"
                "    target = qt.tensor(qt.basis(2, 1), qt.basis(4, 1))\n"
                "    res = qt.sesolve(H, psi0, [0.0, math.pi / (2.0 * float(g))])\n"
                "    return float(abs(target.overlap(res.states[-1])) ** 2)\n"
            ),
            "wrong_code": "def jc_vacuum_pi_transfer(g: float) -> float:\n    return 0.0\n",
            "test_harness": "assert abs(jc_vacuum_pi_transfer(1.3) - 1.0) < 1e-5\n",
        },
        {
            "slug": "q1_qutip_coherent_overlap_fidelity",
            "domain": "qutip5",
            "title": "Fock-space coherent-state fidelity exp(-|alpha - beta|^2 / 2) in QuTiP",
            "prompt": "Write `coherent_state_fidelity(alpha: complex, beta: complex, n_dim: int = 36) -> float` returning `qutip.fidelity` between `coherent(n_dim, alpha)` and `coherent(n_dim, beta)`.\n```python\ndef coherent_state_fidelity(alpha: complex, beta: complex, n_dim: int = 36) -> float:\n",
            "reference_code": (
                "def coherent_state_fidelity(alpha: complex, beta: complex, n_dim: int = 36) -> float:\n"
                "    import qutip as qt\n"
                "    ca = qt.coherent(n_dim, complex(alpha))\n"
                "    cb = qt.coherent(n_dim, complex(beta))\n"
                "    return float(qt.fidelity(ca, cb))\n"
            ),
            "wrong_code": "def coherent_state_fidelity(alpha: complex, beta: complex, n_dim: int = 36) -> float:\n    return 1.0\n",
            "test_harness": (
                "import math\n"
                "f = coherent_state_fidelity(1.1 + 0.3j, -0.4 + 0.8j, 40)\n"
                "exact = math.exp(-0.5 * abs((1.1 + 0.3j) - (-0.4 + 0.8j))**2)\n"
                "assert abs(f - exact) < 1e-6\n"
            ),
        },
        {
            "slug": "q1_qutip_kerr_cat_degeneracy",
            "domain": "qutip5",
            "title": "Kerr-cat Hamiltonian H = -K a^dag^2 a^2 + eps_2 (a^dag^2 + a^2) ground-manifold splitting",
            "prompt": "Write `kerr_cat_ground_splitting(k_nl: float, eps2: float, n_dim: int = 24) -> float` building `H = -(-K * (a^dag)^2 a^2 + eps_2 * ((a^dag)^2 + a^2))` -> positive semi-definite form `K * (a.dag()**2 - alpha**2) * (a**2 - alpha**2)` (`alpha**2 = eps2 / k_nl`) in `qutip` and returning `E_1 - E_0`.\n```python\ndef kerr_cat_ground_splitting(k_nl: float, eps2: float, n_dim: int = 24) -> float:\n",
            "reference_code": (
                "def kerr_cat_ground_splitting(k_nl: float, eps2: float, n_dim: int = 24) -> float:\n"
                "    import qutip as qt\n"
                "    a = qt.destroy(n_dim)\n"
                "    alpha_sq = float(eps2) / float(k_nl)\n"
                "    diff = a * a - alpha_sq * qt.qeye(n_dim)\n"
                "    H = float(k_nl) * diff.dag() * diff\n"
                "    ev = H.eigenenergies()\n"
                "    return float(ev[1] - ev[0])\n"
            ),
            "wrong_code": "def kerr_cat_ground_splitting(k_nl: float, eps2: float, n_dim: int = 24) -> float:\n    return 1.0\n",
            "test_harness": "assert kerr_cat_ground_splitting(1.0, 2.5, 28) < 1e-7\n",
        },
        {
            "slug": "q1_qutip_werner_ppt_negativity",
            "domain": "qutip5",
            "title": "Peres-Horodecki partial-transpose negativity of 2-qubit Werner state in QuTiP",
            "prompt": "Write `werner_ppt_negativity(p_singlet: float) -> float` building `rho = p * |Psi-><Psi-| + (1 - p) * (I_4 / 4)` in `qutip`, taking `qt.partial_transpose(rho, [0, 1])`, and returning the sum of `abs(eig)` over strictly negative eigenvalues (`> 0` iff `p > 1/3`).\n```python\ndef werner_ppt_negativity(p_singlet: float) -> float:\n",
            "reference_code": (
                "def werner_ppt_negativity(p_singlet: float) -> float:\n"
                "    import qutip as qt\n"
                "    p = float(p_singlet)\n"
                "    sing = (qt.tensor(qt.basis(2, 0), qt.basis(2, 1)) - qt.tensor(qt.basis(2, 1), qt.basis(2, 0))).unit()\n"
                "    id4 = qt.tensor(qt.qeye(2), qt.qeye(2))\n"
                "    rho = p * qt.ket2dm(sing) + ((1.0 - p) / 4.0) * id4\n"
                "    pt = qt.partial_transpose(rho, [0, 1])\n"
                "    return float(sum(-e for e in pt.eigenenergies() if e < -1e-12))\n"
            ),
            "wrong_code": "def werner_ppt_negativity(p_singlet: float) -> float:\n    return 0.0\n",
            "test_harness": (
                "assert werner_ppt_negativity(0.25) < 1e-9\n"
                "assert abs(werner_ppt_negativity(1.0) - 0.5) < 1e-8\n"
            ),
        },
        {
            "slug": "q1_qutip_lindblad_coherence_decay",
            "domain": "qutip5",
            "title": "Exact Lindblad pure-dephasing coherence decay exp(-2*gamma*t) in QuTiP",
            "prompt": "Write `pure_dephasing_coherence(gamma: float, t_val: float) -> float` evolving `|+>` under `H = 0` and collapse operator `sqrt(gamma) * sigmaz()` via `qutip.mesolve`, returning `2 * abs(rho_01(t))`.\n```python\ndef pure_dephasing_coherence(gamma: float, t_val: float) -> float:\n",
            "reference_code": (
                "def pure_dephasing_coherence(gamma: float, t_val: float) -> float:\n"
                "    import math\n"
                "    import qutip as qt\n"
                "    psi0 = (qt.basis(2, 0) + qt.basis(2, 1)).unit()\n"
                "    c_op = math.sqrt(float(gamma)) * qt.sigmaz()\n"
                "    res = qt.mesolve(qt.qzero(2), psi0, [0.0, float(t_val)], [c_op])\n"
                "    rho_t = res.states[-1]\n"
                "    return float(2.0 * abs(rho_t.full()[0, 1]))\n"
            ),
            "wrong_code": "def pure_dephasing_coherence(gamma: float, t_val: float) -> float:\n    return 1.0\n",
            "test_harness": (
                "import math\n"
                "assert abs(pure_dephasing_coherence(0.4, 1.5) - math.exp(-2 * 0.4 * 1.5)) < 1e-4\n"
            ),
        },
        {
            "slug": "q1_qutip_dislou_nojump_survival",
            "domain": "qutip5",
            "title": "Non-Hermitian effective Hamiltonian no-jump survival probability s(t) = ||exp(-i H_eff t) psi0||^2",
            "prompt": "Write `nojump_survival_prob(kappa: float, alpha: float, t_val: float) -> float` building `H_eff = -(1j / 2) * kappa * a^dag * a` (`N=24`) in `qutip` and returning `((-1j * H_eff * t_val).expm() * coherent(24, alpha)).norm() ** 2`.\n```python\ndef nojump_survival_prob(kappa: float, alpha: float, t_val: float) -> float:\n",
            "reference_code": (
                "def nojump_survival_prob(kappa: float, alpha: float, t_val: float) -> float:\n"
                "    import qutip as qt\n"
                "    a = qt.destroy(24)\n"
                "    h_eff = -0.5j * float(kappa) * a.dag() * a\n"
                "    psi_t = (-1j * h_eff * float(t_val)).expm() * qt.coherent(24, float(alpha))\n"
                "    return float(psi_t.norm() ** 2)\n"
            ),
            "wrong_code": "def nojump_survival_prob(kappa: float, alpha: float, t_val: float) -> float:\n    return 1.0\n",
            "test_harness": (
                "import math\n"
                "s = nojump_survival_prob(0.6, 1.2, 0.8)\n"
                "exact = math.exp(-(1.2**2) * (1.0 - math.exp(-0.6 * 0.8)))\n"
                "assert abs(s - exact) < 1e-6\n"
            ),
        },
        {
            "slug": "q1_qutip_hong_ou_mandel_dip",
            "domain": "qutip5",
            "title": "50:50 bosonic beam-splitter Hong-Ou-Mandel coincidence cancellation in QuTiP",
            "prompt": "Write `hom_coincidence_prob(theta: float) -> float` building the 2-mode beam splitter `U = (theta * (a^dag * b - a * b^dag)).expm()` (`N=3` per mode) in `qutip` acting on `|1, 1>` and returning `|<1, 1| U |1, 1>|^2` (must vanish at `theta = pi/4`).\n```python\ndef hom_coincidence_prob(theta: float) -> float:\n",
            "reference_code": (
                "def hom_coincidence_prob(theta: float) -> float:\n"
                "    import qutip as qt\n"
                "    a = qt.tensor(qt.destroy(3), qt.qeye(3))\n"
                "    b = qt.tensor(qt.qeye(3), qt.destroy(3))\n"
                "    U = (float(theta) * (a.dag() * b - a * b.dag())).expm()\n"
                "    ket11 = qt.tensor(qt.basis(3, 1), qt.basis(3, 1))\n"
                "    return float(abs(ket11.overlap(U * ket11)) ** 2)\n"
            ),
            "wrong_code": "def hom_coincidence_prob(theta: float) -> float:\n    return 0.5\n",
            "test_harness": (
                "import math\n"
                "assert hom_coincidence_prob(math.pi / 4.0) < 1e-12\n"
                "assert abs(hom_coincidence_prob(0.0) - 1.0) < 1e-12\n"
            ),
        },
        {
            "slug": "q1_qutip_frustrated_triangle_spins",
            "domain": "qutip5",
            "title": "Frustrated 3-spin triangular antiferromagnet ground energy & 4-fold degeneracy in QuTiP",
            "prompt": "Write `triangle_afm_ground(j_coup: float) -> tuple[float, int]` building `H = j_coup * sum_{0<=u<v<3} (sigma_x^u sigma_x^v + sigma_y^u sigma_y^v + sigma_z^u sigma_z^v)` in `qutip` and returning `(e_min, degeneracy_within_1e_8)`.\n```python\ndef triangle_afm_ground(j_coup: float) -> tuple[float, int]:\n",
            "reference_code": (
                "def triangle_afm_ground(j_coup: float) -> tuple[float, int]:\n"
                "    import qutip as qt\n"
                "    paulis = (qt.sigmax(), qt.sigmay(), qt.sigmaz())\n"
                "    id2 = qt.qeye(2)\n"
                "    H = qt.tensor(id2, id2, id2) * 0.0\n"
                "    for u, v in ((0, 1), (1, 2), (0, 2)):\n"
                "        for p in paulis:\n"
                "            ops = [id2, id2, id2]\n"
                "            ops[u] = p; ops[v] = p\n"
                "            H = H + float(j_coup) * qt.tensor(*ops)\n"
                "    ev = H.eigenenergies()\n"
                "    e0 = float(ev[0])\n"
                "    deg = sum(1 for e in ev if abs(float(e) - e0) < 1e-8)\n"
                "    return (e0, deg)\n"
            ),
            "wrong_code": "def triangle_afm_ground(j_coup: float):\n    return (0.0, 1)\n",
            "test_harness": (
                "e0, deg = triangle_afm_ground(1.0)\n"
                "assert abs(e0 - (-3.0)) < 1e-8 and deg == 4\n"
            ),
        },
        {
            "slug": "q1_qutip_trace_distance_contraction",
            "domain": "qutip5",
            "title": "Verify trace-distance contraction D(E(rho), E(sigma)) <= D(rho, sigma) under phase damping in QuTiP",
            "prompt": "Write `dephasing_trace_distances(p: float) -> tuple[float, float]` computing `0.5 * sum(|eig(rho - sigma)|)` before and after `E(X) = (1-p)*X + p*Z*X*Z` on `rho = |+><+|` and `sigma = |0><0|` in `qutip`, returning `(d_in, d_out)`.\n```python\ndef dephasing_trace_distances(p: float) -> tuple[float, float]:\n",
            "reference_code": (
                "def dephasing_trace_distances(p: float) -> tuple[float, float]:\n"
                "    import qutip as qt\n"
                "    plus = (qt.basis(2, 0) + qt.basis(2, 1)).unit()\n"
                "    rho = qt.ket2dm(plus)\n"
                "    sig = qt.ket2dm(qt.basis(2, 0))\n"
                "    z = qt.sigmaz()\n"
                "    er = (1.0 - float(p)) * rho + float(p) * z * rho * z\n"
                "    es = (1.0 - float(p)) * sig + float(p) * z * sig * z\n"
                "    td = lambda d: 0.5 * float(sum(abs(e) for e in d.eigenenergies()))\n"
                "    return (td(rho - sig), td(er - es))\n"
            ),
            "wrong_code": "def dephasing_trace_distances(p: float):\n    return (0.5, 0.9)\n",
            "test_harness": (
                "import math\n"
                "din, dout = dephasing_trace_distances(0.35)\n"
                "assert dout <= din + 1e-12 and abs(din - 1.0/math.sqrt(2.0)) < 1e-8\n"
                "assert dout < din - 0.05\n"
            ),
        },
        {
            "slug": "q1_qutip_squeezed_vacuum_uncertainty",
            "domain": "qutip5",
            "title": "Single-mode squeezed vacuum quadrature variances saturating DeltaX^2 * DeltaP^2 = 1/4 in QuTiP",
            "prompt": "Write `squeezed_quadrature_variances(r_sq: float, n_dim: int = 40) -> tuple[float, float]` applying `qutip.squeeze(n_dim, r_sq)` to `basis(n_dim, 0)` with `X = (a + a^dag)/sqrt(2)` and `P = -1j*(a - a^dag)/sqrt(2)`, returning `(var_x, var_p)`.\n```python\ndef squeezed_quadrature_variances(r_sq: float, n_dim: int = 40) -> tuple[float, float]:\n",
            "reference_code": (
                "def squeezed_quadrature_variances(r_sq: float, n_dim: int = 40) -> tuple[float, float]:\n"
                "    import math\n"
                "    import qutip as qt\n"
                "    psi = qt.squeeze(n_dim, float(r_sq)) * qt.basis(n_dim, 0)\n"
                "    a = qt.destroy(n_dim)\n"
                "    x = (a + a.dag()) / math.sqrt(2.0)\n"
                "    p = -1j * (a - a.dag()) / math.sqrt(2.0)\n"
                "    return (float(qt.variance(x, psi).real), float(qt.variance(p, psi).real))\n"
            ),
            "wrong_code": "def squeezed_quadrature_variances(r_sq: float, n_dim: int = 40):\n    return (0.5, 0.5)\n",
            "test_harness": (
                "import math\n"
                "vx, vp = squeezed_quadrature_variances(0.55, 44)\n"
                "assert abs(vx - 0.5 * math.exp(-1.1)) < 1e-4\n"
                "assert abs(vx * vp - 0.25) < 1e-4\n"
            ),
        },
        {
            "slug": "q1_qutip_twomode_cat_joint_parity",
            "domain": "qutip5",
            "title": "Two-mode entangled cat state (|a,a> + |-a,-a>)/norm joint photon parity == +1 in QuTiP",
            "prompt": "Write `twomode_cat_joint_parity(alpha: float, n_dim: int = 14) -> float` building `(|alpha, alpha> + |-alpha, -alpha>).unit()` in `qutip` and returning `<(-1)^(n_1 + n_2)>`.\n```python\ndef twomode_cat_joint_parity(alpha: float, n_dim: int = 14) -> float:\n",
            "reference_code": (
                "def twomode_cat_joint_parity(alpha: float, n_dim: int = 14) -> float:\n"
                "    import numpy as np\n"
                "    import qutip as qt\n"
                "    cp = qt.coherent(n_dim, float(alpha))\n"
                "    cm = qt.coherent(n_dim, -float(alpha))\n"
                "    psi = (qt.tensor(cp, cp) + qt.tensor(cm, cm)).unit()\n"
                "    p1 = (1j * np.pi * qt.num(n_dim)).expm()\n"
                "    return float(qt.expect(qt.tensor(p1, p1), psi).real)\n"
            ),
            "wrong_code": "def twomode_cat_joint_parity(alpha: float, n_dim: int = 14) -> float:\n    return 0.0\n",
            "test_harness": "assert abs(twomode_cat_joint_parity(1.1, 16) - 1.0) < 1e-6\n",
        },

        # ======================== DOMAIN 4: QC1-QC2 MATH & BOSONIC (16 tasks) ========================
        {
            "slug": "q1_qc_a2_thue_min_distance_gain",
            "domain": "qc_math_bosonic",
            "title": "Unit-density A_2 vs Z^2 nearest-neighbor separation gain (4/3)^(1/4) (+7.46%)",
            "prompt": "Write `unit_density_a2_rmin() -> float` returning the nearest-neighbor spacing `r_min(A_2)` of the 2D triangular lattice scaled to unit areal density `det(Lambda) = sqrt(3)/2 * a^2 = 1`.\n```python\ndef unit_density_a2_rmin() -> float:\n",
            "reference_code": (
                "def unit_density_a2_rmin() -> float:\n"
                "    import math\n"
                "    return float(math.sqrt(2.0 / math.sqrt(3.0)))\n"
            ),
            "wrong_code": "def unit_density_a2_rmin() -> float:\n    return 1.0\n",
            "test_harness": "assert abs(unit_density_a2_rmin() - (4.0 / 3.0) ** 0.25) < 1e-12\n",
        },
        {
            "slug": "q1_qc_riesz6_rydberg_lattice_sum",
            "domain": "qc_math_bosonic",
            "title": "Truncated 2D Riesz-6 (Rydberg van der Waals 1/r^6) lattice sum comparing unit-density A_2 vs Z^2",
            "prompt": "Write `riesz6_a2_vs_z2(shell_max: int = 12) -> tuple[float, float]` summing `1 / |v|^6` over `(i, j) in [-shell_max..shell_max]^2 \\ {(0,0)}` for unit-covolume `A_2` (`a = sqrt(2/sqrt(3))`, basis `(a,0)` and `(a/2, a*sqrt(3)/2)`) and unit-covolume `Z^2` (`(i, j)`), returning `(e_a2, e_z2)`.\n```python\ndef riesz6_a2_vs_z2(shell_max: int = 12) -> tuple[float, float]:\n",
            "reference_code": (
                "def riesz6_a2_vs_z2(shell_max: int = 12) -> tuple[float, float]:\n"
                "    import math\n"
                "    a = math.sqrt(2.0 / math.sqrt(3.0))\n"
                "    e_a2, e_z2 = 0.0, 0.0\n"
                "    for i in range(-shell_max, shell_max + 1):\n"
                "        for j in range(-shell_max, shell_max + 1):\n"
                "            if i == 0 and j == 0:\n"
                "                continue\n"
                "            rx = a * (i + 0.5 * j)\n"
                "            ry = a * (0.5 * math.sqrt(3.0) * j)\n"
                "            e_a2 += (rx * rx + ry * ry) ** (-3.0)\n"
                "            e_z2 += float(i * i + j * j) ** (-3.0)\n"
                "    return (e_a2, e_z2)\n"
            ),
            "wrong_code": "def riesz6_a2_vs_z2(shell_max: int = 12):\n    return (5.0, 4.0)\n",
            "test_harness": (
                "ea2, ez2 = riesz6_a2_vs_z2(14)\n"
                "assert ea2 < ez2 - 0.25 and abs(ez2 - 4.658912) < 1e-3\n"
            ),
        },
        {
            "slug": "q1_qc_evanescent_crosstalk_a2_vs_z2",
            "domain": "qc_math_bosonic",
            "title": "Evanescent microwave resonator crosstalk sum exp(-r/xi) comparing unit-density A_2 vs Z^2",
            "prompt": "Write `evanescent_crosstalk_ratio(inv_xi: float, shell_max: int = 8) -> float` computing `sum_{v != 0} exp(-inv_xi * |v|)` on unit-density `A_2` divided by unit-density `Z^2` over `[-shell_max..shell_max]^2 \\ {(0,0)}`.\n```python\ndef evanescent_crosstalk_ratio(inv_xi: float, shell_max: int = 8) -> float:\n",
            "reference_code": (
                "def evanescent_crosstalk_ratio(inv_xi: float, shell_max: int = 8) -> float:\n"
                "    import math\n"
                "    a = math.sqrt(2.0 / math.sqrt(3.0))\n"
                "    s_a2, s_z2 = 0.0, 0.0\n"
                "    for i in range(-shell_max, shell_max + 1):\n"
                "        for j in range(-shell_max, shell_max + 1):\n"
                "            if i == 0 and j == 0:\n"
                "                continue\n"
                "            ra = a * math.hypot(i + 0.5 * j, 0.5 * math.sqrt(3.0) * j)\n"
                "            rz = math.hypot(i, j)\n"
                "            s_a2 += math.exp(-float(inv_xi) * ra)\n"
                "            s_z2 += math.exp(-float(inv_xi) * rz)\n"
                "    return float(s_a2 / s_z2)\n"
            ),
            "wrong_code": "def evanescent_crosstalk_ratio(inv_xi: float, shell_max: int = 8) -> float:\n    return 1.2\n",
            "test_harness": "assert evanescent_crosstalk_ratio(8.0, 8) < 0.85\n",
        },
        {
            "slug": "q1_qc_image_charge_screened_riesz6",
            "domain": "qc_math_bosonic",
            "title": "Metallic-gate single-plane image-charge screened Riesz-6 kernel V(r) = r^-6 - (r^2 + 4d^2)^-3",
            "prompt": "Write `screened_riesz6_kernel(r: float, d_gate: float) -> float` evaluating `1/r^6 - 1/(r^2 + 4*d_gate^2)^3` (`QC1-P1.2`).\n```python\ndef screened_riesz6_kernel(r: float, d_gate: float) -> float:\n",
            "reference_code": (
                "def screened_riesz6_kernel(r: float, d_gate: float) -> float:\n"
                "    r2 = float(r) ** 2\n"
                "    d2 = float(d_gate) ** 2\n"
                "    return float(r2 ** (-3.0) - ((r2 + 4.0 * d2) ** (-3.0)))\n"
            ),
            "wrong_code": "def screened_riesz6_kernel(r: float, d_gate: float) -> float:\n    return float(r)**(-6.0)\n",
            "test_harness": (
                "v1 = screened_riesz6_kernel(1.0, 0.5)\n"
                "v2 = screened_riesz6_kernel(1.5, 0.5)\n"
                "assert abs(v1 - (1.0 - 1.0/8.0)) < 1e-12 and v1 > v2 > 0.0\n"
            ),
        },
        {
            "slug": "q1_qc_siegel_symplectic_gram",
            "domain": "qc_math_bosonic",
            "title": "Siegel upper-half-space Sp(2m, R) lattice basis & symplectic Gram duality B^T J B == J",
            "prompt": "Write `siegel_symplectic_gram_error(x_mat, y_mat) -> float` given symmetric `m x m` NumPy arrays `X` and SPD `Y` (`Z = X + i Y in H_m`), building `B = [[Y^(1/2), 0], [X @ Y^(1/2), Y^(-1/2)]]` (via `eigh`) and returning `||B.T @ J @ B - J||_F` for `J = [[0, I_m], [-I_m, 0]]`.\n```python\ndef siegel_symplectic_gram_error(x_mat, y_mat) -> float:\n",
            "reference_code": (
                "def siegel_symplectic_gram_error(x_mat, y_mat) -> float:\n"
                "    import numpy as np\n"
                "    x = np.asarray(x_mat, dtype=float)\n"
                "    y = np.asarray(y_mat, dtype=float)\n"
                "    m = y.shape[0]\n"
                "    w, v = np.linalg.eigh(y)\n"
                "    yh = (v * np.sqrt(w)) @ v.T\n"
                "    yih = (v / np.sqrt(w)) @ v.T\n"
                "    z0 = np.zeros((m, m))\n"
                "    b = np.block([[yh, z0], [x @ yh, yih]])\n"
                "    im = np.eye(m)\n"
                "    j = np.block([[z0, im], [-im, z0]])\n"
                "    return float(np.linalg.norm(b.T @ j @ b - j, ord='fro'))\n"
            ),
            "wrong_code": "def siegel_symplectic_gram_error(x_mat, y_mat) -> float:\n    return 1.0\n",
            "test_harness": (
                "import numpy as np\n"
                "X = np.array([[0.3, -0.2, 0.1], [-0.2, 0.5, 0.4], [0.1, 0.4, -0.3]])\n"
                "Y = np.array([[2.0, 0.3, -0.1], [0.3, 1.5, 0.2], [-0.1, 0.2, 1.8]])\n"
                "assert siegel_symplectic_gram_error(X, Y) < 1e-13\n"
            ),
        },
        {
            "slug": "q1_qc_e6_dual_hermite_mismatch",
            "domain": "qc_math_bosonic",
            "title": "6D E_6 vs E_6* unimodular Hermite invariant mismatch proving E_6 is not symplectically self-dual",
            "prompt": "Write `e6_vs_dual_hermite_invariants() -> tuple[float, float]` returning `(gamma(E_6), gamma(E_6*))` where `min|v|^2 / det(L)^(1/6)` uses `(min_norm_sq=2, det=3)` for `E_6` and `(min_norm_sq=4/3, det=1/3)` for `E_6*` (`QC2-W2A`).\n```python\ndef e6_vs_dual_hermite_invariants() -> tuple[float, float]:\n",
            "reference_code": (
                "def e6_vs_dual_hermite_invariants() -> tuple[float, float]:\n"
                "    g_e6 = 2.0 / (3.0 ** (1.0 / 6.0))\n"
                "    g_dual = (4.0 / 3.0) / ((1.0 / 3.0) ** (1.0 / 6.0))\n"
                "    return (float(g_e6), float(g_dual))\n"
            ),
            "wrong_code": "def e6_vs_dual_hermite_invariants():\n    return (1.5, 1.5)\n",
            "test_harness": (
                "g1, g2 = e6_vs_dual_hermite_invariants()\n"
                "assert g1 > g2 + 0.05 and abs(g1 / g2 - (3.0 ** (2.0 / 3.0)) / 2.0) < 1e-12\n"
            ),
        },
        {
            "slug": "q1_qc_cat_rep_continuous_ler",
            "domain": "qc_math_bosonic",
            "title": "Continuous Repetition-cat logical error rate with hardware bit-flip saturation floor px_sat",
            "prompt": "Write `rep_cat_ler_continuous(d: int, alpha_sq: float, k1_k2: float, px_sat: float) -> float` implementing `d * (5.6e-2 * (alpha_sq**0.86 * k1_k2 / 0.013)**((d+1)//2) + 2*(d-1)*(0.5*exp(-2*alpha_sq) + px_sat))` (`QC2-W1`).\n```python\ndef rep_cat_ler_continuous(d: int, alpha_sq: float, k1_k2: float, px_sat: float) -> float:\n",
            "reference_code": (
                "def rep_cat_ler_continuous(d: int, alpha_sq: float, k1_k2: float, px_sat: float) -> float:\n"
                "    import math\n"
                "    lzp = 5.6e-2 * ((float(alpha_sq) ** 0.86 * float(k1_k2)) / 0.013) ** ((int(d) + 1) // 2)\n"
                "    lxp = 2.0 * (int(d) - 1) * (0.5 * math.exp(-2.0 * float(alpha_sq)) + float(px_sat))\n"
                "    return float(int(d) * (lzp + lxp))\n"
            ),
            "wrong_code": "def rep_cat_ler_continuous(d: int, alpha_sq: float, k1_k2: float, px_sat: float) -> float:\n    return 0.0\n",
            "test_harness": (
                "assert abs(rep_cat_ler_continuous(9, 11.64, 1e-5, 0.0) - 5.5894e-9) / 5.5894e-9 < 1e-4\n"
                "assert rep_cat_ler_continuous(13, 20.0, 1e-5, 1e-10) > 13 * 24 * 1e-10\n"
            ),
        },
        {
            "slug": "q1_qc_ldpc_cat_rsa2048_footprint",
            "domain": "qc_math_bosonic",
            "title": "RSA-2048 flip-chip LDPC-cat physical qubit footprint Eq. (129) of arXiv:2610.37839v2",
            "prompt": "Write `rsa2048_ldpc_cat_qubits(h_rows: int, delta_ldpc: int, p_right: int, d_rep: int) -> int` implementing Eq. (129) of `arXiv:2610.37839v2` (`2868*H + 3*Delta + (2*H + 7)*p_r + 54*d_rep + 1632`).\n```python\ndef rsa2048_ldpc_cat_qubits(h_rows: int, delta_ldpc: int, p_right: int, d_rep: int) -> int:\n",
            "reference_code": (
                "def rsa2048_ldpc_cat_qubits(h_rows: int, delta_ldpc: int, p_right: int, d_rep: int) -> int:\n"
                "    return int(2868 * h_rows + 3 * delta_ldpc + (2 * h_rows + 7) * p_right + 54 * d_rep + 1632)\n"
            ),
            "wrong_code": "def rsa2048_ldpc_cat_qubits(h_rows: int, delta_ldpc: int, p_right: int, d_rep: int) -> int:\n    return 49649\n",
            "test_harness": (
                "assert rsa2048_ldpc_cat_qubits(7, 26, 5, 13) == 22593\n"
                "assert rsa2048_ldpc_cat_qubits(8, 29, 4, 17) == 25673\n"
            ),
        },
        {
            "slug": "q1_qc_elevator_15_9_3_memory",
            "domain": "qc_math_bosonic",
            "title": "[15, 9, 3] Elevator concatenated cat code memory error rates & spatial overhead (Eqs. 153-154)",
            "prompt": "Write `elevator_15_9_3_metrics(d_z: int, p_z: float, p_x: float) -> tuple[int, float, float]` for `n_eff = 1680` returning `(ceil(1680 * (16/9) * (2*d_z - 1)), 0.12*d_z*(34.4*p_z)**(0.94*(d_z+1)/2), d_z**4.10 * (17.78*p_x)**2.06)`.\n```python\ndef elevator_15_9_3_metrics(d_z: int, p_z: float, p_x: float) -> tuple[int, float, float]:\n",
            "reference_code": (
                "def elevator_15_9_3_metrics(d_z: int, p_z: float, p_x: float) -> tuple[int, float, float]:\n"
                "    import math\n"
                "    n_tot = math.ceil(1680.0 * (16.0 / 9.0) * (2 * int(d_z) - 1))\n"
                "    pzl = 0.12 * d_z * ((34.4 * float(p_z)) ** (0.94 * (d_z + 1) / 2.0))\n"
                "    pxl = (float(d_z) ** 4.10) * ((17.78 * float(p_x)) ** 2.06)\n"
                "    return (int(n_tot), float(pzl), float(pxl))\n"
            ),
            "wrong_code": "def elevator_15_9_3_metrics(d_z: int, p_z: float, p_x: float):\n    return (0, 0.0, 0.0)\n",
            "test_harness": (
                "nq, pzl, pxl = elevator_15_9_3_metrics(17, 5e-4, 1e-11)\n"
                "assert nq == 98560 and pzl < 1e-13 and pxl < 2e-14\n"
            ),
        },
        {
            "slug": "q1_qc_dual_scale_minimax_regret",
            "domain": "qc_math_bosonic",
            "title": "Dual-Scale Minimax Regret Phi(Lambda) = min_i max_j (ln C[i,j] - ln min_k C[k,j])",
            "prompt": "Write `dual_scale_minimax_phi(cost_matrix) -> tuple[int, float]` taking a positive `D x R` cost matrix `C[design, regime]` and returning `(best_design_index, phi_nat)`.\n```python\ndef dual_scale_minimax_phi(cost_matrix) -> tuple[int, float]:\n",
            "reference_code": (
                "def dual_scale_minimax_phi(cost_matrix) -> tuple[int, float]:\n"
                "    import numpy as np\n"
                "    c = np.asarray(cost_matrix, dtype=float)\n"
                "    m = np.min(c, axis=0, keepdims=True)\n"
                "    regret = np.log(c) - np.log(m)\n"
                "    worst = np.max(regret, axis=1)\n"
                "    idx = int(np.argmin(worst))\n"
                "    return (idx, float(worst[idx]))\n"
            ),
            "wrong_code": "def dual_scale_minimax_phi(cost_matrix):\n    return (0, -1.0)\n",
            "test_harness": (
                "import math\n"
                "idx1, phi1 = dual_scale_minimax_phi([[10.0], [25.0]])\n"
                "assert idx1 == 0 and abs(phi1) < 1e-12\n"
                "idx2, phi2 = dual_scale_minimax_phi([[1.0, 100.0], [100.0, 1.0], [2.5, 2.5]])\n"
                "assert idx2 == 2 and abs(phi2 - math.log(2.5)) < 1e-12\n"
            ),
        },
        {
            "slug": "q1_qc_delayed_mbu_merged_phaseup_table",
            "domain": "qc_math_bosonic",
            "title": "Delayed-MBU multi-round XOR Phaseup parity table merger (phaseup_merge_xor)",
            "prompt": "Write `merged_phaseup_parities(tables, meas_outcomes) -> list[int]` given `K` integer lookup tables of length `2^w` and `K` integer `X`-measurement bitmasks `m_k`, returning `[xor_{k} (popcount(m_k & T_k[a]) % 2) for a in range(len(tables[0]))]`.\n```python\ndef merged_phaseup_parities(tables, meas_outcomes) -> list[int]:\n",
            "reference_code": (
                "def merged_phaseup_parities(tables, meas_outcomes) -> list[int]:\n"
                "    n_addr = len(tables[0])\n"
                "    out = [0] * n_addr\n"
                "    for tbl, m in zip(tables, meas_outcomes):\n"
                "        for a in range(n_addr):\n"
                "            out[a] ^= (bin(int(m) & int(tbl[a])).count('1') & 1)\n"
                "    return out\n"
            ),
            "wrong_code": "def merged_phaseup_parities(tables, meas_outcomes) -> list[int]:\n    return [0] * len(tables[0])\n",
            "test_harness": (
                "assert merged_phaseup_parities([[0, 3, 5, 6], [7, 3, 1, 2]], [3, 5]) == [0, 1, 0, 1]\n"
            ),
        },
        {
            "slug": "q1_qc_underflow_xor_decomposition",
            "domain": "qc_math_bosonic",
            "title": "Paired forward/reverse modular underflow kickback decomposition (underflow_xor_phasefix_equiv)",
            "prompt": "Write `paired_underflow_phase_bit(h: int, t_val: int, p: int, m_fwd: int, m_bwd: int) -> int` computing `(m_fwd & int(t_val > 0)) ^ ((m_fwd ^ m_bwd) & int(h >= p - t_val))` for `0 <= h, t_val < p` (`QC2-W4`).\n```python\ndef paired_underflow_phase_bit(h: int, t_val: int, p: int, m_fwd: int, m_bwd: int) -> int:\n",
            "reference_code": (
                "def paired_underflow_phase_bit(h: int, t_val: int, p: int, m_fwd: int, m_bwd: int) -> int:\n"
                "    b_addr = (int(m_fwd) & 1) & (1 if int(t_val) > 0 else 0)\n"
                "    b_upf = ((int(m_fwd) ^ int(m_bwd)) & 1) & (1 if int(h) >= int(p) - int(t_val) else 0)\n"
                "    return int(b_addr ^ b_upf)\n"
            ),
            "wrong_code": "def paired_underflow_phase_bit(h: int, t_val: int, p: int, m_fwd: int, m_bwd: int) -> int:\n    return (m_fwd ^ m_bwd) & 1\n",
            "test_harness": (
                "for p in (5, 7):\n"
                "    for t in range(p):\n"
                "        vf = (p - t) % p\n"
                "        for h in range(p):\n"
                "            uf = 1 if h < vf else 0\n"
                "            ub = 1 if ((h + t) % p) < t else 0\n"
                "            for mf in (0, 1):\n"
                "                for mb in (0, 1):\n"
                "                    assert paired_underflow_phase_bit(h, t, p, mf, mb) == ((mf & uf) ^ (mb & ub))\n"
            ),
        },
        {
            "slug": "q1_qc_dislou_schur_vs_eig_conditioning",
            "domain": "qc_math_bosonic",
            "title": "Non-Hermitian exceptional-point eigenvector condition number vs unitary Schur basis (QC2-W3)",
            "prompt": "Write `ep_eig_vs_schur_cond(eps: float) -> tuple[float, float]` for `H_eff = [[1.0, 1.0], [eps, 1.0]]` (`eps > 0` small) returning `(np.linalg.cond(V_eig), np.linalg.cond(Z_schur))` using `np.linalg.eig` and `scipy.linalg.schur(..., output='complex')`.\n```python\ndef ep_eig_vs_schur_cond(eps: float) -> tuple[float, float]:\n",
            "reference_code": (
                "def ep_eig_vs_schur_cond(eps: float) -> tuple[float, float]:\n"
                "    import numpy as np\n"
                "    from scipy.linalg import schur\n"
                "    mat = np.array([[1.0, 1.0], [float(eps), 1.0]], dtype=complex)\n"
                "    _, v = np.linalg.eig(mat)\n"
                "    _, z = schur(mat, output='complex')\n"
                "    return (float(np.linalg.cond(v)), float(np.linalg.cond(z)))\n"
            ),
            "wrong_code": "def ep_eig_vs_schur_cond(eps: float):\n    return (1.0, 1.0)\n",
            "test_harness": (
                "kv, kz = ep_eig_vs_schur_cond(1e-12)\n"
                "assert kv > 1e5 and abs(kz - 1.0) < 1e-12\n"
            ),
        },
        {
            "slug": "q1_qc_certified_survival_root_bracket",
            "domain": "qc_math_bosonic",
            "title": "Certified monotone bracket enclosure [t_lo, t_hi] for DiSLOU first-passage survival s(t) = u",
            "prompt": "Write `bracket_first_passage(gamma0: float, gamma1: float, w0: float, u_draw: float) -> tuple[float, float]` enclosing the unique root `t > 0` of `s(t) = w0*exp(-gamma0*t) + (1-w0)*exp(-gamma1*t) = u_draw` (`0 < u_draw < 1`) within width `<= 1e-12` such that `s(t_lo) >= u_draw >= s(t_hi)`.\n```python\ndef bracket_first_passage(gamma0: float, gamma1: float, w0: float, u_draw: float) -> tuple[float, float]:\n",
            "reference_code": (
                "def bracket_first_passage(gamma0: float, gamma1: float, w0: float, u_draw: float) -> tuple[float, float]:\n"
                "    import math\n"
                "    s_fn = lambda t: w0 * math.exp(-gamma0 * t) + (1.0 - w0) * math.exp(-gamma1 * t)\n"
                "    lo, hi = 0.0, 1.0 / min(gamma0, gamma1)\n"
                "    while s_fn(hi) > u_draw:\n"
                "        hi *= 2.0\n"
                "    for _ in range(90):\n"
                "        mid = 0.5 * (lo + hi)\n"
                "        if (hi - lo) <= 1e-13:\n"
                "            break\n"
                "        if s_fn(mid) >= u_draw:\n"
                "            lo = mid\n"
                "        else:\n"
                "            hi = mid\n"
                "    return (float(lo), float(hi))\n"
            ),
            "wrong_code": "def bracket_first_passage(gamma0: float, gamma1: float, w0: float, u_draw: float):\n    return (0.0, 1.0)\n",
            "test_harness": (
                "import math\n"
                "lo, hi = bracket_first_passage(0.2, 1.5, 0.7, 1e-12)\n"
                "s = lambda t: 0.7*math.exp(-0.2*t) + 0.3*math.exp(-1.5*t)\n"
                "assert 0 < (hi - lo) <= 1e-12 and s(lo) >= 1e-12 >= s(hi)\n"
            ),
        },
        {
            "slug": "q1_qc_cat_lifetime_to_pauli_px",
            "domain": "qc_math_bosonic",
            "title": "Cancellation-free cat-qubit bit-flip lifetime T_Z to per-cycle p_X via -expm1",
            "prompt": "Write `px_from_tz_years(tz_years: float, cycle_us: float = 1.0) -> float` computing `0.5 * (1 - exp(-dt / T_Z))` (`1 Julian year = 365.25 * 86400 s`) using `-math.expm1(-dt / tz_sec)` so `tz_years = 200` has zero float64 cancellation.\n```python\ndef px_from_tz_years(tz_years: float, cycle_us: float = 1.0) -> float:\n",
            "reference_code": (
                "def px_from_tz_years(tz_years: float, cycle_us: float = 1.0) -> float:\n"
                "    import math\n"
                "    tz_sec = float(tz_years) * 365.25 * 86400.0\n"
                "    dt_sec = float(cycle_us) * 1.0e-6\n"
                "    return float(-0.5 * math.expm1(-dt_sec / tz_sec))\n"
            ),
            "wrong_code": "def px_from_tz_years(tz_years: float, cycle_us: float = 1.0) -> float:\n    import math\n    return 0.5 * (1.0 - math.exp(-(cycle_us*1e-6)/(tz_years*365.25*86400.0)))\n",
            "test_harness": (
                "val = px_from_tz_years(200.0, 1.0)\n"
                "approx = 0.5 * 1e-6 / (200.0 * 365.25 * 86400.0)\n"
                "assert val > 0.0 and abs(val - approx) / approx < 1e-12\n"
            ),
        },
        {
            "slug": "q1_qc_cpw_inplane_dipole_sign_change",
            "domain": "qc_math_bosonic",
            "title": "Planar CPW dipole coupling (1 - 3*cos^2(theta))/r^3 sign-change control (LL-04)",
            "prompt": "Write `cpw_inplane_dipole_extremes(r: float) -> tuple[float, float]` returning `(v_parallel, v_perp)` for `(1 - 3 * cos(theta)**2) / r**3` at `theta = 0` (end-on attractive/negative) and `theta = pi/2` (side-by-side repulsive/positive), demonstrating why planar CPW dipole coupling is non-monotone (`LL-04`).\n```python\ndef cpw_inplane_dipole_extremes(r: float) -> tuple[float, float]:\n",
            "reference_code": (
                "def cpw_inplane_dipole_extremes(r: float) -> tuple[float, float]:\n"
                "    inv_r3 = float(r) ** (-3.0)\n"
                "    return (float(-2.0 * inv_r3), float(1.0 * inv_r3))\n"
            ),
            "wrong_code": "def cpw_inplane_dipole_extremes(r: float):\n    return (1.0, 1.0)\n",
            "test_harness": (
                "v_par, v_perp = cpw_inplane_dipole_extremes(2.0)\n"
                "assert v_par < 0.0 < v_perp and abs(v_par + 2.0 * v_perp) < 1e-12\n"
            ),
        },
    ]
    assert len(specs) == 64, f"Expected 64 raw task specs, got {len(specs)}"
    return specs


def _verify_pair_worker(task: dict[str, Any]) -> tuple[str, dict[str, Any], dict[str, Any]]:
    ref_res = verify_q1_task_subprocess(task, task["reference_code"])
    bad_res = verify_q1_task_subprocess(task, task["wrong_code"])
    return (task["task_id"], ref_res, bad_res)


def build_and_seal_amendment_q1_catalog(verify_oracles: bool = True) -> dict[str, Any]:
    """Build the 64-task catalog, run hygiene + real CPU oracle verification, and seal SHA-256 manifest."""
    raw = _raw_domain_specs()
    # Assign deterministic bucket targets `[0, 1, 2, 3] * 4` inside each 16-task domain block
    # so every domain contributes 4 validation, 4 test_ext, and 8 train tasks!
    tasks: list[dict[str, Any]] = []
    domain_idx_counter: dict[str, int] = {}
    for spec in raw:
        dom = spec["domain"]
        k = domain_idx_counter.get(dom, 0)
        domain_idx_counter[dom] = k + 1
        target_bucket = k % 4
        tid = _canonical_id_for_bucket(spec["slug"], target_bucket)
        split = deterministic_split_from_task_id(tid)
        tasks.append(
            {
                "task_id": tid,
                "split": split,
                "domain": dom,
                "title": spec["title"],
                "prompt": spec["prompt"],
                "reference_code": spec["reference_code"],
                "wrong_code": spec["wrong_code"],
                "test_harness": spec["test_harness"],
            }
        )

    # 1. Fail-closed leakage & deterministic split audit
    hygiene = audit_task_catalog_hygiene(tasks)

    # 2. Optional parallel CPU oracle verification (64 reference PASS + 64 wrong FAIL)
    oracle_summary = {
        "executed": False,
        "reference_passed": 0,
        "wrong_rejected": 0,
        "total": len(tasks),
    }
    if verify_oracles:
        ref_ok = 0
        bad_rej = 0
        failures: list[str] = []
        with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as pool:
            for tid, r_ref, r_bad in pool.map(_verify_pair_worker, tasks):
                if r_ref["passed"]:
                    ref_ok += 1
                else:
                    failures.append(f"REF FAILED {tid}: {r_ref}")
                if not r_bad["passed"]:
                    bad_rej += 1
                else:
                    failures.append(f"WRONG FALSE-POSITIVE {tid}: {r_bad}")
        if failures:
            raise RuntimeError("Oracle verification failures:\n" + "\n".join(failures))
        oracle_summary = {
            "executed": True,
            "reference_passed": ref_ok,
            "wrong_rejected": bad_rej,
            "total": len(tasks),
        }

    TASKS_DIR.mkdir(parents=True, exist_ok=True)
    catalog_path = TASKS_DIR / "amendment_q1_tasks.json"
    catalog_bytes = (json.dumps(tasks, indent=2, sort_keys=True) + "\n").encode("utf-8")
    catalog_path.write_bytes(catalog_bytes)
    catalog_sha256 = hashlib.sha256(catalog_bytes).hexdigest()

    manifest = {
        "prereg_id": "QC3-Q1",
        "catalog_file": "amendment_q1_tasks.json",
        "catalog_sha256": catalog_sha256,
        "total_tasks": hygiene.total_tasks,
        "splits": {
            "train": hygiene.train_count,
            "validation": hygiene.validation_count,
            "test_ext": hygiene.test_ext_count,
        },
        "domain_counts": domain_idx_counter,
        "leakage_audit": {
            "threshold": 0.85,
            "max_similarity_vs_historical_test": hygiene.max_similarity_vs_historical_test,
            "max_similarity_train_vs_eval": hygiene.max_similarity_train_vs_eval,
            "max_similarity_any_pair": hygiene.max_similarity_any_pair,
            "worst_pair_ids": list(hygiene.worst_pair_ids),
            "contaminated_rx_decomp_purged": True,
        },
        "oracle_verification": oracle_summary,
    }
    manifest_path = TASKS_DIR / "amendment_q1_manifest.sha256.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    out = build_and_seal_amendment_q1_catalog(verify_oracles=True)
    print(json.dumps(out, indent=2))
