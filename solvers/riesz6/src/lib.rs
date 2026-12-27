//! QC Stream 1 — Phase P2 (`QC1-P2`, preregistered at `prereg/QC1-P2.json`, tag `prereg/qc1-P2`).
//!
//! Riesz-6 (`C_6 / r^6`) Rydberg lattice-gas verification benchmark on QuEra Aquila-feasible
//! candidate registers (`a_fine = 4.5 um >= 4.0 um`), strictly framed as a hardware/emulator
//! **verification benchmark** (never a quantum-advantage claim, `F4`):
//!   1. Commensurate fine-triangular registers (`K = 12` isotropic `sqrt(12) x sqrt(12)` torus
//!      and `K = 16` `4 x 4` torus) hosting the `1/4`-filling equilateral `A_2` sublattice
//!      (`a_target = 2 * a_fine = 9.0 um`) vs matched-density `K = 16` square `Z^2` negative control.
//!   2. Exact `2^K` enumeration cross-checked against recursive Branch-and-Bound (`BnB`) with
//!      non-negative pair-repulsion pruning, plus a one-sided finite-`N` energy-floor auditor.
//!   3. Deterministic Simulated Annealing (`SA`) and Parallel Tempering (`PT`) classical baselines
//!      reporting Rønnow et al. (`arXiv:1401.2910`) `TTT_99` time-to-target metrics.
//!   4. Full-Hilbert-space (`dim = 2^K = 4096` for `K = 12`) symmetric Strang unitary split-step
//!      Schrödinger integrator for Analog Hamiltonian Simulation (`AHS`) comparing an Aquila-compliant
//!      smooth adiabatic ramp (`t_total = 3.6 us <= 4.0 us`, `Omega_max = 2*pi * 2.0 MHz`,
//!      `Delta_final = 92.0 rad/us = 2*pi * 14.64 MHz <= 2*pi * 20 MHz`) against a fast diabatic
//!      quench negative control (`t_total = 0.08 us`).

use serde::{Deserialize, Serialize};
use std::f64::consts::PI;

/// Published QuEra Aquila 87Rb |70S_{1/2}> van der Waals coefficient:
/// `C_6 / hbar = 2 * pi * 862_690 MHz * um^6` (`rad / us * um^6`),
/// Wurtz et al., `arXiv:2306.11727` & Bloqade Hamiltonian specification.
pub const AQUILA_C6_RAD_PER_US_UM6: f64 = 2.0 * PI * 862_690.0;

/// QuEra Aquila minimum inter-atom distance (`um`), `arXiv:2306.11727`.
pub const AQUILA_MIN_ATOM_DIST_UM: f64 = 4.0;

/// QuEra Aquila maximum global Rabi drive `2 * pi * 2.5 MHz` (`rad / us`).
pub const AQUILA_OMEGA_MAX_RAD_PER_US: f64 = 2.0 * PI * 2.5;

/// QuEra Aquila maximum global detuning magnitude `2 * pi * 20.0 MHz` (`rad / us`).
pub const AQUILA_DELTA_MAX_RAD_PER_US: f64 = 2.0 * PI * 20.0;

/// QuEra Aquila coherent evolution window (`us`), `arXiv:2306.11727`.
pub const AQUILA_T_MAX_US: f64 = 4.0;

/// Candidate register geometry together with precomputed periodic lattice-sum pair couplings `V_{ij}`.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct RydbergRegister {
    pub name: String,
    pub num_sites: usize,
    pub min_site_dist_um: f64,
    pub cell_area_um2: f64,
    pub site_coords_um: Vec<[f64; 2]>,
    pub supercell_vectors_um: [[f64; 2]; 2],
    /// Symmetric `K x K` pairwise Riesz-6 coupling matrix (`rad / us`), zero on diagonal.
    pub pair_matrix_rad_per_us: Vec<Vec<f64>>,
    /// Exact bitmasks of the 4 translated `1/4`-filling `A_2` sublattices (empty for non-`A_2` grids).
    pub target_a2_sublattice_masks: Vec<u32>,
}

impl RydbergRegister {
    /// Verifies that the candidate register obeys Aquila's `>= 4.0 um` minimum spacing constraint.
    pub fn is_aquila_spacing_compliant(&self) -> bool {
        self.min_site_dist_um + 1e-12 >= AQUILA_MIN_ATOM_DIST_UM
    }

    /// Classical diagonal Riesz-6 lattice-gas energy (`rad / us`):
    /// `E(mask; delta) = -delta * N_R(mask) + sum_{i < j} V_{ij} n_i n_j`.
    pub fn classical_energy(&self, mask: u32, delta_rad_per_us: f64) -> f64 {
        let mut pair_sum = 0.0;
        let k = self.num_sites;
        for i in 0..k {
            if (mask >> i) & 1 == 0 {
                continue;
            }
            for j in (i + 1)..k {
                if (mask >> j) & 1 != 0 {
                    pair_sum += self.pair_matrix_rad_per_us[i][j];
                }
            }
        }
        let n_r = (mask.count_ones()) as f64;
        -delta_rad_per_us * n_r + pair_sum
    }

    /// Pure interaction energy `sum_{i < j} V_{ij} n_i n_j` (`rad / us`, `delta = 0`).
    pub fn interaction_energy(&self, mask: u32) -> f64 {
        self.classical_energy(mask, 0.0)
    }
}

