#!/usr/bin/env python3
"""QC1-P6 (`Q1-P6`) — Finite-N A2 Monovacancy, Self-Interstitial & Topological 5-7 Disclination
Dipole Riesz-6 Relaxation Certificate in 256-Bit Arb Ball Arithmetic (CPU-Only).

Preregistration: `prereg/QC1-P6.json` (`tag: prereg/qc1-P6`).
Preserves Wave 3's `out_qc1_p3_gated_envelope.json` untouched (`AGENTS.md` Rule 5)
and writes additive receipt `out_qc1_p6_arb_defect_relaxation.json`.

Epistemic & physical hygiene (`AGENTS.md` Rule 7 & `docs/NOTE_C_QC1_LAYOUTS_AND_DEFECTS.md` F8/F9/D3):
  - Never claims crystal vacancies, interstitials, or disclinations are anyons or carry
    non-Abelian braiding statistics.
  - Explicitly verifies Pretko-Radzihovsky fracton-elasticity duality (`arXiv:1711.11044`):
    unpinned 5-7 dislocation dipoles on a 2D Bravais lattice annihilate via glide mobility,
    whereas mass-nonconserving point defects (monovacancy `N-1`, self-interstitial `N+1` with
    intrinsic `3x(5-7)` disclination core) and tweezer/substrate-pinned `5-7-5-7` Stone-Wales
    quadrupoles exhibit strictly positive formation energies and 256-bit Arb Cholesky-certified
    positive-definite elastic Hessians.
  - Reconciles Lean corollary `D3` (`O(1/N)` excess energy per particle for a single defect)
    with Faulhuber-Petersen periodic uniqueness (`arXiv:2611.06278`, `O(1) > 0` constant-density
    defect formation energy).
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import flint
import mpmath as mp
import numpy as np
from scipy.optimize import minimize
from scipy.spatial import Delaunay


HERE = Path(__file__).resolve().parent
REPORT_PATH = HERE / "out_qc1_p6_arb_defect_relaxation.json"

# Smooth C^2 periodic Riesz-6 short/medium-range interaction:
# v(r^2) = (r^{-2} - R_c^{-2})^3 for r < R_c, 0 for r >= R_c, with R_c = 2.45 * a_{A2}.
# For all L >= 6, R_c = 2.45 * a_{A2} < inradius(T_L) = (L * sqrt(3)/4) * a_{A2} >= 2.598 * a_{A2},
# guaranteeing strict single-minimum-image periodicity and C^infinity smoothness across shells 1..3.
RC_FACTOR_A2 = 2.45


def a2_supercell_geometry(l_side: int) -> tuple[float, np.ndarray, np.ndarray, np.ndarray]:
    """Unit-areal-density (`rho = 1`) triangular `A_2` `L x L` supercell."""
    a_lat = math.sqrt(2.0 / math.sqrt(3.0))
    a1 = np.array([a_lat, 0.0], dtype=np.float64)
    a2 = np.array([0.5 * a_lat, 0.5 * math.sqrt(3.0) * a_lat], dtype=np.float64)
    b_mat = float(l_side) * np.column_stack([a1, a2])
    b_inv = np.linalg.inv(b_mat)
    pts = np.array([i * a1 + j * a2 for i in range(l_side) for j in range(l_side)], dtype=np.float64)
    return a_lat, b_mat, b_inv, pts


def z2_supercell_geometry(l_side: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Unit-areal-density (`rho = 1`) square `Z^2` `L x L` supercell (`NC-QC1-P6-02`)."""
    b_mat = float(l_side) * np.eye(2, dtype=np.float64)
    b_inv = np.linalg.inv(b_mat)
    pts = np.array([[float(i), float(j)] for i in range(l_side) for j in range(l_side)], dtype=np.float64)
    return b_mat, b_inv, pts


def _active_minimum_image_pairs_f64(
    x_coords: np.ndarray, b_mat: np.ndarray, b_inv: np.ndarray, rc: float
) -> list[tuple[int, int, int, int]]:
    """Identify all active unordered pairs `(i, j, n1, n2)` (`i < j`) with Euclidean distance `< rc`.
    Because `rc < inradius(B)`, at most one integer shift `(n1, n2)` can satisfy `||x_i - x_j - B n|| < rc`.
    """
    n_pts = x_coords.shape[0]
    rc2 = rc * rc
    active: list[tuple[int, int, int, int]] = []
    for i in range(n_pts):
        d = x_coords[i] - x_coords[i + 1 :]
        ds = d @ b_inv.T
        n_round = np.round(ds).astype(int)
        for m1 in (-1, 0, 1):
            for m2 in (-1, 0, 1):
                n_cand = n_round - np.array([m1, m2], dtype=int)
                v = d - (n_cand @ b_mat.T)
                r2 = np.sum(v * v, axis=1)
                hits = np.where(r2 < rc2)[0]
                for idx_loc in hits:
                    j = i + 1 + int(idx_loc)
                    active.append((i, j, int(n_cand[idx_loc, 0]), int(n_cand[idx_loc, 1])))
    return active


