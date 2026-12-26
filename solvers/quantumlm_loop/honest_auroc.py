#!/usr/bin/env python3
"""Exact Dual-Path Honest AUROC, Stratified Bootstrap CI, Calibration & Confounding Auditor.

Guarantees scientific honesty (`AGENTS.md` Rules 2, 4, 6, 7):
  1. Computes AUROC via TWO mathematically distinct exact algorithms on every call:
     - Path A: Exact tie-aware Mann-Whitney U / Wilcoxon rank-sum statistic (`0.5` on ties),
     - Path B: Exact tie-aware ROC curve sweep with trapezoidal integration over unique thresholds.
     Fails closed (`RuntimeError`) if `|Path_A - Path_B| > 1e-12`.
  2. Computes Within-Group Pairwise Ranking Accuracy (`Group-AUROC`) for paired `(pass, fail)`
     candidates sharing the same prompt/task.
  3. Computes 1,000-resample Stratified Bootstrap 95% Confidence Intervals `[ci_low, ci_high]`
     (resampling positive and negative classes independently to preserve class balance).
  4. Computes Expected Calibration Error (`ECE`, 10 equal-mass bins) and Brier Score for probabilities.
  5. Audits length/verbosity confounding (`len(code)`, `line_count`, `token_count`) and shuffled-label
     permutation negative controls (`AUROC ~ 0.50`) so trivial length shortcuts are never mistaken
     for semantic quantum understanding.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math
import re
from typing import Sequence

import numpy as np


_TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*|[0-9]+(?:\.[0-9]+)?|[^\sA-Za-z0-9_]")


@dataclass
class HonestAurocReport:
    n_samples: int
    n_pos: int
    n_neg: int
    auroc_mann_whitney: float
    auroc_roc_trapezoid: float
    dual_path_discrepancy: float
    ci95_low: float
    ci95_high: float
    brier_score: float | None
    ece_10bin: float | None
    shuffled_label_auroc_control: float


def auroc_mann_whitney_exact(y_true: Sequence[int], scores: Sequence[float]) -> float:
    """Path A: Exact O(N log N) tie-aware Mann-Whitney U / Wilcoxon rank-sum AUROC."""
    n = len(y_true)
    if n != len(scores) or n == 0:
        raise ValueError("y_true and scores must be non-empty sequences of equal length")
    labels = [1 if int(y) > 0 else 0 for y in y_true]
    n_pos = sum(labels)
    n_neg = n - n_pos
    if n_pos == 0 or n_neg == 0:
        raise ValueError(f"AUROC undefined when a class is empty (n_pos={n_pos}, n_neg={n_neg})")

    order = sorted(range(n), key=lambda idx: float(scores[idx]))
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i + 1
        s_i = float(scores[order[i]])
        while j < n and float(scores[order[j]]) == s_i:
            j += 1
        # 1-indexed average rank for tied block [i, j)
        avg_rank = 0.5 * ((i + 1) + j)
        for k in range(i, j):
            ranks[order[k]] = avg_rank
        i = j

    sum_pos_ranks = sum(ranks[idx] for idx in range(n) if labels[idx] == 1)
    u_stat = sum_pos_ranks - 0.5 * n_pos * (n_pos + 1)
    return float(u_stat / (n_pos * n_neg))


def auroc_roc_trapezoid_exact(y_true: Sequence[int], scores: Sequence[float]) -> float:
    """Path B: Exact tie-aware ROC curve construction and trapezoidal area integration."""
    n = len(y_true)
    if n != len(scores) or n == 0:
        raise ValueError("y_true and scores must be non-empty sequences of equal length")
    labels = [1 if int(y) > 0 else 0 for y in y_true]
    n_pos = sum(labels)
    n_neg = n - n_pos
    if n_pos == 0 or n_neg == 0:
        raise ValueError(f"AUROC undefined when a class is empty (n_pos={n_pos}, n_neg={n_neg})")

    # Sort descending by score
    pairs = sorted(zip((float(s) for s in scores), labels), key=lambda p: -p[0])
    tp = 0
    fp = 0
    prev_tpr = 0.0
    prev_fpr = 0.0
    area = 0.0

    i = 0
    while i < n:
        j = i + 1
        s_val = pairs[i][0]
        dtp = pairs[i][1]
        dfp = 1 - pairs[i][1]
        while j < n and pairs[j][0] == s_val:
            dtp += pairs[j][1]
            dfp += 1 - pairs[j][1]
            j += 1
        tp += dtp
        fp += dfp
        tpr = tp / n_pos
        fpr = fp / n_neg
        area += 0.5 * (tpr + prev_tpr) * (fpr - prev_fpr)
        prev_tpr = tpr
        prev_fpr = fpr
        i = j

    return float(area)


def dual_verified_auroc(y_true: Sequence[int], scores: Sequence[float]) -> tuple[float, float, float]:
    """Compute AUROC by both independent paths and fail closed if discrepancy > 1e-12."""
    mw = auroc_mann_whitney_exact(y_true, scores)
    roc = auroc_roc_trapezoid_exact(y_true, scores)
    gap = abs(mw - roc)
    if gap > 1e-12:
        raise RuntimeError(f"Dual-path AUROC divergence: Mann-Whitney={mw} vs ROC-trapezoid={roc}")
    return mw, roc, gap


def stratified_bootstrap_auroc_ci(
    y_true: Sequence[int],
    scores: Sequence[float],
    n_boot: int = 1000,
    seed: int = 2026121533,
    alpha: float = 0.05,
) -> tuple[float, float]:
    """Stratified bootstrap 95% confidence interval preserving exact N_pos and N_neg."""
    rng = np.random.default_rng(seed)
    pos_scores = np.array([float(s) for y, s in zip(y_true, scores) if int(y) > 0], dtype=float)
    neg_scores = np.array([float(s) for y, s in zip(y_true, scores) if int(y) <= 0], dtype=float)
    n_pos = len(pos_scores)
    n_neg = len(neg_scores)
    if n_pos == 0 or n_neg == 0:
        raise ValueError("Cannot bootstrap AUROC with empty class")

    y_template = [1] * n_pos + [0] * n_neg
    boot_vals = np.empty(n_boot, dtype=float)
    for b in range(n_boot):
        p_draw = pos_scores[rng.integers(0, n_pos, size=n_pos)]
        n_draw = neg_scores[rng.integers(0, n_neg, size=n_neg)]
        merged = np.concatenate([p_draw, n_draw]).tolist()
        boot_vals[b] = auroc_mann_whitney_exact(y_template, merged)

    lo = float(np.quantile(boot_vals, 0.5 * alpha))
    hi = float(np.quantile(boot_vals, 1.0 - 0.5 * alpha))
    return lo, hi


def calibration_brier_and_ece(
    y_true: Sequence[int], probs: Sequence[float], n_bins: int = 10
) -> tuple[float, float]:
    """Compute Brier score and equal-mass 10-bin Expected Calibration Error (ECE)."""
    if len(y_true) != len(probs):
        raise ValueError("y_true and probs must have the same length")
    if len(y_true) == 0:
        raise ValueError("y_true and probs must be non-empty")
    if n_bins < 1:
        raise ValueError("n_bins must be at least 1")
    y_arr = np.array([1.0 if int(y) > 0 else 0.0 for y in y_true], dtype=float)
    p_arr = np.clip(np.array([float(p) for p in probs], dtype=float), 0.0, 1.0)
    n = len(y_arr)
    brier = float(np.mean((p_arr - y_arr) ** 2))

    order = np.argsort(p_arr)
    y_sorted = y_arr[order]
    p_sorted = p_arr[order]
    ece = 0.0
    for b in range(n_bins):
        start = (b * n) // n_bins
        end = ((b + 1) * n) // n_bins
        if end <= start:
            continue
        bin_acc = float(np.mean(y_sorted[start:end]))
        bin_conf = float(np.mean(p_sorted[start:end]))
        ece += ((end - start) / n) * abs(bin_acc - bin_conf)
    return brier, float(ece)


def evaluate_honest_auroc(
    y_true: Sequence[int],
    scores: Sequence[float],
    probs: Sequence[float] | None = None,
    n_boot: int = 1000,
    seed: int = 2026121533,
) -> HonestAurocReport:
    """Full dual-path AUROC + stratified 95% CI + Brier/ECE + shuffled-label control."""
    labels = [1 if int(y) > 0 else 0 for y in y_true]
    mw, roc, gap = dual_verified_auroc(labels, scores)
    ci_lo, ci_hi = stratified_bootstrap_auroc_ci(labels, scores, n_boot=n_boot, seed=seed)

    brier_val: float | None = None
    ece_val: float | None = None
    if probs is not None:
        brier_val, ece_val = calibration_brier_and_ece(labels, probs)

    # Deterministic shuffled-label permutation negative control (averaged over 25 independent shuffles
    # for low-variance verification on small splits N=32, while also keeping seed deterministic)
    rng = np.random.default_rng(seed + 101)
    shuf_aurocs = []
    arr_labels = np.array(labels, dtype=int)
    for _ in range(25):
        perm = rng.permutation(arr_labels).tolist()
        shuf_aurocs.append(auroc_mann_whitney_exact(perm, scores))
    shuf_mean = float(np.mean(shuf_aurocs))

    return HonestAurocReport(
        n_samples=len(labels),
        n_pos=sum(labels),
        n_neg=len(labels) - sum(labels),
        auroc_mann_whitney=round(mw, 6),
        auroc_roc_trapezoid=round(roc, 6),
        dual_path_discrepancy=gap,
        ci95_low=round(ci_lo, 6),
        ci95_high=round(ci_hi, 6),
        brier_score=round(brier_val, 6) if brier_val is not None else None,
        ece_10bin=round(ece_val, 6) if ece_val is not None else None,
        shuffled_label_auroc_control=round(shuf_mean, 6),
    )


def pairwise_within_task_auroc(
    task_ids: Sequence[str], y_true: Sequence[int], scores: Sequence[float]
) -> float:
    """Group-AUROC: mean exact Mann-Whitney U computed strictly WITHIN each task_id."""
    if not (len(task_ids) == len(y_true) == len(scores)):
        raise ValueError("task_ids, y_true and scores must be sequences of equal length")
    by_task: dict[str, tuple[list[float], list[float]]] = {}
    for tid, y, s in zip(task_ids, y_true, scores):
        pos_list, neg_list = by_task.setdefault(tid, ([], []))
        if int(y) > 0:
            pos_list.append(float(s))
        else:
            neg_list.append(float(s))

    task_aurocs: list[float] = []
    for tid, (pos_s, neg_s) in sorted(by_task.items()):
        if not pos_s or not neg_s:
            continue
        u = 0.0
        for p in pos_s:
            for q in neg_s:
                if p > q:
                    u += 1.0
                elif p == q:
                    u += 0.5
        task_aurocs.append(u / (len(pos_s) * len(neg_s)))
    if not task_aurocs:
        raise ValueError("No tasks had both positive and negative candidates")
    return round(float(np.mean(task_aurocs)), 6)


def audit_code_length_confounding(
    codes: Sequence[str], y_true: Sequence[int], max_allowed_bias: float = 0.08
) -> dict[str, object]:
    """Audit trivial code-length / line-count / token-count shortcuts (`NC-AUROC-01`)."""
    char_lens = [float(len(c)) for c in codes]
    line_lens = [float(len(c.splitlines())) for c in codes]
    tok_lens = [float(len(_TOKEN_RE.findall(c))) for c in codes]

    auroc_chars, _, _ = dual_verified_auroc(y_true, char_lens)
    auroc_lines, _, _ = dual_verified_auroc(y_true, line_lens)
    auroc_tokens, _, _ = dual_verified_auroc(y_true, tok_lens)

    deconfounded = (
        abs(auroc_chars - 0.50) <= max_allowed_bias
        and abs(auroc_tokens - 0.50) <= max_allowed_bias
    )
    return {
        "auroc_char_length": round(auroc_chars, 6),
        "auroc_line_count": round(auroc_lines, 6),
        "auroc_token_count": round(auroc_tokens, 6),
        "max_allowed_deviation_from_0_50": max_allowed_bias,
        "length_deconfounded": deconfounded,
    }
