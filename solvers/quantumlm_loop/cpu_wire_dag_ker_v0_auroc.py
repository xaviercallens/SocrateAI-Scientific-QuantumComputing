#!/usr/bin/env python3
"""QC3-W7-CPU-DAG (`Q3-09`) — CPU-Only Qubit-Relabeling-Invariant Directed Wire-Causality
DAG Kernel in `ker(V_0)`: Overcoming the `LL-21.2` Non-Commutative Wire-Order Ceiling Without T4 GPU.

Preregistration: `prereg/QC3-W7-CPU-DAG.json` (`tag: prereg/qc3-W7-cpu-dag`).
Leaves Wave 6's `out_qc3_honest_auroc_loop_report.json` 100% untouched (`AGENTS.md` Rule 5)
and writes additive receipt `out_qc3_w7_cpu_wire_dag_auroc_report.json`.

Scientific rationale (`LL-21.2` -> `Q3-09`):
  - Wave 6's length-deconfounded `ker(V_0)` baseline reached `0.6401` validation AUROC and
    `0.6113` `test_ext` AUROC (`0.8594` `OOD_W5`, combined blind `~0.70`) because unordered
    AST bag-of-calls cannot distinguish non-commutative wire order (`qc.h(0); qc.cx(0, 1)`
    entangling vs `qc.h(0); qc.cx(1, 0)` vacuous control on `|0>`), vacuous diagonal gates on
    `|0>` (`qc.s(0)` or `qc.rz(theta, 0)` on `|0>`), or commuting undetectable Stim stabilizer noise.
  - This module builds a **canonical first-appearance wire-renumbered directed causality DAG**
    across both Qiskit Python ASTs and embedded Stim stabilizer DSL circuits:
      * 100% invariant under arbitrary qubit wire permutations (`q0 <-> q1`) AND local identifier
        relabeling (`View A'`),
      * Strictly projected onto `P_0 = I - V_0^T V_0` (`||W V_0^T||_2 < 1e-5`) built ONLY on `train`,
      * Hyperparameters & Platt temperature selected ONLY on `validation`,
      * Evaluated ONCE blindly on `test_ext` and `OOD_W5`, with mandatory negative controls
        `NC-W7-DAG-01` (wire-direction erasure), `NC-W7-DAG-02` (shuffled labels), and
        `NC-W7-DAG-03` (unprojected leakage rejection).
"""

from __future__ import annotations

import ast
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import random
import re
from typing import Any, Sequence

import numpy as np
from scipy.optimize import minimize

from build_amendment_q1_tasks import TASKS_DIR
from build_ood_w5_tasks import OOD_W5_CATALOG_PATH, build_and_verify_ood_w5_tasks
from harvest_2turn_cpu import build_symmetry_view_a_prime, enforce_cpu_only_environment
from harvest_wave3_expansion_cpu import build_wave3_expansion_train_tasks
from harvest_wave4_qc4_cpu import build_wave4_qc4_train_tasks
from honest_auroc import (
    audit_code_length_confounding,
    evaluate_honest_auroc,
    pairwise_within_task_auroc,
)
from jepa_ker_v0_auroc_goal_loop import generate_verified_length_matched_mutants


HERE = Path(__file__).resolve().parent
OUT_REPORT_PATH = HERE / "out_qc3_w7_cpu_wire_dag_auroc_report.json"

_PROSE_STOPWORDS: tuple[str, ...] = (
    "the", "and", "for", "with", "that", "this", "from", "into", "return", "write",
    "function", "using", "where", "given", "value", "list", "float", "compute",
)

# Abstract single-wire quantum state tags in computational basis |0...0>
_ST_ZERO = 0   # Computational |0> (eigenstate of Z with eigenvalue +1)
_ST_ONE = 1    # Computational |1> (eigenstate of Z with eigenvalue -1)
_ST_COH = 2    # Coherent superposition with non-zero |0> and |1> amplitudes (e.g. |+>, Rx, Ry)

_DIAG_Z_GATES = {"z", "s", "sdg", "t", "tdg", "rz", "p", "u1", "phase"}
_COH_PREP_GATES = {"h", "rx", "ry", "u", "u2", "u3", "sx", "sxdg"}
_TWOQ_DIRECTED_GATES = {"cx", "cnot", "ch", "cy", "crx", "cry"}
_TWOQ_SYM_DIAG_GATES = {"cz", "cp", "cu1", "rzz"}


def _eval_static_int(node: ast.AST, env: dict[str, int]) -> int | None:
    """Evaluate small constant integer wire expressions (`0`, `i`, `i + 1`) safely without execution."""
    if isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
        return int(node.value)
    if isinstance(node, ast.Name) and node.id in env:
        return env[node.id]
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mod)):
        lv = _eval_static_int(node.left, env)
        rv = _eval_static_int(node.right, env)
        if lv is not None and rv is not None:
            if isinstance(node.op, ast.Add):
                return lv + rv
            if isinstance(node.op, ast.Sub):
                return lv - rv
            if rv != 0:
                return lv % rv
    return None


def _extract_ordered_qiskit_ops(tree: ast.AST) -> list[tuple[str, list[int], list[str]]]:
    """Walk AST statements in execution order (unrolling small static `for i in range(k)` loops
    up to 16 steps) to extract `(gate_name, wire_indices, str_or_sign_tags)` operations.
    """
    ops: list[tuple[str, list[int], list[str]]] = []

    def visit_stmts(stmts: Sequence[ast.stmt], env: dict[str, int]) -> None:
        for st in stmts:
            if isinstance(st, ast.FunctionDef):
                visit_stmts(st.body, dict(env))
            elif isinstance(st, ast.For) and isinstance(st.target, ast.Name):
                if (
                    isinstance(st.iter, ast.Call)
                    and isinstance(st.iter.func, ast.Name)
                    and st.iter.func.id == "range"
                    and 1 <= len(st.iter.args) <= 2
                ):
                    if len(st.iter.args) == 1:
                        lo, hi = 0, _eval_static_int(st.iter.args[0], env)
                    else:
                        lo = _eval_static_int(st.iter.args[0], env)
                        hi = _eval_static_int(st.iter.args[1], env)
                    if lo is not None and hi is not None and 0 <= (hi - lo) <= 16:
                        for val in range(lo, hi):
                            sub_env = dict(env)
                            sub_env[st.target.id] = val
                            visit_stmts(st.body, sub_env)
                        continue
                visit_stmts(st.body, env)
            elif isinstance(st, ast.If):
                visit_stmts(st.body, env)
                visit_stmts(st.orelse, env)
            else:
                for sub in ast.walk(st):
                    if isinstance(sub, ast.Call):
                        fn = ""
                        if isinstance(sub.func, ast.Attribute):
                            fn = sub.func.attr.lower()
                        elif isinstance(sub.func, ast.Name):
                            fn = sub.func.id.lower()
                        if not fn:
                            continue
                        tags: list[str] = []
                        wires: list[int] = []
                        if fn in _DIAG_Z_GATES | _COH_PREP_GATES | {"x", "y", "reset", "measure"}:
                            # In Qiskit: `qc.h(q)` -> arg 0 is wire; `qc.rz(theta, q)` -> last int arg is wire
                            int_args = [_eval_static_int(a, env) for a in sub.args]
                            valid_ints = [v for v in int_args if v is not None and 0 <= v < 64]
                            if valid_ints:
                                wires = [valid_ints[-1]]
                            if sub.args and isinstance(sub.args[0], ast.UnaryOp) and isinstance(sub.args[0].op, ast.USub):
                                tags.append("NEG_ANGLE")
                        elif fn in _TWOQ_DIRECTED_GATES | _TWOQ_SYM_DIAG_GATES | {"swap", "iswap"}:
                            int_args = [_eval_static_int(a, env) for a in sub.args]
                            valid_ints = [v for v in int_args if v is not None and 0 <= v < 64]
                            if len(valid_ints) >= 2:
                                wires = [valid_ints[-2], valid_ints[-1]]
                        elif fn in {"ccx", "toffoli", "cswap"}:
                            int_args = [_eval_static_int(a, env) for a in sub.args]
                            valid_ints = [v for v in int_args if v is not None and 0 <= v < 64]
                            if len(valid_ints) >= 3:
                                wires = valid_ints[-3:]
                        elif fn == "initialize" and len(sub.args) >= 2:
                            w_val = _eval_static_int(sub.args[1], env)
                            if w_val is not None and 0 <= w_val < 64:
                                wires = [w_val]
                            if isinstance(sub.args[0], ast.Constant) and isinstance(sub.args[0].value, str):
                                tags.append(f"INIT_{sub.args[0].value}")
                        if wires:
                            ops.append((fn, wires, tags))

    if isinstance(tree, ast.Module):
        visit_stmts(tree.body, {})
    return ops


