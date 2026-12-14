//! Dual-Scale Minimax Regret (`frustopt` port) over multi-regime physical cat-qubit uncertainty boxes `Lambda`
//! (QC2-P2 / W1.4 — Milestone `Q2-07`).
//!
//! Epistemic hygiene (`LL-02`, Rule 7):
//! - Does NOT assume any `alpha <-> 1/alpha` algebraic involution on single-mode cat noise.
//! - Transfers the rigorous two-stage minimax functional from `frustopt`:
//!   `Phi_chip(Lambda) = min_{theta_fab in Theta_fab} max_{lambda in Lambda} [ ln C_lambda(theta_fab) - ln m_lambda ]`,
//!   where `m_lambda = min_{theta in Theta_fab, feasible(theta, lambda)} C_lambda(theta)` is the per-regime
//!   oracle spacetime cost (in physical qubit-days) subject to `shot_error_total <= max_shot_error`.

use crate::{
    architecture::{
        evaluate_architecture_in_regime, ArchitectureEval, ChipArchitecture, NoiseRegime, Workload,
    },
    codes::LdpcCatFamily,
};

#[derive(Clone, Debug)]
pub struct CandidateRegretProfile {
    pub arch: ChipArchitecture,
    pub arch_label: String,
    pub epistemic_tier: &'static str,
    pub physical_qubits: u64,
    pub feasible_across_all_regimes: bool,
    pub per_regime_regret_nat: Vec<f64>,
    pub worst_case_regret_nat: f64,
    pub worst_case_cost_ratio: f64,
}

#[derive(Clone, Debug)]
pub struct MinimaxChipResult {
    pub workload: Workload,
    pub gamma_gate_tier_c: f64,
    pub max_shot_error: f64,
    pub regimes: Vec<NoiseRegime>,
    pub oracle_min_qubit_days_per_regime: Vec<f64>,
    pub phi_chip_nat: f64,
    pub phi_chip_cost_ratio: f64,
    pub minimax_winner: CandidateRegretProfile,
    pub fragile_asymptotic_optimum: CandidateRegretProfile,
    pub all_candidates: Vec<CandidateRegretProfile>,
}

/// Standard candidate hardware design space `Theta_fab` spanning pure-Z Repetition-cat,
/// pure-Z flip-chip LDPC-cat, Repetition-Elevator, and scaled LDPC-Elevator architectures.
#[must_use]
pub fn default_candidate_architectures(gamma_gate_tier_c: f64) -> Vec<ChipArchitecture> {
    vec![
        ChipArchitecture::RepetitionCat { d_rep: 15 },
        ChipArchitecture::RepetitionCat { d_rep: 17 },
        ChipArchitecture::RepetitionCat { d_rep: 19 },
        ChipArchitecture::RepetitionCat { d_rep: 21 },
        ChipArchitecture::LdpcCat {
            d_rep: 13,
            ldpc: LdpcCatFamily::D16,
            space_efficient: false,
        },
        ChipArchitecture::LdpcCat {
            d_rep: 15,
            ldpc: LdpcCatFamily::D16,
            space_efficient: false,
        },
        ChipArchitecture::LdpcCat {
            d_rep: 17,
            ldpc: LdpcCatFamily::D22,
            space_efficient: false,
        },
        ChipArchitecture::RepetitionElevator {
            d_z: 17,
            gamma_gate_tier_c,
        },
        ChipArchitecture::RepetitionElevator {
            d_z: 19,
            gamma_gate_tier_c,
        },
        ChipArchitecture::RepetitionElevator {
            d_z: 21,
            gamma_gate_tier_c,
        },
        ChipArchitecture::LdpcElevatorScaled {
            base_d_rep: 13,
            base_ldpc: LdpcCatFamily::D16,
            ref_rep_d: 15,
            d_z: 17,
            gamma_gate_tier_c,
        },
        ChipArchitecture::LdpcElevatorScaled {
            base_d_rep: 15,
            base_ldpc: LdpcCatFamily::D16,
            ref_rep_d: 15,
            d_z: 19,
            gamma_gate_tier_c,
        },
        ChipArchitecture::LdpcElevatorScaled {
            base_d_rep: 17,
            base_ldpc: LdpcCatFamily::D22,
            ref_rep_d: 17,
            d_z: 21,
            gamma_gate_tier_c,
        },
    ]
}

/// Standard 4-corner Carbon/Oxygen multi-regime physical uncertainty box `Lambda`:
/// - `p_Z` from target `5e-4` up to `1e-3`
/// - `p_X` from asymptotic 200-year bit-flip lifetime (`~8e-17` per `1 us` round)
///   down to 1.2-hour / Helium-2-scale bit-flip floor (`1e-11` per `1 us` round, `arXiv:2610.37839v2` Section C.9.4).
#[must_use]
pub fn standard_carbon_oxygen_regime_box() -> Vec<NoiseRegime> {
    vec![
        NoiseRegime {
            label: "asymptotic_200yr_pZ_5e-4",
            p_z: 5.0e-4,
            p_x: 8.0e-17,
        },
        NoiseRegime {
            label: "asymptotic_200yr_pZ_1e-3",
            p_z: 1.0e-3,
            p_x: 8.0e-17,
        },
        NoiseRegime {
            label: "decade_floor_pX_1e-13_pZ_5e-4",
            p_z: 5.0e-4,
            p_x: 1.0e-13,
        },
        NoiseRegime {
            label: "hour_floor_pX_1e-11_pZ_5e-4",
            p_z: 5.0e-4,
            p_x: 1.0e-11,
        },
        NoiseRegime {
            label: "hour_floor_pX_1e-11_pZ_1e-3",
            p_z: 1.0e-3,
            p_x: 1.0e-11,
        },
    ]
}

