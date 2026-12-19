//! QC-W21: reads lines of 8 integers (y) on stdin, prints the 22-field RTL testbench row
//! (y0..y7 w0..w7 dist_sq_s4 is_odd vote half_diff variation jump) from decode_e8_temporal8.
use astrolabe_qec_nostd::decode_e8_temporal8;
use std::io::{self, BufRead};

fn main() {
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let v: Vec<i32> = line.split_whitespace().map(|t| t.parse().unwrap()).collect();
        if v.len() != 8 { continue; }
        let mut y = [0i32; 8];
        y.copy_from_slice(&v);
        let r = decode_e8_temporal8(&y);
        let mut row: Vec<i32> = y.to_vec();
        row.extend_from_slice(&r.lattice_point_half);
        row.push(r.dist_sq_s4);
        row.push(r.is_odd_coset as i32);
        row.push(r.slice_majority_vote);
        row.push(r.temporal_half_diff);
        row.push(r.temporal_variation);
        row.push(r.mid_measurement_jump_detected as i32);
        println!("{}", row.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(" "));
    }
}
