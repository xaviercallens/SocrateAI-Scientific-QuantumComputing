//! Continuous physical model for stabilized superconducting cat qubits (QC2-P2 / W1.1).
//!
//! Generalizes `Alice-Bob-SW/anb-estimator` (`src/qubit.rs`, which hard-codes
//! `k1_k2 = 1e-5`, `px_sat = 0`, and `1/kappa_2 = 100 ns`) to continuous hardware
//! parameters `(k1_k2, px_sat, inv_kappa2_ns)`.
//!
//! Sources:
//! - `arXiv:2302.06639` (Gouzien et al. 2023): Eqs. (3), (4), (D8), (E1), p. 2, 26-35.
//! - `arXiv:2610.37839v2` Section C.9.1 Eq. (150): `p_X(t) = 0.5 * (1 - exp(-t / T_Z))`.

/// Physical error and timing parameters of a cat-qubit processor.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct CatQubitParams {
    /// Ratio `kappa_1 / kappa_2` of single-photon loss rate to engineered two-photon dissipation rate.
    pub k1_k2: f64,
    /// Hardware bit-flip saturation floor per gate / cycle (`p_X^sat >= 0`).
    /// Setting `px_sat = 0.0` recovers the asymptotic exponential model `0.5 * exp(-2 |alpha|^2)`.
    pub px_sat: f64,
    /// Characteristic two-photon stabilization timescale `1 / kappa_2` in nanoseconds (`100.0` ns in `2302.06639`).
    pub inv_kappa2_ns: f64,
}

impl Default for CatQubitParams {
    fn default() -> Self {
        Self::anb_2023_default()
    }
}

impl CatQubitParams {
    /// Default parameters of `Alice-Bob-SW/anb-estimator` (`arXiv:2302.06639`, p. 2 & p. 28).
    #[must_use]
    pub const fn anb_2023_default() -> Self {
        Self {
            k1_k2: 1.0e-5,
            px_sat: 0.0,
            inv_kappa2_ns: 100.0,
        }
    }

    /// Construct and validate custom continuous cat-qubit parameters.
    pub fn new(k1_k2: f64, px_sat: f64, inv_kappa2_ns: f64) -> Result<Self, String> {
        let p = Self {
            k1_k2,
            px_sat,
            inv_kappa2_ns,
        };
        p.validate()?;
        Ok(p)
    }

    /// Validate finiteness and physical ranges (`k1_k2 > 0`, `0 <= px_sat < 0.5`, `inv_kappa2_ns > 0`).
    pub fn validate(&self) -> Result<(), String> {
        if !self.k1_k2.is_finite() || self.k1_k2 <= 0.0 {
            return Err(format!("invalid k1_k2: {}", self.k1_k2));
        }
        if !self.px_sat.is_finite() || !(0.0..0.5).contains(&self.px_sat) {
            return Err(format!("invalid px_sat (must be in [0, 0.5)): {}", self.px_sat));
        }
        if !self.inv_kappa2_ns.is_finite() || self.inv_kappa2_ns <= 0.0 {
            return Err(format!("invalid inv_kappa2_ns: {}", self.inv_kappa2_ns));
        }
        Ok(())
    }

    /// Convert a physical bit-flip lifetime `T_Z` (in seconds) and QEC cycle duration (in microseconds)
    /// into a per-qubit per-cycle bit-flip probability `p_X = 0.5 * (1 - exp(-t_cycle / T_Z))`
    /// (`arXiv:2610.37839v2` Section C.9.1).
    pub fn px_from_lifetime_seconds(tz_seconds: f64, cycle_time_us: f64) -> Result<f64, String> {
        if !tz_seconds.is_finite() || tz_seconds <= 0.0 {
            return Err(format!("invalid bit-flip lifetime tz_seconds: {tz_seconds}"));
        }
        if !cycle_time_us.is_finite() || cycle_time_us <= 0.0 {
            return Err(format!("invalid cycle_time_us: {cycle_time_us}"));
        }
        let dt_s = cycle_time_us * 1.0e-6;
        // Use `- (-dt_s / tz_seconds).exp_m1()` to avoid catastrophic cancellation at `T_Z ~ 100 years`.
        Ok(0.5 * (-(-dt_s / tz_seconds).exp_m1()))
    }

    /// Bit-flip probability of an adiabatic / stabilized CX gate (`arXiv:2302.06639` Eq. D8)
    /// augmented with the continuous saturation floor `px_sat`.
    pub fn cx_bitflip_prob(&self, alpha_sq: f64) -> Result<f64, String> {
        self.validate()?;
        if !alpha_sq.is_finite() || alpha_sq <= 0.0 {
            return Err(format!("invalid alpha_sq: {alpha_sq}"));
        }
        Ok((0.5 * (-2.0 * alpha_sq).exp() + self.px_sat).min(0.5))
    }
}