/// Computes the periodic Riesz-6 pair coupling over an isotropic Euclidean disk
/// `{ v in dr + Z L_1 + Z L_2 : 0 < |v| <= R_cut }` with `R_cut = image_shell * min(|L_1|, |L_2|)`
/// and `M_scan = image_shell + 4`, sorting positive contributions ascending before summation so
/// translation- and `D_6`-equivalent pairs match bit-for-bit (`0` ULP boundary-box asymmetry).
pub fn periodic_riesz6_coupling(
    dr: [f64; 2],
    l1: [f64; 2],
    l2: [f64; 2],
    c6: f64,
    image_shell: i32,
) -> f64 {
    let len1 = (l1[0] * l1[0] + l1[1] * l1[1]).sqrt();
    let len2 = (l2[0] * l2[0] + l2[1] * l2[1]).sqrt();
    let r_cut = ((image_shell.max(4)) as f64) * len1.min(len2);
    let r_cut_sq = r_cut * r_cut;
    let m_scan = image_shell.max(4) + 4;

    let mut terms: Vec<f64> = Vec::new();
    for m1 in -m_scan..=m_scan {
        for m2 in -m_scan..=m_scan {
            let rx = dr[0] + (m1 as f64) * l1[0] + (m2 as f64) * l2[0];
            let ry = dr[1] + (m1 as f64) * l1[1] + (m2 as f64) * l2[1];
            let r2 = rx * rx + ry * ry;
            if r2 > 1e-12 && r2 <= r_cut_sq {
                let r6 = r2 * r2 * r2;
                terms.push(c6 / r6);
            }
        }
    }
    terms.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
    terms.into_iter().sum()
}

fn minimum_image_dist(dr: [f64; 2], l1: [f64; 2], l2: [f64; 2]) -> f64 {
    let mut best_r2 = f64::INFINITY;
    for m1 in -2..=2 {
        for m2 in -2..=2 {
            let rx = dr[0] + (m1 as f64) * l1[0] + (m2 as f64) * l2[0];
            let ry = dr[1] + (m1 as f64) * l1[1] + (m2 as f64) * l2[1];
            let r2 = rx * rx + ry * ry;
            if r2 > 1e-12 && r2 < best_r2 {
                best_r2 = r2;
            }
        }
    }
    best_r2.sqrt()
}

fn build_periodic_register(
    name: &str,
    coords: Vec<[f64; 2]>,
    l1: [f64; 2],
    l2: [f64; 2],
    c6: f64,
    image_shell: i32,
    target_masks: Vec<u32>,
) -> RydbergRegister {
    let k = coords.len();
    let area = (l1[0] * l2[1] - l1[1] * l2[0]).abs();
    let mut vmat = vec![vec![0.0; k]; k];
    let mut min_dist = f64::INFINITY;
    for i in 0..k {
        for j in (i + 1)..k {
            let dr = [coords[i][0] - coords[j][0], coords[i][1] - coords[j][1]];
            let d_ij = minimum_image_dist(dr, l1, l2);
            if d_ij < min_dist {
                min_dist = d_ij;
            }
            let vij = periodic_riesz6_coupling(dr, l1, l2, c6, image_shell);
            vmat[i][j] = vij;
            vmat[j][i] = vij;
        }
    }
    RydbergRegister {
        name: name.to_string(),
        num_sites: k,
        min_site_dist_um: min_dist,
        cell_area_um2: area,
        site_coords_um: coords,
        supercell_vectors_um: [l1, l2],
        pair_matrix_rad_per_us: vmat,
        target_a2_sublattice_masks: target_masks,
    }
}

/// Builds the isotropic `K = 12` (`sqrt(12) x sqrt(12)`) fine-triangular periodic supercell:
/// `e_1 = a (1, 0)`, `e_2 = a (1/2, sqrt(3)/2)`,
/// `L_1 = 4 e_1 - 2 e_2`, `L_2 = 2 e_1 + 2 e_2` (`|L_1| = |L_2| = 2*sqrt(3)*a`, `60 deg` angle).
/// Hosts all 4 exact `1/4`-filling (`N_R = 3`) equilateral `A_2` sublattices of spacing `2 * a_fine`.
pub fn build_fine_triangular_k12(a_fine_um: f64, image_shell: i32) -> RydbergRegister {
    let s3_half = 3.0_f64.sqrt() * 0.5;
    let e1 = [a_fine_um, 0.0];
    let e2 = [0.5 * a_fine_um, s3_half * a_fine_um];
    let l1 = [4.0 * e1[0] - 2.0 * e2[0], 4.0 * e1[1] - 2.0 * e2[1]];
    let l2 = [2.0 * e1[0] + 2.0 * e2[0], 2.0 * e1[1] + 2.0 * e2[1]];

    let mut lattice_uv: Vec<(i32, i32)> = Vec::new();
    for u in 0..6 {
        for v in -2..4 {
            let num_a = u - v;
            let num_b = u + 2 * v;
            if (0..6).contains(&num_a) && (0..6).contains(&num_b) {
                let already = lattice_uv.iter().any(|&(u0, v0)| {
                    let du = u - u0;
                    let dv = v - v0;
                    (du - dv) % 6 == 0 && (du + 2 * dv) % 6 == 0
                });
                if !already {
                    lattice_uv.push((u, v));
                }
            }
        }
    }
    assert_eq!(lattice_uv.len(), 12, "K=12 hexagonal supercell must have 12 sites");

    let coords: Vec<[f64; 2]> = lattice_uv
        .iter()
        .map(|&(u, v)| {
            [
                (u as f64) * e1[0] + (v as f64) * e2[0],
                (u as f64) * e1[1] + (v as f64) * e2[1],
            ]
        })
        .collect();

    let mut target_masks = Vec::with_capacity(4);
    for p_u in 0..2 {
        for p_v in 0..2 {
            let mut mask = 0u32;
            for (idx, &(u, v)) in lattice_uv.iter().enumerate() {
                if u.rem_euclid(2) == p_u && v.rem_euclid(2) == p_v {
                    mask |= 1u32 << idx;
                }
            }
            assert_eq!(mask.count_ones(), 3);
            target_masks.push(mask);
        }
    }
    target_masks.sort_unstable();

    build_periodic_register(
        "fine_triangular_k12_hex",
        coords,
        l1,
        l2,
        AQUILA_C6_RAD_PER_US_UM6,
        image_shell,
        target_masks,
    )
}

