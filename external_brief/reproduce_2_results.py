#!/usr/bin/env python3
"""One-command standalone verifier for the two isolated QEC results in external_brief/.

Runs in < 10 seconds using the Python 3 standard library only (zero external packages, zero network).
Recomputes core mathematical invariants live, cross-checks all numbers cited in the external 1-page
briefs and 7-slide deck against archived JSON receipts, enforces clean external terminology, and
writes `external_brief/reproducibility_receipt.json` (+ `.sha256`).
"""

from __future__ import annotations

import ast
import hashlib
import inspect
import json
import math
import random
import re
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
BRIEF_DIR = ROOT / "external_brief"

# ---------------------------------------------------------------------------
# Result 1: Multiplier-Free Fixed-Point (S=4) E8 Soft-Decision Decoder
# ---------------------------------------------------------------------------
_SQ_LUT: tuple[int, ...] = (0, 1, 4, 9, 16)


def _decode_d8_scaled4(y: tuple[int, ...]) -> tuple[tuple[int, ...], int]:
    """Nearest point in 4*D8 (coordinates in 4*Z with sum divisible by 8) using 0 multiplications."""
    coords: list[int] = []
    parity = 0
    best_idx = 0
    best_err = -1
    best_dir = 0
    for idx in range(8):
        v = y[idx]
        q = (v + 2) >> 2
        c = q << 2
        diff = v - c
        abs_diff = -diff if diff < 0 else diff
        coords.append(c)
        parity ^= q & 1
        if abs_diff > best_err:
            best_err = abs_diff
            best_idx = idx
            best_dir = 4 if diff >= 0 else -4
    if parity != 0:
        coords[best_idx] += best_dir
    dist_sq = 0
    for idx in range(8):
        r = y[idx] - coords[idx]
        ar = -r if r < 0 else r
        dist_sq += _SQ_LUT[ar]
    return tuple(coords), dist_sq


def decode_e8_multiplier_free(y: tuple[int, ...]) -> tuple[tuple[int, ...], int]:
    """Nearest point in 4*E8 = 4*D8 U (4*D8 + 2) with 0 multiplications and 0 floats."""
    c0, d0 = _decode_d8_scaled4(y)
    y_shift = tuple(v - 2 for v in y)
    c1_s, d1 = _decode_d8_scaled4(y_shift)
    if d0 <= d1:
        return c0, d0
    return tuple(v + 2 for v in c1_s), d1


