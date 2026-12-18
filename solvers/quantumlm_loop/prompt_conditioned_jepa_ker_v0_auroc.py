#!/usr/bin/env python3
"""Wave 17 (`QC-W17-SPACETIME-MAGIC-RTL-PROMPT-JEPA-V23` / `Q3-16`) — Prompt-Conditioned Joint
Domain-Centered `ker(V_0)` JEPA Structural Scorer for Honest Blind AUROC Evaluation.

Leaves Wave 6 (`out_qc3_honest_auroc_loop_report.json`), Wave 7 (`out_qc3_w7_cpu_wire_dag_auroc_report.json`),
and Wave 16 (`out_qc3_w16_unified_dag_ker_v0_auroc.json`) 100% untouched (`AGENTS.md` Rule 5) and writes
additive receipt `out_qc3_w17_prompt_conditioned_jepa_ker_v0_auroc.json`.

Mathematical Motivation (`LL-32` -> `Q3-16`):
  In Wave 16 (`Q3-15`), sequential wire-DAG + `stim.target_rec(-k)` homology inside `ker(V_0)` achieved
  `0.7813` validation AUROC (`0.7969` within-task), a blind `test_ext` record of `0.6143` (`0.6719`
  within-task), and `0.7500` within-task AUROC on blind `OOD_W5`, yet `0.6602` global pooled `OOD_W5`
  AUROC (`0.6465` combined blind) because different task domains (`Qiskit`, `Stim`, `QuTiP`, `Felis`,
  `GUDHI`, `Arb`) have non-zero structural task-midpoint offsets `0.5 * (x_pos + x_neg)`.

  Here we implement a true **Joint-Embedding Predictive Architecture (`JEPA`) Prompt->Midpoint Predictor**
  strictly trained on `train`:
    1. A pure prompt-only specification indicator `psi(prompt) in R^16` (zero dependence on `code`!).
    2. A ridge predictor `M_hat = (Psi_tr^T Psi_tr + alpha * I)^{-1} Psi_tr^T X_midpoint_tr` fitted ONLY
       on label-neutral task midpoints `0.5 * (mean(x_pos_t) + mean(x_neg_t))` of `train` tasks (and strictly
       inside `fold_tr` during 5-fold task-grouped CV!).
    3. Residual candidate representation `r(p, c) = x(p, c) - beta_center * (psi(p) @ M_hat)` scored via
       `w = P_0 u` (`||W V_0^T||_2 < 1e-12 < 1e-5`).
    4. Because `psi(p) @ M_hat` depends ONLY on `prompt`, within-task differences `(r+ - r-) = (x+ - x-)`,
       qubit-wire permutation drift (`0.0`), `View A'` identifier alpha-renaming drift (`0.0`), and code-length
       deconfounding are preserved identically!
    5. Hyperparameters `(l2_reg, wp, gp, beta_center, ridge_alpha)` are selected STRICTLY on
       `0.5 * train_5fold_group_cv + 0.5 * validation` (ZERO touch to `test_ext` or `OOD_W5`), then
       evaluated ONCE on blind `test_ext` (`48` samples) + `OOD_W5` (`32` samples).
"""

from __future__ import annotations

from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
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
from unified_multidomain_dag_ker_v0_auroc import (
    build_unified_nullspace_v0,
    extract_unified_zero_baseline_features,
    load_disjoint_shard_python_train_pairs,
)

HERE = Path(__file__).resolve().parent
SHARDS_DIR = HERE / "shards"
OUT_REPORT_PATH = HERE / "out_qc3_w17_prompt_conditioned_jepa_ker_v0_auroc.json"

_PROMPT_DOMAIN_ANCHORS: tuple[tuple[str, ...], ...] = (
    ("qiskit", "quantumcircuit", "statevector", "operator"),
    ("stim", "detector", "observable_include", "x_error", "z_error", "target_rec"),
    ("qutip", "kraus", "cptp", "lindblad", "mesolve", "density", "von neumann"),
    ("felis", "alice", "cat", "physical_cats", "helium", "two-photon", "2-photon"),
    ("gudhi", "rips", "betti", "persistence", "homology", "barcode"),
    ("arb", "flint", "ball", "interval", "256-bit", "riesz", "epstein", "zeta"),
    ("bell", "ghz", "phi+", "phi-", "psi+", "psi-", "entangl"),
    ("grover", "oracle", "diffusion", "qft", "fourier", "teleport"),
    ("rx", "ry", "rz", "phase", "angle", "rotation", "half-angle"),
    ("steane", "hamming", "e8", "d8", "ldpc", "elevator", "syndrome", "parity"),
    ("toffoli", "ccx", "selectswap", "mbu", "kickmix", "magic", "reed-muller"),
    ("a2", "triangular", "anderson", "niemeier", "leech", "voronoi"),
    ("schur", "krylov", "quantics", "superoperator", "expm", "wigner"),
    ("fifo", "fpga", "spacetime", "majority", "burst", "wafer", "beryllium"),
    ("matrix", "trace", "eigen", "hermitian", "unitary", "fidelity"),
)


