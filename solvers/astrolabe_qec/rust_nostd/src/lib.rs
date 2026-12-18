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

// ============================================================================
// Wave 16 (`Q4-21` / `Q2-27`): Concatenated `[60, 10, (3, 5)]` CA-Elevator
// `0-DSP` Fast-Path Hardware Mirror (`astrolabe_ca_elevator_fastpath.v` &
// `lean/CatCircuits/CaElevatorFastPathAndDirtySelectSwap.lean`)
// Zero floating-point operations and zero `*` multiplications in code.
// ============================================================================

/// Canonical 10-bit column syndrome masks of `code1 [20, 10, 5]`.
pub const CA20_COL_MASK: [u16; 20] = [
    0x003, 0x006, 0x00c, 0x018, 0x011, 0x222, 0x064, 0x0c8, 0x190, 0x301,
    0x041, 0x082, 0x104, 0x208, 0x030, 0x020, 0x040, 0x080, 0x100, 0x200,
];

/// Canonical 20-bit fractal logical-Z row masks `G_CA20` (uniform weight 5).
pub const CA20_LOGICAL_Z_MASK: [u32; 10] = [
    0x30c01, 0x61802, 0xc3004, 0x8e008, 0x1c410,
    0xa8820, 0x59040, 0xb2080, 0x6c100, 0xd0600,
];

/// Precomputed `4 x 17` guarded stride-2 physical wafer linear bit indices `r * 17 + (6 * t + c)`
/// for each outer Elevator tile `t in 0..3` and local CA qubit `q in 0..20` (guard columns 5 and 11).
pub const WAFER_4X17_INDEX: [[u8; 20]; 3] = [
    [0, 1, 2, 3, 4, 17, 18, 19, 20, 21, 34, 35, 36, 37, 38, 51, 52, 53, 54, 55],
    [6, 7, 8, 9, 10, 23, 24, 25, 26, 27, 40, 41, 42, 43, 44, 57, 58, 59, 60, 61],
    [12, 13, 14, 15, 16, 29, 30, 31, 32, 33, 46, 47, 48, 49, 50, 63, 64, 65, 66, 67],
];

/// Incident `r1 = 5 + ((d + 1) mod 5)` check table for `Beryllium` dead resonator `10 + d` (`d in 0..5`).
const BERYLLIUM_R1_CHECK: [u8; 5] = [6, 7, 8, 9, 5];

/// Cycle-exact output packet of `astrolabe_ca_elevator_fastpath.v` (registered at `t + 2`).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct CaElevatorFastPathResult {
    /// Post-correction 20-bit phase-flip words for outer Elevator tiles `0, 1, 2`.
    pub corr_z_tiles: [u32; 3],
    /// Extracted 10-bit inner CA syndromes `(syn0, syn1, syn2)` (with `Beryllium` merger on Tile 0 if active).
    pub tile_syndromes: [u16; 3],
    /// Extracted 10-bit per-tile logical-X parity observables `(L0, L1, L2)`.
    pub tile_x_flips10: [u16; 3],
    /// 1-cycle `0-DSP` outer `Rep_3` Elevator 10-lane majority bit-flip correction.
    pub outer_maj_x10: u16,
    /// Outer `Rep_3` Elevator 10-lane parity syndromes `(L0 ^ L1, L1 ^ L2)`.
    pub outer_syn01_10: u16,
    pub outer_syn12_10: u16,
    /// `true` iff at least one inner tile encountered an uncorrectable multi-fault syndrome requiring `NVQLink`.
    pub escalate_nvqlink: bool,
}

/// Extract 20-bit tile word from 68-bit physical `4 x 17` guarded stride-2 wafer word (`0` multiplications).
#[inline(always)]
pub const fn extract_tile20_from_wafer68(wafer68: u128, tile: usize) -> u32 {
    let map = &WAFER_4X17_INDEX[tile];
    let mut out: u32 = 0;
    let mut q: usize = 0;
    while q < 20 {
        let bit = ((wafer68 >> map[q]) & 1) as u32;
        out |= bit << q;
        q += 1;
    }
    out
}

/// Compute 10-bit `H_CA20` syndrome of a 20-bit tile phase-flip word (`0` multiplications).
#[inline(always)]
pub const fn ca20_syndrome10(word20: u32) -> u16 {
    let mut syn: u16 = 0;
    let mut q: usize = 0;
    while q < 20 {
        if ((word20 >> q) & 1) == 1 {
            syn ^= CA20_COL_MASK[q];
        }
        q += 1;
    }
    syn
}

/// Apply `Beryllium` super-stabilizer XOR merger `chk[d] ^= chk[r1]; chk[r1] = 0` for `d in 0..5`.
#[inline(always)]
pub const fn beryllium_merge_syndrome10(raw_syn10: u16, dead_col: u8) -> u16 {
    let d = if dead_col < 5 { dead_col as usize } else { 0 };
    let r0 = d as u8;
    let r1 = BERYLLIUM_R1_CHECK[d];
    let b0 = (raw_syn10 >> r0) & 1;
    let b1 = (raw_syn10 >> r1) & 1;
    let merged = b0 ^ b1;
    let clear_mask = !((1u16 << r0) | (1u16 << r1));
    (raw_syn10 & clear_mask) | (merged << r0)
}

/// Compute 10-bit logical-X flip mask `(word20 · G_CA20^T) mod 2` via odd-popcount parity (`0` multiplications).
#[inline(always)]
pub const fn ca20_logical_x_flip10(word20: u32) -> u16 {
    let mut out: u16 = 0;
    let mut lane: usize = 0;
    while lane < 10 {
        let mut overlap = word20 & CA20_LOGICAL_Z_MASK[lane];
        overlap ^= overlap >> 16;
        overlap ^= overlap >> 8;
        overlap ^= overlap >> 4;
        overlap ^= overlap >> 2;
        overlap ^= overlap >> 1;
        out |= ((overlap & 1) as u16) << lane;
        lane += 1;
    }
    out
}

