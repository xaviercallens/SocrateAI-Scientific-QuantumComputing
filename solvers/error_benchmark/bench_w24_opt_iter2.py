#!/usr/bin/env python3
"""QC-W24 Iteration 2: escapes the greedy local optimum found in Loop 4 (v1 kept untouched).

Compares v1 single-coordinate descent vs v2 (group-shift + coordinate polish) on the SAME
calibration and disjoint test seeds. Tier N (proposed, awaiting review).
"""

from __future__ import annotations

import hashlib
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bench_w24_loop as W  # noqa: E402


def run_iter2(
    cal_shots: int = 8000,
    test_shots: int = 20000,
    out_path: Path | None = None,
) -> int:
    cws_pm = W._bpsk(W.build_h8_codewords())
    sigma_clean = 0.55
    cases = []
    for r in (2.0, 3.0):
        sigmas = [sigma_clean] * 4 + [sigma_clean * r] * 4
        cal_rng = random.Random(20261226 + int(r))
        tst_rng = random.Random(20261227 + int(r))
        cal_data = [W._sample_block(sigmas, cws_pm, cal_rng) for _ in range(cal_shots)]
        tst_data = [W._sample_block(sigmas, cws_pm, tst_rng) for _ in range(test_shots)]

        # Stage A: v1 single-coordinate baseline (reproduced verbatim)
        v1_shifts = [0] * 8
        best_v1 = W._eval_ler(cal_data, W._shifts_to_weights(v1_shifts), cws_pm)
        for _ in range(3):
            chg = False
            for j in range(8):
                orig = v1_shifts[j]
                for cand in (0, 1, 2, 3, 4):
                    if cand == orig:
                        continue
                    v1_shifts[j] = cand
                    v = W._eval_ler(cal_data, W._shifts_to_weights(v1_shifts), cws_pm)
                    if v < best_v1 - 1e-9:
                        best_v1, orig, chg = v, cand, True
                v1_shifts[j] = orig
            if not chg:
                break

        # Stage B: v2 grouped-shift sweep + coordinate polish (uses only known SNR-partition)
        best_v2_cal, best_v2_shifts = best_v1, v1_shifts[:]
        for g_s in (0, 1, 2, 3, 4):
            cand_s = [0] * 4 + [g_s] * 4
            v = W._eval_ler(cal_data, W._shifts_to_weights(cand_s), cws_pm)
            if v < best_v2_cal - 1e-9:
                best_v2_cal, best_v2_shifts = v, cand_s[:]
        for j in range(8):
            orig = best_v2_shifts[j]
            for cand in (0, 1, 2, 3, 4):
                if cand == orig:
                    continue
                best_v2_shifts[j] = cand
                v = W._eval_ler(cal_data, W._shifts_to_weights(best_v2_shifts), cws_pm)
                if v < best_v2_cal - 1e-9:
                    best_v2_cal, orig = v, cand
            best_v2_shifts[j] = orig

        tst_v1 = W._eval_ler(tst_data, W._shifts_to_weights(v1_shifts), cws_pm)
        tst_v2 = W._eval_ler(tst_data, W._shifts_to_weights(best_v2_shifts), cws_pm)
        tst_map = W._eval_ler(tst_data, [1.0 / (s * s) for s in sigmas], cws_pm)
        tst_hard = W._eval_hard_ler(tst_data, cws_pm)
        cases.append({
            "noise_ratio_r": r,
            "v1_shifts": v1_shifts,
            "v1_test_ler": round(tst_v1, 5),
            "v2_shifts": best_v2_shifts,
            "v2_test_ler": round(tst_v2, 5),
            "float_map_test_ler": round(tst_map, 5),
            "hard_1bit_test_ler": round(tst_hard, 5),
            "v2_gap_to_map_abs": round(tst_v2 - tst_map, 5),
            "v2_gain_vs_v1_x": round(tst_v1 / tst_v2, 4) if tst_v2 > 0 else None,
            "v2_gain_vs_hard_x": round(tst_hard / tst_v2, 4) if tst_v2 > 0 else None,
            "v2_not_worse_than_v1": tst_v2 <= tst_v1,
        })
    out = {
        "experiment_id": "QC-W24-LOOP4-ITER2",
        "tier": "N (proposed, awaiting H-TIER review)",
        "cases": cases,
        "all_improved_or_matched": all(c["v2_not_worse_than_v1"] for c in cases),
    }
    p = out_path if out_path is not None else (HERE / "out_w24_opt_iter2.json")
    p.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    p.with_suffix(".sha256").write_text(hashlib.sha256(p.read_bytes()).hexdigest() + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))
    return 0 if out["all_improved_or_matched"] else 1


if __name__ == "__main__":
    sys.exit(run_iter2())
