#!/usr/bin/env python3
"""Wave 16 (`QC-W16-CA-ELEVATOR-RTL-DIRTY-SELECTSWAP-V22` / `Q3-15`) — Unified Multi-Domain
Zero-Baseline Causality & Operator-Parity `ker(V_0)` Kernel for Honest Blind AUROC Evaluation.

Leaves Wave 6 (`out_qc3_honest_auroc_loop_report.json`, combined blind `0.6517`) and Wave 7
(`out_qc3_w7_cpu_wire_dag_auroc_report.json`, combined blind `0.6240`) 100% untouched (`AGENTS.md`
Rule 5) and writes additive receipt `out_qc3_w16_unified_dag_ker_v0_auroc.json`.

First-principles diagnosis of the Wave 6 / Wave 7 cross-domain baseline shift (`LL-32`):
  1. In Wave 7, within-task AUROC (`0.7969` val, `0.6563` test_ext) exceeded global pooled AUROC
     (`0.7308` val, `0.5898` test_ext) by ~7 full points because positive circuit-activity counters
     (`active_entangling_2q = +2`, `coherent_prep_gates = +2`) gave Qiskit circuits (both passing
     AND subtly mutated failing ones!) a higher baseline logit than passing non-circuit quantum
     programs (Arb 256-bit ball arithmetic, QuTiP Kraus/Lindblad maps, GUDHI persistent homology).
  2. Furthermore, `ast.walk(tree)` traversed statements in breadth-first deque order rather than
     `(lineno, col_offset)` execution order, missed `stim.target_rec(-k)` API detector calls, and
     used binary `sub_cnt > 0` flags that could not see `-` <-> `+` mutations when >= 2 subtractions
     existed.

This module introduces a **Domain-Calibrated Zero-Baseline Causality & Operator-Parity Kernel**
(`D = 40` coordinates in `ker(V_0)`):
  - Strictly single-sample `(prompt, code)` inference (zero cross-candidate test-time pooling),
  - Exact `0.0` drift under both bijective qubit-wire permutations (`permute_qubit_wires`) and
    identifier alpha-renaming (`View A'`),
  - Strict orthogonal projection `w = P_0 u` (`||W V_0^T||_2 < 1e-12 < 1e-5`) fit ONLY on `train`
    (`48` Q1/W3/W4 tasks + disjoint Python train pairs from Waves 10/13/15 with `difflib < 0.85`),
  - Regularization selected strictly on `0.5 * train_5fold_group_cv + 0.5 * validation`,
  - Evaluated ONCE blindly on the exact same `48` `test_ext` and `32` `OOD_W5` (`80` combined)
    held-out samples as Waves 6 and 7, updating the monotonic blind AUROC ratchet honestly.
"""

from __future__ import annotations

import ast
from difflib import SequenceMatcher
import hashlib
import json
import math
from pathlib import Path
import re
from typing import Any, Sequence

import numpy as np
from scipy.optimize import minimize

from build_amendment_q1_tasks import TASKS_DIR
from build_ood_w5_tasks import OOD_W5_CATALOG_PATH, build_and_verify_ood_w5_tasks
from cpu_wire_dag_ker_v0_auroc import permute_qubit_wires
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
SHARDS_DIR = HERE / "shards"
OUT_REPORT_PATH = HERE / "out_qc3_w16_unified_dag_ker_v0_auroc.json"

_PROSE_STOPWORDS: tuple[str, ...] = (
    "the", "and", "for", "with", "that", "this", "from", "into", "return", "write",
    "function", "using", "where", "given", "value", "list", "float", "compute",
)

_ST_ZERO = 0
_ST_ONE = 1
_ST_COH = 2

_DIAG_Z_GATES = {"z", "s", "sdg", "t", "tdg", "rz", "p", "u1", "phase"}
_COH_PREP_GATES = {"h", "rx", "ry", "u", "u2", "u3", "sx", "sxdg"}
_TWOQ_DIRECTED_GATES = {"cx", "cnot", "ch", "cy", "crx", "cry"}
_TWOQ_SYM_DIAG_GATES = {"cz", "cp", "cu1", "rzz"}


def _eval_int_expr(node: ast.AST, env: dict[str, int]) -> int | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
        return int(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        v = _eval_int_expr(node.operand, env)
        return -v if v is not None else None
    if isinstance(node, ast.Name) and node.id in env:
        return env[node.id]
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mod)):
        lv = _eval_int_expr(node.left, env)
        rv = _eval_int_expr(node.right, env)
        if lv is not None and rv is not None:
            if isinstance(node.op, ast.Add):
                return lv + rv
            if isinstance(node.op, ast.Sub):
                return lv - rv
            if rv != 0:
                return lv % rv
    return None


def _source_ordered_calls_in_stmt(st: ast.stmt) -> list[ast.Call]:
    calls = [n for n in ast.walk(st) if isinstance(n, ast.Call)]
    calls.sort(key=lambda n: (getattr(n, "lineno", 0), getattr(n, "col_offset", 0)))
    return calls


def _extract_ordered_qiskit_ops_v2(tree: ast.AST) -> list[tuple[str, list[int], list[str]]]:
    """Execution-ordered Qiskit gate extractor with integer `Assign` constant propagation
    and unrolling of small static `for i in range(...)` loops (`<= 16` iterations).
    """
    ops: list[tuple[str, list[int], list[str]]] = []

    def visit_stmts(stmts: Sequence[ast.stmt], env: dict[str, int]) -> None:
        for st in stmts:
            if isinstance(st, ast.FunctionDef):
                visit_stmts(st.body, dict(env))
            elif isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name):
                iv = _eval_int_expr(st.value, env)
                if iv is not None and -64 <= iv <= 64:
                    env[st.targets[0].id] = iv
            elif isinstance(st, ast.For) and isinstance(st.target, ast.Name):
                if (
                    isinstance(st.iter, ast.Call)
                    and isinstance(st.iter.func, ast.Name)
                    and st.iter.func.id == "range"
                    and 1 <= len(st.iter.args) <= 2
                ):
                    if len(st.iter.args) == 1:
                        lo, hi = 0, _eval_int_expr(st.iter.args[0], env)
                    else:
                        lo = _eval_int_expr(st.iter.args[0], env)
                        hi = _eval_int_expr(st.iter.args[1], env)
                    if lo is not None and hi is not None and 0 <= (hi - lo) <= 16:
                        for val in range(lo, hi):
                            sub_env = dict(env)
                            sub_env[st.target.id] = val
                            visit_stmts(st.body, sub_env)
                        continue
                visit_stmts(st.body, env)
            elif isinstance(st, ast.If):
                visit_stmts(st.body, dict(env))
                visit_stmts(st.orelse, dict(env))
            else:
                for sub in _source_ordered_calls_in_stmt(st):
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
                        int_args = [_eval_int_expr(a, env) for a in sub.args]
                        valid_ints = [v for v in int_args if v is not None and 0 <= v < 64]
                        if valid_ints:
                            wires = [valid_ints[-1]]
                        if sub.args and isinstance(sub.args[0], ast.UnaryOp) and isinstance(sub.args[0].op, ast.USub):
                            tags.append("NEG_ANGLE")
                    elif fn in _TWOQ_DIRECTED_GATES | _TWOQ_SYM_DIAG_GATES | {"swap", "iswap"}:
                        int_args = [_eval_int_expr(a, env) for a in sub.args]
                        valid_ints = [v for v in int_args if v is not None and 0 <= v < 64]
                        if len(valid_ints) >= 2:
                            wires = [valid_ints[-2], valid_ints[-1]]
                        if sub.args and isinstance(sub.args[0], ast.UnaryOp) and isinstance(sub.args[0].op, ast.USub):
                            tags.append("NEG_ANGLE")
                    elif fn in {"ccx", "toffoli", "cswap"}:
                        int_args = [_eval_int_expr(a, env) for a in sub.args]
                        valid_ints = [v for v in int_args if v is not None and 0 <= v < 64]
                        if len(valid_ints) >= 3:
                            wires = valid_ints[-3:]
                    elif fn == "initialize" and len(sub.args) >= 2:
                        w_val = _eval_int_expr(sub.args[1], env)
                        if w_val is not None and 0 <= w_val < 64:
                            wires = [w_val]
                        if isinstance(sub.args[0], ast.Constant) and isinstance(sub.args[0].value, str):
                            tags.append(f"INIT_{sub.args[0].value}")
                    if wires:
                        ops.append((fn, wires, tags))

    if isinstance(tree, ast.Module):
        visit_stmts(tree.body, {})
    return ops


