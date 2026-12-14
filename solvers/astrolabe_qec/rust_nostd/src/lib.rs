#![no_std]
#![forbid(unsafe_code)]

//! Astrolabe-QEC E8 — Niveau 1 (`#![no_std]`, zero floating-point, zero integer multiplication)
//!
//! Bit-exact Rust hardware-model mirror of `SocrateAI.AstrolabeQEC.Temporal8` (`lean/CatCircuits/AstrolabeQEC_Temporal8_E8.lean`).
//!
//! Conventions:
//! - Input `y: [i32; 8]` consists of 8 consecutive fixed-point IQ time slices at integer scale `S = 4` (`y ≈ 4 * x_real`).
//! - Output `w: [i32; 8]` is the nearest point of the `E8` lattice represented in exact half-integer units (`w = 2 * x_real in 2 * E8`,
//!   so its scale-4 signal coordinate is `2 * w = w + w`).
//! - Zero floating-point operations and zero `*` multiplications in the entire decoding & diagnostic datapath:
//!   only additions, subtractions, sign comparisons, bit shifts (`>> 2`, `<< 1`), bitwise parity (`& 1`), and
//!   the 5-entry bounded-residual square lookup table `SQ_LUT5 = [0, 1, 4, 9, 16]`.

/// 5-entry bounded-residual square LUT `{0, 1, 4, 9, 16}`.
/// Proven in Lean 4 (`distSqLutHw_eq_even`, `distSqLutHw_eq_odd`) to match exact Euclidean squared distance
/// on every Conway-Sloane `D8` and `D8 + 1/2*1` candidate coordinate (`|r| <= 4`).
const SQ_LUT5: [i32; 5] = [0, 1, 4, 9, 16];

/// Decoded 8-slice temporal readout packet (ready for direct RTL / Verilog register mapping).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Temporal8DecodeResult {
    /// Nearest `2 * E8` lattice point in half-integer coordinates (`w = 2 * x_real`).
    pub lattice_point_half: [i32; 8],
    /// Exact squared Euclidean distance at scale `S = 4` (`sum_{i=0..7} (y_i - 2 * w_i)^2`), evaluated via `SQ_LUT5`.
    pub dist_sq_s4: i32,
    /// `true` if the winning point belongs to the shifted half-integer coset `2 * D8 + 1`, `false` for `2 * D8`.
    pub is_odd_coset: bool,
    /// Slice-wise majority sign vote in `[-8, +8]` (robust against isolated saturating single-slice glitches).
    pub slice_majority_vote: i32,
    /// Half-window contrast `(w4 + w5 + w6 + w7) - (w0 + w1 + w2 + w3)`.
    pub temporal_half_diff: i32,
    /// Discrete total variation `sum_{t=0..6} |w_{t+1} - w_t|` (domain-wall counter).
    pub temporal_variation: i32,
    /// `true` iff `|temporal_half_diff| >= 6 && temporal_variation == 2` (separable persistent mid-measurement jump).
    pub mid_measurement_jump_detected: bool,
}

#[inline(always)]
pub const fn abs_i32(z: i32) -> i32 {
    if z >= 0 { z } else { -z }
}

/// Exact mirror of Lean 4 `roundDiv4`:
/// `if y >= 0 then (y + 2) / 4 else -((-y + 2) / 4)` implemented purely via `+ 2` and `>> 2` on non-negative integers.
#[inline(always)]
pub const fn round_div4(y: i32) -> i32 {
    if y >= 0 {
        (y + 2) >> 2
    } else {
        -((-y + 2) >> 2)
    }
}

/// Exact mirror of Lean 4 `roundErr4`: `y - 4 * roundDiv4(y)` using shift `<< 2` (`0` multiplications).
#[inline(always)]
pub const fn round_err4(y: i32) -> i32 {
    let q = round_div4(y);
    y - (q << 2)
}

/// Exact mirror of Lean 4 `flipStep`: `+1` if `err >= 0`, `-1` if `err < 0`.
#[inline(always)]
pub const fn flip_step(err: i32) -> i32 {
    if err >= 0 { 1 } else { -1 }
}

/// Exact mirror of Lean 4 `argmaxAbsErr` (strict `>` tie-breaking in index order `0..7`).
#[inline(always)]
pub fn argmax_abs_err(e: &[i32; 8]) -> usize {
    let mut best_idx: usize = 0;
    let mut best_abs: i32 = abs_i32(e[0]);
    let mut i: usize = 1;
    while i < 8 {
        let a = abs_i32(e[i]);
        if a > best_abs {
            best_idx = i;
            best_abs = a;
        }
        i += 1;
    }
    best_idx
}

/// Exact mirror of Lean 4 `decodeD8Int`: multiplier-free projection onto the even-sum lattice `D8`.
#[inline(always)]
pub fn decode_d8_int(y: &[i32; 8]) -> [i32; 8] {
    let mut q = [
        round_div4(y[0]),
        round_div4(y[1]),
        round_div4(y[2]),
        round_div4(y[3]),
        round_div4(y[4]),
        round_div4(y[5]),
        round_div4(y[6]),
        round_div4(y[7]),
    ];
    let sum = q[0] + q[1] + q[2] + q[3] + q[4] + q[5] + q[6] + q[7];
    if (sum & 1) == 0 {
        q
    } else {
        let e = [
            round_err4(y[0]),
            round_err4(y[1]),
            round_err4(y[2]),
            round_err4(y[3]),
            round_err4(y[4]),
            round_err4(y[5]),
            round_err4(y[6]),
            round_err4(y[7]),
        ];
        let idx = argmax_abs_err(&e);
        q[idx] += flip_step(e[idx]);
        q
    }
}