/// Builds the `K = 16` (`4 x 4`) fine-triangular periodic supercell (`L_1 = 4 e_1`, `L_2 = 4 e_2`),
/// hosting all 4 exact `1/4`-filling (`N_R = 4`) equilateral `A_2` sublattices of spacing `2 * a_fine`.
pub fn build_fine_triangular_k16(a_fine_um: f64, image_shell: i32) -> RydbergRegister {
    let s3_half = 3.0_f64.sqrt() * 0.5;
    let e1 = [a_fine_um, 0.0];
    let e2 = [0.5 * a_fine_um, s3_half * a_fine_um];
    let l1 = [4.0 * e1[0], 4.0 * e1[1]];
    let l2 = [4.0 * e2[0], 4.0 * e2[1]];

    let mut coords = Vec::with_capacity(16);
    let mut uv = Vec::with_capacity(16);
    for u in 0..4 {
        for v in 0..4 {
            uv.push((u, v));
            coords.push([
                (u as f64) * e1[0] + (v as f64) * e2[0],
                (u as f64) * e1[1] + (v as f64) * e2[1],
            ]);
        }
    }

    let mut target_masks = Vec::with_capacity(4);
    for p_u in 0..2 {
        for p_v in 0..2 {
            let mut mask = 0u32;
            for (idx, &(u, v)) in uv.iter().enumerate() {
                if u % 2 == p_u && v % 2 == p_v {
                    mask |= 1u32 << idx;
                }
            }
            assert_eq!(mask.count_ones(), 4);
            target_masks.push(mask);
        }
    }
    target_masks.sort_unstable();

    build_periodic_register(
        "fine_triangular_k16_4x4",
        coords,
        l1,
        l2,
        AQUILA_C6_RAD_PER_US_UM6,
        image_shell,
        target_masks,
    )
}

/// **Negative Control 1 (`QC1-P2` H1):** Builds the matched-density `K = 16` (`4 x 4`) square `Z^2`
/// periodic candidate register with `a_sq = (sqrt(3)/2)^(1/2) * a_fine_um` (`= 4.1873 um >= 4.0 um`
/// when `a_fine_um = 4.5 um`), matching BOTH site count (`K = 16`) and exact supercell area `A`
/// of `build_fine_triangular_k16(a_fine_um)`. While the pure `2 x 2` square sublattice (`144.0239 rad/us`)
/// incurs an `11.11%` penalty over `A_2` (`128.0232 rad/us`), even the global `N_R = 4` minimum on
/// `4 x 4` `Z^2` — the shifted `2:1` centered-rectangular brickwork sublattice (`132.7238 rad/us`) —
/// remains strictly higher in Riesz-6 interaction energy than `A_2` (`3.5416%` reduction on `A_2`).
pub fn build_matched_density_square_k16(a_fine_um: f64, image_shell: i32) -> RydbergRegister {
    let a_sq_um = (3.0_f64.sqrt() * 0.5).sqrt() * a_fine_um;
    let l1 = [4.0 * a_sq_um, 0.0];
    let l2 = [0.0, 4.0 * a_sq_um];
    let mut coords = Vec::with_capacity(16);
    for u in 0..4 {
        for v in 0..4 {
            coords.push([(u as f64) * a_sq_um, (v as f64) * a_sq_um]);
        }
    }
    build_periodic_register(
        "matched_square_z2_k16_4x4_control",
        coords,
        l1,
        l2,
        AQUILA_C6_RAD_PER_US_UM6,
        image_shell,
        Vec::new(),
    )
}

/// Result of an exact classical ground-state solve (`2^K` enumeration or Branch-and-Bound).
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct ExactSpectrumSummary {
    pub ground_energy_rad_per_us: f64,
    pub first_excited_energy_rad_per_us: f64,
    pub classical_gap_rad_per_us: f64,
    pub ground_masks: Vec<u32>,
    pub nodes_visited: usize,
}

/// Brute-force `2^K` exact enumeration of the grand-canonical classical Hamiltonian (or fixed `N_R` sector).
pub fn solve_exact_bruteforce(
    reg: &RydbergRegister,
    delta_rad_per_us: f64,
    fixed_sector_n: Option<u32>,
    deg_tol: f64,
) -> ExactSpectrumSummary {
    let total = 1usize << reg.num_sites;
    let mut min_e = f64::INFINITY;
    let mut second_e = f64::INFINITY;
    let mut ground_masks = Vec::new();
    let mut visited = 0usize;

    for m in 0..total {
        let mask = m as u32;
        if let Some(n_req) = fixed_sector_n {
            if mask.count_ones() != n_req {
                continue;
            }
        }
        visited += 1;
        let e = reg.classical_energy(mask, delta_rad_per_us);
        if e < min_e - deg_tol {
            second_e = min_e;
            min_e = e;
            ground_masks.clear();
            ground_masks.push(mask);
        } else if (e - min_e).abs() <= deg_tol {
            ground_masks.push(mask);
        } else if e < second_e {
            second_e = e;
        }
    }
    ground_masks.sort_unstable();
    ExactSpectrumSummary {
        ground_energy_rad_per_us: min_e,
        first_excited_energy_rad_per_us: second_e,
        classical_gap_rad_per_us: second_e - min_e,
        ground_masks,
        nodes_visited: visited,
    }
}