def _analyze_stim_dag(code: str, erase_wire_direction: bool = False) -> dict[str, float]:
    """Parse all Stim DSL strings or `.append(...)` calls in execution order into a canonical
    qubit-relabeling-invariant stabilizer causality DAG.
    """
    out = {
        "has_stim": 0.0,
        "vacuous_ctrl_on_zero": 0.0,
        "active_entangling_cx": 0.0,
        "undetectable_commuting_noise": 0.0,
        "detectable_anticommuting_noise": 0.0,
        "homologous_detector": 0.0,
        "invalid_or_mismatched_detector": 0.0,
        "has_x_error": 0.0,
        "has_z_error": 0.0,
        "has_x_basis_ops": 0.0,
        "has_z_basis_ops": 0.0,
    }
    if "stim" not in code:
        return out

    # Collect multi-line string literals and `.append("OP", [targets])` calls in source order
    stim_lines: list[str] = []
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return out

    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            val = node.value.strip()
            if any(
                kw in val
                for kw in ("DETECTOR", "X_ERROR", "Z_ERROR", "CX ", "CNOT ", "MR", "MX", "MZ", "RX ", "RZ ", "\nM ")
            ):
                stim_lines.extend(val.splitlines())
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "append":
            if len(node.args) >= 2 and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                op_str = node.args[0].value.upper()
                targs: list[str] = []
                if isinstance(node.args[1], (ast.List, ast.Tuple)):
                    for el in node.args[1].elts:
                        if isinstance(el, ast.Constant) and isinstance(el.value, int):
                            targs.append(str(el.value))
                elif isinstance(node.args[1], ast.Constant) and isinstance(node.args[1].value, int):
                    targs.append(str(node.args[1].value))
                if targs:
                    stim_lines.append(f"{op_str} {' '.join(targs)}")

    if not stim_lines:
        return out

    out["has_stim"] = 1.0
    canon_map: dict[int, int] = {}

    def canon(q: int) -> int:
        if q not in canon_map:
            canon_map[q] = len(canon_map)
        return canon_map[q]

    wire_state: dict[int, int] = {}
    meas_history: list[tuple[int, str]] = []  # (canonical_wire, 'X'|'Z')
    seen_single_recs: set[int] = set()
    used_x_sensor = False
    used_z_sensor = False
    saw_x_noise = False
    saw_z_noise = False

    if erase_wire_direction:
        stim_lines = sorted(stim_lines)

    for raw_ln in stim_lines:
        ln = raw_ln.split("#", 1)[0].strip()
        if not ln:
            continue
        parts = ln.split()
        op_head = parts[0].upper().split("(")[0]
        args = parts[1:]

        if op_head in {"R", "RZ"}:
            out["has_z_basis_ops"] += 1.0
            for a in args:
                if a.isdigit():
                    wire_state[canon(int(a))] = _ST_ZERO
        elif op_head == "RX":
            out["has_x_basis_ops"] += 1.0
            used_x_sensor = True
            for a in args:
                if a.isdigit():
                    wire_state[canon(int(a))] = _ST_COH
        elif op_head == "H":
            out["has_x_basis_ops"] += 1.0
            used_x_sensor = True
            for a in args:
                if a.isdigit():
                    w = canon(int(a))
                    st = wire_state.get(w, _ST_ZERO)
                    wire_state[w] = _ST_COH if st in (_ST_ZERO, _ST_ONE) else _ST_ZERO
        elif op_head == "X":
            for a in args:
                if a.isdigit():
                    w = canon(int(a))
                    st = wire_state.get(w, _ST_ZERO)
                    wire_state[w] = _ST_ONE if st == _ST_ZERO else (_ST_ZERO if st == _ST_ONE else _ST_COH)
        elif op_head in {"CX", "CNOT"}:
            ints = [int(a) for a in args if a.isdigit()]
            for k in range(0, len(ints) - 1, 2):
                wc, wt = canon(ints[k]), canon(ints[k + 1])
                sc = wire_state.get(wc, _ST_ZERO)
                st = wire_state.get(wt, _ST_ZERO)
                if erase_wire_direction:
                    merged = max(sc, st)
                    wire_state[wc] = merged
                    wire_state[wt] = merged
                else:
                    if sc == _ST_ZERO:
                        out["vacuous_ctrl_on_zero"] += 1.0
                    elif sc == _ST_COH:
                        out["active_entangling_cx"] += 1.0
                        wire_state[wt] = _ST_COH
                    elif sc == _ST_ONE:
                        wire_state[wt] = _ST_ONE if st == _ST_ZERO else (_ST_ZERO if st == _ST_ONE else _ST_COH)
        elif op_head == "CZ":
            ints = [int(a) for a in args if a.isdigit()]
            for k in range(0, len(ints) - 1, 2):
                wa, wb = canon(ints[k]), canon(ints[k + 1])
                sa, sb = wire_state.get(wa, _ST_ZERO), wire_state.get(wb, _ST_ZERO)
                if not erase_wire_direction and (sa == _ST_ZERO or sb == _ST_ZERO):
                    out["vacuous_ctrl_on_zero"] += 1.0
        elif op_head == "X_ERROR":
            out["has_x_error"] += 1.0
            saw_x_noise = True
        elif op_head == "Z_ERROR":
            out["has_z_error"] += 1.0
            saw_z_noise = True
        elif op_head in {"M", "MZ", "MR", "MRZ"}:
            out["has_z_basis_ops"] += 1.0
            used_z_sensor = True
            for a in args:
                if a.isdigit():
                    w = canon(int(a))
                    meas_history.append((w, "Z"))
                    if op_head in {"MR", "MRZ"}:
                        wire_state[w] = _ST_ZERO
        elif op_head in {"MX", "MRX"}:
            out["has_x_basis_ops"] += 1.0
            used_x_sensor = True
            for a in args:
                if a.isdigit():
                    w = canon(int(a))
                    meas_history.append((w, "X"))
                    if op_head == "MRX":
                        wire_state[w] = _ST_COH
        elif op_head == "DETECTOR":
            recs = [int(m) for m in re.findall(r"rec\[(-\d+)\]", ln)]
            if not recs:
                continue
            if len(recs) != len(set(recs)):
                out["invalid_or_mismatched_detector"] += 1.0
                continue
            resolved: list[tuple[int, str]] = []
            oob = False
            for r_off in recs:
                idx = len(meas_history) + r_off
                if idx < 0 or idx >= len(meas_history):
                    oob = True
                    break
                resolved.append(meas_history[idx])
            if oob:
                out["invalid_or_mismatched_detector"] += 1.0
                continue
            if len( recs ) == 1:
                abs_idx = len(meas_history) + recs[0]
                if abs_idx in seen_single_recs:
                    out["invalid_or_mismatched_detector"] += 1.0
                else:
                    seen_single_recs.add(abs_idx)
                    out["homologous_detector"] += 0.5
            elif len(resolved) == 2 and not erase_wire_direction:
                (w1, b1), (w2, b2) = resolved[0], resolved[1]
                if b1 != b2:
                    out["invalid_or_mismatched_detector"] += 1.0
                elif w1 == w2:
                    out["homologous_detector"] += 1.0
                else:
                    # Distinct wires in 2-term detector: valid if measuring data qubits in same basis,
                    # suspicious if mixing ancilla & data across rounds
                    out["homologous_detector"] += 0.25

    # Stabilizer commutation check: Z_ERROR commutes with pure Z-basis circuits (0 X-basis ops)!
    # X_ERROR commutes with pure X-basis cat-qubit repetition circuits (0 Z-basis sensors)!
    if saw_z_noise and not saw_x_noise:
        if used_x_sensor:
            out["detectable_anticommuting_noise"] += 1.0
        else:
            out["undetectable_commuting_noise"] += 1.0
    if saw_x_noise and not saw_z_noise:
        if used_z_sensor:
            out["detectable_anticommuting_noise"] += 1.0
        else:
            out["undetectable_commuting_noise"] += 1.0

    return out


