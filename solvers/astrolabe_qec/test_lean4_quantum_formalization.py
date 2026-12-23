"""Suite #18 — Automated Verification of the 11-Module Lean 4 Quantum Computing Formalization (`CatCircuits`).

Verifies:
  1. Zero `sorry`, `admit`, `native_decide` across all 11 modules in `lean/CatCircuits/` (`sorry_grep.py`).
  2. Statement-lock integrity across all 9 locked modules (`5` prior + `4` Wave 11A/11B = `>= 430` declarations).
  3. Full kernel `#print axioms` audit (`axiom_audit.py CatCircuits`) when `lake` is installed (`>= 316` public
     theorems audited, `0` failing, every theorem strictly within `{propext, Classical.choice, Quot.sound}`).
  4. Tier-L Literature Review presence and lexical hygiene (`docs/LEAN4_QUANTUM_COMPUTING_LITERATURE_REVIEW.md`).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

import pytest


REPO_ROOT = Path(__file__).resolve().parents[2]
LEAN_ROOT = REPO_ROOT / "lean"
TOOLS_DIR = REPO_ROOT / "solvers" / "astrolabe_qec" / "tools"

LOCKED_MODULES = [
    LEAN_ROOT / "CatCircuits" / "QuantumFrustration_Piste3_E8_QEC.lean",
    LEAN_ROOT / "CatCircuits" / "AstrolabeQEC_Temporal8_E8.lean",
    LEAN_ROOT / "CatCircuits" / "A2TriangleBracket.lean",
    LEAN_ROOT / "CatCircuits" / "SteaneSoftCapacity.lean",
    LEAN_ROOT / "CatCircuits" / "FrustrationBridgePruning.lean",
    LEAN_ROOT / "CatCircuits" / "SymplecticPauliCatFrame.lean",
    LEAN_ROOT / "CatCircuits" / "ProductCodeLDPCCat.lean",
    LEAN_ROOT / "CatCircuits" / "QuantumHoareResourceCalculus.lean",
    LEAN_ROOT / "CatCircuits" / "TwoPhotonCatHalfAngleAndShor.lean",
    LEAN_ROOT / "CatCircuits" / "AstrolabeFpgaPipelineEquiv.lean",
    LEAN_ROOT / "CatCircuits" / "BiasedCatMagicDistillation.lean",
    LEAN_ROOT / "CatCircuits" / "KickmixAndUnfoldedDistillation.lean",
    LEAN_ROOT / "CatCircuits" / "CellularAutomatonWaferAndSlidingWindow.lean",
    LEAN_ROOT / "CatCircuits" / "ElevatorConcatAndCorrelatedBurstQEC.lean",
    LEAN_ROOT / "CatCircuits" / "CaElevatorFastPathAndDirtySelectSwap.lean",
    LEAN_ROOT / "CatCircuits" / "SpaceTimeFaultTolerantRtlAndMagicFactory.lean",
    LEAN_ROOT / "CatCircuits" / "FourDomainQuantumAlgorithms.lean",
]


def _env_with_elan() -> dict[str, str]:
    env = dict(os.environ)
    elan_bin = str(Path.home() / ".elan" / "bin")
    env["PATH"] = f"{elan_bin}:{env.get('PATH', '')}"
    env["LEAN_PROJECT_ROOT"] = str(LEAN_ROOT)
    env["CUDA_VISIBLE_DEVICES"] = ""
    return env


def test_sorry_grep_and_statement_lock_across_16_locked_modules() -> None:
    env = _env_with_elan()
    p_sorry = subprocess.run(
        [sys.executable, str(TOOLS_DIR / "sorry_grep.py"), str(LEAN_ROOT)],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert p_sorry.returncode == 0, p_sorry.stdout + p_sorry.stderr

    lock_json = json.loads((LEAN_ROOT / "docs" / "statement_lock.json").read_text(encoding="utf-8"))
    assert len(lock_json) >= 17
    total_locked = sum(len(v) for v in lock_json.values())
    assert total_locked >= 840

    p_lock = subprocess.run(
        [sys.executable, str(TOOLS_DIR / "statement_lock.py"), "--check", *[str(m) for m in LOCKED_MODULES]],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert p_lock.returncode == 0, p_lock.stdout + p_lock.stderr
    assert "statement lock: OK" in p_lock.stdout


def test_full_catcircuits_496_theorem_kernel_axiom_audit_and_litreview() -> None:
    lit_doc = (REPO_ROOT / "docs" / "LEAN4_QUANTUM_COMPUTING_LITERATURE_REVIEW.md").read_text(encoding="utf-8")
    for anchor in (
        "google-deepmind/formal-quantum-computation",
        "Timeroot/Lean-QuantumInfo",
        "VerifiedQC/Lean-QEC",
        "Hayata-Yamasaki-Group/lean-quantum",
        "LionSR/QICLean",
        "arXiv:2612.23385",
        "10.1103/vn2w-p188",
    ):
        assert anchor in lit_doc

    forbidden = re.compile(
        r"(z[ée]ro axiomes?|zero axioms?|enti[èe]rement v[ée]rifi[ée]s?|fully verified|"
        r"prouve l['’]avantage quantique|proves quantum advantage|\bgarantit\b|\bgaranti\b)",
        re.IGNORECASE,
    )
    assert forbidden.search(lit_doc) is None

    env = _env_with_elan()
    lake_bin = shutil.which("lake", path=env["PATH"])
    # Fail closed. This audit used to sit under `if lake_bin is not None:`, and neither CI workflow
    # installed Lean, so on the runner the whole kernel audit was skipped and the test still passed.
    # A missing toolchain means the audit did not run; it must never read as a clean audit.
    if lake_bin is None:
        pytest.fail(
            "lake not found on PATH (~/.elan/bin included): the kernel axiom audit of CatCircuits "
            "did NOT run. Install the toolchain (scripts/ci_install_lean.sh) instead of skipping it."
        )
    p_ax = subprocess.run(
        [sys.executable, str(TOOLS_DIR / "axiom_audit.py"), "CatCircuits"],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert p_ax.returncode == 0, p_ax.stdout + p_ax.stderr
    m = re.search(r"(\d+)\s+theorems audited,\s+(\d+)\s+failing", p_ax.stdout)
    assert m is not None, p_ax.stdout
    assert int(m.group(1)) >= 528
    assert int(m.group(2)) == 0
    elev_lines = [ln for ln in p_ax.stdout.splitlines() if "ElevatorBurstQEC." in ln]
    assert len(elev_lines) == 22
    assert all("Classical.choice" not in ln for ln in elev_lines)
    w16_lines = [ln for ln in p_ax.stdout.splitlines() if "CaElevatorRtlSelectSwap." in ln]
    assert len(w16_lines) == 34
    assert all("Classical.choice" not in ln for ln in w16_lines)
    w17_lines = [ln for ln in p_ax.stdout.splitlines() if "SpaceTimeMagicRtl." in ln]
    assert len(w17_lines) == 31
    assert all("Classical.choice" not in ln for ln in w17_lines)
    w18_lines = [ln for ln in p_ax.stdout.splitlines() if "FourDomainQuantumAlgorithms." in ln]
    assert len(w18_lines) == 32
    assert all("Classical.choice" not in ln for ln in w18_lines)



