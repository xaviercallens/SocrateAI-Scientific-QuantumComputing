//! Weighted nearest-point decoders for E8 (= D8 U D8+1/2) and Z^n, unit cell volume 1.

/// Returns (decoded point, weighted cost) for one E8 block (8 coordinates).
pub fn decode_e8(y: &[f64], w: &[f64]) -> ([f64; 8], f64) {
    assert!(y.len() == 8 && w.len() == 8);
    let mut best_cost = f64::INFINITY;
    let mut best = [0.0f64; 8];
    for &s in &[0.0f64, 0.5] {
        let mut x = [0.0f64; 8];
        let mut n = [0i64; 8];
        let mut cost = 0.0;
        let mut sum = 0i64;
        let mut min_delta = f64::INFINITY;
        let mut min_i = 0usize;
        let mut min_nb = 0i64;
        for i in 0..8 {
            let z = y[i] - s;
            let na = z.round() as i64;
            let ca = w[i] * (z - na as f64) * (z - na as f64);
            let nb = if z >= na as f64 { na + 1 } else { na - 1 };
            let cb = w[i] * (z - nb as f64) * (z - nb as f64);
            n[i] = na;
            cost += ca;
            sum += na;
            if cb - ca < min_delta {
                min_delta = cb - ca;
                min_i = i;
                min_nb = nb;
            }
        }
        if sum.rem_euclid(2) != 0 {
            cost += min_delta;
            n[min_i] = min_nb;
        }
        for i in 0..8 {
            x[i] = n[i] as f64 + s;
        }
        if cost < best_cost {
            best_cost = cost;
            best = x;
        }
    }
    (best, best_cost)
}

pub fn e8_block_is_zero(y: &[f64], w: &[f64]) -> bool {
    let (x, _) = decode_e8(y, w);
    x.iter().all(|v| *v == 0.0)
}

pub fn z_is_zero(y: &[f64]) -> bool {
    y.iter().all(|v| v.round() == 0.0)
}