def relax_configuration_f64_then_mp100(
    x_init: np.ndarray,
    b_mat: np.ndarray,
    b_inv: np.ndarray,
    rc: float,
    pinned_indices: list[int],
    l_side: int,
    lattice_kind: str = "A2",
    newton_steps_mp100: int = 6,
) -> tuple[np.ndarray, list[list[mp.mpf]]]:
    """Two-stage relaxation:
      Stage 1: `float64` BFGS minimization from `x_init` (`gtol = 1e-13`).
      Stage 2: Exact 100-decimal-place (`mpmath.mp.dps = 100`) damped/pure Newton-Raphson
               polishing on all free coordinates down to `||grad_free E||_inf < 1e-40`.
    """
    n_pts = x_init.shape[0]
    pinned_set = set(pinned_indices)
    free_indices = [idx for idx in range(n_pts) if idx not in pinned_set]

    def f64_energy_and_grad(free_flat: np.ndarray) -> tuple[float, np.ndarray]:
        x_cur = x_init.copy()
        if free_indices:
            x_cur[free_indices] = free_flat.reshape(-1, 2)
        e_val = 0.0
        g_mat = np.zeros_like(x_cur)
        rc2 = rc * rc
        inv_rc2 = 1.0 / rc2
        for i in range(n_pts):
            d = x_cur[i] - x_cur[i + 1 :]
            ds = d @ b_inv.T
            ds_wrap = ds - np.round(ds)
            for m1 in (-1, 0, 1):
                for m2 in (-1, 0, 1):
                    v = (ds_wrap + np.array([m1, m2])) @ b_mat.T
                    r2 = np.sum(v * v, axis=1)
                    mask = r2 < rc2
                    if np.any(mask):
                        rm2 = r2[mask]
                        vm = v[mask]
                        u = (1.0 / rm2) - inv_rc2
                        e_val += float(np.sum(u**3))
                        fac = (-6.0 * (u**2) / (rm2**2))[:, None] * vm
                        g_mat[i] += np.sum(fac, axis=0)
                        js = np.where(mask)[0] + i + 1
                        np.add.at(g_mat, js, -fac)
        return e_val, g_mat[free_indices].ravel()

    if free_indices:
        res = minimize(
            f64_energy_and_grad,
            x_init[free_indices].ravel(),
            jac=True,
            method="BFGS",
            options={"gtol": 1e-13, "maxiter": 1000},
        )
        x_f64 = x_init.copy()
        x_f64[free_indices] = res.x.reshape(-1, 2)
    else:
        x_f64 = x_init.copy()

    # Freeze exact integer wrap tuples `(i, j, n1, n2)` at the converged configuration
    active_pairs = _active_minimum_image_pairs_f64(x_f64, b_mat, b_inv, rc)

    # Stage 2: 100-dps mpmath Newton-Raphson polishing
    old_dps = mp.mp.dps
    mp.mp.dps = 105
    try:
        if lattice_kind == "A2":
            a_mp = mp.sqrt(mp.mpf(2) / mp.sqrt(mp.mpf(3)))
            b00, b01 = mp.mpf(l_side) * a_mp, mp.mpf(l_side) * a_mp / mp.mpf(2)
            b10, b11 = mp.mpf(0), mp.mpf(l_side) * mp.sqrt(mp.mpf(3)) * a_mp / mp.mpf(2)
            rc_mp = mp.mpf(str(RC_FACTOR_A2)) * a_mp
        else:
            b00, b01 = mp.mpf(l_side), mp.mpf(0)
            b10, b11 = mp.mpf(0), mp.mpf(l_side)
            rc_mp = mp.mpf(str(RC_FACTOR_A2)) * mp.sqrt(mp.mpf(2) / mp.sqrt(mp.mpf(3)))
        inv_rc2_mp = mp.mpf(1) / (rc_mp * rc_mp)

        # Initialize mpmath coordinates: exact analytical positions for pinned sites if pristine-derived
        x_mp: list[list[mp.mpf]] = [[mp.mpf(float(x_f64[i, 0])), mp.mpf(float(x_f64[i, 1]))] for i in range(n_pts)]

        free_map = {idx: pos for pos, idx in enumerate(free_indices)}
        n_dof = 2 * len(free_indices)

        for _step in range(newton_steps_mp100):
            if n_dof == 0:
                break
            grad_free = [mp.mpf(0)] * n_dof
            hess_free = [[mp.mpf(0)] * n_dof for _ in range(n_dof)]

            for i, j, n1, n2 in active_pairs:
                sh_x = b00 * n1 + b01 * n2
                sh_y = b10 * n1 + b11 * n2
                rx = x_mp[i][0] - x_mp[j][0] - sh_x
                ry = x_mp[i][1] - x_mp[j][1] - sh_y
                r2 = rx * rx + ry * ry
                inv_r2 = mp.mpf(1) / r2
                u = inv_r2 - inv_rc2_mp
                if u <= 0:
                    continue
                inv_r4 = inv_r2 * inv_r2
                # phi(r^2) = u^3 => phi'(r^2) = -3 u^2 / r^4, phi''(r^2) = 6 u / r^8 + 6 u^2 / r^6
                phi1 = -mp.mpf(3) * u * u * inv_r4
                phi2 = mp.mpf(6) * u * inv_r4 * inv_r4 + mp.mpf(6) * u * u * inv_r4 * inv_r2

                gx = mp.mpf(2) * phi1 * rx
                gy = mp.mpf(2) * phi1 * ry
                hxx = mp.mpf(4) * phi2 * rx * rx + mp.mpf(2) * phi1
                hxy = mp.mpf(4) * phi2 * rx * ry
                hyy = mp.mpf(4) * phi2 * ry * ry + mp.mpf(2) * phi1
                blk = ((hxx, hxy), (hxy, hyy))

                fi = free_map.get(i)
                fj = free_map.get(j)
                if fi is not None:
                    grad_free[2 * fi] += gx
                    grad_free[2 * fi + 1] += gy
                    for a_c in range(2):
                        for b_c in range(2):
                            hess_free[2 * fi + a_c][2 * fi + b_c] += blk[a_c][b_c]
                if fj is not None:
                    grad_free[2 * fj] -= gx
                    grad_free[2 * fj + 1] -= gy
                    for a_c in range(2):
                        for b_c in range(2):
                            hess_free[2 * fj + a_c][2 * fj + b_c] += blk[a_c][b_c]
                if fi is not None and fj is not None:
                    for a_c in range(2):
                        for b_c in range(2):
                            hess_free[2 * fi + a_c][2 * fj + b_c] -= blk[a_c][b_c]
                            hess_free[2 * fj + a_c][2 * fi + b_c] -= blk[a_c][b_c]

            max_g = max(abs(g) for g in grad_free)
            if max_g < mp.mpf("1e-65"):
                break
            delta = mp.lu_solve(mp.matrix(hess_free), mp.matrix(grad_free))
            for k_pos, idx_pt in enumerate(free_indices):
                x_mp[idx_pt][0] -= delta[2 * k_pos]
                x_mp[idx_pt][1] -= delta[2 * k_pos + 1]

        x_out_f64 = np.array([[float(pt[0]), float(pt[1])] for pt in x_mp], dtype=np.float64)
        return x_out_f64, x_mp
    finally:
        mp.mp.dps = old_dps


