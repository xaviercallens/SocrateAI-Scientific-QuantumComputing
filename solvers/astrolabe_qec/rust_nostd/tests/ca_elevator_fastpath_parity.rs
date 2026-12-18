use std::fs;
use std::hint::black_box;
use std::path::PathBuf;
use std::time::Instant;

use astrolabe_qec_nostd::{
    beryllium_merge_syndrome10, ca20_logical_x_flip10, ca20_syndrome10,
    decode_ca20_tile_fastpath, decode_ca_elevator_fastpath_nostd, WAFER_4X17_INDEX,
};

fn pack_tile_to_wafer68(tile: usize, word20: u32) -> u128 {
    let mut w: u128 = 0;
    for q in 0..20 {
        if ((word20 >> q) & 1) == 1 {
            w |= 1u128 << WAFER_4X17_INDEX[tile][q];
        }
    }
    w
}

#[test]
fn test_zero_multipliers_and_zero_floats_in_lib_rs() {
    let src_path = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("src/lib.rs");
    let src = fs::read_to_string(src_path).expect("read src/lib.rs");
    for (lineno, line) in src.lines().enumerate() {
        let code_only = line.split("//").next().unwrap_or("");
        assert!(
            !code_only.contains('*'),
            "Forbidden `*` token in src/lib.rs executable line {}: {}",
            lineno + 1,
            line
        );
        assert!(
            !code_only.contains("f32") && !code_only.contains("f64"),
            "Forbidden float type in src/lib.rs line {}: {}",
            lineno + 1,
            line
        );
    }
}

#[test]
fn test_ca20_exhaustive_wt2_recovery_and_strict_guard_wt3_zero_miscommit() {
    // 1. All 211 weight <= 2 errors in each tile recover 100% with allow_wt2_commit = true
    for t in 0..3 {
        let clean = decode_ca_elevator_fastpath_nostd(0, 0, true, false, 0);
        assert_eq!(clean.corr_z_tiles, [0, 0, 0]);
        assert!(!clean.escalate_nvqlink);

        for p1 in 0..20u32 {
            let e1 = 1u32 << p1;
            let w1 = pack_tile_to_wafer68(t, e1);
            let r_strict = decode_ca_elevator_fastpath_nostd(w1, 0, false, false, 0);
            assert_eq!(r_strict.corr_z_tiles[t], 0);
            assert!(!r_strict.escalate_nvqlink);

            for p2 in (p1 + 1)..20u32 {
                let e2 = (1u32 << p1) | (1u32 << p2);
                let w2 = pack_tile_to_wafer68(t, e2);
                // Bounded-distance t=2 mode recovers 100% of weight-2 faults:
                let r_wt2 = decode_ca_elevator_fastpath_nostd(w2, 0, true, false, 0);
                assert_eq!(r_wt2.corr_z_tiles[t], 0);
                assert!(!r_wt2.escalate_nvqlink);
                // Strict guard mode escalates 100% of weight-2 faults (`0` silent mis-commits):
                let r_guard2 = decode_ca_elevator_fastpath_nostd(w2, 0, false, false, 0);
                assert!(r_guard2.escalate_nvqlink);
                assert_eq!(r_guard2.corr_z_tiles[t], e2);
            }
        }
    }

    // 2. All 1,140 weight-3 faults escalate 100% in strict guard mode (`0 / 1,140` mis-commits!)
    let mut wt3_count = 0usize;
    let mut wt2_mode_escalations = 0usize;
    for p1 in 0..20u32 {
        for p2 in (p1 + 1)..20u32 {
            for p3 in (p2 + 1)..20u32 {
                wt3_count += 1;
                let e3 = (1u32 << p1) | (1u32 << p2) | (1u32 << p3);
                let syn = ca20_syndrome10(e3);
                assert_ne!(syn, 0);
                let (_, esc_strict) = decode_ca20_tile_fastpath(syn, false, false, 0);
                assert!(esc_strict, "Strict guard mode must escalate every weight-3 error!");
                let (_, esc_wt2) = decode_ca20_tile_fastpath(syn, true, false, 0);
                if esc_wt2 {
                    wt2_mode_escalations += 1;
                }
            }
        }
    }
    assert_eq!(wt3_count, 1140);
    assert_eq!(wt2_mode_escalations, 880);
}

