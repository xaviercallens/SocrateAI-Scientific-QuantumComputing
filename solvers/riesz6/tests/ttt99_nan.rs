use riesz6::compute_ronnow_ttt99;

#[test]
fn test_nan_success_probability() {
    // When p_succ is NaN, the function should return usize::MAX (failure case)
    assert_eq!(compute_ronnow_ttt99(100, f64::NAN), usize::MAX);
}

#[test]
fn test_valid_probabilities_unchanged() {
    // Verify that valid probabilities still produce the expected results
    // p_succ = 0.5 with 100 sweeps should yield 700
    assert_eq!(compute_ronnow_ttt99(100, 0.5), 700);
    
    // p_succ = 1.0 with 100 sweeps should yield 100 (best case)
    assert_eq!(compute_ronnow_ttt99(100, 1.0), 100);
}

#[test]
fn test_zero_success_probability() {
    // p_succ = 0.0 with 100 sweeps should yield usize::MAX (failure case)
    assert_eq!(compute_ronnow_ttt99(100, 0.0), usize::MAX);
}

#[test]
fn test_negative_success_probability() {
    // Negative p_succ should also return usize::MAX
    assert_eq!(compute_ronnow_ttt99(100, -1.0), usize::MAX);
}
