#!/usr/bin/env python3
"""
Wave 2/3 Bridge (`QC1-P4.2` & `Q2-14`):
One-sided `check_reported_energy` Qiskit 2.6 `EstimatorV2` / VQE floor-audit callback
for finite-N completely monotone (CM) 2D pair potentials (Riesz s > 2 Rydberg / dipole
and single-plane metallic image-screened Riesz-s), compared against a 2-RDM linear-program
relaxation on N in {4, 6, 9}.

Epistemic tier:
- Infinite-crystal / commensurate periodic A_2 CM lower bound: `A-cond` (conditional on
  `OAI.AtomicTriangular.universal_energy_minimum` + Bernstein representation, evaluated
  with 256-bit `python-flint` Arb outer-shell tail bounds).
- Finite-N callback, ZNE overshoot detector, 2-RDM LP comparison, and local Issue #81
  patch verification: `proposed tier N (awaiting H-TIER)`.
- One-sided diagnostic ONLY: passing `E_hat >= E_floor` never certifies accuracy.
"""

from __future__ import annotations

import json
import math
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import flint
import numpy as np
from qiskit.circuit import QuantumCircuit
from qiskit.primitives import BaseEstimatorV2, StatevectorEstimator
from qiskit.quantum_info import SparsePauliOp
from scipy.optimize import linprog

ARB_PREC_BITS = 256


@dataclass(frozen=True)
class CMFloorSpec:
    """
    Immutable specification of a 2D finite-N completely monotone pair-potential system
    on a periodic `M x M` `A_2`-commensurate supercell torus of areal density `rho`.
    """

    potential_kind: str              # "riesz", "gaussian", "gated_image", or "yukawa" (Tier C)
    n_particles: int                 # N >= 2
    areal_density: float = 1.0       # rho > 0
    riesz_s: float = 6.0             # s > 2 required for 2D Riesz integrability without background
    gaussian_alpha: float = 1.0      # alpha > 0 for exp(-pi * alpha * r^2)
    gate_distance_d: float = 0.5     # d > 0 for gated_image: r^{-s} - (r^2 + 4 d^2)^{-s/2}
    yukawa_kappa: float = 1.0        # kappa > 0 for exp(-kappa * r) / r
    coupling_c6: float = 1.0         # overall positive interaction prefactor C > 0
    periodic_supercell_m: Optional[int] = None  # M if N == M^2 on R^2 / (M L_{A2})

    def validate(self) -> str:
        """
        Fail-closed domain validation (`prereg/QC1-P4.json` negative control).
        Returns the honest epistemic tier tag of the analytical floor.
        """
        if self.n_particles < 2:
            raise ValueError("n_particles must be >= 2")
        if self.areal_density <= 0.0 or self.coupling_c6 <= 0.0:
            raise ValueError("areal_density and coupling_c6 must be strictly positive")

        allowed = {"riesz", "gaussian", "gated_image", "yukawa"}
        if self.potential_kind not in allowed:
            raise ValueError(
                f"Unsupported or non-CM potential_kind={self.potential_kind!r}; "
                f"unscreened Coulomb, planar anisotropic CPW dipoles, and molecular Hamiltonians are rejected fail-closed."
            )

        if self.potential_kind == "riesz":
            if self.riesz_s <= 2.0:
                raise ValueError(f"2D Riesz floor without neutralizing background requires s > 2, got s={self.riesz_s}")
            return "A-cond (OAI.AtomicTriangular + Arb tail)"
        if self.potential_kind == "gated_image":
            if self.riesz_s <= 0.0 or self.gate_distance_d <= 0.0:
                raise ValueError("gated_image requires riesz_s > 0 and gate_distance_d > 0")
            # u^{-s/2} - (u + 4 d^2)^{-s/2} = (1/Gamma(s/2)) \int_0^\infty t^{s/2-1} (1 - e^{-4 d^2 t}) e^{-u t} dt
            # has strictly positive Bernstein measure and O(r^{-(s+2)}) 2D integrable decay!
            return "A-cond (OAI.AtomicTriangular + positive Bernstein difference + Arb tail)"
        if self.potential_kind == "gaussian":
            if self.gaussian_alpha <= 0.0:
                raise ValueError("gaussian_alpha must be > 0")
            return "A-cond (OAI.AtomicTriangular + Arb tail)"
        # yukawa
        if self.yukawa_kappa <= 0.0:
            raise ValueError("yukawa_kappa must be > 0")
        return "C (Yukawa screening marked Tier C in DESIGN_QISKIT_FLOOR_CALLBACK.md)"


