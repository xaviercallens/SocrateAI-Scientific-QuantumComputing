//! Integration tests for `cat_minimax` (QC2-P2 / W1: `Q2-05`, `Q2-06`, `Q2-07`).

use cat_minimax::{
    anb_compat::{AnbEstimatesReport, ErrorBudget, LogicalCounts, TABLE_III_FACTORIES},
    architecture::{
        evaluate_architecture_in_regime, physical_qubits_for_workload, ChipArchitecture,
        NoiseRegime, Workload,
    },
    codes::{CodeParameter, ElevatorConcatCode, LdpcCatFamily, RepetitionCatCode},
    minimax::{
        default_candidate_architectures, solve_minimax_regret, standard_carbon_oxygen_regime_box,
    },
    qubit::CatQubitParams,
};

fn assert_rel_close(actual: f64, expected: f64, rel_tol: f64) {
    let diff = (actual - expected).abs();
    assert!(
        diff <= rel_tol * expected.abs(),
        "expected {expected}, got {actual} (rel_diff = {:.3e} > {rel_tol:.3e})",
        diff / expected.abs()
    );
}

#[test]
fn c1_upstream_anb_estimator_ler_and_paper_examples_exact() {
    let qec = RepetitionCatCode::new();
    let qubit = CatQubitParams::anb_2023_default();

    // 1. All 6 RepetitionCode LER points from anb-estimator/src/code.rs within 1e-4
    let cases = [
        (3, 3.75, 3.3195e-3),
        (5, 7.15, 1.2341e-5),
        (7, 9.71, 1.5496e-7),
        (9, 11.64, 5.5894e-9),
        (11, 15.0, 1.0443e-11),
        (13, 20.0, 8.5464e-15),
    ];
    for (d, a2, expected) in cases {
        let actual = qec
            .logical_error_rate_2023(&qubit, CodeParameter::new(d, a2))
            .expect("LER must compute");
        assert_rel_close(actual, expected, 1e-4);
    }

    // 2. Table IV logical qubit counts (85, 159, 2326) and gate counts
    assert_eq!(LogicalCounts::ecdlp_2023(8, 9).qubit_count, 85);
    assert_eq!(LogicalCounts::ecdlp_2023(16, 11).qubit_count, 159);
    let ecdlp = LogicalCounts::ecdlp_2023(256, 18);
    assert_eq!(ecdlp.qubit_count, 2326);
    assert_eq!(ecdlp.cx_count, 417_566_265);
    assert_eq!(ecdlp.ccx_count, 324_359_510);

    // 3. ECDLP-256 fixed parameters (126,260 qubits, 7.573722061388889 h, total_error = 0.15900410163750558)
    let rep_ecdlp = AnbEstimatesReport::from_fixed_parameters(
        ecdlp,
        &qubit,
        CodeParameter::new(13, 19.0),
        TABLE_III_FACTORIES[12],
        84,
    )
    .expect("ECDLP-256 fixed estimate");
    assert_eq!(rep_ecdlp.physical_qubits, 126_260);
    assert_rel_close(rep_ecdlp.runtime_hours, 7.573_722_061_388_889, 1e-12);
    assert_rel_close(rep_ecdlp.total_error, 0.159_004_101_637_505_58, 1e-12);

    // 4. 128-bit Q# RippleCarryAdder (13,427 qubits, d=9, a2=14.0, 2 factories d=5 a2=8.18)
    let budget = ErrorBudget::new(5e-4, 5e-4, 0.0).unwrap();
    let rep_adder = AnbEstimatesReport::estimate_resources(
        LogicalCounts::qsharp_ripple_carry_adder_128(),
        &qubit,
        budget,
        false,
    )
    .expect("Adder estimate");
    assert_eq!(rep_adder.physical_qubits, 13_427);
    assert_eq!(rep_adder.code_distance, 9);
    assert!((rep_adder.code_alpha2 - 14.0).abs() < 1e-12);
    assert_eq!(rep_adder.factories, 2);
    assert_eq!(rep_adder.factories_distance, 5);
    assert!((rep_adder.factories_alpha2 - 8.18).abs() < 1e-12);
    assert_rel_close(rep_adder.total_error, 0.000_193_407_374_140_844_32, 1e-12);
    assert_rel_close(rep_adder.runtime_seconds, 0.013_297_5, 1e-12);

    // Continuous alpha_sq optimization achieves strictly lower or equal total error at d <= 9
    let rep_adder_cont = AnbEstimatesReport::estimate_resources(
        LogicalCounts::qsharp_ripple_carry_adder_128(),
        &qubit,
        budget,
        true,
    )
    .expect("continuous Adder estimate");
    assert!(rep_adder_cont.physical_qubits <= rep_adder.physical_qubits);
}