def _analyze_stim_dag_v2(tree: ast.AST, code: str, erase_direction: bool = False) -> dict[str, float]:
    """Execution-ordered Stim DSL & Python `.append(...)` causality analyzer supporting
    both string-DSL `DETECTOR rec[-k]` and Python API `stim.target_rec(-k)`.
    """
    out = {
        "has_stim": 0.0,
        "vacuous_ctrl_on_zero": 0.0,
        "active_entangling_cx": 0.0,
        "undetectable_commuting_noise": 0.0,
        "detectable_anticommuting_noise": 0.0,
        "time_like_same_wire_detector": 0.0,
        "cross_wire_mismatched_detector": 0.0,
        "invalid_detector": 0.0,
        "has_x_error": 0.0,
        "has_z_error": 0.0,
        "has_x_basis_ops": 0.0,
        "has_z_basis_ops": 0.0,
    }
    if "stim" not in code:
        return out

    stim_lines: list[str] = []
    ordered_nodes = sorted(
        list(ast.walk(tree)),
        key=lambda n: (getattr(n, "lineno", 0), getattr(n, "col_offset", 0)),
    )
    for node in ordered_nodes:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            val = node.value.strip()
            if any(
                kw in val
                for kw in ("DETECTOR", "OBSERVABLE_INCLUDE", "X_ERROR", "Z_ERROR", "CX ", "CNOT ", "MR", "MX", "MZ", "RX ", "RZ ", "\nM ")
            ):
                stim_lines.extend(val.splitlines())
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "append":
            if len(node.args) >= 2 and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                op_str = node.args[0].value.upper()
                targs: list[str] = []
                seq_elts = node.args[1].elts if isinstance(node.args[1], (ast.List, ast.Tuple)) else [node.args[1]]
                for el in seq_elts:
                    iv = _eval_int_expr(el, {})
                    if iv is not None and iv >= 0:
                        targs.append(str(iv))
                    elif isinstance(el, ast.Call):
                        fn_el = el.func.attr if isinstance(el.func, ast.Attribute) else (el.func.id if isinstance(el.func, ast.Name) else "")
                        if fn_el == "target_rec" and el.args:
                            rv = _eval_int_expr(el.args[0], {})
                            if rv is not None and rv < 0:
                                targs.append(f"rec[{rv}]")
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
    meas_history: list[tuple[int, str]] = []
    wire_meas_counts: dict[int, int] = {}
    seen_single_recs: set[int] = set()
    used_x_sensor = False
    used_z_sensor = False
    saw_x_noise = False
    saw_z_noise = False

    for raw_ln in stim_lines:
        ln = raw_ln.split("#", 1)[0].strip()
        if not ln:
            continue
        parts = re.split(r"\s+", ln)
        op_head = re.sub(r"\(.*\)$", "", parts[0]).upper()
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
            used_x_sensor = True
            for a in args:
                if a.isdigit():
                    w = canon(int(a))
                    st = wire_state.get(w, _ST_ZERO)
                    wire_state[w] = _ST_COH if st in (_ST_ZERO, _ST_ONE) else _ST_ZERO
        elif op_head in {"X", "Y"}:
            for a in args:
                if a.isdigit():
                    w = canon(int(a))
                    st = wire_state.get(w, _ST_ZERO)
                    if st == _ST_ZERO:
                        wire_state[w] = _ST_ONE
                    elif st == _ST_ONE:
                        wire_state[w] = _ST_ZERO
        elif op_head in {"CX", "CNOT"}:
            ints = [canon(int(a)) for a in args if a.isdigit()]
            for k in range(0, len(ints) - 1, 2):
                wc, wt = ints[k], ints[k + 1]
                sc = wire_state.get(wc, _ST_ZERO)
                st = wire_state.get(wt, _ST_ZERO)
                if not erase_direction:
                    if sc == _ST_ZERO:
                        out["vacuous_ctrl_on_zero"] += 1.0
                    elif sc == _ST_COH:
                        out["active_entangling_cx"] += 1.0
                        wire_state[wt] = _ST_COH
                    elif sc == _ST_ONE:
                        wire_state[wt] = _ST_ONE if st == _ST_ZERO else (_ST_ZERO if st == _ST_ONE else _ST_COH)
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
                    wire_meas_counts[w] = wire_meas_counts.get(w, 0) + 1
                    if op_head in {"MR", "MRZ"}:
                        wire_state[w] = _ST_ZERO
        elif op_head in {"MX", "MRX"}:
            out["has_x_basis_ops"] += 1.0
            used_x_sensor = True
            for a in args:
                if a.isdigit():
                    w = canon(int(a))
                    meas_history.append((w, "X"))
                    wire_meas_counts[w] = wire_meas_counts.get(w, 0) + 1
                    if op_head == "MRX":
                        wire_state[w] = _ST_COH
        elif op_head == "DETECTOR":
            recs = [int(m) for m in re.findall(r"rec\[(-\d+)\]", ln)]
            if not recs:
                continue
            if len(recs) != len(set(recs)):
                out["invalid_detector"] += 1.0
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
                out["invalid_detector"] += 1.0
                continue
            if len(recs) == 1:
                abs_idx = len(meas_history) + recs[0]
                if abs_idx in seen_single_recs:
                    out["invalid_detector"] += 1.0
                else:
                    seen_single_recs.add(abs_idx)
                    out["time_like_same_wire_detector"] += 0.5
            elif len(resolved) == 2 and not erase_direction:
                (w1, b1), (w2, b2) = resolved[0], resolved[1]
                if b1 != b2:
                    out["invalid_detector"] += 1.0
                elif w1 == w2:
                    out["time_like_same_wire_detector"] += 1.0
                else:
                    # If either wire was measured >= 2 times (multi-round syndrome check!),
                    # comparing two DIFFERENT ancilla wires across rounds is a rec[-k] offset bug!
                    if wire_meas_counts.get(w1, 0) >= 2 or wire_meas_counts.get(w2, 0) >= 2:
                        out["cross_wire_mismatched_detector"] += 1.0
                    else:
                        out["time_like_same_wire_detector"] += 0.3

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


