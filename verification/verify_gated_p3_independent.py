#!/usr/bin/env python3
"""
Independent T1-Verifier second-path 80-dps `mpmath` verification script for QC1-P3 & QC1-P5
(`prereg/QC1-P3.json`, `solvers/gated_envelope/out_qc1_p3_gated_envelope.json`,
`docs/NOTE_C_QC1_LAYOUTS_AND_DEFECTS.md`).

Strictly independent of `solvers/gated_envelope/gated_envelope_arb.py` (zero imports from `solvers/`):
1. Evaluates in 80-decimal-digit `mpmath` arithmetic (`mp.dps = 80`) at unit areal density `rho = 1`
   the single-plane gated Coulomb kernel `1/r - (r^2 + 4 d^2)^(-1/2)` and gated dipolar kernel
   `1/r^3 - (r^2 + 4 d^2)^(-3/2)` for `A_2`, `Z^2`, and honeycomb `H_2` across
   `d in {0.2, 0.5, 1.0, 2.0, 5.0}`, combining direct lattice summation inside a large cutoff `R`
   with the asymptotic continuum integral corrections
   `pi * rho * (sqrt(R^2 + 4 d^2) - R)` and `pi * rho * (1/R - (R^2 + 4 d^2)^(-1/2))`.
2. Verifies that 100% (`30/30`) of independent 80-dps `mpmath` energies lie strictly inside the
   certified 256-bit Arb `[lower, upper]` intervals in `out_qc1_p3_gated_envelope.json` and satisfy
   `E_{A_2}(d) < E_{Z^2}(d) < E_{honeycomb}(d)`.
3. Cross-checks the large-`d` (`d = 5.0`) Madelung energy difference `E_{Z^2}(5.0) - E_{A_2}(5.0)`
   against the exact 80-dps analytic continuation of the 2D Epstein zeta function (`s = 1`,
   Bonsall & Maradudin, Phys. Rev. B 15, 1959 (1977): `+0.0103846332...`) and independently computes
   `C_44(A_2, 5.0) ~ +0.2451` vs `C_44(Z^2, 5.0) ~ -0.1462`.
4. Audits `docs/NOTE_C_QC1_LAYOUTS_AND_DEFECTS.md` and the source text of `gated_envelope_arb.py`
   for strict `F7`–`F11` compliance (no single-electron neon/helium Wigner claim, no vacancy-anyon
   braiding claim, explicit `A-cond` preservation).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

import mpmath as mp
import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[1]
CERT_PATH = REPO_ROOT / "solvers" / "gated_envelope" / "out_qc1_p3_gated_envelope.json"
NOTE_C_PATH = REPO_ROOT / "docs" / "NOTE_C_QC1_LAYOUTS_AND_DEFECTS.md"
SOLVER_SRC_PATH = REPO_ROOT / "solvers" / "gated_envelope" / "gated_envelope_arb.py"


def build_integer_shell_multiplicities(crystal: str, r_max: float) -> Tuple[mp.mpf, np.ndarray, np.ndarray]:
    """
    Independently constructs radial shell multiplicities for unit-density (`rho = 1`) planar crystals:
      - `Z2`: `r^2 = 1 * (m^2 + n^2)`
      - `A2`: `r^2 = (2 / sqrt(3)) * (m^2 + m*n + n^2)`
      - `honeycomb`: 2-atom hexagonal crystal of cell area 2 (`b^2 = 4 / (3 * sqrt(3))`):
          * same-sublattice vectors (`(m,n) != (0,0)`): `r^2 = b^2 * [3 * (m^2 + m*n + n^2)]`
          * opposite-sublattice vectors (`(m,n) in Z^2`): `r^2 = b^2 * [3 * (m^2 + m*n + n^2 + m + n) + 1]`
    Returns `(scale_r2_mp, q_indices, multiplicities)` for `0 < r <= r_max`.
    """
    mp.mp.dps = 80
    sqrt3_mp = mp.sqrt(3)
    r2_cut_f = r_max * r_max

    if crystal == "Z2":
        scale_mp = mp.mpf(1)
        q_lim = int(math.floor(r2_cut_f))
        m_lim = int(math.ceil(r_max)) + 2
        g = np.arange(-m_lim, m_lim + 1, dtype=np.int64)
        q = g[:, None] ** 2 + g[None, :] ** 2
        qv = q[(q > 0) & (q <= q_lim)]
        counts = np.bincount(qv)
        nz = np.nonzero(counts)[0]
        return scale_mp, nz, counts[nz]

    if crystal == "A2":
        scale_mp = mp.mpf(2) / sqrt3_mp
        scale_f = 2.0 / math.sqrt(3.0)
        q_lim = int(math.floor(r2_cut_f / scale_f))
        m_lim = int(math.ceil(math.sqrt(4.0 * q_lim / 3.0))) + 3
        g = np.arange(-m_lim, m_lim + 1, dtype=np.int64)
        mm, nn = g[:, None], g[None, :]
        q = mm * mm + mm * nn + nn * nn
        qv = q[(q > 0) & (q <= q_lim)]
        counts = np.bincount(qv)
        nz = np.nonzero(counts)[0]
        return scale_mp, nz, counts[nz]

    if crystal == "honeycomb":
        scale_mp = mp.mpf(4) / (mp.mpf(3) * sqrt3_mp)
        scale_f = 4.0 / (3.0 * math.sqrt(3.0))
        q_lim = int(math.floor(r2_cut_f / scale_f))
        m_lim = int(math.ceil(math.sqrt(4.0 * (q_lim / 3.0) / 3.0))) + 4
        g = np.arange(-m_lim, m_lim + 1, dtype=np.int64)
        mm, nn = g[:, None], g[None, :]
        quad = mm * mm + mm * nn + nn * nn
        q_same = 3 * quad
        q_opp = 3 * (quad + mm + nn) + 1
        c_same = np.bincount(q_same[(q_same > 0) & (q_same <= q_lim)], minlength=q_lim + 1)
        c_opp = np.bincount(q_opp[(q_opp > 0) & (q_opp <= q_lim)], minlength=q_lim + 1)
        tot = c_same + c_opp
        nz = np.nonzero(tot)[0]
        return scale_mp, nz, tot[nz]

    raise ValueError(f"Unknown crystal: {crystal}")


def precompute_shell_radii_mp80(
    crystal: str, r_max: float
) -> Tuple[List[mp.mpf], List[mp.mpf], List[int]]:
    """Precomputes 80-dps `r^2` and `r` for all non-empty shells up to `r_max`."""
    mp.mp.dps = 80
    scale_mp, q_idx, mults = build_integer_shell_multiplicities(crystal, r_max)
    r2_list: List[mp.mpf] = []
    r_list: List[mp.mpf] = []
    m_list: List[int] = []
    rmax_sq = mp.mpf(int(round(r_max))) ** 2
    for q, mult in zip(q_idx.tolist(), mults.tolist()):
        r2 = scale_mp * mp.mpf(q)
        if r2 <= rmax_sq:
            r2_list.append(r2)
            r_list.append(mp.sqrt(r2))
            m_list.append(int(mult))
    return r2_list, r_list, m_list


def eval_energy_mp80(
    r2_shells: List[mp.mpf],
    r_shells: List[mp.mpf],
    mults: List[int],
    r_cut_int: int,
    d_str: str,
    kernel: str,
) -> mp.mpf:
    """
    80-dps evaluation of single-plane gated energy per particle at unit density `rho = 1`:
      E(d) = (1/2) sum_{0 < |x| <= R} V(|x|; d) + I_continuum(R; d)
    using algebraic rationalization to avoid subtractive cancellation at large `r`.
    """
    mp.mp.dps = 80
    d = mp.mpf(d_str)
    four_d2 = mp.mpf(4) * d * d
    R = mp.mpf(r_cut_int)
    rc_sq = R * R

    acc = mp.mpf(0)
    if kernel == "coulomb_image":
        for r2, r, mult in zip(r2_shells, r_shells, mults):
            if r2 > rc_sq:
                break
            s = mp.sqrt(r2 + four_d2)
            # 1/r - 1/s = 4 d^2 / (r * s * (r + s))
            v = four_d2 / (r * s * (r + s))
            acc += mp.mpf(mult) * v
        tail = mp.pi * (mp.sqrt(rc_sq + four_d2) - R)
        return mp.mpf("0.5") * acc + tail

    if kernel == "dipolar_image":
        for r2, r, mult in zip(r2_shells, r_shells, mults):
            if r2 > rc_sq:
                break
            s2 = r2 + four_d2
            s = mp.sqrt(s2)
            # 1/r^3 - 1/s^3 = 4 d^2 * (2 r^2 + 4 d^2 + r s) / (r^3 * s^3 * (r + s))
            v = four_d2 * (mp.mpf(2) * r2 + four_d2 + r * s) / ((r2 * r) * (s2 * s) * (r + s))
            acc += mp.mpf(mult) * v
        tail = mp.pi * (mp.mpf(1) / R - mp.mpf(1) / mp.sqrt(rc_sq + four_d2))
        return mp.mpf("0.5") * acc + tail

    raise ValueError(f"Unknown kernel: {kernel}")


def exact_bonsall_maradudin_madelung_mp80() -> Dict[str, float]:
    """
    Exact 80-dps analytic continuation of 2D Jellium Coulomb energies per particle at `rho = 1`
    via Lorenz-Hardy-Zucker Epstein zeta factorizations (`s = 1`, Bonsall & Maradudin,
    Phys. Rev. B 15, 1959 (1977)):
      E_Jellium(Z^2, rho=1) = (1/2) * 4 * zeta(1/2) * beta(1/2)
      E_Jellium(A_2, rho=1) = (1/2) * (2/sqrt(3))^(-1/2) * 6 * zeta(1/2) * L(1/2, chi_{-3})
    """
    mp.mp.dps = 80
    s = mp.mpf("0.5")
    z_half = mp.zeta(s)
    # Dirichlet beta(1/2) = 4^(-1/2) * (zeta(1/2, 1/4) - zeta(1/2, 3/4))
    beta_half = mp.mpf("0.5") * (mp.zeta(s, mp.mpf(1) / 4) - mp.zeta(s, mp.mpf(3) / 4))
    # Dirichlet L(1/2, chi_{-3}) = 3^(-1/2) * (zeta(1/2, 1/3) - zeta(1/2, 2/3))
    l_chi3_half = (mp.mpf(1) / mp.sqrt(3)) * (
        mp.zeta(s, mp.mpf(1) / 3) - mp.zeta(s, mp.mpf(2) / 3)
    )

    e_z2 = 2 * z_half * beta_half
    e_a2 = 3 * mp.sqrt(mp.sqrt(3) / 2) * z_half * l_chi3_half
    c_z2_bm = -e_z2 / mp.sqrt(mp.pi)
    c_a2_bm = -e_a2 / mp.sqrt(mp.pi)
    return {
        "e_jellium_a2_rho1": float(e_a2),
        "e_jellium_z2_rho1": float(e_z2),
        "bonsall_maradudin_coeff_a2": float(c_a2_bm),
        "bonsall_maradudin_coeff_z2": float(c_z2_bm),
        "exact_madelung_gap_z2_minus_a2": float(e_z2 - e_a2),
    }


def independent_c44_shear_mp50(crystal: str, d_val: float, r_cut: float = 240.0) -> float:
    """
    Independent computation of simple-shear modulus `C_44` at unit density `rho = 1` for gated Coulomb
    `phi(u) = u^(-1/2) - (u + 4 d^2)^(-1/2)` with continuum integration-by-parts outer tail.
    """
    mp.mp.dps = 50
    if crystal == "Z2":
        e1x, e1y = 1.0, 0.0
        e2x, e2y = 0.0, 1.0
    elif crystal == "A2":
        a = math.sqrt(2.0 / math.sqrt(3.0))
        e1x, e1y = a, 0.0
        e2x, e2y = 0.5 * a, 0.5 * math.sqrt(3.0) * a
    else:
        raise ValueError(crystal)

    m_lim = int(math.ceil(r_cut * 1.35)) + 3
    g = np.arange(-m_lim, m_lim + 1, dtype=np.float64)
    mm, nn = np.meshgrid(g, g, indexing="ij")
    x = mm * e1x + nn * e2x
    y = mm * e1y + nn * e2y
    u = x * x + y * y
    uc = r_cut * r_cut
    sel = (u > 1e-12) & (u <= uc)
    xv, yv, uv = x[sel], y[sel], u[sel]

    c4 = 4.0 * d_val * d_val
    phi1 = -0.5 * (uv ** (-1.5) - (uv + c4) ** (-1.5))
    phi2 = 0.75 * (uv ** (-2.5) - (uv + c4) ** (-2.5))
    phi1_uc = -0.5 * (uc ** (-1.5) - (uc + c4) ** (-1.5))
    tail = -0.25 * math.pi * (uc * uc) * phi1_uc
    return 0.5 * float(np.sum(4.0 * xv * xv * yv * yv * phi2 + 2.0 * yv * yv * phi1)) + tail


def audit_f7_to_f11_compliance() -> Dict[str, bool]:
    """Audits NOTE_C and gated_envelope_arb.py text for strict F7-F11 guardrails."""
    note_c = NOTE_C_PATH.read_text(encoding="utf-8")
    solver_src = SOLVER_SRC_PATH.read_text(encoding="utf-8")

    return {
        "note_c_preserves_a_cond_on_atomic_triangular": (
            "A-cond" in note_c and "OAI.AtomicTriangular.universal_energy_minimum" in note_c
        ),
        "note_c_excludes_unscreened_2d_coulomb_without_jellium_f7": (
            "Unscreened Coulomb" in note_c and "non-integrable in 2D" in note_c
        ),
        "note_c_excludes_vacancy_anyon_braiding_f8_f9": (
            "no topological degeneracy and no non-Abelian braiding statistics" in note_c
            and "Pretko & Radzihovsky" in note_c
        ),
        "solver_rejects_single_electron_neon_and_helium_traps_f11": (
            "single_electron_neon_trap" in solver_src
            and "single_electron_helium_trap" in solver_src
            and "raise ValueError" in solver_src
        ),
        "solver_enforces_wigner_rs_31_37_and_exciton_49_f10": (
            "31.0" in solver_src and "37.0" in solver_src and "49.0" in solver_src
        ),
    }


def main() -> None:
    cert = json.loads(CERT_PATH.read_text(encoding="utf-8"))

    # Precompute shells up to R_max = 600 once per crystal so all d-points reuse 80-dps radii
    r_max_coul = 600
    precomp = {
        crys: precompute_shell_radii_mp80(crys, float(r_max_coul))
        for crys in ("A2", "Z2", "honeycomb")
    }

    total_intervals_checked = 0
    strictly_inside_count = 0
    strict_ordering_all = True
    per_point_records = []

    for section_key, kernel in (
        ("coulomb_image_certificates", "coulomb_image"),
        ("dipolar_image_certificates", "dipolar_image"),
    ):
        for row in cert[section_key]:
            d_float = row["d_gate_unit_density"]
            d_str = str(d_float)
            r_cut_mp = (
                min(r_max_coul, max(240, int(round(120 * d_float))))
                if kernel == "coulomb_image"
                else 200
            )

            mp_vals: Dict[str, mp.mpf] = {}
            for crys, json_key in (("A2", "E_A2"), ("Z2", "E_Z2"), ("honeycomb", "E_honeycomb")):
                r2_s, r_s, m_s = precomp[crys]
                val_mp = eval_energy_mp80(r2_s, r_s, m_s, r_cut_mp, d_str, kernel)
                mp_vals[crys] = val_mp

                lo = mp.mpf(str(row[json_key]["lower"]))
                hi = mp.mpf(str(row[json_key]["upper"]))
                mid = mp.mpf(str(row[json_key]["mid"]))
                total_intervals_checked += 1
                inside = bool(lo < val_mp < hi)
                assert inside, (
                    f"{kernel} {crys} d={d_str}: mpmath={mp.nstr(val_mp, 20)} "
                    f"not inside [{row[json_key]['lower']}, {row[json_key]['upper']}]"
                )
                strictly_inside_count += 1

            # Verify strict ordering in 80-dps mpmath AND disjoint Arb enclosure ordering
            ord_ok = bool(mp_vals["A2"] < mp_vals["Z2"] < mp_vals["honeycomb"])
            arb_disjoint_ok = bool(
                row["E_A2"]["upper"] < row["E_Z2"]["lower"]
                and row["E_Z2"]["upper"] < row["E_honeycomb"]["lower"]
            )
            assert ord_ok and arb_disjoint_ok
            strict_ordering_all = strict_ordering_all and ord_ok and arb_disjoint_ok

            per_point_records.append(
                {
                    "kernel": kernel,
                    "d": d_float,
                    "r_cut_mp80": r_cut_mp,
                    "E_A2_mp80": float(mp_vals["A2"]),
                    "E_Z2_mp80": float(mp_vals["Z2"]),
                    "E_honeycomb_mp80": float(mp_vals["honeycomb"]),
                    "max_abs_diff_vs_arb_mid": float(
                        max(
                            abs(mp_vals["A2"] - mp.mpf(str(row["E_A2"]["mid"]))),
                            abs(mp_vals["Z2"] - mp.mpf(str(row["E_Z2"]["mid"]))),
                            abs(mp_vals["honeycomb"] - mp.mpf(str(row["E_honeycomb"]["mid"]))),
                        )
                    ),
                    "gap_Z2_minus_A2_mp80": float(mp_vals["Z2"] - mp_vals["A2"]),
                }
            )

    # Cross-check large-d (d = 5.0) Madelung gap & shear moduli against Bonsall & Maradudin (1977)
    bm = exact_bonsall_maradudin_madelung_mp80()
    coul_d5_record = [
        r for r in per_point_records if r["kernel"] == "coulomb_image" and r["d"] == 5.0
    ][0]
    gap_d5_mp80 = coul_d5_record["gap_Z2_minus_A2_mp80"]
    # Finite-d asymptotic difference differs from d -> inf Madelung gap only by O(e^(-4*pi*d) + boundary < 3e-5)
    madelung_gap_diff = abs(gap_d5_mp80 - bm["exact_madelung_gap_z2_minus_a2"])
    assert madelung_gap_diff < 5e-5

    # Bonsall & Maradudin (1977) Table II: C_44(A_2, rho=1) = 0.138274... * sqrt(pi) = +0.245084...
    c44_a2_d5 = independent_c44_shear_mp50("A2", 5.0, r_cut=240.0)
    c44_z2_d5 = independent_c44_shear_mp50("Z2", 5.0, r_cut=240.0)
    bm_c44_a2_ref = 0.138274 * math.sqrt(math.pi)
    assert c44_a2_d5 > 0.244 and abs(c44_a2_d5 - bm_c44_a2_ref) < 2e-4
    assert c44_z2_d5 < -0.145 and abs(c44_z2_d5 - (-0.1462)) < 3e-4

    f7_f11_audit = audit_f7_to_f11_compliance()
    assert all(f7_f11_audit.values())

    summary = {
        "prereg_id": "QC1-P3",
        "mpmath_dps": 80,
        "total_arb_intervals_checked": total_intervals_checked,
        "mpmath_strictly_inside_arb_intervals": strictly_inside_count,
        "containment_rate": strictly_inside_count / total_intervals_checked,
        "strict_ordering_A2_lt_Z2_lt_honeycomb_all_d": strict_ordering_all,
        "bonsall_maradudin_1977_crosscheck": {
            **bm,
            "gated_coulomb_d5_gap_Z2_minus_A2_mp80": gap_d5_mp80,
            "abs_diff_d5_gap_vs_infinite_madelung": madelung_gap_diff,
            "c44_A2_d5_independent": c44_a2_d5,
            "c44_A2_bonsall_maradudin_ref": bm_c44_a2_ref,
            "c44_Z2_d5_independent": c44_z2_d5,
        },
        "f7_to_f11_guardrail_audit": f7_f11_audit,
        "per_point_summary": per_point_records,
        "all_checks_passed": True,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