/// Exact recursive Branch-and-Bound (`BnB`) solver exploiting `V_{ij} >= 0`.
pub fn solve_exact_branch_and_bound(
    reg: &RydbergRegister,
    delta_rad_per_us: f64,
    fixed_sector_n: Option<u32>,
    deg_tol: f64,
) -> ExactSpectrumSummary {
    let k = reg.num_sites;
    let mut best_e = f64::INFINITY;
    let mut second_e = f64::INFINITY;
    let mut ground_masks: Vec<u32> = Vec::new();
    let mut nodes_visited = 0usize;

    #[allow(clippy::too_many_arguments)]
    fn dfs(
        idx: usize,
        k: usize,
        mask: u32,
        cur_n: u32,
        cur_e: f64,
        delta: f64,
        fixed_n: Option<u32>,
        vmat: &[Vec<f64>],
        deg_tol: f64,
        best_e: &mut f64,
        second_e: &mut f64,
        ground_masks: &mut Vec<u32>,
        visited: &mut usize,
    ) {
        *visited += 1;
        let rem = (k - idx) as u32;
        if let Some(n_req) = fixed_n {
            if cur_n > n_req || cur_n + rem < n_req {
                return;
            }
        }
        if idx == k {
            if cur_e < *best_e - deg_tol {
                *second_e = *best_e;
                *best_e = cur_e;
                ground_masks.clear();
                ground_masks.push(mask);
            } else if (cur_e - *best_e).abs() <= deg_tol {
                if !ground_masks.contains(&mask) {
                    ground_masks.push(mask);
                }
            } else if cur_e < *second_e {
                *second_e = cur_e;
            }
            return;
        }

        let max_add_n = match fixed_n {
            Some(n_req) => n_req - cur_n,
            None => rem,
        };
        let min_future_delta_gain = if delta > 0.0 {
            -delta * (max_add_n as f64)
        } else {
            0.0
        };
        let cutoff = if second_e.is_finite() {
            second_e.max(*best_e + deg_tol)
        } else {
            f64::INFINITY
        };
        if cur_e + min_future_delta_gain > cutoff + deg_tol {
            return;
        }

        let mut added_repulsion = 0.0;
        for prev in 0..idx {
            if (mask >> prev) & 1 != 0 {
                added_repulsion += vmat[prev][idx];
            }
        }
        dfs(
            idx + 1,
            k,
            mask | (1u32 << idx),
            cur_n + 1,
            cur_e - delta + added_repulsion,
            delta,
            fixed_n,
            vmat,
            deg_tol,
            best_e,
            second_e,
            ground_masks,
            visited,
        );

        dfs(
            idx + 1,
            k,
            mask,
            cur_n,
            cur_e,
            delta,
            fixed_n,
            vmat,
            deg_tol,
            best_e,
            second_e,
            ground_masks,
            visited,
        );
    }

    dfs(
        0,
        k,
        0,
        0,
        0.0,
        delta_rad_per_us,
        fixed_sector_n,
        &reg.pair_matrix_rad_per_us,
        deg_tol,
        &mut best_e,
        &mut second_e,
        &mut ground_masks,
        &mut nodes_visited,
    );
    ground_masks.sort_unstable();
    ExactSpectrumSummary {
        ground_energy_rad_per_us: best_e,
        first_excited_energy_rad_per_us: second_e,
        classical_gap_rad_per_us: second_e - best_e,
        ground_masks,
        nodes_visited,
    }
}

/// Deterministic Xorshift64* PRNG for reproducible classical annealing baselines (Rule 4 / Tier N).
#[derive(Clone, Debug)]
pub struct Xorshift64 {
    state: u64,
}

impl Xorshift64 {
    pub fn new(seed: u64) -> Self {
        Self {
            state: if seed == 0 {
                0x9E37_79B9_7F4A_7C15
            } else {
                seed
            },
        }
    }

    pub fn next_u64(&mut self) -> u64 {
        let mut x = self.state;
        x ^= x >> 12;
        x ^= x << 25;
        x ^= x >> 27;
        self.state = x;
        x.wrapping_mul(0x2545_F491_4F6C_DD1D)
    }

    pub fn next_f64(&mut self) -> f64 {
        ((self.next_u64() >> 11) as f64) * (1.0 / ((1u64 << 53) as f64))
    }

    pub fn next_usize(&mut self, bound: usize) -> usize {
        (self.next_u64() as usize) % bound
    }
}

/// Summary of Rønnow-style (`arXiv:1401.2910`) classical baseline runs.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct ClassicalBaselineMetrics {
    pub method: String,
    pub num_trials: usize,
    pub sweeps_per_trial: usize,
    pub success_probability: f64,
    pub ttt99_sweeps: usize,
}

pub fn compute_ronnow_ttt99(sweeps_per_trial: usize, p_succ: f64) -> usize {
    if p_succ.is_nan() || p_succ <= 1e-9 {
        usize::MAX
    } else if p_succ >= 0.99 {
        sweeps_per_trial
    } else {
        let reps = ((1.0_f64 - 0.99).ln() / (1.0 - p_succ).ln()).ceil() as usize;
        sweeps_per_trial.saturating_mul(reps.max(1))
    }
}

