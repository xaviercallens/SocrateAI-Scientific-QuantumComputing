use leech_decoder::mc::sigmas;

#[test]
fn test_sigmas_even_set() {
    let result = sigmas(1.0, 16.0, "even");
    // Even indices (0,2,4,...) should be high (sigma * eta^(1/4))
    // Odd indices (1,3,5,...) should be low (sigma * eta^(-1/4))
    for (i, &val) in result.iter().enumerate() {
        let expected_hi = 2.0; // 1.0 * 16.0^0.25
        let expected_lo = 0.5;  // 1.0 * 16.0^-0.25
        if i % 2 == 0 {
            assert!((val - expected_hi).abs() < 1e-12);
        } else {
            assert!((val - expected_lo).abs() < 1e-12);
        }
    }
}

#[test]
fn test_sigmas_first_set() {
    let result = sigmas(1.0, 16.0, "first");
    // Indices 0..11 should be high
    // Indices 12..23 should be low
    for (i, &val) in result.iter().enumerate() {
        let expected_hi = 2.0; // 1.0 * 16.0^0.25
        let expected_lo = 0.5;  // 1.0 * 16.0^-0.25
        if i < 12 {
            assert!((val - expected_hi).abs() < 1e-12);
        } else {
            assert!((val - expected_lo).abs() < 1e-12);
        }
    }
}

#[test]
fn test_sigmas_eta_greater_than_one() {
    let result = sigmas(1.0, 16.0, "even");
    // Verify that high values are larger than sigma and low values are smaller
    for (i, &val) in result.iter().enumerate() {
        if i % 2 == 0 {
            assert!(val > 1.0, "High value at even index should be > sigma");
        } else {
            assert!(val < 1.0, "Low value at odd index should be < sigma");
        }
    }
}

#[test]
fn test_sigmas_geometric_mean() {
    let result = sigmas(2.5, 4.0, "even");
    // Product of high and low values for a given coordinate set should equal sigma^2
    for (i, &val) in result.iter().enumerate() {
        if i % 2 == 0 {
            assert!((result[i + 1] * val - 6.25).abs() < 1e-12);
        } else {
            assert!((result[i - 1] * val - 6.25).abs() < 1e-12);
        }
    }
}

#[test]
fn test_sigmas_eta_one() {
    let result = sigmas(3.0, 1.0, "even");
    // With eta=1.0, all entries should equal sigma (3.0)
    for &val in result.iter() {
        assert!((val - 3.0).abs() < 1e-12);
    }
}

#[test]
#[should_panic(expected = "unknown set")]
fn test_sigmas_unknown_set() {
    sigmas(1.0, 1.0, "unknown");
}