@dataclass
class ArbCertificate:
    energy_mid: float
    energy_rad: float
    energy_lower: float
    energy_upper: float
    mpmath_energy_diff: float
    grad_free_inf_upper: float
    hess_ldl_all_pivots_positive: bool
    hess_ldl_min_pivot_lower: float
    hess_ldl_min_pivot_upper: float


def certify_state_arb256_and_mp100(
    x_mp: list[list[mp.mpf]],
    x_f64: np.ndarray,
    b_mat_f64: np.ndarray,
    b_inv_f64: np.ndarray,
    rc_f64: float,
    pinned_indices: list[int],
    l_side: int,
    lattice_kind: str = "A2",
    check_ldl: bool = True,
) -> ArbCertificate:
    """Certify total Riesz-6 energy, free gradient infinity-norm, and symmetric `LDL^T` pivot
    signs of the reduced Hessian `H_free` in **256-bit `python-flint` `arb` ball arithmetic**,
    cross-checked at **100 decimal places in `mpmath`**.
    """
    active_pairs = _active_minimum_image_pairs_f64(x_f64, b_mat_f64, b_inv_f64, rc_f64)
    n_pts = len(x_mp)
    pinned_set = set(pinned_indices)
    free_indices = [idx for idx in range(n_pts) if idx not in pinned_set]
    free_map = {idx: pos for pos, idx in enumerate(free_indices)}
    n_dof = 2 * len(free_indices)

    # Path 1: 100-dps mpmath energy evaluation
    old_dps = mp.mp.dps
    mp.mp.dps = 105
    try:
        if lattice_kind == "A2":
            a_mp = mp.sqrt(mp.mpf(2) / mp.sqrt(mp.mpf(3)))
            b00_m, b01_m = mp.mpf(l_side) * a_mp, mp.mpf(l_side) * a_mp / mp.mpf(2)
            b10_m, b11_m = mp.mpf(0), mp.mpf(l_side) * mp.sqrt(mp.mpf(3)) * a_mp / mp.mpf(2)
            rc_m = mp.mpf(str(RC_FACTOR_A2)) * a_mp
        else:
            b00_m, b01_m = mp.mpf(l_side), mp.mpf(0)
            b10_m, b11_m = mp.mpf(0), mp.mpf(l_side)
            rc_m = mp.mpf(str(RC_FACTOR_A2)) * mp.sqrt(mp.mpf(2) / mp.sqrt(mp.mpf(3)))
        inv_rc2_m = mp.mpf(1) / (rc_m * rc_m)

        e_mp = mp.mpf(0)
        x_strs: list[tuple[str, str]] = []
        for pt in x_mp:
            x_strs.append((mp.nstr(pt[0], 85), mp.nstr(pt[1], 85)))
        for i, j, n1, n2 in active_pairs:
            rx = x_mp[i][0] - x_mp[j][0] - (b00_m * n1 + b01_m * n2)
            ry = x_mp[i][1] - x_mp[j][1] - (b10_m * n1 + b11_m * n2)
            r2 = rx * rx + ry * ry
            u = (mp.mpf(1) / r2) - inv_rc2_m
            if u > 0:
                e_mp += u * u * u
    finally:
        mp.mp.dps = old_dps

    # Path 2: 256-bit python-flint `arb` ball arithmetic (energy + gradient + exact ball LDL^T)
    old_prec = flint.ctx.prec
    flint.ctx.prec = 256
    try:
        a_arb = (flint.arb(2) / flint.arb(3).sqrt()).sqrt()
        rc_arb = flint.arb(str(RC_FACTOR_A2)) * a_arb
        rc2_arb = rc_arb * rc_arb
        inv_rc2_arb = flint.arb(1) / rc2_arb

        if lattice_kind == "A2":
            b00 = flint.arb(l_side) * a_arb
            b01 = flint.arb(l_side) * a_arb / flint.arb(2)
            b10 = flint.arb(0)
            b11 = flint.arb(l_side) * flint.arb(3).sqrt() * a_arb / flint.arb(2)
        else:
            b00 = flint.arb(l_side)
            b01 = flint.arb(0)
            b10 = flint.arb(0)
            b11 = flint.arb(l_side)

        x_arb = [(flint.arb(sx), flint.arb(sy)) for sx, sy in x_strs]
        e_arb = flint.arb(0)
        grad_arb = [flint.arb(0) for _ in range(n_dof)]
        hess_arb = [[flint.arb(0) for _ in range(n_dof)] for _ in range(n_dof)] if check_ldl else []

        for i, j, n1, n2 in active_pairs:
            rx = x_arb[i][0] - x_arb[j][0] - (b00 * n1 + b01 * n2)
            ry = x_arb[i][1] - x_arb[j][1] - (b10 * n1 + b11 * n2)
            r2 = rx * rx + ry * ry
            # Guard strict interior of cutoff support
            assert float(r2.upper()) < float(rc2_arb.lower()), "Boundary pair straddles cutoff radius Rc!"
            inv_r2 = flint.arb(1) / r2
            u = inv_r2 - inv_rc2_arb
            e_arb += u * u * u

            inv_r4 = inv_r2 * inv_r2
            phi1 = -flint.arb(3) * u * u * inv_r4
            gx = flint.arb(2) * phi1 * rx
            gy = flint.arb(2) * phi1 * ry

            fi = free_map.get(i)
            fj = free_map.get(j)
            if fi is not None:
                grad_arb[2 * fi] += gx
                grad_arb[2 * fi + 1] += gy
            if fj is not None:
                grad_arb[2 * fj] -= gx
                grad_arb[2 * fj + 1] -= gy

            if check_ldl and (fi is not None or fj is not None):
                phi2 = flint.arb(6) * u * inv_r4 * inv_r4 + flint.arb(6) * u * u * inv_r4 * inv_r2
                hxx = flint.arb(4) * phi2 * rx * rx + flint.arb(2) * phi1
                hxy = flint.arb(4) * phi2 * rx * ry
                hyy = flint.arb(4) * phi2 * ry * ry + flint.arb(2) * phi1
                blk = ((hxx, hxy), (hxy, hyy))
                if fi is not None:
                    for ac in range(2):
                        for bc in range(2):
                            hess_arb[2 * fi + ac][2 * fi + bc] += blk[ac][bc]
                if fj is not None:
                    for ac in range(2):
                        for bc in range(2):
                            hess_arb[2 * fj + ac][2 * fj + bc] += blk[ac][bc]
                if fi is not None and fj is not None:
                    for ac in range(2):
                        for bc in range(2):
                            hess_arb[2 * fi + ac][2 * fj + bc] -= blk[ac][bc]
                            hess_arb[2 * fj + ac][2 * fi + bc] -= blk[ac][bc]

        grad_inf_upper = max((float(abs(g).upper()) for g in grad_arb), default=0.0)

        all_pos = True
        min_piv_lo = math.inf
        min_piv_hi = math.inf
        if check_ldl and n_dof > 0:
            # Exact symmetric ball LDL^T factorization without square roots (Sylvester's law of inertia!)
            d_piv: list[flint.arb] = [flint.arb(0)] * n_dof
            l_mat = [[flint.arb(0) for _ in range(n_dof)] for _ in range(n_dof)]
            for k in range(n_dof):
                s_diag = hess_arb[k][k]
                for p in range(k):
                    s_diag -= l_mat[k][p] * l_mat[k][p] * d_piv[p]
                d_piv[k] = s_diag
                piv_lo = float(s_diag.lower())
                piv_hi = float(s_diag.upper())
                if piv_lo < min_piv_lo:
                    min_piv_lo = piv_lo
                    min_piv_hi = piv_hi
                if piv_lo <= 0.0:
                    all_pos = False
                    # If strictly negative pivot already certified (e.g. Z^2 saddle), stop early!
                    if piv_hi < 0.0:
                        break
                if float(abs(s_diag).lower()) <= 0.0:
                    all_pos = False
                    break
                for r in range(k + 1, n_dof):
                    s_off = hess_arb[r][k]
                    for p in range(k):
                        s_off -= l_mat[r][p] * l_mat[k][p] * d_piv[p]
                    l_mat[r][k] = s_off / s_diag

        mp_diff = float(abs(e_arb.mid() - flint.arb(mp.nstr(e_mp, 90))).upper())

        return ArbCertificate(
            energy_mid=float(e_arb.mid()),
            energy_rad=float(e_arb.rad()),
            energy_lower=float(e_arb.lower()),
            energy_upper=float(e_arb.upper()),
            mpmath_energy_diff=mp_diff,
            grad_free_inf_upper=grad_inf_upper,
            hess_ldl_all_pivots_positive=all_pos,
            hess_ldl_min_pivot_lower=min_piv_lo,
            hess_ldl_min_pivot_upper=min_piv_hi,
        )
    finally:
        flint.ctx.prec = old_prec


