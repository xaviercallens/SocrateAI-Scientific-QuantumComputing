import pytest
from train_ker_v0_t4_overnight import (
    SPOT_T4_PESSIMISTIC_HOURLY_USD,
    estimate_worst_case_spot_t4_usd,
)


def test_spot_t4_cost_one_hour():
    """Verify cost for exactly 1.0 hour including 10-minute buffer and margin."""
    expected = round((1.0 + (10.0 / 60.0)) * SPOT_T4_PESSIMISTIC_HOURLY_USD + 0.05, 4)
    assert estimate_worst_case_spot_t4_usd(1.0) == expected


def test_spot_t4_cost_two_point_five_hours():
    """Verify cost for 2.5 hours including 10-minute buffer and margin."""
    expected = round((2.5 + (10.0 / 60.0)) * SPOT_T4_PESSIMISTIC_HOURLY_USD + 0.05, 4)
    assert estimate_worst_case_spot_t4_usd(2.5) == expected


def test_spot_t4_cost_zero_hours_raises():
    """Verify that zero hours raises ValueError."""
    with pytest.raises(ValueError):
        estimate_worst_case_spot_t4_usd(0.0)


def test_spot_t4_cost_negative_hours_raises():
    """Verify that negative hours raises ValueError."""
    with pytest.raises(ValueError):
        estimate_worst_case_spot_t4_usd(-1.0)