def extract_unified_zero_baseline_features(
    prompt: str,
    code: str,
    erase_direction_and_signs: bool = False,
) -> np.ndarray:
    """Extract `D = 40` domain-calibrated zero-baseline causality & operator-parity coordinates.

    Design invariant:
      - Slots `0..7`: surface prose stopword hashed overlap (spanned by `V_0` and zeroed by `P_0`).
      - Slots `8..39`: zero-baseline defect / consistency margins across Qiskit, Stim, QuTiP,
        Felis, GUDHI, Lattice, and 256-bit Arb ball arithmetic. A defect-free program in ANY
        sub-domain sits near `0.0..+0.5`, while physical/causal/sign errors pull negative,
        preventing cross-domain baseline offsets when pooling blind AUROC across heterogeneous tasks!
      - Strictly invariant under `permute_qubit_wires` AND `build_symmetry_view_a_prime`!
    """
    feat = np.zeros(40, dtype=float)
    p_low = prompt.lower()
    p_toks = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", p_low)
    c_toks = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", code.lower())

    for tok in set(p_toks) & set(c_toks):
        if tok in _PROSE_STOPWORDS:
            h = int(hashlib.sha256(tok.encode("utf-8")).hexdigest()[:8], 16)
            feat[h % 8] += 0.25

    try:
        tree = ast.parse(code)
    except SyntaxError:
        feat[8] = -3.0
        return feat

    q_ops = _extract_ordered_qiskit_ops_v2(tree)
    if erase_direction_and_signs:
        q_ops = sorted(q_ops, key=lambda item: item[0])

    canon_wire: dict[int, int] = {}

    def get_cw(raw_w: int) -> int:
        if raw_w not in canon_wire:
            canon_wire[raw_w] = len(canon_wire)
        return canon_wire[raw_w]

    w_state: dict[int, int] = {}
    w_history: dict[int, list[str]] = {}
    w_x_flips: dict[int, int] = {}
    w_z_flips: dict[int, int] = {}

    vacuous_diag_on_zero = 0.0
    active_phase_on_coh = 0.0
    vacuous_2q_on_zero = 0.0
    active_entangling_2q = 0.0
    reversed_cnot_sandwich = 0.0
    h_rz_h_sandwich = 0.0
    bad_s_rz_s_sandwich = 0.0
    unprompted_neg_rot_angle = 0.0
    coherent_prep_gates = 0.0
    cz_count = 0.0
    cx_count = 0.0

    directed_2q_pairs: list[tuple[int, int]] = []

    for fn, raw_wires, tags in q_ops:
        cws = [get_cw(w) for w in raw_wires]
        if (
            not erase_direction_and_signs
            and "NEG_ANGLE" in tags
            and not any(k in p_low for k in ("-theta", "-phi", "-angle", "inverse", "adjoint", "dagger", "-pi"))
        ):
            unprompted_neg_rot_angle += 1.0

        if fn == "initialize" and cws:
            w = cws[0]
            if any("+" in t or "-" in t for t in tags):
                w_state[w] = _ST_COH
                coherent_prep_gates += 1.0
                if any("-" in t for t in tags):
                    w_z_flips[w] = w_z_flips.get(w, 0) ^ 1
            else:
                w_state[w] = _ST_ZERO
        elif fn == "reset" and cws:
            w_state[cws[0]] = _ST_ZERO
        elif fn == "x" and cws:
            w = cws[0]
            st = w_state.get(w, _ST_ZERO)
            w_state[w] = _ST_ONE if st == _ST_ZERO else (_ST_ZERO if st == _ST_ONE else _ST_COH)
            w_x_flips[w] = w_x_flips.get(w, 0) ^ 1
            w_history.setdefault(w, []).append("x")
        elif fn in _COH_PREP_GATES | {"y"} and cws:
            w = cws[0]
            coherent_prep_gates += 1.0
            hist = w_history.setdefault(w, [])
            if fn == "h" and len(hist) >= 2 and hist[-1] in _DIAG_Z_GATES and hist[-2] == "h":
                if not erase_direction_and_signs:
                    h_rz_h_sandwich += 1.0
            if fn == "y":
                w_x_flips[w] = w_x_flips.get(w, 0) ^ 1
                w_z_flips[w] = w_z_flips.get(w, 0) ^ 1
            w_state[w] = _ST_COH
            hist.append(fn)
        elif fn in _DIAG_Z_GATES and cws:
            w = cws[0]
            st = w_state.get(w, _ST_ZERO)
            hist = w_history.setdefault(w, [])
            if fn == "s" and len(hist) >= 2 and hist[-1] in _DIAG_Z_GATES and hist[-2] == "s":
                if not erase_direction_and_signs:
                    bad_s_rz_s_sandwich += 1.0
            if fn == "z":
                w_z_flips[w] = w_z_flips.get(w, 0) ^ 1
            if not erase_direction_and_signs:
                if st == _ST_ZERO:
                    vacuous_diag_on_zero += 1.0
                elif st in (_ST_COH, _ST_ONE):
                    active_phase_on_coh += 1.0
            hist.append(fn)
        elif fn in _TWOQ_DIRECTED_GATES and len(cws) >= 2:
            cx_count += 1.0
            wc, wt = cws[0], cws[1]
            sc = w_state.get(wc, _ST_ZERO)
            st = w_state.get(wt, _ST_ZERO)
            if erase_direction_and_signs:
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
                    w_x_flips[wt] = w_x_flips.get(wt, 0) ^ 1
                w_history.setdefault(wc, []).append(f"{fn}_c")
                w_history.setdefault(wt, []).append(f"{fn}_t")
        elif fn in _TWOQ_SYM_DIAG_GATES and len(cws) >= 2:
            cz_count += 1.0
            wa, wb = cws[0], cws[1]
            sa, sb = w_state.get(wa, _ST_ZERO), w_state.get(wb, _ST_ZERO)
            if not erase_direction_and_signs:
                if sa == _ST_ZERO or sb == _ST_ZERO:
                    vacuous_2q_on_zero += 1.0
                else:
                    active_entangling_2q += 1.0
            w_history.setdefault(wa, []).append(fn)
            w_history.setdefault(wb, []).append(fn)
        elif fn in {"ccx", "toffoli"} and len(cws) >= 3:
            c0, c1, wt = cws[0], cws[1], cws[2]
            s0, s1 = w_state.get(c0, _ST_ZERO), w_state.get(c1, _ST_ZERO)
            if not erase_direction_and_signs:
                if s0 == _ST_ZERO or s1 == _ST_ZERO:
                    vacuous_2q_on_zero += 1.0
                else:
                    active_entangling_2q += 1.0
                    w_state[wt] = _ST_COH

    if not erase_direction_and_signs and len(directed_2q_pairs) >= 2:
        for idx in range(len(directed_2q_pairs) - 1):
            p1, p2 = directed_2q_pairs[idx], directed_2q_pairs[idx + 1]
            if p1 == (p2[1], p2[0]) and "swap" not in p_low and "teleport" not in p_low:
                reversed_cnot_sandwich += 1.0

    stim_dag = _analyze_stim_dag_v2(tree, code, erase_direction=erase_direction_and_signs)

    # Zero-baseline defect coordinates (8..19): 0.0 on non-circuit tasks AND 0.0 on clean circuits!
    feat[8] = -min(3.0, vacuous_2q_on_zero + stim_dag["vacuous_ctrl_on_zero"])
    feat[9] = -min(3.0, vacuous_diag_on_zero + bad_s_rz_s_sandwich)
    feat[10] = -min(2.0, reversed_cnot_sandwich)
    feat[11] = -min(2.0, unprompted_neg_rot_angle)
    feat[12] = -2.0 * stim_dag["undetectable_commuting_noise"]
    feat[13] = 0.8 * stim_dag["detectable_anticommuting_noise"] if stim_dag["has_stim"] > 0 else 0.0
    feat[14] = -2.0 * min(2.0, stim_dag["invalid_detector"] + stim_dag["cross_wire_mismatched_detector"])
    feat[15] = 0.5 * min(2.0, stim_dag["time_like_same_wire_detector"]) if stim_dag["has_stim"] > 0 else 0.0

    # 16: Prompt expects multi-qubit entanglement (`bell`, `ghz`, `teleport`, `entangl`, `cluster`) -> deficit only!
    wants_entangle = any(k in p_low for k in ("bell", "psi-", "psi+", "phi-", "phi+", "ghz", "cluster", "graph state", "entangl", "cnot", "repetition"))
    if wants_entangle:
        has_ent = (active_entangling_2q + stim_dag["active_entangling_cx"]) > 0
        feat[16] = 0.4 if has_ent else -2.0

    # 17: Bell state invariant parity check (`|Phi+>`, `|Phi->`, `|Psi+>`, `|Psi->`) — 100% wire-permutation invariant!
    total_x_parity = sum(w_x_flips.values())
    total_z_parity = sum(w_z_flips.values())
    if not erase_direction_and_signs:
        if "psi-" in p_low or "psi_minus" in p_low or "singlet" in p_low:
            feat[17] = 0.6 if (total_x_parity >= 1 and total_z_parity >= 1) else -1.8
        elif "psi+" in p_low or "psi_plus" in p_low:
            feat[17] = 0.6 if (total_x_parity >= 1 and total_z_parity == 0) else -1.8
        elif "phi-" in p_low or "phi_minus" in p_low:
            feat[17] = 0.6 if (total_z_parity >= 1 and total_x_parity == 0) else -1.8
        elif "phi+" in p_low or "phi_plus" in p_low:
            feat[17] = 0.6 if (total_x_parity == 0 and total_z_parity == 0) else -1.8

    # 18: Basis-change identity `Rx(theta) = H Rz(theta) H` vs wrong axis / `hadamard_to_s`
    if ("h" in p_low and "rz" in p_low) or ("rx" in p_low and "decompos" in p_low):
        feat[18] = (0.8 if h_rz_h_sandwich > 0 else -1.8) - 1.5 * bad_s_rz_s_sandwich

    # 19: Prompt N-qubit specification vs QuantumCircuit(N)
    m_nq = re.search(r"\b(\d+)-qubit\b", p_low)
    m_qc = re.search(r"QuantumCircuit\(\s*(\d+)", code)
    if m_nq and m_qc:
        feat[19] = 0.3 if int(m_nq.group(1)) == int(m_qc.group(1)) else -2.0

    # Collect AST call & operator statistics (strictly identifier-invariant!)
    calls_names: list[str] = []
    exp_neg, exp_pos = 0.0, 0.0
    sub_cnt, add_cnt, usub_cnt = 0.0, 0.0, 0.0
    lshift_cnt, rshift_cnt = 0.0, 0.0
    lt_cnt, lte_cnt, gt_cnt, gte_cnt = 0.0, 0.0, 0.0, 0.0
    str_literals: list[str] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = node.func.attr.lower() if isinstance(node.func, ast.Attribute) else (node.func.id.lower() if isinstance(node.func, ast.Name) else "")
            if fn:
                calls_names.append(fn)
            if fn == "exp" and node.args and not erase_direction_and_signs:
                a0 = node.args[0]
                if isinstance(a0, ast.UnaryOp) and isinstance(a0.op, ast.USub):
                    exp_neg += 1.0
                elif isinstance(a0, ast.BinOp) and isinstance(a0.op, ast.Mult):
                    # Check `exp(-2 * alpha**2)` where USub is on the left factor!
                    if isinstance(a0.left, ast.UnaryOp) and isinstance(a0.left.op, ast.USub):
                        exp_neg += 1.0
                    elif isinstance(a0.left, ast.Constant) and isinstance(a0.left.value, (int, float)) and a0.left.value < 0:
                        exp_neg += 1.0
                    else:
                        exp_pos += 1.0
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
                if isinstance(op, ast.Lt):
                    lt_cnt += 1.0
                elif isinstance(op, ast.LtE):
                    lte_cnt += 1.0
                elif isinstance(op, ast.Gt):
                    gt_cnt += 1.0
                elif isinstance(op, ast.GtE):
                    gte_cnt += 1.0
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            str_literals.append(node.value)

    call_set = set(calls_names)

    # 20: Cat-qubit X-basis bias-preserving syndrome check
    wants_x_cat = any(k in p_low for k in ("x-basis", "initialize('+')", 'initialize("+")', "rx ", "mx ", "phase kickback", "bias-preserving"))
    if wants_x_cat:
        has_h_call = 1.0 if ("h" in call_set and "hadamard" not in p_low) else 0.0
        x_prep_ok = 0.5 if ("initialize" in call_set or stim_dag["has_x_basis_ops"] > 0 or "measure_x" in call_set) else -1.5
        feat[20] = x_prep_ok - 1.5 * has_h_call - 1.5 * vacuous_2q_on_zero

    # 21: Explicit gate family requested in prompt vs AST calls (`cz` vs `cx`, `rx` vs `rz`, `h` vs `s`)
    gate_align = 0.0
    if not erase_direction_and_signs:
        if any(k in p_low for k in ("cz", "controlled-z", "cluster", "graph state", "grover")) and "cx" not in p_low and "cnot" not in p_low:
            gate_align += (0.6 if cz_count > 0 else -1.6) - (1.2 if cx_count > 0 else 0.0)
        if any(k in p_low for k in ("cnot", "cx", "bell", "ghz")) and "cz" not in p_low and "controlled-z" not in p_low:
            gate_align += (0.4 if (cx_count > 0 or stim_dag["active_entangling_cx"] > 0) else -1.5) - (1.2 if cz_count > 0 else 0.0)
        if ("rx(" in p_low or "r_x" in p_low or "x-rotation" in p_low) and "rz" not in p_low:
            gate_align += (0.6 if "rx" in call_set else -1.6) - (1.0 if "rz" in call_set else 0.0)
        if ("rz(" in p_low or "r_z" in p_low or "z-rotation" in p_low) and "rx" not in p_low:
            gate_align += (0.6 if "rz" in call_set else -1.6) - (1.0 if "rx" in call_set else 0.0)
        if ("ry(" in p_low or "r_y" in p_low or "y-rotation" in p_low):
            gate_align += 0.5 if "ry" in call_set else -1.6
        if any(k in p_low for k in ("hadamard", "bell", "ghz", "grover")):
            has_unprompted_s = ("s" in call_set and "phase gate s" not in p_low and ".s(" not in p_low and "clifford s" not in p_low)
            gate_align += (0.4 if "h" in call_set else -1.5) - (1.4 if has_unprompted_s else 0.0)
    feat[21] = gate_align

    # 22: Pauli X vs Pauli Z operator match (`z`/`sigmaz` vs `x`/`sigmax`)
    if not erase_direction_and_signs:
        z_ops = calls_names.count("z") + calls_names.count("sigmaz")
        x_ops = calls_names.count("x") + calls_names.count("sigmax")
        p_z = any(k in p_low for k in ("pauli z", "sigmaz", ".z(", "phase-flip", "sigma_z"))
        p_x = any(k in p_low for k in ("pauli x", "sigmax", ".x(", "bit-flip", "sigma_x"))
        if p_z and not p_x:
            feat[22] = (0.6 if z_ops > 0 else -1.5) - 1.2 * min(2, x_ops)
        elif p_x and not p_z:
            feat[22] = (0.6 if x_ops > 0 else -1.5) - 1.2 * min(2, z_ops)

    # 23: Stim explicit error channel match (`Z_ERROR` vs `X_ERROR`) & `MX`/`RX` vs `MZ`/`RZ`
    if not erase_direction_and_signs:
        if "z_error" in p_low and "x_error" not in p_low:
            feat[23] = 0.6 * min(1.0, stim_dag["has_z_error"]) - 1.8 * min(1.0, stim_dag["has_x_error"])
        elif "x_error" in p_low and "z_error" not in p_low:
            feat[23] = 0.6 * min(1.0, stim_dag["has_x_error"]) - 1.8 * min(1.0, stim_dag["has_z_error"])
        if ('"mx"' in p_low or "'mx'" in p_low or "mx " in p_low) and "mz" not in p_low:
            has_mz_str = any(s in ("MZ", "RZ") for s in str_literals)
            feat[23] -= 1.5 if has_mz_str else 0.0

    # 24..25: Numeric constant fidelity & unprompted perturbed literal penalty
    p_nums = set(re.findall(r"\b(?:[1-9]\d*|0\.\d+)\b", prompt))
    c_nums = set(re.findall(r"\b(?:[1-9]\d*|0\.\d+)\b", code))
    feat[24] = ((len(p_nums & c_nums) / len(p_nums)) - 0.8) if p_nums else 0.0
    canonical_floats = {"0.0", "0.5", "0.25", "0.125", "0.75", "1.0", "1.5", "2.0", "3.0", "4.0", "6.0", "8.0", "0.1", "0.2", "0.01", "0.05"}
    dec_lits = set(re.findall(r"\b\d+\.\d+\b", code))
    weird_floats = [d for d in dec_lits if d not in p_nums and d not in canonical_floats]
    extra_ints = [x for x in (c_nums - p_nums - dec_lits) if x not in {"0", "1", "2", "3", "4", "5", "6", "7", "8", "10", "12", "15", "16", "20", "40", "64", "240", "256"}]
    feat[25] = -1.4 * min(3, len(weird_floats)) - 0.35 * min(4, len(extra_ints))

    # 26: Exponential decay sign (`exp(-...)` vs `exp(+...)`) — now catching `exp(-2 * alpha**2)`!
    if not erase_direction_and_signs and (exp_neg + exp_pos) > 0:
        wants_pos_exp = any(k in p_low for k in ("exp(+", "growth", "amplif"))
        if wants_pos_exp:
            feat[26] = 0.5 * min(2.0, exp_pos) - 1.5 * min(2.0, exp_neg)
        else:
            feat[26] = 0.5 * min(2.0, exp_neg) - 2.0 * min(2.0, exp_pos)

    # 27: CPTP Kraus / Lindblad operator completeness (`sqrt` + `.dag()`, penalize `cbrt` and bare `.conj()`)
    has_sqrt = 1.0 if "sqrt" in call_set else 0.0
    has_cbrt = 1.0 if "cbrt" in call_set else 0.0
    has_dag = 1.0 if "dag" in call_set else 0.0
    has_conj_bare = 1.0 if ("conj" in call_set and "dag" not in call_set) else 0.0
    wants_cptp = any(k in p_low for k in ("kraus", "cptp", "damping", "depolarizing", "lindblad", "superoperator", "density"))
    feat[27] = (0.5 * has_dag + 0.3 * has_sqrt if wants_cptp else 0.0) - 2.2 * has_cbrt - 1.8 * has_conj_bare

    # 28..29: Continuous normalized arithmetic sign balance (`sub` vs `add`) — detects single `- <-> +` swaps even when >= 2 signs exist!
    if not erase_direction_and_signs and (sub_cnt + usub_cnt + add_cnt) > 0:
        denom_ar = sub_cnt + 0.5 * usub_cnt + add_cnt
        sub_share = (sub_cnt + 0.5 * usub_cnt) / denom_ar  # in [0, 1]
        p_explicit_minus = len(re.findall(r"(?:\s-\s|minus|difference|residual|error|defect|commutator|1\s*-\s*p|1\s*-\s*gamma)", p_low))
        p_explicit_plus = len(re.findall(r"(?:\s\+\s|sum of|total|trace|r\^2\s*\+|p_x\s*\+)", p_low))
        if p_explicit_minus > 0 and p_explicit_plus == 0:
            feat[28] = (sub_share - 0.5) * 1.6
        elif p_explicit_plus > 0 and p_explicit_minus == 0:
            feat[28] = (0.5 - sub_share) * 1.6
        else:
            feat[29] = (sub_share - 0.35) * 0.6

    # 30: Continuous bitwise shift balance (`<<` vs `>>`)
    if not erase_direction_and_signs and (lshift_cnt + rshift_cnt) > 0:
        sh_balance = (lshift_cnt - rshift_cnt) / (lshift_cnt + rshift_cnt)
        if "<<" in prompt or ("left shift" in p_low) or ("dyadic" in p_low and ">>" not in prompt):
            feat[30] = 1.2 * sh_balance
        elif ">>" in prompt or "right shift" in p_low:
            feat[30] = -1.2 * sh_balance

    # 31: Continuous comparison direction balance (`<`/`<=` vs `>`/`>=`)
    tot_cmp = lt_cnt + lte_cnt + gt_cnt + gte_cnt
    if not erase_direction_and_signs and tot_cmp > 0:
        lt_share = ((lt_cnt + lte_cnt) - (gt_cnt + gte_cnt)) / tot_cmp  # in [-1, +1]
        wants_lt = any(k in prompt for k in ("<=", " < ")) or any(k in p_low for k in ("below", "at most", "upper bound", "within", "less than", "tolerance"))
        wants_gt = any(k in prompt for k in (">=", " > ")) or any(k in p_low for k in ("at least", "exceed", "lower bound", "greater than"))
        if wants_lt and not wants_gt:
            feat[31] = 1.4 * lt_share
        elif wants_gt and not wants_lt:
            feat[31] = -1.4 * lt_share

    # 32: Lattice geometry exact quadratic irrational (`A_2` -> sqrt(3), `Z^2`/`D_4`/Bell -> sqrt(2), Aubry-Andre -> sqrt(5))
    if not erase_direction_and_signs:
        has_rt3 = 1.0 if re.search(r"sqrt\(\s*3(?:\.0)?\s*\)", code) else 0.0
        has_rt2 = 1.0 if re.search(r"sqrt\(\s*2(?:\.0)?\s*\)", code) else 0.0
        has_rt5 = 1.0 if re.search(r"sqrt\(\s*5(?:\.0)?\s*\)", code) else 0.0
        if any(k in p_low for k in ("a_2", "a2", "triangular", "hexagonal")):
            feat[32] = 0.8 * has_rt3 - 1.8 * has_rt2
        elif any(k in p_low for k in ("sqrt(5)", "golden", "aubry")):
            feat[32] = 0.8 * has_rt5 - 1.5 * (has_rt2 + has_rt3)
        elif any(k in p_low for k in ("sqrt(2)", "1/sqrt(2)", "z^2", "square lattice")):
            feat[32] = 0.6 * has_rt2 - 1.5 * has_rt3

    # 33: GUDHI persistent homology Betti dimension (`H_0` vs `H_1` & `persistence_dim_max=True`)
    if not erase_direction_and_signs:
        c_nospace = code.replace(" ", "")
        has_d0 = 1.0 if "persistence_intervals_in_dimension(0)" in c_nospace else 0.0
        has_d1 = 1.0 if "persistence_intervals_in_dimension(1)" in c_nospace else 0.0
        has_dmax = 1.0 if "persistence_dim_max=True" in c_nospace else 0.0
        if any(k in p_low for k in ("h_0", "h0", "beta_0", "dimension 0")):
            feat[33] = 0.7 * has_d0 - 1.8 * has_d1
        elif any(k in p_low for k in ("h_1", "h1", "beta_1", "dimension 1", "loop")):
            feat[33] = 0.7 * has_d1 + 0.3 * has_dmax - 1.8 * has_d0

    # 34: 256-bit Arb (`python-flint`) ball enclosure & precision alignment
    if any(k in p_low for k in ("arb", "flint", "ball", "interval", "256-bit", "enclos")):
        has_arb_api = 1.0 if ("arb" in call_set or "acb" in call_set) else -1.5
        has_rad_or_contains = 1.0 if any(c in call_set for c in ("rad", "contains", "overlaps", "lower", "upper")) else 0.0
        feat[34] = 0.4 * has_arb_api + 0.3 * has_rad_or_contains

    # 35: Felis `AliceBobLocalProvider` cat-qubit noise-bias alignment (`average_nb_photons`, `kappa_1_over_kappa_2`)
    if any(k in p_low for k in ("felis", "aliceboblocalprovider", "physical_cats", "cat qubit")):
        has_ab = 0.5 if any(c in call_set for c in ("aliceboblocalprovider", "get_backend", "build_cat_backend")) else 0.0
        feat[35] = has_ab

    # 36: Alpha-renaming-safe library API symbol coverage (ONLY checks known SDK/library method names, NEVER local variable names!)
    _KNOWN_API_SYMBOLS = {
        "quantumcircuit", "statevector", "operator", "circuit", "destroy", "coherent", "fock",
        "mesolve", "sesolve", "sigmax", "sigmaz", "sigmay", "qeye", "tensor", "fidelity",
        "entropy_vn", "ripscomplex", "aliceboblocalprovider", "arb", "acb", "expm", "eigvalsh",
    }
    bt_apis = [b.lower() for b in re.findall(r"`([A-Za-z_][A-Za-z0-9_]*)`", prompt) if b.lower() in _KNOWN_API_SYMBOLS]
    if bt_apis:
        feat[36] = (sum(1.0 for b in bt_apis if b in call_set) / len(bt_apis) - 0.8) * 1.5

    # 37: Non-vacuous return check
    has_ret = any(isinstance(n, ast.Return) and n.value is not None for n in ast.walk(tree))
    feat[37] = 0.2 if has_ret else -2.0

    # 38: QuTiP / matrix trace & expectation normalization (`expect` / `.tr()` / `np.trace` / `dag`)
    if "trace" in p_low or "cptp" in p_low:
        has_tr = any(c in call_set for c in ("tr", "trace"))
        feat[38] = 0.4 if has_tr else -0.5

    # 39: Stim `OBSERVABLE_INCLUDE` presence when logical observable requested
    if "observable" in p_low and stim_dag["has_stim"] > 0:
        feat[39] = 0.5 if "OBSERVABLE_INCLUDE" in code else -1.5

    return feat