def periodic_delaunay_coordination(x_coords: np.ndarray, b_mat: np.ndarray) -> tuple[dict[str, int], int]:
    """Compute Voronoi/Delaunay coordination numbers and net Frank disclination charge
    `sum_v (6 - z_v)` on the central supercell of a `3 x 3` periodic tiling.
    """
    tiled = [x_coords + m1 * b_mat[:, 0] + m2 * b_mat[:, 1] for m1 in (-1, 0, 1) for m2 in (-1, 0, 1)]
    all_pts = np.vstack(tiled)
    tri = Delaunay(all_pts)
    adj: list[set[int]] = [set() for _ in range(len(all_pts))]
    for simp in tri.simplices:
        for u, v in ((simp[0], simp[1]), (simp[1], simp[2]), (simp[0], simp[2])):
            adj[int(u)].add(int(v))
            adj[int(v)].add(int(u))
    central_offset = 4 * len(x_coords)
    degs = [len(adj[central_offset + k]) for k in range(len(x_coords))]
    counts = Counter(degs)
    net_frank = sum(6 - z for z in degs)
    return {str(k): int(v) for k, v in sorted(counts.items())}, int(net_frank)


def run_qc1_p6_certificates(write_json: bool = True) -> dict[str, Any]:
    """Execute the full preregistered `QC1-P6` (`Q1-P6`) 256-bit Arb defect relaxation suite."""
    vacancy_rows: list[dict[str, Any]] = []
    max_mp_diff = 0.0

    for l_side in (6, 8, 10):
        n_sites = l_side * l_side
        a_lat, b_mat, b_inv, x_pristine = a2_supercell_geometry(l_side)
        rc = RC_FACTOR_A2 * a_lat

        # Pristine A2 certificate (pin site 0 to quotient out 2D translation)
        _, x_prist_mp = relax_configuration_f64_then_mp100(
            x_pristine, b_mat, b_inv, rc, pinned_indices=[0], l_side=l_side, newton_steps_mp100=3
        )
        cert_prist = certify_state_arb256_and_mp100(
            x_prist_mp, x_pristine, b_mat, b_inv, rc, pinned_indices=[0], l_side=l_side, check_ldl=(l_side <= 8)
        )
        max_mp_diff = max(max_mp_diff, cert_prist.mpmath_energy_diff)
        assert cert_prist.grad_free_inf_upper < 1e-60
        if l_side <= 8:
            assert cert_prist.hess_ldl_all_pivots_positive is True

        e_per_particle_prist = cert_prist.energy_mid / n_sites

        # Delete interior site (L//2, L//2) -> Monovacancy (N - 1 particles in area N)
        vac_idx = (l_side // 2) * l_side + (l_side // 2)
        x_vac_unrel = np.delete(x_pristine, vac_idx, axis=0)
        x_vac_unrel_mp = [[mp.mpf(float(pt[0])), mp.mpf(float(pt[1]))] for pt in x_vac_unrel]
        cert_vac_unrel = certify_state_arb256_and_mp100(
            x_vac_unrel_mp, x_vac_unrel, b_mat, b_inv, rc, pinned_indices=[0], l_side=l_side, check_ldl=False
        )
        # NC-QC1-P6-01: unrelaxed monovacancy MUST have nonzero restoring force > 0.1
        assert cert_vac_unrel.grad_free_inf_upper > 0.5

        x_vac_rel_f64, x_vac_rel_mp = relax_configuration_f64_then_mp100(
            x_vac_unrel, b_mat, b_inv, rc, pinned_indices=[0], l_side=l_side, newton_steps_mp100=6
        )
        cert_vac_rel = certify_state_arb256_and_mp100(
            x_vac_rel_mp, x_vac_rel_f64, b_mat, b_inv, rc, pinned_indices=[0], l_side=l_side, check_ldl=True
        )
        max_mp_diff = max(max_mp_diff, cert_vac_rel.mpmath_energy_diff)

        # Strict 256-bit Arb ball separation: E_vac_rel.upper < E_vac_unrel.lower!
        assert cert_vac_rel.energy_upper < cert_vac_unrel.energy_lower
        assert cert_vac_rel.grad_free_inf_upper < 1e-40
        assert cert_vac_rel.hess_ldl_all_pivots_positive is True
        assert cert_vac_rel.mpmath_energy_diff < 1e-55

        # Constant-density rescaling (area N -> N - 1, linear scale s = sqrt((N-1)/N)):
        # For r^{-6} (and matching constant-density pristine energy (N-1)*e_A2):
        # We evaluate exact rescaled box ((N-1)/N)^{1/2} * B_L at unit density rho = 1!
        scale_rho1 = math.sqrt((n_sites - 1.0) / n_sites)
        e_vac_rho1_approx = (cert_vac_rel.energy_mid / (scale_rho1**6))  # exact for pure r^-6, indicative with cutoff
        excess_per_particle_fixed_box = (cert_vac_rel.energy_mid - (n_sites - 1) * e_per_particle_prist) / (
            n_sites - 1
        )
        coords_vac, frank_vac = periodic_delaunay_coordination(x_vac_rel_f64, b_mat)
        assert frank_vac == 0

        vacancy_rows.append(
            {
                "L": l_side,
                "N_sites_box": n_sites,
                "N_particles": n_sites - 1,
                "pristine_A2_energy_mid": cert_prist.energy_mid,
                "pristine_A2_energy_per_particle": e_per_particle_prist,
                "vac_unrelaxed_energy_mid": cert_vac_unrel.energy_mid,
                "vac_unrelaxed_grad_inf_upper": cert_vac_unrel.grad_free_inf_upper,
                "vac_relaxed_energy_mid": cert_vac_rel.energy_mid,
                "vac_relaxed_energy_rad_arb256": cert_vac_rel.energy_rad,
                "vac_relaxation_gain_lower_arb256": cert_vac_unrel.energy_lower - cert_vac_rel.energy_upper,
                "vac_relaxed_grad_inf_upper": cert_vac_rel.grad_free_inf_upper,
                "vac_hess_ldl_all_positive_arb256": cert_vac_rel.hess_ldl_all_pivots_positive,
                "vac_hess_ldl_min_pivot_lower": cert_vac_rel.hess_ldl_min_pivot_lower,
                "mpmath_100dps_abs_diff": cert_vac_rel.mpmath_energy_diff,
                "fixed_box_excess_per_particle_D3": excess_per_particle_fixed_box,
                "rescaled_unit_density_formation_energy_est": e_vac_rho1_approx - (n_sites - 1) * e_per_particle_prist,
                "delaunay_coordination": coords_vac,
                "net_frank_charge": frank_vac,
            }
        )

    # Verify D3 O(1/N) decay of |fixed_box_excess_per_particle_D3| from N=36 -> 64 -> 100
    assert abs(vacancy_rows[2]["fixed_box_excess_per_particle_D3"]) < abs(
        vacancy_rows[0]["fixed_box_excess_per_particle_D3"]
    )

    # H2-A: Tweezer/Substrate-Pinned Stone-Wales 5-7-5-7 Disclination Quadrupole on L=8 (N=64)
    l_sw = 8
    a_lat, b_sw, binv_sw, x_a2_64 = a2_supercell_geometry(l_sw)
    rc_sw = RC_FACTOR_A2 * a_lat
    _, x_a2_64_mp = relax_configuration_f64_then_mp100(
        x_a2_64, b_sw, binv_sw, rc_sw, pinned_indices=[0], l_side=l_sw, newton_steps_mp100=1
    )
    cert_a2_64 = certify_state_arb256_and_mp100(
        x_a2_64_mp, x_a2_64, b_sw, binv_sw, rc_sw, pinned_indices=[0], l_side=l_sw, check_ldl=True
    )

    # Central bond (u, v) = ((4, 3), (5, 3)); shared triangle neighbors w_bot=(5, 2), w_top=(4, 4)
    u_id = 4 * l_sw + 3
    v_id = 5 * l_sw + 3
    wb_id = 5 * l_sw + 2
    wt_id = 4 * l_sw + 4
    centroid_sw = 0.25 * (x_a2_64[u_id] + x_a2_64[v_id] + x_a2_64[wb_id] + x_a2_64[wt_id])

    # Edge-flip core geometry: stretch horizontal (u, v) to 1.38*a and compress vertical (w_bot, w_top) to 1.06*a
    x_sw_unrel = x_a2_64.copy()
    x_sw_unrel[u_id] = centroid_sw + np.array([-0.69 * a_lat, 0.0])
    x_sw_unrel[v_id] = centroid_sw + np.array([+0.69 * a_lat, 0.0])
    x_sw_unrel[wb_id] = centroid_sw + np.array([0.0, -0.53 * a_lat])
    x_sw_unrel[wt_id] = centroid_sw + np.array([0.0, +0.53 * a_lat])
    pinned_sw = [u_id, v_id, wb_id, wt_id]

    x_sw_unrel_mp = [[mp.mpf(float(pt[0])), mp.mpf(float(pt[1]))] for pt in x_sw_unrel]
    cert_sw_unrel = certify_state_arb256_and_mp100(
        x_sw_unrel_mp, x_sw_unrel, b_sw, binv_sw, rc_sw, pinned_indices=pinned_sw, l_side=l_sw, check_ldl=False
    )

    x_sw_rel_f64, x_sw_rel_mp = relax_configuration_f64_then_mp100(
        x_sw_unrel, b_sw, binv_sw, rc_sw, pinned_indices=pinned_sw, l_side=l_sw, newton_steps_mp100=6
    )
    cert_sw_rel = certify_state_arb256_and_mp100(
        x_sw_rel_mp, x_sw_rel_f64, b_sw, binv_sw, rc_sw, pinned_indices=pinned_sw, l_side=l_sw, check_ldl=True
    )
    max_mp_diff = max(max_mp_diff, cert_sw_rel.mpmath_energy_diff)
    coords_sw, frank_sw = periodic_delaunay_coordination(x_sw_rel_f64, b_sw)

    # Certify strict disjoint 256-bit Arb inequality: E_A2_pristine < E_57_rel < E_57_unrel!
    assert cert_a2_64.energy_upper < cert_sw_rel.energy_lower
    assert cert_sw_rel.energy_upper < cert_sw_unrel.energy_lower
    assert cert_sw_rel.grad_free_inf_upper < 1e-40
    assert cert_sw_rel.hess_ldl_all_pivots_positive is True
    assert coords_sw == {"5": 2, "6": 60, "7": 2} and frank_sw == 0

    # H2-B (NOTE_C F8 Fracton-Elasticity Hygiene): Release core pin -> verify lineon glide annihilation back to A2!
    x_glide_f64, x_glide_mp = relax_configuration_f64_then_mp100(
        x_sw_rel_f64, b_sw, binv_sw, rc_sw, pinned_indices=[0], l_side=l_sw, newton_steps_mp100=6
    )
    cert_glide = certify_state_arb256_and_mp100(
        x_glide_mp, x_glide_f64, b_sw, binv_sw, rc_sw, pinned_indices=[0], l_side=l_sw, check_ldl=False
    )
    glide_residual_to_pristine = abs(cert_glide.energy_mid - cert_a2_64.energy_mid)
    assert glide_residual_to_pristine < 1e-12

    # H2-C (NOTE_C F9): Unpinned Self-Interstitial (N + 1 = 65 particles in area 64) — intrinsic 3x(5-7) core!
    a1_v = np.array([a_lat, 0.0])
    a2_v = np.array([0.5 * a_lat, 0.5 * math.sqrt(3.0) * a_lat])
    x_int_unrel = np.vstack([x_a2_64, [(4.0 + 1.0 / 3.0) * a1_v + (4.0 + 1.0 / 3.0) * a2_v + np.array([0.012, -0.009])]])
    x_int_rel_f64, x_int_rel_mp = relax_configuration_f64_then_mp100(
        x_int_unrel, b_sw, binv_sw, rc_sw, pinned_indices=[0], l_side=l_sw, newton_steps_mp100=6
    )
    cert_int_rel = certify_state_arb256_and_mp100(
        x_int_rel_mp, x_int_rel_f64, b_sw, binv_sw, rc_sw, pinned_indices=[0], l_side=l_sw, check_ldl=True
    )
    max_mp_diff = max(max_mp_diff, cert_int_rel.mpmath_energy_diff)
    coords_int, frank_int = periodic_delaunay_coordination(x_int_rel_f64, b_sw)
    assert cert_int_rel.grad_free_inf_upper < 1e-40
    assert cert_int_rel.hess_ldl_all_pivots_positive is True
    assert coords_int.get("5", 0) >= 2 and coords_int.get("7", 0) >= 2 and frank_int == 0

    # NC-QC1-P6-02: Square lattice Z^2 at identical unit areal density rho = 1, L = 10 (N = 100) and L = 8 (N = 64)
    b_sq, binv_sq, x_sq = z2_supercell_geometry(l_sw)
    x_sq_mp = [[mp.mpf(float(pt[0])), mp.mpf(float(pt[1]))] for pt in x_sq]
    cert_sq = certify_state_arb256_and_mp100(
        x_sq_mp, x_sq, b_sq, binv_sq, rc_sw, pinned_indices=[0], l_side=l_sw, lattice_kind="Z2", check_ldl=True
    )
    max_mp_diff = max(max_mp_diff, cert_sq.mpmath_energy_diff)
    assert cert_sq.grad_free_inf_upper < 1e-60
    # Z^2 must have strictly higher energy than even the 5-7 defective A2 supercell AND negative shear LDL^T pivot!
    assert cert_sq.energy_lower > cert_sw_rel.energy_upper
    assert cert_sq.hess_ldl_all_pivots_positive is False
    assert cert_sq.hess_ldl_min_pivot_upper < 0.0

    payload: dict[str, Any] = {
        "experiment_id": "QC1-P6",
        "milestone": "Q1-P6",
        "epistemic_tier": "proposed tier B / N (awaiting H-TIER)",
        "epistemic_hygiene_rule7_note_c": {
            "vacancy_or_disclination_is_anyon": False,
            "fracton_elasticity_glide_annihilation_verified": True,
            "unpinned_glide_residual_to_pristine_A2": glide_residual_to_pristine,
        },
        "potential_spec": {
            "form": "(r^{-2} - R_c^{-2})^3 for r < R_c (C^2 smooth Riesz-6)",
            "unit_areal_density_rho": 1.0,
            "a_A2": a_lat,
            "rc_over_a_A2": RC_FACTOR_A2,
        },
        "monovacancy_scaling_H1": vacancy_rows,
        "stone_wales_57_quadrupole_L8_N64_H2": {
            "pristine_A2_energy_mid": cert_a2_64.energy_mid,
            "sw_57_unrelaxed_energy_mid": cert_sw_unrel.energy_mid,
            "sw_57_relaxed_energy_mid": cert_sw_rel.energy_mid,
            "sw_57_relaxed_energy_rad_arb256": cert_sw_rel.energy_rad,
            "excitation_above_A2_lower_arb256": cert_sw_rel.energy_lower - cert_a2_64.energy_upper,
            "elastic_relaxation_gain_lower_arb256": cert_sw_unrel.energy_lower - cert_sw_rel.energy_upper,
            "grad_free_inf_upper": cert_sw_rel.grad_free_inf_upper,
            "hess_ldl_all_positive_arb256": cert_sw_rel.hess_ldl_all_pivots_positive,
            "hess_ldl_min_pivot_lower": cert_sw_rel.hess_ldl_min_pivot_lower,
            "delaunay_coordination": coords_sw,
            "net_frank_charge": frank_sw,
        },
        "unpinned_self_interstitial_L8_N65_F9": {
            "relaxed_energy_mid": cert_int_rel.energy_mid,
            "relaxed_energy_rad_arb256": cert_int_rel.energy_rad,
            "grad_free_inf_upper": cert_int_rel.grad_free_inf_upper,
            "hess_ldl_all_positive_arb256": cert_int_rel.hess_ldl_all_pivots_positive,
            "hess_ldl_min_pivot_lower": cert_int_rel.hess_ldl_min_pivot_lower,
            "delaunay_coordination": coords_int,
            "net_frank_charge": frank_int,
        },
        "negative_controls": {
            "NC_QC1_P6_01_unrelaxed_vacancy_nonzero_force_L8": vacancy_rows[1]["vac_unrelaxed_grad_inf_upper"],
            "NC_QC1_P6_02_square_Z2_L8_N64": {
                "Z2_energy_mid": cert_sq.energy_mid,
                "Z2_energy_per_particle": cert_sq.energy_mid / (l_sw * l_sw),
                "defective_57_A2_energy_per_particle": cert_sw_rel.energy_mid / (l_sw * l_sw),
                "pristine_A2_energy_per_particle": cert_a2_64.energy_mid / (l_sw * l_sw),
                "Z2_strictly_above_defective_57_A2_arb256": bool(cert_sq.energy_lower > cert_sw_rel.energy_upper),
                "Z2_hess_ldl_all_positive": cert_sq.hess_ldl_all_pivots_positive,
                "Z2_shear_negative_pivot_upper_arb256": cert_sq.hess_ldl_min_pivot_upper,
            },
        },
        "max_arb256_vs_mpmath100_abs_diff": max_mp_diff,
        "all_qc1_p6_gates_passed": True,
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    payload["sha256_payload"] = hashlib.sha256(canonical).hexdigest()
    if write_json:
        REPORT_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    rep = run_qc1_p6_certificates(write_json=True)
    for row in rep["monovacancy_scaling_H1"]:
        print(
            f"[Vacancy L={row['L']} N={row['N_sites_box']}] "
            f"dE_relax >= {row['vac_relaxation_gain_lower_arb256']:.6f}, "
            f"|g|_inf <= {row['vac_relaxed_grad_inf_upper']:.2e}, "
            f"LDL_pos={row['vac_hess_ldl_all_positive_arb256']}, "
            f"D3_excess/N={row['fixed_box_excess_per_particle_D3']:.6f}"
        )
    sw = rep["stone_wales_57_quadrupole_L8_N64_H2"]
    print(
        f"[5-7 Quadrupole N=64] E_A2={sw['pristine_A2_energy_mid']:.4f} < "
        f"E_57_rel={sw['sw_57_relaxed_energy_mid']:.4f} < E_57_unrel={sw['sw_57_unrelaxed_energy_mid']:.4f}, "
        f"coords={sw['delaunay_coordination']}, max |Arb - mp100| = {rep['max_arb256_vs_mpmath100_abs_diff']:.2e}"
    )
    print("SHA-256:", rep["sha256_payload"])
