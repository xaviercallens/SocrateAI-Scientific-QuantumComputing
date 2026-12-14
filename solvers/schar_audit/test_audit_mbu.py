"""Pytest suite for QC2-P1 / W4 (`solvers/schar_audit/`):
  1. Positive static AST & symbolic cost audit on `Alice-Bob-SW/schar-code` (live clone if present + embedded fallback).
  2. Mandatory fail-closed negative controls (planted `HGate` on dirty target, mutating `QQAdder(t=dirty)`,
     and planted address mutation before merged `Phaseup`).
  3. Small-width exact 2^n complex statevector equivalence cross-checks (`immediate_mbu` == `delayed_mbu`
     across every measurement outcome bitstring `m`, plus exact numerical verification of
     `underflow_xor_phasefix_equiv` on paired `ComputeResidue` + `ComputeResidueAdjoint`).
  4. FeMoco (`arXiv:2610.37840v2` Section V.1.2 & V.2.2) portability verification (`Q2-04`).
"""

from __future__ import annotations

import itertools
import os
from pathlib import Path
import numpy as np
import pytest

from audit_mbu import (
    AuditViolation,
    audit_bloq_ast_source,
    audit_schar_code_repository,
)
from femoco_portability import build_femoco_portability_report


def _find_optional_live_schar_dir() -> Path | None:
    env_dir = os.environ.get("SCHAR_CODE_DIR")
    if env_dir and Path(env_dir).is_dir():
        return Path(env_dir)
    scratch_candidates = list(
        Path("/home/antigravity/.gemini/jetski/brain").glob("**/scratch/upstream_readonly/schar-code")
    )
    return scratch_candidates[0] if scratch_candidates else None


def test_positive_schar_code_audit_embedded_and_live() -> None:
    # 1. Always verify deterministic embedded snapshot
    rep_emb = audit_schar_code_repository(None)
    assert rep_emb["all_invariants_passed"] is True
    assert len(rep_emb["subroutines_audited"]) == 4
    assert any(f["id"] == "FINDING-SCHAR-01" for f in rep_emb["upstream_findings"])

    # 2. If live read-only clone is available in scratch/env, verify live Qualtran + SymPy costs too
    live_dir = _find_optional_live_schar_dir()
    if live_dir is not None:
        rep_live = audit_schar_code_repository(live_dir)
        assert rep_live["all_invariants_passed"] is True
        live_costs = rep_live["costs_reconciliation"]["live_qualtran_costs_check"]
        assert live_costs["executed"] is True
        assert live_costs["last_phaseup_calls_rsa2048"] == 214
        # Delayed MBU strictly reduces total Phaseup calls vs immediate MBU on RSA-2048
        assert live_costs["delayed_total_phaseup_rsa2048"] < live_costs["immediate_total_phaseup_rsa2048"]
        assert live_costs["phaseup_reduction_ratio"] > 3.0


def test_negative_control_planted_hadamard_on_dirty_target_rejected() -> None:
    corrupted_source = '''
class CorruptedHadamardSubroutine:
    def build_composite_bloq(self, bb, addr, acc):
        addr, target_lookup = bb.add(Lookup(self.table, 3, 4), selection=addr)
        target_lookup, acc = bb.add(QQAdder(4), i=target_lookup, t=acc)
        target_lookup = bb.add(HGate(), q=target_lookup)
        bb.free(target_lookup, dirty=True)
        addr = bb.add(Phaseup(3), selection=addr)
        return {"addr": addr, "acc": acc}
'''
    with pytest.raises(AuditViolation) as exc_info:
        audit_bloq_ast_source(corrupted_source, "CorruptedHadamardSubroutine", expect_phaseup_in_self_or_caller="self")
    assert exc_info.value.code == "NON_DIAGONAL_OR_MUTATING_OP_ON_DIRTY_TARGET"


def test_negative_control_mutating_dirty_target_on_qqadder_t_port_rejected() -> None:
    corrupted_source = '''
class CorruptedMutatedDirtyTarget:
    def build_composite_bloq(self, bb, addr, acc):
        addr, target_lookup = bb.add(Lookup(self.table, 3, 4), selection=addr)
        acc, target_lookup = bb.add(QQAdder(4), i=acc, t=target_lookup)
        bb.free(target_lookup, dirty=True)
        addr = bb.add(Phaseup(3), selection=addr)
        return {"addr": addr, "acc": acc}
'''
    with pytest.raises(AuditViolation) as exc_info:
        audit_bloq_ast_source(corrupted_source, "CorruptedMutatedDirtyTarget", expect_phaseup_in_self_or_caller="self")
    assert exc_info.value.code == "NON_DIAGONAL_OR_MUTATING_OP_ON_DIRTY_TARGET"


def test_negative_control_address_mutated_before_merged_phaseup_rejected() -> None:
    corrupted_source = '''
class CorruptedMutatedAddress:
    def build_composite_bloq(self, bb, addr, acc):
        addr, target_lookup = bb.add(Lookup(self.table, 3, 3), selection=addr)
        target_lookup, acc = bb.add(QQAdder(3), i=target_lookup, t=acc)
        bb.free(target_lookup, dirty=True)
        acc, addr = bb.add(QQAdder(3), i=acc, t=addr)
        addr = bb.add(Phaseup(3), selection=addr)
        return {"addr": addr, "acc": acc}
'''
    with pytest.raises(AuditViolation) as exc_info:
        audit_bloq_ast_source(corrupted_source, "CorruptedMutatedAddress", expect_phaseup_in_self_or_caller="self")
    assert exc_info.value.code == "ADDRESS_MUTATED_BEFORE_MERGED_PHASEUP"


