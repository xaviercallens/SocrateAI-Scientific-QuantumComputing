use leech_decoder::golay::Golay;
use leech_decoder::leech::*;
use leech_decoder::rng::Rng;
use leech_decoder::trellis::{Trellis, TRELLIS_ORDER};
use std::collections::HashSet;

fn setup() -> (Golay, Trellis) {
    let g = Golay::standard();
    let tr = Trellis::build(&g.rows, &TRELLIS_ORDER);
    (g, tr)
}

#[test]
fn golay_weight_distribution() {
    let g = Golay::standard();
    let d = g.weight_distribution();
    assert_eq!(d[0], 1);
    assert_eq!(d[8], 759);
    assert_eq!(d[12], 2576);
    assert_eq!(d[16], 759);
    assert_eq!(d[24], 1);
    assert_eq!(d.iter().sum::<usize>(), 4096);
}

#[test]
fn minimal_vectors_count_and_membership() {
    let (g, _) = setup();
    let mv = minimal_vectors(&g);
    assert_eq!(mv.len(), 196_560);
    let set: HashSet<[i32; 24]> = mv.iter().copied().collect();
    assert_eq!(set.len(), 196_560, "all distinct");
    for v in &mv {
        assert_eq!(v.iter().map(|x| x * x).sum::<i32>(), 32);
        assert!(is_member(&g, v));
    }
}

#[test]
fn trellis_shape() {
    let (_, tr) = setup();
    assert!(tr.max_states() <= 512, "max states {}", tr.max_states());
    // every codeword is a path: number of paths = 4096 (checked through edge counts at the end layer)
    let mut paths = vec![1u64];
    for t in 0..24 {
        let mut nxt = vec![0u64; tr.states[t + 1].len()];
        for e in &tr.edges[t] {
            nxt[e.to as usize] += paths[e.from as usize];
        }
        paths = nxt;
    }
    assert_eq!(paths, vec![4096u64]);
}

#[test]
fn p1_min_vectors_decode_exactly_under_small_noise() {
    let (g, tr) = setup();
    let mv = minimal_vectors(&g);
    let mut rng = Rng::new(11);
    let w = [1.0f64; 24];
    for idx in (0..mv.len()).step_by(97) {
        let v = mv[idx];
        let mut y = [0.0f64; 24];
        for i in 0..24 {
            y[i] = v[i] as f64 + 0.2 * rng.gauss();
        }
        let (x1, _) = decode_exhaustive(&g, &y, &w);
        let (x2, _, _) = decode_trellis(&tr, &y, &w);
        assert_eq!(x1, v);
        assert_eq!(x2, v);
    }
}

#[test]
fn nc1_permuted_golay_fails_on_true_min_vectors() {
    let (g, _) = setup();
    let mv = minimal_vectors(&g);
    // a transposition-ish random permutation that is not in M24
    let mut perm = [0usize; 24];
    for i in 0..24 {
        perm[i] = (5 * i + 3) % 24;
    }
    let bad = g.permuted(&perm);
    let w = [1.0f64; 24];
    let mut rng = Rng::new(5);
    let mut wrong = 0;
    let total = 400;
    for k in 0..total {
        let v = mv[(k * 491) % mv.len()];
        let mut y = [0.0f64; 24];
        for i in 0..24 {
            y[i] = v[i] as f64 + 0.05 * rng.gauss();
        }
        let (x, _) = decode_exhaustive(&bad, &y, &w);
        if x != v {
            wrong += 1;
        }
    }
    assert!(wrong as f64 > 0.5 * total as f64, "negative control: {} wrong of {}", wrong, total);
}

#[test]
fn trellis_equals_exhaustive_float_isotropic_and_weighted() {
    let (g, tr) = setup();
    let mut rng = Rng::new(99);
    for trial in 0..300 {
        let mut y = [0.0f64; 24];
        let mut w = [1.0f64; 24];
        for i in 0..24 {
            y[i] = 8.0 * (rng.uniform() - 0.5) * 2.0;
            if trial % 2 == 1 {
                w[i] = 0.25 + 3.0 * rng.uniform();
            }
        }
        let (x1, c1) = decode_exhaustive(&g, &y, &w);
        let (x2, c2, _) = decode_trellis(&tr, &y, &w);
        assert!((c1 - c2).abs() < 1e-9 * (1.0 + c1), "cost {} vs {}", c1, c2);
        assert!(is_member(&g, &x1) && is_member(&g, &x2));
        assert_eq!(x1, x2, "unique minimum expected for real-valued inputs");
    }
}

#[test]
fn p5_parity_integer_paths() {
    let (g, tr) = setup();
    let sq = sq_lut();
    let mut rng = Rng::new(2026);
    let n = 3000;
    let mut cost_mismatch = 0;
    let mut vec_mismatch_unique = 0;
    let mut float_vs_int_diff = 0;
    let sh = [0u8; 24];
    let w = [1.0f64; 24];
    for _ in 0..n {
        let mut y = [0.0f64; 24];
        for i in 0..24 {
            y[i] = 0.6 * rng.gauss();
        }
        let yq = quantise(&y);
        let (xe, ce) = decode_exhaustive_int(&g, &yq, &sh, &sq);
        let (xt, ct, _) = decode_trellis_int(&tr, &yq, &sh, &sq);
        if ce != ct {
            cost_mismatch += 1;
        }
        if xe != xt && ce == ct {
            // allowed only on exact ties; count to report
            vec_mismatch_unique += 1;
        }
        assert!(is_member(&g, &xt));
        let (xf, _) = decode_exhaustive(&g, &y, &w);
        if xf != xt {
            float_vs_int_diff += 1;
        }
    }
    assert_eq!(cost_mismatch, 0, "integer exhaustive vs trellis best cost");
    eprintln!("exact-cost ties with different vectors: {} of {}", vec_mismatch_unique, n);
    eprintln!("P5-5 float-vs-int vector differences: {} of {} (threshold 0.5%)", float_vs_int_diff, n);
    assert!(float_vs_int_diff <= n / 200, "float vs int differ on {} of {}", float_vs_int_diff, n);
}

#[test]
fn negative_control_sigma_zero() {
    let (_, tr) = setup();
    let w = [1.0f64; 24];
    let y = [0.0f64; 24];
    let (x, c, _) = decode_trellis(&tr, &y, &w);
    assert_eq!(x, [0i32; 24]);
    assert_eq!(c, 0.0);
}