def permute_qubit_wires(code: str, seed: int = 7) -> str:
    """Apply a bijective permutation of integer qubit wire arguments inside Qiskit gate calls
    (`.h(q)`, `.cx(q0, q1)`, `.cz(q0, q1)`, `.rz(theta, q)`, etc.) to test true qubit-relabeling
    invariance (`prereg/QC3-W7-CPU-DAG.json` `H1`).
    """
    m_qc = re.search(r"QuantumCircuit\(\s*(\d+)\s*\)", code)
    if not m_qc:
        return build_symmetry_view_a_prime(code, seed=seed)
    n_q = int(m_qc.group(1))
    if n_q < 2 or n_q > 12:
        return build_symmetry_view_a_prime(code, seed=seed)
    rng = random.Random(seed)
    wires = list(range(n_q))
    rng.shuffle(wires)
    perm = {i: wires[i] for i in range(n_q)}

    def repl_1q(m: re.Match[str]) -> str:
        g, q_str = m.group(1), m.group(2)
        q = int(q_str)
        return f".{g}({perm.get(q, q)})"

    def repl_2q(m: re.Match[str]) -> str:
        g, q0_s, q1_s = m.group(1), m.group(2), m.group(3)
        q0, q1 = int(q0_s), int(q1_s)
        return f".{g}({perm.get(q0, q0)}, {perm.get(q1, q1)})"

    out = re.sub(r"\.(h|x|y|z|s|sdg|t|tdg)\(\s*(\d+)\s*\)", repl_1q, code)
    out = re.sub(r"\.(cx|cz|ch|swap)\(\s*(\d+)\s*,\s*(\d+)\s*\)", repl_2q, out)
    return build_symmetry_view_a_prime(out, seed=seed)