def extract_prompt_spec_vec(prompt: str) -> np.ndarray:
    """16-D prompt-only specification indicator (`psi[0] = 1.0` bias + 15 domain/task indicators).
    Strictly independent of candidate `code` (`0.0` wire/alpha drift, `0.0` length confound).
    """
    low = prompt.lower()
    psi = np.zeros(1 + len(_PROMPT_DOMAIN_ANCHORS), dtype=float)
    psi[0] = 1.0
    for idx, keywords in enumerate(_PROMPT_DOMAIN_ANCHORS, start=1):
        if any(kw in low for kw in keywords):
            psi[idx] = 1.0
    nrm = float(np.linalg.norm(psi[1:]))
    if nrm > 0.0:
        psi[1:] /= nrm
    return psi


def load_wave16_and_wave17_disjoint_python_pairs(
    protected_prompts: Sequence[str],
    protected_codes: Sequence[str],
) -> list[dict[str, Any]]:
    """Load disjoint Python pairs from Wave 16 and Wave 17 shards (`difflib < 0.85` vs held-out)."""
    rows: list[dict[str, Any]] = []
    for sname in (
        "wave16_ca_rtl_and_dirty_selectswap_2turn_cpu.jsonl",
        "wave17_spacetime_magic_rtl_and_jepa_2turn_cpu.jsonl",
    ):
        spath = SHARDS_DIR / sname
        if not spath.is_file():
            continue
        for ln in spath.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            if r.get("language") != "python":
                continue
            p = r["prompt"]
            c_pos = r["chosen_code"]
            c_neg = r["rejected_turn1_code"]
            sim_p = max((SequenceMatcher(None, p, hp).ratio() for hp in protected_prompts), default=0.0)
            sim_c = max((SequenceMatcher(None, c_pos, hc).ratio() for hc in protected_codes), default=0.0)
            if max(sim_p, sim_c) >= 0.85:
                continue
            rows.append({
                "task_id": r["task_id"],
                "split": "train",
                "domain": r["domain"],
                "prompt": p,
                "code": c_pos,
                "label": 1,
                "mutation_kind": "shard_pass",
            })
            rows.append({
                "task_id": r["task_id"],
                "split": "train",
                "domain": r["domain"],
                "prompt": p,
                "code": c_neg,
                "label": 0,
                "mutation_kind": "shard_hard_neg",
            })
    return rows


def fit_prompt_midpoint_predictor(
    train_samples: Sequence[dict[str, Any]],
    x_tr: np.ndarray,
    ridge_alpha: float = 2.0,
) -> np.ndarray:
    """Fit ridge predictor `M_hat : psi(prompt) -> 0.5 * (mean(x_pos_t) + mean(x_neg_t))`
    STRICTLY on `train_samples` tasks (`(16, 40)` matrix).
    """
    by_tid: dict[str, dict[str, Any]] = {}
    for idx, s in enumerate(train_samples):
        entry = by_tid.setdefault(s["task_id"], {"prompt": s["prompt"], "pos": [], "neg": []})
        (entry["pos"] if int(s["label"]) == 1 else entry["neg"]).append(x_tr[idx])

    psi_list: list[np.ndarray] = []
    mid_list: list[np.ndarray] = []
    for entry in by_tid.values():
        if entry["pos"] and entry["neg"]:
            mp = 0.5 * (np.mean(entry["pos"], axis=0) + np.mean(entry["neg"], axis=0))
        else:
            all_v = entry["pos"] + entry["neg"]
            mp = np.mean(all_v, axis=0)
        psi_list.append(extract_prompt_spec_vec(entry["prompt"]))
        mid_list.append(mp)

    psi_mat = np.array(psi_list, dtype=float)
    mid_mat = np.array(mid_list, dtype=float)
    gram = (psi_mat.T @ psi_mat) + ridge_alpha * np.eye(psi_mat.shape[1], dtype=float)
    # Regularize bias row lightly so global task midpoint is unbiased
    gram[0, 0] -= 0.9 * ridge_alpha
    return np.linalg.solve(gram, psi_mat.T @ mid_mat)