/// Solve the Dual-Scale Minimax Regret problem `Phi_chip(Lambda)` over `candidates` and `regimes`.
pub fn solve_minimax_regret(
    workload: Workload,
    candidates: &[ChipArchitecture],
    regimes: &[NoiseRegime],
    max_shot_error: f64,
    gamma_gate_tier_c: f64,
) -> Result<MinimaxChipResult, String> {
    if candidates.is_empty() {
        return Err("candidates set Theta_fab must be non-empty".into());
    }
    if regimes.is_empty() {
        return Err("regime set Lambda must be non-empty".into());
    }
    if !max_shot_error.is_finite() || !(0.0..1.0).contains(&max_shot_error) {
        return Err(format!("invalid max_shot_error: {max_shot_error}"));
    }

    // Evaluate `C_lambda(theta)` matrix (rows = candidates, cols = regimes)
    let mut evals: Vec<Vec<ArchitectureEval>> = Vec::with_capacity(candidates.len());
    for &cand in candidates {
        let mut row = Vec::with_capacity(regimes.len());
        for &reg in regimes {
            row.push(evaluate_architecture_in_regime(
                workload,
                cand,
                reg,
                max_shot_error,
            )?);
        }
        evals.push(row);
    }

    // Per-regime oracle minimum `m_lambda` among feasible candidates
    let mut oracle_min = Vec::with_capacity(regimes.len());
    for j in 0..regimes.len() {
        let mut m_j = f64::INFINITY;
        for row in &evals {
            if row[j].feasible && row[j].qubit_days_volume < m_j {
                m_j = row[j].qubit_days_volume;
            }
        }
        if !m_j.is_finite() {
            return Err(format!(
                "no candidate architecture is feasible in regime '{}' (p_Z={}, p_X={}) under max_shot_error={}",
                regimes[j].label, regimes[j].p_z, regimes[j].p_x, max_shot_error
            ));
        }
        oracle_min.push(m_j);
    }

    // Build regret profiles
    let mut profiles = Vec::with_capacity(candidates.len());
    for (i, &cand) in candidates.iter().enumerate() {
        let mut per_reg = Vec::with_capacity(regimes.len());
        let mut worst_reg = 0.0_f64;
        let mut all_feas = true;
        for (j, &m_j) in oracle_min.iter().enumerate() {
            let ev = &evals[i][j];
            if ev.feasible {
                let r = (ev.qubit_days_volume / m_j).ln().max(0.0);
                per_reg.push(r);
                if r > worst_reg {
                    worst_reg = r;
                }
            } else {
                all_feas = false;
                per_reg.push(f64::INFINITY);
                worst_reg = f64::INFINITY;
            }
        }
        profiles.push(CandidateRegretProfile {
            arch: cand,
            arch_label: evals[i][0].arch_label.clone(),
            epistemic_tier: evals[i][0].epistemic_tier,
            physical_qubits: evals[i][0].physical_qubits,
            feasible_across_all_regimes: all_feas,
            per_regime_regret_nat: per_reg,
            worst_case_regret_nat: worst_reg,
            worst_case_cost_ratio: if worst_reg.is_finite() {
                worst_reg.exp()
            } else {
                f64::INFINITY
            },
        });
    }

    // Single-point fragile asymptotic optimum = minimum cost in regime 0 (`regimes[0]`)
    let mut asymp_idx = 0usize;
    let mut asymp_best_cost = f64::INFINITY;
    for (i, row) in evals.iter().enumerate() {
        if row[0].feasible && row[0].qubit_days_volume < asymp_best_cost {
            asymp_best_cost = row[0].qubit_days_volume;
            asymp_idx = i;
        }
    }

    // Minimax winner = minimum `worst_case_regret_nat` (tie-broken by fewer physical qubits)
    let mut best_idx: Option<usize> = None;
    for (i, prof) in profiles.iter().enumerate() {
        if !prof.worst_case_regret_nat.is_finite() {
            continue;
        }
        match best_idx {
            None => best_idx = Some(i),
            Some(cur) => {
                let diff = prof.worst_case_regret_nat - profiles[cur].worst_case_regret_nat;
                if diff < -1e-12
                    || (diff.abs() <= 1e-12 && prof.physical_qubits < profiles[cur].physical_qubits)
                {
                    best_idx = Some(i);
                }
            }
        }
    }

    let winner_idx = best_idx.ok_or_else(|| {
        "no single static chip architecture survives all regimes in Lambda under max_shot_error"
            .to_string()
    })?;

    let winner = profiles[winner_idx].clone();
    let fragile = profiles[asymp_idx].clone();

    Ok(MinimaxChipResult {
        workload,
        gamma_gate_tier_c,
        max_shot_error,
        regimes: regimes.to_vec(),
        oracle_min_qubit_days_per_regime: oracle_min,
        phi_chip_nat: winner.worst_case_regret_nat,
        phi_chip_cost_ratio: winner.worst_case_cost_ratio,
        minimax_winner: winner,
        fragile_asymptotic_optimum: fragile,
        all_candidates: profiles,
    })
}