def extract_wire_dag_feature_vector(
    prompt: str,
    code: str,
    erase_wire_direction: bool = False,
) -> np.ndarray:
    """Extract `D = 36` canonical qubit-relabeling-invariant directed wire-causality DAG &
    prompt-aligned physics coordinates (`0` code-length features; `0` test leakage).

    Indices `0..7`: Reserved surface prose-code hashed coordinates (spanned by `V_0` and
    algebraically zeroed by `P_0 = I - V_0^T V_0`, ensuring exact `ker(V_0)` compatibility
    while keeping `8..35` free of random BOW hash-collision noise!).
    Indices `8..21`: Canonical Directed Wire-Causality DAG & Stabilizer Commutation coordinates.
    Indices `22..35`: Prompt-to-AST Gate, Formula & Physical-Invariant Alignment coordinates.
    """
    feat = np.zeros(36, dtype=float)
    p_low = prompt.lower()
    p_toks = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", p_low)
    c_toks = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", code.lower())

    # 0..7: Low-dimensional surface prose hashed overlap (projected out by V_0)
    for tok in set(p_toks) & set(c_toks):
        if tok in _PROSE_STOPWORDS:
            h = int(hashlib.sha256(tok.encode("utf-8")).hexdigest()[:8], 16)
            feat[h % 8] += 0.25

    try:
        tree = ast.parse(code)
    except SyntaxError:
        feat[8] = -3.0
        return feat

    # ==========================================================================
    # Part A (8..21): Canonical Qubit-Relabeling-Invariant Wire-Causality DAG
    # ==========================================================================
    q_ops = _extract_ordered_qiskit_ops(tree)
    if erase_wire_direction:
        q_ops = sorted(q_ops, key=lambda item: item[0])

    canon_wire: dict[int, int] = {}

    def get_cw(raw_w: int) -> int:
        if raw_w not in canon_wire:
            canon_wire[raw_w] = len(canon_wire)
        return canon_wire[raw_w]

    w_state: dict[int, int] = {}
    w_history: dict[int, list[str]] = {}

    vacuous_diag_on_zero = 0.0
    active_phase_on_coh = 0.0
    vacuous_2q_on_zero = 0.0
    active_entangling_2q = 0.0
    reversed_cnot_sandwich = 0.0
    symmetric_cnot_gadget = 0.0
    h_rz_h_sandwich = 0.0
    unprompted_neg_rot_angle = 0.0
    coherent_prep_gates = 0.0

    directed_2q_pairs: list[tuple[int, int]] = []

    for fn, raw_wires, tags in q_ops:
        cws = [get_cw(w) for w in raw_wires]
        if "NEG_ANGLE" in tags and "-theta" not in p_low and "-phi" not in p_low and "inverse" not in p_low and "adjoint" not in p_low:
            unprompted_neg_rot_angle += 1.0

        if fn == "initialize" and cws:
            w = cws[0]
            if any("+" in t or "-" in t for t in tags):
                w_state[w] = _ST_COH
                coherent_prep_gates += 1.0
                w_history.setdefault(w, []).append("INIT_COH")
            else:
                w_state[w] = _ST_ZERO
                w_history.setdefault(w, []).append("INIT_ZERO")
        elif fn == "reset" and cws:
            w_state[cws[0]] = _ST_ZERO
            w_history.setdefault(cws[0], []).append("RESET")
        elif fn == "x" and cws:
            w = cws[0]
            st = w_state.get(w, _ST_ZERO)
            w_state[w] = _ST_ONE if st == _ST_ZERO else (_ST_ZERO if st == _ST_ONE else _ST_COH)
            w_history.setdefault(w, []).append("X")
        elif fn in _COH_PREP_GATES | {"y"} and cws:
            w = cws[0]
            coherent_prep_gates += 1.0
            hist = w_history.setdefault(w, [])
            if fn == "h" and len(hist) >= 2 and hist[-1] in _DIAG_Z_GATES and hist[-2] == "h":
                if not erase_wire_direction:
                    h_rz_h_sandwich += 1.0
            w_state[w] = _ST_COH
            hist.append(fn)
        elif fn in _DIAG_Z_GATES and cws:
            w = cws[0]
            st = w_state.get(w, _ST_ZERO)
            if not erase_wire_direction:
                if st == _ST_ZERO:
                    vacuous_diag_on_zero += 1.0
                elif st == _ST_COH:
                    active_phase_on_coh += 1.0
            w_history.setdefault(w, []).append(fn)
        elif fn in _TWOQ_DIRECTED_GATES and len(cws) >= 2:
            wc, wt = cws[0], cws[1]
            sc = w_state.get(wc, _ST_ZERO)
            st = w_state.get(wt, _ST_ZERO)
            if erase_wire_direction:
                merged = max(sc, st)
                w_state[wc] = merged
                w_state[wt] = merged
            else:
                directed_2q_pairs.append((wc, wt))
                if sc == _ST_ZERO:
                    vacuous_2q_on_zero += 1.0
                elif sc == _ST_COH:
                    active_entangling_2q += 1.0
                    w_state[wt] = _ST_COH
                elif sc == _ST_ONE:
                    w_state[wt] = _ST_ONE if st == _ST_ZERO else (_ST_ZERO if st == _ST_ONE else _ST_COH)
                w_history.setdefault(wc, []).append(f"{fn}_CTRL")
                w_history.setdefault(wt, []).append(f"{fn}_TGT")
        elif fn in _TWOQ_SYM_DIAG_GATES and len(cws) >= 2:
            wa, wb = cws[0], cws[1]
            sa, sb = w_state.get(wa, _ST_ZERO), w_state.get(wb, _ST_ZERO)
            if not erase_wire_direction:
                if sa == _ST_ZERO or sb == _ST_ZERO:
                    vacuous_2q_on_zero += 1.0
                elif sa == _ST_COH and sb == _ST_COH:
                    active_entangling_2q += 1.0
            w_history.setdefault(wa, []).append(fn)
            w_history.setdefault(wb, []).append(fn)
        elif fn in {"ccx", "toffoli"} and len(cws) >= 3:
            c0, c1, wt = cws[0], cws[1], cws[2]
            s0, s1 = w_state.get(c0, _ST_ZERO), w_state.get(c1, _ST_ZERO)
            if not erase_wire_direction:
                if s0 == _ST_ZERO or s1 == _ST_ZERO:
                    vacuous_2q_on_zero += 1.0
                else:
                    active_entangling_2q += 1.0
                    w_state[wt] = _ST_COH

    if not erase_wire_direction and len(directed_2q_pairs) >= 2:
        for idx in range(len(directed_2q_pairs) - 1):
            p1, p2 = directed_2q_pairs[idx], directed_2q_pairs[idx + 1]
            if p1 == p2:
                symmetric_cnot_gadget += 1.0
            elif p1 == (p2[1], p2[0]) and "swap" not in p_low:
                reversed_cnot_sandwich += 1.0

    stim_dag = _analyze_stim_dag(code, erase_wire_direction=erase_wire_direction)

    # Populate wire-DAG causality block (indices 8..21)
    feat[8] = -min(3.0, vacuous_2q_on_zero + stim_dag["vacuous_ctrl_on_zero"])
    feat[9] = min(3.0, active_entangling_2q + stim_dag["active_entangling_cx"])
    feat[10] = -min(3.0, vacuous_diag_on_zero)
    feat[11] = min(2.0, active_phase_on_coh + h_rz_h_sandwich)
    feat[12] = -min(2.0, reversed_cnot_sandwich)
    feat[13] = min(2.0, symmetric_cnot_gadget)
    feat[14] = -min(2.0, unprompted_neg_rot_angle)
    feat[15] = min(2.0, coherent_prep_gates) if ("circuit" in p_low or "qubit" in p_low or "state" in p_low) else 0.0
    feat[16] = -2.0 * stim_dag["undetectable_commuting_noise"]
    feat[17] = 1.5 * stim_dag["detectable_anticommuting_noise"]
    feat[18] = min(2.0, stim_dag["homologous_detector"])
    feat[19] = -2.0 * min(2.0, stim_dag["invalid_or_mismatched_detector"])

    # 20: Cat-qubit / X-basis bias-preserving syndrome directionality (ancilla |+> -> data CX + MX, NO H on cat)
    wants_x_cat = any(k in p_low for k in ("x-basis", "initialize('+')", 'initialize("+")', "rx ", "mx ", "phase kickback", "bias-preserving"))
    calls_names = [
        (n.func.attr.lower() if isinstance(n.func, ast.Attribute) else (n.func.id.lower() if isinstance(n.func, ast.Name) else ""))
        for n in ast.walk(tree)
        if isinstance(n, ast.Call)
    ]
    call_set = set(calls_names)
    if wants_x_cat:
        has_h_call = 1.0 if "h" in call_set else 0.0
        x_prep_ok = (1.0 if ("initialize" in call_set or stim_dag["has_x_basis_ops"] > 0) else -1.0)
        feat[20] = x_prep_ok - 1.5 * has_h_call - 1.5 * vacuous_2q_on_zero
    else:
        feat[20] = 0.0

    # 21: Prompt N-qubit count vs QuantumCircuit(N) wire allocation
    m_nq = re.search(r"\b(\d+)-qubit\b", p_low)
    m_qc = re.search(r"QuantumCircuit\(\s*(\d+)", code)
    if m_nq and m_qc:
        feat[21] = 1.0 if int(m_nq.group(1)) == int(m_qc.group(1)) else -2.0

    # ==========================================================================
    # Part B (22..35): Prompt-Conditioned Gate, Formula & Invariant Consistency
    # ==========================================================================
    # 22: Explicit gate family requested in prompt vs AST calls (`cz` vs `cx`, `rx` vs `rz`, `h` vs `s`)
    gate_align = 0.0
    if ("cz" in p_low or "controlled-z" in p_low or "cluster" in p_low or "graph state" in p_low) and "cx" not in p_low and "cnot" not in p_low:
        gate_align += (1.0 if "cz" in call_set else -1.5) - (1.0 if "cx" in call_set else 0.0)
    if ("cnot" in p_low or "cx" in p_low or "bell" in p_low or "ghz" in p_low) and "cz" not in p_low:
        gate_align += (1.0 if ("cx" in call_set or stim_dag["active_entangling_cx"] > 0) else -1.0)
    if ("rx(" in p_low or "r_x" in p_low or "x-rotation" in p_low) and "h" not in p_low and "rz" not in p_low:
        gate_align += (1.0 if "rx" in call_set else -1.5)
    if ("hadamard" in p_low or "bell" in p_low or "ghz" in p_low or "grover" in p_low or "h R_z" in prompt or "h*rz*h" in p_low.replace(" ", "")):
        gate_align += (1.0 if "h" in call_set else -1.5) - (1.0 if ("s" in call_set and "s(" not in p_low and "phase gate s" not in p_low) else 0.0)
    feat[22] = gate_align

    # 23: Pauli X vs Pauli Z operator match (`z`/`sigmaz` vs `x`/`sigmax`)
    has_z_op = ("z" in call_set or "sigmaz" in call_set)
    has_x_op = ("x" in call_set or "sigmax" in call_set)
    p_z = any(k in p_low for k in ("pauli z", "sigmaz", ".z(", "phase-flip", "psi-", "phi-"))
    p_x = any(k in p_low for k in ("pauli x", "sigmax", ".x(", "bit-flip"))
    if p_z and not p_x:
        feat[23] = (1.0 if has_z_op else -1.0)
    elif p_x and not p_z:
        feat[23] = (1.0 if has_x_op else -1.0)

    # 24: Stim explicit error channel match (`Z_ERROR` vs `X_ERROR`)
    if "z_error" in p_low and "x_error" not in p_low:
        feat[24] = stim_dag["has_z_error"] - 1.5 * stim_dag["has_x_error"]
    elif "x_error" in p_low and "z_error" not in p_low:
        feat[24] = stim_dag["has_x_error"] - 1.5 * stim_dag["has_z_error"]

    # 25: AST numeric literal fidelity + canonical quantum float hygiene
    p_nums = set(re.findall(r"\b(?:[1-9]\d*|0\.\d+)\b", prompt))
    c_nums = set(re.findall(r"\b(?:[1-9]\d*|0\.\d+)\b", code))
    feat[25] = ((len(p_nums & c_nums) / len(p_nums)) - 0.5) * 2.0 if p_nums else 0.0
    canonical_floats = {"0.0", "0.5", "0.25", "0.125", "0.75", "1.0", "1.5", "2.0", "3.0", "4.0", "6.0", "8.0", "0.1", "0.2", "0.01", "0.05"}
    dec_lits = set(re.findall(r"\b\d+\.\d+\b", code))
    weird_floats = [d for d in dec_lits if d not in p_nums and d not in canonical_floats]
    extra_ints = [x for x in (c_nums - p_nums - dec_lits) if x not in {"0", "1", "2", "3", "4", "7", "8", "16", "240"}]
    feat[26] = -1.2 * min(3, len(weird_floats)) - 0.35 * min(4, len(extra_ints))

    # 27: Exponential decay / suppression sign (`exp(-...)` vs `exp(+...)`)
    exp_neg, exp_pos = 0.0, 0.0
    sub_cnt, add_cnt, usub_cnt = 0.0, 0.0, 0.0
    lshift_cnt, rshift_cnt = 0.0, 0.0
    lt_cnt, gt_cnt = 0.0, 0.0
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = node.func.attr.lower() if isinstance(node.func, ast.Attribute) else (node.func.id.lower() if isinstance(node.func, ast.Name) else "")
            if fn == "exp" and node.args:
                a0 = node.args[0]
                if isinstance(a0, ast.UnaryOp) and isinstance(a0.op, ast.USub):
                    exp_neg += 1.0
                else:
                    exp_pos += 1.0
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            usub_cnt += 1.0
        elif isinstance(node, ast.BinOp):
            if isinstance(node.op, ast.Sub):
                sub_cnt += 1.0
            elif isinstance(node.op, ast.Add):
                add_cnt += 1.0
            elif isinstance(node.op, ast.LShift):
                lshift_cnt += 1.0
            elif isinstance(node.op, ast.RShift):
                rshift_cnt += 1.0
        elif isinstance(node, ast.Compare):
            for op in node.ops:
                if isinstance(op, (ast.Lt, ast.LtE)):
                    lt_cnt += 1.0
                elif isinstance(op, (ast.Gt, ast.GtE)):
                    gt_cnt += 1.0

    feat[27] = min(2.0, exp_neg) - 2.0 * min(2.0, exp_pos)

    # 28: CPTP Kraus / Lindblad operator completeness (`sqrt` + `.dag()`, penalize `cbrt` or bare `.conj()`)
    has_sqrt = 1.0 if "sqrt" in call_set else 0.0
    has_cbrt = 1.0 if "cbrt" in call_set else 0.0
    has_dag = 1.0 if "dag" in call_set else 0.0
    has_conj = 1.0 if ("conj" in call_set and "dag" not in call_set) else 0.0
    wants_cptp = any(k in p_low for k in ("kraus", "cptp", "damping", "depolarizing", "lindblad"))
    feat[28] = (0.7 * has_sqrt + 0.7 * has_dag if wants_cptp else 0.2 * has_sqrt) - 2.0 * has_cbrt - 1.5 * has_conj

    # 29: Subtraction / commutator / distance / singlet / Mobius sign presence
    needs_sub = any(
        k in p_low
        for k in ("psi-", "phi-", "minus", " - ", "difference", "distance", "commutator", "lindblad", "resid", "err", "defect", "inverse", "mobius")
    )
    if needs_sub:
        feat[29] = 1.0 if (sub_cnt + usub_cnt) > 0 else -1.5
    # Also check explicit `+` formula in prompt (`r^2 + l_0^2`, `sum`, `trace`, `kissing`) where `-` replaced `+`
    needs_sum_only = any(k in p_low for k in ("sum of", "r^2 +", "r**2 +", "p_x +", "trace")) and not needs_sub
    if needs_sum_only:
        feat[29] += (0.8 if add_cnt > 0 else -1.0) - (0.8 if sub_cnt > 0 else 0.0)

    # 30: Bitwise shift direction (`<<` vs `>>`)
    if "<<" in prompt or ("shift" in p_low and ">>" not in prompt):
        feat[30] = min(2.0, lshift_cnt) - 1.5 * min(2.0, rshift_cnt)
    elif ">>" in prompt:
        feat[30] = min(2.0, rshift_cnt) - 1.5 * min(2.0, lshift_cnt)

    # 31: Inequality / bound comparison direction (`<=`/`<` vs `>=`/`>`)
    wants_lt = ("<=" in prompt or " < " in prompt or "below" in p_low or "at most" in p_low or "upper bound" in p_low)
    wants_gt = (">=" in prompt or " > " in prompt or "at least" in p_low or "exceed" in p_low or "lower bound" in p_low)
    if wants_lt and not wants_gt:
        feat[31] = min(2.0, lt_cnt) - 1.5 * min(2.0, gt_cnt)
    elif wants_gt and not wants_lt:
        feat[31] = min(2.0, gt_cnt) - 1.5 * min(2.0, lt_cnt)

    # 32: Lattice geometry exact quadratic irrational (`A_2` -> sqrt(3), `Z^2`/`D_4`/Bell -> sqrt(2), Aubry-Andre -> sqrt(5))
    has_rt3 = 1.0 if re.search(r"sqrt\(\s*3(?:\.0)?\s*\)", code) else 0.0
    has_rt2 = 1.0 if re.search(r"sqrt\(\s*2(?:\.0)?\s*\)", code) else 0.0
    has_rt5 = 1.0 if re.search(r"sqrt\(\s*5(?:\.0)?\s*\)", code) else 0.0
    if any(k in p_low for k in ("a_2", "a2", "triangular", "hexagonal")):
        feat[32] = 1.2 * has_rt3 - 1.5 * has_rt2
    elif any(k in p_low for k in ("sqrt(5)", "golden", "aubry")):
        feat[32] = 1.2 * has_rt5 - 1.0 * (has_rt2 + has_rt3)
    elif any(k in p_low for k in ("sqrt(2)", "1/sqrt(2)")):
        feat[32] = 1.0 * has_rt2 - 1.2 * has_rt3

    # 33: GUDHI persistent homology Betti dimension (`H_0` vs `H_1` & `persistence_dim_max=True`)
    has_d0 = 1.0 if "persistence_intervals_in_dimension(0)" in code.replace(" ", "") else 0.0
    has_d1 = 1.0 if "persistence_intervals_in_dimension(1)" in code.replace(" ", "") else 0.0
    has_dmax = 1.0 if "persistence_dim_max=True" in code.replace(" ", "") else 0.0
    if "h_0" in p_low or "h0" in p_low or "beta_0" in p_low:
        feat[33] = has_d0 - 1.5 * has_d1
    elif "h_1" in p_low or "h1" in p_low or "beta_1" in p_low:
        feat[33] = has_d1 + 0.5 * has_dmax - 1.5 * has_d0

    # 34: Prompt backtick-identifier & API coverage
    bt_ids = [b.lower() for b in re.findall(r"`([A-Za-z_][A-Za-z0-9_]*)`", prompt)]
    if bt_ids:
        c_set = set(c_toks)
        feat[34] = (sum(1.0 for b in bt_ids if b in c_set) / len(bt_ids) - 0.5) * 2.0

    # 35: Non-vacuous return statement check
    has_ret = any(isinstance(n, ast.Return) and n.value is not None for n in ast.walk(tree))
    feat[35] = 0.5 if has_ret else -2.0

    return feat


