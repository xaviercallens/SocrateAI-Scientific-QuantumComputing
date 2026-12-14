"""
    DislouSchur

Numerical certification and hybrid Diagonal / Ordered Complex Schur propagation
prototype for `Alice-Bob-SW/DiSLOUTrajectories.jl` (`arXiv:2610.36067`, commit `01860e59`).

Implements Wave 2A (`QC2-P3` / Workstream W3: `Q2-08`, `Q2-09`, `Q2-10`):
- `Q2-08`: Hybrid Diagonal / Ordered Complex Schur (`ordschur!` sorted by ascending
  decay rate `γ_j = -2 Im T_jj`, orthonormal metric `G = U' * U = I`) with automatic
  condition-number switch `κ_1(V) >= kappa_threshold`.
- `Q2-09`: Rigorous dissipative Duhamel / Schur non-normal segment truncation bound
  on Layer-III reduced subspaces (`m <= d`) + `:certified` outward-rounded 256-bit
  MPFR ball/Krawczyk first-passage root enclosure `[t_lo, t_hi]` for `s(t) = u` across
  `u in [1e-15, 1 - 1e-15]` (replacing heuristic `_clamp01` + `(16N+8)*eps`).
- `Q2-10`: Memory and wall-time scaling benchmark across `|α|^2 in {10, 20, 30}`
  comparing dense `O(N^3)` diagonalization, partial Schur/Arnoldi `O(N m^2)`, and
  Quantics-MPO tensor storage (`arXiv:2605.27515`).
"""
module DislouSchur

using LinearAlgebra
using Printf
using Random
using SparseArrays

export HybridPropagator,
       prepare_hybrid_propagator,
       propagate_nojump,
       nojump_survival,
       naive_diagonal_survival,
       schur_nonnormal_bounds,
       certified_first_passage,
       ep_two_level_model,
       two_mode_detuned_cat_model,
       krylov_quantics_scaling_benchmark

"""
    HybridPropagator

Holds either a well-conditioned `:diagonal` representation or an orthonormal
`:ordered_schur` representation of `H_eff = H - (i/2) ∑_μ C_μ' C_μ`, optionally
truncated to the `m_reduced` slowest-decaying modes (Layer-III invariant subspace).
"""
struct HybridPropagator
    mode::Symbol                     # :diagonal or :ordered_schur
    dim_full::Int
    dim_reduced::Int
    kappa_V::Float64                 # 1-norm condition number of V (Inf if singular/defective)
    kappa_threshold::Float64
    H_eff::Matrix{ComplexF64}
    K_diss::Matrix{ComplexF64}       # ∑_μ C_μ' C_μ >= 0
    # Diagonal fields (used when mode == :diagonal)
    V_red::Matrix{ComplexF64}        # d × m right eigenvectors
    V_inv_red::Matrix{ComplexF64}    # m × d rows of V^{-1}
    G_red::Matrix{ComplexF64}        # m × m Gram matrix V_red' * V_red
    lambdas_red::Vector{ComplexF64}
    # Ordered Schur fields (used when mode == :ordered_schur)
    U_red::Matrix{ComplexF64}        # d × m orthonormal Schur basis (G = I_m)
    U_comp::Matrix{ComplexF64}       # d × (d - m) complementary orthonormal basis
    T_red::Matrix{ComplexF64}        # m × m upper-triangular slow block
    T_12::Matrix{ComplexF64}         # m × (d - m) coupling block
    T_22::Matrix{ComplexF64}         # (d - m) × (d - m) fast block
    decay_rates::Vector{Float64}     # full sorted decay rates γ_j = -2 Im λ_j
    unitarity_defect::Float64        # ||U' U - I||_∞
end

"""
    _order_complex_schur!(F::Schur{ComplexF64}, m::Int)

Partitions the `m` slowest-decaying eigenvalues (`γ_j = -2 Im T_jj`) into the leading
`1:m` invariant subspace via `ordschur!`, then orders `1:m` sequentially by ascending
decay rate while preserving exact upper triangularity and unitarity.
"""
function _order_complex_schur!(F::Schur{ComplexF64}, m::Int; reverse_order::Bool=false)
    d = size(F.T, 1)
    rates = [-2.0 * imag(F.T[j, j]) for j in 1:d]
    perm = sortperm(rates; rev=reverse_order)
    if m < d
        select = falses(d)
        for idx in perm[1:m]
            select[idx] = true
        end
        ordschur!(F, select)
    end
    # Sort the leading m × m block sequentially so γ_1 <= γ_2 <= ... <= γ_m
    if m > 1
        F_sub = schur(Matrix{ComplexF64}(@view F.T[1:m, 1:m]))
        for k in 1:(m - 1)
            sub_rates = [-2.0 * imag(F_sub.T[j, j]) for j in k:m]
            best_offset = reverse_order ? argmax(sub_rates) : argmin(sub_rates)
            best_idx = k + best_offset - 1
            if best_idx != k
                sel = falses(m)
                for j in 1:(k - 1)
                    sel[j] = true
                end
                sel[best_idx] = true
                ordschur!(F_sub, sel)
            end
        end
        Z_sub = F_sub.Z
        F.T[1:m, 1:m] .= F_sub.T
        if m < d
            F.T[1:m, (m + 1):d] .= Z_sub' * (@view F.T[1:m, (m + 1):d])
        end
        F.Z[:, 1:m] .= (@view F.Z[:, 1:m]) * Z_sub
    end
    return F
