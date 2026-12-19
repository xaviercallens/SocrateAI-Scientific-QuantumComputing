use leech_decoder::golay::Golay;
use leech_decoder::leech::*;
use leech_decoder::mc::*;
use leech_decoder::rng::Rng;
use leech_decoder::trellis::{Trellis, TRELLIS_ORDER};
use std::io::Write;
use std::time::Instant;

fn arg(args: &[String], key: &str, default: &str) -> String {
    args.iter()
        .position(|a| a == key)
        .and_then(|i| args.get(i + 1).cloned())
        .unwrap_or_else(|| default.to_string())
}

fn cmd_ops() {
    let g = Golay::standard();
    let tr = Trellis::build(&g.rows, &TRELLIS_ORDER);
    let sq = sq_lut();
    let mut rng = Rng::new(7);
    let sh = [0u8; 24];
    let mut ops = 0u64;
    let n = 2000;
    let t0 = Instant::now();
    for _ in 0..n {
        let mut y = [0.0f64; 24];
        for i in 0..24 {
            y[i] = 2.0 * rng.gauss();
        }
        let yq = quantise(&y);
        ops += decode_trellis_int(&tr, &yq, &sh, &sq).2;
    }
    let dt = t0.elapsed().as_secs_f64() / n as f64 * 1e6;
    println!(
        "{{\"max_states\":{},\"sum_states\":{},\"total_edges\":{},\"ops_per_block_both_cosets\":{},\"ops_per_coset\":{},\"exhaustive_class_evals\":8192,\"exhaustive_ops_per_block\":{},\"sw_us_per_decode_int_trellis\":{:.2}}}",
        tr.max_states(),
        tr.states.iter().map(|s| s.len()).sum::<usize>(),
        tr.total_edges(),
        ops / n as u64,
        ops / n as u64 / 2,
        8192u64 * 24 * 3,
        dt
    );
}

fn cmd_parity(n: usize, seed: u64) {
    let g = Golay::standard();
    let tr = Trellis::build(&g.rows, &TRELLIS_ORDER);
    let sq = sq_lut();
    let mut rng = Rng::new(seed);
    let sh = [0u8; 24];
    let w = [1.0f64; 24];
    let (mut cost_mm, mut ties, mut f_vs_i, mut fvt_f) = (0usize, 0usize, 0usize, 0usize);
    for _ in 0..n {
        let mut y = [0.0f64; 24];
        for i in 0..24 {
            y[i] = 3.0 * rng.gauss();
        }
        let yq = quantise(&y);
        let (xe, ce) = decode_exhaustive_int(&g, &yq, &sh, &sq);
        let (xt, ct, _) = decode_trellis_int(&tr, &yq, &sh, &sq);
        if ce != ct {
            cost_mm += 1;
        } else if xe != xt {
            ties += 1;
        }
        let (xf, cf) = decode_exhaustive(&g, &y, &w);
        let (xft, cft, _) = decode_trellis(&tr, &y, &w);
        if (cf - cft).abs() > 1e-9 * (1.0 + cf) || xf != xft {
            fvt_f += 1;
        }
        if xf != xt {
            f_vs_i += 1;
        }
    }
    println!(
        "{{\"n\":{},\"seed\":{},\"int_exhaustive_vs_int_trellis_cost_mismatch\":{},\"int_exact_cost_ties_different_vector\":{},\"float_exhaustive_vs_float_trellis_mismatch\":{},\"float_vs_int_decoded_vector_differs\":{}}}",
        n, seed, cost_mm, ties, fvt_f, f_vs_i
    );
}

fn cmd_dump(n: usize, seed: u64, path: &str) {
    let g = Golay::standard();
    let mut rng = Rng::new(seed);
    let w = [1.0f64; 24];
    let mut f = std::io::BufWriter::new(std::fs::File::create(path).unwrap());
    for _ in 0..n {
        let mut y = [0.0f64; 24];
        for i in 0..24 {
            y[i] = 3.0 * rng.gauss();
        }
        let (x, _) = decode_exhaustive(&g, &y, &w);
        let ys: Vec<String> = y.iter().map(|v| format!("{:.17e}", v)).collect();
        let xs: Vec<String> = x.iter().map(|v| v.to_string()).collect();
        writeln!(f, "{} | {}", ys.join(" "), xs.join(" ")).unwrap();
    }
}

fn cmd_gain(args: &[String]) {
    let n_fine: usize = arg(args, "--nfine", "200000").parse().unwrap();
    let n_coarse: usize = arg(args, "--ncoarse", "10000").parse().unwrap();
    let threads: usize = arg(args, "--threads", "2").parse().unwrap();
    let etas: Vec<f64> = arg(args, "--etas", "1,4,16,64").split(',').map(|s| s.parse().unwrap()).collect();
    let seed: u64 = arg(args, "--seed", "20261219").parse().unwrap();
    let ctx = Ctx::new();
    println!("[");
    let mut first = true;
    let mut emit = |lat: &str, eta: f64, set: &str, matched: bool, s: f64, unc: f64, pts: &Vec<Point>| {
        if !first {
            println!(",");
        }
        first = false;
        let pj: Vec<String> = pts
            .iter()
            .map(|p| format!("{{\"sigma\":{:.6},\"errors\":{},\"n\":{}}}", p.sigma, p.errs, p.n))
            .collect();
        print!(
            "{{\"lattice\":\"{}\",\"eta\":{},\"set\":\"{}\",\"decoder\":\"{}\",\"sigma_1e-3\":{:.6},\"rel_unc_ln_sigma\":{:.5},\"points\":[{}]}}",
            lat,
            eta,
            set,
            if matched { "matched" } else { "mismatched" },
            s,
            unc,
            pj.join(",")
        );
        std::io::stdout().flush().unwrap();
    };
    for &eta in &etas {
        let sets: Vec<&str> = if eta == 1.0 { vec!["even"] } else { vec!["even", "first"] };
        for set in sets {
            for (name, lat) in [("leech", Lat::Leech), ("e8x3", Lat::E8x3), ("z24", Lat::Z24)] {
                let (s, u, p) = sigma_at(&ctx, lat, eta, set, true, 1e-3, n_coarse, n_fine, seed, threads);
                emit(name, eta, set, true, s, u, &p);
            }
            if eta >= 16.0 {
                for (name, lat) in [("leech", Lat::Leech), ("e8x3", Lat::E8x3)] {
                    let (s, u, p) = sigma_at(&ctx, lat, eta, set, false, 1e-3, n_coarse, n_fine, seed + 1, threads);
                    emit(name, eta, set, false, s, u, &p);
                }
            }
        }
    }
    println!("\n]");
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    match args.get(1).map(|s| s.as_str()) {
        Some("ops") => cmd_ops(),
        Some("parity") => cmd_parity(arg(&args, "--n", "20000").parse().unwrap(), arg(&args, "--seed", "424242").parse().unwrap()),
        Some("dump") => cmd_dump(arg(&args, "--n", "20000").parse().unwrap(), arg(&args, "--seed", "777").parse().unwrap(), &arg(&args, "--out", "dump.txt")),
        Some("gain") => cmd_gain(&args),
        _ => eprintln!("usage: leech_decoder ops | parity --n N --seed S | dump --n N --seed S --out F | gain [--nfine N --ncoarse N --threads T --etas 1,4,16,64]"),
    }
}