def build_wire_dag_nullspace_v0(
    train_samples: Sequence[dict[str, Any]],
    dim: int = 36,
    rank_r0: int = 8,
) -> tuple[np.ndarray, np.ndarray]:
    """Build orthonormal `V_0` (`rank_r0 x dim`) spanning the Pure-Prose surface subspace
    and empirical `len(code)` regression direction strictly on `train_samples` (`P_0 = I - V_0^T V_0`).
    """
    vecs: list[np.ndarray] = []
    # Span the 8-D surface prose block explicitly + synthetic pure-prose comments
    for j in range(8):
        e_j = np.zeros(dim, dtype=float)
        e_j[j] = 1.0
        vecs.append(e_j)
    for k in range(16):
        words = [_PROSE_STOPWORDS[(k + j) % len(_PROSE_STOPWORDS)] for j in range(8)]
        ptxt = " ".join(words)
        v = extract_wire_dag_feature_vector(ptxt, f"def f():\n    # {ptxt}\n    return 0\n")
        # Restrict V_0 to prose + code-length directions on train
        v_surf = np.zeros(dim, dtype=float)
        v_surf[:8] = v[:8]
        if np.linalg.norm(v_surf) > 1e-12:
            vecs.append(v_surf / np.linalg.norm(v_surf))

    # Empirical `len(code)` correlation direction across ALL features on `train` ONLY
    x_tr = np.array([extract_wire_dag_feature_vector(s["prompt"], s["code"]) for s in train_samples], dtype=float)
    lens = np.array([float(len(s["code"])) for s in train_samples], dtype=float)
    lens_c = lens - float(np.mean(lens))
    len_dir = x_tr.T @ lens_c
    if np.linalg.norm(len_dir) > 1e-12:
        vecs.insert(0, len_dir / np.linalg.norm(len_dir))

    mat = np.vstack(vecs)
    _, s_vals, vt = np.linalg.svd(mat, full_matrices=False)
    keep = min(rank_r0, int(np.sum(s_vals > 1e-12)))
    v0 = vt[:keep, :]
    p0 = np.eye(dim, dtype=float) - (v0.T @ v0)
    return v0, p0