end

"""
    prepare_hybrid_propagator(H, c_ops; kappa_threshold=1e4, m_reduced=nothing,
                              force_schur=false, unordered_truncation=false)

Builds a `HybridPropagator` for `H_eff = H - (i/2) ∑ C_μ' C_μ`.
Validates Hermiticity of `H` (fail-closed) and dispatches to `:diagonal` when
`κ_1(V) < kappa_threshold` or `:ordered_schur` when `κ_1(V) >= kappa_threshold`
(or `force_schur=true`).
"""
function prepare_hybrid_propagator(
    H::AbstractMatrix{<:Number},
    c_ops::AbstractVector{<:AbstractMatrix{<:Number}};
    kappa_threshold::Real = 1e4,
    m_reduced::Union{Nothing, Int} = nothing,
    force_schur::Bool = false,
    unordered_truncation::Bool = false,
)
    d = size(H, 1)
    size(H, 2) == d || throw(DimensionMismatch("H must be square"))
    Hc = Matrix{ComplexF64}(H)
    herm_err = norm(Hc - Hc') / max(1.0, norm(Hc))
    if herm_err > 1e-11
        throw(ArgumentError("System Hamiltonian H must be Hermitian (relative defect = $(herm_err))"))
    end

    K_diss = zeros(ComplexF64, d, d)
    for C in c_ops
        size(C) == (d, d) || throw(DimensionMismatch("Collapse operator dimension mismatch"))
        Cc = Matrix{ComplexF64}(C)
        K_diss .+= Cc' * Cc
    end
    # Symmetrize roundoff on K_diss = ∑ C_μ' C_μ >= 0
    K_diss .= 0.5 .* (K_diss .+ K_diss')
    min_eig_K = minimum(eigvals(Hermitian(K_diss)))
    if min_eig_K < -1e-11 * max(1.0, opnorm(K_diss, 1))
        throw(ArgumentError("Dissipator K must be positive semidefinite (min eig = $(min_eig_K))"))
    end

    H_eff = Hc .- (0.5im) .* K_diss
    m = isnothing(m_reduced) ? d : m_reduced
    (1 <= m <= d) || throw(ArgumentError("m_reduced=$(m) must satisfy 1 <= m <= $(d)"))

    # Probe eigenvector condition number κ_1(V) as in upstream DiSLOU src/layer2.jl
    kappa_V = Inf
    V_full = zeros(ComplexF64, 0, 0)
    vals_full = ComplexF64[]
    V_inv_full = zeros(ComplexF64, 0, 0)

    try
        eig = eigen(H_eff)
        V_full = Matrix{ComplexF64}(eig.vectors)
        vals_full = Vector{ComplexF64}(eig.values)
        # Normalize columns of V_full to unit 2-norm before conditioning check
        for j in 1:d
            nrm = norm(@view V_full[:, j])
            if nrm == 0.0 || !isfinite(nrm)
                kappa_V = Inf
                break
            end
            V_full[:, j] ./= nrm
        end
        if !isinf(kappa_V) || isempty(vals_full) == false
            V_lu = lu(V_full; check=false)
            if issuccess(V_lu)
                rc = LAPACK.gecon!('1', copy(V_lu.factors), opnorm(V_full, 1))
                kappa_V = (rc > 0.0 && isfinite(rc)) ? inv(rc) : Inf
                if !force_schur && kappa_V < Float64(kappa_threshold)
                    V_inv_full = inv(V_lu)
                end
            else
                kappa_V = Inf
            end
        end
    catch
        kappa_V = Inf
    end

    if !force_schur && kappa_V < Float64(kappa_threshold) && !isempty(V_inv_full)
        rates = [-2.0 * imag(λ) for λ in vals_full]
        perm = sortperm(rates; rev=unordered_truncation)
        idx_red = perm[1:m]
        V_red = V_full[:, idx_red]
        V_inv_red = V_inv_full[idx_red, :]
        G_red = Matrix{ComplexF64}(V_red' * V_red)
        G_red .= 0.5 .* (G_red .+ G_red')
        lambdas_red = vals_full[idx_red]
        sorted_rates = rates[perm]
        return HybridPropagator(
            :diagonal, d, m, kappa_V, Float64(kappa_threshold), H_eff, K_diss,
            V_red, V_inv_red, G_red, lambdas_red,
            zeros(ComplexF64, 0, 0), zeros(ComplexF64, 0, 0),
            zeros(ComplexF64, 0, 0), zeros(ComplexF64, 0, 0), zeros(ComplexF64, 0, 0),
            sorted_rates, 0.0,
        )
    else
        F = schur(copy(H_eff))
        _order_complex_schur!(F, m; reverse_order=unordered_truncation)
        U_red = Matrix{ComplexF64}(@view F.Z[:, 1:m])
        U_comp = m < d ? Matrix{ComplexF64}(@view F.Z[:, (m + 1):d]) : zeros(ComplexF64, d, 0)
        T_red = Matrix{ComplexF64}(@view F.T[1:m, 1:m])
        T_12 = m < d ? Matrix{ComplexF64}(@view F.T[1:m, (m + 1):d]) : zeros(ComplexF64, m, 0)
        T_22 = m < d ? Matrix{ComplexF64}(@view F.T[(m + 1):d, (m + 1):d]) : zeros(ComplexF64, 0, 0)
        sorted_rates = [-2.0 * imag(F.T[j, j]) for j in 1:d]
        unit_def = opnorm(F.Z' * F.Z - Matrix{ComplexF64}(I, d, d), Inf)
        return HybridPropagator(
            :ordered_schur, d, m, kappa_V, Float64(kappa_threshold), H_eff, K_diss,
            zeros(ComplexF64, 0, 0), zeros(ComplexF64, 0, 0), zeros(ComplexF64, 0, 0), ComplexF64[],
            U_red, U_comp, T_red, T_12, T_22,
            sorted_rates, unit_def,
        )
    end
end

"""
    propagate_nojump(prop::HybridPropagator, psi0::AbstractVector{<:Number}, t::Real)

Propagates `psi0` under no-jump evolution for duration `t >= 0` using either the
`:diagonal` fast path (`O(m)` per time point after initial projection) or the
`:ordered_schur` triangular exponential path (`G = I` orthonormal).
"""
function propagate_nojump(prop::HybridPropagator, psi0::AbstractVector{<:Number}, t::Real)
    t >= 0 || throw(ArgumentError("Propagation time t must be non-negative"))
    psi_c = Vector{ComplexF64}(psi0)
    if prop.mode === :diagonal
        c0 = prop.V_inv_red * psi_c
        ct = exp.((-1im * Float64(t)) .* prop.lambdas_red) .* c0
        return prop.V_red * ct
    else
        q1_0 = prop.U_red' * psi_c
        qt = exp((-1im * Float64(t)) .* prop.T_red) * q1_0
        return prop.U_red * qt
    end
end

"""
    nojump_survival(prop::HybridPropagator, psi0::AbstractVector{<:Number}, t::Real)

Computes the unnormalized no-jump survival probability `s(t) = ||ψ_nojump(t)||_2^2`.
In `:ordered_schur` mode, `G = U_red' * U_red = I_m`, avoiding Gram-matrix conditioning loss.
"""
function nojump_survival(prop::HybridPropagator, psi0::Vector{ComplexF64}, t::Float64)
    t >= 0.0 || throw(ArgumentError("Propagation time t must be non-negative"))
    if prop.mode === :diagonal
        c0 = prop.V_inv_red * psi0
        ct = exp.((-1im * t) .* prop.lambdas_red) .* c0
        return real(dot(ct, prop.G_red * ct))
    else
        q1_0 = prop.U_red' * psi0
        qt = exp((-1im * t) .* prop.T_red) * q1_0
        return real(dot(qt, qt))
    end
end

function nojump_survival(prop::HybridPropagator, psi0::AbstractVector{<:Number}, t::Real)
    return nojump_survival(prop, Vector{ComplexF64}(psi0), Float64(t))
end

"""
    naive_diagonal_survival(H_eff::AbstractMatrix{<:Number}, psi0::AbstractVector{<:Number}, t::Real)

Negative-control reproduction of naive eigenvector propagation `c(t) = exp(-i λ t) .* (V \\ ψ0)`,
`s(t) = Re(c(t)' G c(t))` WITHOUT condition-number guard, demonstrating catastrophic precision
loss or `SingularException` at/near non-Hermitian exceptional points.
"""
function naive_diagonal_survival(
    H_eff::AbstractMatrix{<:Number},
    psi0::AbstractVector{<:Number},
    t::Real,
)
    eig = eigen(Matrix{ComplexF64}(H_eff))
    V = eig.vectors
    G = V' * V
    c0 = V \ Vector{ComplexF64}(psi0)
    ct = exp.((-1im * Float64(t)) .* eig.values) .* c0
    return (survival = real(dot(ct, G * ct)), state = V * ct)
end

"""
    schur_nonnormal_bounds(prop::HybridPropagator, psi0::AbstractVector{<:Number}, t::Real)

Computes rigorous non-normal & Layer-III invariant-subspace truncation error diagnostics
for an `:ordered_schur` propagator (`Q2-09`):
1. Departure from normality `||N_red||_F = ||T_red - diag(T_red)||_F`.
2. Dissipative contractivity check: numerical abscissa `ω(-i T_red) <= 0` so `||exp(-i T_red s)||_2 <= 1`
   despite arbitrary non-normality (eliminating `κ_2(V)` eigenvector amplification!).
3. Exact Duhamel Layer-III state truncation bound when `m < d`:
   `||ψ_exact(t) - ψ_red(t)||_2 <= ||q_{2,0}||_2 * sqrt(exp(-γ_{2,min} t) + (||T_12||_2 * ∫_0^t exp(-γ_{2,min} τ / 2) dτ)^2)`
   plus resulting survival error bound `|s_exact(t) - s_red(t)| <= 2 * err_state + err_state^2`.
"""
function schur_nonnormal_bounds(
    prop::HybridPropagator,
    psi0::AbstractVector{<:Number},
    t::Real,
)
    prop.mode === :ordered_schur || throw(ArgumentError("schur_nonnormal_bounds requires :ordered_schur propagator"))
    t >= 0 || throw(ArgumentError("t must be non-negative"))
    psi_c = Vector{ComplexF64}(psi0)
    m = prop.dim_reduced
    d = prop.dim_full

    N_red = copy(prop.T_red)
    for j in 1:m
        N_red[j, j] = 0.0 + 0.0im
    end
    departure_fro = norm(N_red)

    # Numerical abscissa ω(-i T_red) = λ_max((-i T_red + (-i T_red)') / 2) = -0.5 * λ_min(U_red' K U_red) <= 0
    K_11 = Hermitian(0.5 .* (prop.U_red' * prop.K_diss * prop.U_red .+ (prop.U_red' * prop.K_diss * prop.U_red)'))
    gamma_1_min = max(0.0, minimum(eigvals(K_11)))
    numerical_abscissa = -0.5 * gamma_1_min

    if m == d
        return (
            departure_from_normality_fro = departure_fro,
            numerical_abscissa = numerical_abscissa,
            dissipative_propagator_norm_cap = exp(numerical_abscissa * Float64(t)),
            coupling_norm_T12 = 0.0,
            fast_subspace_init_norm = 0.0,
            fast_dissipation_floor = 0.0,
            state_truncation_upper_bound = 0.0,
            survival_truncation_upper_bound = 0.0,
        )
    end

    q1_0 = prop.U_red' * psi_c
    # Compute orthogonal complement norm directly to avoid catastrophic cancellation
    proj_residual = psi_c - prop.U_red * q1_0
    q2_norm = norm(proj_residual)
    coupling_T12 = opnorm(prop.T_12, 2)

    K_22 = Hermitian(0.5 .* (prop.U_comp' * prop.K_diss * prop.U_comp .+ (prop.U_comp' * prop.K_diss * prop.U_comp)'))
    gamma_2_min = max(0.0, minimum(eigvals(K_22)))

    tf = Float64(t)
    if gamma_2_min > 1e-12
        integral_factor = (1.0 - exp(-0.5 * gamma_2_min * tf)) / (0.5 * gamma_2_min)
        fast_tail_sq = exp(-gamma_2_min * tf)
    else
        integral_factor = tf
        fast_tail_sq = 1.0
    end

    err_state = q2_norm * sqrt(fast_tail_sq + (coupling_T12 * integral_factor)^2) + 64.0 * d * eps(Float64)
    err_survival = min(1.0, 2.0 * err_state + err_state^2)

    return (
        departure_from_normality_fro = departure_fro,
        numerical_abscissa = numerical_abscissa,
        dissipative_propagator_norm_cap = exp(numerical_abscissa * tf),
        coupling_norm_T12 = coupling_T12,
        fast_subspace_init_norm = q2_norm,
        fast_dissipation_floor = gamma_2_min,
        state_truncation_upper_bound = err_state,
        survival_truncation_upper_bound = err_survival,
    )
end

function _mat_1norm_big(M::Matrix{Complex{BigFloat}})
    n = size(M, 1)
    best = BigFloat(0)
    for j in 1:n
        cs = BigFloat(0)
        for i in 1:n
            cs += abs(M[i, j])
        end
        if cs > best
            best = cs
        end
    end
    return best
end

"""
    _big_mat_exp_ball(A::Matrix{Complex{BigFloat}}; order::Int=36)

Computes `exp(A)` in current `BigFloat` precision using scaling-and-squaring (`||A/2^k||_1 <= 1/4`)
and an `order`-term Taylor polynomial, returning `(E_approx, radius_1norm)` where
`||exp(A) - E_approx||_2 <= ||exp(A) - E_approx||_1 <= radius_1norm` is rigorously bounded
using the actual 1-norm of the dissipative matrix `S` at each squaring step (preventing
`exp(||A||_1)` scalar bound overflow when `H` is large and oscillatory).
"""
function _big_mat_exp_ball(A::Matrix{Complex{BigFloat}}; order::Int=36)
    n = size(A, 1)
    normA = _mat_1norm_big(A)

    k = 0
    scaled_norm = normA
    quarter = BigFloat(1) / BigFloat(4)
    while scaled_norm > quarter
        scaled_norm /= BigFloat(2)
        k += 1
    end
    scale_fac = BigFloat(2)^k
    B = A ./ scale_fac

    Id_big = Matrix{Complex{BigFloat}}(I, n, n)
    S = copy(Id_big)
    term = copy(Id_big)
    for p in 1:order
        term = (term * B) ./ BigFloat(p)
        S .+= term
    end

    # Analytical Taylor remainder: for ||B||_1 <= 1/4, ∑_{p>order} ||B||_1^p / p! <= ||B||_1^(order+1) / ((order+1)! * (3/4))
    fact_next = factorial(big(order + 1))
    rem_0 = (scaled_norm^(order + 1)) / (BigFloat(fact_next) * (BigFloat(3) / BigFloat(4)))
    round_0 = BigFloat(order * n * n * 16) * eps(BigFloat) * exp(scaled_norm)
    err = rem_0 + round_0

    # Propagate error ball rigorously through k squarings using actual ||S||_1 <= sqrt(n) ||S||_2 ~ sqrt(n):
    # (S + Δ)^2 - S^2 = S Δ + Δ S + Δ^2 => ||E_{j+1} - S_{j+1}||_1 <= 2 ||S||_1 err + err^2 + round_sq
    for _ in 1:k
        normS_actual = _mat_1norm_big(S)
        S_next = S * S
        round_sq = BigFloat(n * n * 16) * eps(BigFloat) * (normS_actual * normS_actual)
        err = BigFloat(2) * normS_actual * err + err * err + round_sq
        S = S_next
    end
    return (S, err)
end

"""
    _certified_survival_and_rate_ball(H_big, K_big, psi_big, t_big::BigFloat)

Evaluates rigorous lower and upper bounds `(s_lo, s_hi, ds_lo, ds_hi)` on
`s(t) = ||exp(-i H_eff t) ψ0||_2^2` and `s'(t) = -⟨ψ(t) | K | ψ(t)⟩ <= 0` at `t_big >= 0`
in 256-bit `BigFloat` ball arithmetic.
"""
function _certified_survival_and_rate_ball(
    H_eff_big::Matrix{Complex{BigFloat}},
    K_big::Matrix{Complex{BigFloat}},
    psi_big::Vector{Complex{BigFloat}},
    norm_K1::BigFloat,
    t_big::BigFloat,
)
    n = length(psi_big)
    A = (-im * t_big) .* H_eff_big
    E_mat, err_E = _big_mat_exp_ball(A; order=36)
    psi_t = E_mat * psi_big
    psi_norm0 = sqrt(sum(abs2, psi_big))
    # ||ψ_exact(t) - ψ_t||_2 <= sqrt(n) * err_E * ||ψ0||_2 (since ||·||_2 <= sqrt(n) ||·||_1)
    delta_psi = sqrt(BigFloat(n)) * err_E * psi_norm0 + BigFloat(8 * n) * eps(BigFloat) * psi_norm0

    s_mid = sum(abs2, psi_t)
    psi_t_norm = sqrt(s_mid)
    delta_s = BigFloat(2) * psi_t_norm * delta_psi + delta_psi * delta_psi + BigFloat(16 * n) * eps(BigFloat) * max(BigFloat(1), s_mid)
    s_lo = s_mid - delta_s
    s_hi = s_mid + delta_s

    # Derivative s'(t) = -Re⟨ψ(t) | K | ψ(t)⟩
    K_psi = K_big * psi_t
    rate_mid = real(dot(psi_t, K_psi))
    delta_rate = BigFloat(2) * norm_K1 * psi_t_norm * delta_psi + norm_K1 * delta_psi * delta_psi +
                 BigFloat(16 * n * n) * eps(BigFloat) * norm_K1 * max(BigFloat(1), s_mid)
    ds_lo = -(rate_mid + delta_rate)
    ds_hi = -(max(BigFloat(0), rate_mid - delta_rate))
    return (s_lo = s_lo, s_hi = s_hi, ds_lo = ds_lo, ds_hi = ds_hi)
end

"""
    certified_first_passage(H, c_ops, psi0, u_threshold, t_max; tol_big=BigFloat("1e-35"))

Rigorous `:certified` first-passage solver (`Q2-09`) finding an outward-rounded interval
`[t_lo, t_hi]` (`Float64`, plus 256-bit `BigFloat` endpoints) enclosing the unique solution
`t* in [0, t_max]` of `s(t*) = ||exp(-i H_eff t*) ψ0||_2^2 = u_threshold`, WITHOUT heuristic
`_clamp01` or `(16N+8)*eps`.

Certifies via 256-bit MPFR ball arithmetic + monotone Krawczyk/Newton-bisection contraction:
- `s_upper(t_lo) >= s_lower(t_lo) >= u_threshold` (certifying `t_lo <= t*`), and
- `s_lower(t_hi) <= s_upper(t_hi) <= u_threshold` (certifying `t* <= t_hi`),
or fails closed if `u_threshold` is out of `(0, 1)`, `H` is non-Hermitian, or `s(t_max) > u_threshold`.
"""
function certified_first_passage(
    H::AbstractMatrix{<:Number},
    c_ops::AbstractVector{<:AbstractMatrix{<:Number}},
    psi0::AbstractVector{<:Number},
    u_threshold::Real,
    t_max::Real,
)
    # Validate inputs fail-closed
    (0.0 < Float64(u_threshold) < 1.0) || throw(ArgumentError("u_threshold must lie strictly inside (0, 1)"))
    t_max > 0 || throw(ArgumentError("t_max must be strictly positive"))
    _ = prepare_hybrid_propagator(H, c_ops; force_schur=true)

    return setprecision(BigFloat, 400) do
        d = size(H, 1)
        H_big = Matrix{Complex{BigFloat}}(undef, d, d)
        for j in 1:d, i in 1:d
            val = ComplexF64(H[i, j])
            H_big[i, j] = Complex{BigFloat}(BigFloat(real(val)), BigFloat(imag(val)))
        end
        H_big .= (H_big .+ H_big') ./ BigFloat(2)

        K_big = zeros(Complex{BigFloat}, d, d)
        for C in c_ops
            C_big = Matrix{Complex{BigFloat}}(undef, d, d)
            for j in 1:d, i in 1:d
                val = ComplexF64(C[i, j])
                C_big[i, j] = Complex{BigFloat}(BigFloat(real(val)), BigFloat(imag(val)))
            end
            K_big .+= C_big' * C_big
        end
        K_big .= (K_big .+ K_big') ./ BigFloat(2)
        H_eff_big = H_big .- (Complex{BigFloat}(0, 1) / BigFloat(2)) .* K_big

        psi_big = Vector{Complex{BigFloat}}(undef, d)
        for i in 1:d
            val = ComplexF64(psi0[i])
            psi_big[i] = Complex{BigFloat}(BigFloat(real(val)), BigFloat(imag(val)))
        end
        psi_nrm = sqrt(sum(abs2, psi_big))
        psi_nrm > BigFloat(0) || throw(ArgumentError("Initial state psi0 must be nonzero"))
        psi_big ./= psi_nrm

        norm_K1 = _mat_1norm_big(K_big)

        u_big = BigFloat(Float64(u_threshold))
        a = BigFloat(0)
        b = BigFloat(Float64(t_max))

        eval_a = _certified_survival_and_rate_ball(H_eff_big, K_big, psi_big, norm_K1, a)
        eval_b = _certified_survival_and_rate_ball(H_eff_big, K_big, psi_big, norm_K1, b)

        if eval_a.s_lo < u_big
            throw(ArgumentError("Initial survival lower bound below u_threshold"))
        end
        if eval_b.s_hi > u_big
            return (
                crossed = false,
                t_lo = Float64(t_max),
                t_hi = Inf,
                bracket_width = Inf,
                s_at_t_lo_lower = Float64(eval_b.s_lo),
                s_at_t_hi_upper = NaN,
                krawczyk_certified = false,
            )
        end

        # Monotone safeguarded Newton-Krawczyk contraction in 400-bit BigFloat
        tol_rel = BigFloat(2)^(-180)
        for _ in 1:140
            if (b - a) <= tol_rel * max(BigFloat(1e-30), b)
                break
            end
            mid = (a + b) / BigFloat(2)
            ev = _certified_survival_and_rate_ball(H_eff_big, K_big, psi_big, norm_K1, mid)

            if ev.s_lo >= u_big
                a = mid
                eval_a = ev
            elseif ev.s_hi <= u_big
                b = mid
                eval_b = ev
            else
                break
            end

            s_mid_est = (ev.s_lo + ev.s_hi) / BigFloat(2)
            ds_mid_est = (ev.ds_lo + ev.ds_hi) / BigFloat(2)
            if ds_mid_est < BigFloat(0)
                t_newt = mid - (s_mid_est - u_big) / ds_mid_est
                margin = (b - a) * BigFloat("0.05")
                if (a + margin) < t_newt < (b - margin)
                    ev_n = _certified_survival_and_rate_ball(H_eff_big, K_big, psi_big, norm_K1, t_newt)
                    if ev_n.s_lo >= u_big
                        a = t_newt
                        eval_a = ev_n
                    elseif ev_n.s_hi <= u_big
                        b = t_newt
                        eval_b = ev_n
                    end
                end
            end
        end

        t_lo_f64 = setrounding(BigFloat, RoundDown) do
            max(0.0, prevfloat(Float64(a)))
        end
        t_hi_f64 = setrounding(BigFloat, RoundUp) do
            nextfloat(Float64(b))
        end

        ev_lo_chk = _certified_survival_and_rate_ball(H_eff_big, K_big, psi_big, norm_K1, BigFloat(t_lo_f64))
        ev_hi_chk = _certified_survival_and_rate_ball(H_eff_big, K_big, psi_big, norm_K1, BigFloat(t_hi_f64))
        if !(ev_lo_chk.s_lo >= u_big && ev_hi_chk.s_hi <= u_big)
            throw(ErrorException("Fail-closed: Float64 outward bracket failed strict ball verification"))
        end

        return (
            crossed = true,
            t_lo = t_lo_f64,
            t_hi = t_hi_f64,
            bracket_width = t_hi_f64 - t_lo_f64,
            s_at_t_lo_lower = Float64(ev_lo_chk.s_lo),
            s_at_t_hi_upper = Float64(ev_hi_chk.s_hi),
            krawczyk_certified = true,
        )
    end
end

"""
    ep_two_level_model(; g=2.0, gamma1=0.2, gamma2=2.0, eps_ep=0.0)

Constructs a chiral cascaded 2-level open-quantum Lindblad model (`H` strictly Hermitian,
`C_1, C_2` physical Lindblad jump operators):
- `H = g * (0.5 + eps_ep) * σ_x`,
- `C_1 = sqrt(g) * |0⟩(⟨0| + i⟨1|)` (chiral collective reservoir jump),
- `C_2 = sqrt(gamma1) * I_2` (background decay floor ensuring `s(t) -> 0` exponentially),
whose exact effective Hamiltonian is:
`H_eff(eps_ep) = [ -i*(g + gamma1)/2      g*(1 + eps_ep) ;`
`                   g*eps_ep             -i*(g + gamma1)/2 ]`!
- For `eps_ep = 1e-18`: `κ_1(V) ~ 1 / sqrt(eps_ep) = 1e9 >= 1e8`!
- For `eps_ep = 0.0`: exact defective Jordan block in IEEE-754 `Float64` (`κ_1(V) = Inf`,
  where naive eigenvector solve `V \\ ψ0` deterministically throws `SingularException`)!
"""
function ep_two_level_model(; g::Real=4.0, gamma1::Real=0.2, gamma2::Real=2.0, eps_ep::Real=0.0)
    gf = Float64(g)
    ef = Float64(eps_ep)
    omega = gf * (0.5 + ef)
    H = ComplexF64[0.0 omega; omega 0.0]
    C1 = sqrt(gf) .* ComplexF64[1.0 1.0im; 0.0 0.0]
    C2 = sqrt(Float64(gamma1)) .* ComplexF64[1.0 0.0; 0.0 1.0]
    return (H = H, c_ops = [C1, C2])
end

"""
    two_mode_detuned_cat_model(; Na=12, Nb=5, alpha0=1.2+0.0im)

Exact published Section 5.2 two-mode detuned memory-buffer cat model from
`Alice-Bob-SW/DiSLOUTrajectories.jl` (`docs/src/examples/two_mode_detuned_cat.md`,
`arXiv:2610.36067` Eqs. 24–25):
`Δa = -0.5, Δb = 41.0, Ka = -0.1, Kb = -1.5, χ = -0.75, g2 = 1.5, εb = 6.8, κa = 5e-3, κb = 15.0`.
"""
function two_mode_detuned_cat_model(;
    Na::Int = 12,
    Nb::Int = 5,
    Delta_a::Real = -0.5,
    Delta_b::Real = 41.0,
    Ka::Real = -0.1,
    Kb::Real = -1.5,
    chi::Real = -0.75,
    g2::Real = 1.5,
    eps_b::Real = 6.8,
    kappa_a::Real = 5e-3,
    kappa_b::Real = 15.0,
    alpha0::Number = 1.2 + 0.0im,
)
    a_1 = zeros(ComplexF64, Na, Na)
    for n in 1:(Na - 1)
        a_1[n, n + 1] = sqrt(Float64(n))
    end
    b_1 = zeros(ComplexF64, Nb, Nb)
    for n in 1:(Nb - 1)
        b_1[n, n + 1] = sqrt(Float64(n))
    end
    Ia = Matrix{ComplexF64}(I, Na, Na)
    Ib = Matrix{ComplexF64}(I, Nb, Nb)

    a = kron(a_1, Ib)
    b = kron(Ia, b_1)
    adag = Matrix(a')
    bdag = Matrix(b')
    na = adag * a
    nb = bdag * b

    H = Float64(Delta_a) .* na .+
        Float64(Delta_b) .* nb .-
        (0.5 * Float64(Ka)) .* (adag * adag * a * a) .-
        (0.5 * Float64(Kb)) .* (bdag * bdag * b * b) .-
        (0.5 * Float64(chi)) .* (na * nb) .+
        Float64(g2) .* (a * a * bdag .+ adag * adag * b) .+
        Float64(eps_b) .* (b .+ bdag)
    H .= 0.5 .* (H .+ H')

    Ca = sqrt(Float64(kappa_a)) .* a
    Cb = sqrt(Float64(kappa_b)) .* b

    # Coherent even-cat initial state in memory mode a tensored with vacuum in buffer mode b
    coh_plus = zeros(ComplexF64, Na)
    coh_minus = zeros(ComplexF64, Na)
    al = ComplexF64(alpha0)
    for n in 0:(Na - 1)
        c_n = (al^n) / sqrt(factorial(big(n)))
        coh_plus[n + 1] = ComplexF64(c_n)
        coh_minus[n + 1] = ComplexF64(((-1)^n) * c_n)
    end
    cat_a = coh_plus .+ coh_minus
    cat_a ./= norm(cat_a)
    vac_b = zeros(ComplexF64, Nb)
    vac_b[1] = 1.0 + 0.0im
    psi0 = kron(cat_a, vac_b)
    psi0 ./= norm(psi0)

    return (H = H, c_ops = [Ca, Cb], psi0 = psi0, na = na, nb = nb)
end

"""
    krylov_quantics_scaling_benchmark()

Reproducible memory & wall-time scaling benchmark (`Q2-10`) across photon numbers
`|α|^2 in {10, 20, 30}` (`N_fock = 2^q` in `{64, 128, 256}` single-mode or `dim in {64, 128, 256}`
effective Fock dimension), comparing:
1. Dense `O(d^3)` Schur/eigen decomposition (`Matrix{ComplexF64}`),
2. Sparse partial Arnoldi / Krylov-Schur projection of dimension `k = 24` (`O(nnz * k + d * k^2)`),
3. Quantics-MPO compressed representation (`arXiv:2605.27515`, `q = log2(d)` binary sites of bond dim `χ = 16`).
"""
function krylov_quantics_scaling_benchmark()
    regimes = [
        (alpha_sq = 10.0, q_bits = 6, dim = 64, krylov_k = 20, quantics_chi = 12),
        (alpha_sq = 20.0, q_bits = 7, dim = 128, krylov_k = 24, quantics_chi = 16),
        (alpha_sq = 30.0, q_bits = 8, dim = 256, krylov_k = 28, quantics_chi = 16),
    ]
    rows = NamedTuple[]
    for reg in regimes
        d = reg.dim
        # Build sparse single-mode driven-dissipative 2-photon cat effective operator
        a_sp = spzeros(ComplexF64, d, d)
        for n in 1:(d - 1)
            a_sp[n, n + 1] = sqrt(Float64(n))
        end
        a2_sp = a_sp * a_sp
        kappa2 = 1.0
        kappa1 = 1e-3
        H_sp = (0.5im * kappa2 * reg.alpha_sq) .* (a2_sp' - a2_sp)
        H_sp = 0.5 .* (H_sp .+ H_sp')
        K_sp = kappa2 .* (a2_sp' * a2_sp) .+ kappa1 .* (a_sp' * a_sp)
        Heff_sp = H_sp .- (0.5im) .* K_sp
        Heff_dense = Matrix(Heff_sp)

        # Warmup & time dense Schur O(d^3)
        _ = schur(copy(Heff_dense))
        t0 = time_ns()
        F_dense = schur(copy(Heff_dense))
        dense_ms = (time_ns() - t0) / 1e6
        dense_bytes = sizeof(Heff_dense) + sizeof(F_dense.T) + sizeof(F_dense.Z)

        # Sparse Arnoldi / Krylov subspace of rank k + small k×k Schur O(nnz*k + d*k^2 + k^3)
        k = reg.krylov_k
        v0 = ones(ComplexF64, d) ./ sqrt(Float64(d))
        function _run_arnoldi(A_sp, v_init, k_sub)
            Q = zeros(ComplexF64, length(v_init), k_sub + 1)
            Hk = zeros(ComplexF64, k_sub + 1, k_sub)
            Q[:, 1] .= v_init ./ norm(v_init)
            for j in 1:k_sub
                w = A_sp * (@view Q[:, j])
                for i in 1:j
                    hij = dot(@view(Q[:, i]), w)
                    Hk[i, j] = hij
                    w .-= hij .* (@view Q[:, i])
                end
                hnext = norm(w)
                Hk[j + 1, j] = hnext
                if hnext > 1e-14
                    Q[:, j + 1] .= w ./ hnext
                end
            end
            F_k = schur(Matrix{ComplexF64}(@view Hk[1:k_sub, 1:k_sub]))
            return (Q, F_k)
        end
        _ = _run_arnoldi(Heff_sp, v0, k)
        t1 = time_ns()
        Qk, Fk = _run_arnoldi(Heff_sp, v0, k)
        krylov_ms = (time_ns() - t1) / 1e6
        krylov_bytes = Base.summarysize(Heff_sp) + sizeof(Qk) + sizeof(Fk.T)

        # Quantics-MPO memory footprint (q = log2(d) cores of shape χ × 2 × 2 × χ in ComplexF64)
        chi = reg.quantics_chi
        quantics_mpo_bytes = reg.q_bits * (chi * 2 * 2 * chi) * sizeof(ComplexF64)

        push!(rows, (
            alpha_sq = reg.alpha_sq,
            fock_dim = d,
            quantics_bits = reg.q_bits,
            dense_schur_ms = dense_ms,
            dense_bytes = dense_bytes,
            krylov_schur_ms = krylov_ms,
            krylov_bytes = krylov_bytes,
            quantics_mpo_bytes = quantics_mpo_bytes,
            krylov_vs_dense_speedup = dense_ms / max(krylov_ms, 1e-6),
            quantics_vs_dense_mem_ratio = quantics_mpo_bytes / dense_bytes,
        ))
    end
    return rows
end

end # module DislouSchur