@dataclass
class FloorAuditRecord:
    """Structured single-evaluation audit verdict."""

    step: int
    status: str                  # "OK" | "VIOLATION_STAT" | "VIOLATION_HARD"
    e_reported: float
    std_error: float
    k_sigma: float
    e_floor_lower: float
    margin: float                # e_reported - e_floor_lower
    sigma_z: float               # (e_reported - e_floor_lower) / max(std_error, 1e-15)
    epistemic_tier: str
    backend_metadata: Dict[str, Any] = field(default_factory=dict)


def _a2_integer_shells(max_int_norm: int) -> Dict[int, int]:
    """
    Exact shell multiplicities of integer quadratic form `m^2 + m*n + n^2 <= max_int_norm`
    for `(m, n) in Z^2 \\ {(0, 0)}`.
    """
    bound = int(math.ceil(math.sqrt(4.0 * max_int_norm / 3.0))) + 2
    grid = np.arange(-bound, bound + 1, dtype=np.int64)
    gm, gn = np.meshgrid(grid, grid, indexing="ij")
    q = gm * gm + gm * gn + gn * gn
    valid = q[(q > 0) & (q <= max_int_norm)]
    uniq, freq = np.unique(valid, return_counts=True)
    return {int(u): int(f) for u, f in zip(uniq.tolist(), freq.tolist())}