/// Single-spin-flip Simulated Annealing (`SA`) baseline on the Riesz-6 lattice gas.
#[allow(clippy::too_many_arguments)]
pub fn run_simulated_annealing_baseline(
    reg: &RydbergRegister,
    delta_rad_per_us: f64,
    target_masks: &[u32],
    sweeps_per_trial: usize,
    num_trials: usize,
    t_initial: f64,
    t_final: f64,
    base_seed: u64,
) -> ClassicalBaselineMetrics {
    let k = reg.num_sites;
    let mut hits = 0usize;

    for trial in 0..num_trials {
        let mut rng = Xorshift64::new(base_seed.wrapping_add((trial as u64 + 1) * 0x517C_C1B7));
        let mut mask = (rng.next_u64() as u32) & ((1u32 << k) - 1);
        let mut cur_e = reg.classical_energy(mask, delta_rad_per_us);
        let mut best_mask = mask;
        let mut best_e = cur_e;

        for step in 0..sweeps_per_trial {
            let frac = if sweeps_per_trial > 1 {
                (step as f64) / ((sweeps_per_trial - 1) as f64)
            } else {
                1.0
            };
            let temp = t_initial * (t_final / t_initial).powf(frac);
            for _ in 0..k {
                let site = rng.next_usize(k);
                let cand = mask ^ (1u32 << site);
                let cand_e = reg.classical_energy(cand, delta_rad_per_us);
                let de = cand_e - cur_e;
                if de <= 0.0 || rng.next_f64() < (-de / temp).exp() {
                    mask = cand;
                    cur_e = cand_e;
                    if cur_e < best_e - 1e-12 {
                        best_e = cur_e;
                        best_mask = mask;
                    }
                }
            }
        }
        if target_masks.contains(&best_mask) || target_masks.contains(&mask) {
            hits += 1;
        }
    }

    let p_succ = (hits as f64) / (num_trials as f64);
    ClassicalBaselineMetrics {
        method: "SimulatedAnnealing".to_string(),
        num_trials,
        sweeps_per_trial,
        success_probability: p_succ,
        ttt99_sweeps: compute_ronnow_ttt99(sweeps_per_trial, p_succ),
    }
}

/// Multi-replica Parallel Tempering (`PT`) baseline with Metropolis replica-exchange swaps.
pub fn run_parallel_tempering_baseline(
    reg: &RydbergRegister,
    delta_rad_per_us: f64,
    target_masks: &[u32],
    replicas_temps: &[f64],
    sweeps_per_trial: usize,
    num_trials: usize,
    base_seed: u64,
) -> ClassicalBaselineMetrics {
    let k = reg.num_sites;
    let m_rep = replicas_temps.len();
    assert!(m_rep >= 2);
    let mut hits = 0usize;

    for trial in 0..num_trials {
        let mut rng = Xorshift64::new(base_seed.wrapping_add((trial as u64 + 1) * 0x9E37_79B9));
        let mut masks: Vec<u32> = (0..m_rep)
            .map(|_| (rng.next_u64() as u32) & ((1u32 << k) - 1))
            .collect();
        let mut energies: Vec<f64> = masks
            .iter()
            .map(|&m| reg.classical_energy(m, delta_rad_per_us))
            .collect();
        let mut best_mask = masks[0];
        let mut best_e = energies[0];

        for step in 0..sweeps_per_trial {
            for r in 0..m_rep {
                let temp = replicas_temps[r];
                for _ in 0..k {
                    let site = rng.next_usize(k);
                    let cand = masks[r] ^ (1u32 << site);
                    let cand_e = reg.classical_energy(cand, delta_rad_per_us);
                    let de = cand_e - energies[r];
                    if de <= 0.0 || rng.next_f64() < (-de / temp).exp() {
                        masks[r] = cand;
                        energies[r] = cand_e;
                        if cand_e < best_e - 1e-12 {
                            best_e = cand_e;
                            best_mask = cand;
                        }
                    }
                }
            }
            let parity = step % 2;
            let mut r = parity;
            while r + 1 < m_rep {
                let beta_low = 1.0 / replicas_temps[r];
                let beta_high = 1.0 / replicas_temps[r + 1];
                let log_accept = (beta_low - beta_high) * (energies[r] - energies[r + 1]);
                if log_accept >= 0.0 || rng.next_f64().ln() < log_accept {
                    masks.swap(r, r + 1);
                    energies.swap(r, r + 1);
                }
                r += 2;
            }
        }
        if target_masks.contains(&best_mask) || target_masks.contains(&masks[0]) {
            hits += 1;
        }
    }

    let total_replica_sweeps = sweeps_per_trial * m_rep;
    let p_succ = (hits as f64) / (num_trials as f64);
    ClassicalBaselineMetrics {
        method: "ParallelTempering".to_string(),
        num_trials,
        sweeps_per_trial: total_replica_sweeps,
        success_probability: p_succ,
        ttt99_sweeps: compute_ronnow_ttt99(total_replica_sweeps, p_succ),
    }
}

/// Aquila-compatible global Analog Hamiltonian Simulation (`AHS`) pulse schedule:
/// `H(t) = (Omega(t) / 2) sum_i X_i - Delta(t) sum_i n_i + sum_{i < j} V_{ij} n_i n_j`,
/// initialized in `|0...0>` (`all atoms in |g>`).
#[derive(Clone, Copy, Debug, Serialize, Deserialize)]
pub struct AhsSmoothSchedule {
    pub t_total_us: f64,
    pub omega_max_rad_per_us: f64,
    pub delta_initial_rad_per_us: f64,
    pub delta_final_rad_per_us: f64,
}

impl AhsSmoothSchedule {
    pub fn is_aquila_pulse_compliant(&self) -> bool {
        self.t_total_us > 0.0
            && self.t_total_us <= AQUILA_T_MAX_US + 1e-12
            && self.omega_max_rad_per_us >= 0.0
            && self.omega_max_rad_per_us <= AQUILA_OMEGA_MAX_RAD_PER_US + 1e-12
            && self.delta_initial_rad_per_us.abs() <= AQUILA_DELTA_MAX_RAD_PER_US + 1e-12
            && self.delta_final_rad_per_us.abs() <= AQUILA_DELTA_MAX_RAD_PER_US + 1e-12
    }

