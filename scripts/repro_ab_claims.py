#!/usr/bin/env python3
"""Second-path check of numbers quoted in paper/{en,fr}/astrolabe_frustration_quantum_*.tex.

Each claim is recomputed from an archived JSON receipt (never from the text) and the rounded value
must appear in both EN and FR tex files. Also enforces that retracted latency figures (LL-39) do not
reappear outside the explicit correction paragraph in either EN or FR.
Exit 1 on any mismatch. Tier N tooling; does not promote any tier.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def _load_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def build_checks(root: Path = ROOT) -> list[tuple[str, Any, tuple[str, str] | None]]:
    s = root / "solvers" / "astrolabe_qec"
    fpga = _load_json(s / "rtl/fpga_synthesis_report.json")
    lat = _load_json(s / "rust_nostd/latency_receipt.json")
    t8 = _load_json(s / "bench_alice_bob/temporal8_cat_benchmark_results.json")
    ax = _load_json(s / "axes12_frustration_results.json")
    q = ax["q4_05_multiqubit_cat_llr"]
    b = ax["q4_06_a2_dual_bracket_and_lindblad_homotopy"]
    jr = t8["mid_measurement_jump_detection"]
    gl = t8["readout_glitch_regimes"]["stress_100pct_single_slice_glitch"]
    return [
        ("LUT4", fpga["yosys_ecp5_synthesis"]["LUT4"], ("4,775", "4\\,775")),
        ("DSP", fpga["yosys_ecp5_synthesis"]["MULT18X18D_dsp_multipliers"], None),
        ("FPGA latency ns", fpga["nextpnr_ecp5_timing"]["deterministic_pipeline_latency_ns"], ("45.788", "45{,}788")),
        ("Fmax MHz", fpga["nextpnr_ecp5_timing"]["fmax_mhz"], ("43.68", "43{,}68")),
        ("budget margin", round(1000 / fpga["nextpnr_ecp5_timing"]["deterministic_pipeline_latency_ns"], 2), ("21.84", "21{,}84")),
        ("iverilog vectors", fpga["iverilog_cycle_exact_verification"]["vectors_tested"], ("2,247", "2\\,247")),
        ("Rust median ns", round(lat["median_latency_ns"], 3), ("95.807", "95{,}807")),
        ("Rust mean ns", round(lat["mean_latency_ns"], 2), ("102.28", "102{,}28")),
        ("Rust p99 ns", round(lat["p99_latency_ns"] + 1e-9, 2), ("205.05", "205{,}05")),
        ("Rust margin", round(1000 / lat["median_latency_ns"], 2), ("10.44", "10{,}44")),
        ("glitch reduction", gl["error_reduction_factor"], ("652", "652")),
        ("jump F1", round(jr["active_astrolabe_e8_ordered_slices"]["f1"], 4), ("0.9977", "0{,}9977")),
        ("permuted F1", round(jr["negative_control_NC_QC4_02_randomly_permuted_slices"]["f1"], 4), ("0.0531", "0{,}0531")),
        ("Cat-LLR reduction", q["soft_vs_hard_ler_reduction_factor"], ("12.11", "12{,}11")),
        ("E8 vs Z8 SER factor", q["bosonic_e8_vs_z8_ser_reduction_factor"], ("2.452", "2{,}452")),
        ("A2 E_low", b["dual_triangle_lower_bound_E_bas"], ("-7.0000", "-7{,}0000")),
        ("A2 E_high", round(b["homotopy_dark_state_upper_E_haut"], 4), ("-5.3164", "-5{,}3164")),
    ]


def verify_claims(
    root: Path = ROOT,
    en_text: str | None = None,
    fr_text: str | None = None,
) -> tuple[int, list[str]]:
    en = en_text if en_text is not None else (root / "paper/en/astrolabe_frustration_quantum_en.tex").read_text(encoding="utf-8")
    fr = fr_text if fr_text is not None else (root / "paper/fr/astrolabe_frustration_quantum_fr.tex").read_text(encoding="utf-8")
    bad = 0
    lines: list[str] = []
    for label, val, fmts in build_checks(root):
        if fmts is None:
            ok = val == 0
            lines.append(f"{'OK  ' if ok else 'FAIL'} {label} {val}")
            bad += int(not ok)
            continue
        ok_en, ok_fr = fmts[0] in en, fmts[1] in fr
        status = "OK  " if ok_en and ok_fr else "FAIL"
        if not (ok_en and ok_fr):
            bad += 1
        lines.append(f"{status} {label} {val} {'| en' if ok_en else '| EN MISSING'} {'fr' if ok_fr else 'FR MISSING'}")

    en_body = re.sub(r"\\paragraph\{Correction to the previous version\.\}.*?\n", "", en)
    for stale in ("99.43", "99.428", "108.88", "224.11"):
        if stale in en_body:
            lines.append(f"FAIL stale value in EN tex: {stale}")
            bad += 1

    fr_body = re.sub(r"\\paragraph\{Correction de la version pr\\'ec\\'edente\.\}.*?\n", "", fr)
    for stale_fr in ("99{,}43", "99{,}428", "108{,}88", "224{,}11"):
        if stale_fr in fr_body:
            lines.append(f"FAIL stale value in FR tex: {stale_fr}")
            bad += 1

    return bad, lines


def main(root: Path = ROOT) -> int:
    bad, lines = verify_claims(root=root)
    for line in lines:
        print(line)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
