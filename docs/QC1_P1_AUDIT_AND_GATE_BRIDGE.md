# QC1-P1 — Statement Audit, Single-Plane Metallic Gate Complete Monotonicity, and `QuantumFluids` Dual-Gate Bridge

**Milestone:** `QC1-P1` (`P1.1`–`P1.4`, preregistration [`prereg/QC1-P1.json`](../prereg/QC1-P1.json), git tag `prereg/qc1-P1`)  
**Date:** 2026-12-14  
**Epistemic Status:**
- Algebraic, iterated-derivative, forward-finite-difference, and Rydberg-dressing non-CM negative-control theorems in [`lean/CatCircuits/GatedImageCM.lean`](../lean/CatCircuits/GatedImageCM.lean): **`proposed tier A (awaiting H-TIER)`** (verified by the Lean `v4.34.1` kernel; depends solely on standard axioms $\subseteq \{\texttt{propext}, \texttt{Classical.choice}, \texttt{Quot.sound}\}$; zero `sorry`).
- Downstream infinite-volume planar $A_2$ universal-optimality consequences for bare Riesz-$s$, single-plane image-screened Coulomb/Riesz, and dual-gate exciton kernels: **`proposed tier A-cond (awaiting H-TIER)`**, conditional on the unreviewed upstream theorem `OAI.AtomicTriangular.universal_energy_minimum` (`openai/math` commit `fd4aeeb2ee4fc729c18d98444fed42fd0529eeeb`).
- Periodic uniqueness of $A_2$ (`arXiv:2611.06278`, Faulhuber & Petersen, Nov 2026): **Tier L (preprint)**, also conditional on the upstream `openai/math` atomic certificate.

---

## 1. Milestone `P1.1` — Upstream Statement & Red-Team Audit (`triangular-universal-optimality-lean`)

- **Pinned repository & commit:** `https://github.com/xaviercallens/triangular-universal-optimality-lean` @ `8d591d7201c356fabdfb3f76e1251cc181e5cdfb` (`v0.3.0`, 2026-10-22).
- **Upstream base pinned by `v0.3.0`:** `openai/math` @ `fd4aeeb2ee4fc729c18d98444fed42fd0529eeeb`.
- **Red-Team Audit Status (`RED_TEAM.md` & `RED_TEAM_LOG.md` at `8d591d72`):**
  - **Resolved targets (`v0.1.0`–`v0.3.0` in `RED_TEAM_LOG.md`):** `T1` partial sub-item on `D2` density scaling (`2026-10-10`), `T3` (explicit Bernstein/Laplace parameterization checks for Riesz $s > 0$ corollaries `D1`/`D1b`), `T5` (clean rebuild verification and `P2` Voronoi packaging), and `T7` (`D4 OpenDiskAny.lean` & local-finiteness formulation alongside `D3` `universal_optimum_not_unique`).
  - **Open target (`T1` — human mathematical statement-fidelity review of upstream `OAI.AtomicTriangular.universal_energy_minimum`):** **STILL OPEN**. No peer-reviewed journal publication has yet closed the general 2D Cohn–Kumar conjecture (`F1`: Leblé et al. `arXiv:2511.03353` proves local optimality; Montgomery 1988 proves lattice-only optimality; Faulhuber–Petersen `arXiv:2611.06278` proves periodic uniqueness conditionally on `openai/math`).
  - **Operational consequence enforced across QC Stream 1:** Every infinite-volume planar $A_2$ optimality statement in `QC1-P1`..`QC1-P5` is labeled **`A-cond` on `OAI.AtomicTriangular.universal_energy_minimum`**, whereas finite-$N$ lattice-gas ground states in `QC1-P2` (`solvers/riesz6/`) and finite-$d$ lattice-competitor comparisons ($A_2$ vs $\mathbb{Z}^2$ vs honeycomb) in `QC1-P3` (`solvers/gated_envelope/`) are independently certified by exact enumeration / 256-bit Arb ball arithmetic without relying on `T1`.

---

## 2. Milestone `P1.2` — Single-Plane Metallic Gate Image-Charge Complete Monotonicity (`GatedImageCM.lean`)