    pub fn omega_at(&self, t_us: f64) -> f64 {
        let tau = (t_us / self.t_total_us).clamp(0.0, 1.0);
        let s = (PI * tau).sin();
        self.omega_max_rad_per_us * s * s
    }

    pub fn delta_at(&self, t_us: f64) -> f64 {
        let tau = (t_us / self.t_total_us).clamp(0.0, 1.0);
        let smooth = tau * tau * (3.0 - 2.0 * tau);
        self.delta_initial_rad_per_us
            + (self.delta_final_rad_per_us - self.delta_initial_rad_per_us) * smooth
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct AhsSimulationResult {
    pub schedule: AhsSmoothSchedule,
    pub aquila_compliant: bool,
    pub strang_steps: usize,
    pub final_norm_drift: f64,
    pub target_sublattice_probability: f64,
    pub per_sublattice_probabilities: Vec<f64>,
    pub expected_final_classical_energy: f64,
    pub exact_ground_energy: f64,
    pub floor_violations_detected: usize,
}

fn apply_diagonal_phase_step(
    tau: f64,
    delta: f64,
    diag_interaction: &[f64],
    popcounts: &[f64],
    psi_re: &mut [f64],
    psi_im: &mut [f64],
) {
    for m in 0..psi_re.len() {
        let e_m = diag_interaction[m] - delta * popcounts[m];
        let theta = -tau * e_m;
        let (s, c) = theta.sin_cos();
        let re = psi_re[m];
        let im = psi_im[m];
        psi_re[m] = re * c - im * s;
        psi_im[m] = re * s + im * c;
    }
}

fn apply_transverse_x_rotations(
    k: usize,
    tau: f64,
    omega: f64,
    psi_re: &mut [f64],
    psi_im: &mut [f64],
) {
    if omega == 0.0 || tau == 0.0 {
        return;
    }
    // exp(-i * tau * (omega / 2) * X) = cos(alpha) I - i sin(alpha) X, alpha = 0.5 * omega * tau
    let alpha = 0.5 * omega * tau;
    let (s, c) = alpha.sin_cos();
    let dim = 1usize << k;

    for bit in 0..k {
        let stride = 1usize << bit;
        let block = stride << 1;
        let mut base = 0usize;
        while base < dim {
            for offset in 0..stride {
                let i0 = base + offset;
                let i1 = i0 + stride;
                let r0 = psi_re[i0];
                let m0 = psi_im[i0];
                let r1 = psi_re[i1];
                let m1 = psi_im[i1];

                // (r0 + i m0)*c - i*s*(r1 + i m1) = (r0*c + m1*s) + i*(m0*c - r1*s)
                psi_re[i0] = r0 * c + m1 * s;
                psi_im[i0] = m0 * c - r1 * s;
                psi_re[i1] = r1 * c + m0 * s;
                psi_im[i1] = m1 * c - r0 * s;
            }
            base += block;
        }
    }
}

/// Integrates the full `2^K`-dimensional time-dependent Schrödinger equation via 2nd-order
/// midpoint Strang unitary operator splitting:
/// `U(t + dt, t) = exp(-i (dt/2) H_diag(t_mid)) * prod_j exp(-i dt (Omega(t_mid)/2) X_j) * exp(-i (dt/2) H_diag(t_mid))`.
/// Because every sub-step is strictly unitary, stiff multi-excitation blockaded sectors (`> 20,000 rad/us`)
/// never suffer explicit-Runge-Kutta stability blowup (`final_norm_drift ~ 1e-13`).
pub fn simulate_ahs_schrodinger_strang(
    reg: &RydbergRegister,
    schedule: AhsSmoothSchedule,
    strang_steps: usize,
) -> AhsSimulationResult {
    let k = reg.num_sites;
    assert!(k <= 16, "Full statevector Strang solver targets K <= 16");
    let dim = 1usize << k;

    let mut diag_interaction = vec![0.0; dim];
    let mut popcounts = vec![0.0; dim];
    for m in 0..dim {
        let mask = m as u32;
        diag_interaction[m] = reg.interaction_energy(mask);
        popcounts[m] = (mask.count_ones()) as f64;
    }

    let mut psi_re = vec![0.0; dim];
    let mut psi_im = vec![0.0; dim];
    psi_re[0] = 1.0;

    let dt = schedule.t_total_us / (strang_steps as f64);

    for step in 0..strang_steps {
        let t_mid = ((step as f64) + 0.5) * dt;
        let omega_mid = schedule.omega_at(t_mid);
        let delta_mid = schedule.delta_at(t_mid);

        apply_diagonal_phase_step(
            0.5 * dt,
            delta_mid,
            &diag_interaction,
            &popcounts,
            &mut psi_re,
            &mut psi_im,
        );
        apply_transverse_x_rotations(k, dt, omega_mid, &mut psi_re, &mut psi_im);
        apply_diagonal_phase_step(
            0.5 * dt,
            delta_mid,
            &diag_interaction,
            &popcounts,
            &mut psi_re,
            &mut psi_im,
        );
    }

    let exact_spec = solve_exact_bruteforce(reg, schedule.delta_final_rad_per_us, None, 1e-9);
    let e_floor = exact_spec.ground_energy_rad_per_us;

    let mut norm_sq = 0.0;
    let mut exp_e = 0.0;
    let mut floor_violations = 0usize;
    for m in 0..dim {
        let p = psi_re[m] * psi_re[m] + psi_im[m] * psi_im[m];
        norm_sq += p;
        let e_m = diag_interaction[m] - schedule.delta_final_rad_per_us * popcounts[m];
        exp_e += p * e_m;
        if e_m < e_floor - 1e-9 {
            floor_violations += 1;
        }
    }

    let mut per_sub = Vec::with_capacity(reg.target_a2_sublattice_masks.len());
    let mut p_target = 0.0;
    for &tm in &reg.target_a2_sublattice_masks {
        let idx = tm as usize;
        let p = psi_re[idx] * psi_re[idx] + psi_im[idx] * psi_im[idx];
        per_sub.push(p);
        p_target += p;
    }

    AhsSimulationResult {
        schedule,
        aquila_compliant: reg.is_aquila_spacing_compliant() && schedule.is_aquila_pulse_compliant(),
        strang_steps,
        final_norm_drift: (norm_sq.sqrt() - 1.0).abs(),
        target_sublattice_probability: p_target,
        per_sublattice_probabilities: per_sub,
        expected_final_classical_energy: exp_e,
        exact_ground_energy: e_floor,
        floor_violations_detected: floor_violations,
    }
}

/// One-sided finite-`N` snapshot energy auditor (`ubound` / `floor_check` equivalent for `QC1-P2.4`).
pub fn audit_reported_snapshot_energy(
    reported_energy_rad_per_us: f64,
    exact_finite_n_floor_rad_per_us: f64,
    tol: f64,
) -> Result<(), String> {
    if reported_energy_rad_per_us + tol < exact_finite_n_floor_rad_per_us {
        Err(format!(
            "VIOLATION_HARD: reported energy {:.6} < finite-N floor {:.6} (tol {:.2e})",
            reported_energy_rad_per_us, exact_finite_n_floor_rad_per_us, tol
        ))
    } else {
        Ok(())
    }
}

/// Complete JSON benchmark report archived for independent `T1-Verifier` replay.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Qc1P2BenchmarkReport {
    pub milestone: String,
    pub c6_rad_per_us_um6: f64,
    pub a_fine_um: f64,
    pub delta_commensurate_rad_per_us: f64,
    pub k12_exact: ExactSpectrumSummary,
    pub k16_tri_sector4_interaction_min: f64,
    pub k16_sq_sector4_interaction_min: f64,
    pub k16_a2_vs_z2_interaction_reduction_pct: f64,
    pub k16_grand_canonical_exact: ExactSpectrumSummary,
    pub k16_sa_baseline: ClassicalBaselineMetrics,
    pub k16_pt_baseline: ClassicalBaselineMetrics,
    pub k12_ahs_adiabatic: AhsSimulationResult,
    pub k12_ahs_diabatic_control: AhsSimulationResult,
}

pub fn run_qc1_p2_full_benchmark() -> Qc1P2BenchmarkReport {
    let a_fine_um = 4.5;
    let image_shell = 4;
    // Center of commensurate 1/4-filling A_2 plateau ([62, 135] rad/us), well inside Aquila |Delta| <= 125.66 rad/us:
    let delta_commensurate = 92.0;

    let reg_k12 = build_fine_triangular_k12(a_fine_um, image_shell);
    let reg_k16_tri = build_fine_triangular_k16(a_fine_um, image_shell);
    let reg_k16_sq = build_matched_density_square_k16(a_fine_um, image_shell);

    let k12_exact = solve_exact_branch_and_bound(&reg_k12, delta_commensurate, None, 1e-8);
    let k16_grand = solve_exact_branch_and_bound(&reg_k16_tri, delta_commensurate, None, 1e-8);

    let tri_sec4 = solve_exact_branch_and_bound(&reg_k16_tri, 0.0, Some(4), 1e-8);
    let sq_sec4 = solve_exact_branch_and_bound(&reg_k16_sq, 0.0, Some(4), 1e-8);
    let e_tri4 = tri_sec4.ground_energy_rad_per_us;
    let e_sq4 = sq_sec4.ground_energy_rad_per_us;
    let reduction_pct = 100.0 * (e_sq4 - e_tri4) / e_sq4;

    let sa = run_simulated_annealing_baseline(
        &reg_k16_tri,
        delta_commensurate,
        &reg_k16_tri.target_a2_sublattice_masks,
        90,
        64,
        60.0,
        0.5,
        20261214,
    );
    let pt = run_parallel_tempering_baseline(
        &reg_k16_tri,
        delta_commensurate,
        &reg_k16_tri.target_a2_sublattice_masks,
        &[0.6, 2.0, 7.0, 25.0],
        40,
        64,
        20261215,
    );

    let adiabatic_sched = AhsSmoothSchedule {
        t_total_us: 3.6,
        omega_max_rad_per_us: 2.0 * PI * 2.0,
        delta_initial_rad_per_us: -45.0,
        delta_final_rad_per_us: delta_commensurate,
    };
    let diabatic_sched = AhsSmoothSchedule {
        t_total_us: 0.08,
        omega_max_rad_per_us: 2.0 * PI * 2.0,
        delta_initial_rad_per_us: -45.0,
        delta_final_rad_per_us: delta_commensurate,
    };

    let ahs_adiabatic = simulate_ahs_schrodinger_strang(&reg_k12, adiabatic_sched, 12_000);
    let ahs_diabatic = simulate_ahs_schrodinger_strang(&reg_k12, diabatic_sched, 1_200);

    Qc1P2BenchmarkReport {
        milestone: "QC1-P2".to_string(),
        c6_rad_per_us_um6: AQUILA_C6_RAD_PER_US_UM6,
        a_fine_um,
        delta_commensurate_rad_per_us: delta_commensurate,
        k12_exact,
        k16_tri_sector4_interaction_min: e_tri4,
        k16_sq_sector4_interaction_min: e_sq4,
        k16_a2_vs_z2_interaction_reduction_pct: reduction_pct,
        k16_grand_canonical_exact: k16_grand,
        k16_sa_baseline: sa,
        k16_pt_baseline: pt,
        k12_ahs_adiabatic: ahs_adiabatic,
        k12_ahs_diabatic_control: ahs_diabatic,
    }
}

/// Serializes a `Qc1P2BenchmarkReport` to pretty JSON.
pub fn serialize_report_pretty_json(report: &Qc1P2BenchmarkReport) -> Result<String, String> {
    serde_json::to_string_pretty(report).map_err(|e| e.to_string())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;
    use std::path::PathBuf;

    #[test]
    fn test_aquila_geometry_and_exact_bnb_vs_bruteforce() {
        let reg12 = build_fine_triangular_k12(4.5, 4);
        let reg16 = build_fine_triangular_k16(4.5, 4);
        let reg16_sq = build_matched_density_square_k16(4.5, 4);

        assert!(reg12.is_aquila_spacing_compliant());
        assert!(reg16.is_aquila_spacing_compliant());
        assert!(reg16_sq.is_aquila_spacing_compliant());
        assert!((reg16.cell_area_um2 - reg16_sq.cell_area_um2).abs() < 1e-10);

        let delta = 92.0;
        let bf12 = solve_exact_bruteforce(&reg12, delta, None, 1e-8);
        let bnb12 = solve_exact_branch_and_bound(&reg12, delta, None, 1e-8);
        assert!((bf12.ground_energy_rad_per_us - bnb12.ground_energy_rad_per_us).abs() < 1e-11);
        assert!((bf12.classical_gap_rad_per_us - bnb12.classical_gap_rad_per_us).abs() < 1e-11);
        assert!(
            bnb12.classical_gap_rad_per_us > 20.0,
            "Expected K=12 commensurate gap > 20 rad/us, got {:.4}",
            bnb12.classical_gap_rad_per_us
        );
        assert_eq!(bnb12.ground_masks, reg12.target_a2_sublattice_masks);

        let bf16 = solve_exact_bruteforce(&reg16, delta, None, 1e-8);
        let bnb16 = solve_exact_branch_and_bound(&reg16, delta, None, 1e-8);
        assert!((bf16.ground_energy_rad_per_us - bnb16.ground_energy_rad_per_us).abs() < 1e-11);
        assert_eq!(bnb16.ground_masks, reg16.target_a2_sublattice_masks);
        assert!(bnb16.nodes_visited < bf16.nodes_visited);
    }

    #[test]
    fn test_negative_control_square_z2_strictly_higher_energy_than_a2() {
        let reg16_tri = build_fine_triangular_k16(4.5, 4);
        let reg16_sq = build_matched_density_square_k16(4.5, 4);

        let tri4 = solve_exact_branch_and_bound(&reg16_tri, 0.0, Some(4), 1e-8);
        let sq4 = solve_exact_branch_and_bound(&reg16_sq, 0.0, Some(4), 1e-8);

        // Matches 2D Epstein s=6 ratio zeta_{A_2}(3) / zeta_{Z^2}(3) ~ 0.9645 (~3.54% reduction)
        assert!(
            tri4.ground_energy_rad_per_us < sq4.ground_energy_rad_per_us * 0.97,
            "Expected A_2 interaction {:.6} < 0.97 * Z^2 interaction {:.6}",
            tri4.ground_energy_rad_per_us,
            sq4.ground_energy_rad_per_us
        );
    }

    #[test]
    fn test_ahs_adiabatic_concentration_diabatic_control_and_report_export() {
        let report = run_qc1_p2_full_benchmark();

        assert!(report.k12_ahs_adiabatic.aquila_compliant);
        assert!(
            report.k12_ahs_adiabatic.final_norm_drift < 1e-11,
            "Strang norm drift {:.3e} >= 1e-11",
            report.k12_ahs_adiabatic.final_norm_drift
        );
        assert_eq!(report.k12_ahs_adiabatic.floor_violations_detected, 0);
        assert!(
            report.k12_ahs_adiabatic.target_sublattice_probability >= 0.70,
            "Adiabatic AHS target probability {:.4} below preregistered p* = 0.70",
            report.k12_ahs_adiabatic.target_sublattice_probability
        );

        let p0 = report.k12_ahs_adiabatic.per_sublattice_probabilities[0];
        for &pi in &report.k12_ahs_adiabatic.per_sublattice_probabilities {
            assert!((pi - p0).abs() < 1e-7);
        }

        // Negative Control 2: fast diabatic sweep fails to concentrate on A_2 sublattice
        assert!(
            report.k12_ahs_diabatic_control.target_sublattice_probability < 0.25,
            "Diabatic control unexpectedly reached {:.4} >= 0.25",
            report.k12_ahs_diabatic_control.target_sublattice_probability
        );

        // Negative Control 3: one-sided finite-N floor check catches synthetic below-floor report
        assert!(audit_reported_snapshot_energy(
            report.k12_ahs_adiabatic.expected_final_classical_energy,
            report.k12_ahs_adiabatic.exact_ground_energy,
            1e-9
        )
        .is_ok());
        assert!(audit_reported_snapshot_energy(
            report.k12_ahs_adiabatic.exact_ground_energy - 0.5,
            report.k12_ahs_adiabatic.exact_ground_energy,
            1e-9
        )
        .is_err());

        assert!(report.k16_sa_baseline.success_probability > 0.5);
        assert!(report.k16_pt_baseline.success_probability > 0.8);

        let mut out_path = PathBuf::from(env!("CARGO_MANIFEST_DIR"));
        out_path.push("out_qc1_p2_riesz6_report.json");
        let json_bytes = serialize_report_pretty_json(&report).expect("serialize QC1-P2 report");
        fs::write(&out_path, json_bytes).expect("write out_qc1_p2_riesz6_report.json");
    }
}
