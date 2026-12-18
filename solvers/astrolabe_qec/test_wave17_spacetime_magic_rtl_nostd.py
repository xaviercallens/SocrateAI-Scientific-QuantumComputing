"""Suite #27 — Automated Verification of Wave 17 Dual-Vendor `0-DSP` Space-Time (`d_t = 3`)
CA-Elevator + `[[15, 1, 3]]` Biased-Cat Magic-State Heralding, 4-Lane FIFO & Reactive `Z_8`
Clifford-S Controller RTL (`astrolabe_spacetime_magic_controller.v`) and `#![no_std]` Rust (`Q4-23`).
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
RTL_DIR = REPO_ROOT / "solvers" / "astrolabe_qec" / "rtl"
RUST_MANIFEST = REPO_ROOT / "solvers" / "astrolabe_qec" / "rust_nostd" / "Cargo.toml"

if str(RTL_DIR) not in sys.path:
    sys.path.insert(0, str(RTL_DIR))

from run_spacetime_magic_fpga_flow import (  # noqa: E402
    REPORT_PATH,
    RTL_V_PATH,
    evaluate_spacetime_magic_negative_controls,
    reactive_clifford_fixup_z8,
    rm15_herald_accept,
    spacetime_maj3,
)


def test_spacetime_magic_fpga_synthesis_receipt_and_0dsp_invariants() -> None:
    assert RTL_V_PATH.is_file(), f"Missing RTL file: {RTL_V_PATH}"
    assert REPORT_PATH.is_file(), f"Missing FPGA report: {REPORT_PATH}"

    rep = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    saved_sha = rep.pop("report_sha256")
    canon = json.dumps(rep, sort_keys=True, separators=(",", ":")).encode("utf-8")
    assert hashlib.sha256(canon).hexdigest() == saved_sha
    assert hashlib.sha256(RTL_V_PATH.read_bytes()).hexdigest() == rep["rtl_sha256"]

    assert rep["floating_point_units"] == 0
    assert rep["behavioral_streaming_verification"]["mismatches"] == 0
    assert rep["behavioral_streaming_verification"]["total_vectors"] >= 2400

    ecp5 = rep["lattice_ecp5_place_and_route"]
    assert ecp5["mult18x18d_dsp"] == 0
    assert ecp5["deterministic_2cycle_latency_ns"] < 50.0
    assert ecp5["sub_50ns_target_met"] is True

    xil = rep["xilinx_7series_and_ultrascale_plus"]
    assert xil["artix7_dsp48e1"] == 0
    assert xil["ultrascale_plus_dsp48e2"] == 0
    assert xil["artix7_ramb18e1"] == 0
    assert xil["artix7_ramb36e1"] == 0
    assert xil["post_synthesis_gate_level_mismatches"] == 0
    assert xil["post_synthesis_gate_level_vectors"] >= 1500

    nc = rep["negative_controls"]
    assert nc["NC_W17_01a_naive_single_round_readout_corruption"]["naive_1round_spurious_data_flips"] == 20
    assert nc["NC_W17_01a_naive_single_round_readout_corruption"]["spacetime_d3_spurious_data_flips"] == 0
    assert nc["NC_W17_01b_ungated_bubble_history_erasure"]["ungated_bubble_dropped_recoveries"] == 20
    assert nc["NC_W17_01c_xilinx_gate_lut_fault_injection"]["caught_by_testbench"] is True
    assert nc["NC_W17_01d_unheralded_magic_bypass"]["bypass_leaked_faulty_states"] == 120
    assert nc["NC_W17_01d_unheralded_magic_bypass"]["heralded_leaked_faulty_states"] == 0


def test_spacetime_magic_nostd_rust_and_python_reference_parity() -> None:
    nc = evaluate_spacetime_magic_negative_controls()
    assert nc["NC_W17_01d_unheralded_magic_bypass"]["heralded_leaked_faulty_states"] == 0

    for s in (0, 0x003, 0x222, 0x3FF):
        for m in (0x001, 0x155, 0x3FF):
            assert spacetime_maj3(s ^ m, s, s) == s
            assert spacetime_maj3(s, s ^ m, s) == s
            assert spacetime_maj3(s, s, s ^ m) == s

    assert rm15_herald_accept(0, 0) == 1
    for k in range(8):
        for mz in (0, 1):
            raw = ((8 - k) & 7) if mz else k
            fix = reactive_clifford_fixup_z8(k, mz)
            assert (fix & 1) == 0
            assert ((raw + fix) & 7) == k

    env = dict(os.environ)
    env["PATH"] = f"/opt/cargo/bin:{Path.home() / '.cargo' / 'bin'}:{env.get('PATH', '')}"
    proc = subprocess.run(
        [
            "cargo",
            "test",
            "--release",
            "--manifest-path",
            str(RUST_MANIFEST),
            "--test",
            "spacetime_magic_controller_parity",
        ],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
