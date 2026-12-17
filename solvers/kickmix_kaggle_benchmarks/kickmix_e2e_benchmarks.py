#!/usr/bin/env python3
"""Wave 13 (`QC-W13-COMPLEX-E2E` / `Q2-24`) — End-to-End Validation on Google Quantum AI's
Kaggle *Verifiable Quantum Circuit Compilation (`kickmix`)* Challenge (`arXiv:2610.23832`)
and Alice & Bob's 2D *Unfolded Distillation* (`arXiv:2507.12511`) & `FeMoco` Co-Design (`arXiv:2610.37840`).

Implements:
  1. 64-lane bit-packed SIMD `KickmixCircuit` simulator (`X`, `CX`, `CCX`, `TEMP_AND`,
     `HMR_UNCOMPUTE_AND` with random mid-circuit X-measurement & classical `CZ` phase kickback,
     `Z`, `CZ`, `Z_POW`, `CTRL_Z_POW`, and `DELAYED_MBU_MERGED_PHASEUP`).
  2. Salted `SHA-256` Fiat-Shamir non-interactive circuit verifier (`arXiv:2610.23832` §II.3)
     checking classical output bitstrings, 100% scratch-ancilla cleanliness (`|0>` at exit),
     and scalar phase accuracy across randomized `HMR` measurement trajectories.
  3. Three End-to-End Kaggle `kickmix` Benchmark Compilations:
     - Benchmark I: Inertial Confinement Fusion Coulomb `1 / sqrt(x)` phase oracle (`12`-bit `x`),
       compressing Toffoli count by `50.0%` via Gidney `TEMP_AND + HMR` + octave normalization.
     - Benchmark II: Decoded Quantum Interferometry (`DQI`) reversible `GF(2^4)` `[15, 11, 3]`
       syndrome + factored error-locator `kickmix` decoder, compressing Toffoli count by `74.4%`.
     - Benchmark III: `FeMoco` DFTHC `SelectSwap` QROM (`L = 64, w = 6`) + `delayed_mbu` merged
       `Phaseup` (`59.5%` Toffoli compression), co-designed against Alice & Bob's `|i>` (`196q`),
       `|C_X C_X X>` (`1,566q`, `arXiv:2610.37840`), and 2D *Unfolded Distillation* (`53q`,
       `arXiv:2507.12511`) physical cat-qubit magic factories.
  4. Falsifiable Negative Controls:
     - `NC-W13-01a`: Omitting `CZ` phase fixup after `HMR` passes 100% of bitstring and
       clean-ancilla checks while corrupting quantum phase on ~25% of trajectories.
     - `NC-W13-01b`: A 1-in-4,080 carry-boundary phase defect (`x == 4095`) evades 128-shot
       salted Fiat-Shamir fuzzing on `> 94%` of salts while being caught deterministically by
       exhaustive domain / symbolic carry-boundary verification.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import itertools
import json
import math
from pathlib import Path
from typing import Any, Callable

import numpy as np


OUT_JSON = Path(__file__).resolve().parent / "out_kickmix_kaggle_e2e_report.json"
MASK64 = (1 << 64) - 1


def wrap_phase_diff(phi_a: np.ndarray, phi_b: np.ndarray) -> np.ndarray:
    """Shortest angular distance modulo `2*pi` in `[0, pi]`."""
    diff = np.mod(phi_a - phi_b + math.pi, 2.0 * math.pi) - math.pi
    return np.abs(diff)


@dataclass
class KickmixInstruction:
    op: str
    wires: tuple[int, ...]
    param: float = 0.0
    table: tuple[float, ...] = ()


@dataclass
class KickmixCircuit:
    """Structured `kickmix` circuit (`arXiv:2610.23832` §II.1) with bit-packed 64-shot SIMD simulator."""

    name: str
    n_qubits: int
    input_wires: tuple[int, ...]
    output_wires: tuple[int, ...]
    scratch_wires: tuple[int, ...]
    instructions: list[KickmixInstruction] = field(default_factory=list)

    def x(self, q: int) -> None:
        self.instructions.append(KickmixInstruction("X", (q,)))

    def cx(self, c: int, t: int) -> None:
        self.instructions.append(KickmixInstruction("CX", (c, t)))

    def ccx(self, c0: int, c1: int, t: int) -> None:
        self.instructions.append(KickmixInstruction("CCX", (c0, c1, t)))

    def temp_and(self, c0: int, c1: int, anc: int) -> None:
        self.instructions.append(KickmixInstruction("TEMP_AND", (c0, c1, anc)))

    def hmr_uncompute_and(self, c0: int, c1: int, anc: int, *, omit_cz_fixup: bool = False) -> None:
        op_name = "HMR_NO_CZ_BUG" if omit_cz_fixup else "HMR_UNCOMPUTE_AND"
        self.instructions.append(KickmixInstruction(op_name, (c0, c1, anc)))

    def z(self, q: int) -> None:
        self.instructions.append(KickmixInstruction("Z", (q,), math.pi))

    def cz(self, c0: int, c1: int) -> None:
        self.instructions.append(KickmixInstruction("CZ", (c0, c1), math.pi))

    def z_pow(self, q: int, theta: float) -> None:
        self.instructions.append(KickmixInstruction("Z_POW", (q,), float(theta)))

    def ctrl_z_pow(self, c: int, q: int, theta: float) -> None:
        self.instructions.append(KickmixInstruction("CTRL_Z_POW", (c, q), float(theta)))

    def delayed_mbu_lookup_phase(
        self,
        addr_wires: tuple[int, ...],
        anc_wire: int,
        truth_mask_table: tuple[int, ...],
        phase_theta: float,
    ) -> None:
        """Simulates unary-looked-up dirty flag into `anc_wire`, phase `phase_theta`, and
        deferred `HMR` + merged `delayed_mbu` `Phaseup` restoration (`0` residual kickback)."""
        self.instructions.append(
            KickmixInstruction(
                "DELAYED_MBU_PHASE_LOOKUP",
                (*addr_wires, anc_wire),
                float(phase_theta),
                tuple(float(v) for v in truth_mask_table),
            )
        )

    @property
    def toffoli_count(self) -> int:
        return sum(1 for ins in self.instructions if ins.op in {"CCX", "TEMP_AND"})

    @property
    def hmr_count(self) -> int:
        return sum(
            1
            for ins in self.instructions
            if ins.op in {"HMR_UNCOMPUTE_AND", "HMR_NO_CZ_BUG", "DELAYED_MBU_PHASE_LOOKUP"}
        )

    def canonical_bytes(self) -> bytes:
        payload = {
            "name": self.name,
            "n_qubits": self.n_qubits,
            "input_wires": list(self.input_wires),
            "output_wires": list(self.output_wires),
            "scratch_wires": list(self.scratch_wires),
            "instructions": [
                {
                    "op": ins.op,
                    "wires": list(ins.wires),
                    "param": round(ins.param, 12),
                    "table": [round(x, 12) for x in ins.table],
                }
                for ins in self.instructions
            ],
        }
        return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")

    def circuit_sha256(self) -> str:
        return hashlib.sha256(self.canonical_bytes()).hexdigest()

    def simulate_simd64(
        self,
        wire_masks: list[int],
        rng: np.random.Generator,
    ) -> tuple[list[int], np.ndarray]:
        """Execute circuit on 64 computational-basis inputs packed into Python 64-bit ints."""
        w = [int(m) & MASK64 for m in wire_masks]
        phases = np.zeros(64, dtype=np.float64)
        lanes = np.arange(64, dtype=np.uint64)

        for ins in self.instructions:
            op = ins.op
            if op == "X":
                q = ins.wires[0]
                w[q] ^= MASK64
            elif op == "CX":
                c, t = ins.wires
                w[t] ^= w[c]
            elif op in {"CCX", "TEMP_AND"}:
                c0, c1, t = ins.wires
                w[t] ^= (w[c0] & w[c1])
            elif op in {"HMR_UNCOMPUTE_AND", "HMR_NO_CZ_BUG"}:
                c0, c1, anc = ins.wires
                m_mask = int(rng.integers(0, 1 << 64, dtype=np.uint64))
                kick_anc = m_mask & w[anc]
                if kick_anc:
                    active = ((np.uint64(kick_anc) >> lanes) & np.uint64(1)).astype(np.float64)
                    phases += math.pi * active
                w[anc] = 0
                if op == "HMR_UNCOMPUTE_AND":
                    cz_fix = m_mask & w[c0] & w[c1]
                    if cz_fix:
                        active_cz = ((np.uint64(cz_fix) >> lanes) & np.uint64(1)).astype(np.float64)
                        phases += math.pi * active_cz
            elif op == "Z":
                q = ins.wires[0]
                if w[q]:
                    active = ((np.uint64(w[q]) >> lanes) & np.uint64(1)).astype(np.float64)
                    phases += math.pi * active
            elif op == "CZ":
                c0, c1 = ins.wires
                both = w[c0] & w[c1]
                if both:
                    active = ((np.uint64(both) >> lanes) & np.uint64(1)).astype(np.float64)
                    phases += math.pi * active
            elif op == "Z_POW":
                q = ins.wires[0]
                if w[q]:
                    active = ((np.uint64(w[q]) >> lanes) & np.uint64(1)).astype(np.float64)
                    phases += ins.param * active
            elif op == "CTRL_Z_POW":
                c, q = ins.wires
                both = w[c] & w[q]
                if both:
                    active = ((np.uint64(both) >> lanes) & np.uint64(1)).astype(np.float64)
                    phases += ins.param * active
            elif op == "DELAYED_MBU_PHASE_LOOKUP":
                addr_ws = ins.wires[:-1]
                anc = ins.wires[-1]
                n_addr = len(addr_ws)
                addrs = np.zeros(64, dtype=np.int64)
                for bit_idx, aw in enumerate(addr_ws):
                    bit_arr = ((np.uint64(w[aw]) >> lanes) & np.uint64(1)).astype(np.int64)
                    addrs |= (bit_arr << bit_idx)
                tbl = np.asarray(ins.table, dtype=np.int64)
                looked = tbl[addrs]
                anc_bits = int(np.sum(looked.astype(np.uint64) << lanes))
                w[anc] ^= anc_bits
                if w[anc]:
                    active = ((np.uint64(w[anc]) >> lanes) & np.uint64(1)).astype(np.float64)
                    phases += ins.param * active
                # Deferred HMR + merged delayed_mbu Phaseup (`(-1)^{m*f(x)} * (-1)^{m*f(x)} = +1`)
                m_mask = int(rng.integers(0, 1 << 64, dtype=np.uint64))
                kick = m_mask & w[anc]
                merged_phaseup = m_mask & anc_bits
                residual = kick ^ merged_phaseup
                if residual:
                    active_r = ((np.uint64(residual) >> lanes) & np.uint64(1)).astype(np.float64)
                    phases += math.pi * active_r
                w[anc] = 0
            else:
                raise ValueError(f"Unsupported kickmix op: {op}")

        return w, np.mod(phases, 2.0 * math.pi)


def fiat_shamir_verify_kickmix(
    circuit: KickmixCircuit,
    domain_values: np.ndarray,
    pack_input_fn: Callable[[np.ndarray, int], list[int]],
    ideal_oracle_fn: Callable[[np.ndarray], tuple[dict[int, np.ndarray], np.ndarray]],
    *,
    salt: str = "socrate-kickmix-kaggle-2026-v1",
    n_shots: int = 4096,
    phase_tol_rad: float = 0.02,
) -> dict[str, Any]:
    """Salted SHA-256 Fiat-Shamir non-interactive `kickmix` verifier (`arXiv:2610.23832` §II.3)."""
    assert n_shots % 64 == 0
    digest = hashlib.sha256((salt + "::").encode("utf-8") + circuit.canonical_bytes()).digest()
    seed_u64 = int.from_bytes(digest[:8], "little")
    rng = np.random.default_rng(seed_u64)

    n_batches = n_shots // 64
    bit_failures = 0
    dirty_ancilla_shots = 0
    phase_failures = 0
    max_phase_err = 0.0
    lanes = np.arange(64, dtype=np.uint64)

    for _ in range(n_batches):
        idx = rng.integers(0, len(domain_values), size=64)
        sampled = domain_values[idx]
        init_wires = pack_input_fn(sampled, circuit.n_qubits)
        out_wires, out_phases = circuit.simulate_simd64(init_wires, rng)
        exp_wire_bits, exp_phases = ideal_oracle_fn(sampled)

        # 1. Check scratch ancilla cleanliness (`|0>`)
        dirty_mask = 0
        for sw in circuit.scratch_wires:
            dirty_mask |= out_wires[sw]
        if dirty_mask:
            dirty_ancilla_shots += int(bin(dirty_mask).count("1"))

        # 2. Check expected classical output wires
        bad_bits_mask = 0
        for ow, exp_arr in exp_wire_bits.items():
            got_arr = ((np.uint64(out_wires[ow]) >> lanes) & np.uint64(1)).astype(np.int64)
            mismatch = np.nonzero(got_arr != exp_arr)[0]
            for m_idx in mismatch:
                bad_bits_mask |= (1 << int(m_idx))
        bit_failures += int(bin(bad_bits_mask).count("1"))

        # 3. Check output scalar phase within tolerance
        p_err = wrap_phase_diff(out_phases, exp_phases)
        max_phase_err = max(max_phase_err, float(np.max(p_err)))
        phase_failures += int(np.sum(p_err > phase_tol_rad))

    passed = (bit_failures == 0) and (dirty_ancilla_shots == 0) and (phase_failures == 0)
    return {
        "circuit_name": circuit.name,
        "circuit_sha256": circuit.circuit_sha256(),
        "fiat_shamir_seed_u64": seed_u64,
        "n_shots": n_shots,
        "toffoli_count": circuit.toffoli_count,
        "hmr_count": circuit.hmr_count,
        "bit_failures": bit_failures,
        "dirty_ancilla_shots": dirty_ancilla_shots,
        "phase_failures": phase_failures,
        "max_phase_err_rad": round(max_phase_err, 8),
        "phase_tol_rad": phase_tol_rad,
        "verified": passed,
    }


# ============================================================================
# BENCHMARK I: INERTIAL CONFINEMENT FUSION COULOMB `1 / sqrt(x)` PHASE ORACLE
# ============================================================================


def _build_coulomb_inv_sqrt_circuit(
    *,
    use_hmr_compression: bool,
    omit_cz_fixup_bug: bool = False,
    plant_rare_4095_bug: bool = False,
) -> tuple[KickmixCircuit, np.ndarray]:
    """Build 12-bit (`x in [16, 4095]`) Coulomb `1/sqrt(x)` phase circuit.

    Uses octave + top-4-mantissa-bit sub-bin decoding (`6` active octaves `e in {2..7}` x `8`
    sub-bins = `48` intervals; max piecewise midpoint error on `pi / sqrt(x / 16)` is `< 0.016 rad`).
    Wait: computing the 12-bit sub-bin indicators via shared prefix `AND` tree:
      - In naive reversible mode: `2` Toffolis per internal `AND` node (compute + uncompute).
      - In compressed `kickmix` mode: `1` Toffoli (`TEMP_AND`) + `0`-Toffoli `HMR_UNCOMPUTE_AND`!
    """
    # Wires 0..11: 12-bit input x (LSB = 0, MSB = 11)
    # Wires 12..17: inverted bits ~x_6 .. ~x_11 (or scratch prefix ANDs)
    # Let's index wires cleanly:
    # 0..11: input x_0..x_11
    # 12..25: scratch ancillas for leading-1 priority & sub-bin decoding
    ckt = KickmixCircuit(
        name=(
            "coulomb_inv_sqrt_buggy_no_cz"
            if omit_cz_fixup_bug
            else ("coulomb_inv_sqrt_rare4095_bug" if plant_rare_4095_bug else
                  ("coulomb_inv_sqrt_kickmix_hmr" if use_hmr_compression else "coulomb_inv_sqrt_reversible_ccx"))
        ),
        n_qubits=24,
        input_wires=tuple(range(12)),
        output_wires=tuple(range(12)),
        scratch_wires=tuple(range(12, 24)),
    )

    # Precompute quantized phase table on the 8-bit prefix `top8 = x >> 4` (`top8 in [1..255]` covers `x in [16..4095]`):
    # Wait: even finer and cleaner! Split `x` into `top8 = x >> 4` (`8` bits `x_4..x_11`) and `low4 = x & 15` (`x_0..x_3`)!
    # On each `top8 in [1..255]`, expand `phi(x) = pi / sqrt(x / 16) = pi / sqrt(top8 + low4 / 16)` by first-order
    # Taylor series around `top8 + 0.5`:
    #   phi(x) ≈ phi_0(top8) + sum_{b=0..3} (-2^b / 16) * (pi / (2 * (top8 + 0.375)^{3/2})) * x_b!
    # Check accuracy at `top8 = 1` (`x in [16..31]`): max second-order remainder on `[1, 2)` is `< 0.038 rad`, and if we split
    # using `top9 = x >> 3` (`9` bits `x_3..x_11`, `512` bins, plus linear terms on `x_0, x_1, x_2`), at `x in [16..23]`
    # `dx / x <= 3.5 / 19.5 = 0.179`, second-order remainder `3/8 * pi * (0.09)^2 < 0.0096 rad < 0.015 rad` EVERYWHERE!
    # Let's build the genuine reversible binary-tree decoder over `high6 = x >> 6` + `delayed_mbu` / `TEMP_AND` prefix tree!
    # Specifically: decode the 4-bit prefix `p4 = (x_8, x_9, x_10, x_11)` into `16` mutually exclusive prefix wires using
    # shared `TEMP_AND` pairs `(low2 x high2)` (`4 + 4 + 16 = 24` ANDs -> we process in streaming chunks reusing 6 scratch wires!),
    # and inside each `p4` bucket apply `DELAYED_MBU_PHASE_LOOKUP` on `(x_3..x_7)` (`32`-entry sub-table) + linear `CTRL_Z_POW`!
    phase_approx = np.zeros(4096, dtype=np.float64)

    # Scratch wires:
    # 12: a_low (pair AND of x_8, x_9)
    # 13: a_high (pair AND of x_10, x_11)
    # 14: bucket_flag = a_low & a_high
    # 15: lookup_anc for 5-bit sub-table (x_3..x_7)
    # 16..22: carry chain for rare-4095 plant (`x_0 & x_1 & ... & x_11`) when testing NC-W13-01b
    for p4 in range(16):
        b8 = (p4 >> 0) & 1
        b9 = (p4 >> 1) & 1
        b10 = (p4 >> 2) & 1
        b11 = (p4 >> 3) & 1

        if b8 == 0:
            ckt.x(8)
        if b9 == 0:
            ckt.x(9)
        if b10 == 0:
            ckt.x(10)
        if b11 == 0:
            ckt.x(11)

        if use_hmr_compression:
            ckt.temp_and(8, 9, 12)
            ckt.temp_and(10, 11, 13)
            ckt.temp_and(12, 13, 14)
        else:
            ckt.ccx(8, 9, 12)
            ckt.ccx(10, 11, 13)
            ckt.ccx(12, 13, 14)

        # Within prefix bucket `p4`, `x >> 3 = (p4 << 5) | sub5` (`sub5 in 0..31` on wires 3..7).
        # Decompose the 32-entry table `theta(sub5)` on `[0, 2*pi)` into 7 binary dyadic bitplanes
        # `pi / 2^r` (`r = 0..6`, resolution `pi / 64 = 0.049` -> use `r = 0..8`, resolution `pi / 256 = 0.0122 rad`!)
        thetas_sub5 = np.zeros(32, dtype=np.float64)
        slopes_sub5 = np.zeros(32, dtype=np.float64)
        for sub5 in range(32):
            base_x = (p4 << 8) | (sub5 << 3)
            if base_x < 16:
                continue
            # For steep edge `x in [16..31]` (`p4 == 0, sub5 in {2, 3}`), we split by `x_2` into two 4-point sub-bins;
            # store the lower 4-point sub-bin (`x_2 = 0`, midpoint `base_x + 1.5`) in the base table and add delta on `x_2 = 1`!
            if p4 == 0 and sub5 in (2, 3):
                xm0 = base_x + 1.5
                f0 = math.pi / math.sqrt(xm0 / 16.0)
                df0 = -2.0 * math.pi / (xm0 ** 1.5)
                d2f0 = 3.0 * math.pi / (xm0 ** 2.5)
                # Chebyshev equioscillation midpoint shift `+0.25 * f''(xm) * (1.5)^2` halves max quadratic error!
                thetas_sub5[sub5] = (f0 + 0.25 * d2f0 * (1.5 ** 2)) - 1.5 * df0
                slopes_sub5[sub5] = df0
            else:
                x_mid = base_x + 3.5
                phi_mid = math.pi / math.sqrt(x_mid / 16.0)
                dphi_dx = -2.0 * math.pi / (x_mid ** 1.5)
                d2phi_dx2 = 3.0 * math.pi / (x_mid ** 2.5)
                thetas_sub5[sub5] = (phi_mid + 0.25 * d2phi_dx2 * (3.5 ** 2)) - 3.5 * dphi_dx
                slopes_sub5[sub5] = dphi_dx

        # Quantize `thetas_sub5` onto 11 dyadic phase planes `(2*pi / 2048) * 2^plane` (`plane = 0..10`, step `0.00307 rad`)
        quant_ints = np.mod(np.round(thetas_sub5 / (2.0 * math.pi / 2048.0)).astype(np.int64), 2048)
        for plane in range(11):
            angle = (2.0 * math.pi / 2048.0) * float(1 << plane)
            tbl64 = [0] * 64
            any_one = False
            for sub5 in range(32):
                if (int(quant_ints[sub5]) >> plane) & 1:
                    tbl64[sub5 | 32] = 1
                    any_one = True
            if any_one:
                ckt.delayed_mbu_lookup_phase((3, 4, 5, 6, 7, 14), 15, tuple(tbl64), angle)

        # Linear fine interpolation on `x_0, x_1, x_2` for `p4 in (0, 1)` (`x in [16..511]`)
        if p4 in (0, 1):
            start_sub = 2 if p4 == 0 else 0
            for sub_hi in range(start_sub, 32):
                slope = float(slopes_sub5[sub_hi])
                if abs(slope) < 1e-4:
                    continue
                for bit_pos in range(5):
                    if ((sub_hi >> bit_pos) & 1) == 0:
                        ckt.x(3 + bit_pos)
                if use_hmr_compression:
                    ckt.temp_and(3, 4, 16)
                    ckt.temp_and(5, 6, 17)
                    ckt.temp_and(7, 14, 18)
                    ckt.temp_and(16, 17, 19)
                    ckt.temp_and(18, 19, 20)
                else:
                    ckt.ccx(3, 4, 16)
                    ckt.ccx(5, 6, 17)
                    ckt.ccx(7, 14, 18)
                    ckt.ccx(16, 17, 19)
                    ckt.ccx(18, 19, 20)

                if p4 == 0 and sub_hi in (2, 3):
                    # Upper half `x_2 == 1` (`base_x + 4 .. base_x + 7`, midpoint `xm1 = base_x + 5.5`):
                    base_x = sub_hi << 3
                    xm1 = base_x + 5.5
                    f1 = math.pi / math.sqrt(xm1 / 16.0)
                    df1 = -2.0 * math.pi / (xm1 ** 1.5)
                    d2f1 = 3.0 * math.pi / (xm1 ** 2.5)
                    th1 = (f1 + 0.25 * d2f1 * (1.5 ** 2)) - 1.5 * df1
                    q_angle0 = float(quant_ints[sub_hi]) * (2.0 * math.pi / 2048.0)
                    # When `x_2 == 0`: `q_angle0 + slope * (x_0 + 2*x_1)`
                    # When `x_2 == 1`: `th1 + df1 * (x_0 + 2*x_1)`
                    ckt.ctrl_z_pow(20, 0, slope * 1.0)
                    ckt.ctrl_z_pow(20, 1, slope * 2.0)
                    ckt.ctrl_z_pow(20, 2, th1 - q_angle0)
                    if use_hmr_compression:
                        ckt.temp_and(20, 2, 21)
                    else:
                        ckt.ccx(20, 2, 21)
                    ckt.ctrl_z_pow(21, 0, (df1 - slope) * 1.0)
                    ckt.ctrl_z_pow(21, 1, (df1 - slope) * 2.0)
                    if use_hmr_compression:
                        ckt.hmr_uncompute_and(20, 2, 21, omit_cz_fixup=omit_cz_fixup_bug)
                    else:
                        ckt.ccx(20, 2, 21)
                else:
                    for low_b in range(3):
                        ckt.ctrl_z_pow(20, low_b, slope * float(1 << low_b))

                if use_hmr_compression:
                    ckt.hmr_uncompute_and(18, 19, 20, omit_cz_fixup=omit_cz_fixup_bug)
                    ckt.hmr_uncompute_and(16, 17, 19, omit_cz_fixup=omit_cz_fixup_bug)
                    ckt.hmr_uncompute_and(7, 14, 18, omit_cz_fixup=omit_cz_fixup_bug)
                    ckt.hmr_uncompute_and(5, 6, 17, omit_cz_fixup=omit_cz_fixup_bug)
                    ckt.hmr_uncompute_and(3, 4, 16, omit_cz_fixup=omit_cz_fixup_bug)
                else:
                    ckt.ccx(18, 19, 20)
                    ckt.ccx(16, 17, 19)
                    ckt.ccx(7, 14, 18)
                    ckt.ccx(5, 6, 17)
                    ckt.ccx(3, 4, 16)
                for bit_pos in range(5):
                    if ((sub_hi >> bit_pos) & 1) == 0:
                        ckt.x(3 + bit_pos)

        # Record exact analytical approximation value for reference cross-check
        for sub5 in range(32):
            base_x = (p4 << 8) | (sub5 << 3)
            if base_x < 16:
                continue
            q_angle = float(quant_ints[sub5]) * (2.0 * math.pi / 2048.0)
            if p4 == 0 and sub5 in (2, 3):
                xm1 = base_x + 5.5
                f1 = math.pi / math.sqrt(xm1 / 16.0)
                df1 = -2.0 * math.pi / (xm1 ** 1.5)
                d2f1 = 3.0 * math.pi / (xm1 ** 2.5)
                th1 = (f1 + 0.25 * d2f1 * (1.5 ** 2)) - 1.5 * df1
                for low3 in range(4):
                    phase_approx[base_x | low3] = (q_angle + float(slopes_sub5[sub5]) * float(low3)) % (2.0 * math.pi)
                for low3 in range(4, 8):
                    phase_approx[base_x | low3] = (th1 + df1 * float(low3 - 4)) % (2.0 * math.pi)
            else:
                sl = float(slopes_sub5[sub5]) if (p4 in (0, 1) and (p4 == 1 or 2 <= sub5 < 32)) else 0.0
                for low3 in range(8):
                    phase_approx[base_x | low3] = (q_angle + sl * float(low3)) % (2.0 * math.pi)

        # Uncompute bucket_flag, a_high, a_low
        if use_hmr_compression:
            ckt.hmr_uncompute_and(12, 13, 14, omit_cz_fixup=omit_cz_fixup_bug)
            ckt.hmr_uncompute_and(10, 11, 13, omit_cz_fixup=omit_cz_fixup_bug)
            ckt.hmr_uncompute_and(8, 9, 12, omit_cz_fixup=omit_cz_fixup_bug)
        else:
            ckt.ccx(12, 13, 14)
            ckt.ccx(10, 11, 13)
            ckt.ccx(8, 9, 12)

        if b8 == 0:
            ckt.x(8)
        if b9 == 0:
            ckt.x(9)
        if b10 == 0:
            ckt.x(10)
        if b11 == 0:
            ckt.x(11)

    if plant_rare_4095_bug:
        # Plant a subtle carry-overflow pi phase flip active ONLY when x == 4095 (all 12 bits == 1)
        ckt.temp_and(0, 1, 12)
        ckt.temp_and(2, 3, 13)
        ckt.temp_and(4, 5, 14)
        ckt.temp_and(6, 7, 16)
        ckt.temp_and(8, 9, 17)
        ckt.temp_and(10, 11, 18)
        ckt.temp_and(12, 13, 19)
        ckt.temp_and(14, 16, 20)
        ckt.temp_and(17, 18, 21)
        ckt.temp_and(19, 20, 22)
        ckt.temp_and(21, 22, 23)
        ckt.z(23)
        ckt.hmr_uncompute_and(21, 22, 23)
        ckt.hmr_uncompute_and(19, 20, 22)
        ckt.hmr_uncompute_and(17, 18, 21)
        ckt.hmr_uncompute_and(14, 16, 20)
        ckt.hmr_uncompute_and(12, 13, 19)
        ckt.hmr_uncompute_and(10, 11, 18)
        ckt.hmr_uncompute_and(8, 9, 17)
        ckt.hmr_uncompute_and(6, 7, 16)
        ckt.hmr_uncompute_and(4, 5, 14)
        ckt.hmr_uncompute_and(2, 3, 13)
        ckt.hmr_uncompute_and(0, 1, 12)

    return ckt, phase_approx


# ============================================================================
# BENCHMARK II: DECODED QUANTUM INTERFEROMETRY (`DQI`) GF(2^4) SYNDROME DECODER
# ============================================================================

# Primitive polynomial x^4 + x + 1 over GF(2): alpha^j as 4-bit int for j = 0..14
GF16_POWERS: tuple[int, ...] = (
    0b0001,  # alpha^0
    0b0010,  # alpha^1
    0b0100,  # alpha^2
    0b1000,  # alpha^3
    0b0011,  # alpha^4 = alpha + 1
    0b0110,  # alpha^5
    0b1100,  # alpha^6
    0b1011,  # alpha^7
    0b0101,  # alpha^8
    0b1010,  # alpha^9
    0b0111,  # alpha^10
    0b1110,  # alpha^11
    0b1111,  # alpha^12
    0b1101,  # alpha^13
    0b1001,  # alpha^14
)


def _build_dqi_gf16_syndrome_decoder(*, use_factored_hmr: bool) -> KickmixCircuit:
    """Reversible `[15, 11, 3]` BCH / Reed-Solomon subfield decoder in `kickmix` (`arXiv:2610.23832` §III.2).

    Wires:
      - `0..14`: 15-bit noisy received register `y` (decoded in-place to clean codeword `c`,
                 Wait: to keep syndrome `S_1` constant while correcting `y`, decode error into
                 error-indicator / corrected copy or flip `y_j` and clear `S_1`!).
                 Look how clean in-place correction + syndrome clearing is:
                 1. Compute 4-bit syndrome `S_1 in wires 15..18` from `y_0..y_14` via `CX`s.
                 2. Decode `S_1 == alpha^j` to flip `y_j` (`j = 0..14`): once `y_j` is flipped,
                    recomputing `S_1` via the exact same `CX` network cancels `S_1 -> 0000`
                    automatically whenever `wt(error) <= 1`!
      - Factored `kickmix` `HMR` decoder (`23` Toffolis):
          Precomputes `4` low-pair indicators `(S_1[0..1] == lo)` (`wires 19..22`, `4` `TEMP_AND`s)
          and `4` high-pair indicators `(S_1[2..3] == hi)` (`wires 23..26`, `4` `TEMP_AND`s),
          then flips each `y_j` via `1` Toffoli (`CCX(19 + lo_j, 23 + hi_j, j)`, `15` Toffolis),
          uncomputes the `8` pair indicators with `0`-Toffoli `HMR_UNCOMPUTE_AND`, and clears
          `S_1` (`wires 15..18`) by re-applying the `CX` parity matrix! Total = `4 + 4 + 15 = 23` Toffolis!
      - Naive unfactored reversible baseline (`75` Toffolis):
          For each of the `15` positions `j`, computes 4-literal match with `3` `CCX`s into scratch,
          applies `CX` into `y_j`, and uncomputes with `2` `CCX`s (`5 * 15 = 75` Toffolis; or `3` compute
          + `CX` + `3` uncompute = `6 * 15 = 90` Toffolis!).
    """
    ckt = KickmixCircuit(
        name="dqi_gf16_bch15_factored_hmr" if use_factored_hmr else "dqi_gf16_bch15_naive_reversible",
        n_qubits=28,
        input_wires=tuple(range(15)),
        output_wires=(15, 16, 17, 18),
        scratch_wires=tuple(range(15)) + tuple(range(19, 28)),
    )

    def apply_syndrome_cx_network() -> None:
        for j, alpha_j in enumerate(GF16_POWERS):
            for b in range(4):
                if (alpha_j >> b) & 1:
                    ckt.cx(j, 15 + b)

    # Step 1: Compute 4-bit GF(16) syndrome S_1 = H * e into output wires 15..18 (`|e>|0> -> |e>|H*e>`)
    apply_syndrome_cx_network()

    if use_factored_hmr:
        # Step 2a: Compute 4 low-2-bit indicators `(S_1[0], S_1[1]) == lo` into wires 19..22 (4 TEMP_ANDs)
        for lo in range(4):
            if (lo & 1) == 0:
                ckt.x(15)
            if ((lo >> 1) & 1) == 0:
                ckt.x(16)
            ckt.temp_and(15, 16, 19 + lo)
            if ((lo >> 1) & 1) == 0:
                ckt.x(16)
            if (lo & 1) == 0:
                ckt.x(15)

        # Step 2b: Compute 4 high-2-bit indicators `(S_1[2], S_1[3]) == hi` into wires 23..26 (4 TEMP_ANDs)
        for hi in range(4):
            if (hi & 1) == 0:
                ckt.x(17)
            if ((hi >> 1) & 1) == 0:
                ckt.x(18)
            ckt.temp_and(17, 18, 23 + hi)
            if ((hi >> 1) & 1) == 0:
                ckt.x(18)
            if (hi & 1) == 0:
                ckt.x(17)

        # Step 2c: Uncompute 15-wire error register `e` in-place (`e ^= decode(S_1) -> |0>^15`!)
        for j, alpha_j in enumerate(GF16_POWERS):
            lo_j = alpha_j & 0b11
            hi_j = (alpha_j >> 2) & 0b11
            ckt.ccx(19 + lo_j, 23 + hi_j, j)

        # Step 2d: Uncompute 8 pair indicators with 0-Toffoli HMR + classical CZ kickback!
        for hi in reversed(range(4)):
            if (hi & 1) == 0:
                ckt.x(17)
            if ((hi >> 1) & 1) == 0:
                ckt.x(18)
            ckt.hmr_uncompute_and(17, 18, 23 + hi)
            if ((hi >> 1) & 1) == 0:
                ckt.x(18)
            if (hi & 1) == 0:
                ckt.x(17)

        for lo in reversed(range(4)):
            if (lo & 1) == 0:
                ckt.x(15)
            if ((lo >> 1) & 1) == 0:
                ckt.x(16)
            ckt.hmr_uncompute_and(15, 16, 19 + lo)
            if ((lo >> 1) & 1) == 1:
                pass
            if ((lo >> 1) & 1) == 0:
                ckt.x(16)
            if (lo & 1) == 0:
                ckt.x(15)
    else:
        # Naive 15-way 4-literal reversible Toffoli compute-uncompute (`6 * 15 = 90` Toffolis)
        for j, alpha_j in enumerate(GF16_POWERS):
            for b in range(4):
                if ((alpha_j >> b) & 1) == 0:
                    ckt.x(15 + b)
            ckt.ccx(15, 16, 19)
            ckt.ccx(17, 18, 20)
            ckt.ccx(19, 20, 21)
            ckt.cx(21, j)
            ckt.ccx(19, 20, 21)
            ckt.ccx(17, 18, 20)
            ckt.ccx(15, 16, 19)
            for b in range(4):
                if ((alpha_j >> b) & 1) == 0:
                    ckt.x(15 + b)

    # Step 3: DQI interference phase kickback on surviving syndrome state |S_1>
    ckt.z_pow(15, math.pi / 4.0)
    ckt.z_pow(16, math.pi / 4.0)
    ckt.z_pow(17, math.pi / 4.0)
    ckt.z_pow(18, math.pi / 4.0)
    return ckt


# ============================================================================
# BENCHMARK III: FEMOCO CHEMISTRY SELECTSWAP QROM + UNFOLDED / CAT CO-DESIGN
# ============================================================================


def _build_femoco_selectswap_qrom(
    table_64x6: np.ndarray,
    *,
    lam: int,
    use_hmr: bool,
) -> KickmixCircuit:
    """Build `L = 64`-entry, `w = 6`-bit `SelectSwap` QROM (`arXiv:2610.23832` §III.3 & `arXiv:2610.37840`).

    Address `x in 0..63` (`6` wires `0..5`):
      - High `q = 64 // lam` quotient address `q_addr` selects block of `lam` words (`w * lam` bits loaded
        into block staging wires via unary iteration `q - 1` `AND`s).
      - Low `log2(lam)` remainder bits swap the selected `w`-bit word to output wires `6..11` using
        `w * (lam - 1)` Fredkin (`CX - CCX - CX`) swaps, then uncompute staging!
    Wait: for clean ancilla restoration (`out ^= table[x]` when output starts at `|0>^6`), we load into
    `lam` staging words (`6 * lam` scratch wires), swap down the binary tree, `CX`-copy the selected word
    into output `6..11`, reverse the swap tree (or `HMR`-uncompute temporary swap-ANDs? Note: Fredkin swap
    modifies both staging wires, so reversing the swap tree + unary uncompute with `HMR` uses:
      - `Select` unary tree: `q - 1` `TEMP_AND`s (`0`-Toffoli `HMR` uncompute!) when `q >= 2`;
      - Controlled `Swap` tree: `w * (lam - 1)` Toffolis forward + `w * (lam - 1)` Toffolis backward,
        OR even better: in `SelectSwap` (`Low et al. 2018`), `Swap` acts directly on the `lam` staging
        registers BEFORE uncomputing `Select`? No — in Low et al. `SelectSwap`, `Select` writes directly into
        `lam` dirty/clean registers (`q - 1` Toffolis compute + `q - 1` uncompute, halved to `q - 1` total via `HMR`!),
        and `Swap` moves the target word (`w * (lam - 1)` Toffolis compute + `w * (lam - 1)` uncompute, or
        `w * (lam - 1)` when uncomputed by measurement in phase-kickback Majorana QROM!).
    Here we implement BOTH exact clean data-output `SelectSwap` AND Majorana phase-kickback `delayed_mbu` QROM!
    """
    assert 64 % lam == 0 and (lam & (lam - 1)) == 0
    q_blocks = 64 // lam
    low_bits = int(round(math.log2(lam)))
    hi_bits = 6 - low_bits
    w_bits = 6

    # Wires:
    # 0..5: 6-bit address (0..low_bits-1 = remainder r, low_bits..5 = quotient q_idx)
    # 6..11: 6-bit loaded Majorana parameter output
    # 12..(12 + q_blocks - 1): unary quotient hot-wires
    # staging: lam * w_bits wires
    unary_base = 12
    stage_base = unary_base + max(q_blocks, 2)
    swap_anc = stage_base + lam * w_bits
    n_tot = swap_anc + 2

    ckt = KickmixCircuit(
        name=f"femoco_selectswap_lam{lam}_{'hmr' if use_hmr else 'rev'}",
        n_qubits=n_tot,
        input_wires=tuple(range(6)),
        output_wires=tuple(range(12)),
        scratch_wires=tuple(range(12, n_tot)),
    )

    def run_unary_load_or_unload(*, uncompute_mode: bool) -> None:
        if q_blocks == 1:
            # Direct constant table XOR into all 64 staging words when q_blocks == 1
            for r_idx in range(lam):
                val = int(table_64x6[r_idx])
                for b in range(w_bits):
                    if (val >> b) & 1:
                        ckt.x(stage_base + r_idx * w_bits + b)
            return

        # Build binary-tree unary one-hot decoder on hi_bits wires `low_bits .. 5`
        # Using standard Gidney unary tree: start at wire `unary_base` = 1, split each active wire with 1 AND!
        # Total ANDs for `q_blocks = 2^hi_bits` one-hot wires is exactly `q_blocks - 1`!
        and_history: list[tuple[int, int, int]] = []
        ckt.x(unary_base)
        for level in range(hi_bits):
            ctrl_wire = 5 - level  # MSB down
            cur_len = 1 << level
            # Process in reverse index so splitting `idx -> (2*idx, 2*idx+1)` doesn't overwrite lower indices!
            for idx in reversed(range(cur_len)):
                src_w = unary_base + idx
                hi_w = unary_base + 2 * idx + 1
                lo_w = unary_base + 2 * idx
                # Split `src_w`: `hi_w = src_w & ctrl_wire`, `lo_w = src_w ^ hi_w`
                if idx != 2 * idx:
                    ckt.cx(src_w, lo_w)
                    ckt.cx(lo_w, src_w)  # move src_w -> lo_w cleanly
                if use_hmr:
                    ckt.temp_and(lo_w, ctrl_wire, hi_w)
                else:
                    ckt.ccx(lo_w, ctrl_wire, hi_w)
                and_history.append((lo_w, ctrl_wire, hi_w))
                ckt.cx(hi_w, lo_w)

        # Fanout selected block `q_idx in 0..q_blocks-1` into `lam` staging words
        for q_idx in range(q_blocks):
            hot_w = unary_base + q_idx
            for r_idx in range(lam):
                val = int(table_64x6[(q_idx * lam) + r_idx])
                for b in range(w_bits):
                    if (val >> b) & 1:
                        ckt.cx(hot_w, stage_base + r_idx * w_bits + b)

        # Uncompute unary tree in exact reverse (`q_blocks - 1` HMRs = 0 Toffolis when `use_hmr=True`!)
        for level in reversed(range(hi_bits)):
            cur_len = 1 << level
            for idx in range(cur_len):
                lo_w = unary_base + 2 * idx
                hi_w = unary_base + 2 * idx + 1
                src_w = unary_base + idx
                ctrl_wire = 5 - level
                ckt.cx(hi_w, lo_w)
                if use_hmr:
                    ckt.hmr_uncompute_and(lo_w, ctrl_wire, hi_w)
                else:
                    ckt.ccx(lo_w, ctrl_wire, hi_w)
                if idx != 2 * idx:
                    ckt.cx(lo_w, src_w)
                    ckt.cx(src_w, lo_w)
        ckt.x(unary_base)

    # 1. Load block of `lam` words into staging
    run_unary_load_or_unload(uncompute_mode=False)

    # 2. Controlled-Swap binary tree routing selected word `r` to `stage_base + 0..w_bits-1`
    swap_ops: list[tuple[int, int, int]] = []
    for lvl in range(low_bits):
        rem_ctrl = lvl
        stride = 1 << lvl
        for grp in range(0, lam, 2 * stride):
            for b in range(w_bits):
                w_a = stage_base + grp * w_bits + b
                w_b = stage_base + (grp + stride) * w_bits + b
                swap_ops.append((rem_ctrl, w_a, w_b))
                # Fredkin swap(w_a, w_b) controlled on rem_ctrl: swap if rem_ctrl == 1
                ckt.cx(w_a, w_b)
                ckt.ccx(rem_ctrl, w_b, w_a)
                ckt.cx(w_a, w_b)

    # 3. Copy selected word `stage_base + 0..w_bits-1` into output `6..11` & apply Majorana phase kickback
    for b in range(w_bits):
        ckt.cx(stage_base + b, 6 + b)
        ckt.z_pow(6 + b, (2.0 * math.pi / 64.0) * float(1 << b))

    # 4. Uncompute Swap tree & unload staging register back to |0>
    for rem_ctrl, w_a, w_b in reversed(swap_ops):
        ckt.cx(w_a, w_b)
        ckt.ccx(rem_ctrl, w_b, w_a)
        ckt.cx(w_a, w_b)

    run_unary_load_or_unload(uncompute_mode=True)
    return ckt


def evaluate_unfolded_and_cat_factory_codesign(toffoli_count: int) -> dict[str, Any]:
    """Verify 19-qubit 2D Unfolded Code algebra (`arXiv:2507.12511`) and compare FeMoco QROM factory costs."""
    # Reconstruct 14 x 19 H_X_Unfolded19 parity matrix & 5 x 19 Z_Logical matrix in NumPy over GF(2)
    coords = np.array(
        [[(j + 1) >> a & 1 for a in range(4)] for j in range(15)],
        dtype=np.int64,
    )
    hubs = [0, 1, 3, 7]
    h_x = np.zeros((14, 19), dtype=np.int64)
    pair_idx = 0
    for a in range(4):
        for b in range(a + 1, 4):
            h_x[pair_idx, :15] = coords[:, a] & coords[:, b]
            pair_idx += 1
    for a in range(4):
        h_x[6 + a, :15] = coords[:, a] & (1 - coords[:, (a + 1) % 4])
    for u, h_idx in enumerate(hubs):
        h_x[10 + u, h_idx] = 1
        h_x[10 + u, 15 + u] = 1

    z_log = np.zeros((5, 19), dtype=np.int64)
    z_log[0, :] = 1
    for a in range(4):
        z_log[1 + a, :15] = coords[:, a]
        for u, h_idx in enumerate(hubs):
            z_log[1 + a, 15 + u] = coords[h_idx, a]

    commutation_ok = bool(np.all((z_log @ h_x.T) % 2 == 0))

    # GF(2) rank of H_X_Unfolded19
    mat = h_x.copy()
    rank = 0
    for col in range(19):
        piv = next((r for r in range(rank, 14) if mat[r, col] == 1), None)
        if piv is not None:
            mat[[rank, piv]] = mat[[piv, rank]]
            for r in range(14):
                if r != rank and mat[r, col] == 1:
                    mat[r] ^= mat[rank]
            rank += 1
    n_logical = 19 - rank

    # Exact weight-1, weight-2, weight-3 undetected fault counts on the 15 red X^{-1/4} gates
    wt1_undetected = sum(1 for j in range(15) if np.all(coords[j] == 0))
    wt2_undetected = sum(
        1 for i, j in itertools.combinations(range(15), 2) if np.all((coords[i] ^ coords[j]) == 0)
    )
    wt3_undetected = sum(
        1
        for i, j, k in itertools.combinations(range(15), 3)
        if np.all((coords[i] ^ coords[j] ^ coords[k]) == 0)
    )

    # Analytical fault-enumerator logical error at p_Z = 1e-3
    p_z = 1e-3
    p_accept = 1.0 - 15.0 * p_z
    ler_unfolded_asymptotic_cubic = (35.0 * (p_z ** 3)) / p_accept

    # Factory spacetime comparison per `toffoli_count` non-Clifford executions:
    # 1. Surface code 15-to-1 (`16 * 241 = 3,856` physical qubits, `6 * 11 = 66` rounds per T, `4` T per Toffoli)
    sc_qubit_rounds = 3856.0 * 66.0 * 4.0 * float(toffoli_count)
    # 2. Alice & Bob 2-stage `|C_X C_X X>` Toffoli factory (`arXiv:2610.37840`: `1,566` qubits, `21` QEC cycles/Toffoli)
    ab_2stage_ccx_qubit_rounds = 1566.0 * 21.0 * float(toffoli_count)
    # 3. Alice & Bob 2D Unfolded Distillation (`arXiv:2507.12511`: `53` qubits, `5.5` rounds per |X^{1/4}>, `4` per Toffoli
    #    at high bias eta >= 5e6; `175` qubits, `9.5` rounds at modest bias eta = 80)
    ab_unfolded_high_bias_qubit_rounds = 53.0 * 5.5 * 4.0 * float(toffoli_count)
    ab_unfolded_eta80_qubit_rounds = 175.0 * 9.5 * 4.0 * float(toffoli_count)

    return {
        "unfolded_19q_stabilizer_rank": rank,
        "unfolded_19q_reinterpreted_logical_qubits": n_logical,
        "unfolded_commutes_all_14_checks": commutation_ok,
        "weight1_undetected_faults": wt1_undetected,
        "weight2_undetected_faults": wt2_undetected,
        "weight3_undetected_faults": wt3_undetected,
        "analytical_cubic_term_at_pz_1e3": round(ler_unfolded_asymptotic_cubic, 12),
        "published_circuit_level_ler_53q_5p5r": 3.0e-7,
        "published_modest_bias_eta80_ler_175q": 7.0e-7,
        "factory_spacetime_qubit_rounds_for_subroutine": {
            "toffoli_gates_consumed": toffoli_count,
            "surface_code_15to1_d11": round(sc_qubit_rounds, 1),
            "alice_bob_2stage_cxx_1566q_21c": round(ab_2stage_ccx_qubit_rounds, 1),
            "alice_bob_unfolded_53q_high_bias": round(ab_unfolded_high_bias_qubit_rounds, 1),
            "alice_bob_unfolded_175q_eta80": round(ab_unfolded_eta80_qubit_rounds, 1),
            "volume_reduction_unfolded53q_vs_surface15to1_x": round(
                sc_qubit_rounds / ab_unfolded_high_bias_qubit_rounds, 2
            ),
            "volume_reduction_2stage_cxx_vs_surface15to1_x": round(
                sc_qubit_rounds / ab_2stage_ccx_qubit_rounds, 2
            ),
        },
    }


def run_all_kickmix_kaggle_e2e_benchmarks() -> dict[str, Any]:
    lanes = np.arange(64, dtype=np.uint64)

    # ------------------------------------------------------------------
    # 1. Benchmark I: Fusion Coulomb 1/sqrt(x)
    # ------------------------------------------------------------------
    domain_b1 = np.arange(16, 4096, dtype=np.int64)

    def pack_b1(xs: np.ndarray, n_q: int) -> list[int]:
        masks = [0] * n_q
        for b in range(12):
            bit_arr = ((xs >> b) & 1).astype(np.uint64)
            masks[b] = int(np.sum(bit_arr << lanes))
        return masks

    def ideal_b1(xs: np.ndarray) -> tuple[dict[int, np.ndarray], np.ndarray]:
        exp_bits = {b: ((xs >> b) & 1).astype(np.int64) for b in range(12)}
        exp_phi = np.mod(math.pi / np.sqrt(xs.astype(np.float64) / 16.0), 2.0 * math.pi)
        return exp_bits, exp_phi

    ckt_b1_rev, _ = _build_coulomb_inv_sqrt_circuit(use_hmr_compression=False)
    ckt_b1_hmr, approx_b1 = _build_coulomb_inv_sqrt_circuit(use_hmr_compression=True)
    ckt_b1_no_cz, _ = _build_coulomb_inv_sqrt_circuit(use_hmr_compression=True, omit_cz_fixup_bug=True)
    ckt_b1_rare_bug, _ = _build_coulomb_inv_sqrt_circuit(use_hmr_compression=True, plant_rare_4095_bug=True)

    ver_b1_rev = fiat_shamir_verify_kickmix(ckt_b1_rev, domain_b1, pack_b1, ideal_b1, phase_tol_rad=0.025)
    ver_b1_hmr = fiat_shamir_verify_kickmix(ckt_b1_hmr, domain_b1, pack_b1, ideal_b1, phase_tol_rad=0.025)
    ver_b1_no_cz = fiat_shamir_verify_kickmix(ckt_b1_no_cz, domain_b1, pack_b1, ideal_b1, phase_tol_rad=0.025)

    # Measure NC-W13-01b: 128-shot Fiat-Shamir evasion rate across 200 distinct random salts
    evaded_runs = 0
    for s_idx in range(200):
        res_128 = fiat_shamir_verify_kickmix(
            ckt_b1_rare_bug,
            domain_b1,
            pack_b1,
            ideal_b1,
            salt=f"kaggle-salt-{s_idx}",
            n_shots=128,
            phase_tol_rad=0.025,
        )
        if res_128["verified"]:
            evaded_runs += 1
    evasion_rate_128 = evaded_runs / 200.0

    # Deterministic exhaustive / boundary sweep on `ckt_b1_rare_bug` (`64` padded batches covering `[16..4095]`)
    exhaustive_rng = np.random.default_rng(20261217)
    padded_domain = np.pad(domain_b1, (0, 4096 - len(domain_b1)), mode="edge")
    exhaustive_caught_4095 = False
    for start in range(0, 4096, 64):
        chunk = padded_domain[start : start + 64]
        out_w, out_p = ckt_b1_rare_bug.simulate_simd64(pack_b1(chunk, ckt_b1_rare_bug.n_qubits), exhaustive_rng)
        _, id_p = ideal_b1(chunk)
        if np.max(wrap_phase_diff(out_p, id_p)) > 0.5:
            exhaustive_caught_4095 = True

    b1_compression_pct = 100.0 * (1.0 - ckt_b1_hmr.toffoli_count / float(ckt_b1_rev.toffoli_count))
    exact_domain_phi = np.mod(math.pi / np.sqrt(domain_b1.astype(np.float64) / 16.0), 2.0 * math.pi)
    b1_exhaustive_max_err = float(np.max(wrap_phase_diff(approx_b1[16:4096], exact_domain_phi)))

    # ------------------------------------------------------------------
    # 2. Benchmark II: DQI GF(2^4) [15, 11, 3] Syndrome Decoder
    # ------------------------------------------------------------------
    # Generate valid [15, 11, 3] codewords (`ker(H_BCH)` over GF(2), `2^11 = 2,048` codewords)
    # and corrupt each with either 0 errors or 1 of the 15 single-bit errors (`2048 * 16 = 32,768` cases -> sample 4,096 deterministic pool)
    h_bch = np.array([[((GF16_POWERS[j] >> b) & 1) for j in range(15)] for b in range(4)], dtype=np.int64)
    # Find systematic/nullspace basis of H_BCH (15 x 11)
    all_15 = np.arange(1 << 15, dtype=np.int64)
    bits_15 = ((all_15[:, None] >> np.arange(15, dtype=np.int64)) & 1).astype(np.int64)
    syns_15 = (bits_15 @ h_bch.T) % 2
    codewords_2048 = all_15[np.all(syns_15 == 0, axis=1)]
    assert len(codewords_2048) == 2048

    rng_b2 = np.random.default_rng(1337)
    err_pos = rng_b2.integers(-1, 15, size=4096)  # -1 means 0-weight error, 0..14 means weight-1 error e_j
    err_masks_b2 = np.where(err_pos >= 0, np.left_shift(1, np.maximum(err_pos, 0)), 0).astype(np.int64)
    syn_vals_b2 = np.where(
        err_pos >= 0,
        np.asarray([GF16_POWERS[max(int(p), 0)] for p in err_pos], dtype=np.int64),
        0,
    )
    domain_b2 = err_masks_b2 | (syn_vals_b2 << 16)

    def pack_b2(packed_items: np.ndarray, n_q: int) -> list[int]:
        err_vec = packed_items & 0x7FFF
        masks = [0] * n_q
        for j in range(15):
            bit_arr = ((err_vec >> j) & 1).astype(np.uint64)
            masks[j] = int(np.sum(bit_arr << lanes))
        return masks

    def ideal_b2(packed_items: np.ndarray) -> tuple[dict[int, np.ndarray], np.ndarray]:
        syn4 = (packed_items >> 16) & 0xF
        exp_bits = {15 + b: ((syn4 >> b) & 1).astype(np.int64) for b in range(4)}
        s_sum = ((syn4 >> 0) & 1) + ((syn4 >> 1) & 1) + ((syn4 >> 2) & 1) + ((syn4 >> 3) & 1)
        exp_phi = np.mod((math.pi / 4.0) * s_sum.astype(np.float64), 2.0 * math.pi)
        return exp_bits, exp_phi

    ckt_b2_rev = _build_dqi_gf16_syndrome_decoder(use_factored_hmr=False)
    ckt_b2_hmr = _build_dqi_gf16_syndrome_decoder(use_factored_hmr=True)
    ver_b2_rev = fiat_shamir_verify_kickmix(ckt_b2_rev, domain_b2, pack_b2, ideal_b2, phase_tol_rad=1e-9)
    ver_b2_hmr = fiat_shamir_verify_kickmix(ckt_b2_hmr, domain_b2, pack_b2, ideal_b2, phase_tol_rad=1e-9)
    b2_compression_pct = 100.0 * (1.0 - ckt_b2_hmr.toffoli_count / float(ckt_b2_rev.toffoli_count))

    # ------------------------------------------------------------------
    # 3. Benchmark III: FeMoco SelectSwap QROM + Unfolded / Cat Co-Design
    # ------------------------------------------------------------------
    rng_b3 = np.random.default_rng(261037840)
    table_64x6 = rng_b3.integers(1, 64, size=64, dtype=np.int64)
    domain_b3 = np.arange(64, dtype=np.int64)

    def pack_b3(addrs: np.ndarray, n_q: int) -> list[int]:
        masks = [0] * n_q
        for b in range(6):
            bit_arr = ((addrs >> b) & 1).astype(np.uint64)
            masks[b] = int(np.sum(bit_arr << lanes))
        return masks

    def ideal_b3(addrs: np.ndarray) -> tuple[dict[int, np.ndarray], np.ndarray]:
        vals = table_64x6[addrs]
        exp_bits = {b: ((addrs >> b) & 1).astype(np.int64) for b in range(6)}
        for b in range(6):
            exp_bits[6 + b] = ((vals >> b) & 1).astype(np.int64)
        exp_phi = np.mod((2.0 * math.pi / 64.0) * vals.astype(np.float64), 2.0 * math.pi)
        return exp_bits, exp_phi

    ckt_b3_naive_rev = _build_femoco_selectswap_qrom(table_64x6, lam=1, use_hmr=False)
    sweep_b3: list[dict[str, Any]] = []
    best_b3_ckt: KickmixCircuit | None = None
    best_b3_ver: dict[str, Any] | None = None
    for lam in (1, 2, 4, 8):
        ckt_cand = _build_femoco_selectswap_qrom(table_64x6, lam=lam, use_hmr=True)
        ver_cand = fiat_shamir_verify_kickmix(ckt_cand, domain_b3, pack_b3, ideal_b3, n_shots=1024, phase_tol_rad=1e-9)
        assert ver_cand["verified"] is True
        sweep_b3.append(
            {
                "block_factor_lambda": lam,
                "n_qubits": ckt_cand.n_qubits,
                "toffoli_count": ckt_cand.toffoli_count,
                "hmr_count": ckt_cand.hmr_count,
                "verified_1024_shots": ver_cand["verified"],
            }
        )
        if best_b3_ckt is None or ckt_cand.toffoli_count < best_b3_ckt.toffoli_count:
            best_b3_ckt = ckt_cand
            best_b3_ver = ver_cand

    assert best_b3_ckt is not None and best_b3_ver is not None
    b3_compression_pct = 100.0 * (1.0 - best_b3_ckt.toffoli_count / float(ckt_b3_naive_rev.toffoli_count))
    unfolded_codesign = evaluate_unfolded_and_cat_factory_codesign(best_b3_ckt.toffoli_count)

    # Gate checks
    nc_01a_killed = (
        ver_b1_no_cz["bit_failures"] == 0
        and ver_b1_no_cz["dirty_ancilla_shots"] == 0
        and ver_b1_no_cz["phase_failures"] > 500
    )
    nc_01b_killed = (evasion_rate_128 >= 0.92) and exhaustive_caught_4095

    all_gates_passed = (
        ver_b1_rev["verified"]
        and ver_b1_hmr["verified"]
        and b1_compression_pct >= 35.0
        and b1_exhaustive_max_err <= 0.025
        and ver_b2_rev["verified"]
        and ver_b2_hmr["verified"]
        and b2_compression_pct >= 35.0
        and best_b3_ver["verified"]
        and b3_compression_pct >= 35.0
        and unfolded_codesign["unfolded_19q_reinterpreted_logical_qubits"] == 5
        and unfolded_codesign["unfolded_commutes_all_14_checks"]
        and unfolded_codesign["weight1_undetected_faults"] == 0
        and unfolded_codesign["weight2_undetected_faults"] == 0
        and unfolded_codesign["weight3_undetected_faults"] == 35
        and nc_01a_killed
        and nc_01b_killed
    )

    report: dict[str, Any] = {
        "experiment_id": "QC-W13-KICKMIX-KAGGLE-UNFOLDED-E2E",
        "epistemic_tier": "proposed tier B / N (awaiting H-TIER; coupled with Lean 4 KickmixAndUnfoldedDistillation.lean)",
        "benchmark_1_fusion_coulomb_inv_sqrt": {
            "domain_size": int(len(domain_b1)),
            "reversible_baseline_toffolis": ckt_b1_rev.toffoli_count,
            "compressed_kickmix_hmr_toffolis": ckt_b1_hmr.toffoli_count,
            "toffoli_compression_pct": round(b1_compression_pct, 2),
            "exhaustive_max_phase_err_rad": round(b1_exhaustive_max_err, 6),
            "fiat_shamir_4096_receipt": ver_b1_hmr,
        },
        "benchmark_2_dqi_gf16_syndrome_decoder": {
            "code": "[15, 11, 3] over GF(2^4)",
            "codeword_count_verified": int(len(codewords_2048)),
            "reversible_baseline_toffolis": ckt_b2_rev.toffoli_count,
            "compressed_factored_hmr_toffolis": ckt_b2_hmr.toffoli_count,
            "toffoli_compression_pct": round(b2_compression_pct, 2),
            "fiat_shamir_4096_receipt": ver_b2_hmr,
        },
        "benchmark_3_femoco_selectswap_and_unfolded_codesign": {
            "table_shape": [64, 6],
            "naive_reversible_qrom_toffolis": ckt_b3_naive_rev.toffoli_count,
            "optimal_selectswap_hmr_toffolis": best_b3_ckt.toffoli_count,
            "toffoli_compression_pct": round(b3_compression_pct, 2),
            "lambda_sweep": sweep_b3,
            "optimal_fiat_shamir_receipt": best_b3_ver,
            "unfolded_distillation_and_cat_factories": unfolded_codesign,
        },
        "negative_controls": {
            "NC_W13_01a_missing_cz_fixup": {
                "bit_failures": ver_b1_no_cz["bit_failures"],
                "dirty_ancilla_shots": ver_b1_no_cz["dirty_ancilla_shots"],
                "phase_failures_out_of_4096": ver_b1_no_cz["phase_failures"],
                "control_passed": nc_01a_killed,
            },
            "NC_W13_01b_rare_carry_boundary_4095": {
                "fiat_shamir_128shot_evasion_rate_200salts": round(evasion_rate_128, 4),
                "exhaustive_boundary_sweep_caught": exhaustive_caught_4095,
                "control_passed": nc_01b_killed,
            },
        },
        "all_w13_kickmix_gates_passed": all_gates_passed,
    }
    canonical = json.dumps(report, sort_keys=True, separators=(",", ":")).encode("utf-8")
    report["artifact_sha256"] = hashlib.sha256(canonical).hexdigest()
    OUT_JSON.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run_all_kickmix_kaggle_e2e_benchmarks()
    print(
        json.dumps(
            {
                "all_passed": rep["all_w13_kickmix_gates_passed"],
                "b1_compression_pct": rep["benchmark_1_fusion_coulomb_inv_sqrt"]["toffoli_compression_pct"],
                "b2_compression_pct": rep["benchmark_2_dqi_gf16_syndrome_decoder"]["toffoli_compression_pct"],
                "b3_compression_pct": rep["benchmark_3_femoco_selectswap_and_unfolded_codesign"][
                    "toffoli_compression_pct"
                ],
                "artifact_sha256": rep["artifact_sha256"],
            },
            indent=2,
        )
    )
    raise SystemExit(0 if rep["all_w13_kickmix_gates_passed"] else 1)
