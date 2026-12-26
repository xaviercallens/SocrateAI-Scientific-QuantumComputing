//! Quantum error-correcting code families on biased-noise cat qubits (QC2-P2 / W1.2):
//! 1. `RepetitionCatCode` (`arXiv:2302.06639` Eqs. 3, 4, D8, E1 & `arXiv:2610.37839v2` Eq. 122)
//! 2. `LdpcCatCode` (`arXiv:2401.09541` & `arXiv:2610.37839v2` Table 20, Eq. 147 & `arXiv:2610.37840v2` Eq. 42)
//! 3. `ElevatorConcatCode` (`arXiv:2601.10786v2` & `arXiv:2610.37839v2` Eqs. 153-154 memory model [Tier L]
//!    + explicit `gamma_gate >= 1.0` logical-gate spacetime multiplier [Tier C]).

use crate::qubit::CatQubitParams;

/// Code parameter `(distance, alpha_sq)` for the `anb-estimator` (`arXiv:2302.06639`) model.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct CodeParameter {
    pub distance: u64,
    pub alpha_sq: f64,
}

impl CodeParameter {
    #[must_use]
    pub const fn new(distance: u64, alpha_sq: f64) -> Self {
        Self { distance, alpha_sq }
    }
}

/// 1D phase-flip Repetition-cat code (`[d, 1, d]_Z` using `2d - 1` data + ancilla cat qubits).
#[derive(Clone, Copy, Debug)]
pub struct RepetitionCatCode {
    /// Phase-flip threshold `(kappa_1 / kappa_2)_th = 0.013` in `arXiv:2302.06639` Eq. (4).
    pub p_threshold_2023: f64,
}

impl Default for RepetitionCatCode {
    fn default() -> Self {
        Self {
            p_threshold_2023: 0.013,
        }
    }
}

impl RepetitionCatCode {
    #[must_use]
    pub fn new() -> Self {
        Self::default()
    }

    /// Physical cat qubits (data + syndrome ancillae) per logical qubit: `2d - 1` (`arXiv:2302.06639`, p. 27).
    pub fn physical_qubits_per_logical(distance: u64) -> Result<u64, String> {
        if distance == 0 || distance.is_multiple_of(2) {
            // Note: distance=1 is allowed in upstream anb-estimator tests (`[1, 3, 5, 9, 49]`).
            if distance == 0 {
                return Err("distance must be >= 1".into());
            }
        }
        Ok(2 * distance - 1)
    }

    /// Logical cycle duration in nanoseconds (`5 / kappa_2` per round * `d` rounds; `500 * d` at `100 ns`).
    pub fn logical_cycle_time_ns(qubit: &CatQubitParams, distance: u64) -> Result<u64, String> {
        qubit.validate()?;
        if distance == 0 {
            return Err("distance must be >= 1".into());
        }
        let round_ns = (5.0 * qubit.inv_kappa2_ns).round() as u64;
        Ok(round_ns * distance)
    }

    /// Logical error rate per logical cycle (`d` rounds) under the `arXiv:2302.06639` model
    /// (Eqs. 3, 4, D8, E1), generalized to continuous `CatQubitParams` (`px_sat >= 0`).
    ///
    /// Reduces bit-for-bit to `anb_estimator::RepetitionCode::logical_error_rate` when
    /// `qubit == CatQubitParams::anb_2023_default()`.
    pub fn logical_error_rate_2023(
        &self,
        qubit: &CatQubitParams,
        param: CodeParameter,
    ) -> Result<f64, String> {
        qubit.validate()?;
        if param.distance == 0 {
            return Err("distance must be >= 1".into());
        }
        if !param.alpha_sq.is_finite() || param.alpha_sq <= 0.0 {
            return Err(format!("invalid alpha_sq: {}", param.alpha_sq));
        }
        let ratio = (param.alpha_sq.powf(0.86) * qubit.k1_k2) / self.p_threshold_2023;
        if ratio >= 1.0 {
            return Err(format!(
                "phase-flip noise above threshold in 2023 repetition model: ratio={ratio:.6} >= 1"
            ));
        }
        let exponent = param.distance.div_ceil(2) as i32;
        let lzp = 5.6e-2 * ratio.powi(exponent);
        let ncx = (2 * (param.distance - 1)) as f64;
        let pcx = 0.5 * (-2.0 * param.alpha_sq).exp() + qubit.px_sat;
        let lxp = ncx * pcx;
        Ok((param.distance as f64) * (lzp + lxp))
    }

