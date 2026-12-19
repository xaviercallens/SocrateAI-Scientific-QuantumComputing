//! QC-W21: prints logical_error_rate_2023 on a fixed grid as JSON lines, for Python parity (solvers/cat_noise_models).
use cat_minimax::codes::{CodeParameter, RepetitionCatCode};
use cat_minimax::qubit::CatQubitParams;

fn main() {
    let code = RepetitionCatCode::new();
    for &k in &[1.0e-5, 1.0e-4, 1.0e-3] {
        for &px in &[0.0, 1.0e-6] {
            let q = CatQubitParams::new(k, px, 100.0).unwrap();
            for &d in &[3u64, 5, 7, 11] {
                for &a in &[4.0f64, 6.0, 8.0, 10.0, 14.0] {
                    match code.logical_error_rate_2023(&q, CodeParameter::new(d, a)) {
                        Ok(v) => println!("{{\"k1_k2\":{:e},\"px_sat\":{:e},\"d\":{},\"alpha_sq\":{},\"ler\":{:e}}}", k, px, d, a, v),
                        Err(_) => println!("{{\"k1_k2\":{:e},\"px_sat\":{:e},\"d\":{},\"alpha_sq\":{},\"ler\":null}}", k, px, d, a),
                    }
                }
            }
        }
    }
}
