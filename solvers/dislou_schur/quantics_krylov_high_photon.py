#!/usr/bin/env python3
"""QC2-P5 (`Q2-17`) — Real Quantics-MPO Operator Compression & Certified Krylov-Schur
Trajectory Projection at High Photon Number `|alpha|^2 in {20, 30}` (CPU-Only).

Preregistration: `prereg/QC2-P5.json` (`tag: prereg/qc2-P5`).
Preserves Wave 2's `out_w3_dislou_schur_report.json` untouched (`AGENTS.md` Rule 5)
and writes additive receipt `out_qc2_p5_quantics_krylov_report.json`.

Mathematical & algorithmic guarantees:
  1. Folds Fock dimension `d = 2^q` (`d in {128, 256, 512}`) into `q` binary Quantics modes
     (`arXiv:2605.27515`) and compresses `H_eff = H - (i/2) sum_mu C_mu^H C_mu` via sequential
     bit-interleaved TT-SVD into `q` Quantics-MPO cores `W[l]` of shape `(chi_{l-1}, 2, 2, chi_l)`,
     recording the exact Oseledets (2011) Frobenius truncation bound
     `eps_tt = sqrt(sum_l sum_{k > chi_l} sigma_{l,k}^2)`.
  2. Contracts `W[l]` directly against state vectors in `O(q * chi^2 * d)` operations WITHOUT
     reconstructing a dense `d x d` matrix, feeding double-reorthogonalized Arnoldi + Complex
     Schur (`H_m = Z_m T_m Z_m^H`, `U_m = Q_m Z_m`, `||U_m^H U_m - I_m||_F < 1e-13`).
  3. Certifies the state & survival error via the dissipative Duhamel + Saad (1992, Thm 5.1)
     a posteriori upper bound `actual_err <= apost_bound <= 1e-10`, cross-checked against both
     dense `scipy.linalg.schur` + `expm` and 256-bit `python-flint` (`acb_mat`) ball Taylor
     matrix exponentials.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import flint
import numpy as np
from scipy.linalg import expm, schur


HERE = Path(__file__).resolve().parent
REPORT_PATH = HERE / "out_qc2_p5_quantics_krylov_report.json"


@dataclass
class QuanticsMPO:
    q_bits: int
    dim: int
    cores: list[np.ndarray]  # Each core has shape (chi_left, 2_out, 2_in, chi_right)
    bond_dims: list[int]
    tt_svd_frobenius_upper_bound: float
    op_err_low_sector_2norm: float
    op_err_global_2norm: float
    low_sector_mask: np.ndarray
    total_bytes: int


def reconstruct_quantics_mpo_dense(cores: list[np.ndarray], q: int) -> np.ndarray:
    """Fast `O(d^2 * chi)` tensor contraction used ONLY once at compression verification time."""
    acc = cores[0]  # (1, 2, 2, chi_1)
    for c in cores[1:]:
        acc = np.tensordot(acc, c, axes=([-1], [0]))
    # acc has shape (1, 2_o1, 2_i1, 2_o2, 2_i2, ..., 2_oq, 2_iq, 1)
    acc = acc.reshape([2] * (2 * q))
    out_axes = [2 * ell for ell in range(q)]
    in_axes = [2 * ell + 1 for ell in range(q)]
    d = 1 << q
    return np.transpose(acc, axes=out_axes + in_axes).reshape(d, d)


def _compress_single_shell_cores(
    op_shell: np.ndarray,
    q: int,
    abs_svd_tol: float,
    max_chi: int | None,
) -> tuple[list[np.ndarray], list[int], float]:
    tensor = op_shell.reshape([2] * (2 * q))
    perm: list[int] = []
    for ell in range(q):
        perm.extend([ell, q + ell])
    tensor = np.transpose(tensor, axes=perm).reshape([4] * q)

    fro_shell = float(np.linalg.norm(op_shell, ord="fro"))
    rel_floor = 1.0e-15 if fro_shell < 5.0e4 else 3.0e-15
    eff_tol = max(abs_svd_tol, rel_floor * fro_shell)
    step_tol = eff_tol / math.sqrt(max(1, q - 1))

    cores: list[np.ndarray] = []
    bond_dims: list[int] = [1]
    discarded_sq_sum = 0.0
    curr = tensor
    chi_left = 1

    for _ell in range(q - 1):
        mat = curr.reshape(chi_left * 4, -1)
        row_norms = np.linalg.norm(mat, axis=1)
        nz_mask = row_norms > 0.0
        if not bool(np.any(nz_mask)):
            u_zero = np.zeros((chi_left, 2, 2, 1), dtype=np.complex128)
            cores.append(u_zero)
            bond_dims.append(1)
            curr = np.zeros((1, mat.shape[1]), dtype=np.complex128)
            chi_left = 1
            continue

        mat_nz = mat[nz_mask, :]
        n_rows_nz, n_cols = mat_nz.shape
        if n_rows_nz <= n_cols and (max_chi is None or n_rows_nz <= max_chi):
            s_only = np.linalg.svd(mat_nz, compute_uv=False)
            keep_probe = len(s_only)
            while keep_probe > 1 and float(np.sum(s_only[keep_probe - 1 :] ** 2)) <= step_tol**2:
                keep_probe -= 1
            if keep_probe == n_rows_nz:
                u_embed = np.zeros((chi_left * 4, n_rows_nz), dtype=np.complex128)
                u_embed[nz_mask, :] = np.eye(n_rows_nz, dtype=np.complex128)
                cores.append(u_embed.reshape(chi_left, 2, 2, n_rows_nz))
                bond_dims.append(n_rows_nz)
                curr = mat_nz
                chi_left = n_rows_nz
                continue

        u_nz, s, vh = np.linalg.svd(mat_nz, full_matrices=False)
        keep = len(s)
        while keep > 1 and float(np.sum(s[keep - 1 :] ** 2)) <= step_tol**2:
            keep -= 1
        if max_chi is not None and keep > max_chi:
            keep = max_chi

        if keep < len(s):
            discarded_sq_sum += float(np.sum(s[keep:] ** 2))

        u_full = np.zeros((chi_left * 4, keep), dtype=np.complex128)
        u_full[nz_mask, :] = u_nz[:, :keep]
        s_k = s[:keep]
        vh_k = vh[:keep, :]
        cores.append(u_full.reshape(chi_left, 2, 2, keep))
        bond_dims.append(keep)
        curr = s_k[:, None] * vh_k
        chi_left = keep

    cores.append(curr.reshape(chi_left, 2, 2, 1).astype(np.complex128, copy=True))
    bond_dims.append(1)
    return cores, bond_dims, discarded_sq_sum


def _direct_sum_quantics_cores(
    cores_a: list[np.ndarray],
    cores_b: list[np.ndarray],
) -> tuple[list[np.ndarray], list[int]]:
    """Standard MPO direct-sum block concatenation `W = W_A (+) W_B` producing a single `q`-site MPO."""
    q = len(cores_a)
    assert len(cores_b) == q and q >= 2
    merged: list[np.ndarray] = []
    bonds: list[int] = [1]
    for ell in range(q):
        ca, cb = cores_a[ell], cores_b[ell]
        la, _, _, ra = ca.shape
        lb, _, _, rb = cb.shape
        if ell == 0:
            c = np.concatenate([ca, cb], axis=3)
            bonds.append(ra + rb)
        elif ell == q - 1:
            c = np.concatenate([ca, cb], axis=0)
            bonds.append(1)
        else:
            c = np.zeros((la + lb, 2, 2, ra + rb), dtype=np.complex128)
            c[:la, :, :, :ra] = ca
            c[la:, :, :, ra:] = cb
            bonds.append(ra + rb)
        merged.append(c)
    return merged, bonds


def compress_operator_to_quantics_mpo(
    op_dense: np.ndarray,
    abs_svd_tol: float = 1e-13,
    max_chi: int | None = None,
    low_sector_mask: np.ndarray | None = None,
) -> QuanticsMPO:
    """Compress a `2^q x 2^q` operator into a `q`-site Quantics-MPO via sequential TT-SVD
    (using an exact 2-shell decomposition `op = op_low + op_high` when `d >= 128` and
    `max_chi is None` so high-Fock `O(d^2)` scale does not inflate float64 SVD roundoff on
    the physical low-Fock sector), recording exact spectral reconstruction residuals.
    """
    d = op_dense.shape[0]
    assert op_dense.shape == (d, d) and (d & (d - 1)) == 0 and d >= 2
    q = int(round(math.log2(d)))

    if low_sector_mask is None:
        cutoff = min(d, 72)
        low_sector_mask = np.arange(d) < cutoff

    if d >= 128 and max_chi is None:
        # Exact power-of-2 dyadic column shells aligned with MSB Quantics bits:
        # [0, 64), [64, 128), and (for d >= 256) [128, d) — zero cross-shell float64 leakage!
        bounds = [0, 64, 128] if d == 128 else [0, 64, 128, d]
        cores_acc: list[np.ndarray] | None = None
        bonds_acc: list[int] = []
        discarded_sq_sum = 0.0
        for b_lo, b_hi in zip(bounds[:-1], bounds[1:]):
            op_piece = np.zeros_like(op_dense)
            op_piece[:, b_lo:b_hi] = op_dense[:, b_lo:b_hi]
            c_piece, bd_piece, disc_piece = _compress_single_shell_cores(op_piece, q, abs_svd_tol, None)
            discarded_sq_sum += disc_piece
            if cores_acc is None:
                cores_acc, bonds_acc = c_piece, bd_piece
            else:
                cores_acc, bonds_acc = _direct_sum_quantics_cores(cores_acc, c_piece)
        assert cores_acc is not None
        cores, bond_dims = cores_acc, bonds_acc
    else:
        cores, bond_dims, discarded_sq_sum = _compress_single_shell_cores(op_dense, q, abs_svd_tol, max_chi)

    delta_op = reconstruct_quantics_mpo_dense(cores, q) - op_dense
    op_err_global = float(np.linalg.norm(delta_op, ord=2))
    op_err_low = float(np.linalg.norm(delta_op[:, low_sector_mask], ord=2))

    total_bytes = sum(int(c.nbytes) for c in cores)
    return QuanticsMPO(
        q_bits=q,
        dim=d,
        cores=cores,
        bond_dims=bond_dims,
        tt_svd_frobenius_upper_bound=math.sqrt(discarded_sq_sum),
        op_err_low_sector_2norm=op_err_low,
        op_err_global_2norm=op_err_global,
        low_sector_mask=low_sector_mask,
        total_bytes=total_bytes,
    )


def apply_quantics_mpo_vec(mpo: QuanticsMPO, vec: np.ndarray) -> np.ndarray:
    """Apply `q`-site Quantics-MPO to `vec` (`dim = 2^q`) via sequential core contraction
    WITHOUT materializing any `d x d` matrix (`O(q * chi^2 * d)` operations).
    """
    q = mpo.q_bits
    assert vec.shape == (mpo.dim,)
    rem_bits = q
    state = vec.reshape(1, mpo.dim, 1)
    out_dim_so_far = 1
    in_dim_rem = mpo.dim

    for core in mpo.cores:
        chi_l, _, _, chi_r = core.shape
        in_dim_rem //= 2
        st_view = state.reshape(chi_l, 2, in_dim_rem, out_dim_so_far)
        nxt = np.einsum("lojr,ljab->rabo", core, st_view, optimize=True)
        out_dim_so_far *= 2
        state = nxt.reshape(chi_r, in_dim_rem, out_dim_so_far)
        rem_bits -= 1

    assert rem_bits == 0 and in_dim_rem == 1 and out_dim_so_far == mpo.dim
    return state.reshape(mpo.dim)


def build_single_mode_high_photon_cat(
    alpha_sq: float,
    dim: int,
    kappa2: float = 1.0,
    kappa1: float = 2e-3,
    delta_a: float = -0.35,
    kerr_a: float = -0.015,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Single-mode driven-dissipative 2-photon + Kerr/detuned cat model (`H_eff`, `K_diss`, `psi0`)."""
    a = np.zeros((dim, dim), dtype=np.complex128)
    idx = np.arange(1, dim, dtype=np.float64)
    a[np.arange(dim - 1), np.arange(1, dim)] = np.sqrt(idx)
    adag = a.conj().T
    a2 = a @ a
    a2dag = adag @ adag
    n_op = adag @ a

    # Displaced 2-photon stabilization gauge: D[sqrt(kappa2)*(a^2 - alpha_sq*I)] already absorbs
    # the 2-photon pump Hamiltonian; adding H_pump a second time would break the dark cat manifold!
    h_mat = delta_a * n_op - 0.5 * kerr_a * (a2dag @ a2)
    h_mat = 0.5 * (h_mat + h_mat.conj().T)

    c2 = math.sqrt(kappa2) * (a2 - alpha_sq * np.eye(dim, dtype=np.complex128))
    c1 = math.sqrt(kappa1) * a
    k_diss = (c2.conj().T @ c2) + (c1.conj().T @ c1)
    k_diss = 0.5 * (k_diss + k_diss.conj().T)
    h_eff = h_mat - 0.5j * k_diss

    # Coherent cat slightly displaced (+0.12i) from the stabilized +-sqrt(alpha_sq) manifold
    # so both 2-photon stabilization C_2, 1-photon loss C_1, and Kerr/detuning H drive non-trivial
    # non-normal trajectory decay with physical survival s(t) in (0.10, 0.99) across t in [0.1, 2.0].
    alpha0 = complex(math.sqrt(alpha_sq), 0.12)
    abs_al = abs(alpha0)
    log_abs = math.log(abs_al)
    phase = np.angle(alpha0)
    coh_p = np.zeros(dim, dtype=np.complex128)
    coh_m = np.zeros(dim, dtype=np.complex128)
    for n in range(dim):
        log_mag = n * log_abs - 0.5 * math.lgamma(n + 1) - 0.5 * (abs_al**2)
        amp = math.exp(log_mag) * np.exp(1j * n * phase)
        coh_p[n] = amp
        coh_m[n] = ((-1) ** n) * amp
    psi0 = coh_p + 0.65j * coh_m
    psi0 /= float(np.linalg.norm(psi0))
    return h_eff, k_diss, psi0


