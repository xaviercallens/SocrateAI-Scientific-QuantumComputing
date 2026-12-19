//! QC-W20 audit test (prereg/QC-W20-AUDIT-E8-USECASES-KAGGLE.json, H1). Producer-written; not independently verified.
//! Exhaustive per-coordinate-window oracle for decode_e8_temporal8 over y in [-64,64]^8 and tie-class inputs.
//! Lattice point is 2*w (w in `2*E8` half coordinates), distance = sum (y_i - 2 w_i)^2, as in lean_parity_and_latency.rs.
use astrolabe_qec_nostd::{decode_e8_int, decode_e8_temporal8, is_valid_e8_half};

fn d2(y: &[i32; 8], w: &[i32; 8]) -> i64 {
    (0..8).map(|i| { let d = (y[i] as i64) - 2 * (w[i] as i64); d * d }).sum()
}

/// min over all w in 2E8 with |y_i - 2 w_i| <= 6 for every i (window enumeration, per parity coset).
fn oracle_min(y: &[i32; 8]) -> i64 {
    let mut best = i64::MAX;
    for parity in 0..2i32 {
        let mut cands: Vec<Vec<i32>> = Vec::new();
        for i in 0..8 {
            let lo = (y[i] - 6).div_euclid(2) - 1;
            let hi = (y[i] + 6).div_euclid(2) + 1;
            cands.push((lo..=hi).filter(|v| v.rem_euclid(2) == parity && (y[i] - 2 * v).abs() <= 6).collect());
        }
        let mut idx = [0usize; 8];
        loop {
            let mut w = [0i32; 8];
            for i in 0..8 { w[i] = cands[i][idx[i]]; }
            if is_valid_e8_half(&w) {
                let d = d2(y, &w);
                if d < best { best = d; }
            }
            let mut k = 0;
            while k < 8 {
                idx[k] += 1;
                if idx[k] < cands[k].len() { break; }
                idx[k] = 0;
                k += 1;
            }
            if k == 8 { break; }
        }
    }
    best
}

fn rng(state: &mut u64) -> u64 {
    *state ^= *state << 13; *state ^= *state >> 7; *state ^= *state << 17; *state
}

fn check(y: &[i32; 8], violations: &mut u64, sat: &mut u64) {
    let res = decode_e8_temporal8(y);
    let w = res.lattice_point_half;
    assert!(is_valid_e8_half(&w));
    assert_eq!(decode_e8_int(y), w);
    let dec = d2(y, &w);
    if dec != oracle_min(y) { *violations += 1; }
    if res.dist_sq_s4 as i64 != dec { *sat += 1; }
}

#[test]
fn wide_range_and_ties_match_oracle() {
    let (mut viol, mut sat) = (0u64, 0u64);
    let mut s: u64 = 0x2026_1219_0020_0001;
    for _ in 0..1500 {
        let mut y = [0i32; 8];
        for v in y.iter_mut() { *v = (rng(&mut s) % 129) as i32 - 64; }
        check(&y, &mut viol, &mut sat);
    }
    // tie classes: every coordinate in {0, 2} mod 4, plus extreme shifts
    for _ in 0..800 {
        let mut y = [0i32; 8];
        let base = ((rng(&mut s) % 9) as i32 - 4) * 4;
        for v in y.iter_mut() { *v = base + 2 * ((rng(&mut s) & 1) as i32) + 4 * ((rng(&mut s) % 3) as i32 - 1); }
        check(&y, &mut viol, &mut sat);
    }
    for &c in &[-60i32, -33, -2, 0, 2, 33, 60] { check(&[c; 8], &mut viol, &mut sat); }
    eprintln!("W20-H1: optimality violations={} dist_sq_s4!=exact={}", viol, sat);
    assert_eq!(viol, 0);
    assert_eq!(sat, 0);
}

#[test]
fn negative_control_corrupted_output_is_flagged() {
    let y = [5, -3, 7, 1, 0, 2, -6, 9];
    let w = decode_e8_temporal8(&y).lattice_point_half;
    let mut bad = w;
    bad[0] += 4; bad[1] += 4; // stays in 2E8 (sum shifts by 8, parity kept)
    assert!(is_valid_e8_half(&bad));
    assert!(d2(&y, &bad) > oracle_min(&y), "corrupted output must be strictly worse than the oracle minimum");
}