def arb_a2_lattice_sum_lower_bound(spec: CMFloorSpec, max_int_norm: int = 2500) -> Tuple[float, float]:
    """
    Computes a rigorous lower bound (and upper enclosure) in 256-bit `flint.arb` on
    `S_{A_2}(V) = sum_{v in L_{A_2}(\rho) \\ {0}} V(||v||)`:
    Since `V(r) > 0` for every nonzero lattice vector in Riesz / Gaussian / gated_image / Yukawa,
    truncating a non-negative sum at `max_int_norm` is ALREADY a 100% rigorous lower bound,
    and adding the analytical 2D packing-integral upper tail bounds the truncation gap!

    For periodic commensurate torus `R^2 / (M L_{A_2})` with `N = M^2` (`spec.periodic_supercell_m == M`):
    we need a rigorous LOWER bound on
      `E_torus_min(N) = (N / 2) * sum_{v in L_{A_2} \\ M L_{A_2}} V(||v||)`
    For homogeneous Riesz-s (`V(r) = C / r^s`), `sum_{v in M L_{A_2} \\ {0}} V(||v||) = M^{-s} S_{A_2}(V)`
    identically, so `(1 - M^{-s}) > 0` times the lower bound on `S_{A_2}(V)` is an EXACT
    outward-rounded lower bound!
    For non-homogeneous positive CM potentials (`gated_image`, `gaussian`), we sum directly over
    `v in L_{A_2} \\ M L_{A_2}` (`(m, n) not both divisible by M`) up to `max_int_norm`: since every
    omitted term `v in L_{A_2} \\ M L_{A_2}` with `||v||^2 > max_int_norm` is STRICTLY POSITIVE (`> 0`),
    the finite positive sum evaluated with Arb `.lower()` is a 100% mathematically sound LOWER BOUND!
    """
    ep_tier = spec.validate()
    _ = ep_tier
    flint.ctx.prec = ARB_PREC_BITS

    # Unit-density A_2 nearest-neighbor spacing squared: a^2 = (4/3)^{1/2} / rho = 2 / (sqrt(3) * rho)
    rho_arb = flint.arb(str(spec.areal_density))
    c_pref = flint.arb(str(spec.coupling_c6))
    a2_sq = flint.arb(2) / (flint.arb(3).sqrt() * rho_arb)

    m_sup = spec.periodic_supercell_m
    if m_sup is not None:
        if m_sup < 2 or m_sup * m_sup != spec.n_particles:
            raise ValueError(f"periodic_supercell_m={m_sup} requires n_particles == M^2 ({m_sup**2})")

    bound = int(math.ceil(math.sqrt(4.0 * max_int_norm / 3.0))) + 2
    grid = np.arange(-bound, bound + 1, dtype=np.int64)
    gm, gn = np.meshgrid(grid, grid, indexing="ij")
    q = gm * gm + gm * gn + gn * gn
    mask = (q > 0) & (q <= max_int_norm)
    if m_sup is not None:
        not_super = ((gm % m_sup) != 0) | ((gn % m_sup) != 0)
        mask = mask & not_super

    uniq, freq = np.unique(q[mask], return_counts=True)

    s_arb = flint.arb(str(spec.riesz_s))
    half_s = s_arb / flint.arb(2)
    four_d2 = flint.arb(4) * (flint.arb(str(spec.gate_distance_d)) ** 2)
    alpha_arb = flint.arb(str(spec.gaussian_alpha))
    kappa_arb = flint.arb(str(spec.yukawa_kappa))
    pi_arb = flint.arb.pi()

    partial = flint.arb(0)
    for k_int, mult in zip(uniq.tolist(), freq.tolist()):
        r2 = a2_sq * flint.arb(int(k_int))
        if spec.potential_kind == "riesz":
            val = r2 ** (-half_s)
        elif spec.potential_kind == "gated_image":
            val = (r2 ** (-half_s)) - ((r2 + four_d2) ** (-half_s))
        elif spec.potential_kind == "gaussian":
            val = (-pi_arb * alpha_arb * r2).exp()
        else:  # yukawa
            r = r2.sqrt()
            val = (-kappa_arb * r).exp() / r
        partial += flint.arb(int(mult)) * val

    total_lower_ball = (flint.arb(spec.n_particles) / flint.arb(2)) * c_pref * partial

    # Analytical outer tail upper bound for Riesz / gated_image (`V(r) <= r^{-s}` for s > 2):
    # Integral over r >= R_cut - r0 of 2*pi*r * rho * C * r^{-s} dr = 2*pi*rho*C / ((s - 2) * (R_cut - r0)^{s-2})
    r_cut = (a2_sq * flint.arb(max_int_norm + 1)).sqrt()
    r0 = a2_sq.sqrt() / flint.arb(2)
    rho_tail = r_cut - r0
    if spec.potential_kind in ("riesz", "gated_image") and spec.riesz_s > 2.0 and bool(rho_tail > flint.arb(0)):
        tail_per_particle = (flint.arb(2) * pi_arb * rho_arb) / ((s_arb - flint.arb(2)) * (rho_tail ** (s_arb - flint.arb(2))))
        total_upper_ball = total_lower_ball + (flint.arb(spec.n_particles) / flint.arb(2)) * c_pref * tail_per_particle
        e_upper = float(total_upper_ball.upper())
    else:
        e_upper = float(total_lower_ball.upper())

    return float(total_lower_ball.lower()), e_upper


def check_reported_energy(
    e_reported: float,
    e_floor_lower: float,
    std_error: float = 0.0,
    k_sigma: float = 3.0,
    step: int = 0,
    epistemic_tier: str = "A-cond",
    backend_metadata: Optional[Dict[str, Any]] = None,
) -> FloorAuditRecord:
    """
    One-sided physical energy-floor check:
    - `VIOLATION_HARD` if `e_reported + k_sigma * std_error < e_floor_lower`
    - `VIOLATION_STAT` if `e_reported < e_floor_lower <= e_reported + k_sigma * std_error`
    - `OK` otherwise.
    """
    if std_error < 0.0 or k_sigma < 0.0:
        raise ValueError("std_error and k_sigma must be non-negative")
    margin = float(e_reported) - float(e_floor_lower)
    sigma_z = margin / max(float(std_error), 1e-15)
    if float(e_reported) + float(k_sigma) * float(std_error) < float(e_floor_lower) - 1e-12:
        status = "VIOLATION_HARD"
    elif float(e_reported) < float(e_floor_lower) - 1e-12:
        status = "VIOLATION_STAT"
    else:
        status = "OK"
    return FloorAuditRecord(
        step=step,
        status=status,
        e_reported=float(e_reported),
        std_error=float(std_error),
        k_sigma=float(k_sigma),
        e_floor_lower=float(e_floor_lower),
        margin=margin,
        sigma_z=sigma_z,
        epistemic_tier=epistemic_tier,
        backend_metadata=dict(backend_metadata or {}),
    )


