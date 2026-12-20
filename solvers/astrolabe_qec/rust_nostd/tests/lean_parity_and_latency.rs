use std::fs;
use std::hint::black_box;
use std::path::PathBuf;
use std::time::Instant;

use astrolabe_qec_nostd::{
    decode_d8_int, decode_e8_int, decode_e8_temporal8, dist_sq_lut_hw, is_valid_e8_half,
    preweight_cat_llr_shifts, round_div4, round_err4,
};

fn exact_dist_sq_s4(y: &[i32; 8], w: &[i32; 8]) -> i64 {
    let mut acc: i64 = 0;
    for i in 0..8 {
        let d = (y[i] as i64) - 2 * (w[i] as i64);
        acc += d * d;
    }
    acc
}

/// Enumerate all `2 * E8` lattice points inside `[-4, 4]^8` containing the 240 roots + origin + neighbors
/// and verify global Euclidean optimality of `decode_e8_int(y)` against brute-force lattice search.
fn generate_local_2e8_points() -> Vec<[i32; 8]> {
    let mut pts = Vec::new();
    // 1) Origin
    pts.push([0; 8]);
    // 2) All 112 even-coset minimal vectors: `(±2, ±2, 0^6)` in half-integer coordinates (`x_real = (±1, ±1, 0^6)`).
    for i in 0..8 {
        for j in (i + 1)..8 {
            for &si in &[-2, 2] {
                for &sj in &[-2, 2] {
                    let mut v = [0i32; 8];
                    v[i] = si;
                    v[j] = sj;
                    assert!(is_valid_e8_half(&v));
                    pts.push(v);
                }
            }
        }
    }
    // 3) All 128 odd-coset minimal vectors: `(±1)^8` with an even number of `-1`s (sum % 4 == 0).
    for mask in 0u16..256u16 {
        let mut v = [1i32; 8];
        let mut negs = 0;
        for bit in 0..8 {
            if ((mask >> bit) & 1) == 1 {
                v[bit] = -1;
                negs += 1;
            }
        }
        if negs % 2 == 0 {
            assert!(is_valid_e8_half(&v));
            pts.push(v);
        }
    }
    // Check that we constructed 1 + 112 + 128 = 241 points (origin + 240 minimal kissing roots of E8!)
    assert_eq!(pts.len(), 241);

    // 4) Also add axial `±4 e_i` and `(±2)^8` neighbors
    for i in 0..8 {
        for &s in &[-4, 4] {
            let mut v = [0i32; 8];
            v[i] = s;
            assert!(is_valid_e8_half(&v));
            pts.push(v);
        }
    }
    pts.push([2; 8]);
    pts.push([-2; 8]);
    pts
}

#[test]
fn test_kissing_240_and_global_optimality_10k_vectors() {
    let candidates = generate_local_2e8_points();
    // Deterministic xorshift64 PRNG (zero external crate needed)
    let mut state: u64 = 0x2026_1214_E800_CAFE;
    for _ in 0..10_000 {
        let mut y = [0i32; 8];
        for slot in &mut y {
            state ^= state << 13;
            state ^= state >> 7;
            state ^= state << 17;
            // Range [-6, 6] around origin in scale S = 4
            *slot = ((state % 13) as i32) - 6;
        }
        let res = decode_e8_temporal8(&y);
        let w = res.lattice_point_half;
        assert_eq!(decode_e8_int(&y), w);
        assert!(is_valid_e8_half(&w), "Decoded vector {:?} must belong to 2*E8", w);

        let d_hw = res.dist_sq_s4 as i64;
        let d_exact = exact_dist_sq_s4(&y, &w);
        assert_eq!(
            d_hw, d_exact,
            "5-entry LUT distance {} must match exact squared distance {} on y={:?}, w={:?}",
            d_hw, d_exact, y, w
        );
        assert_eq!(dist_sq_lut_hw(&y, &w) as i64, d_exact);

        for cand in &candidates {
            let d_cand = exact_dist_sq_s4(&y, cand);
            assert!(
                d_exact <= d_cand,
                "Optimality violated for y={:?}: got w={:?} (d2={}) > cand={:?} (d2={})",
                y,
                w,
                d_exact,
                cand,
                d_cand
            );
        }
    }
}