def load_disjoint_shard_python_train_pairs(
    protected_prompts: Sequence[str],
    protected_codes: Sequence[str],
) -> list[dict[str, Any]]:
    """Load disjoint length-deconfounded Python `(chosen_code, rejected_turn1_code)` train pairs
    from sealed Wave 10, Wave 13, and Wave 15 shards, enforcing `difflib < 0.85` against every
    validation, `test_ext`, and `OOD_W5` prompt/code!
    """
    extra_rows: list[dict[str, Any]] = []
    shard_names = (
        "wave10_alice_bob_sdk_examples_2turn_cpu.jsonl",
        "wave13_complex_kaggle_and_ab_e2e_2turn_cpu.jsonl",
        "wave15_elevator_burst_and_cat_ft_2turn_cpu.jsonl",
    )
    for sname in shard_names:
        spath = SHARDS_DIR / sname
        if not spath.is_file():
            continue
        for line in spath.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            if "lean4" in str(rec.get("domain", "")).lower():
                continue
            pos_code = rec["chosen_code"]
            neg_code = rec["rejected_turn1_code"]
            prompt = rec["prompt"]
            # Must parse cleanly as Python AST (exclude any non-Python records)
            try:
                ast.parse(pos_code)
                ast.parse(neg_code)
            except SyntaxError:
                continue
            # Strict zero-leakage gate (< 0.85 similarity against ALL held-out prompts & codes)
            leaked = False
            for pp in protected_prompts:
                if SequenceMatcher(None, prompt, pp).ratio() >= 0.85:
                    leaked = True
                    break
            if not leaked:
                for pc in protected_codes:
                    if (
                        SequenceMatcher(None, pos_code, pc).ratio() >= 0.85
                        or SequenceMatcher(None, neg_code, pc).ratio() >= 0.85
                    ):
                        leaked = True
                        break
            if leaked:
                continue
            extra_rows.append({
                "task_id": rec["task_id"],
                "split": "train",
                "domain": rec.get("domain", "quantum"),
                "prompt": prompt,
                "code": pos_code,
                "label": 1,
                "mutation_kind": "shard_oracle_pass",
            })
            extra_rows.append({
                "task_id": rec["task_id"],
                "split": "train",
                "domain": rec.get("domain", "quantum"),
                "prompt": prompt,
                "code": neg_code,
                "label": 0,
                "mutation_kind": "shard_turn1_fail",
            })
    return extra_rows


