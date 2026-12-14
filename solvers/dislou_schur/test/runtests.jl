using Test
using LinearAlgebra
using Printf
using Random

include(joinpath(@__DIR__, "..", "src", "DislouSchur.jl"))
using .DislouSchur

"""
Exact reference no-jump evolution in 256-bit `BigFloat` for ground-truth benchmarking.
"""
function exact_bigfloat_reference(H::Matrix{ComplexF64}, c_ops::Vector{Matrix{ComplexF64}}, psi0::Vector{ComplexF64}, t::Float64)
    return setprecision(BigFloat, 256) do
        d = size(H, 1)
        H_big = Complex{BigFloat}[Complex{BigFloat}(BigFloat(real(H[i, j])), BigFloat(imag(H[i, j]))) for i in 1:d, j in 1:d]
        K_big = zeros(Complex{BigFloat}, d, d)
        for C in c_ops
            C_big = Complex{BigFloat}[Complex{BigFloat}(BigFloat(real(C[i, j])), BigFloat(imag(C[i, j]))) for i in 1:d, j in 1:d]
            K_big .+= C_big' * C_big
        end
        Heff_big = H_big .- (Complex{BigFloat}(0, 1) / BigFloat(2)) .* K_big
        psi_big = Complex{BigFloat}[Complex{BigFloat}(BigFloat(real(psi0[i])), BigFloat(imag(psi0[i]))) for i in 1:d]
        E_mat, _ = DislouSchur._big_mat_exp_ball((-im * BigFloat(t)) .* Heff_big; order=42)
        psi_t = E_mat * psi_big
        s_exact = Float64(sum(abs2, psi_t))
        return (survival = s_exact, state = ComplexF64.(psi_t))
    end
end

# Minimal JSON serializer (stdlib-only, deterministic)
function _json_val(x::Bool)
    return x ? "true" : "false"
end
function _json_val(x::Integer)
    return string(x)
end
function _json_val(x::AbstractFloat)
    if isnan(x)
        return "null"
    elseif isinf(x)
        return x > 0 ? "\"Inf\"" : "\"-Inf\""
    else
        return @sprintf("%.16e", Float64(x))
    end
end
function _json_val(x::AbstractString)
    esc = replace(String(x), "\\" => "\\\\", "\"" => "\\\"", "\n" => "\\n")
    return "\"$(esc)\""
end
function _json_val(x::Symbol)
    return _json_val(String(x))
end
function _json_val(v::AbstractVector)
    return "[" * join((_json_val(e) for e in v), ", ") * "]"
end
function _json_val(nt::NamedTuple; indent::Int=2)
    pad = " "^indent
    pad_close = " "^max(0, indent - 2)
    parts = String[]
    for k in keys(nt)
        v = getfield(nt, k)
        rendered = v isa NamedTuple ? _json_val(v; indent=indent + 2) : _json_val(v)
        push!(parts, "$(pad)\"$(k)\": $(rendered)")
    end
    return "{\n" * join(parts, ",\n") * "\n$(pad_close)}"
end

