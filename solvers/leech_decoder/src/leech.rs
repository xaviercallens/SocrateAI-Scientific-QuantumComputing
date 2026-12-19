//! Leech lattice in integer coordinates (norm = |x|^2 / 8, unit cell volume 1 after x/sqrt(8)).
//! Lattice: all x_i have the same parity m; positions with x_i = 2 (mod 4) [m=0] or x_i = 3 (mod 4) [m=1]
//! form a Golay codeword; sum x_i = 4m (mod 8).

use crate::golay::Golay;
use crate::trellis::{viterbi, Branch, Trellis};

pub const SQRT8: f64 = 2.8284271247461903;
/// Fixed-point scale of the integer decoder (quantised input = round(16 * y)).
pub const Q: i32 = 16;
pub const SQ_LEN: usize = 4096;

pub fn rbase(m: usize, c: u8) -> i32 {
    if m == 0 {
        2 * c as i32
    } else if c == 0 {
        1
    } else {
        3
    }
}

pub fn is_member(g: &Golay, x: &[i32; 24]) -> bool {
    let m = x[0].rem_euclid(2);
    if x.iter().any(|v| v.rem_euclid(2) != m) {
        return false;
    }
    let tag = if m == 0 { 2 } else { 3 };
    let mut mask = 0u32;
    for (i, v) in x.iter().enumerate() {
        if v.rem_euclid(4) == tag {
            mask |= 1 << i;
        }
    }
    if !g.contains(mask) {
        return false;
    }
    x.iter().sum::<i32>().rem_euclid(8) == 4 * m
}

/// Enumerate the 196560 minimal vectors (norm 32 in integer coordinates).
pub fn minimal_vectors(g: &Golay) -> Vec<[i32; 24]> {
    let mut out = Vec::with_capacity(196_560);
    // shape (+-4, +-4, 0^22)
    for i in 0..24 {
        for j in (i + 1)..24 {
            for &si in &[4, -4] {
                for &sj in &[4, -4] {
                    let mut v = [0i32; 24];
                    v[i] = si;
                    v[j] = sj;
                    out.push(v);
                }
            }
        }
    }
    // shape (+-2^8, 0^16): octad support, even number of minus signs
    for o in g.octads() {
        let pos: Vec<usize> = (0..24).filter(|i| (o >> i) & 1 == 1).collect();
        for s in 0..256u32 {
            if s.count_ones() % 2 == 0 {
                let mut v = [0i32; 24];
                for (k, &p) in pos.iter().enumerate() {
                    v[p] = if (s >> k) & 1 == 1 { -2 } else { 2 };
                }
                out.push(v);
            }
        }
    }
    // shape (-3, 1^23) with signs flipped on a codeword, 3 at position j
    for &c in &g.cw {
        for j in 0..24 {
            let mut v = [0i32; 24];
            for i in 0..24 {
                let inc = (c >> i) & 1 == 1;
                v[i] = if i == j {
                    if inc { 3 } else { -3 }
                } else if inc {
                    -1
                } else {
                    1
                };
            }
            out.push(v);
        }
    }
    out
}

/// Floating-point exhaustive decoder (reference path): 2*4096 classes, coordinate rounding + cheapest parity fix.
/// Cost = sum w_i (y_i - x_i)^2.
pub fn decode_exhaustive(g: &Golay, y: &[f64; 24], w: &[f64; 24]) -> ([i32; 24], f64) {
    let mut best_cost = f64::INFINITY;
    let mut best = [0i32; 24];
    for m in 0..2usize {
        for &c in &g.cw {
            let mut x = [0i32; 24];
            let mut cost = 0.0;
            let mut sum = 0i32;
            let mut min_delta = f64::INFINITY;
            let mut min_i = 0usize;
            let mut min_xb = 0i32;
            for i in 0..24 {
                let r = rbase(m, ((c >> i) & 1) as u8);
                let k = ((y[i] - r as f64) / 4.0).round();
                let xa = r + 4 * (k as i32);
                let ca = w[i] * (y[i] - xa as f64) * (y[i] - xa as f64);
                let xb = if y[i] >= xa as f64 { xa + 4 } else { xa - 4 };
                let cb = w[i] * (y[i] - xb as f64) * (y[i] - xb as f64);
                x[i] = xa;
                cost += ca;
                sum += xa;
                if cb - ca < min_delta {
                    min_delta = cb - ca;
                    min_i = i;
                    min_xb = xb;
                }
            }
            if sum.rem_euclid(8) != (4 * m) as i32 {
                cost += min_delta;
                x[min_i] = min_xb;
            }
            if cost < best_cost {
                best_cost = cost;
                best = x;
            }
        }
    }
    (best, best_cost)
}