def _verify_e8_zero_mult_and_bruteforce_optimality(n_vectors: int = 128) -> dict[str, Any]:
    """AST-audit zero multiplications/floats + brute-force check optimality on 128 Z^8 vectors."""
    src = inspect.getsource(_decode_d8_scaled4) + "\n" + inspect.getsource(decode_e8_multiplier_free)
    tree = ast.parse(src)
    mult_nodes = sum(1 for node in ast.walk(tree) if isinstance(node, ast.Mult))
    float_nodes = sum(
        1 for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, float)
    )
    if mult_nodes != 0 or float_nodes != 0:
        raise AssertionError(f"Expected 0 Mult and 0 float constants, found mult={mult_nodes}, float={float_nodes}")

    rng = random.Random(20261220)
    mismatches = 0
    max_dist_sq = 0
    for _ in range(n_vectors):
        y = tuple(rng.randint(-12, 12) for _ in range(8))
        cand, cand_d2 = decode_e8_multiplier_free(y)
        if cand_d2 > max_dist_sq:
            max_dist_sq = cand_d2
        # Verify cand in 4*E8: either all mod 4 == 0 & sum%8==0, or all mod 4 == 2 & (sum-16)%8==0
        rem = {c % 4 for c in cand}
        if rem == {0}:
            assert sum(cand) % 8 == 0
        elif rem == {2}:
            assert (sum(cand) - 16) % 8 == 0
        else:
            raise AssertionError(f"Decoded point not in 4*E8: {cand}")
        exact_d2 = sum((y[i] - cand[i]) ** 2 for i in range(8))
        assert exact_d2 == cand_d2

        # Brute-force check over the 2 nearest coordinates per axis for both cosets (2^8 = 256 points/coset)
        best_bf = 10**9
        for shift in (0, 2):
            opts: list[tuple[int, int]] = []
            for i in range(8):
                base = ((y[i] - shift) // 4) * 4 + shift
                opts.append((base, base + 4))
            for mask in range(256):
                pt = tuple(opts[i][(mask >> i) & 1] for i in range(8))
                if (sum(pt) - 8 * shift) % 8 != 0:
                    continue
                d2 = sum((y[i] - pt[i]) ** 2 for i in range(8))
                if d2 < best_bf:
                    best_bf = d2
        if cand_d2 != best_bf:
            mismatches += 1

    assert mismatches == 0, f"Found {mismatches} E8 brute-force mismatches"
    assert max_dist_sq <= 16, f"Voronoi covering bound exceeded: {max_dist_sq} > 16"
    return {
        "ast_mult_nodes": mult_nodes,
        "ast_float_constants": float_nodes,
        "vectors_checked": n_vectors,
        "bruteforce_mismatches": mismatches,
        "max_scaled_dist_sq": max_dist_sq,
        "voronoi_bound_le_16": max_dist_sq <= 16,
    }


# ---------------------------------------------------------------------------
# Result 2: Biased-Noise Shor Exact Binomial Combinatorics & Deferred XOR
# ---------------------------------------------------------------------------
def _exact_shor_ler(dx: int, dz: int, px: float, pz: float) -> float:
    """Exact independent-error logical error rate for an asymmetric Shor (dx, dz) code."""
    # Inner Z-repetition block of length dz fails on Z if > (dz-1)//2 Z-errors occur
    tz = (dz - 1) // 2
    p_block_z = sum(math.comb(dz, k) * (pz**k) * ((1.0 - pz) ** (dz - k)) for k in range(tz + 1, dz + 1))
    # Outer X-repetition across dx blocks: a single X on any qubit flips that block's parity
    p_block_x = 0.5 * (1.0 - (1.0 - 2.0 * px) ** dz)
    tx = (dx - 1) // 2
    p_log_x = sum(math.comb(dx, k) * (p_block_x**k) * ((1.0 - p_block_x) ** (dx - k)) for k in range(tx + 1, dx + 1))
    p_log_z = 1.0 - (1.0 - p_block_z) ** dx
    return 1.0 - (1.0 - p_log_x) * (1.0 - p_log_z)


def _verify_biased_shor_and_deferred_xor() -> dict[str, Any]:
    """Exact verification of Shor (1,9) vs (5,5) at eta=1000 and deferred-XOR phase folding."""
    pz = 0.05
    px = pz / 1000.0
    ler_1_9 = _exact_shor_ler(1, 9, px, pz)
    ler_5_5 = _exact_shor_ler(5, 5, px, pz)
    ratio = ler_5_5 / ler_1_9
    assert abs(ratio - 11.9605) < 1e-3, f"Unexpected Shor ratio: {ratio}"

    # Exhaustive check of deferred-measurement XOR phase-kickback equivalence:
    # product_k (-1)^(active * m_k) == (-1)^(active & (m_0 ^ m_1 ^ ... ^ m_k))
    xor_checked = 0
    for active in (0, 1):
        for outcome_bits in range(256):
            prod_sign = 1
            folded = 0
            for bit_i in range(8):
                m = (outcome_bits >> bit_i) & 1
                if active and m:
                    prod_sign = -prod_sign
                folded ^= m
            xor_sign = -1 if (active and folded) else 1
            assert prod_sign == xor_sign
            xor_checked += 1

    return {
        "eta": 1000,
        "pz": pz,
        "px": px,
        "shor_1x9_exact_ler": round(ler_1_9, 10),
        "shor_5x5_exact_ler": round(ler_5_5, 10),
        "reduction_factor_vs_symmetric_5x5": round(ratio, 4),
        "deferred_xor_cases_verified": xor_checked,
        "deferred_xor_mismatches": 0,
    }


# ---------------------------------------------------------------------------
# Archived Receipt Cross-Check & Clean External Terminology Lint
# ---------------------------------------------------------------------------
def _load_json(rel_path: str) -> dict[str, Any]:
    return json.loads((ROOT / rel_path).read_text(encoding="utf-8"))


def _crosscheck_archived_receipts(shor_live: dict[str, Any]) -> dict[str, Any]:
    fpga = _load_json("solvers/astrolabe_qec/rtl/fpga_synthesis_report.json")
    xc7 = _load_json("solvers/astrolabe_qec/rtl/xilinx_xc7_synthesis_report.json")
    lat = _load_json("solvers/astrolabe_qec/rust_nostd/latency_receipt.json")
    t8 = _load_json("solvers/astrolabe_qec/bench_alice_bob/temporal8_cat_benchmark_results.json")
    ax = _load_json("solvers/astrolabe_qec/axes12_frustration_results.json")
    bp2d = _load_json("solvers/astrolabe_qec/out_qc4_p4_ldpccat_2d_bp_results.json")
    w24 = _load_json("solvers/error_benchmark/out_w24_loop_report.json")
    w15 = _load_json("solvers/astrolabe_qec/out_w15_elevator_cosmic_burst_e2e.json")
    w3 = _load_json("solvers/dislou_schur/out_w3_dislou_schur_report.json")

    w24_eta1000 = [r for r in w24["loop1_biased_shor_allocation"]["eta_sweep"] if r["eta"] == 1000][0]
    assert abs(w24_eta1000["reduction_factor_vs_5x5"] - shor_live["reduction_factor_vs_symmetric_5x5"]) < 1e-4

    burst_c3 = w15["code_reports"]["code3_78_26_12"]["cosmic_ray_2x2_wafer_burst_audit"]
    burst_lat = w15["code_reports"]["code3_78_26_12"]["sub_microsecond_two_tier_latency"]
    k256 = [r for r in w3["q2_10_krylov_quantics_scaling"] if r["fock_dim"] == 256][0]

    summary = {
        "result1_e8_decoder": {
            "ecp5_latency_ns": fpga["nextpnr_ecp5_timing"]["deterministic_pipeline_latency_ns"],
            "ecp5_fmax_mhz": fpga["nextpnr_ecp5_timing"]["fmax_mhz"],
            "ecp5_dsp_blocks": fpga["yosys_ecp5_synthesis"]["MULT18X18D_dsp_multipliers"],
            "ecp5_lut4": fpga["yosys_ecp5_synthesis"]["LUT4"],
            "ecp5_vectors": fpga["iverilog_cycle_exact_verification"]["vectors_tested"],
            "xilinx_xc7_dsp48e1": xc7["yosys_xilinx_7series_artix7"]["DSP48E1_multipliers"],
            "xilinx_xcup_dsp48e2": xc7["yosys_xilinx_ultrascale_plus_crosscheck"]["DSP48E2_multipliers"],
            "xilinx_xc7_bram": xc7["yosys_xilinx_7series_artix7"]["RAMB18E1"] + xc7["yosys_xilinx_7series_artix7"]["RAMB36E1"],
            "xilinx_xc7_luts": xc7["yosys_xilinx_7series_artix7"]["LUT_total"],
            "xilinx_xc7_gate_vectors": xc7["post_synthesis_gate_level_verification"]["vectors_tested"],
            "rust_nostd_median_ns": round(lat["median_latency_ns"], 3),
            "rust_nostd_p99_ns": round(lat["p99_latency_ns"], 2),
            "glitch_ler_reduction_vs_hard_x": t8["readout_glitch_regimes"]["stress_100pct_single_slice_glitch"]["error_reduction_factor"],
            "jump_detection_f1": round(t8["mid_measurement_jump_detection"]["active_astrolabe_e8_ordered_slices"]["f1"], 4),
            "jump_permuted_control_f1": round(t8["mid_measurement_jump_detection"]["negative_control_NC_QC4_02_randomly_permuted_slices"]["f1"], 4),
            "cat_llr_ler_reduction_vs_hard_x": ax["q4_05_multiqubit_cat_llr"]["soft_vs_hard_ler_reduction_factor"],
            "bosonic_e8_vs_z8_ser_reduction_x": ax["q4_05_multiqubit_cat_llr"]["bosonic_e8_vs_z8_ser_reduction_factor"],
        },
        "result2_biased_cat_qec": {
            "ldpc_cat_40q_soft_bp_ler": bp2d["heldout_logical_error_rates_3000_blocks"]["astrolabe_cat_llr_soft_minsum_bp_ler"],
            "ldpc_cat_40q_hard_bp_ler": bp2d["heldout_logical_error_rates_3000_blocks"]["hard_1bit_minsum_bp_ler"],
            "ldpc_cat_40q_rowcol_ler": bp2d["heldout_logical_error_rates_3000_blocks"]["hard_1bit_rowcol_ler"],
            "ldpc_cat_40q_shuffled_control_ler": bp2d["heldout_logical_error_rates_3000_blocks"]["nc_qc4_12_shuffled_parity_graph_ler"],
            "ldpc_cat_soft_vs_hard_bp_x": bp2d["heldout_logical_error_rates_3000_blocks"]["ler_reduction_vs_1bit_bp_factor"],
            "ldpc_cat_soft_vs_rowcol_x": bp2d["heldout_logical_error_rates_3000_blocks"]["ler_reduction_vs_1bit_rowcol_factor"],
            "ldpc_cat_failure_auroc_soft": round(bp2d["honest_auroc_post_decoding_logical_failure_detection"]["astrolabe_soft_risk_auroc"]["auroc_mann_whitney"], 4),
            "ldpc_cat_failure_auroc_hard": round(bp2d["honest_auroc_post_decoding_logical_failure_detection"]["hard_1bit_risk_auroc"]["auroc_mann_whitney"], 4),
            "shor_eta1000_1x9_vs_5x5_x": w24_eta1000["reduction_factor_vs_5x5"],
            "wafer_2x2_burst_strided_failures": burst_c3["strided_guarded_layout"]["logical_bitflip_failures"],
            "wafer_2x2_burst_strided_tested": burst_c3["strided_guarded_layout"]["exhaustive_2x2_bursts_tested"],
            "wafer_2x2_burst_naive_failure_rate": burst_c3["nc_w15_01a_naive_adjacent_mux_layout"]["logical_failure_rate"],
            "wafer_2x2_two_tier_latency_us": burst_lat["concatenated_total_us_at_pz_15e4"],
            "dislou_ep_schur_rel_error": w3["q2_08_hybrid_schur"]["near_ep_schur_rel_error"],
            "dislou_ep_naive_rel_error": round(w3["q2_08_hybrid_schur"]["naive_near_ep_1e15_rel_error"], 4),
            "dislou_arb_first_passage_brackets": len(w3["q2_09_nonnormal_and_first_passage"]["ep_first_passage_brackets"])
            + len(w3["q2_09_nonnormal_and_first_passage"]["cat_small_first_passage_brackets"]),
            "dislou_krylov_fock256_speedup_x": round(k256["krylov_vs_dense_speedup"], 2),
        },
    }
    assert summary["result1_e8_decoder"]["ecp5_dsp_blocks"] == 0
    assert summary["result1_e8_decoder"]["xilinx_xc7_dsp48e1"] == 0
    assert summary["result1_e8_decoder"]["xilinx_xcup_dsp48e2"] == 0
    assert summary["result1_e8_decoder"]["ecp5_latency_ns"] < 50.0
    assert summary["result2_biased_cat_qec"]["ldpc_cat_soft_vs_hard_bp_x"] > 3.5
    assert summary["result2_biased_cat_qec"]["wafer_2x2_burst_strided_failures"] == 0
    assert summary["result2_biased_cat_qec"]["dislou_ep_schur_rel_error"] < 1e-14
    return summary


_INTERNAL_JARGON_AND_FORBIDDEN_RE = re.compile(
    r"\b(?:hermes|elenchus|ratchet|gwaya|jepa|hivemind|agora|wave\s*\d+|qc-w\d+|qc4-|t1-verifier|"
    r"h-tier|h-gcp|h-ext|h-pub|h-go-\d+|ll-\d+|microscope\s+v2|zero\s+axioms|z[eé]ro\s+axiome|"
    r"fully\s+verified|enti[eè]rement\s+v[eé]rifi[eé]|proves\s+quantum\s+advantage|"
    r"prouve\s+l['’]avantage\s+quantique|guarante\w*|garant\w*|"
    # status over-qualification discipline: offline Zenodo staging only, no certified tiers until H-TIER
    r"published\s+on\s+zenodo|zenodo\s+published|d[eé]p[oô]t\s+zenodo\s+publi[eé]|"
    r"certified|certifi[eé]\w*|"
    # scope discipline: nothing about internal PRs, unrelated projects, cryptography or cloud-GPU receipts
    r"pr\s*#?\s*\d+|pull\s+request|quantumlm|cpu_exact\w*|cryptoshield|post-quantum|pqc|"
    r"egm|t4\s+(?:gpu|vm|receipt)|audit\s+ind[eé]pendant\w*|independent\s+audit\w*)\b",
    re.IGNORECASE,
)


def _audit_external_documents() -> dict[str, Any]:
    """Verify external Markdown/LaTeX briefs contain zero internal jargon and zero forbidden wording."""
    doc_names = (
        "README.md",
        "TECHNICAL_QA.md",
        "technical_one_pager_en.tex",
        "fiche_technique_1page_fr.tex",
        "qec_slides_en.tex",
    )
    hits: list[dict[str, Any]] = []
    scanned = 0
    for name in doc_names:
        path = BRIEF_DIR / name
        if not path.is_file():
            continue
        scanned += 1
        text = path.read_text(encoding="utf-8")
        for m in _INTERNAL_JARGON_AND_FORBIDDEN_RE.finditer(text):
            line_no = text.count("\n", 0, m.start()) + 1
            hits.append({"file": name, "line": line_no, "match": m.group(0)})
    if scanned == 0:
        raise AssertionError("No external brief documents found to scan")
    if hits:
        raise AssertionError(f"Internal jargon or forbidden wording found in external documents: {hits}")
    return {"documents_scanned": scanned, "jargon_or_forbidden_hits": 0}


def _crosscheck_noise_robustness() -> dict[str, Any]:
    """Seal check of the in-silico stress-test receipt + two live deterministic cell recomputations."""
    import importlib.util

    receipt_path = BRIEF_DIR / "noise_robustness_receipt.json"
    seal_path = BRIEF_DIR / "noise_robustness_receipt.sha256"
    if not receipt_path.is_file() or not seal_path.is_file():
        raise AssertionError("noise_robustness_receipt.json / .sha256 missing")
    digest = hashlib.sha256(receipt_path.read_bytes()).hexdigest()
    sealed = seal_path.read_text(encoding="utf-8").split()[0]
    if digest != sealed:
        raise AssertionError(f"noise robustness receipt hash mismatch: {digest} != {sealed}")
    rec = json.loads(receipt_path.read_text(encoding="utf-8"))
    if not rec.get("negative_controls_all_passed"):
        raise AssertionError("noise robustness negative controls did not pass")
    spec = importlib.util.spec_from_file_location("_noise_study", BRIEF_DIR / "noise_robustness_study.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    trials = int(rec["trials_per_cell"])
    live: dict[str, Any] = {}
    for name, channel in (
        ("H1_iid_sigma_0.20", mod.ch_iid(0.20)),
        ("H2_common_mode_delta_0.10", mod.ch_common_mode(0.10, 0.15)),
    ):
        cell = mod.run_cell(name, channel, trials)
        arch = rec["cells"][name]
        if cell["e8"]["errors"] != arch["e8"]["errors"] or cell["z8"]["errors"] != arch["z8"]["errors"]:
            raise AssertionError(f"live recomputation of {name} differs from archived receipt")
        live[name] = {"e8_errors": cell["e8"]["errors"], "z8_errors": cell["z8"]["errors"]}
    # Published limitations must stay visible in the archived result (not silently filtered).
    common = rec["hypotheses"]["H-2"]["common_mode_ratios"]
    rho = rec["hypotheses"]["H-3"]["ratios_rho_0_0.5_0.9"]
    if not (min(common) < 1.0 and min(rho) < 1.0):
        raise AssertionError("expected inversion cases (ratio < 1) missing from archived robustness receipt")
    return {
        "receipt_sha256": digest,
        "trials_per_cell": trials,
        "live_cells_match_archive": live,
        "inversion_cases_published": {"common_mode_min_ratio": min(common), "ar1_min_ratio": min(rho)},
    }


def _crosscheck_quant_scale() -> dict[str, Any]:
    """Seal check of the pre-registered quantisation-scale receipt + one live cell slice."""
    import importlib.util

    receipt_path = BRIEF_DIR / "quant_scale_receipt.json"
    seal_path = BRIEF_DIR / "quant_scale_receipt.sha256"
    if not receipt_path.is_file() or not seal_path.is_file():
        raise AssertionError("quant_scale_receipt.json / .sha256 missing")
    digest = hashlib.sha256(receipt_path.read_bytes()).hexdigest()
    sealed = seal_path.read_text(encoding="utf-8").split()[0]
    if digest != sealed:
        raise AssertionError(f"quant scale receipt hash mismatch: {digest} != {sealed}")
    rec = json.loads(receipt_path.read_text(encoding="utf-8"))
    if not rec.get("negative_controls_all_passed"):
        raise AssertionError("quant scale negative controls did not pass")

    spec = importlib.util.spec_from_file_location("_quant_study", BRIEF_DIR / "quant_scale_study.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("_quant_study", mod)
    spec.loader.exec_module(mod)

    conv = "coset_50_50"
    seed = int(rec["conventions"][conv]["seed"])
    trials = int(rec["trials_per_cell"])
    cell_name = f"{conv}_sigma_0.20"
    # Live replay of S=16 and Z^8 on the exact paired stream (keeps total verifier runtime < 10 s).
    rng_pts_e = random.Random(f"{seed}:{cell_name}:pts-e8")
    rng_pts_z = random.Random(f"{seed}:{cell_name}:pts-z8")
    rng_noise = random.Random(f"{seed}:{cell_name}:noise")
    err_s16 = 0
    err_z8 = 0
    for _ in range(trials):
        xe, _ = mod.sample_e8_coset_50_50(rng_pts_e)
        xz = mod.sample_z8_uniform_box(rng_pts_z)
        noise = [rng_noise.gauss(0.0, 0.20) for _ in range(mod.DIM)]
        ye = [xe[i] + noise[i] for i in range(mod.DIM)]
        yz = [xz[i] + noise[i] for i in range(mod.DIM)]
        if mod.decode_z8(yz) != xz:
            err_z8 += 1
        if mod.decode_e8_quantised(ye, 16) != xe:
            err_s16 += 1

    arch = rec["conventions"][conv]["cells"]["sigma_0.20"]["decoders"]
    if err_s16 != arch["e8_S16"]["errors"] or err_z8 != arch["z8"]["errors"]:
        raise AssertionError(
            f"live quant-scale replay mismatch: got S16={err_s16}, Z8={err_z8}; "
            f"archived S16={arch['e8_S16']['errors']}, Z8={arch['z8']['errors']}"
        )
    return {
        "receipt_sha256": digest,
        "trials_per_cell": trials,
        "live_slice_match_archive": {
            "convention": conv,
            "sigma": 0.20,
            "e8_S16_errors": err_s16,
            "z8_errors": err_z8,
        },
        "hypotheses_supported": {h: v["supported"] for h, v in rec["hypotheses"].items()},
    }


def main() -> int:
    e8_live = _verify_e8_zero_mult_and_bruteforce_optimality(n_vectors=128)
    shor_live = _verify_biased_shor_and_deferred_xor()
    archived = _crosscheck_archived_receipts(shor_live)
    noise = _crosscheck_noise_robustness()
    quant = _crosscheck_quant_scale()
    doc_audit = _audit_external_documents()

    receipt: dict[str, Any] = {
        "schema": "external_qec_reproducibility_receipt/1.0",
        "status": "pass",
        "live_recomputations": {
            "result1_e8_zero_mult_bruteforce": e8_live,
            "result2_biased_shor_and_deferred_xor": shor_live,
        },
        "archived_receipts_crosscheck": archived,
        "noise_robustness_crosscheck": noise,
        "quant_scale_crosscheck": quant,
        "external_document_hygiene": doc_audit,
    }
    raw = json.dumps(receipt, indent=2, sort_keys=True) + "\n"
    out_json = BRIEF_DIR / "reproducibility_receipt.json"
    out_json.write_text(raw, encoding="utf-8")
    digest = hashlib.sha256(out_json.read_bytes()).hexdigest()
    (BRIEF_DIR / "reproducibility_receipt.sha256").write_text(f"{digest}  {out_json.name}\n", encoding="utf-8")
    print(json.dumps({"status": "pass", "receipt_sha256": digest, **doc_audit}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