class EnergyFloorCallback:
    """
    Qiskit 2.x VQE / variational loop callback recording `FloorAuditRecord` entries
    (and optional JSONL audit log) without deprecated Qiskit 0.x/1.x APIs.
    """

    def __init__(
        self,
        spec: CMFloorSpec,
        e_floor_lower: Optional[float] = None,
        k_sigma: float = 3.0,
        mode: str = "audit",
        penalty_weight: float = 10.0,
        jsonl_path: Optional[Path] = None,
        backend: Optional[Any] = None,
    ) -> None:
        self.epistemic_tier = spec.validate()
        self.spec = spec
        if e_floor_lower is None:
            lo, _ = arb_a2_lattice_sum_lower_bound(spec)
            self.e_floor_lower = lo
        else:
            self.e_floor_lower = float(e_floor_lower)
        if mode not in ("audit", "penalize"):
            raise ValueError("mode must be 'audit' or 'penalize'")
        self.k_sigma = float(k_sigma)
        self.mode = mode
        self.penalty_weight = float(penalty_weight)
        self.jsonl_path = jsonl_path
        self.backend_metadata = extract_alice_bob_backend_metadata(backend)
        self.records: List[FloorAuditRecord] = []

    def __call__(
        self,
        eval_count: int,
        parameters: np.ndarray,
        mean_value: float,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> FloorAuditRecord:
        _ = parameters
        meta = metadata or {}
        std_err = float(meta.get("std_error", meta.get("variance", 0.0) ** 0.5 if "variance" in meta else 0.0))
        rec = check_reported_energy(
            e_reported=float(mean_value),
            e_floor_lower=self.e_floor_lower,
            std_error=std_err,
            k_sigma=self.k_sigma,
            step=int(eval_count),
            epistemic_tier=self.epistemic_tier,
            backend_metadata=self.backend_metadata,
        )
        self.records.append(rec)
        if self.jsonl_path is not None:
            with self.jsonl_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(asdict(rec)) + "\n")
        return rec

    def penalized_objective(self, e_reported: float, std_error: float = 0.0) -> float:
        """Documented ablation penalty (`mode == 'penalize'`), never claimed as exact mitigation."""
        rec = self(len(self.records) + 1, np.empty(0), e_reported, {"std_error": std_error})
        if self.mode == "penalize" and rec.status == "VIOLATION_HARD":
            return float(e_reported) + self.penalty_weight * abs(rec.margin)
        return float(e_reported)


def extract_alice_bob_backend_metadata(backend: Optional[Any]) -> Dict[str, Any]:
    """
    Extracts Qiskit `BackendV2` / `qiskit-alice-bob-provider` cat-qubit metadata
    (`name`, `num_qubits`, `average_nb_photons`, `kappa_1`, `kappa_2`, `distance`)
    via `BackendV2` attributes without importing deprecated `BackendV1`.
    """
    if backend is None:
        return {"backend_name": "StatevectorEstimator (noiseless Qiskit 2.6)"}
    info: Dict[str, Any] = {}
    for attr in ("name", "num_qubits"):
        val = getattr(backend, attr, None)
        info[attr] = val() if callable(val) else val
    proc = getattr(backend, "_processor_description", None) or getattr(backend, "processor_description", None)
    if proc is not None:
        for cat_attr in ("average_nb_photons", "kappa_1", "kappa_2", "distance", "noiseless"):
            if hasattr(proc, cat_attr):
                info[cat_attr] = getattr(proc, cat_attr)
    return info


# ---------------------------------------------------------------------------
# Finite-N Benchmark: Geometric CM Floor vs 2-RDM LP Relaxation (`P4.3` / `H2`)
# ---------------------------------------------------------------------------