    /// Continuous optimum over `alpha_sq in [alpha_min, alpha_max]` minimizing `logical_error_rate_2023`
    /// for a fixed odd distance `d` (golden-section refinement after coarse scan).
    pub fn optimize_continuous_alpha_sq_2023(
        &self,
        qubit: &CatQubitParams,
        distance: u64,
        alpha_min: f64,
        alpha_max: f64,
    ) -> Result<(f64, f64), String> {
        qubit.validate()?;
        if distance == 0 || alpha_min <= 0.0 || alpha_max <= alpha_min {
            return Err("invalid continuous alpha_sq bounds".into());
        }
        // Coarse scan (120 points) to bracket unimodal minimum within sub-threshold region
        let n_grid = 120usize;
        let mut best_a = alpha_min;
        let mut best_val = f64::INFINITY;
        for i in 0..=n_grid {
            let a = alpha_min + (alpha_max - alpha_min) * (i as f64) / (n_grid as f64);
            if let Ok(v) = self.logical_error_rate_2023(qubit, CodeParameter::new(distance, a)) {
                if v < best_val {
                    best_val = v;
                    best_a = a;
                }
            }
        }
        if !best_val.is_finite() {
            return Err("no sub-threshold alpha_sq in [alpha_min, alpha_max]".into());
        }
        let step = (alpha_max - alpha_min) / (n_grid as f64);
        let mut lo = (best_a - step).max(alpha_min);
        let mut hi = (best_a + step).min(alpha_max);
        let phi = 0.5 * (5.0_f64.sqrt() - 1.0);
        for _ in 0..50 {
            let m1 = hi - phi * (hi - lo);
            let m2 = lo + phi * (hi - lo);
            let f1 = self
                .logical_error_rate_2023(qubit, CodeParameter::new(distance, m1))
                .unwrap_or(f64::INFINITY);
            let f2 = self
                .logical_error_rate_2023(qubit, CodeParameter::new(distance, m2))
                .unwrap_or(f64::INFINITY);
            if f1 < f2 {
                hi = m2;
                if f1 < best_val {
                    best_val = f1;
                    best_a = m1;
                }
            } else {
                lo = m1;
                if f2 < best_val {
                    best_val = f2;
                    best_a = m2;
                }
            }
        }
        Ok((best_a, best_val))
    }

    /// Generic circuit-level phase-flip & bit-flip logical error rate per logical cycle (`d` rounds)
    /// from `arXiv:2610.37839v2` Eq. (122):
    /// `p_Z_L(p_Z, d) = 0.12 * d * (23 * p_Z)^(0.99 * floor((d+1)/2))`,
    /// plus unprotected bit-flip contribution `d * p_X_per_round_per_logical`.
    pub fn circuit_level_ler_2026(p_z: f64, p_x_per_round: f64, distance: u64) -> Result<(f64, f64), String> {
        if distance < 3 || distance.is_multiple_of(2) {
            return Err(format!("repetition distance must be odd >= 3, got {distance}"));
        }
        if !p_z.is_finite() || p_z <= 0.0 || 23.0 * p_z >= 1.0 {
            return Err(format!(
                "p_Z={p_z} invalid or above repetition circuit threshold (1/23 = {:.5})",
                1.0 / 23.0
            ));
        }
        if !p_x_per_round.is_finite() || p_x_per_round < 0.0 {
            return Err(format!("invalid p_x_per_round: {p_x_per_round}"));
        }
        let half_d = distance.div_ceil(2) as f64;
        let pz_logical = 0.12 * (distance as f64) * (23.0 * p_z).powf(0.99 * half_d);
        // A distance-d repetition patch exposes d data qubits over d rounds per logical cycle:
        let px_logical = (distance as f64) * (distance as f64) * p_x_per_round;
        Ok((pz_logical, px_logical))
    }
}

/// Open-boundary cellular 2D LDPC-cat code families (`arXiv:2401.09541`, `arXiv:2610.37839v2` Table 20 & Eq. 147,
/// and `arXiv:2610.37840v2` Eq. 42 & Table 12).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum LdpcCatFamily {
    /// `[6L + 17, 2L, 12]` (`H = 6, Delta_LDPC = 17, p_l = 3, p_r = 4, B = 25.8`).
    D12,
    /// `[7L + 26, 2L, 16]` (`H = 7, Delta_LDPC = 26, p_l = 4, p_r = 5, B = 29.8`) — RSA-2048 & FeMoco-54 optimum at `p_Z = 5e-4`.
    D16,
    /// `[8L + 29, 2L, 22]` (`H = 8, Delta_LDPC = 29, p_l = 4, p_r = 4, B = 42.5`) — RSA-2048 & FeMoco-54 optimum at `p_Z = 1e-3`.
    D22,
}