def _popcount_parity(x: int) -> int:
    return bin(x).count("1") & 1


def test_exact_statevector_multiround_delayed_vs_immediate_mbu() -> None:
    """Exact 2^(w+m+n) complex statevector simulation across ALL measurement bitstrings."""
    rng = np.random.default_rng(20261214)
    w_bits = 2  # 4 addresses
    y_bits = 3  # 8 accumulator states (mod 8)
    t_bits = 2  # 2-bit lookup values
    n_addr = 1 << w_bits
    n_work = 1 << y_bits
    n_targ = 1 << t_bits

    # Arbitrary normalized complex initial superposition over (a, y)
    psi_init = rng.normal(size=(n_addr, n_work)) + 1j * rng.normal(size=(n_addr, n_work))
    psi_init /= np.linalg.norm(psi_init)

    tables = [
        [3, 1, 2, 0],
        [1, 3, 2, 1],
        [2, 0, 3, 3],
    ]

    # Precompute 2^t_bits Hadamard basis bras <+_m| = 2^(-t_bits/2) sum_t (-1)^<m,t> <t|
    had_bras = np.zeros((n_targ, n_targ), dtype=np.complex128)
    for m in range(n_targ):
        for t in range(n_targ):
            had_bras[m, t] = ((-1.0) ** _popcount_parity(m & t)) / np.sqrt(n_targ)

    # Test every possible measurement trajectory (m_0, m_1, m_2) in {0..3}^3 (64 trajectories)
    for meas_seq in itertools.product(range(n_targ), repeat=len(tables)):
        psi_imm = psi_init.copy()
        psi_del = psi_init.copy()

        for tbl, m in zip(tables, meas_seq):
            # Step on immediate MBU: allocate |0> -> Lookup -> QQAdder(mod 8) -> <+_m| -> Phaseup
            joint_imm = np.zeros((n_addr, n_work, n_targ), dtype=np.complex128)
            joint_del = np.zeros((n_addr, n_work, n_targ), dtype=np.complex128)
            for a in range(n_addr):
                t_val = tbl[a]
                for y in range(n_work):
                    y_new = (y + t_val) % n_work
                    joint_imm[a, y_new, t_val] += psi_imm[a, y]
                    joint_del[a, y_new, t_val] += psi_del[a, y]

            # Project target onto <+_m| (unnormalized post-selection amplitude matches physically!)
            psi_imm = np.einsum("ayt,t->ay", joint_imm, had_bras[m])
            psi_del = np.einsum("ayt,t->ay", joint_del, had_bras[m])

            # Immediate Phaseup
            for a in range(n_addr):
                if _popcount_parity(m & tbl[a]):
                    psi_imm[a, :] *= -1.0

        # Single merged XOR Phaseup at the end of delayed_mbu
        for a in range(n_addr):
            merged_bit = 0
            for tbl, m in zip(tables, meas_seq):
                merged_bit ^= _popcount_parity(m & tbl[a])
            if merged_bit:
                psi_del[a, :] *= -1.0

        max_err = float(np.max(np.abs(psi_del - psi_imm)))
        assert max_err < 1e-14, f"Statevector mismatch {max_err} for trajectory {meas_seq}"


def test_exact_underflow_xor_phasefix_statevector_on_primes() -> None:
    """Exhaustively verifies `underflow_xor_phasefix_equiv` on primes p in {5, 7, 11}."""
    for p in (5, 7, 11):
        for T in range(p):
            v_fwd = (p - T) % p
            comp_t3 = p - T  # ResidueTables.complement(t3) in schar-code
            for h in range(p):
                # Forward ModMulStep(p_minus_t3): subtract v_fwd from h; underflow iff h < v_fwd
                u_fwd = 1 if h < v_fwd else 0
                h_mid = (h - v_fwd + (p if u_fwd else 0))
                assert h_mid == (h + T) % p

                # Reverse ModMulStep(t3): subtract T from h_mid; underflow iff h_mid < T
                u_bwd = 1 if h_mid < T else 0
                h_final = (h_mid - T + (p if u_bwd else 0))
                assert h_final == h

                for m_fwd in (0, 1):
                    for m_bwd in (0, 1):
                        raw_phase = (-1) ** ((m_fwd & u_fwd) ^ (m_bwd & u_bwd))
                        # Delayed-MBU correction:
                        # 1) Address-only term absorbed into Phaseup(w3a + w3b): m_fwd & (T > 0)
                        addr_phaseup_bit = m_fwd & (1 if T > 0 else 0)
                        # 2) Single UnderflowPhasefix triggered on m_fwd ^ m_bwd == 1 comparing h >= p - T
                        upf_bit = (m_fwd ^ m_bwd) & (1 if h >= comp_t3 else 0)
                        corrected = raw_phase * ((-1) ** addr_phaseup_bit) * ((-1) ** upf_bit)
                        assert corrected == 1, (
                            f"Residual phase != +1 for p={p}, T={T}, h={h}, "
                            f"m_fwd={m_fwd}, m_bwd={m_bwd}"
                        )


def test_femoco_portability_table() -> None:
    rep = build_femoco_portability_report()
    assert rep["milestone"] == "Q2-04"
    assert rep["total_subroutines_checked"] == 6
    assert rep["covered_by_delayed_mbu_count"] == 4
    assert rep["precondition_boundary_unmerged_count"] == 2
    assert rep["zero_uncompensated_violations"] is True