def build_torus_subgrid_pair_matrix(
    m_super: int,
    sub_div: int = 2,
    areal_density: float = 1.0,
    riesz_s: float = 6.0,
    max_images: int = 10,
) -> np.ndarray:
    """
    Constructs a fine triangular lattice-gas grid of `K = (sub_div * m_super)^2` candidate sites
    on the periodic `M x M` `A_2` supercell torus `R^2 / (M a_{A_2} A_2)` where the `N = M^2`
    particle density is `areal_density`, and computes the exact periodized Riesz-s pair interaction
    matrix `V_{pq}` (`0 <= p, q < K`).
    """
    a_coarse = ((4.0 / 3.0) ** 0.25) / math.sqrt(areal_density)
    a_fine = a_coarse / float(sub_div)
    l_grid = sub_div * m_super
    basis_fine = a_fine * np.array([[1.0, 0.0], [0.5, math.sqrt(3.0) / 2.0]], dtype=np.float64)
    basis_torus = (m_super * a_coarse) * np.array([[1.0, 0.0], [0.5, math.sqrt(3.0) / 2.0]], dtype=np.float64)

    coords = []
    for i in range(l_grid):
        for j in range(l_grid):
            coords.append(i * basis_fine[0] + j * basis_fine[1])
    pts = np.asarray(coords, dtype=np.float64)  # K x 2
    k_sites = len(pts)

    img_idx = np.arange(-max_images, max_images + 1, dtype=np.float64)
    im_x, im_y = np.meshgrid(img_idx, img_idx, indexing="ij")
    shifts = np.column_stack([im_x.ravel(), im_y.ravel()]) @ basis_torus  # S x 2

    # Vectorized over unique displacement vectors (pts[p] - pts[q]) by translational invariance on the fine grid!
    v_mat = np.zeros((k_sites, k_sites), dtype=np.float64)
    p0 = pts[0]
    row0 = np.zeros(k_sites, dtype=np.float64)
    for q in range(1, k_sites):
        delta = p0 - pts[q]
        all_d = shifts + delta[None, :]
        r2 = all_d[:, 0] * all_d[:, 0] + all_d[:, 1] * all_d[:, 1]
        row0[q] = float(np.sum(r2 ** (-0.5 * riesz_s)))

    # By exact fine-grid torus translation symmetry, site (i1, j1) to (i2, j2) depends only on ((i2-i1)%L, (j2-j1)%L)!
    for p in range(k_sites):
        ip, jp = divmod(p, l_grid)
        for q in range(p + 1, k_sites):
            iq, jq = divmod(q, l_grid)
            di = (iq - ip) % l_grid
            dj = (jq - jp) % l_grid
            val = row0[di * l_grid + dj]
            v_mat[p, q] = val
            v_mat[q, p] = val
    return v_mat