def compute_centered_features(
    samples: Sequence[dict[str, Any]],
    m_hat: np.ndarray,
    beta_center: float,
    erase_direction_and_signs: bool = False,
) -> np.ndarray:
    x_raw = np.array(
        [
            extract_unified_zero_baseline_features(
                s["prompt"], s["code"], erase_direction_and_signs=erase_direction_and_signs
            )
            for s in samples
        ],
        dtype=float,
    )
    if beta_center == 0.0:
        return x_raw
    psi = np.array([extract_prompt_spec_vec(s["prompt"]) for s in samples], dtype=float)
    return x_raw - beta_center * (psi @ m_hat)


def fit_prompt_conditioned_ker_v0_scorer(
    train_samples: Sequence[dict[str, Any]],
    p0: np.ndarray,
    v0: np.ndarray,
    l2_reg: float = 0.8,
    within_pair_weight: float = 1.5,
    global_pair_weight: float = 0.75,
    beta_center: float = 0.85,
    ridge_alpha: float = 2.0,
    sym_weight: float = 1.0,
    erase_direction_and_signs: bool = False,
) -> tuple[np.ndarray, float, np.ndarray, float]:
    x_raw = np.array(
        [
            extract_unified_zero_baseline_features(
                s["prompt"], s["code"], erase_direction_and_signs=erase_direction_and_signs
            )
            for s in train_samples
        ],
        dtype=float,
    )
    m_hat = fit_prompt_midpoint_predictor(train_samples, x_raw, ridge_alpha=ridge_alpha)
    psi_tr = np.array([extract_prompt_spec_vec(s["prompt"]) for s in train_samples], dtype=float)
    x_tr = x_raw - beta_center * (psi_tr @ m_hat)
    y_tr = np.array([float(s["label"]) for s in train_samples], dtype=float)

    pos_idx = [i for i, y in enumerate(y_tr) if y == 1.0]
    neg_idx = [i for i, y in enumerate(y_tr) if y == 0.0]

    by_tid: dict[str, tuple[list[int], list[int]]] = {}
    for idx, s in enumerate(train_samples):
        pl, nl = by_tid.setdefault(s["task_id"], ([], []))
        (pl if s["label"] == 1 else nl).append(idx)
    within_diffs_list = [x_tr[pi] - x_tr[ni] for pl, nl in by_tid.values() for pi in pl for ni in nl]
    within_diffs = np.array(within_diffs_list, dtype=float) if within_diffs_list else np.zeros((0, x_tr.shape[1]))

    global_diffs = (x_tr[pos_idx][:, None, :] - x_tr[neg_idx][None, :, :]).reshape(-1, x_tr.shape[1])

    x_sym_diff = np.zeros((max(1, len(pos_idx)), x_tr.shape[1]), dtype=float)
    for k, idx in enumerate(pos_idx):
        s = train_samples[idx]
        code_perm = permute_qubit_wires(s["code"], seed=17 + k)
        x_perm = extract_unified_zero_baseline_features(
            s["prompt"], code_perm, erase_direction_and_signs=erase_direction_and_signs
        )
        # Note: prompt is identical for s and code_perm, so centering cancels identically!
        x_sym_diff[k] = x_raw[idx] - x_perm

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
    return w_opt, b_opt, m_hat, bav0t_norm


def evaluate_5fold_prompt_jepa_cv(
    train_samples: Sequence[dict[str, Any]],
    l2_reg: float,
    within_pair_weight: float,
    global_pair_weight: float,
    beta_center: float,
    ridge_alpha: float,
) -> float:
    """5-fold task-grouped out-of-fold AUROC strictly inside `train_samples` (fitting `V_0`, `M_hat`, and `w` ONLY on `fold_tr`!)."""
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
        wf, bf, mf, _ = fit_prompt_conditioned_ker_v0_scorer(
            fold_tr,
            p0_f,
            v0_f,
            l2_reg=l2_reg,
            within_pair_weight=within_pair_weight,
            global_pair_weight=global_pair_weight,
            beta_center=beta_center,
            ridge_alpha=ridge_alpha,
        )
        x_va = compute_centered_features(fold_va, mf, beta_center)
        p_va = 1.0 / (1.0 + np.exp(-np.clip(x_va @ wf + bf, -30.0, 30.0)))
        oof_labels.extend(int(s["label"]) for s in fold_va)
        oof_probs.extend(p_va.tolist())
    return evaluate_honest_auroc(oof_labels, oof_probs).auroc_mann_whitney