/// Compile-time `1024`-entry `O(1)` syndrome table (`bits [19:0]` = correction mask,
/// `bit 20` = weight-1 hit, `bit 21` = weight-2 hit; `0` multiplications).
const fn build_ca20_fast_lut1024() -> [u32; 1024] {
    let mut table = [0u32; 1024];
    let mut q1: usize = 0;
    while q1 < 20 {
        let s1 = CA20_COL_MASK[q1] as usize;
        table[s1] = (1u32 << q1) | (1u32 << 20);
        q1 += 1;
    }
    let mut p1: usize = 0;
    while p1 < 20 {
        let mut p2: usize = p1 + 1;
        while p2 < 20 {
            let s2 = (CA20_COL_MASK[p1] ^ CA20_COL_MASK[p2]) as usize;
            table[s2] = (1u32 << p1) | (1u32 << p2) | (1u32 << 21);
            p2 += 1;
        }
        p1 += 1;
    }
    table
}

const CA20_FAST_LUT1024: [u32; 1024] = build_ca20_fast_lut1024();

/// Single-tile `CA20` hardware fast-path (`0-DSP` parallel syndrome lookup):
/// - If `beryllium_enable`: decodes all `19` distinct non-zero 9-bit `Beryllium` live single-fault syndromes.
/// - Else: `O(1)` table lookup decoding `syn == 0`, all `20` weight-1 syndromes, and (when `allow_wt2_commit`)
///   all `190` weight-2 syndromes (`211` total unique syndromes), setting `escalate = true` otherwise.
#[inline(always)]
pub const fn decode_ca20_tile_fastpath(
    syn10: u16,
    allow_wt2_commit: bool,
    beryllium_enable: bool,
    beryllium_dead_col: u8,
) -> (u32, bool) {
    if syn10 == 0 {
        return (0, false);
    }
    if beryllium_enable {
        let d = if beryllium_dead_col < 5 { beryllium_dead_col } else { 0 };
        let q_dead = 10usize + (d as usize);
        let mut q: usize = 0;
        while q < 20 {
            if q != q_dead {
                let col_syn = beryllium_merge_syndrome10(CA20_COL_MASK[q], d);
                if syn10 == col_syn {
                    return (1u32 << q, false);
                }
            }
            q += 1;
        }
        return (0, true);
    }

    let entry = CA20_FAST_LUT1024[(syn10 & 0x3ff) as usize];
    if (entry & (1u32 << 20)) != 0 {
        return (entry & 0xfffff, false);
    }
    if allow_wt2_commit && ((entry & (1u32 << 21)) != 0) {
        return (entry & 0xfffff, false);
    }

    (0, true)
}

/// Full `#![no_std]` bit-exact reference of `astrolabe_ca_elevator_fastpath.v` (`[60, 10, (3, 5)]`).
#[inline(always)]
pub const fn decode_ca_elevator_fastpath_nostd(
    wafer68_z_in: u128,
    wafer68_x_in: u128,
    allow_wt2_commit: bool,
    beryllium_enable: bool,
    beryllium_dead_col: u8,
) -> CaElevatorFastPathResult {
    let d_col = if beryllium_dead_col < 5 { beryllium_dead_col } else { 0 };
    let mut z0 = extract_tile20_from_wafer68(wafer68_z_in, 0);
    if beryllium_enable {
        let q_dead = 10u8 + d_col;
        z0 &= !(1u32 << q_dead);
    }
    let z1 = extract_tile20_from_wafer68(wafer68_z_in, 1);
    let z2 = extract_tile20_from_wafer68(wafer68_z_in, 2);

    let x0 = extract_tile20_from_wafer68(wafer68_x_in, 0);
    let x1 = extract_tile20_from_wafer68(wafer68_x_in, 1);
    let x2 = extract_tile20_from_wafer68(wafer68_x_in, 2);

    let syn0_raw = ca20_syndrome10(z0);
    let syn0 = if beryllium_enable {
        beryllium_merge_syndrome10(syn0_raw, d_col)
    } else {
        syn0_raw
    };
    let syn1 = ca20_syndrome10(z1);
    let syn2 = ca20_syndrome10(z2);

    let xf0 = ca20_logical_x_flip10(x0);
    let xf1 = ca20_logical_x_flip10(x1);
    let xf2 = ca20_logical_x_flip10(x2);

    let (c0, esc0) = decode_ca20_tile_fastpath(syn0, allow_wt2_commit, beryllium_enable, d_col);
    let (c1, esc1) = decode_ca20_tile_fastpath(syn1, allow_wt2_commit, false, 0);
    let (c2, esc2) = decode_ca20_tile_fastpath(syn2, allow_wt2_commit, false, 0);

    let outer_maj_x10 = (xf0 & xf1) | (xf0 & xf2) | (xf1 & xf2);
    let outer_syn01_10 = xf0 ^ xf1;
    let outer_syn12_10 = xf1 ^ xf2;

    CaElevatorFastPathResult {
        corr_z_tiles: [z0 ^ c0, z1 ^ c1, z2 ^ c2],
        tile_syndromes: [syn0, syn1, syn2],
        tile_x_flips10: [xf0, xf1, xf2],
        outer_maj_x10,
        outer_syn01_10,
        outer_syn12_10,
        escalate_nvqlink: esc0 || esc1 || esc2,
    }
}