For two charges or vertical dipoles separated by planar distance $r > 0$ ($u = r^2 > 0$) at height $d > 0$ above a grounded ideal metallic gate plane, the method of images yields the single-plane screened pair potential in terms of $u = r^2$:
$$f_p(u; d) = u^{-p} - (u + 4 d^2)^{-p}, \qquad p > 0, \quad u > 0, \quad d > 0.$$
- **`p = 1/2` (Milestone `P1.2` — single-plane gated 2D Coulomb crystal):**
  $$V_{\mathrm{Coul,img}}(r; d) = \frac{1}{r} - \frac{1}{\sqrt{r^2 + 4 d^2}} = f_{1/2}(r^2; d) \sim \frac{2 d^2}{r^3} \quad (r \gg d).$$
  Because screening cancels the monopole $1/r$ tail and leaves an integrable $O(r^{-3})$ dipole-image tail ($2p + 2 = 3 > 2$), $V_{\mathrm{Coul,img}}$ has a convergent 2D lattice sum **without** requiring a neutralizing Jellium background.
- **`p = m` (`m >= 1` integer — bare & single-plane image-screened Riesz-$2m$, including $m = 3 \implies s = 6$ van der Waals):**
  $$f_m(u; d) = u^{-m} - (u + 4 d^2)^{-m}.$$

In [`lean/CatCircuits/GatedImageCM.lean`](../lean/CatCircuits/GatedImageCM.lean) (compiled in pure Lean `v4.34.1` core with zero edits to [`lean/CatCircuits/DelayedMBU.lean`](../lean/CatCircuits/DelayedMBU.lean), Rule 1), we verify:
1. **Difference-quotient certification of the formal derivative operators:**
   - [`inv_pow_diff_quotient_identity`](../lean/CatCircuits/GatedImageCM.lean) and [`inv_pow_diff_quotient_at_zero`](../lean/CatCircuits/GatedImageCM.lean) prove algebraically that $\frac{(x+h)^{-(n+1)} - x^{-(n+1)}}{h}$ evaluates at $h = 0$ to $-(n+1) x^{-(n+2)}$.
   - [`inv_sqrt_diff_quotient_identity`](../lean/CatCircuits/GatedImageCM.lean) and [`inv_sqrt_diff_quotient_at_diag`](../lean/CatCircuits/GatedImageCM.lean) prove that $\frac{\mathrm{sd}^{-1} - \mathrm{su}^{-1}}{\mathrm{sd}^2 - \mathrm{su}^2} = -(\mathrm{su}\cdot\mathrm{sd}\cdot(\mathrm{su}+\mathrm{sd}))^{-1}$ evaluates on the diagonal $\mathrm{sd} = \mathrm{su}$ to $-\frac{1}{2} \mathrm{su}^{-3}$.
2. **Arbitrary-order alternating derivative positivity (`k : Nat`) over any linearly ordered field `F`:**
   - [`single_plane_riesz_iterDeriv_alternating_pos`](../lean/CatCircuits/GatedImageCM.lean): $(-1)^k D^k f_m(u; d) = \frac{(m+k-1)!}{(m-1)!}\big(u^{-(m+k)} - (u + 4 d^2)^{-(m+k)}\big) > 0$ for all $m \ge 1, k \in \mathbb{N}, u > 0, d > 0$ (with specializations [`gated_riesz6_iterDeriv_alternating_pos`](../lean/CatCircuits/GatedImageCM.lean) and [`bare_rydberg_riesz6_iterDeriv_alternating_pos`](../lean/CatCircuits/GatedImageCM.lean)).
   - [`single_plane_coulomb_iterDeriv_alternating_pos`](../lean/CatCircuits/GatedImageCM.lean): $(-1)^k D^k f_{1/2}(u; d) = \frac{(2k-1)!!}{2^k}\big(\mathrm{su}^{-(2k+1)} - \mathrm{sd}^{-(2k+1)}\big) > 0$ for all $k \in \mathbb{N}, d > 0$, and positive square-root witness $(\mathrm{su}^2 = u, \mathrm{sd}^2 = u + 4 d^2)$, instantiated non-vacuously on `Rat` via the Pythagorean witness $(u = 9/4, d = 1 \implies \mathrm{su} = 3/2, \mathrm{sd} = 5/2)$ in [`rat_gated_coulomb_k3_pos`](../lean/CatCircuits/GatedImageCM.lean).