#[derive(Clone, Copy, Debug)]
pub struct LdpcCatSpec {
    pub family: LdpcCatFamily,
    pub d_ldpc: u64,
    pub h_rows: u64,
    pub delta_ldpc: u64,
    pub p_left: u64,
    pub p_right: u64,
    pub prefactor_a: f64,
    pub inv_threshold_b: f64,
    pub exp_scale_c: f64,
}

impl LdpcCatFamily {
    #[must_use]
    pub const fn spec(self) -> LdpcCatSpec {
        match self {
            Self::D12 => LdpcCatSpec {
                family: self,
                d_ldpc: 12,
                h_rows: 6,
                delta_ldpc: 17,
                p_left: 3,
                p_right: 4,
                prefactor_a: 0.1,
                inv_threshold_b: 25.8,
                exp_scale_c: 1.0,
            },
            Self::D16 => LdpcCatSpec {
                family: self,
                d_ldpc: 16,
                h_rows: 7,
                delta_ldpc: 26,
                p_left: 4,
                p_right: 5,
                prefactor_a: 0.1,
                inv_threshold_b: 29.8,
                exp_scale_c: 1.0,
            },
            Self::D22 => LdpcCatSpec {
                family: self,
                d_ldpc: 22,
                h_rows: 8,
                delta_ldpc: 29,
                p_left: 4,
                p_right: 4,
                prefactor_a: 0.1,
                inv_threshold_b: 42.5,
                exp_scale_c: 1.0,
            },
        }
    }

    /// Data qubits `n_data = H * L + Delta_LDPC` encoding `k_L = 2 * L` logical qubits (`arXiv:2610.37839v2` Table 20).
    #[must_use]
    pub const fn data_qubits(self, cols_l: u64) -> u64 {
        let s = self.spec();
        s.h_rows * cols_l + s.delta_ldpc
    }

    /// Total LDPC-layer physical qubits (data + syndrome ancillae): `2 * (H - 1) * L + 2 * Delta_LDPC`
    /// (`arXiv:2610.37839v2` Table 20: `10L+34`, `12L+52`, `14L+58`).
    #[must_use]
    pub const fn total_layer_qubits(self, cols_l: u64) -> u64 {
        let s = self.spec();
        2 * (s.h_rows - 1) * cols_l + 2 * s.delta_ldpc
    }

    /// Ruiz et al. (`arXiv:2401.09541`, Nature Comms 2025) `[165 + 8*ell, 34 + 2*ell, 22]` parameterization.
    #[must_use]
    pub const fn ruiz_2025_d22_params(ell: u64) -> (u64, u64, u64) {
        (165 + 8 * ell, 34 + 2 * ell, 22)
    }

    /// Per-logical-qubit per-logical-cycle (`d_LDPC` rounds) phase-flip and unprotected bit-flip probabilities
    /// (`arXiv:2610.37839v2` Eq. 147 & `arXiv:2610.37840v2` Eq. 42).
    pub fn logical_error_per_logical_cycle(
        self,
        p_z: f64,
        p_x_per_round: f64,
    ) -> Result<(f64, f64), String> {
        let s = self.spec();
        if !p_z.is_finite() || p_z <= 0.0 || s.inv_threshold_b * p_z >= 1.0 {
            return Err(format!(
                "p_Z={p_z} invalid or above LDPC-cat d={} threshold (1/{:.1} = {:.5})",
                s.d_ldpc,
                s.inv_threshold_b,
                1.0 / s.inv_threshold_b
            ));
        }
        if !p_x_per_round.is_finite() || p_x_per_round < 0.0 {
            return Err(format!("invalid p_x_per_round: {p_x_per_round}"));
        }
        let exp = s.d_ldpc.div_ceil(2) as f64 * s.exp_scale_c;
        let pz_l = s.prefactor_a * (s.d_ldpc as f64) * (s.inv_threshold_b * p_z).powf(exp);
        // Each logical qubit occupies ~H/2 data qubits over d_LDPC rounds per logical cycle:
        let data_per_logical = (s.h_rows as f64) / 2.0;
        let px_l = (s.d_ldpc as f64) * data_per_logical * p_x_per_round;
        Ok((pz_l, px_l))
    }
}