fn branch_f64(m: usize, y: &[f64; 24], w: &[f64; 24], order: &[usize; 24]) -> Branch<f64> {
    let mut br = Branch { cost: [[[0.0; 2]; 2]; 24], x: [[[0; 2]; 2]; 24] };
    for t in 0..24 {
        for c in 0..2u8 {
            for b in 0..2usize {
                let base = rbase(m, c) + 4 * b as i32;
                let i = order[t];
                let k = ((y[i] - base as f64) / 8.0).round() as i32;
                let x = base + 8 * k;
                let d = y[i] - x as f64;
                br.cost[t][c as usize][b] = w[i] * d * d;
                br.x[t][c as usize][b] = x;
            }
        }
    }
    br
}

pub fn decode_trellis(tr: &Trellis, y: &[f64; 24], w: &[f64; 24]) -> ([i32; 24], f64, u64) {
    let mut best: Option<([i32; 24], f64)> = None;
    let mut ops = 0;
    for m in 0..2usize {
        let br = branch_f64(m, y, w, &tr.order);
        let d = viterbi(tr, &br, 0.0, f64::INFINITY, m).expect("trellis decode");
        ops += d.ops;
        if best.as_ref().map_or(true, |(_, c)| d.cost < *c) {
            let mut x = [0i32; 24];
            for t in 0..24 {
                x[tr.order[t]] = br.x[t][d.c[t] as usize][d.b[t] as usize];
            }
            best = Some((x, d.cost));
        }
    }
    let (x, c) = best.unwrap();
    (x, c, ops)
}

// ---------------------------------------------------------------- integer, multiplier-free datapath

pub fn sq_lut() -> Vec<i64> {
    (0..SQ_LEN as i64).map(|d| d * d).collect()
}

pub fn quantise(y: &[f64; 24]) -> [i32; 24] {
    let mut q = [0i32; 24];
    for i in 0..24 {
        q[i] = (y[i] * Q as f64).round() as i32;
    }
    q
}

fn lut_cost(sq: &[i64], d: i32, sh: u8) -> i64 {
    let idx = (d.unsigned_abs() as usize).min(SQ_LEN - 1);
    sq[idx] << sh
}

/// Integer exhaustive decoder (second algorithmic path for parity): same class structure, LUT squares, shift weights.
pub fn decode_exhaustive_int(g: &Golay, yq: &[i32; 24], sh: &[u8; 24], sq: &[i64]) -> ([i32; 24], i64) {
    let mut best_cost = i64::MAX;
    let mut best = [0i32; 24];
    for m in 0..2usize {
        for &c in &g.cw {
            let mut x = [0i32; 24];
            let mut cost = 0i64;
            let mut sum = 0i32;
            let mut min_delta = i64::MAX;
            let mut min_i = 0usize;
            let mut min_xb = 0i32;
            for i in 0..24 {
                let r = rbase(m, ((c >> i) & 1) as u8);
                let k = (yq[i] - Q * r + 2 * Q).div_euclid(4 * Q);
                let xa = r + 4 * k;
                let ca = lut_cost(sq, yq[i] - Q * xa, sh[i]);
                let xb = if yq[i] >= Q * xa { xa + 4 } else { xa - 4 };
                let cb = lut_cost(sq, yq[i] - Q * xb, sh[i]);
                x[i] = xa;
                cost += ca;
                sum += xa;
                if cb - ca < min_delta {
                    min_delta = cb - ca;
                    min_i = i;
                    min_xb = xb;
                }
            }
            if sum.rem_euclid(8) != (4 * m) as i32 {
                cost += min_delta;
                x[min_i] = min_xb;
            }
            if cost < best_cost {
                best_cost = cost;
                best = x;
            }
        }
    }
    (best, best_cost)
}

fn branch_int(m: usize, yq: &[i32; 24], sh: &[u8; 24], sq: &[i64], order: &[usize; 24]) -> Branch<i64> {
    let mut br = Branch { cost: [[[0; 2]; 2]; 24], x: [[[0; 2]; 2]; 24] };
    for t in 0..24 {
        for c in 0..2u8 {
            for b in 0..2usize {
                let base = rbase(m, c) + 4 * b as i32;
                let i = order[t];
                let k = (yq[i] - Q * base + 4 * Q).div_euclid(8 * Q);
                let x = base + 8 * k;
                br.cost[t][c as usize][b] = lut_cost(sq, yq[i] - Q * x, sh[i]);
                br.x[t][c as usize][b] = x;
            }
        }
    }
    br
}

pub fn decode_trellis_int(tr: &Trellis, yq: &[i32; 24], sh: &[u8; 24], sq: &[i64]) -> ([i32; 24], i64, u64) {
    let inf = i64::MAX / 4;
    let mut best: Option<([i32; 24], i64)> = None;
    let mut ops = 0;
    for m in 0..2usize {
        let br = branch_int(m, yq, sh, sq, &tr.order);
        let d = viterbi(tr, &br, 0i64, inf, m).expect("int trellis decode");
        ops += d.ops;
        if best.as_ref().map_or(true, |(_, c)| d.cost < *c) {
            let mut x = [0i32; 24];
            for t in 0..24 {
                x[tr.order[t]] = br.x[t][d.c[t] as usize][d.b[t] as usize];
            }
            best = Some((x, d.cost));
        }
    }
    let (x, c) = best.unwrap();
    (x, c, ops)
}
