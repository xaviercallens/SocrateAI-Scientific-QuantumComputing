//! Monte Carlo of block error probability under (an)isotropic Gaussian noise, all-zero word transmitted.

use crate::e8::{e8_block_is_zero, z_is_zero};
use crate::golay::Golay;
use crate::leech::{decode_trellis, SQRT8};
use crate::rng::Rng;
use crate::trellis::{Trellis, TRELLIS_ORDER};

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Lat {
    Leech,
    E8x3,
    Z24,
}

pub struct Ctx {
    pub tr: Trellis,
    pub g: Golay,
}

impl Ctx {
    pub fn new() -> Self {
        let g = Golay::standard();
        let tr = Trellis::build(&g.rows, &TRELLIS_ORDER);
        Ctx { tr, g }
    }
}

impl Default for Ctx {
    fn default() -> Self {
        Self::new()
    }
}

/// Per-coordinate sigmas: set S gets sigma*eta^(1/4), complement sigma*eta^(-1/4) (geometric mean = sigma).
pub fn sigmas(sigma: f64, eta: f64, set: &str) -> [f64; 24] {
    let hi = sigma * eta.powf(0.25);
    let lo = sigma * eta.powf(-0.25);
    let mut s = [lo; 24];
    for i in 0..24 {
        let in_s = match set {
            "even" => i % 2 == 0,
            "first" => i < 12,
            _ => panic!("unknown set {set:?}: expected \"even\" or \"first\""),
        };
        if in_s {
            s[i] = hi;
        }
    }
    s
}

/// Number of block errors among n samples (single thread).
pub fn errors_chunk(ctx: &Ctx, lat: Lat, sig: &[f64; 24], matched: bool, n: usize, seed: u64) -> usize {
    let mut rng = Rng::new(seed);
    let mut w = [1.0f64; 24];
    if matched {
        for i in 0..24 {
            w[i] = 1.0 / (sig[i] * sig[i]);
        }
    }
    let mut errs = 0usize;
    for _ in 0..n {
        let mut z = [0.0f64; 24];
        for i in 0..24 {
            z[i] = rng.gauss() * sig[i];
        }
        let bad = match lat {
            Lat::Leech => {
                let mut y = [0.0f64; 24];
                for i in 0..24 {
                    y[i] = z[i] * SQRT8;
                }
                let (x, _, _) = decode_trellis(&ctx.tr, &y, &w);
                x.iter().any(|v| *v != 0)
            }
            Lat::E8x3 => (0..3).any(|b| !e8_block_is_zero(&z[8 * b..8 * b + 8], &w[8 * b..8 * b + 8])),
            Lat::Z24 => !z_is_zero(&z),
        };
        if bad {
            errs += 1;
        }
    }
    errs
}

pub fn errors(ctx: &Ctx, lat: Lat, sig: &[f64; 24], matched: bool, n: usize, seed: u64, threads: usize) -> usize {
    let per = n / threads;
    std::thread::scope(|s| {
        let hs: Vec<_> = (0..threads)
            .map(|t| s.spawn(move || errors_chunk(ctx, lat, sig, matched, per, seed.wrapping_add(7919 * t as u64 + 1))))
            .collect();
        hs.into_iter().map(|h| h.join().unwrap()).sum()
    })
}

pub struct Point {
    pub sigma: f64,
    pub errs: usize,
    pub n: usize,
}

/// sigma at which P = target: coarse bisection (low stats) then log-log least-squares on 5 fine points.
pub fn sigma_at(
    ctx: &Ctx,
    lat: Lat,
    eta: f64,
    set: &str,
    matched: bool,
    target: f64,
    n_coarse: usize,
    n_fine: usize,
    seed: u64,
    threads: usize,
) -> (f64, f64, Vec<Point>) {
    let p_of = |sg: f64, n: usize, sd: u64| -> (usize, usize) {
        let e = errors(ctx, lat, &sigmas(sg, eta, set), matched, n, sd, threads);
        (e, (n / threads) * threads)
    };
    let (mut lo, mut hi) = (0.03f64, 0.5f64);
    for it in 0..14 {
        let mid = (lo * hi).sqrt();
        let (e, n) = p_of(mid, n_coarse, seed.wrapping_add(1000 + it));
        if (e as f64 / n as f64) > target {
            hi = mid;
        } else {
            lo = mid;
        }
    }
    let s0 = (lo * hi).sqrt();
    let mut pts = Vec::new();
    for k in 0..5 {
        let sg = s0 * (1.0 + 0.03 * (k as f64 - 2.0));
        let (e, n) = p_of(sg, n_fine, seed.wrapping_add(5000 + k));
        pts.push(Point { sigma: sg, errs: e, n });
    }
    // weighted least squares: ln P = a + b ln sigma, var(ln P) ~ 1/errs
    let (mut sw, mut sx, mut sy, mut sxx, mut sxy) = (0.0, 0.0, 0.0, 0.0, 0.0);
    for p in &pts {
        let e = p.errs.max(1) as f64;
        let x = p.sigma.ln();
        let y = (e / p.n as f64).ln();
        let w = e;
        sw += w;
        sx += w * x;
        sy += w * y;
        sxx += w * x * x;
        sxy += w * x * y;
    }
    let b = (sw * sxy - sx * sy) / (sw * sxx - sx * sx);
    let a = (sy - b * sx) / sw;
    let ln_sig = (target.ln() - a) / b;
    let tot: usize = pts.iter().map(|p| p.errs).sum();
    let rel_unc = 1.0 / ((tot.max(1) as f64).sqrt() * b.abs()); // d ln sigma
    (ln_sig.exp(), rel_unc, pts)
}

pub fn db(sig_a: f64, sig_b: f64) -> f64 {
    20.0 * (sig_a / sig_b).log10()
}
