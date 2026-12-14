//! Full compatibility layer with `Alice-Bob-SW/anb-estimator` (`arXiv:2302.06639`),
//! extended to continuous `CatQubitParams` (`k1_k2, px_sat, inv_kappa2_ns`) and continuous `alpha_sq`
//! optimization (QC2-P2 / W1.1 & W1.3 Control C1).

use crate::{
    codes::{CodeParameter, RepetitionCatCode},
    qubit::CatQubitParams,
};

/// Logical algorithm counts `(qubit_count, cx_count, ccx_count)` (`anb-estimator/src/counter.rs`).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct LogicalCounts {
    pub qubit_count: u64,
    pub cx_count: u64,
    pub ccx_count: u64,
}

impl LogicalCounts {
    #[must_use]
    pub const fn new(qubit_count: u64, cx_count: u64, ccx_count: u64) -> Self {
        Self {
            qubit_count,
            cx_count,
            ccx_count,
        }
    }

    /// ECDLP gate & qubit count formula from `arXiv:2302.06639` App. C.10/C.11 (`tests/paper_examples.rs`).
    #[must_use]
    pub const fn ecdlp_2023(bit_size: u64, window_size: u64) -> Self {
        let qubit_count = 9 * bit_size + window_size + 4;
        let cx_count = (448 * bit_size * bit_size * bit_size).div_ceil(window_size);
        let ccx_count = (348 * bit_size * bit_size * bit_size).div_ceil(window_size);
        Self::new(qubit_count, cx_count, ccx_count)
    }

    /// Exact logical counts produced by Q# `RippleCarryCGIncByLE` on 128-bit integers (`qsharp/Adder.qs`).
    #[must_use]
    pub const fn qsharp_ripple_carry_adder_128() -> Self {
        Self::new(384, 760, 127)
    }

    /// Mapped logical qubits including horizontal routing (`q + ceil(q/2) + 1`).
    #[must_use]
    pub const fn logical_qubits(&self) -> u64 {
        self.qubit_count + self.qubit_count.div_ceil(2) + 1
    }

    /// Algorithmic logical depth in QEC cycles (`ceil(2.2 * cx + 10.1 * ccx)`).
    #[must_use]
    pub fn logical_depth(&self) -> u64 {
        ((self.cx_count as f64) * 2.2 + (self.ccx_count as f64) * 10.1).ceil() as u64
    }

    #[must_use]
    pub const fn num_magic_states(&self) -> u64 {
        self.ccx_count
    }
}

/// Partitioned error budget `(logical, magic_states, rotations)` (`resource_estimator::ErrorBudget`).
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct ErrorBudget {
    pub logical: f64,
    pub magic_states: f64,
    pub rotations: f64,
}

impl ErrorBudget {
    pub fn new(logical: f64, magic_states: f64, rotations: f64) -> Result<Self, String> {
        if !logical.is_finite()
            || !magic_states.is_finite()
            || !rotations.is_finite()
            || logical < 0.0
            || magic_states < 0.0
            || rotations < 0.0
            || logical + magic_states + rotations >= 1.0
        {
            return Err("invalid ErrorBudget components".into());
        }
        Ok(Self {
            logical,
            magic_states,
            rotations,
        })
    }
}

/// Precomputed Toffoli magic-state factory entry from `arXiv:2302.06639` Table III (p. 35).
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct ToffoliFactory {
    pub code_parameter: CodeParameter,
    pub error_probability: f64,
    pub steps: usize,
    pub acceptance_probability: f64,
}

impl ToffoliFactory {
    /// Physical qubits per factory: `(4 + 1) * (2d - 1)` (`arXiv:2302.06639`, p. 27).
    #[must_use]
    pub const fn physical_qubits(&self) -> u64 {
        5 * (2 * self.code_parameter.distance - 1)
    }

    /// Average heralded factory duration in nanoseconds (`89.2 * (1/kappa_2) / |alpha|^2 * steps / p_acc`).
    #[must_use]
    pub fn duration_ns(&self, qubit: &CatQubitParams) -> u64 {
        let gate_time = 89.2 * qubit.inv_kappa2_ns / self.code_parameter.alpha_sq;
        (gate_time * (self.steps as f64) / self.acceptance_probability).round() as u64
    }

    /// Normalized spacetime volume `physical_qubits * duration_ns`.
    #[must_use]
    pub fn normalized_volume(&self, qubit: &CatQubitParams) -> u64 {
        self.physical_qubits() * self.duration_ns(qubit)
    }
}