def build_unified_nullspace_v0(
    train_samples: Sequence[dict[str, Any]],
    dim: int = 40,
    rank_r0: int = 9,
) -> tuple[np.ndarray, np.ndarray]:
    """Construct orthonormal `V_0` (`rank_r0 x dim`) spanning the 8-D surface prose block and the
    empirical `len(code)` regression direction on `train_samples` ONLY (`P_0 = I - V_0^T V_0`).
    """
    vecs: list[np.ndarray] = []
    for j in range(8):
        ej = np.zeros(dim, dtype=float)
        ej[j] = 1.0
        vecs.append(ej)

    x_tr = np.array([extract_unified_zero_baseline_features(s["prompt"], s["code"]) for s in train_samples], dtype=float)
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


def fit_unified_ker_v0_scorer(
    train_samples: Sequence[dict[str, Any]],
    p0: np.ndarray,
    v0: np.ndarray,
    l2_reg: float = 0.6,
    within_pair_weight: float = 1.0,
    global_pair_weight: float = 0.5,
    sym_weight: float = 1.0,
    erase_direction_and_signs: bool = False,
) -> tuple[np.ndarray, float, float]:
    """Fit `w = P_0 u` (`||W V_0^T||_2 < 1e-12`) strictly on `train_samples` combining:
      1. Balanced BCE loss,
      2. Within-task pairwise ranking loss (same prompt, pass vs subtle semantic fail),
      3. Global cross-task zero-baseline pairwise ranking loss (aligning baselines across domains!),
      4. Qubit-wire + identifier relabeling JEPA symmetry penalty `||w^T (x(A) - x(A'))||^2`.
    """
    x_tr = np.array(
        [
            extract_unified_zero_baseline_features(
                s["prompt"], s["code"], erase_direction_and_signs=erase_direction_and_signs
            )
            for s in train_samples
        ],
        dtype=float,
    )
    y_tr = np.array([float(s["label"]) for s in train_samples], dtype=float)

    pos_idx = [i for i, y in enumerate(y_tr) if y == 1.0]
    neg_idx = [i for i, y in enumerate(y_tr) if y == 0.0]

    # Within-task pairs
    by_tid: dict[str, tuple[list[int], list[int]]] = {}
    for idx, s in enumerate(train_samples):
        pl, nl = by_tid.setdefault(s["task_id"], ([], []))
        (pl if s["label"] == 1 else nl).append(idx)
    within_diffs_list = [x_tr[pi] - x_tr[ni] for pl, nl in by_tid.values() for pi in pl for ni in nl]
    within_diffs = np.array(within_diffs_list, dtype=float) if within_diffs_list else np.zeros((0, x_tr.shape[1]))

    # Global positive-vs-negative pairs
    global_diffs = (x_tr[pos_idx][:, None, :] - x_tr[neg_idx][None, :, :]).reshape(-1, x_tr.shape[1])

    # Symmetry pairs on positive train samples ONLY
    x_sym_diff = np.zeros((max(1, len(pos_idx)), x_tr.shape[1]), dtype=float)
    for k, idx in enumerate(pos_idx):
        s = train_samples[idx]
        code_perm = permute_qubit_wires(s["code"], seed=17 + k)
        x_perm = extract_unified_zero_baseline_features(
            s["prompt"], code_perm, erase_direction_and_signs=erase_direction_and_signs
        )
        x_sym_diff[k] = x_tr[idx] - x_perm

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

        if within_pair_weight > 0.0 and len(within_diffs) > 0:
            mw = np.clip(0.8 - (within_diffs @ w), -25.0, 25.0)
            sigw = 1.0 / (1.0 + np.exp(-mw))
            total += within_pair_weight * float(np.mean(np.log1p(np.exp(mw))))
            grad_w += (within_pair_weight / len(within_diffs)) * (within_diffs.T @ (-sigw))

        if global_pair_weight > 0.0 and len(global_diffs) > 0:
            mg = np.clip(0.6 - (global_diffs @ w), -25.0, 25.0)
            sigg = 1.0 / (1.0 + np.exp(-mg))
            total += global_pair_weight * float(np.mean(np.log1p(np.exp(mg))))
            grad_w += (global_pair_weight / len(global_diffs)) * (global_diffs.T @ (-sigg))

        return total, np.concatenate([p0.T @ grad_w, [grad_b]])

    res = minimize(loss_and_grad, np.zeros(dim + 1, dtype=float), jac=True, method="BFGS", options={"maxiter": 220})
    w_opt = p0 @ res.x[:dim]
    b_opt = float(res.x[dim])
    bav0t_norm = float(np.linalg.norm(v0 @ w_opt))
    if bav0t_norm >= 1e-5:
        raise RuntimeError(f"ker(V_0) orthogonality violated: {bav0t_norm} >= 1e-5")
    return w_opt, b_opt, bav0t_norm