/// 5-entry LUT square `{0, 1, 4, 9, 16}` (`0` multiplications).
#[inline(always)]
pub const fn sq_lut5_hw(r: i32) -> i32 {
    let a = abs_i32(r);
    if a <= 4 {
        SQ_LUT5[a as usize]
    } else {
        16
    }
}

/// Multiplier-free squared distance `sum_{i=0..7} sqLut5Hw(y_i - 2 * w_i)`.
#[inline(always)]
pub fn dist_sq_lut_hw(y: &[i32; 8], w: &[i32; 8]) -> i32 {
    sq_lut5_hw(y[0] - (w[0] << 1))
        + sq_lut5_hw(y[1] - (w[1] << 1))
        + sq_lut5_hw(y[2] - (w[2] << 1))
        + sq_lut5_hw(y[3] - (w[3] << 1))
        + sq_lut5_hw(y[4] - (w[4] << 1))
        + sq_lut5_hw(y[5] - (w[5] << 1))
        + sq_lut5_hw(y[6] - (w[6] << 1))
        + sq_lut5_hw(y[7] - (w[7] << 1))
}

/// Exact mirror of Lean 4 `decodeE8Int`: returns the nearest `2 * E8` lattice point in half-integer units (`w = 2 * x_real`),
/// using zero floats and zero multiplications.
#[inline(always)]
pub fn decode_e8_int(y: &[i32; 8]) -> [i32; 8] {
    decode_e8_temporal8(y).lattice_point_half
}

/// Full hardware pipeline output (Conway-Sloane `E8` nearest lattice point + temporal-8 diagnostics).
#[inline(always)]
pub fn decode_e8_temporal8(y: &[i32; 8]) -> Temporal8DecodeResult {
    let d8_even = decode_d8_int(y);
    let w_even = [
        d8_even[0] << 1,
        d8_even[1] << 1,
        d8_even[2] << 1,
        d8_even[3] << 1,
        d8_even[4] << 1,
        d8_even[5] << 1,
        d8_even[6] << 1,
        d8_even[7] << 1,
    ];

    let y_shifted = [
        y[0] - 2,
        y[1] - 2,
        y[2] - 2,
        y[3] - 2,
        y[4] - 2,
        y[5] - 2,
        y[6] - 2,
        y[7] - 2,
    ];
    let d8_odd = decode_d8_int(&y_shifted);
    let w_odd = [
        (d8_odd[0] << 1) + 1,
        (d8_odd[1] << 1) + 1,
        (d8_odd[2] << 1) + 1,
        (d8_odd[3] << 1) + 1,
        (d8_odd[4] << 1) + 1,
        (d8_odd[5] << 1) + 1,
        (d8_odd[6] << 1) + 1,
        (d8_odd[7] << 1) + 1,
    ];

    let dist_even = dist_sq_lut_hw(y, &w_even);
    let dist_odd = dist_sq_lut_hw(y, &w_odd);

    let (w, dist_sq_s4, is_odd_coset) = if dist_even <= dist_odd {
        (w_even, dist_even, false)
    } else {
        (w_odd, dist_odd, true)
    };

    let mut vote: i32 = 0;
    let mut k: usize = 0;
    while k < 8 {
        if w[k] > 0 {
            vote += 1;
        } else if w[k] < 0 {
            vote -= 1;
        }
        k += 1;
    }

    let first_half = w[0] + w[1] + w[2] + w[3];
    let second_half = w[4] + w[5] + w[6] + w[7];
    let temporal_half_diff = second_half - first_half;

    let temporal_variation = abs_i32(w[1] - w[0])
        + abs_i32(w[2] - w[1])
        + abs_i32(w[3] - w[2])
        + abs_i32(w[4] - w[3])
        + abs_i32(w[5] - w[4])
        + abs_i32(w[6] - w[5])
        + abs_i32(w[7] - w[6]);

    let mid_measurement_jump_detected =
        abs_i32(temporal_half_diff) >= 6 && temporal_variation == 2;

    Temporal8DecodeResult {
        lattice_point_half: w,
        dist_sq_s4,
        is_odd_coset,
        slice_majority_vote: vote,
        temporal_half_diff,
        temporal_variation,
        mid_measurement_jump_detected,
    }
}

/// Dyadic bit-shift pre-weighting (`w_i = 2^{s_i}`, `s_i in 0..=3`, zero multipliers) for biased cat-qubit LLR channels.
#[inline(always)]
pub fn preweight_cat_llr_shifts(y: &[i32; 8], shifts: &[u8; 8]) -> [i32; 8] {
    [
        y[0] << (shifts[0] & 3),
        y[1] << (shifts[1] & 3),
        y[2] << (shifts[2] & 3),
        y[3] << (shifts[3] & 3),
        y[4] << (shifts[4] & 3),
        y[5] << (shifts[5] & 3),
        y[6] << (shifts[6] & 3),
        y[7] << (shifts[7] & 3),
    ]
}

/// Checks membership in `2 * E8` (`InE8Half` in Lean 4).
pub fn is_valid_e8_half(w: &[i32; 8]) -> bool {
    let p0 = w[0].rem_euclid(2);
    let mut i = 1;
    while i < 8 {
        if w[i].rem_euclid(2) != p0 {
            return false;
        }
        i += 1;
    }
    let sum = w[0] + w[1] + w[2] + w[3] + w[4] + w[5] + w[6] + w[7];
    sum.rem_euclid(4) == 0
}
