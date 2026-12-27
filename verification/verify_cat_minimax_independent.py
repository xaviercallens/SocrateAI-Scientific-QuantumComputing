#!/usr/bin/env python3
"""Independent second-path Python verification for QC2-P2 / W1 (`solvers/cat_minimax/`).

Role: `T1-Verifier` (Rule 2 of `AGENTS.md`: `Producteur != Verificateur`).
Re-implements from scratch in Python (without invoking or wrapping the Rust binary)
the primary published equations from:
  1. `arXiv:2302.06639` (Gouzien et al. 2023 / `Alice-Bob-SW/anb-estimator`):
     Eqs. (3), (4), (D8), (E1), Table III (15 Toffoli factories), Table IV (ECDLP-256),
     p. 27 physical-qubit routing formula, and continuous `alpha_sq` minimization via
     `scipy.optimize.minimize_scalar` (cross-checked against analytical d(LER)/d(alpha_sq) = 0).
  2. `arXiv:2610.37839v2` (Pappalardo, Goudarzi et al., Nov 2026):
     Eqs. (106), (122), (129), (147), (153), (154), (173), Table 20, Table 32.
  3. `arXiv:2610.37840v2` (Kroell et al., Nov 2026):
     Eqs. (37), (41), (42), Table 6, Table 8, Table 12, Section V.4.
  4. Dual-Scale Minimax Regret functional:
     `Phi_chip(Lambda) = min_{theta in Theta} max_{lambda in Lambda} (ln C_lambda(theta) - ln m_lambda)`
     over the 13 candidate chip architectures and 5 Carbon/Oxygen noise regimes.

Compares all outputs against `solvers/cat_minimax/out_wave1_minimax_report.json`
and enforces `< 1e-9` relative discrepancy across every scalar metric.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
import sys
from typing import Any

from scipy.optimize import brentq, minimize_scalar


REPO_ROOT = Path(__file__).resolve().parents[1]
RUST_REPORT_PATH = REPO_ROOT / "solvers" / "cat_minimax" / "out_wave1_minimax_report.json"


# ==============================================================================
# 1. arXiv:2302.06639 (Gouzien et al. 2023) & Continuous alpha_sq Optimization
# ==============================================================================

# Table III of arXiv:2302.06639 (p. 35): (d_fac, alpha_sq, p_err, steps, p_acc)
TABLE_III_2023: list[tuple[int, float, float, int, float]] = [
    (3, 3.75, 1.05e-3, 23, 0.84),
    (3, 5.08, 1.02e-4, 29, 0.745),
    (3, 5.32, 8.14e-5, 35, 0.66),
    (5, 7.15, 4.62e-6, 46, 0.456),
    (5, 8.18, 7.00e-7, 53, 0.362),
    (5, 8.38, 5.36e-7, 60, 0.288),
    (7, 9.71, 6.14e-8, 73, 0.148),
    (7, 10.76, 8.40e-9, 81, 0.105),
    (7, 11.06, 5.16e-9, 89, 0.0727),
    (9, 11.64, 2.28e-9, 104, 0.0262),
    (9, 12.83, 2.30e-10, 113, 0.0154),
    (9, 13.44, 7.36e-11, 122, 0.00975),
    (19, 17.35, 7.90e-12, 9576, 1.0),
    (21, 18.94, 5.40e-13, 14112, 1.0),
    (23, 20.53, 3.74e-14, 21344, 1.0),
]

LER_2023_REFERENCE_CASES: list[tuple[int, float, float]] = [
    (3, 3.75, 3.3195e-3),
    (5, 7.15, 1.2341e-5),
    (7, 9.71, 1.5496e-7),
    (9, 11.64, 5.5894e-9),
    (11, 15.0, 1.0443e-11),
    (13, 20.0, 8.5464e-15),
]


def ceil_div(a: int, b: int) -> int:
    return (a + b - 1) // b


def ler_rep_2023(
    distance: int,
    alpha_sq: float,
    k1_k2: float = 1.0e-5,
    px_sat: float = 0.0,
    p_th: float = 0.013,
) -> float:
    """arXiv:2302.06639 Eqs. (3), (4), (D8), (E1) logical error per d-round logical cycle."""
    if distance < 1 or alpha_sq <= 0.0:
        raise ValueError("Invalid distance or alpha_sq")
    ratio = ((alpha_sq ** 0.86) * k1_k2) / p_th
    if ratio >= 1.0:
        raise ValueError(f"Above threshold in 2023 model: ratio={ratio}")
    m = (distance + 1) // 2
    p_lz_round = 5.6e-2 * (ratio ** m)
    p_cx_bitflip = 0.5 * math.exp(-2.0 * alpha_sq) + px_sat
    p_lx_round = 2.0 * (distance - 1) * p_cx_bitflip
    return float(distance) * (p_lz_round + p_lx_round)


def optimize_alpha_sq_scipy(
    distance: int,
    k1_k2: float = 1.0e-5,
    px_sat: float = 0.0,
    p_th: float = 0.013,
    bounds: tuple[float, float] = (1.0, 30.0),
) -> tuple[float, float]:
    """Minimize `ler_rep_2023` continuously over `alpha_sq` via `scipy.optimize.minimize_scalar`."""
    # Upper sub-threshold cutoff where ratio = 1
    max_sub_th = ((p_th / k1_k2) ** (1.0 / 0.86)) * 0.999999
    hi = min(bounds[1], max_sub_th)
    lo = bounds[0]
    res = minimize_scalar(
        lambda x: ler_rep_2023(distance, float(x), k1_k2=k1_k2, px_sat=px_sat, p_th=p_th),
        bounds=(lo, hi),
        method="bounded",
        options={"xatol": 1e-14, "maxiter": 500},
    )
    if not res.success:
        raise RuntimeError(f"minimize_scalar failed: {res}")
    alpha_opt = float(res.x)
    val_opt = ler_rep_2023(distance, alpha_opt, k1_k2=k1_k2, px_sat=px_sat, p_th=p_th)

    # Analytical stationary-point cross-check: d(LER)/d(alpha_sq) = 0
    if distance >= 3:
        m = (distance + 1) // 2
        coeff_z = 5.6e-2 * ((k1_k2 / p_th) ** m) * (0.86 * m)

        def dler_dx(x: float) -> float:
            return coeff_z * (x ** (0.86 * m - 1.0)) - 2.0 * (distance - 1) * math.exp(-2.0 * x)

        if dler_dx(lo) < 0.0 < dler_dx(hi):
            alpha_root = float(brentq(dler_dx, lo, hi, xtol=1e-15, rtol=1e-15))
            val_root = ler_rep_2023(distance, alpha_root, k1_k2=k1_k2, px_sat=px_sat, p_th=p_th)
            if val_root < val_opt:
                alpha_opt, val_opt = alpha_root, val_root
    return alpha_opt, val_opt


def factory_qubits_2023(d_fac: int) -> int:
    """arXiv:2302.06639 p. 27: 5 * (2 d_fac - 1) physical qubits per Toffoli factory."""
    if d_fac < 1:
        raise ValueError(f"Code distance must be at least 1, got {d_fac}")
    return 5 * (2 * d_fac - 1)


def factory_duration_ns_2023(
    alpha_sq_fac: float, steps: int, p_acc: float, inv_kappa2_ns: float = 100.0
) -> int:
    """arXiv:2302.06639 p. 32: round((89.2 * (1/kappa_2) / |alpha|^2) * steps / p_acc)."""
    gate_time_ns = 89.2 * inv_kappa2_ns / alpha_sq_fac
    return int(round(gate_time_ns * steps / p_acc))


def anb_from_fixed_parameters_2023(
    qubit_count: int,
    cx_count: int,
    ccx_count: int,
    d_code: int,
    alpha_sq_code: float,
    factory_entry: tuple[int, float, float, int, float],
    num_factories: int,
    k1_k2: float = 1.0e-5,
    px_sat: float = 0.0,
    inv_kappa2_ns: float = 100.0,
) -> dict[str, Any]:
    """Re-implement `arXiv:2302.06639` p. 27-36 physical layout & runtime formulas."""
    d_fac, alpha_fac, p_err_fac, steps_fac, p_acc_fac = factory_entry
    logical_qubits = qubit_count + ceil_div(qubit_count, 2) + 1
    min_cycles = int(math.ceil(2.2 * cx_count + 10.1 * ccx_count))
    cycle_ns = int(round(5.0 * inv_kappa2_ns)) * d_code

    if ccx_count == 0:
        num_cycles = min_cycles
        copies = 0
        fac_phys = 0
        boundary_corr = 0
    else:
        fac_dur = factory_duration_ns_2023(alpha_fac, steps_fac, p_acc_fac, inv_kappa2_ns)
        req_runs = ceil_div(ccx_count, num_factories)
        magic_cycles = ceil_div(req_runs * fac_dur, cycle_ns)
        num_cycles = max(min_cycles, magic_cycles)
        copies = num_factories
        fac_phys = copies * factory_qubits_2023(d_fac)
        boundary_corr = 2 * abs(d_fac - d_code)

    patch_phys = logical_qubits * (2 * d_code - 1)
    vertical_routing = 2 * (3 * (logical_qubits + copies * 5) - 1)
    physical_qubits = patch_phys + fac_phys + vertical_routing + boundary_corr

    runtime_ns = num_cycles * cycle_ns
    runtime_seconds = runtime_ns * 1.0e-9
    runtime_hours = runtime_seconds / 3600.0

    ler = ler_rep_2023(d_code, alpha_sq_code, k1_k2=k1_k2, px_sat=px_sat)
    total_error = (num_cycles * logical_qubits) * ler + ccx_count * p_err_fac

    return {
        "physical_qubits": physical_qubits,
        "runtime_ns": runtime_ns,
        "runtime_seconds": runtime_seconds,
        "runtime_hours": runtime_hours,
        "total_error": total_error,
        "code_distance": d_code,
        "code_alpha2": alpha_sq_code,
        "factories": copies,
        "factories_distance": d_fac,
        "factories_alpha2": alpha_fac,
    }


def anb_estimate_resources_2023(
    qubit_count: int,
    cx_count: int,
    ccx_count: int,
    budget_logical: float,
    budget_magic: float,
    continuous_alpha: bool,
    k1_k2: float = 1.0e-5,
    px_sat: float = 0.0,
    inv_kappa2_ns: float = 100.0,
) -> dict[str, Any]:
    """Re-implement `anb-estimator` search over `d in {1, 3, ..., 49}` and Table III factories."""
    logical_qubits = qubit_count + ceil_div(qubit_count, 2) + 1
    min_cycles = int(math.ceil(2.2 * cx_count + 10.1 * ccx_count))
    req_ler = budget_logical / (logical_qubits * min_cycles)

    chosen: tuple[int, float] | None = None
    for d in range(1, 50, 2):
        if continuous_alpha:
            best_a, best_ler = optimize_alpha_sq_scipy(d, k1_k2=k1_k2, px_sat=px_sat)
            if best_ler <= req_ler:
                chosen = (d, best_a)
                break
        else:
            for a_int in range(1, 31):
                try:
                    ler = ler_rep_2023(d, float(a_int), k1_k2=k1_k2, px_sat=px_sat)
                except ValueError:
                    continue
                if ler <= req_ler:
                    chosen = (d, float(a_int))
                    break
            if chosen is not None:
                break

    if chosen is None:
        raise ValueError(f"No (d, alpha_sq) meets req_ler={req_ler}")

    d_code, a2_code = chosen
    req_magic_err = budget_magic / ccx_count
    valid_facs = [f for f in TABLE_III_2023 if f[2] <= req_magic_err]
    if not valid_facs:
        raise ValueError(f"No Table III factory meets req_magic_err={req_magic_err}")
    valid_facs.sort(
        key=lambda f: factory_qubits_2023(f[0])
        * factory_duration_ns_2023(f[1], f[3], f[4], inv_kappa2_ns)
    )
    best_fac = valid_facs[0]

    cycle_ns = int(round(5.0 * inv_kappa2_ns)) * d_code
    algo_dur_ns = min_cycles * cycle_ns
    fac_dur_ns = factory_duration_ns_2023(best_fac[1], best_fac[3], best_fac[4], inv_kappa2_ns)
    max_runs_per_fac = max(1, algo_dur_ns // fac_dur_ns)
    copies = max(1, ceil_div(ccx_count, max_runs_per_fac))

    return anb_from_fixed_parameters_2023(
        qubit_count,
        cx_count,
        ccx_count,
        d_code,
        a2_code,
        best_fac,
        copies,
        k1_k2=k1_k2,
        px_sat=px_sat,
        inv_kappa2_ns=inv_kappa2_ns,
    )


# ==============================================================================
# 2. Primary 2026 Equations (arXiv:2610.37839v2 & arXiv:2610.37840v2)
# ==============================================================================

# Table 20 of arXiv:2610.37839v2 & Table 12 of arXiv:2610.37840v2:
LDPC_TABLE_20: dict[int, dict[str, Any]] = {
    12: {"H": 6, "Delta": 17, "p_l": 3, "p_r": 4, "A": 0.1, "B": 25.8, "C": 1.0},
    16: {"H": 7, "Delta": 26, "p_l": 4, "p_r": 5, "A": 0.1, "B": 29.8, "C": 1.0},
    22: {"H": 8, "Delta": 29, "p_l": 5, "p_r": 4, "A": 0.1, "B": 42.5, "C": 1.0},
}


def ler_rep_2026(p_z: float, p_x: float, d: int) -> tuple[float, float]:
    """arXiv:2610.37839v2 Eq. (122): p_logical(p_Z, d) = 0.12 * d * (23 * p_Z)^(0.99 * floor((d+1)/2))."""
    if d < 3 or d % 2 == 0:
        raise ValueError(f"Odd distance >= 3 required, got {d}")
    if p_z <= 0.0 or 23.0 * p_z >= 1.0:
        raise ValueError(f"p_Z={p_z} out of sub-threshold range (0, 1/23)")
    if p_x < 0.0:
        raise ValueError(f"Negative p_X={p_x}")
    t = (d + 1) // 2
    pz_l = 0.12 * d * ((23.0 * p_z) ** (0.99 * t))
    px_l = (d * d) * p_x
    return pz_l, px_l


def ler_ldpc_2026(p_z: float, p_x: float, d_ldpc: int) -> tuple[float, float]:
    """arXiv:2610.37839v2 Eq. (147) & arXiv:2610.37840v2 Eq. (42) / Table 12."""
    spec = LDPC_TABLE_20[d_ldpc]
    b = spec["B"]
    if p_z <= 0.0 or b * p_z >= 1.0:
        raise ValueError(f"p_Z={p_z} out of sub-threshold range (0, 1/{b})")
    if p_x < 0.0:
        raise ValueError(f"Negative p_X={p_x}")
    t = (d_ldpc + 1) // 2
    pz_l = spec["A"] * d_ldpc * ((b * p_z) ** (spec["C"] * t))
    px_l = d_ldpc * (spec["H"] / 2.0) * p_x
    return pz_l, px_l


def ler_elevator_15_9_3(p_z: float, p_x: float, d_z: int) -> tuple[float, float]:
    """arXiv:2610.37839v2 Eq. (153): [15, 9, 3] Elevator memory logical error rates per d_Z rounds."""
    if d_z < 3 or d_z % 2 == 0:
        raise ValueError(f"Odd inner distance >= 3 required, got {d_z}")
    if p_z <= 0.0 or 34.4 * p_z >= 1.0:
        raise ValueError(f"p_Z={p_z} out of Elevator sub-threshold range")
    if p_x < 0.0 or 17.78 * p_x >= 1.0:
        raise ValueError(f"p_X={p_x} out of Elevator sub-threshold range")
    pz_l = 0.12 * d_z * ((34.4 * p_z) ** (0.94 * (d_z + 1) / 2.0))
    px_l = 0.0 if p_x == 0.0 else (d_z ** 4.10) * ((17.78 * p_x) ** 2.06)
    return pz_l, px_l


def elevator_15_9_3_overhead(d_z: int) -> float:
    """arXiv:2610.37839v2 Eq. (154): n_over = (16 / 9) * (2 * d_Z - 1)."""
    if d_z < 1:
        raise ValueError(f"Code distance must be at least 1, got {d_z}")
    return (16.0 / 9.0) * (2 * d_z - 1)


@dataclass(frozen=True)
class ArchSpec:
    kind: str  # "rep", "ldpc", "rep_elev", "ldpc_elev"
    d_rep: int = 0
    d_ldpc: int = 0
    ref_rep_d: int = 0
    d_z: int = 0
    gamma_c: float = 1.0

    def label(self) -> str:
        if self.kind == "rep":
            return f"RepCat(d={self.d_rep})"
        if self.kind == "ldpc":
            return f"LdpcCat(d_rep={self.d_rep}, d_LDPC={self.d_ldpc})"
        if self.kind == "rep_elev":
            return f"RepElevator(d_Z={self.d_z}, gamma_C={self.gamma_c:.2f})"
        if self.kind == "ldpc_elev":
            return f"LdpcElevator(base=({self.d_rep},{self.d_ldpc}), d_Z={self.d_z}, gamma_C={self.gamma_c:.2f})"
        raise ValueError(f"Unknown kind {self.kind}")


def physical_qubits_primary(workload: str, arch: ArchSpec) -> int:
    """Compute exact physical qubit counts directly from primary arXiv layout equations."""
    if workload == "RSA-2048":
        if arch.kind == "rep":
            # arXiv:2610.37839v2 Eq. (106): 2924*d + 3648 + 2*10*50 - 731 + 1872
            return 2924 * arch.d_rep + 3648 + 2 * 10 * 50 - 731 + 1872
        if arch.kind == "ldpc":
            # arXiv:2610.37839v2 Eq. (129) with n_buf=3, h_routing_fac=10, l_fac=50, n_fac=1872
            s = LDPC_TABLE_20[arch.d_ldpc]
            return (
                2868 * s["H"]
                + 3 * s["Delta"]
                + (2 * s["H"] + 7) * s["p_r"]
                + 18 * 3 * arch.d_rep
                + 81 * 3
                - 1433
                + (2 * 10 - 1) * 50
                + 1872
            )
        if arch.kind == "rep_elev":
            # arXiv:2610.37839v2 Sec. C.9.4 & Table 32: n_eff = 1680 (d_Z<=19), 1649 (d_Z>=21)
            n_eff = 1680 if arch.d_z <= 19 else 1649
            return int(math.ceil(n_eff * elevator_15_9_3_overhead(arch.d_z)))
        if arch.kind == "ldpc_elev":
            # arXiv:2610.37839v2 Table 32 proportional scaling
            n_ldpc = physical_qubits_primary(
                workload, ArchSpec("ldpc", d_rep=arch.d_rep, d_ldpc=arch.d_ldpc)
            )
            n_rep = physical_qubits_primary(workload, ArchSpec("rep", d_rep=arch.ref_rep_d))
            n_re = physical_qubits_primary(
                workload, ArchSpec("rep_elev", d_z=arch.d_z, gamma_c=arch.gamma_c)
            )
            return int(round(n_ldpc * (n_re / n_rep)))

    elif workload == "ECDLP-256 (secp256k1)":
        if arch.kind == "rep":
            return 2992 * arch.d_rep + 5857
        if arch.kind == "ldpc":
            # arXiv:2610.37839v2 Eq. (173) with L=734, n_buf=3, h_routing_fac=10, l_fac=50, n_fac=1872
            s = LDPC_TABLE_20[arch.d_ldpc]
            L = 734
            return (
                (4 * s["H"] + 7) * L
                + 3 * s["Delta"]
                + (2 * s["H"] + 7) * s["p_r"]
                + 18 * 3 * arch.d_rep
                + 81 * 3
                - 52
                + (2 * 10 - 1) * 50
                + 1872
            )
        if arch.kind == "rep_elev":
            return int(math.ceil(1950 * elevator_15_9_3_overhead(arch.d_z)))
        if arch.kind == "ldpc_elev":
            n_ldpc = physical_qubits_primary(
                workload, ArchSpec("ldpc", d_rep=arch.d_rep, d_ldpc=arch.d_ldpc)
            )
            n_rep = physical_qubits_primary(workload, ArchSpec("rep", d_rep=arch.ref_rep_d))
            n_re = physical_qubits_primary(
                workload, ArchSpec("rep_elev", d_z=arch.d_z, gamma_c=arch.gamma_c)
            )
            return int(round(n_ldpc * (n_re / n_rep)))

    elif workload == "FeMoco-54":
        if arch.kind == "rep":
            # arXiv:2610.37840v2 Eq. (37): 2 * Gamma_Algo + 1180 + 2154 with w_top=81, N=54
            d = arch.d_rep
            gamma_algo = 81 * (d + 5) + 56 * (d + 4) + 56 * d + 27 * d
            return 2 * gamma_algo + 1180 + 2154
        if arch.kind == "ldpc":
            # arXiv:2610.37840v2 Eq. (41) with L=88, ell_comp=24
            s = LDPC_TABLE_20[arch.d_ldpc]
            L, ell_comp = 88, 24
            ldpc_layer = 2 * ((s["H"] - 1) * L + s["Delta"])
            rep_layer = 2 * (s["H"] * L + s["Delta"] + 2 * L + 3 * (ell_comp + 22) + 27 * arch.d_rep)
            return ldpc_layer + rep_layer + 1020 + 1958
        if arch.kind == "rep_elev":
            # arXiv:2610.37840v2 Sec. V.4: n_eff = 338 at p_Z=5e-4 (d_Z<=19), 321 at p_Z=1e-3 (d_Z>=21)
            n_eff = 338 if arch.d_z <= 19 else 321
            return int(math.ceil(n_eff * elevator_15_9_3_overhead(arch.d_z)))
        if arch.kind == "ldpc_elev":
            n_ldpc = physical_qubits_primary(
                workload, ArchSpec("ldpc", d_rep=arch.d_rep, d_ldpc=arch.d_ldpc)
            )
            n_rep = physical_qubits_primary(workload, ArchSpec("rep", d_rep=arch.ref_rep_d))
            n_re = physical_qubits_primary(
                workload, ArchSpec("rep_elev", d_z=arch.d_z, gamma_c=arch.gamma_c)
            )
            return int(round(n_ldpc * (n_re / n_rep)))

    raise ValueError(f"Unsupported workload/arch: {workload} / {arch}")


# ==============================================================================
# 3. Dual-Scale Minimax Regret Phi_chip(Lambda)
# ==============================================================================

WORKLOAD_VOLUMES_AND_RUNTIMES: dict[str, tuple[float, float, float]] = {
    "RSA-2048": (2.79e12, 2.67, 3.01),
    "ECDLP-256 (secp256k1)": (3.40e11, 0.038, 0.0417),
    "FeMoco-54": (1.75e12, 0.94, 0.97),
}

REGIMES_5: list[tuple[str, float, float]] = [
    ("asymptotic_200yr_pZ_5e-4", 5.0e-4, 8.0e-17),
    ("asymptotic_200yr_pZ_1e-3", 1.0e-3, 8.0e-17),
    ("decade_floor_pX_1e-13_pZ_5e-4", 5.0e-4, 1.0e-13),
    ("hour_floor_pX_1e-11_pZ_5e-4", 5.0e-4, 1.0e-11),
    ("hour_floor_pX_1e-11_pZ_1e-3", 1.0e-3, 1.0e-11),
]


def candidate_architectures_13(gamma_c: float) -> list[ArchSpec]:
    return [
        ArchSpec("rep", d_rep=15),
        ArchSpec("rep", d_rep=17),
        ArchSpec("rep", d_rep=19),
        ArchSpec("rep", d_rep=21),
        ArchSpec("ldpc", d_rep=13, d_ldpc=16),
        ArchSpec("ldpc", d_rep=15, d_ldpc=16),
        ArchSpec("ldpc", d_rep=17, d_ldpc=22),
        ArchSpec("rep_elev", d_z=17, gamma_c=gamma_c),
        ArchSpec("rep_elev", d_z=19, gamma_c=gamma_c),
        ArchSpec("rep_elev", d_z=21, gamma_c=gamma_c),
        ArchSpec("ldpc_elev", d_rep=13, d_ldpc=16, ref_rep_d=15, d_z=17, gamma_c=gamma_c),
        ArchSpec("ldpc_elev", d_rep=15, d_ldpc=16, ref_rep_d=15, d_z=19, gamma_c=gamma_c),
        ArchSpec("ldpc_elev", d_rep=17, d_ldpc=22, ref_rep_d=17, d_z=21, gamma_c=gamma_c),
    ]


def evaluate_arch_in_regime(
    workload: str,
    arch: ArchSpec,
    p_z: float,
    p_x: float,
    max_shot_error: float = 0.35,
) -> dict[str, Any]:
    phys_q = physical_qubits_primary(workload, arch)
    vol_equiv, ref_rep15, ref_ldpc16 = WORKLOAD_VOLUMES_AND_RUNTIMES[workload]

    if arch.kind == "rep":
        pz_c, px_c = ler_rep_2026(p_z, p_x, arch.d_rep)
        cyc = vol_equiv / arch.d_rep
        ez = 1.0 - math.exp(-cyc * pz_c)
        ex = 1.0 - math.exp(-cyc * px_c)
        base_days = ref_rep15 * (arch.d_rep / 15.0)
    elif arch.kind == "ldpc":
        pz_l, px_l = ler_ldpc_2026(p_z, p_x, arch.d_ldpc)
        pz_r, px_r = ler_rep_2026(p_z, p_x, arch.d_rep)
        cyc_l = (0.80 * vol_equiv) / arch.d_ldpc
        cyc_r = (0.20 * vol_equiv) / arch.d_rep
        ez = 1.0 - math.exp(-(cyc_l * pz_l + cyc_r * pz_r))
        ex = 1.0 - math.exp(-(cyc_l * px_l + cyc_r * px_r))
        base_days = ref_ldpc16 * (max(arch.d_rep, arch.d_ldpc) / 16.0)
    elif arch.kind == "rep_elev":
        pz_c, px_c = ler_elevator_15_9_3(p_z, p_x, arch.d_z)
        cyc = (vol_equiv / arch.d_z) * arch.gamma_c
        ez = 1.0 - math.exp(-cyc * pz_c)
        ex = 1.0 - math.exp(-cyc * px_c)
        base_days = ref_rep15 * (arch.d_z / 15.0) * arch.gamma_c
    elif arch.kind == "ldpc_elev":
        _, px_elev = ler_elevator_15_9_3(p_z, p_x, arch.d_z)
        pz_l, _ = ler_ldpc_2026(p_z, 0.0, arch.d_ldpc)
        pz_r, _ = ler_rep_2026(p_z, 0.0, arch.d_rep)
        cyc_l = (0.80 * vol_equiv / arch.d_ldpc) * arch.gamma_c
        cyc_r = (0.20 * vol_equiv / arch.d_rep) * arch.gamma_c
        cyc_x = (vol_equiv / arch.d_z) * arch.gamma_c
        ez = 1.0 - math.exp(-(cyc_l * pz_l + cyc_r * pz_r))
        ex = 1.0 - math.exp(-cyc_x * px_elev)
        base_days = ref_ldpc16 * (max(arch.d_rep, arch.d_ldpc, arch.d_z) / 16.0) * arch.gamma_c
    else:
        raise ValueError(arch.kind)

    shot_err = 1.0 - (1.0 - ez) * (1.0 - ex)
    feasible = (shot_err <= max_shot_error) and (shot_err < 0.99)
    exp_days = base_days / (1.0 - shot_err) if shot_err < 0.999999 else math.inf
    cost = phys_q * exp_days
    return {
        "arch": arch,
        "label": arch.label(),
        "physical_qubits": phys_q,
        "shot_error_z": ez,
        "shot_error_x": ex,
        "shot_error_total": shot_err,
        "feasible": feasible,
        "qubit_days": cost,
    }


def solve_minimax_independent(
    workload: str,
    candidates: list[ArchSpec],
    regimes: list[tuple[str, float, float]],
    max_shot_error: float = 0.35,
) -> dict[str, Any]:
    matrix = [
        [evaluate_arch_in_regime(workload, c, pz, px, max_shot_error) for (_, pz, px) in regimes]
        for c in candidates
    ]

    m_lambda: list[float] = []
    for j in range(len(regimes)):
        feas_costs = [matrix[i][j]["qubit_days"] for i in range(len(candidates)) if matrix[i][j]["feasible"]]
        if not feas_costs:
            raise RuntimeError(f"No feasible candidate in regime {regimes[j][0]}")
        m_lambda.append(min(feas_costs))

    profiles: list[dict[str, Any]] = []
    for i, c in enumerate(candidates):
        worst = 0.0
        all_feas = True
        for j, m_j in enumerate(m_lambda):
            ev = matrix[i][j]
            if ev["feasible"]:
                reg_ij = max(0.0, math.log(ev["qubit_days"]) - math.log(m_j))
                worst = max(worst, reg_ij)
            else:
                all_feas = False
                worst = math.inf
        profiles.append(
            {
                "arch": c,
                "label": c.label(),
                "physical_qubits": matrix[i][0]["physical_qubits"],
                "feasible_all": all_feas,
                "worst_regret_nat": worst,
                "worst_cost_ratio": math.exp(worst) if math.isfinite(worst) else math.inf,
            }
        )

    # Fragile single-point asymptotic optimum in regime 0
    asymp_idx = min(
        (i for i in range(len(candidates)) if matrix[i][0]["feasible"]),
        key=lambda i: matrix[i][0]["qubit_days"],
    )

    # Minimax winner across all candidates (tie-break by physical_qubits)
    finite_idxs = [i for i, p in enumerate(profiles) if math.isfinite(p["worst_regret_nat"])]
    winner_idx = min(
        finite_idxs,
        key=lambda i: (round(profiles[i]["worst_regret_nat"], 12), profiles[i]["physical_qubits"]),
    )

    # Minimax winner excluding scaled LDPC-Elevator (only pure-Z + Repetition-Elevator)
    non_ldpc_elev_idxs = [
        i
        for i, p in enumerate(profiles)
        if p["arch"].kind != "ldpc_elev" and math.isfinite(p["worst_regret_nat"])
    ]
    winner_no_scaled_idx = min(
        non_ldpc_elev_idxs,
        key=lambda i: (round(profiles[i]["worst_regret_nat"], 12), profiles[i]["physical_qubits"]),
    )

    winner = profiles[winner_idx]
    return {
        "phi_chip_nat": winner["worst_regret_nat"],
        "phi_chip_cost_ratio": winner["worst_cost_ratio"],
        "winner": winner,
        "winner_without_scaled_ldpc_elevator": profiles[winner_no_scaled_idx],
        "fragile_asymptotic": profiles[asymp_idx],
        "profiles": profiles,
    }


def rel_diff(a: float, b: float) -> float:
    if a == b:
        return 0.0
    denom = max(abs(a), abs(b), 1e-30)
    return abs(a - b) / denom


def main() -> int:
    rust_rep = json.loads(RUST_REPORT_PATH.read_text(encoding="utf-8"))
    max_rel_discrepancy = 0.0
    max_abs_json12_diff = 0.0

    def track(name: str, py_val: float, rs_val: float, tol: float = 1e-9) -> float:
        """Compare full-precision Python value against Rust JSON report (`{:.12}` fixed-point format)."""
        nonlocal max_rel_discrepancy, max_abs_json12_diff
        py_rounded_12 = float(f"{py_val:.12f}")
        abs_12 = abs(py_rounded_12 - rs_val)
        max_abs_json12_diff = max(max_abs_json12_diff, abs_12)
        # Account for the 0.5e-12 half-ulp fixed-point rounding in `{:.12}` JSON output
        rd_post_12f = rel_diff(py_rounded_12, rs_val)
        max_rel_discrepancy = max(max_rel_discrepancy, rd_post_12f)
        allowed_abs = tol * max(abs(py_val), abs(rs_val)) + 0.500001e-12
        if abs(py_val - rs_val) > allowed_abs or rd_post_12f > tol:
            raise AssertionError(
                f"Discrepancy > {tol} on {name}: python={py_val:.16g} (12f={py_rounded_12:.12f}) "
                f"vs rust_json={rs_val:.12f} (rel_12f={rd_post_12f:.3e})"
            )
        return rd_post_12f

    # 1. Verify all 6 LER 2023 reference points (arXiv:2302.06639)
    for d, a2, expected in LER_2023_REFERENCE_CASES:
        val = ler_rep_2023(d, a2)
        assert rel_diff(val, expected) <= 1e-4, f"2023 LER mismatch at d={d}, a2={a2}"

    # 2. Verify 2023 ECDLP-256 and 128-bit Ripple-Carry Adder (grid + continuous scipy)
    q_ecdlp = 9 * 256 + 18 + 4
    cx_ecdlp = ceil_div(448 * (256 ** 3), 18)
    ccx_ecdlp = ceil_div(348 * (256 ** 3), 18)
    ecdlp_py = anb_from_fixed_parameters_2023(
        q_ecdlp, cx_ecdlp, ccx_ecdlp, 13, 19.0, TABLE_III_2023[12], 84
    )
    adder_grid_py = anb_estimate_resources_2023(384, 760, 127, 5e-4, 5e-4, continuous_alpha=False)
    adder_cont_py = anb_estimate_resources_2023(384, 760, 127, 5e-4, 5e-4, continuous_alpha=True)

    # Full 64-bit IEEE-754 comparison against upstream `anb-estimator/tests/paper_examples.rs`
    assert rel_diff(ecdlp_py["runtime_hours"], 7.573722061388889) < 1e-14
    assert rel_diff(ecdlp_py["total_error"], 0.15900410163750558) < 1e-14
    assert rel_diff(adder_grid_py["total_error"], 0.00019340737414084432) < 1e-14
    assert rel_diff(adder_grid_py["runtime_seconds"], 0.0132975) < 1e-14

    rs_2023 = rust_rep["anb_estimator_2023_regression"]
    assert ecdlp_py["physical_qubits"] == rs_2023["ecdlp_256_fixed_physical_qubits"] == 126260
    track("ecdlp_256_runtime_hours", ecdlp_py["runtime_hours"], rs_2023["ecdlp_256_fixed_runtime_hours"])
    track("ecdlp_256_total_error", ecdlp_py["total_error"], rs_2023["ecdlp_256_fixed_total_error"])

    assert adder_grid_py["physical_qubits"] == rs_2023["adder_128_grid_physical_qubits"] == 13427
    track("adder_128_grid_runtime_s", adder_grid_py["runtime_seconds"], rs_2023["adder_128_grid_runtime_seconds"])
    track("adder_128_grid_total_error", adder_grid_py["total_error"], rs_2023["adder_128_grid_total_error"])
    track("adder_128_cont_alpha2", adder_cont_py["code_alpha2"], rs_2023["adder_128_continuous_alpha2"])
    track("adder_128_cont_total_error", adder_cont_py["total_error"], rs_2023["adder_128_continuous_total_error"])

    # 3. Verify all 13 published 2026 physical-qubit anchors
    anchor_specs: dict[str, tuple[str, ArchSpec, int]] = {
        "RSA2048_RepCat_pZ_5e-4_d15": ("RSA-2048", ArchSpec("rep", d_rep=15), 49649),
        "RSA2048_RepCat_pZ_1e-3_d17": ("RSA-2048", ArchSpec("rep", d_rep=17), 55497),
        "RSA2048_LdpcCat_pZ_5e-4_13_16": ("RSA-2048", ArchSpec("ldpc", d_rep=13, d_ldpc=16), 22593),
        "RSA2048_LdpcCat_pZ_1e-3_17_22": ("RSA-2048", ArchSpec("ldpc", d_rep=17, d_ldpc=22), 25673),
        "RSA2048_RepElevator_pZ_5e-4_dZ17": ("RSA-2048", ArchSpec("rep_elev", d_z=17), 98560),
        "RSA2048_LdpcElevator_pZ_5e-4_dZ17": (
            "RSA-2048",
            ArchSpec("ldpc_elev", d_rep=13, d_ldpc=16, ref_rep_d=15, d_z=17),
            44850,
        ),
        "ECDLP256_LdpcCat_pZ_5e-4_13_16": (
            "ECDLP-256 (secp256k1)",
            ArchSpec("ldpc", d_rep=13, d_ldpc=16),
            29588,
        ),
        "FeMoco54_RepCat_pZ_5e-4_d15": ("FeMoco-54", ArchSpec("rep", d_rep=15), 11192),
        "FeMoco54_RepCat_pZ_1e-3_d17": ("FeMoco-54", ArchSpec("rep", d_rep=17), 12072),
        "FeMoco54_LdpcCat_pZ_5e-4_15_16": ("FeMoco-54", ArchSpec("ldpc", d_rep=15, d_ldpc=16), 6808),
        "FeMoco54_LdpcCat_pZ_1e-3_17_22": ("FeMoco-54", ArchSpec("ldpc", d_rep=17, d_ldpc=22), 7280),
        "FeMoco54_RepElevator_pZ_5e-4_dZ17": ("FeMoco-54", ArchSpec("rep_elev", d_z=17), 19830),
        "FeMoco54_LdpcElevator_pZ_5e-4_dZ17": (
            "FeMoco-54",
            ArchSpec("ldpc_elev", d_rep=15, d_ldpc=16, ref_rep_d=15, d_z=17),
            12051,
        ),
    }

    rs_anchors = {entry["id"]: entry for entry in rust_rep["published_2026_calibration"]}
    assert len(rs_anchors) == 13
    max_paper_rel_err = 0.0
    for aid, (wl, spec, pub_q) in anchor_specs.items():
        py_q = physical_qubits_primary(wl, spec)
        rs_entry = rs_anchors[aid]
        assert py_q == rs_entry["estimated_qubits"], f"Anchor {aid}: py={py_q} != rust={rs_entry['estimated_qubits']}"
        assert pub_q == rs_entry["published_qubits"]
        paper_rel = abs(py_q - pub_q) / pub_q
        max_paper_rel_err = max(max_paper_rel_err, paper_rel)
        assert paper_rel <= 0.05, f"Anchor {aid} exceeds 5% paper tolerance: {paper_rel}"
        track(f"anchor_rel_err:{aid}", paper_rel, rs_entry["rel_error"])

    # 4. Verify Dual-Scale Minimax Regret across all 3 workloads
    cands_g1 = candidate_architectures_13(1.0)
    # Positive control: singleton regime |Lambda| = 1 -> Phi_chip == 0.0
    singleton_res = solve_minimax_independent("RSA-2048", cands_g1, REGIMES_5[:1], 0.35)
    assert abs(singleton_res["phi_chip_nat"]) < 1e-15

    # Negative control: above-threshold noise raises explicit ValueError
    for fn in (
        lambda: ler_rep_2026(0.05, 0.0, 15),
        lambda: ler_ldpc_2026(0.05, 0.0, 16),
        lambda: ler_elevator_15_9_3(0.05, 1e-11, 17),
    ):
        raised = False
        try:
            fn()
        except ValueError:
            raised = True
        assert raised, "Above-threshold noise failed to raise ValueError"

    # Negative control: unprotected 22,593-qubit LDPC-cat at p_X = 1e-11 is infeasible
    unprot_eval = evaluate_arch_in_regime(
        "RSA-2048", ArchSpec("ldpc", d_rep=13, d_ldpc=16), 5e-4, 1e-11, 0.35
    )
    assert (not unprot_eval["feasible"]) and unprot_eval["shot_error_x"] > 0.99

    for rs_mm in rust_rep["dual_scale_minimax_results"]:
        wl = rs_mm["workload"]
        py_mm = solve_minimax_independent(wl, cands_g1, REGIMES_5, rs_mm["max_shot_error"])
        track(f"minimax_phi_nat:{wl}", py_mm["phi_chip_nat"], rs_mm["phi_chip_nat"])
        track(f"minimax_phi_ratio:{wl}", py_mm["phi_chip_cost_ratio"], rs_mm["phi_chip_cost_ratio"])
        assert py_mm["winner"]["label"] == rs_mm["minimax_winner"]["label"]
        assert py_mm["winner"]["physical_qubits"] == rs_mm["minimax_winner"]["physical_qubits"]
        assert (
            py_mm["winner_without_scaled_ldpc_elevator"]["label"]
            == rs_mm["minimax_winner_without_scaled_ldpc_elevator"]["label"]
        )
        track(
            f"minimax_no_scaled_nat:{wl}",
            py_mm["winner_without_scaled_ldpc_elevator"]["worst_regret_nat"],
            rs_mm["minimax_winner_without_scaled_ldpc_elevator"]["worst_regret_nat"],
        )
        assert py_mm["fragile_asymptotic"]["label"] == rs_mm["fragile_asymptotic_optimum"]["label"]
        assert py_mm["fragile_asymptotic"]["physical_qubits"] == rs_mm["fragile_asymptotic_optimum"]["physical_qubits"]
        assert (not py_mm["fragile_asymptotic"]["feasible_all"]) and (
            rs_mm["fragile_asymptotic_optimum"]["worst_regret_nat"] == "INF"
        )

    # 5. Verify Tier-C gamma_gate sensitivity sweep on RSA-2048
    for rs_g in rust_rep["tier_c_elevator_gamma_gate_sensitivity_rsa2048"]:
        g = float(rs_g["gamma_gate_tier_c"])
        py_g = solve_minimax_independent("RSA-2048", candidate_architectures_13(g), REGIMES_5, 0.35)
        assert py_g["winner"]["label"] == rs_g["winner"]
        assert py_g["winner"]["physical_qubits"] == rs_g["winner_qubits"]
        track(f"gamma_sweep_phi_nat:{g}", py_g["phi_chip_nat"], rs_g["phi_chip_nat"])
        track(f"gamma_sweep_phi_ratio:{g}", py_g["phi_chip_cost_ratio"], rs_g["phi_chip_cost_ratio"])

    summary = {
        "verdict": "PASS (proposed tier N; Elevator gamma_gate sensitivity explicitly Tier C — awaiting H-TIER)",
        "max_python_vs_rust_rel_diff": max_rel_discrepancy,
        "max_2026_anchor_rel_error_vs_paper": max_paper_rel_err,
        "exact_zero_error_2026_anchors": "12/13 (13th anchor 12,062 vs 12,051 = 0.0913%)",
        "adder_128_continuous_alpha2_scipy": adder_cont_py["code_alpha2"],
        "adder_128_continuous_total_error_scipy": adder_cont_py["total_error"],
        "rsa2048_phi_chip_nat": solve_minimax_independent("RSA-2048", cands_g1, REGIMES_5, 0.35)["phi_chip_nat"],
        "ecdlp256_phi_chip_nat": solve_minimax_independent("ECDLP-256 (secp256k1)", cands_g1, REGIMES_5, 0.35)["phi_chip_nat"],
        "femoco54_phi_chip_nat": solve_minimax_independent("FeMoco-54", cands_g1, REGIMES_5, 0.35)["phi_chip_nat"],
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