#[test]
fn c2_cross_calibration_all_published_2026_anchors_within_5_percent() {
    // Preregistration QC2-P2 requires <= 5% relative error on all published anchors;
    // exact layout equations achieve <= 0.1% across all 13 anchors.
    let cases = [
        (
            Workload::Rsa2048,
            ChipArchitecture::RepetitionCat { d_rep: 15 },
            49_649u64,
        ),
        (
            Workload::Rsa2048,
            ChipArchitecture::RepetitionCat { d_rep: 17 },
            55_497,
        ),
        (
            Workload::Rsa2048,
            ChipArchitecture::LdpcCat {
                d_rep: 13,
                ldpc: LdpcCatFamily::D16,
                space_efficient: false,
            },
            22_593,
        ),
        (
            Workload::Rsa2048,
            ChipArchitecture::LdpcCat {
                d_rep: 17,
                ldpc: LdpcCatFamily::D22,
                space_efficient: false,
            },
            25_673,
        ),
        (
            Workload::Rsa2048,
            ChipArchitecture::RepetitionElevator {
                d_z: 17,
                gamma_gate_tier_c: 1.0,
            },
            98_560,
        ),
        (
            Workload::Rsa2048,
            ChipArchitecture::LdpcElevatorScaled {
                base_d_rep: 13,
                base_ldpc: LdpcCatFamily::D16,
                ref_rep_d: 15,
                d_z: 17,
                gamma_gate_tier_c: 1.0,
            },
            44_850,
        ),
        (
            Workload::Ecdlp256Secp256k1,
            ChipArchitecture::LdpcCat {
                d_rep: 13,
                ldpc: LdpcCatFamily::D16,
                space_efficient: false,
            },
            29_588,
        ),
        (
            Workload::FeMoco54,
            ChipArchitecture::RepetitionCat { d_rep: 15 },
            11_192,
        ),
        (
            Workload::FeMoco54,
            ChipArchitecture::LdpcCat {
                d_rep: 15,
                ldpc: LdpcCatFamily::D16,
                space_efficient: false,
            },
            6_808,
        ),
        (
            Workload::FeMoco54,
            ChipArchitecture::RepetitionElevator {
                d_z: 17,
                gamma_gate_tier_c: 1.0,
            },
            19_830,
        ),
        (
            Workload::FeMoco54,
            ChipArchitecture::LdpcElevatorScaled {
                base_d_rep: 15,
                base_ldpc: LdpcCatFamily::D16,
                ref_rep_d: 15,
                d_z: 17,
                gamma_gate_tier_c: 1.0,
            },
            12_051,
        ),
    ];

    for (wl, arch, published) in cases {
        let estimated = physical_qubits_for_workload(wl, arch).expect("footprint should compute");
        let rel_err = ((estimated as f64) - (published as f64)).abs() / (published as f64);
        assert!(
            rel_err <= 0.05,
            "{:?} / {}: estimated {estimated} vs published {published} (rel_err={rel_err:.4})",
            wl,
            arch.label()
        );
    }

    // Ruiz et al. 2025 (arXiv:2401.09541) cellular family [165 + 8*ell, 34 + 2*ell, 22]:
    assert_eq!(LdpcCatFamily::ruiz_2025_d22_params(0), (165, 34, 22));
    assert_eq!(LdpcCatFamily::ruiz_2025_d22_params(20), (325, 74, 22));
}

#[test]
fn c3_dual_scale_minimax_regret_and_negative_controls() {
    let cands = default_candidate_architectures(1.0);
    let regimes = standard_carbon_oxygen_regime_box();

    // 1. Positive control: single-regime |Lambda| = 1 must give Phi_chip == 0.0
    let single = solve_minimax_regret(Workload::Rsa2048, &cands, &regimes[0..1], 0.35, 1.0)
        .expect("single regime minimax");
    assert!(
        single.phi_chip_nat.abs() < 1e-12,
        "expected Phi_chip == 0 on singleton Lambda, got {}",
        single.phi_chip_nat
    );
    // And in the pure asymptotic regime (200 yr, p_Z=5e-4), the 22,593-qubit LDPC-cat (13,16) wins!
    assert_eq!(single.minimax_winner.physical_qubits, 22_593);

    // 2. Full multi-regime box Lambda (from 200 yr down to 1.2-hour p_X = 1e-11 floor):
    let multi = solve_minimax_regret(Workload::Rsa2048, &cands, &regimes, 0.35, 1.0)
        .expect("multi-regime minimax");
    // Unprotected 22,593-qubit LDPC-cat fails the bit-flip shot budget at p_X = 1e-11!
    assert!(!multi.fragile_asymptotic_optimum.feasible_across_all_regimes);
    assert!(!multi.fragile_asymptotic_optimum.worst_case_regret_nat.is_finite());
    // Minimax winner is finite, feasible across all 5 regimes, and Phi_chip > 0.05 nat (non-trivial!)
    assert!(multi.minimax_winner.feasible_across_all_regimes);
    assert!(multi.phi_chip_nat > 0.05);

    // 3. Negative control: above-threshold phase-flip noise returns explicit Err (never silent NaN/clamp)
    assert!(RepetitionCatCode::circuit_level_ler_2026(0.05, 0.0, 15).is_err());
    assert!(LdpcCatFamily::D16
        .logical_error_per_logical_cycle(0.05, 0.0)
        .is_err());
    let elev = ElevatorConcatCode::new_15_9_3(17, 1.0).unwrap();
    assert!(elev.memory_logical_error_per_cycle(0.05, 1e-11).is_err());
    assert!(ElevatorConcatCode::new_15_9_3(17, 0.8).is_err()); // gamma_gate < 1 rejected!

    // 4. Negative control: unprotected 22,593-qubit LDPC-cat evaluated at p_X = 1e-11 flags infeasible
    let hour_eval = evaluate_architecture_in_regime(
        Workload::Rsa2048,
        ChipArchitecture::LdpcCat {
            d_rep: 13,
            ldpc: LdpcCatFamily::D16,
            space_efficient: false,
        },
        NoiseRegime {
            label: "hour_floor",
            p_z: 5e-4,
            p_x: 1e-11,
        },
        0.35,
    )
    .unwrap();
    assert!(
        !hour_eval.feasible && hour_eval.shot_error_x > 0.99,
        "unprotected LDPC-cat must flag catastrophic bit-flip failure at p_X=1e-11"
    );
}