3. **Arbitrary-order alternating forward finite-difference positivity (Hausdorff–Bernstein criterion):**
   - [`gated_bernstein_mode_alternating_fwdDiff_pos`](../lean/CatCircuits/GatedImageCM.lean) proves $(-1)^k (\Delta_h^k [(1 - r_{\mathrm{gate}})\phi])(u) = (1 - r_{\mathrm{gate}})(1 - r_{\mathrm{step}})^k \phi(u) > 0$ for every $k \in \mathbb{N}$, matching the Laplace representation $u^{-p} - (u + 4 d^2)^{-p} = \frac{1}{\Gamma(p)} \int_0^\infty (1 - e^{-4 d^2 \alpha}) \alpha^{p-1} e^{-\alpha u}\,d\alpha$ whose integrand weight $(1 - e^{-4 d^2 \alpha})\alpha^{p-1}$ is strictly positive on $(0, \infty)$ for every $d > 0$.

---

## 3. Milestone `P1.3` — Dual-Gate Exciton Bridge Audit (`SocrateAI-Scientific-QuantumFluids`)

- **Pinned repository & commit:** `https://github.com/xaviercallens/SocrateAI-Scientific-QuantumFluids` @ `bc28e1e151fff7101839fd81a2eeb26d3fdefe30` (2026-12-06; associated archive Zenodo `23297479`).
- **Pinned Lean modules inspected:**
  1. `exploration/exciton/lean/GatedKernel.lean`: proves complete monotonicity and non-negativity of the symmetric dual-gate alternating image-charge series (`Uimg_eq_lap`, `Sexc_nonneg`, `imageSeries_admissible`) together with two formal negative controls (`wrong_sign_not_nonneg`, `unneutral_not_nonneg`).
  2. `exploration/exciton/lean/GatedKernelBridge.lean`: defines `gated_kernel_triangular_minimal` directly over upstream `OAI.AtomicTriangular.AdmissiblePotential`.
- **Definitional alignment check (`P1.3`):**
  - Both `OAI.AtomicTriangular.AdmissiblePotential` (`triangular-universal-optimality-lean` @ `8d591d72`) and `GatedKernelBridge.lean` (`SocrateAI-Scientific-QuantumFluids` @ `bc28e1e1`) define an admissible potential as a smooth function $f : (0, \infty) \to \mathbb{R}$ of the **squared Euclidean distance $u = r^2$** satisfying $(-1)^k f^{(k)}(u) \ge 0$ for all $k \in \mathbb{N}$ and $u > 0$, with integrable decay $f(u) = O(u^{-(1+\varepsilon)})$ as $u \to \infty$ (i.e. $V(r) = O(r^{-(2+2\varepsilon)})$ in 2D).
  - Both the dual-gate exciton series ($V_{\mathrm{dual}}(r) \sim e^{-\pi r / D}$, exponential decay) and the single-plane gated Coulomb potential ($f_{1/2}(u; d) \sim 2 d^2 u^{-3/2}$, i.e. $\varepsilon = 1/2 > 0$) satisfy the exact `AdmissiblePotential` decay and complete-monotonicity clauses, whereas unscreened 2D Coulomb ($u^{-1/2}$, $\varepsilon = -1/2 < 0$) violates the $O(u^{-(1+\varepsilon)})$ integrability hypothesis and remains excluded without a separate Jellium theorem (`F7`, `F12`).

---

## 4. Milestone `P1.4` — Physical Rydberg Hardware Domain & Non-CM Negative Control (`F3`)

