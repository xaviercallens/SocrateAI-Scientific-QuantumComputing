# `solvers/bosonic_lattices` — 6D Symplectic GKP Obstruction Certificate & 2D Flip-Chip Crosstalk (`QC2-P4` / W2)

> **Epistemic status:**
> - **`Q2-11`:** `proposed tier B` (256-bit `python-flint` Arb ball-arithmetic certificate + exact 64-bit integer Cholesky lattice-shell enumeration + closed-form even-dimension spherical packing-integral outer-shell tail bounds + peer-reviewed 6D Bergé–Martinet constant $\gamma_6' = \sqrt{8/3}$, Poor & Yuen 2006 *Bull. London Math. Soc.* 38:913–924, Theorem 2.4) — **awaiting `H-TIER`**.
> - **`Q2-12` & `Q2-13`:** `proposed tier N/L` (12-parameter Siegel upper-half-space $\mathbb{H}_3$ symplectic minimax GKP search, unified $m \in \{1, 2, 3, 4\}$ bosonic phase-space table, and finite-$N \in \{64, 256, 758, 2000\}$ 2D resonator crosstalk study with mandatory planar CPW anisotropy negative control `LL-04`) — **awaiting `H-TIER`**.

## 1. Certified 6D Symplectic Dual-Scale Obstruction (`Q2-11`)

In $m$-mode bosonic phase space $\mathbb{R}^{2m}$ ($d = 2m$ always even; `LL-03`), a single logical GKP qumode encoded across $m$ physical modes corresponds to a symplectically self-dual lattice $L_0 \in \mathcal{L}_{2m}^{\mathrm{Sp}}$ satisfying $L_0^\perp = J L_0^* = L_0$ ($\det L_0 = 1$).

- Since $J \in O(2m)$ is orthogonal, $L_0^* = -J L_0$ is isometric to $L_0$ (isodual), so its minimal nonzero squared norm satisfies $\mu(L_0) = \sqrt{\mu(L_0)\mu(L_0^*)} \le \gamma_{2m}'$.
- For $m = 3$ ($d = 6$), **Poor & Yuen (2006, Theorem 2.4)** proved $\gamma_6' = \sqrt{8/3} \approx 1.632993 < \gamma_6 = 2 \cdot 3^{-1/6} \approx 1.665366$ (uniquely attained by unimodular $E_6^{(1)}$, whose kissing number $72$ differs from $(E_6^{(1)})^*$'s $54$, excluding $E_6^{(1)}$ from $\mathcal{L}_6^{\mathrm{Sp}}$).
- Because antipodal shortest vectors $\pm v_0 \in L_0 \setminus \{0\}$ contribute at least $2 e^{-\pi \alpha \sqrt{8/3}}$ to $\Theta_{L_0}(\alpha) - 1$, 256-bit Arb ball arithmetic with closed-form outer-shell tail bounds at $\alpha_0 = 40$ certifies unconditionally over **all** $L_0 \in \mathcal{L}_6^{\mathrm{Sp}}$:
  $$\Phi_6^{\mathrm{amb,Sp}}([1/40, 40]) \ge \ln\!\frac{2 \exp(-40\pi\sqrt{8/3})}{\Theta_{E_6^{(1)}}(40) - 1} \ge t_6 > 0.484 > 0.$$

## 2. One-Command Reproduction

```bash
pytest -q solvers/bosonic_lattices/test_bosonic_lattices.py
```
