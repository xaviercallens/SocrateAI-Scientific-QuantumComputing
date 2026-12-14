//! CLI generator for reproducible Wave 1 W1 JSON report (`out_wave1_minimax_report.json`).

use std::fmt::Write as _;
use std::fs;
use std::path::PathBuf;

use cat_minimax::{
    anb_compat::{AnbEstimatesReport, ErrorBudget, LogicalCounts, TABLE_III_FACTORIES},
    architecture::{physical_qubits_for_workload, ChipArchitecture, Workload},
    codes::{CodeParameter, LdpcCatFamily},
    minimax::{
        default_candidate_architectures, solve_minimax_regret, standard_carbon_oxygen_regime_box,
    },
    qubit::CatQubitParams,
};

fn fmt_f64(x: f64) -> String {
    if x.is_finite() {
        format!("{x:.12}")
    } else {
        "\"INF\"".to_string()
    }
}

pub fn generate_json_report() -> Result<String, String> {
    let qubit_default = CatQubitParams::anb_2023_default();

    // 1. Upstream anb-estimator (2023) anchors
    let ecdlp_2023 = AnbEstimatesReport::from_fixed_parameters(
        LogicalCounts::ecdlp_2023(256, 18),
        &qubit_default,
        CodeParameter::new(13, 19.0),
        TABLE_III_FACTORIES[12],
        84,
    )?;
    let adder_budget = ErrorBudget::new(5e-4, 5e-4, 0.0)?;
    let adder_grid = AnbEstimatesReport::estimate_resources(
        LogicalCounts::qsharp_ripple_carry_adder_128(),
        &qubit_default,
        adder_budget,
        false,
    )?;
    let adder_cont = AnbEstimatesReport::estimate_resources(
        LogicalCounts::qsharp_ripple_carry_adder_128(),
        &qubit_default,
        adder_budget,
        true,
    )?;

    // 2. Published 2026 calibration anchors (arXiv:2610.37839v2 & arXiv:2610.37840v2)
    let anchors: [(&str, Workload, ChipArchitecture, u64, &str); 13] = [
        (
            "RSA2048_RepCat_pZ_5e-4_d15",
            Workload::Rsa2048,
            ChipArchitecture::RepetitionCat { d_rep: 15 },
            49_649,
            "arXiv:2610.37839v2 Eq. 106 & Sec. C.7.2",
        ),
        (
            "RSA2048_RepCat_pZ_1e-3_d17",
            Workload::Rsa2048,
            ChipArchitecture::RepetitionCat { d_rep: 17 },
            55_497,
            "arXiv:2610.37839v2 Eq. 106 & Table 32",
        ),
        (
            "RSA2048_LdpcCat_pZ_5e-4_13_16",
            Workload::Rsa2048,
            ChipArchitecture::LdpcCat {
                d_rep: 13,
                ldpc: LdpcCatFamily::D16,
                space_efficient: false,
            },
            22_593,
            "arXiv:2610.37839v2 Eq. 129 & Table 1",
        ),
        (
            "RSA2048_LdpcCat_pZ_1e-3_17_22",
            Workload::Rsa2048,
            ChipArchitecture::LdpcCat {
                d_rep: 17,
                ldpc: LdpcCatFamily::D22,
                space_efficient: false,
            },
            25_673,
            "arXiv:2610.37839v2 Eq. 129 & Sec. C.8.2",
        ),
        (
            "RSA2048_RepElevator_pZ_5e-4_dZ17",
            Workload::Rsa2048,
            ChipArchitecture::RepetitionElevator {
                d_z: 17,
                gamma_gate_tier_c: 1.0,
            },
            98_560,
            "arXiv:2610.37839v2 Sec. C.9.4 & Table 32",
        ),
        (
            "RSA2048_LdpcElevator_pZ_5e-4_dZ17",
            Workload::Rsa2048,
            ChipArchitecture::LdpcElevatorScaled {
                base_d_rep: 13,
                base_ldpc: LdpcCatFamily::D16,
                ref_rep_d: 15,
                d_z: 17,
                gamma_gate_tier_c: 1.0,
            },
            44_850,
            "arXiv:2610.37839v2 Table 32 (~45,000 in abstract)",
        ),
        (
            "ECDLP256_LdpcCat_pZ_5e-4_13_16",
            Workload::Ecdlp256Secp256k1,
            ChipArchitecture::LdpcCat {
                d_rep: 13,
                ldpc: LdpcCatFamily::D16,
                space_efficient: false,
            },
            29_588,
            "arXiv:2610.37839v2 Eq. 173 & Table 1",
        ),
        (
            "FeMoco54_RepCat_pZ_5e-4_d15",
            Workload::FeMoco54,
            ChipArchitecture::RepetitionCat { d_rep: 15 },
            11_192,
            "arXiv:2610.37840v2 Eq. 37, Table 1 & Table 6",
        ),
        (
            "FeMoco54_RepCat_pZ_1e-3_d17",
            Workload::FeMoco54,
            ChipArchitecture::RepetitionCat { d_rep: 17 },
            12_072,
            "arXiv:2610.37840v2 Eq. 37 & Table 6",
        ),
        (
            "FeMoco54_LdpcCat_pZ_5e-4_15_16",
            Workload::FeMoco54,
            ChipArchitecture::LdpcCat {
                d_rep: 15,
                ldpc: LdpcCatFamily::D16,
                space_efficient: false,
            },
            6_808,
            "arXiv:2610.37840v2 Eq. 41, Table 1 & Table 8",
        ),
        (
            "FeMoco54_LdpcCat_pZ_1e-3_17_22",
            Workload::FeMoco54,
            ChipArchitecture::LdpcCat {
                d_rep: 17,
                ldpc: LdpcCatFamily::D22,
                space_efficient: false,
            },
            7_280,
            "arXiv:2610.37840v2 Eq. 41 & Table 8",
        ),
        (
            "FeMoco54_RepElevator_pZ_5e-4_dZ17",
            Workload::FeMoco54,
            ChipArchitecture::RepetitionElevator {
                d_z: 17,
                gamma_gate_tier_c: 1.0,
            },
            19_830,
            "arXiv:2610.37840v2 Sec. V.4",
        ),
        (
            "FeMoco54_LdpcElevator_pZ_5e-4_dZ17",
            Workload::FeMoco54,
            ChipArchitecture::LdpcElevatorScaled {
                base_d_rep: 15,
                base_ldpc: LdpcCatFamily::D16,
                ref_rep_d: 15,
                d_z: 17,
                gamma_gate_tier_c: 1.0,
            },
            12_051,
            "arXiv:2610.37840v2 Sec. V.4 (77% rounded ratio -> 12,051; exact ratio -> 12,062)",
        ),
    ];

    let mut out = String::with_capacity(16384);
    out.push_str("{\n");
    out.push_str("  \"prereg_id\": \"QC2-P2\",\n");
    out.push_str("  \"epistemic_status\": \"proposed tier N (awaiting H-TIER); Elevator gamma_gate sensitivity explicitly marked Tier C\",\n");

    // Write upstream anb-estimator block
    let _ = writeln!(
        out,
        "  \"anb_estimator_2023_regression\": {{\n    \"ecdlp_256_fixed_physical_qubits\": {},\n    \"ecdlp_256_fixed_runtime_hours\": {},\n    \"ecdlp_256_fixed_total_error\": {},\n    \"adder_128_grid_physical_qubits\": {},\n    \"adder_128_grid_runtime_seconds\": {},\n    \"adder_128_grid_total_error\": {},\n    \"adder_128_continuous_alpha2\": {},\n    \"adder_128_continuous_total_error\": {}\n  }},",
        ecdlp_2023.physical_qubits,
        fmt_f64(ecdlp_2023.runtime_hours),
        fmt_f64(ecdlp_2023.total_error),
        adder_grid.physical_qubits,
        fmt_f64(adder_grid.runtime_seconds),
        fmt_f64(adder_grid.total_error),
        fmt_f64(adder_cont.code_alpha2),
        fmt_f64(adder_cont.total_error)
    );

    // Write 2026 calibration anchors
    out.push_str("  \"published_2026_calibration\": [\n");
    for (idx, (id, wl, arch, pub_q, src)) in anchors.iter().enumerate() {
        let est_q = physical_qubits_for_workload(*wl, *arch)?;
        let rel_err = ((est_q as f64) - (*pub_q as f64)).abs() / (*pub_q as f64);
        let comma = if idx + 1 < anchors.len() { "," } else { "" };
        let _ = writeln!(
            out,
            "    {{\"id\": \"{id}\", \"workload\": \"{}\", \"estimated_qubits\": {est_q}, \"published_qubits\": {pub_q}, \"rel_error\": {}, \"source\": \"{src}\"}}{comma}",
            wl.name(),
            fmt_f64(rel_err)
        );
    }
    out.push_str("  ],\n");

    // 3. Dual-Scale Minimax Regret across workloads at baseline gamma_gate = 1.0
    let regimes = standard_carbon_oxygen_regime_box();
    let workloads = [
        Workload::Rsa2048,
        Workload::Ecdlp256Secp256k1,
        Workload::FeMoco54,
    ];
    out.push_str("  \"dual_scale_minimax_results\": [\n");
    for (w_idx, &wl) in workloads.iter().enumerate() {
        let cands = default_candidate_architectures(1.0);
        let res = solve_minimax_regret(wl, &cands, &regimes, 0.35, 1.0)?;
        let cands_no_ldpc_elev: Vec<ChipArchitecture> = cands
            .iter()
            .copied()
            .filter(|c| !matches!(c, ChipArchitecture::LdpcElevatorScaled { .. }))
            .collect();
        let res_nl = solve_minimax_regret(wl, &cands_no_ldpc_elev, &regimes, 0.35, 1.0)?;
        let comma = if w_idx + 1 < workloads.len() { "," } else { "" };
        let _ = writeln!(
            out,
            "    {{\n      \"workload\": \"{}\",\n      \"gamma_gate_tier_c\": 1.0,\n      \"max_shot_error\": 0.35,\n      \"phi_chip_nat\": {},\n      \"phi_chip_cost_ratio\": {},\n      \"minimax_winner\": {{\"label\": \"{}\", \"tier\": \"{}\", \"physical_qubits\": {}, \"worst_regret_nat\": {}}},\n      \"minimax_winner_without_scaled_ldpc_elevator\": {{\"label\": \"{}\", \"tier\": \"{}\", \"physical_qubits\": {}, \"worst_regret_nat\": {}}},\n      \"fragile_asymptotic_optimum\": {{\"label\": \"{}\", \"physical_qubits\": {}, \"feasible_across_all_regimes\": {}, \"worst_regret_nat\": {}}}\n    }}{comma}",
            wl.name(),
            fmt_f64(res.phi_chip_nat),
            fmt_f64(res.phi_chip_cost_ratio),
            res.minimax_winner.arch_label,
            res.minimax_winner.epistemic_tier,
            res.minimax_winner.physical_qubits,
            fmt_f64(res.minimax_winner.worst_case_regret_nat),
            res_nl.minimax_winner.arch_label,
            res_nl.minimax_winner.epistemic_tier,
            res_nl.minimax_winner.physical_qubits,
            fmt_f64(res_nl.minimax_winner.worst_case_regret_nat),
            res.fragile_asymptotic_optimum.arch_label,
            res.fragile_asymptotic_optimum.physical_qubits,
            res.fragile_asymptotic_optimum.feasible_across_all_regimes,
            fmt_f64(res.fragile_asymptotic_optimum.worst_case_regret_nat)
        );
    }
    out.push_str("  ],\n");

    // 4. Tier-C gamma_gate sensitivity sweep on RSA-2048
    let gammas = [1.0_f64, 1.25, 1.5, 2.0, 3.0];
    out.push_str("  \"tier_c_elevator_gamma_gate_sensitivity_rsa2048\": [\n");
    for (g_idx, &g) in gammas.iter().enumerate() {
        let cands = default_candidate_architectures(g);
        let res = solve_minimax_regret(Workload::Rsa2048, &cands, &regimes, 0.35, g)?;
        let comma = if g_idx + 1 < gammas.len() { "," } else { "" };
        let _ = writeln!(
            out,
            "    {{\"gamma_gate_tier_c\": {:.2}, \"winner\": \"{}\", \"winner_qubits\": {}, \"phi_chip_nat\": {}, \"phi_chip_cost_ratio\": {}}}{comma}",
            g,
            res.minimax_winner.arch_label,
            res.minimax_winner.physical_qubits,
            fmt_f64(res.phi_chip_nat),
            fmt_f64(res.phi_chip_cost_ratio)
        );
    }
    out.push_str("  ]\n}\n");

    Ok(out)
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let json = generate_json_report().expect("cat_minimax report generation must succeed");
    if let Some(pos) = args.iter().position(|a| a == "--json-out") {
        let target = PathBuf::from(args.get(pos + 1).expect("missing path after --json-out"));
        fs::write(&target, &json).expect("failed to write JSON report");
    } else {
        print!("{json}");
    }
}
