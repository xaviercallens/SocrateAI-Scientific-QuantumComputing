"""Unit tests for calibration_brier_and_ece."""
import pytest

from honest_auroc import calibration_brier_and_ece


def test_refuse_mismatched_lengths():
    """Refuse when y_true and probs have different lengths."""
    with pytest.raises(ValueError):
        calibration_brier_and_ece([0, 1], [0.5])


def test_refuse_empty_inputs():
    """Refuse when inputs are empty (two empty lists)."""
    with pytest.raises(ValueError):
        calibration_brier_and_ece([], [])


def test_refuse_invalid_bins():
    """Refuse when n_bins is 0."""
    with pytest.raises(ValueError):
        calibration_brier_and_ece([0, 1], [0.5, 0.5], n_bins=0)


def test_valid_input_computed_by_hand():
    """Valid input: y_true=[1, 0, 1], probs=[0.9, 0.1, 0.8]."""
    y_true = [1, 0, 1]
    probs = [0.9, 0.1, 0.8]
    # Brier score = mean of (p - y)^2
    expected_brier = ((0.9 - 1) ** 2 + (0.1 - 0) ** 2 + (0.8 - 1) ** 2) / 3
    brier, ece = calibration_brier_and_ece(y_true, probs)
    assert abs(brier - expected_brier) < 1e-9


def test_valid_input_mixed_types():
    """Valid input with tuple y_true and list probs."""
    y_true: tuple = (0, 1, 0)
    probs: list = [0.2, 0.8, 0.3]
    brier, ece = calibration_brier_and_ece(y_true, probs, n_bins=5)
    assert isinstance(brier, float)
    assert isinstance(ece, float)