/// All 15 Toffoli factories from `arXiv:2302.06639` Table III (verbatim from `anb-estimator/src/factories.rs`).
pub const TABLE_III_FACTORIES: [ToffoliFactory; 15] = [
    ToffoliFactory {
        code_parameter: CodeParameter::new(3, 3.75),
        error_probability: 1.05e-3,
        steps: 23,
        acceptance_probability: 0.84,
    },
    ToffoliFactory {
        code_parameter: CodeParameter::new(3, 5.08),
        error_probability: 1.02e-4,
        steps: 29,
        acceptance_probability: 0.745,
    },
    ToffoliFactory {
        code_parameter: CodeParameter::new(3, 5.32),
        error_probability: 8.14e-5,
        steps: 35,
        acceptance_probability: 0.66,
    },
    ToffoliFactory {
        code_parameter: CodeParameter::new(5, 7.15),
        error_probability: 4.62e-6,
        steps: 46,
        acceptance_probability: 0.456,
    },
    ToffoliFactory {
        code_parameter: CodeParameter::new(5, 8.18),
        error_probability: 7.00e-7,
        steps: 53,
        acceptance_probability: 0.362,
    },
    ToffoliFactory {
        code_parameter: CodeParameter::new(5, 8.38),
        error_probability: 5.36e-7,
        steps: 60,
        acceptance_probability: 0.288,
    },
    ToffoliFactory {
        code_parameter: CodeParameter::new(7, 9.71),
        error_probability: 6.14e-8,
        steps: 73,
        acceptance_probability: 0.148,
    },
    ToffoliFactory {
        code_parameter: CodeParameter::new(7, 10.76),
        error_probability: 8.40e-9,
        steps: 81,
        acceptance_probability: 0.105,
    },
    ToffoliFactory {
        code_parameter: CodeParameter::new(7, 11.06),
        error_probability: 5.16e-9,
        steps: 89,
        acceptance_probability: 0.0727,
    },
    ToffoliFactory {
        code_parameter: CodeParameter::new(9, 11.64),
        error_probability: 2.28e-9,
        steps: 104,
        acceptance_probability: 0.0262,
    },
    ToffoliFactory {
        code_parameter: CodeParameter::new(9, 12.83),
        error_probability: 2.30e-10,
        steps: 113,
        acceptance_probability: 0.0154,
    },
    ToffoliFactory {
        code_parameter: CodeParameter::new(9, 13.44),
        error_probability: 7.36e-11,
        steps: 122,
        acceptance_probability: 0.00975,
    },
    ToffoliFactory {
        code_parameter: CodeParameter::new(19, 17.35),
        error_probability: 7.90e-12,
        steps: 9576,
        acceptance_probability: 1.0,
    },
    ToffoliFactory {
        code_parameter: CodeParameter::new(21, 18.94),
        error_probability: 5.40e-13,
        steps: 14112,
        acceptance_probability: 1.0,
    },
    ToffoliFactory {
        code_parameter: CodeParameter::new(23, 20.53),
        error_probability: 3.74e-14,
        steps: 21344,
        acceptance_probability: 1.0,
    },
];

/// Output report compatible with `anb_estimator::EstimatesReport`.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct AnbEstimatesReport {
    pub physical_qubits: u64,
    pub runtime_ns: u64,
    pub runtime_seconds: f64,
    pub runtime_hours: f64,
    pub total_error: f64,
    pub code_distance: u64,
    pub code_alpha2: f64,
    pub factories: u64,
    pub factories_distance: u64,
    pub factories_alpha2: f64,
}