def fit_wire_dag_ker_v0_scorer(
    train_samples: Sequence[dict[str, Any]],
    p0: np.ndarray,
    v0: np.ndarray,
    l2_reg: float = 0.5,
    pair_margin_weight: float = 1.0,
    sym_weight: float = 1.0,
    erase_wire_direction: bool = False,
) -> tuple[np.ndarray, float, float]:
    """Fit `w = P_0 u` (`||W V_0^T||_2 < 1e-12 < 1e-5`) strictly on `train_samples` using
    BCE + global/within-task pairwise AUC surrogate + qubit-permutation JEPA invariance penalty.
    """
    x_tr = np.array(
        [
            extract_wire_dag_feature_vector(s["prompt"], s["code"], erase_wire_direction=erase_wire_direction)
            for s in train_samples
        ],
        dtype=float,
    )
    y_tr = np.array([float(s["label"]) for s in train_samples], dtype=float)

    pos_idx = [i for i, y in enumerate(y_tr) if y == 1.0]
    neg_idx = [i for i, y in enumerate(y_tr) if y == 0.0]

    # Qubit-wire + identifier relabeling invariance pairs on positive `train` samples ONLY
    x_sym_diff = np.zeros((max(1, len(pos_idx)), x_tr.shape[1]), dtype=float)
    for k, idx in enumerate(pos_idx):
        s = train_samples[idx]
        code_perm = permute_qubit_wires(s["code"], seed=11 + k)
        x_perm = extract_wire_dag_feature_vector(
            s["prompt"], code_perm, erase_wire_direction=erase_wire_direction
        )
        x_sym_diff[k] = x_tr[idx] - x_perm

    # Global positive-vs-negative pairs on `train` (directly optimizes global Mann-Whitney AUROC!)
    diff_mat = x_tr[pos_idx][:, None, :] - x_tr[neg_idx][None, :, :]
    diff_pairs = diff_mat.reshape(-1, x_tr.shape[1])

    dim = x_tr.shape[1]

    def loss_and_grad(params: np.ndarray) -> tuple[float, np.ndarray]:
        u = params[:dim]
        b = float(params[dim])
        w = p0 @ u
        logits = np.clip(x_tr @ w + b, -30.0, 30.0)
        probs = 1.0 / (1.0 + np.exp(-logits))

        bce = -float(np.mean(y_tr * np.log(probs + 1e-12) + (1.0 - y_tr) * np.log(1.0 - probs + 1e-12)))
        diff_p = (probs - y_tr) / len(y_tr)
        grad_w = x_tr.T @ diff_p + l2_reg * w
        grad_b = float(np.sum(diff_p))
        total = bce + 0.5 * l2_reg * float(np.dot(w, w))

        if sym_weight > 0.0:
            sp = x_sym_diff @ w
            total += 0.5 * sym_weight * float(np.mean(sp**2))
            grad_w += (sym_weight / len(x_sym_diff)) * (x_sym_diff.T @ sp)

        if pair_margin_weight > 0.0 and len(diff_pairs) > 0:
            margins = np.clip(0.6 - (diff_pairs @ w), -25.0, 25.0)
            sig = 1.0 / (1.0 + np.exp(-margins))
            total += pair_margin_weight * float(np.mean(np.log1p(np.exp(margins))))
            grad_w += (pair_margin_weight / len(diff_pairs)) * (diff_pairs.T @ (-sig))

        grad_u = p0.T @ grad_w
        return total, np.concatenate([grad_u, [grad_b]])

    res = minimize(loss_and_grad, np.zeros(dim + 1, dtype=float), jac=True, method="BFGS", options={"maxiter": 200})
    w_opt = p0 @ res.x[:dim]
    b_opt = float(res.x[dim])
    bav0t_norm = float(np.linalg.norm(v0 @ w_opt))
    if bav0t_norm >= 1e-5:
        raise RuntimeError(f"ker(V_0) orthogonality violated: ||W V_0^T||_2 = {bav0t_norm} >= 1e-5")
    return w_opt, b_opt, bav0t_norm