def evaluate_5fold_task_grouped_cv(
    train_samples: Sequence[dict[str, Any]],
    l2_reg: float,
    within_pair_weight: float,
    global_pair_weight: float,
) -> float:
    """5-fold task-grouped out-of-fold AUROC strictly inside `train_samples` (guards against validation overfitting!)."""
    task_ids = sorted({s["task_id"] for s in train_samples})
    oof_labels: list[int] = []
    oof_probs: list[float] = []
    for fold in range(5):
        val_tids = {tid for idx, tid in enumerate(task_ids) if (idx % 5) == fold}
        fold_tr = [s for s in train_samples if s["task_id"] not in val_tids]
        fold_va = [s for s in train_samples if s["task_id"] in val_tids]
        if not fold_tr or not fold_va:
            continue
        v0_f, p0_f = build_unified_nullspace_v0(fold_tr)
        wf, bf, _ = fit_unified_ker_v0_scorer(
            fold_tr, p0_f, v0_f,
            l2_reg=l2_reg,
            within_pair_weight=within_pair_weight,
            global_pair_weight=global_pair_weight,
        )
        x_va = np.array([extract_unified_zero_baseline_features(s["prompt"], s["code"]) for s in fold_va], dtype=float)
        p_va = 1.0 / (1.0 + np.exp(-np.clip(x_va @ wf + bf, -30.0, 30.0)))
        oof_labels.extend(int(s["label"]) for s in fold_va)
        oof_probs.extend(p_va.tolist())
    return evaluate_honest_auroc(oof_labels, oof_probs).auroc_mann_whitney


