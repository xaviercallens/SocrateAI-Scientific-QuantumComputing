use astrolabe_qec_nostd::{
    ca20_syndrome10, reactive_clifford_fixup_z8, rm15_herald_accept, spacetime_maj3_u16,
    step_spacetime_magic_controller_nostd, SpaceTimeMagicArchState, SpaceTimeMagicInput,
};
use std::time::Instant;

fn pack_tile20_to_wafer68(tile: usize, word20: u32) -> u128 {
    let mut out = 0u128;
    for q in 0..20usize {
        if ((word20 >> q) & 1) != 0 {
            let row = q / 5;
            let col = 6 * tile + (q % 5);
            out |= 1u128 << (row * 17 + col);
        }
    }
    out
}

#[test]
fn test_spacetime_d3_absorbs_arbitrary_single_round_readout_burst_across_all_211_faults() {
    let mut patterns = Vec::with_capacity(211);
    patterns.push(0u32);
    for q in 0..20 {
        patterns.push(1u32 << q);
    }
    for i in 0..20 {
        for j in (i + 1)..20 {
            patterns.push((1u32 << i) | (1u32 << j));
        }
    }
    assert_eq!(patterns.len(), 211);

    let burst_masks: [u16; 4] = [0x03ff, 0x02a5, 0x015a, 0x0003];
    for &err20 in &patterns {
        let wafer_z = pack_tile20_to_wafer68(0, err20);
        for corrupt_round in 0..3usize {
            for &m_burst in &burst_masks {
                let mut arch = SpaceTimeMagicArchState::new();
                let mut last_out = None;
                for r in 0..3usize {
                    let meas_err = if r == corrupt_round { m_burst } else { 0 };
                    let inp = SpaceTimeMagicInput {
                        in_valid: true,
                        allow_wt2_commit: true,
                        beryllium_enable: false,
                        beryllium_dead_col: 0,
                        wafer68_z_in: wafer_z,
                        wafer68_x_in: 0,
                        ancilla_meas_err10: [meas_err, 0, 0],
                        lane0_z_err15: 0,
                        lane0_x_err15: 0,
                        extra_lanes_accept3: 0,
                        consume_req: false,
                        target_phase_k: 1,
                        meas_z_bit: false,
                    };
                    let (next_arch, out) = step_spacetime_magic_controller_nostd(arch, inp);
                    arch = next_arch;
                    // Insert an in_valid = false bubble between rounds to verify bubble preservation!
                    let mut bub = inp;
                    bub.in_valid = false;
                    let (arch_after_bub, out_bub) = step_spacetime_magic_controller_nostd(arch, bub);
                    assert_eq!(arch_after_bub, arch);
                    assert!(!out_bub.out_valid);
                    last_out = Some(out);
                }
                let final_out = last_out.unwrap();
                assert!(final_out.out_valid);
                assert!(!final_out.escalate_nvqlink);
                assert_eq!(final_out.filtered_syndromes[0], ca20_syndrome10(err20));
                assert_eq!(final_out.corr_z_masks[0], err20);
            }
        }
    }
}

#[test]
fn test_rm15_heralding_120_weight_le2_and_35_of_455_weight3_and_z8_teleportation() {
    assert!(rm15_herald_accept(false, 0, 0));
    for i in 0..15 {
        assert!(!rm15_herald_accept(false, 1u16 << i, 0));
        assert!(!rm15_herald_accept(false, 0, 1u16 << i));
        assert!(rm15_herald_accept(true, 1u16 << i, 0)); // NC-W17-01d bypass leak
        for j in (i + 1)..15 {
            let pair = (1u16 << i) | (1u16 << j);
            assert!(!rm15_herald_accept(false, pair, 0));
            assert!(!rm15_herald_accept(false, 0, pair));
        }
    }

    let mut unrejected_wt3 = 0usize;
    let mut rejected_wt3 = 0usize;
    for i in 0..15 {
        for j in (i + 1)..15 {
            for k in (j + 1)..15 {
                let triple = (1u16 << i) | (1u16 << j) | (1u16 << k);
                if rm15_herald_accept(false, triple, 0) {
                    unrejected_wt3 += 1;
                } else {
                    rejected_wt3 += 1;
                }
            }
        }
    }
    assert_eq!((unrejected_wt3, rejected_wt3), (35, 420));

    // Verify Z_8 reactive Clifford fixup across all 8 angles and both measurement outcomes
    for k in 0..8u8 {
        for &mz in &[false, true] {
            let raw_phase = if mz { (8 - k) & 7 } else { k };
            let fix = reactive_clifford_fixup_z8(k, mz);
            assert_eq!(fix & 1, 0); // strictly Clifford {I, S, Z, S^dag}
            assert_eq!((raw_phase + fix) & 7, k);
        }
    }
}

#[test]
fn test_magic_fifo_conservation_and_submicrosecond_latency() {
    let mut arch = SpaceTimeMagicArchState::new();
    let t0 = Instant::now();
    let n_iters = 2_000usize;
    let mut acc_guard = 0u32;

    for step in 0..n_iters {
        let z_err = if (step % 5) == 0 { 0u16 } else { 1u16 << (step % 15) };
        let inp = SpaceTimeMagicInput {
            in_valid: (step % 9) != 4,
            allow_wt2_commit: true,
            beryllium_enable: false,
            beryllium_dead_col: 0,
            wafer68_z_in: pack_tile20_to_wafer68(step % 3, 1u32 << (step % 20)),
            wafer68_x_in: 0,
            ancilla_meas_err10: [
                spacetime_maj3_u16((step as u16) & 0x3ff, 0, 0),
                0,
                0,
            ],
            lane0_z_err15: z_err,
            lane0_x_err15: 0,
            extra_lanes_accept3: ((step >> 1) & 0x07) as u8,
            consume_req: (step % 2) == 1,
            target_phase_k: (step as u8) & 7,
            meas_z_bit: (step & 1) == 1,
        };
        let prev_cnt = arch.fifo_count;
        let (next_arch, out) = step_spacetime_magic_controller_nostd(arch, inp);
        assert!(next_arch.fifo_count <= 8);
        if out.teleport_grant {
            assert!(prev_cnt >= 1);
        }
        arch = next_arch;
        acc_guard ^= out.corr_z_masks[0] ^ (out.clifford_fixup_z8 as u32);
    }
    let elapsed_ns = t0.elapsed().as_nanos() as f64 / (n_iters as f64);
    assert!(elapsed_ns < 1_000.0, "Expected < 1,000 ns mean latency, got {elapsed_ns:.2} ns (guard={acc_guard})");
}
