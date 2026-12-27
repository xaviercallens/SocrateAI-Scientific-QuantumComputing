import pytest
from verify_cat_minimax_independent import elevator_15_9_3_overhead, factory_qubits_2023


def test_factory_qubits_2023_negative_distance():
    with pytest.raises(ValueError):
        factory_qubits_2023(0)

    with pytest.raises(ValueError):
        factory_qubits_2023(-3)


def test_elevator_15_9_3_overhead_negative_distance():
    with pytest.raises(ValueError):
        elevator_15_9_3_overhead(0)

    with pytest.raises(ValueError):
        elevator_15_9_3_overhead(-1)


def test_factory_qubits_2023_valid_distances():
    assert factory_qubits_2023(1) == 5
    assert factory_qubits_2023(5) == 45


def test_elevator_15_9_3_overhead_valid_distances():
    assert elevator_15_9_3_overhead(1) == pytest.approx(16.0 / 9.0)
    assert elevator_15_9_3_overhead(5) == pytest.approx((16.0 / 9.0) * 9)