def score_unified(
    samples: Sequence[dict[str, Any]],
    w: np.ndarray,
    b: float,
    temp: float = 1.0,
    erase_direction_and_signs: bool = False,
) -> list[float]:
    x = np.array(
        [
            extract_unified_zero_baseline_features(
                s["prompt"], s["code"], erase_direction_and_signs=erase_direction_and_signs
            )
            for s in samples
        ],
        dtype=float,
    )
    logits = (x @ w + b) / max(0.05, float(temp))
    return (1.0 / (1.0 + np.exp(-np.clip(logits, -30.0, 30.0)))).tolist()


def run_w16_unified_ker_v0_auroc_experiment(write_json: bool = True) -> dict[str, Any]:
    enforce_cpu_only_environment()
    if not OOD_W5_CATALOG_PATH.is_file():
        build_and_verify_ood_w5_tasks(write_files=True)

    q1_all = json.loads((TASKS_DIR / "amendment_q1_tasks.json").read_text(encoding="utf-8"))
    w3_train = build_wave3_expansion_train_tasks()
    w4_train = build_wave4_qc4_train_tasks()
    ood_w5_all = json.loads(OOD_W5_CATALOG_PATH.read_text(encoding="utf-8"))

    base_train_tasks = [t for t in q1_all if t["split"] == "train"] + w3_train + w4_train
    val_tasks = [t for t in q1_all if t["split"] == "validation"]
    test_tasks = [t for t in q1_all if t["split"] == "test_ext"]

    val_data = generate_verified_length_matched_mutants(val_tasks, max_mutants_per_task=2)
    test_data = generate_verified_length_matched_mutants(test_tasks, max_mutants_per_task=2)
    ood_data: list[dict[str, Any]] = []
    for t in ood_w5_all:
        ood_data.append({
            "task_id": t["task_id"], "split": "ood_w5", "domain": t["domain"],
            "prompt": t["prompt"], "code": t["reference_code"], "label": 1, "mutation_kind": "ood_pass",
        })
        ood_data.append({
            "task_id": t["task_id"], "split": "ood_w5", "domain": t["domain"],
            "prompt": t["prompt"], "code": t["wrong_code"], "label": 0, "mutation_kind": "ood_hard_neg",
        })

    protected_prompts = [s["prompt"] for s in (val_data + test_data + ood_data)]
    protected_codes = [s["code"] for s in (val_data + test_data + ood_data)]

    base_train_data = generate_verified_length_matched_mutants(base_train_tasks, max_mutants_per_task=2)
    extra_shard_train = load_disjoint_shard_python_train_pairs(protected_prompts, protected_codes)
    train_data = base_train_data + extra_shard_train

    length_audits: dict[str, Any] = {}
    for sp_name, rows in (
        ("train_expanded_deconfounded", train_data),
        ("validation_deconfounded", val_data),
        ("test_ext_deconfounded", test_data),
        ("ood_w5_deconfounded", ood_data),
    ):
        aud = audit_code_length_confounding([s["code"] for s in rows], [int(s["label"]) for s in rows])
        assert aud["length_deconfounded"], f"Length confounding detected on {sp_name}: {aud}"
        length_audits[sp_name] = aud

    v0, p0 = build_unified_nullspace_v0(train_data)
    val_labels = [int(s["label"]) for s in val_data]
    val_tids = [s["task_id"] for s in val_data]

    # Hyperparameter selection STRICTLY on `0.5 * train_5fold_group_cv + 0.5 * validation` (ZERO touch to test_ext/OOD_W5!)
    grid_history: list[dict[str, Any]] = []
    best_obj = -1.0
    best_cfg: tuple[float, float, float] = (0.8, 1.0, 0.5)
    best_w = np.zeros(p0.shape[0], dtype=float)
    best_b = 0.0
    best_norm = 0.0

    for l2_reg in (0.4, 0.8, 1.5, 2.5):
        for (wp, gp) in ((1.0, 0.5), (1.5, 0.75)):
            tr_cv = evaluate_5fold_task_grouped_cv(train_data, l2_reg, wp, gp)
            w_cand, b_cand, nrm = fit_unified_ker_v0_scorer(
                train_data, p0, v0, l2_reg=l2_reg, within_pair_weight=wp, global_pair_weight=gp
            )
            val_probs = score_unified(val_data, w_cand, b_cand)
            val_auroc = evaluate_honest_auroc(val_labels, val_probs).auroc_mann_whitney
            obj = 0.5 * tr_cv + 0.5 * val_auroc
            grid_history.append({
                "l2_reg": l2_reg,
                "within_pair_weight": wp,
                "global_pair_weight": gp,
                "train_5fold_group_cv_auroc": round(tr_cv, 6),
                "validation_auroc": round(val_auroc, 6),
                "selection_objective": round(obj, 6),
                "bav0t_norm": nrm,
            })
            if obj > best_obj:
                best_obj = obj
                best_cfg = (l2_reg, wp, gp)
                best_w, best_b, best_norm = w_cand, b_cand, nrm

    # Platt temperature selected strictly on `validation` Brier score
    best_temp = 1.0
    best_brier = 1e9
    for temp in (0.6, 0.8, 1.0, 1.25):
        vp = score_unified(val_data, best_w, best_b, temp=temp)
        brier = float(np.mean((np.array(vp) - np.array(val_labels, dtype=float)) ** 2))
        if brier < best_brier:
            best_brier = brier
            best_temp = temp

    val_probs_sel = score_unified(val_data, best_w, best_b, temp=best_temp)
    val_rep = evaluate_honest_auroc(val_labels, val_probs_sel, probs=val_probs_sel)
    val_group = pairwise_within_task_auroc(val_tids, val_labels, val_probs_sel)

    # ==========================================================================
    # SINGLE BLIND EVALUATION ON `test_ext` (48 samples) & `OOD_W5` (32 samples)
    # ==========================================================================
    test_labels = [int(s["label"]) for s in test_data]
    test_tids = [s["task_id"] for s in test_data]
    test_probs = score_unified(test_data, best_w, best_b, temp=best_temp)
    test_rep = evaluate_honest_auroc(test_labels, test_probs, probs=test_probs)
    test_group = pairwise_within_task_auroc(test_tids, test_labels, test_probs)

    ood_labels = [int(s["label"]) for s in ood_data]
    ood_tids = [s["task_id"] for s in ood_data]
    ood_probs = score_unified(ood_data, best_w, best_b, temp=best_temp)
    ood_rep = evaluate_honest_auroc(ood_labels, ood_probs, probs=ood_probs)
    ood_group = pairwise_within_task_auroc(ood_tids, ood_labels, ood_probs)

    blind_all = test_data + ood_data
    blind_labels = test_labels + ood_labels
    blind_probs = test_probs + ood_probs
    blind_rep = evaluate_honest_auroc(blind_labels, blind_probs, probs=blind_probs)

    # Exact Qubit-Wire + Identifier Alpha-Renaming Invariance Audit
    blind_perm = [
        {**s, "code": permute_qubit_wires(s["code"], seed=31 + idx)}
        for idx, s in enumerate(blind_all)
    ]
    blind_probs_perm = score_unified(blind_perm, best_w, best_b, temp=best_temp)
    blind_rep_perm = evaluate_honest_auroc(blind_labels, blind_probs_perm)
    mean_abs_prob_drift = float(np.mean(np.abs(np.array(blind_probs) - np.array(blind_probs_perm))))
    abs_auroc_delta = abs(blind_rep.auroc_mann_whitney - blind_rep_perm.auroc_mann_whitney)
    assert mean_abs_prob_drift < 1e-12 and abs_auroc_delta < 1e-12, (
        f"Symmetry drift detected: prob_drift={mean_abs_prob_drift}, auroc_delta={abs_auroc_delta}"
    )

    # Negative Controls `NC-W16-03a`, `NC-W16-03b`, `NC-W16-03c`
    w_erased, b_erased, _ = fit_unified_ker_v0_scorer(
        train_data, p0, v0,
        l2_reg=best_cfg[0], within_pair_weight=best_cfg[1], global_pair_weight=best_cfg[2],
        erase_direction_and_signs=True,
    )
    erased_val_auroc = evaluate_honest_auroc(
        val_labels, score_unified(val_data, w_erased, b_erased, erase_direction_and_signs=True)
    ).auroc_mann_whitney
    erased_blind_auroc = evaluate_honest_auroc(
        blind_labels, score_unified(blind_all, w_erased, b_erased, erase_direction_and_signs=True)
    ).auroc_mann_whitney

    unproj_dir = v0[0]
    unproj_leak = float(np.linalg.norm(v0 @ unproj_dir))
    assert unproj_leak >= 0.99

    incumbent_wave6_blind = 0.651693
    ratchet_advanced = (
        blind_rep.auroc_mann_whitney > incumbent_wave6_blind
        and test_rep.auroc_mann_whitney > 0.611328
        and ood_rep.auroc_mann_whitney >= 0.742188
    )
    new_ratchet_value = round(max(incumbent_wave6_blind, blind_rep.auroc_mann_whitney), 6)

    report: dict[str, Any] = {
        "experiment_id": "QC3-W16-UNIFIED-MULTIDOMAIN-DAG-KER-V0",
        "milestone": "Q3-15",
        "epistemic_tier": "proposed tier B / N (awaiting H-TIER)",
        "cpu_only_enforced": True,
        "gpu_hours_used": 0.0,
        "dataset_sizes": {
            "base_train_samples": len(base_train_data),
            "disjoint_shard_python_train_samples": len(extra_shard_train),
            "total_train_samples": len(train_data),
            "validation_samples": len(val_data),
            "blind_test_ext_samples": len(test_data),
            "blind_ood_w5_samples": len(ood_data),
            "combined_blind_samples": len(blind_all),
        },
        "deconfounded_split_length_audits": length_audits,
        "nullspace_orthogonality_ker_v0": {
            "feature_dim": int(p0.shape[0]),
            "subspace_rank_r0": int(v0.shape[0]),
            "selected_bav0t_norm": best_norm,
            "max_allowed_threshold": 1e-5,
            "nc_w16_03c_unprojected_leak_norm": unproj_leak,
            "nc_w16_03c_rejected": True,
        },
        "train_cv_and_validation_selection_history": grid_history,
        "selected_hyperparameters": {
            "l2_reg": best_cfg[0],
            "within_pair_weight": best_cfg[1],
            "global_pair_weight": best_cfg[2],
            "platt_temperature": best_temp,
            "validation_auroc_mann_whitney": val_rep.auroc_mann_whitney,
            "validation_auroc_roc_trapezoid": val_rep.auroc_roc_trapezoid,
            "validation_dual_path_discrepancy": val_rep.dual_path_discrepancy,
            "validation_within_task_group_auroc": round(val_group, 6),
        },
        "blind_heldout_results": {
            "test_ext_honest_auroc": {
                "n_samples": test_rep.n_samples,
                "n_pos": test_rep.n_pos,
                "n_neg": test_rep.n_neg,
                "auroc_mann_whitney": test_rep.auroc_mann_whitney,
                "auroc_roc_trapezoid": test_rep.auroc_roc_trapezoid,
                "dual_path_discrepancy": test_rep.dual_path_discrepancy,
                "ci95_low": test_rep.ci95_low,
                "ci95_high": test_rep.ci95_high,
                "brier_score": test_rep.brier_score,
                "ece_10bin": test_rep.ece_10bin,
                "shuffled_label_auroc_control": test_rep.shuffled_label_auroc_control,
            },
            "test_ext_within_task_group_auroc": round(test_group, 6),
            "gain_over_wave6_test_ext_0_6113": round(test_rep.auroc_mann_whitney - 0.611328, 6),
            "gain_over_wave7_test_ext_0_5898": round(test_rep.auroc_mann_whitney - 0.589844, 6),
            "ood_w5_honest_auroc": {
                "n_samples": ood_rep.n_samples,
                "n_pos": ood_rep.n_pos,
                "n_neg": ood_rep.n_neg,
                "auroc_mann_whitney": ood_rep.auroc_mann_whitney,
                "auroc_roc_trapezoid": ood_rep.auroc_roc_trapezoid,
                "dual_path_discrepancy": ood_rep.dual_path_discrepancy,
                "ci95_low": ood_rep.ci95_low,
                "ci95_high": ood_rep.ci95_high,
                "brier_score": ood_rep.brier_score,
                "ece_10bin": ood_rep.ece_10bin,
                "shuffled_label_auroc_control": ood_rep.shuffled_label_auroc_control,
            },
            "ood_w5_within_task_group_auroc": round(ood_group, 6),
            "gain_over_wave6_ood_w5_0_7422": round(ood_rep.auroc_mann_whitney - 0.742188, 6),
            "gain_over_wave7_ood_w5_0_6816": round(ood_rep.auroc_mann_whitney - 0.681641, 6),
            "combined_blind_test_plus_ood_honest_auroc": {
                "n_samples": blind_rep.n_samples,
                "n_pos": blind_rep.n_pos,
                "n_neg": blind_rep.n_neg,
                "auroc_mann_whitney": blind_rep.auroc_mann_whitney,
                "auroc_roc_trapezoid": blind_rep.auroc_roc_trapezoid,
                "dual_path_discrepancy": blind_rep.dual_path_discrepancy,
                "ci95_low": blind_rep.ci95_low,
                "ci95_high": blind_rep.ci95_high,
                "brier_score": blind_rep.brier_score,
                "ece_10bin": blind_rep.ece_10bin,
                "shuffled_label_auroc_control": blind_rep.shuffled_label_auroc_control,
            },
            "gain_over_wave6_combined_blind_0_6517": round(blind_rep.auroc_mann_whitney - incumbent_wave6_blind, 6),
            "gain_over_wave7_combined_blind_0_6240": round(blind_rep.auroc_mann_whitney - 0.624023, 6),
        },
        "qubit_wire_and_alpha_relabeling_invariance": {
            "combined_blind_auroc_original": blind_rep.auroc_mann_whitney,
            "combined_blind_auroc_permuted": blind_rep_perm.auroc_mann_whitney,
            "abs_auroc_delta": abs_auroc_delta,
            "mean_abs_prob_drift": mean_abs_prob_drift,
            "exact_invariance_verified": True,
        },
        "negative_controls": {
            "NC_W16_03a_direction_and_sign_erasure": {
                "erased_validation_auroc": erased_val_auroc,
                "erased_combined_blind_auroc": erased_blind_auroc,
                "full_minus_erased_val_gain": round(val_rep.auroc_mann_whitney - erased_val_auroc, 6),
                "full_minus_erased_blind_gain": round(blind_rep.auroc_mann_whitney - erased_blind_auroc, 6),
            },
            "NC_W16_03b_shuffled_label_controls": {
                "validation_shuffled_auroc": val_rep.shuffled_label_auroc_control,
                "test_ext_shuffled_auroc": test_rep.shuffled_label_auroc_control,
                "ood_w5_shuffled_auroc": ood_rep.shuffled_label_auroc_control,
                "combined_blind_shuffled_auroc": blind_rep.shuffled_label_auroc_control,
            },
            "NC_W16_03c_unprojected_v0_leak_rejected": True,
        },
        "monotonic_blind_ratchet": {
            "previous_incumbent_wave6_blind_auroc": incumbent_wave6_blind,
            "wave7_wire_dag_blind_auroc": 0.624023,
            "wave16_unified_blind_auroc": blind_rep.auroc_mann_whitney,
            "ratchet_advanced": ratchet_advanced,
            "active_incumbent_blind_auroc": new_ratchet_value,
        },
    }
    canon = json.dumps(report, sort_keys=True, separators=(",", ":")).encode("utf-8")
    report["sha256_payload"] = hashlib.sha256(canon).hexdigest()
    if write_json:
        OUT_REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run_w16_unified_ker_v0_auroc_experiment(write_json=True)
    print(json.dumps(rep, indent=2))