@testset "DislouSchur Wave 2A (QC2-P3 / W3)" begin
    # -------------------------------------------------------------------------
    # 1. Q2-08a: Well-conditioned regime dispatch & < 5% propagation overhead
    # -------------------------------------------------------------------------
    cat_well = two_mode_detuned_cat_model(; Na=12, Nb=5)
    prop_hybrid = prepare_hybrid_propagator(cat_well.H, cat_well.c_ops; kappa_threshold=1e4, m_reduced=20)
    @test prop_hybrid.mode === :diagonal
    @test prop_hybrid.kappa_V < 1e4

    # Measure trajectory propagation overhead of Hybrid (:diagonal fast-path) vs raw diagonal loop
    t_grid = collect(range(0.0, 2.0; length=200))
    # Warmup
    for t in t_grid
        _ = nojump_survival(prop_hybrid, cat_well.psi0, t)
    end
    function _raw_diag_sweep(V_inv::Matrix{ComplexF64}, lambdas::Vector{ComplexF64}, G::Matrix{ComplexF64}, psi::Vector{ComplexF64}, ts::Vector{Float64}, reps::Int)
        acc = 0.0
        for _ in 1:reps
            for t in ts
                c0 = V_inv * psi
                ct = exp.((-1im * t) .* lambdas) .* c0
                acc += real(dot(ct, G * ct))
            end
        end
        return acc
    end
    function _hyb_diag_sweep(prop::HybridPropagator, psi::Vector{ComplexF64}, ts::Vector{Float64}, reps::Int)
        acc = 0.0
        for _ in 1:reps
            for t in ts
                acc += nojump_survival(prop, psi, t)
            end
        end
        return acc
    end
    _ = _raw_diag_sweep(prop_hybrid.V_inv_red, prop_hybrid.lambdas_red, prop_hybrid.G_red, cat_well.psi0, t_grid, 2)
    _ = _hyb_diag_sweep(prop_hybrid, cat_well.psi0, t_grid, 2)

    # Best-of-9 median timing over 8000 compiled evaluations for stable overhead measurement
    raw_times = Float64[]
    hyb_times = Float64[]
    for _ in 1:9
        t0 = time_ns()
        s_raw = _raw_diag_sweep(prop_hybrid.V_inv_red, prop_hybrid.lambdas_red, prop_hybrid.G_red, cat_well.psi0, t_grid, 40)
        push!(raw_times, (time_ns() - t0) / 1e6)

        t1 = time_ns()
        s_hyb = _hyb_diag_sweep(prop_hybrid, cat_well.psi0, t_grid, 40)
        push!(hyb_times, (time_ns() - t1) / 1e6)
        @test abs(s_raw - s_hyb) < 1e-10
    end
    sort!(raw_times)
    sort!(hyb_times)
    overhead_ratio = (hyb_times[5] - raw_times[5]) / max(raw_times[5], 1e-6)
    @test overhead_ratio < 0.05

    # -------------------------------------------------------------------------
    # 2. Q2-08b: Near-EP (κ(V) >= 1e8) & Exact Defective Jordan EP (eps = 0)
    # -------------------------------------------------------------------------
    psi_ep0 = ComplexF64[1.0 / sqrt(2.0), 1.0im / sqrt(2.0)]
    t_ep = 1.25

    # Near-EP with eps_ep = 1e-18 -> κ_1(V) ~ 2e9 >= 1e8 (chiral cascaded Lindblad EP, sqrt(4.0)==2.0 exact)
    ep_near = ep_two_level_model(; g=4.0, gamma1=0.2, eps_ep=1e-18)
    prop_ep_near = prepare_hybrid_propagator(ep_near.H, ep_near.c_ops; kappa_threshold=1e4)
    @test prop_ep_near.mode === :ordered_schur
    @test prop_ep_near.kappa_V >= 1e8
    @test prop_ep_near.unitarity_defect < 1e-14

    ref_near = exact_bigfloat_reference(ep_near.H, ep_near.c_ops, psi_ep0, t_ep)
    s_schur_near = nojump_survival(prop_ep_near, psi_ep0, t_ep)
    psi_schur_near = propagate_nojump(prop_ep_near, psi_ep0, t_ep)
    rel_err_schur_near = abs(s_schur_near - ref_near.survival) / ref_near.survival
    state_err_schur_near = norm(psi_schur_near - ref_near.state) / norm(ref_near.state)
    @test rel_err_schur_near < 1e-13
    @test state_err_schur_near < 1e-13

    # Exact defective Jordan EP (eps_ep = 0.0): κ_1(V) == Inf; upstream DiSLOU throws ArgumentError / SingularException!
    ep_exact = ep_two_level_model(; g=4.0, gamma1=0.2, eps_ep=0.0)
    prop_ep_exact = prepare_hybrid_propagator(ep_exact.H, ep_exact.c_ops; kappa_threshold=1e4)
    @test prop_ep_exact.mode === :ordered_schur
    @test prop_ep_exact.kappa_V >= 1e8

    ref_exact = exact_bigfloat_reference(ep_exact.H, ep_exact.c_ops, psi_ep0, t_ep)
    s_schur_exact = nojump_survival(prop_ep_exact, psi_ep0, t_ep)
    rel_err_schur_exact = abs(s_schur_exact - ref_exact.survival) / ref_exact.survival
    @test rel_err_schur_exact < 1e-13

    # Negative control: naive diagonalization near/at EP degrades by > 1e-2 or throws SingularException
    naive_failed_or_degraded = false
    naive_rel_err = Inf
    try
        naive_res = naive_diagonal_survival(prop_ep_exact.H_eff, psi_ep0, t_ep)
        naive_rel_err = abs(naive_res.survival - ref_exact.survival) / ref_exact.survival
        if !isfinite(naive_rel_err) || naive_rel_err > 1e-2
            naive_failed_or_degraded = true
        end
    catch err
        if err isa SingularException || err isa LAPACKException
            naive_failed_or_degraded = true
        end
    end
    # Also check extreme near-EP perturbation where V is invertible in Float64 but loses > 6 digits
    ep_ill = ep_two_level_model(; g=4.0, gamma1=0.2, eps_ep=1e-18)
    prop_ill = prepare_hybrid_propagator(ep_ill.H, ep_ill.c_ops; kappa_threshold=1e4)
    ref_ill = exact_bigfloat_reference(ep_ill.H, ep_ill.c_ops, psi_ep0, t_ep)
    naive_ill_err = try
        res_ill = naive_diagonal_survival(prop_ill.H_eff, psi_ep0, t_ep)
        abs(res_ill.survival - ref_ill.survival) / ref_ill.survival
    catch
        Inf
    end
    schur_ill_err = abs(nojump_survival(prop_ill, psi_ep0, t_ep) - ref_ill.survival) / ref_ill.survival
    @test schur_ill_err < 1e-13
    @test naive_failed_or_degraded || (naive_ill_err > 1e5 * schur_ill_err)

    # -------------------------------------------------------------------------
    # 3. Q2-09a: Two-Mode Detuned Cat (Section 5.2) Non-Normal & Layer-III Bound
    # -------------------------------------------------------------------------
    prop_cat_full = prepare_hybrid_propagator(cat_well.H, cat_well.c_ops; force_schur=true)
    prop_cat_m20 = prepare_hybrid_propagator(cat_well.H, cat_well.c_ops; m_reduced=20, force_schur=true)
    @test prop_cat_m20.mode === :ordered_schur
    @test prop_cat_m20.dim_full == 60
    @test prop_cat_m20.dim_reduced == 20
    @test issorted(prop_cat_m20.decay_rates[1:20])
    @test maximum(prop_cat_m20.decay_rates[1:20]) <= minimum(prop_cat_m20.decay_rates[21:60]) + 1e-12

    t_seg = 0.25
    psi_cat_full = propagate_nojump(prop_cat_full, cat_well.psi0, t_seg)
    psi_cat_m20 = propagate_nojump(prop_cat_m20, cat_well.psi0, t_seg)
    s_cat_full = nojump_survival(prop_cat_full, cat_well.psi0, t_seg)
    s_cat_m20 = nojump_survival(prop_cat_m20, cat_well.psi0, t_seg)

    true_state_trunc_err = norm(psi_cat_full - psi_cat_m20)
    true_surv_trunc_err = abs(s_cat_full - s_cat_m20)
    bnds_m20 = schur_nonnormal_bounds(prop_cat_m20, cat_well.psi0, t_seg)

    # Bound must be SOUND (true error <= certified bound) AND NON-TRIVIAL (< 1.0)!
    @test bnds_m20.numerical_abscissa <= 0.0
    @test bnds_m20.dissipative_propagator_norm_cap <= 1.0
    @test true_state_trunc_err <= bnds_m20.state_truncation_upper_bound
    @test true_surv_trunc_err <= bnds_m20.survival_truncation_upper_bound
    @test bnds_m20.state_truncation_upper_bound < 0.25
    @test bnds_m20.survival_truncation_upper_bound < 0.50

    # Negative control: unordered truncation (keeping fastest-decaying modes instead of slowest)
    prop_cat_bad = prepare_hybrid_propagator(
        cat_well.H, cat_well.c_ops; m_reduced=20, force_schur=true, unordered_truncation=true
    )
    bnds_bad = schur_nonnormal_bounds(prop_cat_bad, cat_well.psi0, t_seg)
    @test bnds_bad.fast_subspace_init_norm > 0.90  # rejects slow cat manifold!
    @test bnds_bad.state_truncation_upper_bound > 10.0 * bnds_m20.state_truncation_upper_bound

    # -------------------------------------------------------------------------
    # 4. Q2-09b: `:certified` First-Passage Enclosures across u in [1e-15, 1 - 1e-15]
    # -------------------------------------------------------------------------
    u_thresholds = [
        1e-15,
        1e-12,
        1e-9,
        1e-6,
        1e-3,
        0.25,
        0.50,
        0.90,
        1.0 - 1e-9,
        1.0 - 1e-12,
        1.0 - 1e-15,
    ]
    fp_records = NamedTuple[]
    for u in u_thresholds
        res_fp = certified_first_passage(ep_exact.H, ep_exact.c_ops, psi_ep0, u, 45.0)
        @test res_fp.crossed == true
        @test res_fp.krawczyk_certified == true
        @test res_fp.t_lo < res_fp.t_hi
        @test res_fp.bracket_width < 1e-12
        @test res_fp.s_at_t_lo_lower >= u
        @test res_fp.s_at_t_hi_upper <= u
        push!(fp_records, (
            u_threshold = u,
            t_lo = res_fp.t_lo,
            t_hi = res_fp.t_hi,
            bracket_width = res_fp.bracket_width,
            s_at_t_lo_lower = res_fp.s_at_t_lo_lower,
            s_at_t_hi_upper = res_fp.s_at_t_hi_upper,
        ))
    end

    # Also test `:certified` first-passage on an 8×8 physical two-mode cat sub-instance (Na=4, Nb=2)
    cat_small = two_mode_detuned_cat_model(; Na=4, Nb=2, kappa_a=0.8, kappa_b=4.0)
    fp_cat_records = NamedTuple[]
    for u in [1e-12, 1e-6, 0.5, 1.0 - 1e-12]
        res_c = certified_first_passage(cat_small.H, cat_small.c_ops, cat_small.psi0, u, 160.0)
        @test res_c.crossed == true
        @test res_c.bracket_width < 1e-11
        @test res_c.s_at_t_lo_lower >= u
        @test res_c.s_at_t_hi_upper <= u
        push!(fp_cat_records, (
            u_threshold = u,
            t_lo = res_c.t_lo,
            t_hi = res_c.t_hi,
            bracket_width = res_c.bracket_width,
        ))
    end

    # Negative controls: fail-closed rejection on non-Hermitian H and invalid u_threshold
    H_bad = ComplexF64[0.0 1.0; 2.0 0.0]
    @test_throws ArgumentError prepare_hybrid_propagator(H_bad, ep_exact.c_ops)
    @test_throws ArgumentError certified_first_passage(H_bad, ep_exact.c_ops, psi_ep0, 0.5, 10.0)
    @test_throws ArgumentError certified_first_passage(ep_exact.H, ep_exact.c_ops, psi_ep0, 0.0, 10.0)
    @test_throws ArgumentError certified_first_passage(ep_exact.H, ep_exact.c_ops, psi_ep0, 1.0, 10.0)

    # -------------------------------------------------------------------------
    # 5. Q2-10: Krylov-Schur & Quantics-MPO Scaling Benchmark (|α|^2 in {10, 20, 30})
    # -------------------------------------------------------------------------
    scaling_rows = krylov_quantics_scaling_benchmark()
    @test length(scaling_rows) == 3
    @test scaling_rows[3].quantics_vs_dense_mem_ratio < 0.25

    # Emit deterministic JSON report for independent Python/Arb verification (T1-Verifier)
    report = (
        prereg_id = "QC2-P3",
        julia_version = string(VERSION),
        upstream_dislou_commit = "01860e5977ba356c2c4741fa4c62f4256ee7dfd5",
        q2_08_hybrid_schur = (
            well_conditioned_mode = prop_hybrid.mode,
            well_conditioned_kappa_V = prop_hybrid.kappa_V,
            well_conditioned_overhead_ratio = overhead_ratio,
            near_ep_eps = 1e-18,
            near_ep_kappa_V = prop_ep_near.kappa_V,
            near_ep_unitarity_defect = prop_ep_near.unitarity_defect,
            near_ep_schur_rel_error = rel_err_schur_near,
            exact_jordan_ep_schur_rel_error = rel_err_schur_exact,
            naive_diagonal_failed_or_degraded = naive_failed_or_degraded,
            naive_near_ep_1e15_rel_error = naive_ill_err,
        ),
        q2_09_nonnormal_and_first_passage = (
            two_mode_cat_dim_full = prop_cat_m20.dim_full,
            two_mode_cat_dim_reduced = prop_cat_m20.dim_reduced,
            segment_time = t_seg,
            departure_from_normality_fro = bnds_m20.departure_from_normality_fro,
            numerical_abscissa = bnds_m20.numerical_abscissa,
            coupling_norm_T12 = bnds_m20.coupling_norm_T12,
            fast_subspace_init_norm = bnds_m20.fast_subspace_init_norm,
            true_state_trunc_error = true_state_trunc_err,
            certified_state_trunc_upper_bound = bnds_m20.state_truncation_upper_bound,
            true_survival_trunc_error = true_surv_trunc_err,
            certified_survival_trunc_upper_bound = bnds_m20.survival_truncation_upper_bound,
            unordered_negative_control_init_norm = bnds_bad.fast_subspace_init_norm,
            ep_model_params = (g = 4.0, gamma1 = 0.2, gamma2 = 2.0, eps_ep = 0.0),
            ep_first_passage_brackets = fp_records,
            cat_small_first_passage_brackets = fp_cat_records,
        ),
        q2_10_krylov_quantics_scaling = scaling_rows,
        proposed_tier = "proposed tier B (certified outward-rounded 256-bit ball first-passage & dissipative Schur Duhamel bounds) + proposed tier N (Julia 1.11 hybrid Schur & scaling benchmarks) — awaiting H-TIER",
    )

    out_path = joinpath(@__DIR__, "..", "out_w3_dislou_schur_report.json")
    open(out_path, "w") do io
        println(io, _json_val(report))
    end
    @test isfile(out_path)
end