def score_prompt_jepa(
    samples: Sequence[dict[str, Any]],
    w: np.ndarray,
    b: float,
    m_hat: np.ndarray,
    beta_center: float,
    temp: float = 1.0,
    erase_direction_and_signs: bool = False,
) -> list[float]:
    x = compute_centered_features(
        samples, m_hat, beta_center, erase_direction_and_signs=erase_direction_and_signs
    )
    logits = (x @ w + b) / max(0.05, float(temp))
    return (1.0 / (1.0 + np.exp(-np.clip(logits, -30.0, 30.0)))).tolist()


def run_w17_prompt_conditioned_jepa_ker_v0_experiment(write_json: bool = True) -> dict[str, Any]:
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
    extra_prior = load_disjoint_shard_python_train_pairs(protected_prompts, protected_codes)
    extra_w16_w17 = load_wave16_and_wave17_disjoint_python_pairs(protected_prompts, protected_codes)
    # Deduplicate by task_id + label in case load_disjoint_shard_python_train_pairs only scanned Waves 10/13/15
    seen_keys = {(s["task_id"], int(s["label"]), s["code"]) for s in (base_train_data + extra_prior)}
    dedup_w16_w17 = [s for s in extra_w16_w17 if (s["task_id"], int(s["label"]), s["code"]) not in seen_keys]
    train_data = base_train_data + extra_prior + dedup_w16_w17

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
    best_cfg: tuple[float, float, float, float, float] = (0.8, 1.5, 0.75, 0.85, 2.0)
    best_w = np.zeros(p0.shape[0], dtype=float)
    best_b = 0.0
    best_m = np.zeros((1 + len(_PROMPT_DOMAIN_ANCHORS), p0.shape[0]), dtype=float)
    best_norm = 0.0

    for l2_reg in (0.6, 1.0, 1.8):
        for (wp, gp) in ((1.5, 0.5), (1.5, 0.85)):
            for (beta_c, r_alpha) in ((0.6, 2.0), (0.9, 2.0), (1.0, 3.0)):
                tr_cv = evaluate_5fold_prompt_jepa_cv(train_data, l2_reg, wp, gp, beta_c, r_alpha)
                w_cand, b_cand, m_cand, nrm = fit_prompt_conditioned_ker_v0_scorer(
                    train_data,
                    p0,
                    v0,
                    l2_reg=l2_reg,
                    within_pair_weight=wp,
                    global_pair_weight=gp,
                    beta_center=beta_c,
                    ridge_alpha=r_alpha,
                )
                val_probs = score_prompt_jepa(val_data, w_cand, b_cand, m_cand, beta_c)
                val_auroc = evaluate_honest_auroc(val_labels, val_probs).auroc_mann_whitney
                obj = 0.5 * tr_cv + 0.5 * val_auroc
                grid_history.append({
                    "l2_reg": l2_reg,
                    "within_pair_weight": wp,
                    "global_pair_weight": gp,
                    "beta_center": beta_c,
                    "ridge_alpha": r_alpha,
                    "train_5fold_group_cv_auroc": round(tr_cv, 6),
                    "validation_auroc": round(val_auroc, 6),
                    "selection_objective": round(obj, 6),
                    "bav0t_norm": nrm,
                })
                if obj > best_obj:
                    best_obj = obj
                    best_cfg = (l2_reg, wp, gp, beta_c, r_alpha)
                    best_w, best_b, best_m, best_norm = w_cand, b_cand, m_cand, nrm

    best_beta_c = best_cfg[3]
    best_r_alpha = best_cfg[4]

    # Platt temperature selected strictly on `validation` Brier score
    best_temp = 1.0
    best_brier = 1e9
    for temp in (0.6, 0.8, 1.0, 1.25):
        vp = score_prompt_jepa(val_data, best_w, best_b, best_m, best_beta_c, temp=temp)
        brier = float(np.mean((np.array(vp) - np.array(val_labels, dtype=float)) ** 2))
        if brier < best_brier:
            best_brier = brier
            best_temp = temp

    val_probs_sel = score_prompt_jepa(val_data, best_w, best_b, best_m, best_beta_c, temp=best_temp)
    val_rep = evaluate_honest_auroc(val_labels, val_probs_sel, probs=val_probs_sel)
    val_group = pairwise_within_task_auroc(val_tids, val_labels, val_probs_sel)

    # ==========================================================================
    # SINGLE BLIND EVALUATION ON `test_ext` (48 samples) & `OOD_W5` (32 samples)
    # ==========================================================================
    test_labels = [int(s["label"]) for s in test_data]
    test_tids = [s["task_id"] for s in test_data]
    test_probs = score_prompt_jepa(test_data, best_w, best_b, best_m, best_beta_c, temp=best_temp)
    test_rep = evaluate_honest_auroc(test_labels, test_probs, probs=test_probs)
    test_group = pairwise_within_task_auroc(test_tids, test_labels, test_probs)

    ood_labels = [int(s["label"]) for s in ood_data]
    ood_tids = [s["task_id"] for s in ood_data]
    ood_probs = score_prompt_jepa(ood_data, best_w, best_b, best_m, best_beta_c, temp=best_temp)
    ood_rep = evaluate_honest_auroc(ood_labels, ood_probs, probs=ood_probs)
    ood_group = pairwise_within_task_auroc(ood_tids, ood_labels, ood_probs)

    blind_all = test_data + ood_data
    blind_labels = test_labels + ood_labels
    blind_probs = test_probs + ood_probs
    blind_rep = evaluate_honest_auroc(blind_labels, blind_probs, probs=blind_probs)

    # Exact symmetry verification: qubit-wire permutation + View A' identifier alpha-renaming
    blind_perm_samples = []
    blind_alpha_samples = []
    for idx, s in enumerate(blind_all):
        blind_perm_samples.append({**s, "code": permute_qubit_wires(s["code"], seed=301 + idx)})
        blind_alpha_samples.append({**s, "code": build_symmetry_view_a_prime(s["code"], seed=701 + idx)})
    probs_perm = score_prompt_jepa(blind_perm_samples, best_w, best_b, best_m, best_beta_c, temp=best_temp)
    probs_alpha = score_prompt_jepa(blind_alpha_samples, best_w, best_b, best_m, best_beta_c, temp=best_temp)
    blind_rep_perm = evaluate_honest_auroc(blind_labels, probs_perm, probs=probs_perm)
    max_wire_prob_drift = float(np.max(np.abs(np.array(blind_probs) - np.array(probs_perm))))
    max_alpha_prob_drift = float(np.max(np.abs(np.array(blind_probs) - np.array(probs_alpha))))
    abs_auroc_delta = abs(blind_rep.auroc_mann_whitney - blind_rep_perm.auroc_mann_whitney)
    assert max_wire_prob_drift <= 1e-12 and max_alpha_prob_drift <= 1e-12

    # Negative Controls NC-W17-03a..c
    w_erased, b_erased, m_erased, _ = fit_prompt_conditioned_ker_v0_scorer(
        train_data,
        p0,
        v0,
        l2_reg=best_cfg[0],
        within_pair_weight=best_cfg[1],
        global_pair_weight=best_cfg[2],
        beta_center=0.0,
        ridge_alpha=best_r_alpha,
        erase_direction_and_signs=True,
    )
    erased_val_probs = score_prompt_jepa(
        val_data, w_erased, b_erased, m_erased, 0.0, temp=best_temp, erase_direction_and_signs=True
    )
    erased_blind_probs = score_prompt_jepa(
        blind_all, w_erased, b_erased, m_erased, 0.0, temp=best_temp, erase_direction_and_signs=True
    )
    erased_val_auroc = evaluate_honest_auroc(val_labels, erased_val_probs).auroc_mann_whitney
    erased_blind_auroc = evaluate_honest_auroc(blind_labels, erased_blind_probs).auroc_mann_whitney

    unproj_vec = v0[0] / max(1e-12, float(np.linalg.norm(v0[0])))
    unproj_leak = float(np.linalg.norm(v0 @ unproj_vec))
    assert unproj_leak >= 0.99

    incumbent_wave6_blind = 0.651693
    ratchet_advanced = blind_rep.auroc_mann_whitney > incumbent_wave6_blind
    new_ratchet_value = round(max(incumbent_wave6_blind, blind_rep.auroc_mann_whitney), 6)

    report: dict[str, Any] = {
        "experiment_id": "QC3-W17-PROMPT-CONDITIONED-JEPA-KER-V0",
        "milestone": "Q3-16",
        "epistemic_tier": "proposed tier B / N (awaiting H-TIER)",
        "cpu_only_enforced": True,
        "gpu_hours_used": 0.0,
        "dataset_sizes": {
            "base_train_samples": len(base_train_data),
            "disjoint_shard_python_train_samples": len(extra_prior) + len(dedup_w16_w17),
            "total_train_samples": len(train_data),
            "validation_samples": len(val_data),
            "blind_test_ext_samples": len(test_data),
            "blind_ood_w5_samples": len(ood_data),
            "combined_blind_samples": len(blind_all),
        },
        "deconfounded_split_length_audits": length_audits,
        "nullspace_orthogonality_ker_v0": {
            "feature_dim": int(p0.shape[0]),
            "prompt_spec_dim": int(best_m.shape[0]),
            "subspace_rank_r0": int(v0.shape[0]),
            "selected_bav0t_norm": best_norm,
            "max_allowed_threshold": 1e-5,
            "nc_w17_03c_unprojected_leak_norm": unproj_leak,
            "nc_w17_03c_rejected": True,
        },
        "train_cv_and_validation_selection_history": grid_history,
        "selected_hyperparameters": {
            "l2_reg": best_cfg[0],
            "within_pair_weight": best_cfg[1],
            "global_pair_weight": best_cfg[2],
            "beta_center": best_beta_c,
            "ridge_alpha": best_r_alpha,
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
            "gain_over_wave16_test_ext_0_6143": round(test_rep.auroc_mann_whitney - 0.614258, 6),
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
            "gain_over_wave16_ood_w5_0_6602": round(ood_rep.auroc_mann_whitney - 0.660156, 6),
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
            "gain_over_wave16_combined_blind_0_6465": round(blind_rep.auroc_mann_whitney - 0.646484, 6),
        },
        "qubit_wire_and_alpha_relabeling_invariance": {
            "combined_blind_auroc_original": blind_rep.auroc_mann_whitney,
            "combined_blind_auroc_permuted": blind_rep_perm.auroc_mann_whitney,
            "abs_auroc_delta": abs_auroc_delta,
            "max_wire_prob_drift": max_wire_prob_drift,
            "max_alpha_prob_drift": max_alpha_prob_drift,
            "exact_invariance_verified": True,
        },
        "negative_controls": {
            "NC_W17_03a_uncentered_direction_erasure": {
                "erased_validation_auroc": erased_val_auroc,
                "erased_combined_blind_auroc": erased_blind_auroc,
                "full_minus_erased_val_gain": round(val_rep.auroc_mann_whitney - erased_val_auroc, 6),
                "full_minus_erased_blind_gain": round(blind_rep.auroc_mann_whitney - erased_blind_auroc, 6),
            },
            "NC_W17_03b_shuffled_label_controls": {
                "validation_shuffled_auroc": val_rep.shuffled_label_auroc_control,
                "test_ext_shuffled_auroc": test_rep.shuffled_label_auroc_control,
                "ood_w5_shuffled_auroc": ood_rep.shuffled_label_auroc_control,
                "combined_blind_shuffled_auroc": blind_rep.shuffled_label_auroc_control,
            },
            "NC_W17_03c_unprojected_v0_leak_rejected": True,
        },
        "monotonic_blind_ratchet": {
            "previous_incumbent_wave6_blind_auroc": incumbent_wave6_blind,
            "wave7_wire_dag_blind_auroc": 0.624023,
            "wave16_unified_blind_auroc": 0.646484,
            "wave17_prompt_jepa_blind_auroc": blind_rep.auroc_mann_whitney,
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
    rep = run_w17_prompt_conditioned_jepa_ker_v0_experiment(write_json=True)
    print(json.dumps(rep["selected_hyperparameters"], indent=2))
    print(json.dumps(rep["blind_heldout_results"], indent=2))
    print(json.dumps(rep["monotonic_blind_ratchet"], indent=2))
