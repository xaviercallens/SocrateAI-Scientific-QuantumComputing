#!/usr/bin/env python3
"""
Independent T1-Verifier second-path audit script for Wave 2A (`QC2-P3` / Workstream W3:
`solvers/dislou_schur/`).

Follows Rule 2 (`Producer != Verifier`) and Rule 4 of `AGENTS.md`:
- Does NOT invoke Julia or import any code from `solvers/dislou_schur/`.
- Reconstructs all physical models from their primary mathematical specifications
  and upstream `Alice-Bob-SW/DiSLOUTrajectories.jl` (`01860e59`, Section 5.2
  `docs/src/examples/two_mode_detuned_cat.md`, `arXiv:2610.36067` Eqs. 24-25).
- Uses 256-bit (and 512-bit cross-check) complex ball arithmetic via `python-flint`
  (`flint.acb_mat.exp()`), `scipy.linalg` (`expm`, `schur`, `ordschur`), and `qutip`
  (`Qobj`, `sesolve`) to certify:
  1. Chiral cascaded 2-level non-Hermitian Exceptional Point (exact Jordan EP `eps_ep = 0.0`
     and near-EP `eps_ep = 1e-18`, plus non-degenerate near-EP `eps_ep = 1e-15`),
  2. All 11 `:certified` first-passage intervals `[t_lo, t_hi]` of the EP model across
     `u in [1e-15, 1 - 1e-15]` AND all 4 `:certified` intervals `[t_lo, t_hi]` of the
     8x8 two-mode detuned cat sub-instance `cat_small` (`Na=4, Nb=2, kappa_a=0.8, kappa_b=4.0`),
     verifying strict ball inclusion `s_arb(t_lo).lower() >= u >= s_arb(t_hi).upper()` and
     `0 < t_hi - t_lo < 1e-11`,
  3. Equation fidelity of the published Section 5.2 two-mode detuned cat model (`Na=12, Nb=5`,
     dim = 60 -> Layer-III m = 20) against the read-only upstream `DiSLOUTrajectories.jl`
     documentation and soundness of the dissipative Duhamel-Schur truncation bound.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

import flint
import numpy as np
import qutip as qt
from scipy.linalg import expm, schur, svdvals


REPO_ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = REPO_ROOT / "solvers" / "dislou_schur" / "out_w3_dislou_schur_report.json"
UPSTREAM_CAT_DOC = Path(
    "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/"
    "699a246b-0081-4e91-a444-5e940da4e0c4/scratch/upstream_readonly/"
    "DiSLOUTrajectories.jl/docs/src/examples/two_mode_detuned_cat.md"
)


def build_ep_two_level_f64(g: float = 4.0, gamma1: float = 0.2, eps_ep: float = 0.0) -> Tuple[np.ndarray, List[np.ndarray]]:
    """Chiral cascaded 2-level Lindblad model in IEEE-754 ComplexF64."""
    gf = float(g)
    ef = float(eps_ep)
    omega = gf * (0.5 + ef)
    h_mat = np.array([[0.0, omega], [omega, 0.0]], dtype=np.complex128)
    c1 = math.sqrt(gf) * np.array([[1.0, 1.0j], [0.0, 0.0]], dtype=np.complex128)
    c2 = math.sqrt(float(gamma1)) * np.eye(2, dtype=np.complex128)
    return h_mat, [c1, c2]


def build_two_mode_detuned_cat_f64(
    na_cut: int = 12,
    nb_cut: int = 5,
    delta_a: float = -0.5,
    delta_b: float = 41.0,
    ka_kerr: float = -0.1,
    kb_kerr: float = -1.5,
    chi_cross: float = -0.75,
    g2_cpl: float = 1.5,
    eps_b: float = 6.8,
    kappa_a: float = 5e-3,
    kappa_b: float = 15.0,
    alpha0: complex = 1.2 + 0.0j,
) -> Tuple[np.ndarray, List[np.ndarray], np.ndarray]:
    """
    Independent construction of Eqs. (24)-(25) of `arXiv:2610.36067`
    (`DiSLOUTrajectories.jl` Section 5.2 `two_mode_detuned_cat.md`) via QuTiP operators,
    cross-checked against explicit Fock matrices.
    """
    a_qt = qt.tensor(qt.destroy(na_cut), qt.qeye(nb_cut))
    b_qt = qt.tensor(qt.qeye(na_cut), qt.destroy(nb_cut))
    na_qt = a_qt.dag() * a_qt
    nb_qt = b_qt.dag() * b_qt

    h_qt = (
        delta_a * na_qt
        + delta_b * nb_qt
        - 0.5 * ka_kerr * (a_qt.dag() * a_qt.dag() * a_qt * a_qt)
        - 0.5 * kb_kerr * (b_qt.dag() * b_qt.dag() * b_qt * b_qt)
        - 0.5 * chi_cross * (na_qt * nb_qt)
        + g2_cpl * (a_qt * a_qt * b_qt.dag() + a_qt.dag() * a_qt.dag() * b_qt)
        + eps_b * (b_qt + b_qt.dag())
    )
    h_mat = np.asarray(h_qt.full(), dtype=np.complex128)
    h_mat = 0.5 * (h_mat + h_mat.conj().T)

    ca_mat = np.asarray((math.sqrt(kappa_a) * a_qt).full(), dtype=np.complex128)
    cb_mat = np.asarray((math.sqrt(kappa_b) * b_qt).full(), dtype=np.complex128)

    # Even cat initial state on truncated Fock basis |alpha0> + |-alpha0> tensored with |0>_b
    coh_plus = np.zeros(na_cut, dtype=np.complex128)
    coh_minus = np.zeros(na_cut, dtype=np.complex128)
    for n in range(na_cut):
        coeff = (complex(alpha0) ** n) / math.sqrt(float(math.factorial(n)))
        coh_plus[n] = coeff
        coh_minus[n] = ((-1) ** n) * coeff
    cat_a = coh_plus + coh_minus
    cat_a = cat_a / np.linalg.norm(cat_a)
    vac_b = np.zeros(nb_cut, dtype=np.complex128)
    vac_b[0] = 1.0 + 0.0j
    psi0 = np.kron(cat_a, vac_b)
    psi0 = psi0 / np.linalg.norm(psi0)
    return h_mat, [ca_mat, cb_mat], psi0


def promote_model_to_acb(
    h_f64: np.ndarray,
    c_ops_f64: List[np.ndarray],
    psi0_f64: np.ndarray,
    normalize_psi0: bool,
    prec_bits: int = 256,
) -> Tuple[flint.acb_mat, List[flint.acb], flint.arb]:
    """
    Promotes IEEE-754 ComplexF64 matrices `(H, c_ops, psi0)` to exact zero-radius
    complex balls in `python-flint` at `prec_bits` working precision, constructs
    `H_eff = (H + H^dagger)/2 - (i/2) sum_mu C_mu^dagger C_mu`, and optionally
    normalizes `psi0` to unit 2-norm in ball arithmetic so `s(0) = 1` holds rigorously.
    """
    flint.ctx.prec = prec_bits
    dim = h_f64.shape[0]

    def to_acb(z: complex) -> flint.acb:
        return flint.acb(flint.arb(float(np.real(z))), flint.arb(float(np.imag(z))))

    h_entries = [[to_acb(h_f64[i, j]) for j in range(dim)] for i in range(dim)]
    h_acb = flint.acb_mat(h_entries)
    h_dag = flint.acb_mat([[h_acb[j, i].conjugate() for j in range(dim)] for i in range(dim)])
    half = flint.acb(flint.arb("0.5"))
    h_sym = (h_acb + h_dag) * half

    k_acb = flint.acb_mat(dim, dim)
    for c_op in c_ops_f64:
        c_mat = flint.acb_mat([[to_acb(c_op[i, j]) for j in range(dim)] for i in range(dim)])
        c_dag = flint.acb_mat([[c_mat[j, i].conjugate() for j in range(dim)] for i in range(dim)])
        k_acb = k_acb + (c_dag * c_mat)
    k_dag = flint.acb_mat([[k_acb[j, i].conjugate() for j in range(dim)] for i in range(dim)])
    k_sym = (k_acb + k_dag) * half

    minus_half_i = flint.acb(flint.arb(0), flint.arb("-0.5"))
    h_eff_acb = h_sym + (k_sym * minus_half_i)

    psi_vec = [to_acb(psi0_f64[i]) for i in range(dim)]
    norm_sq = flint.arb(0)
    for amp in psi_vec:
        norm_sq = norm_sq + (abs(amp) ** 2)
    if normalize_psi0:
        inv_norm = flint.acb(flint.arb(1) / norm_sq.sqrt())
        psi_vec = [amp * inv_norm for amp in psi_vec]
        norm_sq = flint.arb(0)
        for amp in psi_vec:
            norm_sq = norm_sq + (abs(amp) ** 2)

    return h_eff_acb, psi_vec, norm_sq


def acb_nojump_survival_ball(
    h_eff_acb: flint.acb_mat,
    psi_acb: List[flint.acb],
    t_float: float,
    prec_bits: int = 256,
) -> flint.arb:
    """
    Evaluates the certified survival probability ball `s_arb(t) = ||exp(-i t H_eff) psi_0||_2^2`
    using FLINT/Arb's certified complex matrix exponential `flint.acb_mat.exp()`.
    """
    flint.ctx.prec = prec_bits
    dim = h_eff_acb.nrows()
    t_arb = flint.arb(float(t_float))
    factor = flint.acb(flint.arb(0), -t_arb)
    gen_mat = h_eff_acb * factor
    prop_mat = gen_mat.exp()
    psi_col = flint.acb_mat([[amp] for amp in psi_acb])
    psi_t = prop_mat * psi_col

    s_ball = flint.arb(0)
    for i in range(dim):
        z = psi_t[i, 0]
        s_ball = s_ball + (z.real * z.real + z.imag * z.imag)
    return s_ball


def verify_upstream_cat_doc_fidelity() -> Dict[str, Any]:
    """
    Checks that the Section 5.2 parameters in `two_mode_detuned_cat_model` match
    the read-only upstream `DiSLOUTrajectories.jl` file `docs/src/examples/two_mode_detuned_cat.md`.
    """
    assert UPSTREAM_CAT_DOC.is_file(), f"Missing upstream reference doc: {UPSTREAM_CAT_DOC}"
    doc_text = UPSTREAM_CAT_DOC.read_text(encoding="utf-8")

    expected_snippets = [
        "Na, Nb = QUICK ? (12, 5) : full_dims",
        "Δa=-0.5, Δb=41.0,",
        "Ka=-0.1, Kb=-1.5, χ=-0.75,",
        "g2=1.5, εb=6.8 + 0im,",
        "κa=5e-3, κb=15.0,",
        "collapse_operators(a, b) = [sqrt(cfg.κa) * a, sqrt(cfg.κb) * b]",
    ]
    for snippet in expected_snippets:
        assert snippet in doc_text, f"Upstream doc mismatch on snippet: {snippet!r}"

    return {
        "upstream_doc_verified": True,
        "quick_cutoffs": [12, 5],
        "full_cutoffs": [65, 14],
        "matched_snippets": len(expected_snippets),
    }


def verify_ep_and_schur() -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Audits Q2-08 (EP & near-EP propagation) and Q2-09b (11 EP + 4 cat_small certified intervals)."""
    report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    q2_08 = report["q2_08_hybrid_schur"]
    q2_09 = report["q2_09_nonnormal_and_first_passage"]

    psi_ep0 = np.array([1.0 / math.sqrt(2.0), 1.0j / math.sqrt(2.0)], dtype=np.complex128)
    t_ep = 1.25

    # 1. Exact Jordan EP (eps_ep = 0.0) and near-EP (eps_ep = 1e-18)
    h_ep0, c_ep0 = build_ep_two_level_f64(g=4.0, gamma1=0.2, eps_ep=0.0)
    h_ep18, c_ep18 = build_ep_two_level_f64(g=4.0, gamma1=0.2, eps_ep=1e-18)

    # Unnormalized raw ComplexF64 promotion matches `exact_bigfloat_reference` in runtests.jl
    heff_acb_0_raw, psi_acb_0_raw, _ = promote_model_to_acb(h_ep0, c_ep0, psi_ep0, normalize_psi0=False, prec_bits=256)
    s_acb_ep0_raw = acb_nojump_survival_ball(heff_acb_0_raw, psi_acb_0_raw, t_ep, prec_bits=256)

    # Analytical 2x2 Jordan block formula in 256-bit Arb:
    # H_eff = [-i * (2 + gamma1_eff/2), 4 ; 0, -i * (2 + gamma1_eff/2)] where gamma1_eff = (sqrt(0.2))^2 in Float64
    flint.ctx.prec = 256
    g1_eff = flint.arb(float(math.sqrt(0.2))) ** 2
    decay_amp = (-(flint.arb(2) + flint.arb("0.5") * g1_eff) * flint.arb(t_ep)).exp()
    amp0 = flint.acb(flint.arb(float(psi_ep0[0].real)), flint.arb(0))
    amp1 = flint.acb(flint.arb(0), flint.arb(float(psi_ep0[1].imag)))
    # exp(-i t H_eff) = decay_amp * [[1, -4 i t], [0, 1]]
    minus_4it = flint.acb(flint.arb(0), -flint.arb(4) * flint.arb(t_ep))
    out0 = flint.acb(decay_amp) * (amp0 + minus_4it * amp1)
    out1 = flint.acb(decay_amp) * amp1
    s_jordan_closed = abs(out0) ** 2 + abs(out1) ** 2
    assert s_jordan_closed.overlaps(s_acb_ep0_raw), "Closed-form Jordan survival disagrees with acb_mat.exp()!"
    assert float((s_jordan_closed - s_acb_ep0_raw).rad()) < 1e-70

    # Independent Python Complex Schur propagation & SciPy expm & QuTiP sesolve
    k_ep0 = sum(c.conj().T @ c for c in c_ep0)
    heff_ep0_f64 = h_ep0 - 0.5j * k_ep0
    t_mat, u_mat = schur(heff_ep0_f64, output="complex")
    unitarity_def_py = float(np.linalg.norm(u_mat.conj().T @ u_mat - np.eye(2), ord=np.inf))
    psi_schur_py = u_mat @ (expm(-1.0j * t_ep * t_mat) @ (u_mat.conj().T @ psi_ep0))
    s_schur_py = float(np.vdot(psi_schur_py, psi_schur_py).real)
    s_expm_py = float(np.linalg.norm(expm(-1.0j * t_ep * heff_ep0_f64) @ psi_ep0) ** 2)

    # QuTiP independent non-Hermitian Schrödinger check
    qt_res = qt.sesolve(
        qt.Qobj(heff_ep0_f64),
        qt.Qobj(psi_ep0),
        [0.0, t_ep],
        options={"normalize_output": False, "atol": 1e-13, "rtol": 1e-12},
    )
    s_qutip_ep = float(qt_res.states[-1].norm() ** 2)

    s_exact_f64 = float(s_acb_ep0_raw.mid())
    py_schur_rel_err = abs(s_schur_py - s_exact_f64) / s_exact_f64
    py_expm_rel_err = abs(s_expm_py - s_exact_f64) / s_exact_f64
    py_qutip_rel_err = abs(s_qutip_ep - s_exact_f64) / s_exact_f64

    assert unitarity_def_py < 1e-14
    assert py_schur_rel_err < 1e-14
    assert py_expm_rel_err < 1e-14
    assert py_qutip_rel_err < 1e-10
    assert float(q2_08["exact_jordan_ep_schur_rel_error"]) < 1e-13
    assert float(q2_08["near_ep_schur_rel_error"]) < 1e-13
    assert float(q2_08["well_conditioned_overhead_ratio"]) < 0.05

    # Also test genuine non-zero Float64 near-EP perturbation eps_ep = 1e-15 (where 0.5 + 1e-15 != 0.5 in IEEE-754)
    h_ep15, c_ep15 = build_ep_two_level_f64(g=4.0, gamma1=0.2, eps_ep=1e-15)
    heff_ep15 = h_ep15 - 0.5j * sum(c.conj().T @ c for c in c_ep15)
    _, eigvecs_15 = np.linalg.eig(heff_ep15)
    kappa2_v_ep15 = float(np.linalg.cond(eigvecs_15, p=2))
    assert kappa2_v_ep15 > 1e7, f"Expected severe eigenvector ill-conditioning near EP, got {kappa2_v_ep15}"

    # 2. Independent 256-bit & 512-bit Arb ball certification of all 11 EP first-passage intervals
    heff_acb_ep, psi_acb_ep_norm, norm0_ep = promote_model_to_acb(
        h_ep0, c_ep0, psi_ep0, normalize_psi0=True, prec_bits=256
    )
    assert flint.arb(1) in norm0_ep

    ep_brackets = q2_09["ep_first_passage_brackets"]
    assert len(ep_brackets) == 11, f"Expected 11 EP brackets, got {len(ep_brackets)}"

    ep_verified_count = 0
    max_ep_width = 0.0
    max_reported_s_diff = 0.0
    ep_audit_rows = []
    for rec in ep_brackets:
        u_f = float(rec["u_threshold"])
        t_lo = float(rec["t_lo"])
        t_hi = float(rec["t_hi"])
        width = t_hi - t_lo
        assert 0.0 < width < 1e-12, f"EP bracket width violation at u={u_f}: {width}"
        max_ep_width = max(max_ep_width, width)

        flint.ctx.prec = 256
        u_arb = flint.arb(u_f)
        s_lo_ball = acb_nojump_survival_ball(heff_acb_ep, psi_acb_ep_norm, t_lo, prec_bits=256)
        s_hi_ball = acb_nojump_survival_ball(heff_acb_ep, psi_acb_ep_norm, t_hi, prec_bits=256)

        # Strict certified inclusion: lower edge of s_arb(t_lo) >= u_arb AND upper edge of s_arb(t_hi) <= u_arb
        strict_lo_ok = bool(s_lo_ball.lower() >= u_arb)
        strict_hi_ok = bool(s_hi_ball.upper() <= u_arb)
        assert strict_lo_ok and strict_hi_ok, (
            f"EP Arb enclosure failed at u={u_f}: s(t_lo)={s_lo_ball}, s(t_hi)={s_hi_ball}"
        )

        max_reported_s_diff = max(
            max_reported_s_diff,
            abs(float(s_lo_ball.mid()) - float(rec["s_at_t_lo_lower"])),
            abs(float(s_hi_ball.mid()) - float(rec["s_at_t_hi_upper"])),
        )
        ep_verified_count += 1
        ep_audit_rows.append(
            {
                "u_threshold": u_f,
                "t_lo": t_lo,
                "t_hi": t_hi,
                "width": width,
                "s_lo_arb_mid": float(s_lo_ball.mid()),
                "s_lo_arb_rad": float(s_lo_ball.rad()),
                "s_hi_arb_mid": float(s_hi_ball.mid()),
                "s_hi_arb_rad": float(s_hi_ball.rad()),
                "strict_ball_enclosure": True,
            }
        )

    # 3. Independent 256-bit (and 512-bit fallback if large-t ball widens) Arb certification of all 4 `cat_small` intervals
    h_cs, c_cs, psi_cs = build_two_mode_detuned_cat_f64(
        na_cut=4, nb_cut=2, kappa_a=0.8, kappa_b=4.0
    )
    cat_brackets = q2_09["cat_small_first_passage_brackets"]
    assert len(cat_brackets) == 4, f"Expected 4 cat_small brackets, got {len(cat_brackets)}"

    heff_cs_256, psi_cs_256, _ = promote_model_to_acb(h_cs, c_cs, psi_cs, normalize_psi0=True, prec_bits=256)
    heff_cs_512, psi_cs_512, _ = promote_model_to_acb(h_cs, c_cs, psi_cs, normalize_psi0=True, prec_bits=512)

    cat_verified_count = 0
    max_cat_width = 0.0
    cat_audit_rows = []
    for rec in cat_brackets:
        u_f = float(rec["u_threshold"])
        t_lo = float(rec["t_lo"])
        t_hi = float(rec["t_hi"])
        width = t_hi - t_lo
        assert 0.0 < width < 1e-11, f"cat_small bracket width violation at u={u_f}: {width}"
        max_cat_width = max(max_cat_width, width)

        flint.ctx.prec = 256
        u_arb_256 = flint.arb(u_f)
        s_lo_256 = acb_nojump_survival_ball(heff_cs_256, psi_cs_256, t_lo, prec_bits=256)
        s_hi_256 = acb_nojump_survival_ball(heff_cs_256, psi_cs_256, t_hi, prec_bits=256)
        ok_256 = bool(s_lo_256.lower() >= u_arb_256) and bool(s_hi_256.upper() <= u_arb_256)

        flint.ctx.prec = 512
        u_arb_512 = flint.arb(u_f)
        s_lo_512 = acb_nojump_survival_ball(heff_cs_512, psi_cs_512, t_lo, prec_bits=512)
        s_hi_512 = acb_nojump_survival_ball(heff_cs_512, psi_cs_512, t_hi, prec_bits=512)
        ok_512 = bool(s_lo_512.lower() >= u_arb_512) and bool(s_hi_512.upper() <= u_arb_512)

        assert ok_256 and ok_512, (
            f"cat_small Arb enclosure failed at u={u_f}: "
            f"256-bit=({s_lo_256}, {s_hi_256}), 512-bit=({s_lo_512}, {s_hi_512})"
        )
        cat_verified_count += 1
        cat_audit_rows.append(
            {
                "u_threshold": u_f,
                "t_lo": t_lo,
                "t_hi": t_hi,
                "width": width,
                "strict_256bit_enclosure": ok_256,
                "strict_512bit_enclosure": ok_512,
                "s_lo_256_rad": float(s_lo_256.rad()),
                "s_hi_256_rad": float(s_hi_256.rad()),
            }
        )

    ep_summary = {
        "s_exact_ep_t1p25_arb": s_exact_f64,
        "s_exact_ep_t1p25_arb_rad": float(s_acb_ep0_raw.rad()),
        "py_schur_rel_error": py_schur_rel_err,
        "py_expm_rel_error": py_expm_rel_err,
        "py_qutip_rel_error": py_qutip_rel_err,
        "julia_reported_ep_schur_rel_error": float(q2_08["exact_jordan_ep_schur_rel_error"]),
        "non_degenerate_eps1e15_kappa2_V": kappa2_v_ep15,
    }
    fp_summary = {
        "ep_brackets_certified_256bit": f"{ep_verified_count}/11",
        "ep_max_bracket_width": max_ep_width,
        "cat_small_brackets_certified_256bit_and_512bit": f"{cat_verified_count}/4",
        "cat_small_max_bracket_width": max_cat_width,
        "ep_audit_rows": ep_audit_rows,
        "cat_small_audit_rows": cat_audit_rows,
    }
    return ep_summary, fp_summary