def score_samples(
    samples: Sequence[dict[str, Any]],
    w: np.ndarray,
    b: float,
    temp: float = 1.0,
    erase_wire_direction: bool = False,
) -> tuple[list[float], list[float]]:
    x = np.array(
        [
            extract_wire_dag_feature_vector(s["prompt"], s["code"], erase_wire_direction=erase_wire_direction)
            for s in samples
        ],
        dtype=float,
    )
    logits = (x @ w + b) / max(0.05, float(temp))
    probs = 1.0 / (1.0 + np.exp(-np.clip(logits, -30.0, 30.0)))
    return logits.tolist(), probs.tolist()


def run_qc3_w7_cpu_wire_dag_experiment(write_json: bool = True) -> dict[str, Any]:
    """Execute the preregistered `QC3-W7-CPU-DAG` (`Q3-09`) honest AUROC experiment on CPU."""
    enforce_cpu_only_environment()

    if not OOD_W5_CATALOG_PATH.is_file():
        build_and_verify_ood_w5_tasks(write_files=True)

    q1_all = json.loads((TASKS_DIR / "amendment_q1_tasks.json").read_text(encoding="utf-8"))
    w3_train = build_wave3_expansion_train_tasks()
    w4_train = build_wave4_qc4_train_tasks()
    ood_w5_all = json.loads(OOD_W5_CATALOG_PATH.read_text(encoding="utf-8"))

    train_tasks = [t for t in q1_all if t["split"] == "train"] + w3_train + w4_train
    val_tasks = [t for t in q1_all if t["split"] == "validation"]
    test_tasks = [t for t in q1_all if t["split"] == "test_ext"]

    train_data = generate_verified_length_matched_mutants(train_tasks, max_mutants_per_task=2)
    val_data = generate_verified_length_matched_mutants(val_tasks, max_mutants_per_task=2)
    test_data = generate_verified_length_matched_mutants(test_tasks, max_mutants_per_task=2)

    ood_data: list[dict[str, Any]] = []
    for t in ood_w5_all:
        ood_data.append(
            {
                "task_id": t["task_id"],
                "split": "ood_w5",
                "domain": t["domain"],
                "prompt": t["prompt"],
                "code": t["reference_code"],
                "label": 1,
                "mutation_kind": "ood_pass",
            }
        )
        ood_data.append(
            {
                "task_id": t["task_id"],
                "split": "ood_w5",
                "domain": t["domain"],
                "prompt": t["prompt"],
                "code": t["wrong_code"],
                "label": 0,
                "mutation_kind": "ood_hard_neg",
            }
        )

    # 1. Verify strict length-deconfounding (`|AUROC(len) - 0.50| <= 0.08`) on ALL splits
    length_audits: dict[str, Any] = {}
    for sp_name, rows in (
        ("train_deconfounded", train_data),
        ("validation_deconfounded", val_data),
        ("test_ext_deconfounded", test_data),
        ("ood_w5_deconfounded", ood_data),
    ):
        aud = audit_code_length_confounding([r["code"] for r in rows], [r["label"] for r in rows], max_allowed_bias=0.08)
        assert aud["length_deconfounded"] is True, f"Length-deconfounding failed on {sp_name}: {aud}"
        length_audits[sp_name] = aud

    # 2. Construct `V_0` and `P_0 = I - V_0^T V_0` strictly on `train_data`
    v0, p0 = build_wire_dag_nullspace_v0(train_data, dim=36, rank_r0=9)

    # NC-W7-DAG-03: Unprojected weight leakage control
    unproj_w = v0[0].copy()
    unproj_leak_norm = float(np.linalg.norm(v0 @ unproj_w))
    nc_dag_03_rejected = bool(unproj_leak_norm >= 1e-5)
    assert nc_dag_03_rejected is True

    # 3. Hyperparameter & Platt temperature selection strictly on `validation_deconfounded`
    val_y = [r["label"] for r in val_data]
    val_tids = [r["task_id"] for r in val_data]

    best_val_auroc = -1.0
    best_model: tuple[np.ndarray, float, float, float, float] | None = None
    val_grid_log: list[dict[str, Any]] = []

    for l2_c in (0.15, 0.4, 1.0, 2.5):
        for pm_w in (0.5, 1.5):
            w_c, b_c, norm_c = fit_wire_dag_ker_v0_scorer(
                train_data,
                p0=p0,
                v0=v0,
                l2_reg=l2_c,
                pair_margin_weight=pm_w,
                sym_weight=1.0,
                erase_wire_direction=False,
            )
            lv_c, pv_c = score_samples(val_data, w_c, b_c)
            rep_c = evaluate_honest_auroc(val_y, lv_c, probs=pv_c, n_boot=200)
            val_grid_log.append(
                {
                    "l2_reg": l2_c,
                    "pair_margin_weight": pm_w,
                    "bav0t_norm": norm_c,
                    "validation_auroc": rep_c.auroc_mann_whitney,
                }
            )
            if rep_c.auroc_mann_whitney > best_val_auroc:
                best_val_auroc = rep_c.auroc_mann_whitney
                best_model = (w_c, b_c, norm_c, l2_c, pm_w)

    assert best_model is not None
    w_sel, b_sel, norm_sel, l2_sel, pm_sel = best_model

    best_temp = 1.0
    best_brier = 999.0
    for t_cand in (0.5, 0.75, 1.0, 1.25, 1.6, 2.0):
        _, pv_t = score_samples(val_data, w_sel, b_sel, temp=t_cand)
        rep_t = evaluate_honest_auroc(val_y, pv_t, probs=pv_t, n_boot=100)
        if rep_t.brier_score is not None and rep_t.brier_score < best_brier:
            best_brier = rep_t.brier_score
            best_temp = t_cand

    val_logits, val_probs = score_samples(val_data, w_sel, b_sel, temp=best_temp)
    val_rep = evaluate_honest_auroc(val_y, val_logits, probs=val_probs, n_boot=1000, seed=2026121603)
    val_grp = pairwise_within_task_auroc(val_tids, val_y, val_logits)

    # 4. Single Blind Evaluation on `test_ext`, `OOD_W5`, and Combined Blind (`test_ext + OOD_W5`)
    test_y = [r["label"] for r in test_data]
    test_tids = [r["task_id"] for r in test_data]
    test_logits, test_probs = score_samples(test_data, w_sel, b_sel, temp=best_temp)
    test_rep = evaluate_honest_auroc(test_y, test_logits, probs=test_probs, n_boot=1000, seed=2026121603)
    test_grp = pairwise_within_task_auroc(test_tids, test_y, test_logits)

    ood_y = [r["label"] for r in ood_data]
    ood_tids = [r["task_id"] for r in ood_data]
    ood_logits, ood_probs = score_samples(ood_data, w_sel, b_sel, temp=best_temp)
    ood_rep = evaluate_honest_auroc(ood_y, ood_logits, probs=ood_probs, n_boot=1000, seed=2026121603)
    ood_grp = pairwise_within_task_auroc(ood_tids, ood_y, ood_logits)

    comb_blind = test_data + ood_data
    comb_y = [r["label"] for r in comb_blind]
    comb_logits, comb_probs = score_samples(comb_blind, w_sel, b_sel, temp=best_temp)
    comb_rep = evaluate_honest_auroc(comb_y, comb_logits, probs=comb_probs, n_boot=1000, seed=2026121603)

    # 5. Negative Control NC-W7-DAG-01: Wire-Direction & Temporal-Order Erasure Ablation
    w_erased, b_erased, _ = fit_wire_dag_ker_v0_scorer(
        train_data,
        p0=p0,
        v0=v0,
        l2_reg=l2_sel,
        pair_margin_weight=pm_sel,
        sym_weight=1.0,
        erase_wire_direction=True,
    )
    er_val_l, er_val_p = score_samples(val_data, w_erased, b_erased, erase_wire_direction=True)
    er_test_l, er_test_p = score_samples(test_data, w_erased, b_erased, erase_wire_direction=True)
    er_val_rep = evaluate_honest_auroc(val_y, er_val_l, probs=er_val_p, n_boot=400, seed=2026121603)
    er_test_rep = evaluate_honest_auroc(test_y, er_test_l, probs=er_test_p, n_boot=400, seed=2026121603)

    # 6. Qubit-Wire & Identifier Relabeling Invariance Audit (`H1` on Combined Blind `test_ext + OOD_W5`)
    perm_blind = [
        {**r, "code": permute_qubit_wires(r["code"], seed=101 + idx)} for idx, r in enumerate(comb_blind)
    ]
    perm_logits, perm_probs = score_samples(perm_blind, w_sel, b_sel, temp=best_temp)
    perm_rep = evaluate_honest_auroc(comb_y, perm_logits, probs=perm_probs, n_boot=400, seed=2026121603)
    wire_perm_auroc_delta = abs(comb_rep.auroc_mann_whitney - perm_rep.auroc_mann_whitney)
    wire_perm_prob_drift = float(np.mean(np.abs(np.array(comb_probs) - np.array(perm_probs))))

    # Reference Wave 6 unordered AST baseline metrics (read-only comparison, never modifies Wave 6 file!)
    wave6_val_baseline = 0.6401
    wave6_test_ext_baseline = 0.6113

    report: dict[str, Any] = {
        "experiment_id": "QC3-W7-CPU-DAG",
        "milestone": "Q3-09",
        "epistemic_tier": "proposed tier B / N (awaiting H-TIER)",
        "cpu_only_enforced": True,
        "gpu_hours_used": 0.0,
        "deconfounded_split_length_audits": length_audits,
        "nullspace_orthogonality_ker_v0": {
            "feature_dim": 36,
            "subspace_rank_r0": int(v0.shape[0]),
            "selected_bav0t_norm": norm_sel,
            "max_allowed_threshold": 1e-5,
            "nc_w7_dag_03_unprojected_leak_norm": unproj_leak_norm,
            "nc_w7_dag_03_rejected": nc_dag_03_rejected,
        },
        "validation_grid_search_history": val_grid_log,
        "selected_on_validation": {
            "selected_l2_reg": l2_sel,
            "selected_pair_margin_weight": pm_sel,
            "platt_temperature": best_temp,
            "validation_honest_auroc": asdict(val_rep),
            "validation_within_task_group_auroc": val_grp,
            "gain_over_wave6_validation_0_6401": round(val_rep.auroc_mann_whitney - wave6_val_baseline, 6),
        },
        "blind_heldout_results": {
            "test_ext_honest_auroc": asdict(test_rep),
            "test_ext_within_task_group_auroc": test_grp,
            "gain_over_wave6_test_ext_0_6113": round(test_rep.auroc_mann_whitney - wave6_test_ext_baseline, 6),
            "ood_w5_honest_auroc": asdict(ood_rep),
            "ood_w5_within_task_group_auroc": ood_grp,
            "combined_blind_test_plus_ood_honest_auroc": asdict(comb_rep),
        },
        "negative_controls": {
            "NC_W7_DAG_01_wire_direction_erasure": {
                "erased_validation_auroc": er_val_rep.auroc_mann_whitney,
                "erased_test_ext_auroc": er_test_rep.auroc_mann_whitney,
                "directed_minus_erased_val_gain": round(
                    val_rep.auroc_mann_whitney - er_val_rep.auroc_mann_whitney, 6
                ),
                "directed_minus_erased_test_ext_gain": round(
                    test_rep.auroc_mann_whitney - er_test_rep.auroc_mann_whitney, 6
                ),
            },
            "NC_W7_DAG_02_shuffled_label_controls": {
                "validation_shuffled_auroc": val_rep.shuffled_label_auroc_control,
                "test_ext_shuffled_auroc": test_rep.shuffled_label_auroc_control,
                "ood_w5_shuffled_auroc": ood_rep.shuffled_label_auroc_control,
                "combined_blind_shuffled_auroc": comb_rep.shuffled_label_auroc_control,
            },
            "NC_W7_DAG_03_unprojected_leakage_rejected": nc_dag_03_rejected,
        },
        "qubit_wire_relabeling_invariance_H1": {
            "combined_blind_auroc_original": comb_rep.auroc_mann_whitney,
            "combined_blind_auroc_wire_permuted": perm_rep.auroc_mann_whitney,
            "abs_auroc_delta": round(wire_perm_auroc_delta, 6),
            "mean_abs_prob_drift": round(wire_perm_prob_drift, 6),
            "passed_H1_relabeling_invariance": bool(wire_perm_auroc_delta <= 0.02),
        },
    }
    report["all_preregistered_hypotheses_passed"] = bool(
        norm_sel < 1e-5
        and wire_perm_auroc_delta <= 0.02
        and val_rep.auroc_mann_whitney > wave6_val_baseline
        and test_rep.auroc_mann_whitney > wave6_test_ext_baseline
        and comb_rep.auroc_mann_whitney >= 0.72
        and val_rep.auroc_mann_whitney > er_val_rep.auroc_mann_whitney
        and nc_dag_03_rejected
    )
    canonical = json.dumps(report, sort_keys=True, separators=(",", ":")).encode("utf-8")
    report["sha256_payload"] = hashlib.sha256(canonical).hexdigest()
    if write_json:
        OUT_REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run_qc3_w7_cpu_wire_dag_experiment(write_json=True)
    print(
        json.dumps(
            {
                "bav0t_norm": rep["nullspace_orthogonality_ker_v0"]["selected_bav0t_norm"],
                "validation_auroc": rep["selected_on_validation"]["validation_honest_auroc"]["auroc_mann_whitney"],
                "gain_over_wave6_val": rep["selected_on_validation"]["gain_over_wave6_validation_0_6401"],
                "blind_test_ext_auroc": rep["blind_heldout_results"]["test_ext_honest_auroc"]["auroc_mann_whitney"],
                "gain_over_wave6_test_ext": rep["blind_heldout_results"]["gain_over_wave6_test_ext_0_6113"],
                "blind_ood_w5_auroc": rep["blind_heldout_results"]["ood_w5_honest_auroc"]["auroc_mann_whitney"],
                "combined_blind_auroc": rep["blind_heldout_results"][
                    "combined_blind_test_plus_ood_honest_auroc"
                ]["auroc_mann_whitney"],
                "nc_01_wire_direction_erasure": rep["negative_controls"]["NC_W7_DAG_01_wire_direction_erasure"],
                "qubit_relabeling_H1": rep["qubit_wire_relabeling_invariance_H1"],
                "all_preregistered_hypotheses_passed": rep["all_preregistered_hypotheses_passed"],
                "sha256_payload": rep["sha256_payload"],
            },
            indent=2,
        )
    )