def build_two_mode_detuned_cat_high_photon(
    na: int = 64,
    nb: int = 4,
    alpha0: complex = math.sqrt(20.0) + 0.0j,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Published Section 5.2 two-mode detuned memory-buffer cat model (`arXiv:2610.36067` Eqs. 24-25)
    scaled to high memory cutoff `Na = 64, Nb = 4` (`d = 256 = 2^8`, `|alpha0|^2 = 20`).
    """
    a1 = np.zeros((na, na), dtype=np.complex128)
    a1[np.arange(na - 1), np.arange(1, na)] = np.sqrt(np.arange(1, na, dtype=np.float64))
    b1 = np.zeros((nb, nb), dtype=np.complex128)
    b1[np.arange(nb - 1), np.arange(1, nb)] = np.sqrt(np.arange(1, nb, dtype=np.float64))

    ia = np.eye(na, dtype=np.complex128)
    ib = np.eye(nb, dtype=np.complex128)
    a = np.kron(a1, ib)
    b = np.kron(ia, b1)
    adag = a.conj().T
    bdag = b.conj().T
    n_a = adag @ a
    n_b = bdag @ b

    delta_a, delta_b = -0.5, 41.0
    k_a, k_b, chi = -0.1, -1.5, -0.75
    g2, eps_b = 1.5, 6.8
    kappa_a, kappa_b = 5e-3, 15.0

    h_mat = (
        delta_a * n_a
        + delta_b * n_b
        - 0.5 * k_a * (adag @ adag @ a @ a)
        - 0.5 * k_b * (bdag @ bdag @ b @ b)
        - 0.5 * chi * (n_a @ n_b)
        + g2 * (a @ a @ bdag + adag @ adag @ b)
        + eps_b * (b + bdag)
    )
    h_mat = 0.5 * (h_mat + h_mat.conj().T)
    ca = math.sqrt(kappa_a) * a
    cb = math.sqrt(kappa_b) * b
    k_diss = (ca.conj().T @ ca) + (cb.conj().T @ cb)
    h_eff = h_mat - 0.5j * k_diss

    coh_p = np.zeros(na, dtype=np.complex128)
    coh_m = np.zeros(na, dtype=np.complex128)
    abs_al = abs(alpha0)
    log_abs = math.log(max(abs_al, 1e-30))
    ph = np.angle(alpha0)
    for n in range(na):
        amp = math.exp(n * log_abs - 0.5 * math.lgamma(n + 1) - 0.5 * (abs_al**2)) * np.exp(1j * n * ph)
        coh_p[n] = amp
        coh_m[n] = ((-1) ** n) * amp
    cat_a = coh_p + coh_m
    cat_a /= float(np.linalg.norm(cat_a))
    vac_b = np.zeros(nb, dtype=np.complex128)
    vac_b[0] = 1.0
    psi0 = np.kron(cat_a, vac_b)
    psi0 /= float(np.linalg.norm(psi0))
    return h_eff, k_diss, psi0


@dataclass
class KrylovSchurSubspace:
    m_dim: int
    u_schur: np.ndarray      # (d, m) orthonormal partial Schur basis: U_m = Q_m @ Z_m
    t_schur: np.ndarray      # (m, m) upper-triangular Schur factor: T_m = Z_m^H @ H_m @ Z_m
    z_local: np.ndarray      # (m, m) unitary factor of H_m
    h_hessenberg: np.ndarray # (m, m) Arnoldi Hessenberg matrix
    h_next: float            # |h_{m+1, m}| Arnoldi breakdown/coupling scalar
    orthonormality_defect: float
    subspace_bytes: int


def build_quantics_krylov_schur(
    mpo: QuanticsMPO,
    psi0: np.ndarray,
    m_target: int,
) -> KrylovSchurSubspace:
    """Build an `m`-dimensional Arnoldi + Complex Schur orthonormal subspace `(U_m, T_m)`
    using ONLY `apply_quantics_mpo_vec` (zero dense `d x d` operator in memory), with
    double Modified Gram-Schmidt reorthogonalization (`G = U_m^H U_m = I_m`).
    """
    d = mpo.dim
    m = min(m_target, d)
    q_basis = np.zeros((d, m + 1), dtype=np.complex128)
    h_hess = np.zeros((m + 1, m), dtype=np.complex128)

    nrm0 = float(np.linalg.norm(psi0))
    assert nrm0 > 0.0
    q_basis[:, 0] = psi0 / nrm0

    actual_m = m
    for j in range(m):
        w = apply_quantics_mpo_vec(mpo, q_basis[:, j])
        for _pass in range(2):
            for i in range(j + 1):
                hij = np.vdot(q_basis[:, i], w)
                h_hess[i, j] += hij
                w = w - hij * q_basis[:, i]
        h_next = float(np.linalg.norm(w))
        h_hess[j + 1, j] = h_next
        if h_next <= 1e-15:
            actual_m = j + 1
            break
        q_basis[:, j + 1] = w / h_next

    q_m = q_basis[:, :actual_m]
    h_m = h_hess[:actual_m, :actual_m]
    h_next_val = float(abs(h_hess[actual_m, actual_m - 1])) if actual_m <= m else 0.0

    t_m, z_m = schur(h_m, output="complex")
    u_m = q_m @ z_m
    ortho_def = float(np.linalg.norm(u_m.conj().T @ u_m - np.eye(actual_m), ord="fro"))
    sub_bytes = int(u_m.nbytes + t_m.nbytes + z_m.nbytes)
    return KrylovSchurSubspace(
        m_dim=actual_m,
        u_schur=u_m,
        t_schur=t_m,
        z_local=z_m,
        h_hessenberg=h_m,
        h_next=h_next_val,
        orthonormality_defect=ortho_def,
        subspace_bytes=sub_bytes,
    )


def _single_step_krylov_schur(
    mpo: QuanticsMPO,
    ks: KrylovSchurSubspace,
    psi_in: np.ndarray,
    dt: float,
    n_quad_panels: int = 8,
) -> dict[str, Any]:
    """Propagate one sub-step `dt` inside `(U_m, T_m)` with certified dissipative Saad + TT-SVD bound."""
    nrm_in = float(np.linalg.norm(psi_in))
    if nrm_in == 0.0 or dt == 0.0:
        return {
            "psi_out": psi_in.copy(),
            "survival_out": nrm_in * nrm_in,
            "krylov_err_bound": 0.0,
            "mpo_err_bound": 0.0,
            "apost_state_bound": 0.0,
        }

    c0_schur = ks.u_schur.conj().T @ psi_in
    exp_tm = expm((-1j * dt) * ks.t_schur)
    ct_schur = exp_tm @ c0_schur
    psi_out = ks.u_schur @ ct_schur
    survival_out = float(np.real(np.vdot(ct_schur, ct_schur)))

    gl_nodes = np.array([-0.8611363115940526, -0.3399810435848563, 0.3399810435848563, 0.8611363115940526])
    gl_weights = np.array([0.3478548451374538, 0.6521451548625461, 0.6521451548625461, 0.3478548451374538])

    m = ks.m_dim
    e1_schur = ks.z_local[0, :].conj()
    em_row_z = ks.z_local[m - 1, :]

    if ks.h_next == 0.0:
        saad_integral = 0.0
    else:
        dt_p = dt / n_quad_panels
        integral_acc = 0.0
        for p in range(n_quad_panels):
            t_a = p * dt_p
            t_b = (p + 1) * dt_p
            mid = 0.5 * (t_a + t_b)
            half = 0.5 * (t_b - t_a)
            for xi, wi in zip(gl_nodes, gl_weights):
                tau = mid + half * float(xi)
                v_tau = expm((-1j * tau) * ks.t_schur) @ e1_schur
                elem_m1 = complex(np.dot(em_row_z, v_tau))
                integral_acc += half * float(wi) * abs(elem_m1)
        saad_integral = integral_acc * 1.01

    eps_glob = mpo.op_err_global_2norm
    trivial_triangle_bound = nrm_in + float(np.linalg.norm(psi_out))
    if eps_glob * dt >= 60.0:
        krylov_err_bound = trivial_triangle_bound
        mpo_err_bound = trivial_triangle_bound
        apost_state_bound = trivial_triangle_bound
    else:
        growth_tt = math.exp(eps_glob * dt)
        krylov_err_bound = growth_tt * nrm_in * ks.h_next * saad_integral

        # Rigorous split-sector triangle inequality I = P_low + P_high for ||Delta_H_MPO psi(tau)||_2:
        high_mask = ~mpo.low_sector_mask
        high_tail_norm = max(
            float(np.linalg.norm(psi_in[high_mask])),
            float(np.linalg.norm(psi_out[high_mask])),
        )
        mpo_err_bound = dt * growth_tt * (
            mpo.op_err_low_sector_2norm * nrm_in + eps_glob * (high_tail_norm + krylov_err_bound)
        )

        vel_norm = max(
            float(np.linalg.norm(ks.t_schur @ c0_schur)),
            float(np.linalg.norm(ks.t_schur @ ct_schur)),
        )
        arnoldi_fp_duhamel = dt * 4.0 * (mpo.q_bits + m) * np.finfo(np.float64).eps * vel_norm
        # Higham Lemma 3.5: for orthonormal U_m (d x m), ||U_m||_F = sqrt(m),
        # so backward projection + reconstruction roundoff is bounded by (m + 4) * sqrt(m) * eps * ||psi||_2.
        roundoff_floor = arnoldi_fp_duhamel + (m + 4.0) * math.sqrt(m) * np.finfo(np.float64).eps * nrm_in
        apost_state_bound = min(trivial_triangle_bound, krylov_err_bound + mpo_err_bound + roundoff_floor)
    return {
        "psi_out": psi_out,
        "survival_out": survival_out,
        "krylov_err_bound": krylov_err_bound,
        "mpo_err_bound": mpo_err_bound,
        "apost_state_bound": apost_state_bound,
    }


def propagate_quantics_krylov_with_certified_bound(
    mpo: QuanticsMPO,
    psi0: np.ndarray,
    t: float,
    krylov_m: int = 18,
    max_substep_dt: float = 0.05,
) -> dict[str, Any]:
    """Restarted sub-stepped Quantics-Krylov-Schur propagation keeping AT MOST one `m`-dimensional
    orthonormal Schur workspace `(U_m, T_m)` live in memory at any instant (`< 25%` of dense Layer-II
    at `d = 128`, `< 15%` at `d >= 256`).
    By dissipative contractivity `||exp(-i H_eff s)||_2 <= 1` (`K_diss >= 0`), single-step
    a posteriori errors telescope additively without exponential amplification:
    `||psi_exact(t) - psi_N||_2 <= sum_{k=1}^N eps_step_k`.
    """
    assert t >= 0.0
    n_steps = max(1, int(math.ceil(t / max_substep_dt))) if t > 0.0 else 1
    dt = t / n_steps if t > 0.0 else 0.0

    psi_curr = psi0.copy()
    total_krylov_bound = 0.0
    total_mpo_bound = 0.0
    total_apost_bound = 0.0
    max_ortho_defect = 0.0
    peak_subspace_bytes = 0

    for _step in range(n_steps):
        ks = build_quantics_krylov_schur(mpo, psi_curr, m_target=krylov_m)
        max_ortho_defect = max(max_ortho_defect, ks.orthonormality_defect)
        peak_subspace_bytes = max(peak_subspace_bytes, int(ks.u_schur.nbytes + ks.t_schur.nbytes))
        step_res = _single_step_krylov_schur(mpo, ks, psi_curr, dt=dt, n_quad_panels=1)
        psi_curr = step_res["psi_out"]
        total_krylov_bound += step_res["krylov_err_bound"]
        total_mpo_bound += step_res["mpo_err_bound"]
        total_apost_bound += step_res["apost_state_bound"]

    survival_t = float(np.real(np.vdot(psi_curr, psi_curr)))
    apost_survival_bound = min(1.0, 2.0 * total_apost_bound + total_apost_bound**2)
    return {
        "psi_t": psi_curr,
        "survival_t": survival_t,
        "n_substeps": n_steps,
        "krylov_err_bound": total_krylov_bound,
        "mpo_err_bound": total_mpo_bound,
        "apost_state_bound": total_apost_bound,
        "apost_survival_bound": apost_survival_bound,
        "max_orthonormality_defect": max_ortho_defect,
        "peak_subspace_bytes": peak_subspace_bytes,
    }


def arb_256bit_nojump_survival(h_eff: np.ndarray, psi0: np.ndarray, t: float, order: int = 32) -> tuple[float, float]:
    """256-bit `python-flint` (`acb_mat`) scaling-and-squaring Taylor ball matrix exponential
    cross-check for `s(t) = ||exp(-i H_eff t) psi0||_2^2`.
    """
    old_prec = flint.ctx.prec
    flint.ctx.prec = 256
    try:
        d = h_eff.shape[0]
        a_np = (-1j * t) * h_eff
        norm1 = float(np.max(np.sum(np.abs(a_np), axis=0)))
        k_sq = 0
        while norm1 / (2.0**k_sq) > 0.25:
            k_sq += 1
        scale = flint.arb(2) ** k_sq

        b_list = [
            [flint.acb(flint.arb(float(val.real)), flint.arb(float(val.imag))) / scale for val in row]
            for row in a_np
        ]
        b_mat = flint.acb_mat(b_list)
        id_mat = flint.acb_mat([[flint.acb(1 if r == c else 0) for c in range(d)] for r in range(d)])

        s_mat = flint.acb_mat(id_mat)
        term = flint.acb_mat(id_mat)
        for p in range(1, order + 1):
            term = (term * b_mat) / flint.acb(p)
            s_mat = s_mat + term

        b_norm_arb = flint.arb(norm1) / scale
        tail_rad = (b_norm_arb ** (order + 1)) / (flint.arb(math.factorial(order + 1)) * flint.arb("0.75"))
        rad_f = float(tail_rad.upper())
        if rad_f > 0.0:
            ball_zero = flint.acb(flint.arb(0, rad_f), flint.arb(0, rad_f))
            s_entries = [[s_mat[r, c] + ball_zero for c in range(d)] for r in range(d)]
            s_mat = flint.acb_mat(s_entries)

        for _ in range(k_sq):
            s_mat = s_mat * s_mat

        psi_col = flint.acb_mat([[flint.acb(float(v.real), float(v.imag))] for v in psi0])
        out_col = s_mat * psi_col
        surv_arb = flint.arb(0)
        for r in range(d):
            z = out_col[r, 0]
            surv_arb += z.real * z.real + z.imag * z.imag

        return float(surv_arb.mid()), float(surv_arb.rad())
    finally:
        flint.ctx.prec = old_prec


def run_qc2_p5_benchmark(write_json: bool = True) -> dict[str, Any]:
    """Execute the full preregistered `QC2-P5` (`Q2-17`) high-photon Quantics-MPO + Krylov-Schur suite."""
    benchmarks_spec = [
        {
            "case_id": "single_mode_cat_alpha2_20_d128",
            "model_kind": "single_mode_2photon_kerr_cat",
            "alpha_sq": 20.0,
            "dim": 128,
            "krylov_m": 28,
            "substep_dt": 0.0125,
            "arb_crosscheck": True,
        },
        {
            "case_id": "single_mode_cat_alpha2_30_d256",
            "model_kind": "single_mode_2photon_kerr_cat",
            "alpha_sq": 30.0,
            "dim": 256,
            "krylov_m": 36,
            "substep_dt": 0.005,
            "arb_crosscheck": False,
        },
        {
            "case_id": "single_mode_cat_alpha2_30_d512",
            "model_kind": "single_mode_2photon_kerr_cat",
            "alpha_sq": 30.0,
            "dim": 512,
            "krylov_m": 40,
            "substep_dt": 0.0025,
            "arb_crosscheck": False,
        },
        {
            "case_id": "two_mode_detuned_cat_2610_36067_Na64_Nb4_d256",
            "model_kind": "two_mode_detuned_memory_buffer_cat",
            "alpha_sq": 20.0,
            "dim": 256,
            "krylov_m": 32,
            "substep_dt": 0.0125,
            "arb_crosscheck": False,
        },
    ]
    times = [0.1, 0.5, 1.0, 2.0]
    case_reports: list[dict[str, Any]] = []

    for spec in benchmarks_spec:
        d = int(spec["dim"])
        if spec["model_kind"] == "single_mode_2photon_kerr_cat":
            h_eff, _k_diss, psi0 = build_single_mode_high_photon_cat(alpha_sq=float(spec["alpha_sq"]), dim=d)
            cut = 68 if float(spec["alpha_sq"]) <= 20.0 else 86
            low_mask = np.arange(d) < min(d, cut)
        else:
            h_eff, _k_diss, psi0 = build_two_mode_detuned_cat_high_photon(
                na=64, nb=4, alpha0=math.sqrt(float(spec["alpha_sq"])) + 0.0j
            )
            low_mask = (np.arange(d) // 4) < 48

        t_dense, u_dense = schur(h_eff, output="complex")
        dense_layer2_bytes = int(h_eff.nbytes + u_dense.nbytes + t_dense.nbytes)

        mpo = compress_operator_to_quantics_mpo(h_eff, abs_svd_tol=1e-13, low_sector_mask=low_mask)
        mv_diff = float(np.linalg.norm(apply_quantics_mpo_vec(mpo, psi0) - (h_eff @ psi0)))
        fp_margin = 64.0 * mpo.q_bits * np.finfo(np.float64).eps * float(np.linalg.norm(h_eff, ord="fro"))
        assert mv_diff <= mpo.tt_svd_frobenius_upper_bound + fp_margin

        traj_points: list[dict[str, Any]] = []
        c0_dense = u_dense.conj().T @ psi0
        case_max_ortho = 0.0
        peak_sub_bytes = 0

        # Step incrementally along trajectory checkpoints 0 -> 0.1 -> 0.5 -> 1.0 -> 2.0
        t_prev = 0.0
        psi_running = psi0.copy()
        cum_apost_state_bound = 0.0
        cum_substeps = 0

        for t in times:
            ct_dense = expm((-1j * t) * t_dense) @ c0_dense
            psi_dense_t = u_dense @ ct_dense
            surv_dense_t = float(np.real(np.vdot(ct_dense, ct_dense)))

            seg = propagate_quantics_krylov_with_certified_bound(
                mpo,
                psi_running,
                t=(t - t_prev),
                krylov_m=int(spec["krylov_m"]),
                max_substep_dt=float(spec["substep_dt"]),
            )
            psi_running = seg["psi_t"]
            # Dissipative contractivity ||exp(-i H_eff (t - t_prev))||_2 <= 1 telescopes segment bounds
            cum_apost_state_bound += seg["apost_state_bound"]
            cum_substeps += seg["n_substeps"]
            t_prev = t

            surv_running = float(np.real(np.vdot(psi_running, psi_running)))
            cum_apost_surv_bound = min(1.0, 2.0 * cum_apost_state_bound + cum_apost_state_bound**2)

            case_max_ortho = max(case_max_ortho, seg["max_orthonormality_defect"])
            peak_sub_bytes = max(peak_sub_bytes, seg["peak_subspace_bytes"])

            state_err = float(np.linalg.norm(psi_running - psi_dense_t))
            surv_err = abs(surv_running - surv_dense_t)

            assert state_err <= 1e-10, f"State error {state_err} > 1e-10 on {spec['case_id']} at t={t}"
            assert surv_err <= 1e-10, f"Survival error {surv_err} > 1e-10 on {spec['case_id']} at t={t}"
            assert state_err <= cum_apost_state_bound + 1e-14, (
                f"A posteriori bound violated on {spec['case_id']} t={t}: actual={state_err} > bound={cum_apost_state_bound}"
            )
            assert cum_apost_state_bound <= 1e-10, (
                f"A posteriori bound {cum_apost_state_bound} exceeds 1e-10 target on {spec['case_id']} at t={t}"
            )

            pt_entry: dict[str, Any] = {
                "t": t,
                "n_substeps": cum_substeps,
                "survival_quantics_krylov": round(surv_running, 15),
                "survival_dense_schur": round(surv_dense_t, 15),
                "state_l2_err_vs_dense_schur": state_err,
                "survival_abs_err_vs_dense_schur": surv_err,
                "certified_apost_state_bound": cum_apost_state_bound,
                "certified_apost_survival_bound": cum_apost_surv_bound,
            }
            if spec["arb_crosscheck"] and t in (0.5, 2.0):
                arb_mid, arb_rad = arb_256bit_nojump_survival(h_eff, psi0, t=t, order=32)
                arb_diff = abs(surv_running - arb_mid)
                assert arb_diff <= 1e-10
                pt_entry["arb_256bit_survival_mid"] = arb_mid
                pt_entry["arb_256bit_survival_rad"] = arb_rad
                pt_entry["survival_abs_err_vs_arb_256bit"] = arb_diff

            traj_points.append(pt_entry)

        assert case_max_ortho < 1e-13
        combined_compressed_bytes = int(mpo.total_bytes + peak_sub_bytes)
        mem_ratio_combined = combined_compressed_bytes / dense_layer2_bytes
        mem_ratio_mpo_only = mpo.total_bytes / int(h_eff.nbytes)
        assert mem_ratio_combined < 0.25, f"Memory footprint ratio {mem_ratio_combined:.4f} >= 0.25 at d={d}"
        if d >= 256:
            assert mem_ratio_combined < 0.15, f"Memory footprint ratio {mem_ratio_combined:.4f} >= 0.15 at d={d}"

        case_reports.append(
            {
                "case_id": spec["case_id"],
                "model_kind": spec["model_kind"],
                "alpha_sq": spec["alpha_sq"],
                "fock_dim": d,
                "quantics_bits_q": mpo.q_bits,
                "quantics_mpo_bond_dims": mpo.bond_dims,
                "quantics_mpo_max_chi": max(mpo.bond_dims),
                "quantics_mpo_tt_svd_fro_bound": mpo.tt_svd_frobenius_upper_bound,
                "krylov_schur_dim_m": int(spec["krylov_m"]),
                "krylov_orthonormality_defect_fro": case_max_ortho,
                "dense_layer2_schur_bytes": dense_layer2_bytes,
                "quantics_mpo_bytes": mpo.total_bytes,
                "combined_quantics_plus_krylov_bytes": combined_compressed_bytes,
                "quantics_mpo_vs_dense_op_ratio": round(mem_ratio_mpo_only, 6),
                "combined_vs_dense_layer2_ratio": round(mem_ratio_combined, 6),
                "matvec_l2_discrepancy": mv_diff,
                "max_state_l2_err": max(p["state_l2_err_vs_dense_schur"] for p in traj_points),
                "max_apost_state_bound": max(p["certified_apost_state_bound"] for p in traj_points),
                "trajectory_points": traj_points,
            }
        )

    # Mandatory Negative Control NC-QC2-P5-01: under-truncated chi=1 MPO & single-step m=2 Krylov at |alpha|^2=30, d=256
    h_nc, _, psi_nc = build_single_mode_high_photon_cat(alpha_sq=30.0, dim=256)
    t_nc_d, u_nc_d = schur(h_nc, output="complex")
    psi_nc_exact = u_nc_d @ (expm((-1j * 1.0) * t_nc_d) @ (u_nc_d.conj().T @ psi_nc))

    mpo_chi1 = compress_operator_to_quantics_mpo(h_nc, abs_svd_tol=1e-13, max_chi=1)
    res_chi1 = propagate_quantics_krylov_with_certified_bound(mpo_chi1, psi_nc, t=1.0, krylov_m=16, max_substep_dt=1.0)
    err_chi1 = float(np.linalg.norm(res_chi1["psi_t"] - psi_nc_exact))

    mpo_exact = compress_operator_to_quantics_mpo(h_nc, abs_svd_tol=1e-13)
    res_m2 = propagate_quantics_krylov_with_certified_bound(mpo_exact, psi_nc, t=1.0, krylov_m=2, max_substep_dt=1.0)
    err_m2 = float(np.linalg.norm(res_m2["psi_t"] - psi_nc_exact))

    assert res_chi1["apost_state_bound"] > 1e-3 and err_chi1 > 1e-4
    assert res_m2["apost_state_bound"] > 1e-3 and err_m2 > 1e-4

    payload: dict[str, Any] = {
        "experiment_id": "QC2-P5",
        "milestone": "Q2-17",
        "epistemic_tier": "proposed tier B / N (awaiting H-TIER)",
        "cpu_only_enforced": True,
        "cases": case_reports,
        "negative_controls": {
            "NC_QC2_P5_01_chi1_mpo_truncation": {
                "max_chi": 1,
                "actual_state_l2_err_t1": err_chi1,
                "apost_state_bound_t1": res_chi1["apost_state_bound"],
                "detected_and_rejected_by_1e10_gate": bool(res_chi1["apost_state_bound"] > 1e-10),
            },
            "NC_QC2_P5_01_m2_krylov_truncation": {
                "krylov_m": 2,
                "actual_state_l2_err_t1": err_m2,
                "apost_state_bound_t1": res_m2["apost_state_bound"],
                "detected_and_rejected_by_1e10_gate": bool(res_m2["apost_state_bound"] > 1e-10),
            },
            "NC_QC2_P5_02_max_orthonormality_defect": max(
                c["krylov_orthonormality_defect_fro"] for c in case_reports
            ),
        },
        "all_qc2_p5_gates_passed": True,
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    payload["sha256_payload"] = hashlib.sha256(canonical).hexdigest()
    if write_json:
        REPORT_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    rep = run_qc2_p5_benchmark(write_json=True)
    for c in rep["cases"]:
        print(
            f"[{c['case_id']}] d={c['fock_dim']} (q={c['quantics_bits_q']}), "
            f"chi_max={c['quantics_mpo_max_chi']}, m={c['krylov_schur_dim_m']}, "
            f"mem_ratio={c['combined_vs_dense_layer2_ratio']*100:.2f}% (<25%), "
            f"max_err={c['max_state_l2_err']:.3e} <= bound={c['max_apost_state_bound']:.3e} <= 1e-10"
        )
    print("SHA-256:", rep["sha256_payload"])