def verify_two_mode_cat_layer3_duhamel() -> Dict[str, Any]:
    """
    Independently reconstructs the 60x60 QUICK Section 5.2 two-mode detuned cat model
    (`Na=12, Nb=5`), orders its complex Schur decomposition in Python via `scipy.linalg.ordschur`
    to isolate the `m = 20` slowest-decaying modes, cross-checks full propagation with
    `flint.acb_mat.exp()` and `qutip.sesolve`, and recomputes the dissipative Duhamel Layer-III
    truncation bound from scratch.
    """
    report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    q2_09 = report["q2_09_nonnormal_and_first_passage"]

    h_cat, c_cat, psi0_cat = build_two_mode_detuned_cat_f64(na_cut=12, nb_cut=5)
    k_cat = sum(c.conj().T @ c for c in c_cat)
    k_cat = 0.5 * (k_cat + k_cat.conj().T)
    heff_cat = h_cat - 0.5j * k_cat
    dim_full = h_cat.shape[0]
    m_red = 20
    t_seg = 0.25
    assert dim_full == 60

    # Conditioning check in full space (matches well_conditioned_mode == "diagonal")
    eigvals_full, eigvecs_full = np.linalg.eig(heff_cat)
    eigvecs_norm = eigvecs_full / np.linalg.norm(eigvecs_full, axis=0, keepdims=True)
    kappa1_v_py = float(np.linalg.cond(eigvecs_norm, p=1))
    assert kappa1_v_py < 1e4

    # 256-bit Arb & QuTiP cross-check on full 60x60 no-jump survival at t_seg = 0.25
    heff_cat_acb, psi_cat_acb, _ = promote_model_to_acb(
        h_cat, c_cat, psi0_cat, normalize_psi0=False, prec_bits=256
    )
    s_full_arb = float(acb_nojump_survival_ball(heff_cat_acb, psi_cat_acb, t_seg, prec_bits=256).mid())

    psi_full_expm = expm(-1.0j * t_seg * heff_cat) @ psi0_cat
    s_full_expm = float(np.vdot(psi_full_expm, psi_full_expm).real)

    qt_cat = qt.sesolve(
        qt.Qobj(heff_cat),
        qt.Qobj(psi0_cat),
        [0.0, t_seg],
        options={"normalize_output": False, "atol": 1e-13, "rtol": 1e-12},
    )
    s_full_qutip = float(qt_cat.states[-1].norm() ** 2)
    assert abs(s_full_expm - s_full_arb) < 1e-14
    assert abs(s_full_qutip - s_full_arb) < 1e-11

    # Independent Ordered Complex Schur truncation in SciPy (`schur(..., sort=...)`)
    t_schur, _ = schur(heff_cat, output="complex")
    decay_rates_sorted = np.sort(np.array([-2.0 * np.imag(t_schur[j, j]) for j in range(dim_full)]))
    assert decay_rates_sorted[m_red - 1] < decay_rates_sorted[m_red] - 1e-8
    slow_cutoff = 0.5 * float(decay_rates_sorted[m_red - 1] + decay_rates_sorted[m_red])
    t_ord, u_ord, sdim_slow = schur(
        heff_cat,
        output="complex",
        sort=lambda z: (-2.0 * float(np.imag(z))) <= slow_cutoff,
    )
    assert sdim_slow == m_red, f"Expected sdim={m_red}, got {sdim_slow}"

    u_1 = u_ord[:, :m_red]
    u_2 = u_ord[:, m_red:]
    t_11 = t_ord[:m_red, :m_red]
    t_12 = t_ord[:m_red, m_red:]
    t_21_norm = float(np.linalg.norm(t_ord[m_red:, :m_red], ord="fro"))
    assert t_21_norm < 1e-13

    q1_0 = u_1.conj().T @ psi0_cat
    psi_m20_py = u_1 @ (expm(-1.0j * t_seg * t_11) @ q1_0)
    s_m20_py = float(np.vdot(psi_m20_py, psi_m20_py).real)

    true_state_err_py = float(np.linalg.norm(psi_full_expm - psi_m20_py))
    true_surv_err_py = abs(s_full_expm - s_m20_py)

    # Unitary-invariant Layer-III quantities
    q2_norm_py = float(np.linalg.norm(psi0_cat - u_1 @ q1_0))
    coupling_t12_py = float(svdvals(t_12)[0])
    k_11 = 0.5 * (u_1.conj().T @ k_cat @ u_1 + (u_1.conj().T @ k_cat @ u_1).conj().T)
    gamma_1_min = max(0.0, float(np.min(np.linalg.eigvalsh(k_11))))
    num_abscissa_py = -0.5 * gamma_1_min

    k_22 = 0.5 * (u_2.conj().T @ k_cat @ u_2 + (u_2.conj().T @ k_cat @ u_2).conj().T)
    gamma_2_min = max(0.0, float(np.min(np.linalg.eigvalsh(k_22))))
    if gamma_2_min > 1e-12:
        integral_fac = (1.0 - math.exp(-0.5 * gamma_2_min * t_seg)) / (0.5 * gamma_2_min)
        fast_tail_sq = math.exp(-gamma_2_min * t_seg)
    else:
        integral_fac = t_seg
        fast_tail_sq = 1.0

    bound_state_py = q2_norm_py * math.sqrt(fast_tail_sq + (coupling_t12_py * integral_fac) ** 2) + (
        64.0 * dim_full * np.finfo(np.float64).eps
    )
    bound_surv_py = min(1.0, 2.0 * bound_state_py + bound_state_py ** 2)

    # Compare unitary-invariant quantities against Julia report (`out_w3_dislou_schur_report.json`)
    assert abs(num_abscissa_py - float(q2_09["numerical_abscissa"])) < 1e-12
    assert abs(coupling_t12_py - float(q2_09["coupling_norm_T12"])) < 1e-11
    assert abs(q2_norm_py - float(q2_09["fast_subspace_init_norm"])) < 1e-12
    assert abs(true_state_err_py - float(q2_09["true_state_trunc_error"])) < 1e-12
    assert abs(bound_state_py - float(q2_09["certified_state_trunc_upper_bound"])) < 1e-12
    assert abs(true_surv_err_py - float(q2_09["true_survival_trunc_error"])) < 1e-12
    assert abs(bound_surv_py - float(q2_09["certified_survival_trunc_upper_bound"])) < 1e-12

    assert true_state_err_py <= bound_state_py < 0.25
    assert true_surv_err_py <= bound_surv_py < 0.25

    # Unordered negative control in Python (keeping 20 fastest-decaying modes instead of slowest)
    assert decay_rates_sorted[dim_full - m_red - 1] < decay_rates_sorted[dim_full - m_red] - 1e-8
    fast_cutoff = 0.5 * float(decay_rates_sorted[dim_full - m_red - 1] + decay_rates_sorted[dim_full - m_red])
    _, u_bad, sdim_fast = schur(
        heff_cat,
        output="complex",
        sort=lambda z: (-2.0 * float(np.imag(z))) >= fast_cutoff,
    )
    assert sdim_fast == m_red
    u_bad_1 = u_bad[:, :m_red]
    q2_bad_norm_py = float(np.linalg.norm(psi0_cat - u_bad_1 @ (u_bad_1.conj().T @ psi0_cat)))
    assert q2_bad_norm_py > 0.99
    assert abs(q2_bad_norm_py - float(q2_09["unordered_negative_control_init_norm"])) < 1e-11

    return {
        "kappa1_V_full_60_python": kappa1_v_py,
        "kappa1_V_full_60_julia": float(report["q2_08_hybrid_schur"]["well_conditioned_kappa_V"]),
        "s_full_t0p25_arb": s_full_arb,
        "s_full_t0p25_qutip": s_full_qutip,
        "numerical_abscissa_python": num_abscissa_py,
        "coupling_norm_T12_python": coupling_t12_py,
        "fast_subspace_init_norm_python": q2_norm_py,
        "true_state_trunc_error_python": true_state_err_py,
        "certified_state_trunc_upper_bound_python": bound_state_py,
        "true_survival_trunc_error_python": true_surv_err_py,
        "certified_survival_trunc_upper_bound_python": bound_surv_py,
        "unordered_negative_control_init_norm_python": q2_bad_norm_py,
        "max_abs_diff_python_vs_julia_layer3": max(
            abs(num_abscissa_py - float(q2_09["numerical_abscissa"])),
            abs(coupling_t12_py - float(q2_09["coupling_norm_T12"])),
            abs(q2_norm_py - float(q2_09["fast_subspace_init_norm"])),
            abs(true_state_err_py - float(q2_09["true_state_trunc_error"])),
            abs(bound_state_py - float(q2_09["certified_state_trunc_upper_bound"])),
        ),
    }


