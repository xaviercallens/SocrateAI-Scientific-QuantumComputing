# `solvers/dislou_schur` — Hybrid Ordered Schur & Certified First-Passage for `DiSLOUTrajectories.jl` (`QC2-P3` / W3)

> **Epistemic status:** `proposed tier B` (outward-rounded 256-bit MPFR ball first-passage solver & dissipative Schur Duhamel segment bounds) + `proposed tier N/L` (Julia 1.11 hybrid Diagonal/Schur benchmarks & Krylov-Schur / Quantics-MPO scaling note) — **awaiting `H-TIER`**.

## 1. Upstream Motivation (`Alice-Bob-SW/DiSLOUTrajectories.jl`, commit `01860e59`, `arXiv:2610.36067`)

1. **Exceptional-point breakdown (`src/layer2.jl:252-258`, `src/layer3.jl`):**
   Upstream `DiSLOUTrajectories.jl` diagonalizes $H_{\mathrm{eff}} = H - \frac{i}{2}\sum_\mu C_\mu^\dagger C_\mu = V \Lambda V^{-1}$, aborts with `ArgumentError` whenever $\kappa_1(V) > \texttt{condition\_limit}$, and evaluates survival probabilities via the non-orthogonal Gram matrix $G = V^\dagger V \neq I$. Near a non-Hermitian Exceptional Point (EP), $\kappa_2(V) \to \infty$, amplifying both rounding errors ($O(\kappa_2(V)^2 \varepsilon_{\mathrm{mach}})$) and Layer-III oblique projection errors ($\|V_1 (V^{-1})_{1,:}\|_2 \sim \kappa_2(V)$).
2. **Rare-event first-passage heuristics (`src/first_passage.jl:79-95`):**
   Upstream clamps quadratic forms via `_clamp01` with heuristic margin `kϵ = (16N + 8) * eps(Float64)`. For ultra-rare cat-qubit bit-flip trajectories ($u \in [10^{-15}, 10^{-11}]$ or $1 - u \le 10^{-14}$), `Float64` cancellation near `0` or `1` exceeds `kϵ`.

## 2. What This Module Provides (`src/DislouSchur.jl`)

- **`Q2-08` — Hybrid `:diagonal` / `:ordered_schur` Propagator (`prepare_hybrid_propagator`):**
  - Keeps the zero-overhead `:diagonal` fast path when $\kappa_1(V) < \kappa_{\mathrm{th}}$ (`< 5%` propagation overhead).
  - Automatically switches to Complex Schur $H_{\mathrm{eff}} = U T U^\dagger$ ordered sequentially by ascending decay rate $\gamma_j = -2\operatorname{Im} T_{jj}$ via `ordschur!` whenever $\kappa_1(V) \ge \kappa_{\mathrm{th}}$ (or at an exact defective Jordan EP).
  - Exact orthonormal metric $G = U^\dagger U = I$ ($\|U^\dagger U - I\|_\infty < 10^{-14}$).
- **`Q2-09` — Dissipative Schur Layer-III Duhamel Bound & `:certified` First-Passage:**
  - Because $U_1$ ($d \times m$) is orthonormal and $K = \sum_\mu C_\mu^\dagger C_\mu \succeq 0$, the reduced non-normal generator $-i T_{11} = -i U_1^\dagger H_{\mathrm{eff}} U_1$ has non-positive numerical abscissa $\omega(-i T_{11}) = -\frac{1}{2}\lambda_{\min}(U_1^\dagger K U_1) \le 0$, so $\|e^{-i T_{11} s}\|_2 \le 1$ for all $s \ge 0$ regardless of non-normality $\|N_{11}\|_F$.
  - Using $T_{21} = 0$, Duhamel's formula yields a sound, non-trivial state and survival truncation upper bound in terms of $\|q_{2,0}\|_2 = \|(I - U_1 U_1^\dagger)\psi_0\|_2$ and $\|T_{12}\|_2$.
  - `certified_first_passage` encloses $s(t^*) = u$ in outward-rounded `Float64` brackets `[t_lo, t_hi]` backed by 256-bit MPFR Taylor-ball matrix exponentials and safeguarded Newton-Krawczyk contraction across $u \in [10^{-15}, 1 - 10^{-15}]$.
- **`Q2-10` — Architecture Note: Large-Photon Krylov-Schur & Quantics-MPO (`arXiv:2605.27515`):**
  - At $|\alpha|^2 \ge 20$ ($d \ge 128$ single-mode or $d = N_a N_b \ge 910$ two-mode FULL), dense $O(d^3)$ Schur factorization scales cubically in runtime and $O(d^2)$ in memory.
  - Two drop-in replacements preserve orthonormal $G = I$ without full dense $O(d^3)$ diagonalization:
    1. **Implicitly Restarted Krylov-Schur (`ArnoldiMethod.jl` / `KrylovKit.jl` `schursolve`)**: targets the $m \ll d$ eigenvalues closest to the real axis ($\operatorname{Im} \lambda \to 0^-$) in $O(\mathrm{nnz}(H_{\mathrm{eff}}) \cdot m + d m^2)$ flops, directly returning an orthonormal partial Schur basis $U_m^\dagger H_{\mathrm{eff}} U_m = T_m$.
    2. **Quantics Tensor-Train / MPO (`QuanticsTCI.jl` / `ITensors.jl`, `arXiv:2605.27515`)**: folds a $d = 2^q$ Fock space into $q = \log_2 d$ binary modes with MPO bond dimension $\chi \sim 12\text{--}20$, cutting operator storage from $3 d^2 \times 16\text{ B}$ to $4 q \chi^2 \times 16\text{ B}$ (`< 25%` already at $d = 256$ and `< 1%` for $d \ge 2048$).

## 3. One-Command Reproduction

```bash
julia --project=solvers/dislou_schur solvers/dislou_schur/test/runtests.jl
```