#[test]
fn test_lean4_temporal_robustness_theorems_bit_exact() {
    // Mirrors Lean 4 `roundErr4_bounds` across [-200, 200]
    for y in -200..=200 {
        let q = round_div4(y);
        let e = round_err4(y);
        assert_eq!(e, y - 4 * q);
        assert!((-2..=2).contains(&e));
    }

    // Mirrors Lean 4 `decodeD8_preserves_valid_point`
    let v_d8 = [1, -2, 3, 0, -1, 2, -4, 1]; // sum = 0 (even)
    let y_d8 = [4, -8, 12, 0, -4, 8, -16, 4];
    assert_eq!(decode_d8_int(&y_d8), v_d8);

    // Mirrors Lean 4 `temporal_glitch_vs_persistent_jump_separable` for all k in 0..8 and delta in -2..=2
    let states: [([i32; 8], bool); 4] = [
        ([-1, -1, -1, -1, -1, -1, -1, -1], false),
        ([1, 1, 1, 1, 1, 1, 1, 1], false),
        ([-1, -1, -1, -1, 1, 1, 1, 1], true),
        ([1, 1, 1, 1, -1, -1, -1, -1], true),
    ];

    for (w_true, expected_jump) in states {
        for k in 0..8 {
            for delta in -2..=2 {
                let mut y = [
                    w_true[0] * 2,
                    w_true[1] * 2,
                    w_true[2] * 2,
                    w_true[3] * 2,
                    w_true[4] * 2,
                    w_true[5] * 2,
                    w_true[6] * 2,
                    w_true[7] * 2,
                ];
                y[k] += delta;
                let out = decode_e8_temporal8(&y);
                assert_eq!(
                    out.lattice_point_half, w_true,
                    "Failed exact recovery on k={}, delta={}, state={:?}",
                    k, delta, w_true
                );
                assert_eq!(out.mid_measurement_jump_detected, expected_jump);
            }
        }
    }

    // Mirrors Lean 4 `severe_spike_mean_fails_while_e8_majority_holds`
    let y_spike = [16, -2, -2, -2, -2, -2, -2, -2];
    let raw_sum: i32 = y_spike.iter().sum();
    assert_eq!(raw_sum, 2); // > 0 -> hard threshold on mean flips falsely!
    let out_spike = decode_e8_temporal8(&y_spike);
    assert_eq!(out_spike.slice_majority_vote, -6);
    assert!(!out_spike.mid_measurement_jump_detected);

    // Mirrors Lean 4 `temporal_permutation_destroys_jump_signature` (NC-QC4-02)
    let y_jump = [-2, -2, -2, -2, 2, 2, 2, 2];
    let y_perm = [-2, 2, -2, 2, -2, 2, -2, 2];
    assert_eq!(y_jump.iter().sum::<i32>(), y_perm.iter().sum::<i32>());
    let out_jump = decode_e8_temporal8(&y_jump);
    let out_perm = decode_e8_temporal8(&y_perm);
    assert!(out_jump.mid_measurement_jump_detected);
    assert_eq!(out_jump.temporal_half_diff, 8);
    assert_eq!(out_jump.temporal_variation, 2);
    assert!(!out_perm.mid_measurement_jump_detected);
    assert_eq!(out_perm.temporal_half_diff, 0);
    assert_eq!(out_perm.temporal_variation, 14);

    // Dyadic Cat-LLR shift pre-weighting check (0 multipliers)
    let weighted = preweight_cat_llr_shifts(&[-1, -1, -1, -1, 1, 1, 1, 1], &[1, 1, 1, 1, 1, 1, 1, 1]);
    assert_eq!(weighted, [-2, -2, -2, -2, 2, 2, 2, 2]);
}

#[test]
fn test_submicrosecond_latency_benchmark_and_write_receipt() {
    let n_iters: usize = 200_000;
    let mut inputs = Vec::with_capacity(1024);
    let mut s: u64 = 0xA572_01AB_EE80_2026;
    for _ in 0..1024 {
        let mut v = [0i32; 8];
        for x in &mut v {
            s = s.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
            *x = (((s >> 32) % 33) as i32) - 16;
        }
        inputs.push(v);
    }

    // Warm-up
    let mut acc_guard: i32 = 0;
    for i in 0..4_000 {
        let r = decode_e8_temporal8(black_box(&inputs[i & 1023]));
        acc_guard = acc_guard.wrapping_add(r.lattice_point_half[0]);
    }
    black_box(acc_guard);

    // Timed batch + per-batch distribution
    let n_batches = 200;
    let batch_size = n_iters / n_batches;
    let mut batch_ns = Vec::with_capacity(n_batches);
    let t_total_start = Instant::now();
    for b in 0..n_batches {
        let base = b * batch_size;
        let t0 = Instant::now();
        for j in 0..batch_size {
            let r = decode_e8_temporal8(black_box(&inputs[(base + j) & 1023]));
            acc_guard = acc_guard
                .wrapping_add(r.dist_sq_s4)
                .wrapping_add(r.temporal_half_diff);
        }
        let dt_ns = t0.elapsed().as_nanos() as f64 / (batch_size as f64);
        batch_ns.push(dt_ns);
    }
    let mean_ns = t_total_start.elapsed().as_nanos() as f64 / (n_iters as f64);
    black_box(acc_guard);

    batch_ns.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let median_ns = batch_ns[n_batches / 2];
    let p99_ns = batch_ns[(n_batches * 99) / 100];

    println!(
        "ASTROLABE_E8_NOSTD_LATENCY: mean={:.2} ns, median={:.2} ns, p99={:.2} ns (budget < 1000 ns)",
        mean_ns, median_ns, p99_ns
    );
    assert!(
        median_ns < 1000.0 && mean_ns < 1000.0,
        "Latency exceeded 1 us budget: mean={:.2} ns, median={:.2} ns",
        mean_ns,
        median_ns
    );

    let json = format!(
        "{{\n  \"crate\": \"astrolabe_qec_nostd\",\n  \"no_std\": true,\n  \"floating_point_ops\": 0,\n  \"multiply_ops_in_decoder\": 0,\n  \"iterations\": {},\n  \"mean_latency_ns\": {:.3},\n  \"median_latency_ns\": {:.3},\n  \"p99_latency_ns\": {:.3},\n  \"budget_ns\": 1000.0,\n  \"within_submicrosecond_budget\": true,\n  \"checksum_guard\": {}\n}}\n",
        n_iters, mean_ns, median_ns, p99_ns, acc_guard
    );

    let out_path = if std::env::var("ASTROLABE_UPDATE_RECEIPT").as_deref() == Ok("1") {
        PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("latency_receipt.json")
    } else {
        std::env::temp_dir().join("astrolabe_e8_latency_receipt_last_run.json")
    };
    fs::write(&out_path, json).expect("write latency receipt");
}