#[test]
fn test_all_48_cosmic_ray_2x2_bursts_and_beryllium_19_live_resonators() {
    // 1. All 48 contiguous 2x2 bursts on 4x17 guarded stride-2 wafer have 0 logical bit-flip failures!
    for r0 in 0..3usize {
        for c0 in 0..16usize {
            let mut burst_x: u128 = 0;
            for dr in 0..2usize {
                for dc in 0..2usize {
                    let bit_idx = (r0 + dr) * 17 + (c0 + dc);
                    burst_x |= 1u128 << bit_idx;
                }
            }
            let res = decode_ca_elevator_fastpath_nostd(0, burst_x, true, false, 0);
            assert_eq!(
                res.outer_maj_x10, 0,
                "2x2 cosmic burst at ({}, {}) caused outer logical bit-flip!",
                r0, c0
            );
        }
    }

    // 2. Beryllium dead interior resonator d in 0..5: dead noise suppressed + all 19 live Z faults corrected!
    for d in 0..5u8 {
        let q_dead = 10usize + (d as usize);
        let dead_noise_w = pack_tile_to_wafer68(0, 1u32 << q_dead);
        let res_dead = decode_ca_elevator_fastpath_nostd(dead_noise_w, 0, false, true, d);
        assert_eq!(res_dead.tile_syndromes[0], 0);
        assert_eq!(res_dead.corr_z_tiles[0], 0);
        assert!(!res_dead.escalate_nvqlink);

        for q_live in 0..20usize {
            if q_live == q_dead {
                continue;
            }
            // Inject simultaneous noisy dead bit + single live fault:
            let word = (1u32 << q_dead) | (1u32 << q_live);
            let w_in = pack_tile_to_wafer68(0, word);
            let res_live = decode_ca_elevator_fastpath_nostd(w_in, 0, false, true, d);
            assert_ne!(res_live.tile_syndromes[0], 0);
            assert_eq!(
                res_live.corr_z_tiles[0], 0,
                "Failed to recover live fault q={} under dead d={}",
                q_live, d
            );
            assert!(!res_live.escalate_nvqlink);
            // Cross-check syndrome helper:
            assert_eq!(
                res_live.tile_syndromes[0],
                beryllium_merge_syndrome10(ca20_syndrome10(1u32 << q_live), d)
            );
        }
    }

    // 3. Sub-microsecond latency check (< 1000 ns) on 100,000 calls:
    let mut state: u64 = 0x2026_1218_CA20_E1E7;
    let mut inputs = Vec::with_capacity(1024);
    for _ in 0..1024 {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        let wz = (state as u128) & ((1u128 << 68) - 1);
        let wx = ((state.rotate_left(29)) as u128) & ((1u128 << 68) - 1);
        inputs.push((wz, wx));
    }
    let mut guard: u32 = 0;
    let n_iters = 100_000usize;
    let t0 = Instant::now();
    for i in 0..n_iters {
        let (wz, wx) = black_box(inputs[i & 1023]);
        let r = decode_ca_elevator_fastpath_nostd(wz, wx, true, false, 0);
        guard = guard
            .wrapping_add(r.corr_z_tiles[0])
            .wrapping_add(r.outer_maj_x10 as u32)
            .wrapping_add(ca20_logical_x_flip10(r.corr_z_tiles[1]) as u32);
    }
    let mean_ns = (t0.elapsed().as_nanos() as f64) / (n_iters as f64);
    black_box(guard);
    println!("CA_ELEVATOR_NOSTD_MEAN_NS={:.2}", mean_ns);
    assert!(mean_ns < 1000.0, "Expected < 1000 ns, got {:.2} ns", mean_ns);
}
