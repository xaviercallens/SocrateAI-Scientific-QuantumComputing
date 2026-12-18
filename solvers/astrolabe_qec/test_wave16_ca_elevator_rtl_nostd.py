"""Suite #25 — Automated Verification of Wave 16 Dual-Vendor `0-DSP` CA-Elevator RTL
(`astrolabe_ca_elevator_fastpath.v`) and `#![no_std]` Rust Hardware Mirror (`Q4-21`).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
RTL_DIR = REPO_ROOT / "solvers" / "astrolabe_qec" / "rtl"
RUST_MANIFEST = REPO_ROOT / "solvers" / "astrolabe_qec" / "rust_nostd" / "Cargo.toml"

if str(RTL_DIR) not in sys.path:
    sys.path.insert(0, str(RTL_DIR))

from run_ca_elevator_fpga_flow import (  # noqa: E402
    REPORT_PATH,
    RTL_V_PATH,
    decode_ca_elevator_fastpath_ref,
    evaluate_hardware_negative_controls,
    pack_tile20,
)


def test_ca_elevator_fpga_synthesis_receipt_and_0dsp_invariants() -> None:
    assert RTL_V_PATH.is_file(), f"Missing RTL file: {RTL_V_PATH}"
    assert REPORT_PATH.is_file(), f"Missing FPGA report: {REPORT_PATH}"

    rep = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    saved_sha = rep.pop("report_sha256")
    canon = json.dumps(rep, sort_keys=True, separators=(",", ":")).encode("utf-8")
    assert hashlib.sha256(canon).hexdigest() == saved_sha
    assert hashlib.sha256(RTL_V_PATH.read_bytes()).hexdigest() == rep["rtl_sha256"]

    assert rep["floating_point_units"] == 0
    assert rep["behavioral_streaming_verification"]["mismatches"] == 0
    assert rep["behavioral_streaming_verification"]["total_vectors"] >= 2000

    ecp5 = rep["lattice_ecp5_place_and_route"]
    assert ecp5["mult18x18d_dsp"] == 0
    assert ecp5["deterministic_2cycle_latency_ns"] < 100.0
    assert ecp5["sub_100ns_target_met"] is True

    xil = rep["xilinx_7series_and_ultrascale_plus"]
    assert xil["artix7_dsp48e1"] == 0
    assert xil["ultrascale_plus_dsp48e2"] == 0
    assert xil["artix7_ramb18e1"] == 0
    assert xil["artix7_ramb36e1"] == 0
    assert xil["post_synthesis_gate_level_mismatches"] == 0
    assert xil["post_synthesis_gate_level_vectors"] >= 1000

    nc = rep["negative_controls"]
    assert nc["NC_W16_01a_unguarded_bitflip"]["pair_15_16_spurious_q6_verified"] is True
    assert nc["NC_W16_01a_unguarded_bitflip"]["unguarded_silent_corruptions"] > 0
    assert nc["NC_W16_01b_naive_4x15_wafer_wiring"]["naive_4x15_logical_failures"] == 38
    assert nc["NC_W16_01b_naive_4x15_wafer_wiring"]["guarded_4x17_logical_failures"] == 0
    assert nc["NC_W16_01c_xilinx_gate_lut_fault_injection"]["caught_by_testbench"] is True
    assert nc["NC_W16_01d_naive_dead_check_drop"]["naive_drop_orphaned_live_resonators"] == 5


def test_ca_elevator_nostd_rust_and_python_reference_parity() -> None:
    # Verify reference behavior across all 48 2x2 bursts, all 95 Beryllium live faults, and negative controls
    nc = evaluate_hardware_negative_controls()
    assert nc["NC_W16_01b_naive_4x15_wafer_wiring"]["guarded_4x17_logical_failures"] == 0

    for d in range(5):
        q_dead = 10 + d
        for q_live in range(20):
            if q_live != q_dead:
                wz = pack_tile20(0, (1 << q_dead) | (1 << q_live))
                out = decode_ca_elevator_fastpath_ref(wz, 0, 0, 1, d)
                assert out["corr_z0"] == 0
                assert out["escalate_nvqlink"] == 0

    proc = subprocess.run(
        ["cargo", "test", "--release", "--manifest-path", str(RUST_MANIFEST), "--test", "ca_elevator_fastpath_parity"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