### 4.1 Verified QuEra Aquila $^{87}\mathrm{Rb}$ Hardware Parameters (Rule 4)
From Wurtz et al. (`arXiv:2306.11727`, 2023) and the official QuEra Aquila / Bloqade specifications (`https://www.quera.com/aquila`, `https://queracomputing.github.io/Bloqade.jl/dev/hamiltonians/`):
- **Atomic encoding:** $^{87}\mathrm{Rb}$ electronic ground state $|g\rangle = |5S_{1/2}\rangle$ and Rydberg state $|r\rangle = |70S_{1/2}\rangle$ (two-photon excitation at $420\text{ nm}$ and $1013\text{ nm}$).
- **Van der Waals interaction constant:**
  $$\frac{C_6}{\hbar} = 2\pi \times 862\,690\text{ MHz}\cdot\mu\mathrm{m}^6 \approx 5\,420\,441.131\text{ rad}/\mu\mathrm{s}\cdot\mu\mathrm{m}^6.$$
- **Geometric & pulse domain:**
  - Field of view: $76\,\mu\mathrm{m} \times 75\,\mu\mathrm{m}$, up to $256$ atoms, **minimum inter-atom spacing $a_{\min} = 4.0\,\mu\mathrm{m}$**.
  - Global Rabi frequency: $\Omega(t) \in [0, 2\pi \times 2.5]\text{ MHz} \approx [0, 15.708]\text{ rad}/\mu\mathrm{s}$.
  - Global detuning: $\Delta(t) \in [-2\pi \times 20, +2\pi \times 20]\text{ MHz} \approx [-125.66, +125.66]\text{ rad}/\mu\mathrm{s}$.
  - Coherent evolution duration: $t_{\max} \le 4.0\,\mu\mathrm{s}$.

### 4.2 Scope of Complete Monotonicity vs Excluded Regimes
1. **Covered regime (`a >= 4.0 um`, bare $|70S_{1/2}\rangle$ pair interaction):** At inter-atomic separations $r \ge 4.0\,\mu\mathrm{m}$, $^{87}\mathrm{Rb}$ $|70S_{1/2}\rangle$ pairs lie well outside molecular curve-crossing / Förster-resonance radii ($\lesssim 1.5\text{--}2.5\,\mu\mathrm{m}$) and interact via isotropic repulsive van der Waals $V(r) = C_6 / r^6 = C_6 u^{-3}$ ($C_6 > 0$, Riesz $s = 6$, `m = 3` in [`bare_rydberg_riesz6_iterDeriv_alternating_pos`](../lean/CatCircuits/GatedImageCM.lean)). The Rydberg blockade radius $R_b = (C_6 / \Omega)^{1/6}$ (e.g. $R_b \approx 8.37\,\mu\mathrm{m}$ at $\Omega = 2\pi \times 1.76\text{ MHz}$, or $R_b \approx 8.20\,\mu\mathrm{m}$ at $\Omega = 2\pi \times 2.0\text{ MHz}$) emerges dynamically from the $C_6 / r^6$ penalty in the Hamiltonian rather than as a hard unit-disk cutoff.
2. **Excluded non-CM regime (`F3` — Rydberg dressing, Henkel et al. `arXiv:1001.0519`):** Off-resonant laser dressing of ground-state atoms produces a soft-core plateau potential $V_{\mathrm{dress}}(r) = \frac{V_0}{1 + (r / r_c)^6}$, i.e. $g_{\mathrm{dress}}(u) = (1 + u^3)^{-1}$ in $u = (r / r_c)^2$. Theorems [`rydberg_dressing_deriv2_neg_on_core`](../lean/CatCircuits/GatedImageCM.lean), [`rydberg_dressing_deriv2_at_half_eq`](../lean/CatCircuits/GatedImageCM.lean), and [`rydberg_dressing_not_cm_at_half`](../lean/CatCircuits/GatedImageCM.lean) prove in Lean 4 that $g_{\mathrm{dress}}''(u) = \frac{6u(2u^3 - 1)}{(1 + u^3)^3} < 0$ for all $0 < u < 2^{-1/3}$ (with $g_{\mathrm{dress}}''(1/2) = -128/81 < 0$), violating $(-1)^2 g_{\mathrm{dress}}''(u) \ge 0$ and explaining why Rydberg-dressed ensembles form supersolid droplet crystals (`arXiv:1001.0519`, `1806.02233`) that break simple Bravais $A_2$ optimality.