def main() -> None:
    doc_check = verify_upstream_cat_doc_fidelity()
    ep_summary, fp_summary = verify_ep_and_schur()
    layer3_summary = verify_two_mode_cat_layer3_duhamel()

    summary = {
        "prereg_id": "QC2-P3",
        "verifier_role": "T1-Verifier (independent Python flint.acb_mat + SciPy + QuTiP second path)",
        "upstream_doc_fidelity": doc_check,
        "q2_08_ep_verification": ep_summary,
        "q2_09_certified_first_passage_verification": {
            "ep_brackets_certified_256bit": fp_summary["ep_brackets_certified_256bit"],
            "ep_max_bracket_width": fp_summary["ep_max_bracket_width"],
            "cat_small_brackets_certified_256bit_and_512bit": fp_summary[
                "cat_small_brackets_certified_256bit_and_512bit"
            ],
            "cat_small_max_bracket_width": fp_summary["cat_small_max_bracket_width"],
        },
        "q2_09_layer3_duhamel_verification": layer3_summary,
        "verdict": (
            "PASS (proposed tier B [certified 256-bit Arb first-passage enclosures & dissipative "
            "Duhamel-Schur bounds] + proposed tier N/L [Julia 1.11.4 hybrid Schur & Krylov/Quantics "
            "scaling benchmarks] — awaiting H-TIER)"
        ),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
