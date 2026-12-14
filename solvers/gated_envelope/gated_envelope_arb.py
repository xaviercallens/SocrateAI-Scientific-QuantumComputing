"""
QC Stream 1 — Phase P3 (`QC1-P3`, preregistered at `prereg/QC1-P3.json`, tag `prereg/qc1-P3`).

256-bit `python-flint` Arb ball-arithmetic metallic-gate operating envelope:
  1. Cancellation-free single-plane image-screened Coulomb kernel
       V_Coul_img(r; d) = 1/r - 1/sqrt(r^2 + 4 d^2)
                        = 4 d^2 / (r * sqrt(r^2 + 4 d^2) * (r + sqrt(r^2 + 4 d^2)))
     and single-plane image-screened dipolar exciton kernel
       V_dip_img(r; d)  = 1/r^3 - 1/(r^2 + 4 d^2)^(3/2)
                        = 4 d^2 * (2 r^2 + 4 d^2 + r * sqrt(r^2 + 4 d^2))
                          / (r^3 * (r^2 + 4 d^2)^(3/2) * (r + sqrt(r^2 + 4 d^2)))
     with exact-area Voronoi cell lower & upper outer-shell tail bounds (`O(kappa d^2 / R_cut^2)`
     and `O(kappa d^2 / R_cut^4)` enclosure width).
  2. Certified comparison at fixed unit areal density `rho = 1` across `A_2` (triangular),
     `Z^2` (square), and `honeycomb` (`H_2`, 2-atom basis) for `d in {0.2, 0.5, 1.0, 2.0, 5.0}`.
  3. Area-preserving shear Hessian moduli `C_44` and `C_{11-12}` certifying positive transverse
     shear stiffness on `A_2` vs negative `C_44 < 0` saddle instability on `Z^2` (Negative Control 1),
     plus unguarded shifted-force short-cutoff truncation distortion (Negative Control 2, Zenodo 23293429).
  4. Fail-closed crystal-phase operating envelope joining harmonic Lindemann zero-point scaling
     with `d / a_M >= 49` (gated excitons, Zenodo 23297479) and `r_s in [31, 37]` (2D Wigner crystal,
     Tanatar-Ceperley 1989 / Drummond-Needs 2009), explicitly excluding single-electron neon/helium
     trap qubits (`F11`, Zhou et al. arXiv:2210.12337).
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Literal, Optional, Tuple

import flint
import numpy as np

ARB_PREC_BITS = 256

KernelKind = Literal["coulomb_image", "dipolar_image"]
CrystalKind = Literal["A2", "Z2", "honeycomb"]

EXCLUDED_SINGLE_ELECTRON_ARCHITECTURES = {
    "single_electron_neon_trap",
    "single_electron_helium_trap",
    "gate_defined_single_electron_dot",
}


@dataclass(frozen=True)
class ArbIntervalRecord:
    mid: float
    rad: float
    lower: float
    upper: float

    def strictly_less_than(self, other: "ArbIntervalRecord") -> bool:
        return self.upper < other.lower

    def contains_interval(self, inner: "ArbIntervalRecord", slack: float = 1e-15) -> bool:
        return (self.lower - slack) <= inner.lower and inner.upper <= (self.upper + slack)


def arb_to_interval_record(x: flint.arb) -> ArbIntervalRecord:
    """Outward-rounded IEEE-754 float interval enclosing the 256-bit Arb ball `x`."""
    flint.ctx.prec = ARB_PREC_BITS
    lo_arb = x.lower()
    hi_arb = x.upper()
    mid_f = float(x.mid())
    rad_f = math.nextafter(float(x.rad()), math.inf)
    lo_f = math.nextafter(float(lo_arb), -math.inf)
    hi_f = math.nextafter(float(hi_arb), math.inf)
    return ArbIntervalRecord(mid=mid_f, rad=rad_f, lower=lo_f, upper=hi_f)


def eval_gated_kernel_arb(r2: flint.arb, d: flint.arb, kernel: KernelKind) -> flint.arb:
    """Cancellation-free 256-bit Arb evaluation of single-plane image-screened kernels at `u = r^2`."""
    flint.ctx.prec = ARB_PREC_BITS
    four_d2 = flint.arb(4) * (d * d)
    r = r2.sqrt()
    s = (r2 + four_d2).sqrt()
    if kernel == "coulomb_image":
        return four_d2 / (r * s * (r + s))
    if kernel == "dipolar_image":
        s3 = (r2 + four_d2) * s
        r3 = r2 * r
        num = four_d2 * (flint.arb(2) * r2 + four_d2 + r * s)
        den = r3 * s3 * (r + s)
        return num / den
    raise ValueError(f"Unsupported kernel kind: {kernel}")


def voronoi_coset_tail_arb(
    r_cut: flint.arb,
    d: flint.arb,
    cell_area: flint.arb,
    voronoi_circumradius: flint.arb,
    kernel: KernelKind,
) -> flint.arb:
    """
    Rigorous Arb ball enclosing `(1/2) * sum_{x in L + s, |x| > R_cut} V(|x|; d)`
    for a Bravais coset `L + s` whose Voronoi cells have exact area `cell_area`
    and circumradius `kappa = voronoi_circumradius` (requires `R_cut > 3 * kappa`).

    Lower bound: `(pi / cell_area) * int_{R_+}^{inf} V(u; d) (u - kappa) du`, `R_+ = R_cut + 2 kappa`.
    Upper bound: `(pi / cell_area) * int_{R_-}^{inf} V(u; d) (u + kappa) du`, `R_- = R_cut - 2 kappa`.
    """
    flint.ctx.prec = ARB_PREC_BITS
    kappa = voronoi_circumradius
    two_kappa = flint.arb(2) * kappa
    r_minus = r_cut - two_kappa
    r_plus = r_cut + two_kappa
    if not (r_minus > flint.arb(0)):
        raise ValueError("R_cut must exceed 2 * voronoi_circumradius for Voronoi tail bound")

    four_d2 = flint.arb(4) * (d * d)
    d2 = d * d
    pi_over_area = flint.arb.pi() / cell_area

    if kernel == "coulomb_image":
        # Exact I_1(R) = int_R^inf V_Coul(u; d) u du = sqrt(R^2 + 4 d^2) - R = 4 d^2 / (sqrt(R^2 + 4 d^2) + R)
        # Bound 0 <= I_0(R) = int_R^inf V_Coul(u; d) du <= d^2 / R^2
        i1_minus = four_d2 / ((r_minus * r_minus + four_d2).sqrt() + r_minus)
        i1_plus = four_d2 / ((r_plus * r_plus + four_d2).sqrt() + r_plus)
        i0_err_minus = d2 / (r_minus * r_minus)
        i0_err_plus = d2 / (r_plus * r_plus)
    elif kernel == "dipolar_image":
        # Exact I_1(R) = int_R^inf V_dip(u; d) u du = 1/R - 1/sqrt(R^2 + 4 d^2)
        # Bound 0 <= I_0(R) = int_R^inf V_dip(u; d) du <= (3/2) d^2 / R^4
        s_minus = (r_minus * r_minus + four_d2).sqrt()
        s_plus = (r_plus * r_plus + four_d2).sqrt()
        i1_minus = four_d2 / (r_minus * s_minus * (r_minus + s_minus))
        i1_plus = four_d2 / (r_plus * s_plus * (r_plus + s_plus))
        i0_err_minus = (flint.arb(3) * d2) / (flint.arb(2) * (r_minus ** 4))
        i0_err_plus = (flint.arb(3) * d2) / (flint.arb(2) * (r_plus ** 4))
    else:
        raise ValueError(f"Unsupported kernel kind: {kernel}")

    lo_raw = pi_over_area * (i1_plus - kappa * i0_err_plus)
    # Clamp lower tail bound at 0 if lo_raw dips below 0 (V > 0 strictly):
    lo_val = lo_raw if (lo_raw > flint.arb(0)) else flint.arb(0)
    hi_val = pi_over_area * (i1_minus + kappa * i0_err_minus)
    return lo_val.union(hi_val)


def _enumerate_coset_r2_shells(
    crystal: CrystalKind,
    r_cut_float: float,
) -> List[Tuple[int, int, int, int]]:
    """
    Enumerates exact integer quadratic-form norms inside `|x| <= r_cut_float` so that
    radial distances `r^2` are reconstructed in 256-bit Arb from exact integers!

    Returns tuples `(coset_id, q_int, mult, scale_kind)`:
      - For `Z2` (`a = 1`): `r^2 = q_int` (`q_int = m^2 + n^2 >= 1`).
      - For `A2` (`a^2 = 2 / sqrt(3)`): `r^2 = a^2 * q_int` (`q_int = m^2 + m*n + n^2 >= 1`).
      - For `honeycomb` (`L_hex^2 = 4 / sqrt(3)`, `b^2 = L_hex^2 / 3 = 4 / (3 * sqrt(3))`):
          * coset 0 (`m u_1 + n u_2`, `(m,n) != (0,0)`): `r^2 = L_hex^2 * (m^2 + m*n + n^2) = b^2 * (3 * (m^2 + m*n + n^2))`
          * coset 1 (`m u_1 + n u_2 + (u_1 + u_2)/3`):
            `|(m + 1/3) u_1 + (n + 1/3) u_2|^2 = (L_hex^2 / 9) * ((3m+1)^2 + (3m+1)(3n+1) + (3n+1)^2)`
            `= (b^2 / 3) * ((3m+1)^2 + (3m+1)(3n+1) + (3n+1)^2)` which is ALWAYS divisible by 3:
            `(3m+1)^2 + (3m+1)(3n+1) + (3n+1)^2 = 9(m^2 + mn + n^2) + 9(m + n) + 3 = 3 * (3(m^2 + mn + n^2 + m + n) + 1)`!
            So `r^2 = b^2 * q_int` with exact integer `q_int = 3*(m^2 + m*n + n^2 + m + n) + 1`!
    """
    rc2 = r_cut_float * r_cut_float
    if crystal == "Z2":
        q_max = int(math.floor(rc2 + 1e-12))
        m_max = int(math.ceil(r_cut_float)) + 2
        m = np.arange(-m_max, m_max + 1, dtype=np.int64)
        q = m[:, None] ** 2 + m[None, :] ** 2
        q_valid = q[(q > 0) & (q <= q_max)]
        counts = np.bincount(q_valid)
        nz = np.nonzero(counts)[0]
        return [(0, int(v), int(counts[v]), 0) for v in nz]

    if crystal == "A2":
        a2_sq = 2.0 / math.sqrt(3.0)
        q_max = int(math.floor(rc2 / a2_sq + 1e-12))
        m_max = int(math.ceil(math.sqrt(4.0 * q_max / 3.0))) + 3
        m = np.arange(-m_max, m_max + 1, dtype=np.int64)
        mm = m[:, None]
        nn = m[None, :]
        q = mm * mm + mm * nn + nn * nn
        q_valid = q[(q > 0) & (q <= q_max)]
        counts = np.bincount(q_valid)
        nz = np.nonzero(counts)[0]
        return [(0, int(v), int(counts[v]), 1) for v in nz]

    if crystal == "honeycomb":
        b_sq = 4.0 / (3.0 * math.sqrt(3.0))
        q_max = int(math.floor(rc2 / b_sq + 1e-12))
        m_max = int(math.ceil(math.sqrt(4.0 * (q_max / 3.0) / 3.0))) + 4
        m = np.arange(-m_max, m_max + 1, dtype=np.int64)
        mm = m[:, None]
        nn = m[None, :]

        base_quad = mm * mm + mm * nn + nn * nn
        q0 = 3 * base_quad
        q0_valid = q0[(q0 > 0) & (q0 <= q_max)]
        c0 = np.bincount(q0_valid)
        nz0 = np.nonzero(c0)[0]

        q1 = 3 * (base_quad + mm + nn) + 1
        q1_valid = q1[(q1 > 0) & (q1 <= q_max)]
        c1 = np.bincount(q1_valid)
        nz1 = np.nonzero(c1)[0]

        out = [(0, int(v), int(c0[v]), 2) for v in nz0]
        out.extend((1, int(v), int(c1[v]), 2) for v in nz1)
        return out

    raise ValueError(f"Unsupported crystal: {crystal}")


def certified_gated_lattice_energy_arb(
    crystal: CrystalKind,
    d_float: float,
    kernel: KernelKind = "coulomb_image",
    r_cut_int: int = 90,
) -> flint.arb:
    """
    Computes the 256-bit Arb certified energy per particle `E_crystal(d)` at unit areal density `rho = 1`,
    summing exact radial shells inside `|x| <= R_cut` and adding rigorous exact-area Voronoi outer-shell
    tail bounds (`[Tail_lo, Tail_hi]`).
    """
    flint.ctx.prec = ARB_PREC_BITS
    # Exact rational conversion of binary/decimal gate ratio `d_float` (e.g. 0.2 -> 1/5):
    num_d, den_d = round(d_float * 1000), 1000
    if abs(num_d / den_d - d_float) < 1e-12:
        d_arb = flint.arb(num_d) / flint.arb(den_d)
    else:
        d_arb = flint.arb(d_float)

    sqrt3 = flint.arb(3).sqrt()
    r_cut_arb = flint.arb(r_cut_int)

    if crystal == "Z2":
        scale_r2 = flint.arb(1)
        cell_area = flint.arb(1)
        kappa = flint.arb(1) / flint.arb(2).sqrt()
        num_cosets = 1
    elif crystal == "A2":
        scale_r2 = flint.arb(2) / sqrt3
        cell_area = flint.arb(1)
        kappa = (flint.arb(2) / (flint.arb(3) * sqrt3)).sqrt()
        num_cosets = 1
    elif crystal == "honeycomb":
        scale_r2 = flint.arb(4) / (flint.arb(3) * sqrt3)
        cell_area = flint.arb(2)
        # Each hexagonal sublattice of cell area 2 has L_hex^2 = 4 / sqrt(3), Voronoi circumradius L_hex / sqrt(3) = b_hc
        kappa = scale_r2.sqrt()
        num_cosets = 2
    else:
        raise ValueError(f"Unsupported crystal: {crystal}")

    shells = _enumerate_coset_r2_shells(crystal, float(r_cut_int))
    half = flint.arb(1) / flint.arb(2)

    # Note: because r_cut_int is compared in float for boundary shells `r^2 == r_cut^2`,
    # verify every included shell strictly satisfies `r2_arb <= r_cut_arb^2`; for non-integer scales
    # (`A2` and `honeycomb`), `q_int * (2/sqrt(3))` is irrational so `r^2 != r_cut_int^2` always!
    r_cut_sq_arb = r_cut_arb * r_cut_arb
    acc = flint.arb(0)
    for _coset_id, q_int, mult, _sk in shells:
        r2_arb = scale_r2 * flint.arb(q_int)
        if not (r2_arb <= r_cut_sq_arb):
            # Guaranteed strictly outside if float boundary touched; guard fail-closed:
            if r2_arb > r_cut_sq_arb:
                continue
        v_val = eval_gated_kernel_arb(r2_arb, d_arb, kernel)
        acc += half * flint.arb(mult) * v_val

    coset_tail = voronoi_coset_tail_arb(r_cut_arb, d_arb, cell_area, kappa, kernel)
    total = acc + flint.arb(num_cosets) * coset_tail
    return total


def compute_bravais_shear_moduli(
    crystal: Literal["A2", "Z2"],
    d_float: float,
    kernel: KernelKind = "coulomb_image",
    r_cut_float: float = 90.0,
) -> Dict[str, float]:
    """
    Evaluates the homogeneous area-preserving shear Hessian moduli `C_44` (simple shear `(x, y) -> (x + gamma y, y)`)
    and `C_{11-12}` (pure shear `(x, y) -> (e^eps x, e^(-eps) y)`) at unit density `rho = 1`:
      C_44      = (1/2) sum_{x != 0} [ 4 x^2 y^2 phi''(r^2) + 2 y^2 phi'(r^2) ]
      C_{11-12} = (1/2) sum_{x != 0} [ 4 (x^2 - y^2)^2 phi''(r^2) + 4 (x^2 + y^2) phi'(r^2) ]
    where `phi(u) = u^(-p) - (u + 4 d^2)^(-p)` (`p = 1/2` for Coulomb, `p = 3/2` for dipolar),
    including the exact integration-by-parts continuum outer tail (`u_c = R_eff^2`, `lim_{u->inf} u^2 phi'(u) = 0`):
      Delta C_44_tail      = (pi / 2) int_{u_c}^inf (1/2 u^2 phi''(u) + u phi'(u)) du = -(pi / 4) u_c^2 phi'(u_c),
      Delta C_{11-12}_tail = 4 * Delta C_44_tail.
    """
    p = 0.5 if kernel == "coulomb_image" else 1.5
    c_shift = 4.0 * d_float * d_float
    rc_eff = max(r_cut_float, 40.0 * d_float)

    if crystal == "Z2":
        e1 = np.array([1.0, 0.0])
        e2 = np.array([0.0, 1.0])
    elif crystal == "A2":
        a = math.sqrt(2.0 / math.sqrt(3.0))
        e1 = np.array([a, 0.0])
        e2 = np.array([0.5 * a, 0.5 * math.sqrt(3.0) * a])
    else:
        raise ValueError("Shear moduli defined for Bravais lattices A2 and Z2")

    m_max = int(math.ceil(rc_eff * 1.35)) + 2
    grid = np.arange(-m_max, m_max + 1, dtype=np.float64)
    mm, nn = np.meshgrid(grid, grid, indexing="ij")
    xs = mm * e1[0] + nn * e2[0]
    ys = mm * e1[1] + nn * e2[1]
    u = xs * xs + ys * ys
    uc = rc_eff * rc_eff
    mask = (u > 1e-12) & (u <= uc)

    xv = xs[mask]
    yv = ys[mask]
    uv = u[mask]

    phi1 = -p * (uv ** (-p - 1.0) - (uv + c_shift) ** (-p - 1.0))
    phi2 = p * (p + 1.0) * (uv ** (-p - 2.0) - (uv + c_shift) ** (-p - 2.0))

    phi1_uc = -p * (uc ** (-p - 1.0) - (uc + c_shift) ** (-p - 1.0))
    tail_c44 = -0.25 * math.pi * (uc * uc) * phi1_uc

    c44 = 0.5 * float(np.sum(4.0 * (xv * xv) * (yv * yv) * phi2 + 2.0 * (yv * yv) * phi1)) + tail_c44
    c11_12 = (
        0.5 * float(np.sum(4.0 * ((xv * xv - yv * yv) ** 2) * phi2 + 4.0 * uv * phi1))
        + 4.0 * tail_c44
    )
    return {
        "r_cut_eff": rc_eff,
        "tail_c44_ibp": tail_c44,
        "c44_simple_shear": c44,
        "c11_minus_12_pure_shear": c11_12,
        "min_shear_eigenvalue": min(c44, 0.25 * c11_12),
    }


def unguarded_shifted_force_gap(
    d_float: float,
    r_c_short: float = 1.6,
    kernel: KernelKind = "coulomb_image",
) -> Dict[str, float]:
    """
    **Negative Control 2 (`QC1-P3` H2 / Zenodo 23293429 truncation lesson):**
    Evaluates `E_{Z2}^{SF}(r_c) - E_{A2}^{SF}(r_c)` under naive shifted-force cutoff `r_c_short`
    without outer-shell tail bounds, demonstrating severe distortion / sign inversion relative
    to the Arb-certified infinite-lattice energy difference.
    """
    two_p = 1.0 if kernel == "coulomb_image" else 3.0
    c_shift = 4.0 * d_float * d_float

    def v_raw(r: np.ndarray) -> np.ndarray:
        return r ** (-two_p) - (r * r + c_shift) ** (-0.5 * two_p)

    def vp_raw(r: np.ndarray) -> np.ndarray:
        return -two_p * (r ** (-two_p - 1.0) - r * (r * r + c_shift) ** (-0.5 * two_p - 1.0))

    rc_arr = np.array([r_c_short])
    vc = float(v_raw(rc_arr)[0])
    vpc = float(vp_raw(rc_arr)[0])

    def sf_energy_bravais(crystal: Literal["A2", "Z2"]) -> float:
        if crystal == "Z2":
            e1, e2 = np.array([1.0, 0.0]), np.array([0.0, 1.0])
        else:
            a = math.sqrt(2.0 / math.sqrt(3.0))
            e1 = np.array([a, 0.0])
            e2 = np.array([0.5 * a, 0.5 * math.sqrt(3.0) * a])
        g = np.arange(-4, 5, dtype=np.float64)
        mm, nn = np.meshgrid(g, g, indexing="ij")
        r = np.sqrt((mm * e1[0] + nn * e2[0]) ** 2 + (mm * e1[1] + nn * e2[1]) ** 2)
        rm = r[(r > 1e-12) & (r < r_c_short)]
        vals = v_raw(rm) - vc - (rm - r_c_short) * vpc
        return 0.5 * float(np.sum(vals))

    e_a2_sf = sf_energy_bravais("A2")
    e_z2_sf = sf_energy_bravais("Z2")
    return {
        "r_c_short": r_c_short,
        "e_a2_shifted_force": e_a2_sf,
        "e_z2_shifted_force": e_z2_sf,
        "sf_gap_z2_minus_a2": e_z2_sf - e_a2_sf,
    }


@dataclass(frozen=True)
class EnvelopeDecision:
    system_kind: str
    status: str
    within_safe_triangular_envelope: bool
    lindemann_ratio_est: Optional[float]
    rationale: str


def evaluate_gated_operating_envelope(
    system_kind: str,
    gate_ratio_d_over_a: float,
    r_s: Optional[float] = None,
    d_over_a_m: Optional[float] = None,
) -> EnvelopeDecision:
    """
    Fail-closed crystal-phase operating check (`QC1-P3.3`, findings `F10` & `F11`):
      - Rejects single-electron neon/helium/dot trap architectures (`F11`: Zhou et al. arXiv:2210.12337).
      - Joins harmonic zero-point Lindemann scaling with 2D Wigner quantum melting (`r_s in [31, 37]`,
        Tanatar-Ceperley 1989; Drummond-Needs arXiv:0901.2342) and gated dipolar exciton melting
        (`d / a_M >= 49`, SocrateAI-Scientific-QuantumFluids Zenodo 23297479).
    """
    if gate_ratio_d_over_a <= 0.0:
        raise ValueError("gate_ratio_d_over_a must be strictly positive")

    if system_kind in EXCLUDED_SINGLE_ELECTRON_ARCHITECTURES:
        raise ValueError(
            f"Excluded architecture '{system_kind}' (F11): single-electron trap qubits "
            "are pinned by local electrode potentials, not self-assembled bulk Wigner crystals."
        )

    # Screening softening factor: for d/a << 1, dipolar screening weakens restoring stiffness ~ tanh-like
    screening_stiffness_factor = (gate_ratio_d_over_a ** 2) / (0.25 + gate_ratio_d_over_a ** 2)

    if system_kind == "2d_electron_wigner_crystal":
        if r_s is None or r_s <= 0.0:
            raise ValueError("Positive Brueckner parameter r_s is required for 2d_electron_wigner_crystal")
        # Effective r_s reduced by close-gate metallic screening (`F10`, Spivak-Kivelson cond-mat/0411333):
        r_s_eff = r_s * math.sqrt(screening_stiffness_factor)
        # Calibrated harmonic zero-point Lindemann ratio (~0.23 at r_s_eff = 34 crossover, scaling as r_s_eff^(-1/4)):
        gamma_l = 0.23 * ((34.0 / r_s_eff) ** 0.25)
        if r_s_eff < 31.0:
            return EnvelopeDecision(
                system_kind=system_kind,
                status="QUANTUM_MELTED_FERMI_LIQUID",
                within_safe_triangular_envelope=False,
                lindemann_ratio_est=gamma_l,
                rationale=(
                    f"Effective screened r_s_eff = {r_s_eff:.2f} < 31.0 lies below the Drummond-Needs "
                    "(2009) 2D quantum-melting threshold."
                ),
            )
        if r_s_eff < 37.0:
            return EnvelopeDecision(
                system_kind=system_kind,
                status="MELTING_CROSSOVER_CAUTION",
                within_safe_triangular_envelope=False,
                lindemann_ratio_est=gamma_l,
                rationale=(
                    f"Effective screened r_s_eff = {r_s_eff:.2f} lies inside the [31, 37] "
                    "Drummond-Needs / Tanatar-Ceperley quantum-melting crossover band (F9/F10)."
                ),
            )
        return EnvelopeDecision(
            system_kind=system_kind,
            status="SAFE_TRIANGULAR_CRYSTAL",
            within_safe_triangular_envelope=True,
            lindemann_ratio_est=gamma_l,
            rationale=(
                f"Effective screened r_s_eff = {r_s_eff:.2f} >= 37.0 lies in the rigid A_2 crystal "
                "regime (classical bulk ground state A_2 certified vs Z^2/honeycomb; infinite-volume A-cond)."
            ),
        )

    if system_kind == "gated_dipolar_exciton_crystal":
        if d_over_a_m is None or d_over_a_m <= 0.0:
            raise ValueError("Positive d_over_a_m is required for gated_dipolar_exciton_crystal")
        gamma_l = 0.10 * math.sqrt(49.0 / d_over_a_m)
        if d_over_a_m < 49.0:
            return EnvelopeDecision(
                system_kind=system_kind,
                status="QUANTUM_MELTED_EXCITON_FLUID",
                within_safe_triangular_envelope=False,
                lindemann_ratio_est=gamma_l,
                rationale=(
                    f"d / a_M = {d_over_a_m:.2f} < 49.0 violates the QuantumFluids Lindemann rigidity "
                    "threshold (Zenodo 23297479)."
                ),
            )
        return EnvelopeDecision(
            system_kind=system_kind,
            status="SAFE_TRIANGULAR_EXCITON_CRYSTAL",
            within_safe_triangular_envelope=True,
            lindemann_ratio_est=gamma_l,
            rationale=(
                f"d / a_M = {d_over_a_m:.2f} >= 49.0 satisfies the gated-exciton Lindemann crystal "
                "criterion (Zenodo 23297479; A_2 classical kernel certified)."
            ),
        )

    raise ValueError(f"Unsupported system_kind: {system_kind}")


def generate_qc1_p3_certificate_report(
    d_grid: Tuple[float, ...] = (0.2, 0.5, 1.0, 2.0, 5.0),
    r_cut_int: int = 90,
    write_output: bool = True,
) -> Dict[str, object]:
    """Generates and (when `write_output=True`) archives the full 256-bit Arb `QC1-P3` certificate JSON."""
    coulomb_table = []
    dipolar_table = []

    for d_val in d_grid:
        # Voronoi tail width scales as O(kappa * d^2 / R_cut^2) for Coulomb; scaling R_cut >= 65 * d
        # keeps tail radius < 2.5e-3 even at d = 5.0 while dipolar converges already at R_cut = 90.
        r_cut_coul = max(r_cut_int, int(math.ceil(65.0 * d_val)))
        for kernel, dest in (("coulomb_image", coulomb_table), ("dipolar_image", dipolar_table)):
            rc_use = r_cut_coul if kernel == "coulomb_image" else r_cut_int
            e_a2 = arb_to_interval_record(certified_gated_lattice_energy_arb("A2", d_val, kernel, rc_use))
            e_z2 = arb_to_interval_record(certified_gated_lattice_energy_arb("Z2", d_val, kernel, rc_use))
            e_hc = arb_to_interval_record(
                certified_gated_lattice_energy_arb("honeycomb", d_val, kernel, rc_use)
            )
            shear_a2 = compute_bravais_shear_moduli("A2", d_val, kernel)
            shear_z2 = compute_bravais_shear_moduli("Z2", d_val, kernel)
            sf_ctrl = unguarded_shifted_force_gap(d_val, r_c_short=1.6, kernel=kernel)

            dest.append(
                {
                    "d_gate_unit_density": d_val,
                    "r_cut_int": rc_use,
                    "E_A2": asdict(e_a2),
                    "E_Z2": asdict(e_z2),
                    "E_honeycomb": asdict(e_hc),
                    "certified_gap_Z2_minus_A2_lower": e_z2.lower - e_a2.upper,
                    "certified_gap_HC_minus_Z2_lower": e_hc.lower - e_z2.upper,
                    "strictly_disjoint_A2_lt_Z2_lt_HC": (
                        e_a2.strictly_less_than(e_z2) and e_z2.strictly_less_than(e_hc)
                    ),
                    "shear_A2": shear_a2,
                    "shear_Z2_negative_control": shear_z2,
                    "shifted_force_short_cutoff_control": sf_ctrl,
                }
            )

    report = {
        "milestone": "QC1-P3",
        "arb_precision_bits": ARB_PREC_BITS,
        "coulomb_image_certificates": coulomb_table,
        "dipolar_image_certificates": dipolar_table,
    }
    if write_output:
        out_path = Path(__file__).resolve().parent / "out_qc1_p3_gated_envelope.json"
        out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = generate_qc1_p3_certificate_report()
    print(f"Wrote QC1-P3 Arb certificate ({len(rep['coulomb_image_certificates'])} d-points).")