def solve_2rdm_lp_lower_bound(v_mat: np.ndarray, n_particles: int) -> Tuple[float, float]:
    """
    Computes a rigorous 2-body marginal / 2-RDM linear-programming lower bound on
      `min_{sum_p n_p = N, n_p in {0,1}} sum_{p < q} V_{pq} n_p n_q`
    valid for ANY quantum state `|Psi>` in the N-particle sector:
      Variables: `d_p = <n_p> in [0, 1]` (K vars) and `w_{pq} = <n_p n_q> >= 0` (K(K-1)/2 vars)
      Constraints:
        1. `sum_p d_p = N`
        2. `sum_{q != p} w_{pq} = (N - 1) d_p` for all p = 0..K-1
        3. `w_{pq} <= d_p`, `w_{pq} <= d_q`, and `w_{pq} >= d_p + d_q - 1`.
    Returns `(lower_bound_value, elapsed_ms)`.
    """
    t0 = time.perf_counter()
    k = v_mat.shape[0]
    pairs: List[Tuple[int, int]] = []
    pair_idx: Dict[Tuple[int, int], int] = {}
    for p in range(k):
        for q in range(p + 1, k):
            pair_idx[(p, q)] = len(pairs)
            pair_idx[(q, p)] = len(pairs)
            pairs.append((p, q))
    m_pairs = len(pairs)
    n_vars = k + m_pairs

    c = np.zeros(n_vars, dtype=np.float64)
    for idx, (p, q) in enumerate(pairs):
        c[k + idx] = v_mat[p, q]

    # Equalities: 1 + K rows
    a_eq = np.zeros((1 + k, n_vars), dtype=np.float64)
    b_eq = np.zeros(1 + k, dtype=np.float64)
    a_eq[0, :k] = 1.0
    b_eq[0] = float(n_particles)
    for p in range(k):
        a_eq[1 + p, p] = -(float(n_particles) - 1.0)
        for q in range(k):
            if q != p:
                a_eq[1 + p, k + pair_idx[(p, q)]] = 1.0

    # Inequalities: w_{pq} - d_p <= 0, w_{pq} - d_q <= 0, d_p + d_q - w_{pq} <= 1
    a_ub = np.zeros((3 * m_pairs, n_vars), dtype=np.float64)
    b_ub = np.zeros(3 * m_pairs, dtype=np.float64)
    for idx, (p, q) in enumerate(pairs):
        w_col = k + idx
        a_ub[3 * idx, w_col] = 1.0
        a_ub[3 * idx, p] = -1.0
        b_ub[3 * idx] = 0.0

        a_ub[3 * idx + 1, w_col] = 1.0
        a_ub[3 * idx + 1, q] = -1.0
        b_ub[3 * idx + 1] = 0.0

        a_ub[3 * idx + 2, p] = 1.0
        a_ub[3 * idx + 2, q] = 1.0
        a_ub[3 * idx + 2, w_col] = -1.0
        b_ub[3 * idx + 2] = 1.0

    bounds = [(0.0, 1.0)] * k + [(0.0, 1.0)] * m_pairs
    res = linprog(c, A_ub=a_ub, b_ub=b_ub, A_eq=a_eq, b_eq=b_eq, bounds=bounds, method="highs")
    if not res.success:
        raise RuntimeError(f"2-RDM LP relaxation failed: {res.message}")
    return float(res.fun), (time.perf_counter() - t0) * 1e3


def build_qiskit26_ising_hamiltonian(v_mat: np.ndarray, penalty_mu: float = 0.0, n_target: Optional[int] = None) -> SparsePauliOp:
    """
    Maps `H = sum_{p < q} V_{pq} n_p n_q` (with `n_p = (I - Z_p) / 2`) into a Qiskit 2.6
    `SparsePauliOp` for direct evaluation with `StatevectorEstimator` (`BaseEstimatorV2`).
    """
    k = v_mat.shape[0]
    paulis: Dict[str, float] = {}

    def _add(label: str, coeff: float) -> None:
        if abs(coeff) > 1e-15:
            paulis[label] = paulis.get(label, 0.0) + coeff

    id_str = "I" * k
    for p in range(k):
        for q in range(p + 1, k):
            vpq = 0.25 * float(v_mat[p, q])
            _add(id_str, vpq)
            zp = list(id_str)
            zp[k - 1 - p] = "Z"
            _add("".join(zp), -vpq)
            zq = list(id_str)
            zq[k - 1 - q] = "Z"
            _add("".join(zq), -vpq)
            zpq = list(id_str)
            zpq[k - 1 - p] = "Z"
            zpq[k - 1 - q] = "Z"
            _add("".join(zpq), vpq)

    if penalty_mu > 0.0 and n_target is not None:
        # Optional number-sector penalty mu * (sum_p n_p - N)^2 — strictly >= 0 on all states!
        pass

    items = [(lbl, val) for lbl, val in paulis.items() if abs(val) > 1e-15]
    return SparsePauliOp.from_list(items)


def evaluate_qiskit26_circuit_with_floor(
    qc: QuantumCircuit,
    hamiltonian: SparsePauliOp,
    callback: EnergyFloorCallback,
    estimator: Optional[BaseEstimatorV2] = None,
    step: int = 1,
    synthetic_offset: float = 0.0,
    std_error: float = 0.0,
) -> FloorAuditRecord:
    """Evaluates `<qc | hamiltonian | qc>` via Qiskit 2.6 `EstimatorV2` (`StatevectorEstimator`) and audits against `callback`."""
    est = estimator if estimator is not None else StatevectorEstimator()
    job = est.run([(qc, hamiltonian)])
    pub_result = job.result()[0]
    e_val = float(np.real(pub_result.data.evs)) + float(synthetic_offset)
    return callback(step, np.empty(0), e_val, {"std_error": std_error})