/// `[15, 9, d_X = 3]` Elevator concatenated cat code (`arXiv:2601.10786v2`,
/// `arXiv:2610.37839v2` Eqs. 153-154, and `arXiv:2610.37840v2` Section V.4).
///
/// Epistemic split (Rule 7 / `LL-02`):
/// - Memory error scaling (`Eqs. 153-154`) and spatial overhead `16/9 * (2 d_Z - 1)`: **Tier L**.
/// - Logical gate spacetime multiplier `gamma_gate >= 1.0`: **Tier C** (explicit sensitivity parameter,
///   because no compiled fault-tolerant non-Clifford gate set on Elevator codes is published yet).
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct ElevatorConcatCode {
    /// Inner repetition-cat phase-flip distance `d_Z` (odd `>= 3`, e.g. `17` or `21`).
    pub d_z: u64,
    /// Outer bit-flip distance (`d_X = 3` for the `[15, 9, 3]` Elevator code).
    pub d_x: u64,
    /// Tier-C spacetime overhead multiplier for logical gate execution (`gamma_gate >= 1.0`; `1.0` = paper memory baseline).
    pub gamma_gate_tier_c: f64,
}

impl ElevatorConcatCode {
    pub fn new_15_9_3(d_z: u64, gamma_gate_tier_c: f64) -> Result<Self, String> {
        if d_z < 3 || d_z.is_multiple_of(2) {
            return Err(format!("Elevator inner distance d_Z must be odd >= 3, got {d_z}"));
        }
        if !gamma_gate_tier_c.is_finite() || gamma_gate_tier_c < 1.0 {
            return Err(format!(
                "Tier-C gamma_gate_tier_c must be finite >= 1.0, got {gamma_gate_tier_c}"
            ));
        }
        Ok(Self {
            d_z,
            d_x: 3,
            gamma_gate_tier_c,
        })
    }

    /// Physical qubit overhead per effective logical qubit: `n_over = (16 / 9) * (2 * d_Z - 1)`
    /// (`arXiv:2610.37839v2` Section C.9.4 & `arXiv:2610.37840v2` Section V.4).
    /// (15 inner `[d_Z, 1, d_Z]` blocks + 1 syndrome block = 16 blocks encoding 9 logical qubits.)
    #[must_use]
    pub fn qubit_overhead_per_eff_logical(&self) -> f64 {
        (16.0 / 9.0) * ((2 * self.d_z - 1) as f64)
    }

    /// Total physical qubits for `n_logical_eff` effective logical qubits (`ceil(n_eff * n_over)`).
    #[must_use]
    pub fn total_physical_qubits(&self, n_logical_eff: u64) -> u64 {
        ((n_logical_eff as f64) * self.qubit_overhead_per_eff_logical()).ceil() as u64
    }

    /// Per-logical-qubit per-logical-cycle (`d_Z` rounds) memory error rates `(p_Z_L, p_X_L)`
    /// (`arXiv:2610.37839v2` Eqs. 153 & 154, Tier L):
    /// `p_Z_L(p_Z, d_Z) = 0.12 * d_Z * (34.4 * p_Z)^(0.94 * (d_Z + 1) / 2)`
    /// `p_X_L(p_X, d_Z) = d_Z^4.10 * (17.78 * p_X)^2.06`
    pub fn memory_logical_error_per_cycle(&self, p_z: f64, p_x: f64) -> Result<(f64, f64), String> {
        if !p_z.is_finite() || p_z <= 0.0 || 34.4 * p_z >= 1.0 {
            return Err(format!(
                "p_Z={p_z} invalid or above Elevator Z-threshold (1/34.4 = {:.5})",
                1.0 / 34.4
            ));
        }
        if !p_x.is_finite() || p_x < 0.0 || 17.78 * p_x >= 1.0 {
            return Err(format!(
                "p_X={p_x} invalid or above Elevator X-threshold (1/17.78 = {:.5})",
                1.0 / 17.78
            ));
        }
        let dz_f = self.d_z as f64;
        let pz_l = 0.12 * dz_f * (34.4 * p_z).powf(0.94 * ((self.d_z + 1) as f64) / 2.0);
        let px_l = if p_x == 0.0 {
            0.0
        } else {
            dz_f.powf(4.10) * (17.78 * p_x).powf(2.06)
        };
        Ok((pz_l, px_l))
    }
}