impl AnbEstimatesReport {
    /// Replicate `AliceAndBobEstimates::from_fixed_parameters` (`anb-estimator/src/estimates.rs`).
    pub fn from_fixed_parameters(
        counts: LogicalCounts,
        qubit: &CatQubitParams,
        code_parameter: CodeParameter,
        factory: ToffoliFactory,
        num_factories: u64,
    ) -> Result<Self, String> {
        qubit.validate()?;
        if num_factories == 0 {
            return Err("num_factories must be >= 1".into());
        }
        let qec = RepetitionCatCode::new();
        let ler = qec.logical_error_rate_2023(qubit, code_parameter)?;
        let cycle_ns = RepetitionCatCode::logical_cycle_time_ns(qubit, code_parameter.distance)?;
        let logical_qubits = counts.logical_qubits();
        let min_cycles = counts.logical_depth();
        let num_magic = counts.num_magic_states();

        let num_cycles = if num_magic == 0 {
            min_cycles
        } else {
            let req_runs = num_magic.div_ceil(num_factories);
            let req_duration_ns = req_runs * factory.duration_ns(qubit);
            let magic_cycles = req_duration_ns.div_ceil(cycle_ns);
            min_cycles.max(magic_cycles)
        };

        let patch_phys = logical_qubits * RepetitionCatCode::physical_qubits_per_logical(code_parameter.distance)?;
        let fac_phys = if num_magic == 0 {
            0
        } else {
            num_factories * factory.physical_qubits()
        };
        let copies = if num_magic == 0 { 0 } else { num_factories };
        let boundary_corr = if num_magic == 0 {
            0
        } else {
            2 * factory.code_parameter.distance.abs_diff(code_parameter.distance)
        };
        let additional_routing = 2 * (3 * (logical_qubits + copies * 5) - 1);
        let physical_qubits = patch_phys + fac_phys + additional_routing + boundary_corr;

        let runtime_ns = num_cycles * cycle_ns;
        let runtime_seconds = (runtime_ns as f64) * 1.0e-9;
        let runtime_hours = runtime_seconds / 3600.0;

        let logical_err = ((num_cycles * logical_qubits) as f64) * ler;
        let magic_err = (num_magic as f64) * factory.error_probability;
        let total_error = logical_err + magic_err;

        Ok(Self {
            physical_qubits,
            runtime_ns,
            runtime_seconds,
            runtime_hours,
            total_error,
            code_distance: code_parameter.distance,
            code_alpha2: code_parameter.alpha_sq,
            factories: copies,
            factories_distance: factory.code_parameter.distance,
            factories_alpha2: factory.code_parameter.alpha_sq,
        })
    }

    /// Estimate resources within `budget`, either on the upstream integer `|alpha|^2 in 1..=30` grid
    /// (`continuous_alpha = false`, reproducing `anb-estimator` bit-for-bit) or with continuous `|alpha|^2`
    /// optimization (`continuous_alpha = true`).
    pub fn estimate_resources(
        counts: LogicalCounts,
        qubit: &CatQubitParams,
        budget: ErrorBudget,
        continuous_alpha: bool,
    ) -> Result<Self, String> {
        qubit.validate()?;
        let qec = RepetitionCatCode::new();
        let logical_qubits = counts.logical_qubits();
        let min_cycles = counts.logical_depth();
        if min_cycles == 0 || logical_qubits == 0 {
            return Err("non-trivial logical counts required".into());
        }
        let req_ler = budget.logical / ((logical_qubits * min_cycles) as f64);

        // Select smallest distance d in 1, 3, ..., 49 that reaches `req_ler`.
        let mut chosen_param: Option<CodeParameter> = None;
        let mut d = 1u64;
        while d <= 49 {
            if continuous_alpha {
                if let Ok((best_a, best_ler)) =
                    qec.optimize_continuous_alpha_sq_2023(qubit, d, 1.0, 30.0)
                {
                    if best_ler <= req_ler {
                        chosen_param = Some(CodeParameter::new(d, best_a));
                        break;
                    }
                }
            } else {
                for a_int in 1..=30u64 {
                    let p = CodeParameter::new(d, a_int as f64);
                    if let Ok(ler) = qec.logical_error_rate_2023(qubit, p) {
                        if ler <= req_ler {
                            chosen_param = Some(p);
                            break;
                        }
                    }
                }
                if chosen_param.is_some() {
                    break;
                }
            }
            d += 2;
        }
        let code_param = chosen_param.ok_or_else(|| {
            format!("no repetition-cat parameter in d<=49 reaches required LER {req_ler:.3e}")
        })?;

        let num_magic = counts.num_magic_states();
        if num_magic == 0 {
            return Self::from_fixed_parameters(
                counts,
                qubit,
                code_param,
                TABLE_III_FACTORIES[0],
                1,
            );
        }

        let req_magic_err = budget.magic_states / (num_magic as f64);
        let mut valid_factories: Vec<ToffoliFactory> = TABLE_III_FACTORIES
            .iter()
            .copied()
            .filter(|f| f.error_probability <= req_magic_err)
            .collect();
        if valid_factories.is_empty() {
            return Err(format!(
                "requested magic-state error probability {req_magic_err:.3e} is below lowest Table III factory (3.74e-14)"
            ));
        }
        valid_factories.sort_by_key(|f| f.normalized_volume(qubit));
        let best_factory = valid_factories[0];

        let cycle_ns = RepetitionCatCode::logical_cycle_time_ns(qubit, code_param.distance)?;
        let algo_duration_ns = min_cycles * cycle_ns;
        let fac_dur_ns = best_factory.duration_ns(qubit);
        let max_runs_per_factory = (algo_duration_ns / fac_dur_ns).max(1);
        let copies = num_magic.div_ceil(max_runs_per_factory).max(1);

        Self::from_fixed_parameters(counts, qubit, code_param, best_factory, copies)
    }
}
