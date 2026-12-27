import pytest
from verify_cat_minimax_independent import (
    elevator_15_9_3_overhead,
    factory_qubits_2023,
    rel_diff,
)


def test_rel_diff_equal_values():
    """rel_diff returns 0.0 when arguments are equal."""
    assert rel_diff(1.0, 1.0) == 0.0


def test_rel_diff_second_larger():
    """rel_diff divides by the larger magnitude (second value)."""
    assert rel_diff(1.0, 2.0) == pytest.approx(0.5)


def test_factory_qubits_2023_d1():
    """factory_qubits_2023 returns 5 for d=1."""
    assert factory_qubits_2023(1) == 5


def test_factory_qubits_2023_d5():
    """factory_qubits_2023 returns 45 for d=5."""
    assert factory_qubits_2023(5) == 45


def test_elevator_15_9_3_overhead_d1():
    """elevator_15_9_3_overhead returns 16/9 for d=1."""
    assert elevator_15_9_3_overhead(1) == pytest.approx(16.0 / 9.0)


def test_elevator_15_9_3_overhead_d5():
    """elevator_15_9_3_overhead returns 16.0 for d=5."""
    assert elevator_15_9_3_overhead(5) == pytest.approx(16.0)
