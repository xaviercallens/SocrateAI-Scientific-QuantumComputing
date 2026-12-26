"""Unit tests for the exact arithmetic helpers of frustration_vector_and_pruning.py (hand-computed values)."""

from frustration_vector_and_pruning import a2_normalized_shells, chi_minus3, divisor_power_sums


def test_sigma_1_small_values():
    assert divisor_power_sums(12, 1) == [0, 1, 3, 4, 7, 6, 12, 8, 15, 13, 18, 12, 28]


def test_sigma_0_counts_divisors():
    assert divisor_power_sums(10, 0) == [0, 1, 2, 2, 3, 2, 4, 2, 4, 3, 4]


def test_sigma_3_of_a_prime_and_of_four():
    sigma_3 = divisor_power_sums(7, 3)
    assert sigma_3[7] == 1 + 7 ** 3
    assert sigma_3[4] == 1 + 8 + 64


def test_chi_minus3_values_and_period():
    assert [chi_minus3(n) for n in range(1, 7)] == [1, -1, 0, 1, -1, 0]
    assert all(chi_minus3(n) == chi_minus3(n + 3) for n in range(0, 30))
    assert chi_minus3(0) == 0


def test_chi_minus3_is_completely_multiplicative():
    for m in range(1, 20):
        for n in range(1, 20):
            assert chi_minus3(m * n) == chi_minus3(m) * chi_minus3(n)


def test_a2_shells_first_values():
    assert a2_normalized_shells(7) == [0, 1, 0, 1, 1, 0, 0, 2]


def test_a2_shells_are_the_divisor_sums_of_chi():
    shells = a2_normalized_shells(40)
    for n in range(1, 41):
        assert shells[n] == sum(chi_minus3(d) for d in range(1, n + 1) if n % d == 0)
