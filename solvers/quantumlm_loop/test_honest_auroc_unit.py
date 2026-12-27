import pytest
from honest_auroc import auroc_mann_whitney_exact


def test_all_positives_above_negatives():
    """Positives have scores strictly greater than negatives."""
    y_true = [1, 1, 0]
    scores = [3.0, 2.0, 1.0]
    assert auroc_mann_whitney_exact(y_true, scores) == 1.0


def test_all_negatives_above_positives():
    """Negatives have scores strictly greater than positives."""
    y_true = [0, 0, 1]
    scores = [3.0, 2.0, 1.0]
    assert auroc_mann_whitney_exact(y_true, scores) == 0.0


def test_all_equal_scores():
    """All scores are equal; AUROC should be 0.5."""
    y_true = [1, 0, 1]
    scores = [1.0, 1.0, 1.0]
    assert auroc_mann_whitney_exact(y_true, scores) == pytest.approx(0.5)


def test_mixed_case_with_tie():
    """Mixed case with a tie between a positive and a negative example."""
    # y_true: [1, 0, 1], scores: [2.0, 2.0, 3.0]
    # Pairs: (P0, N0) -> tied (0.5), (P1, N0) -> P1 > N0 (1.0), (P0, P1) ignored
    # Total pairs = 2 * 1 = 2; sum = 0.5 + 1.0 = 1.5; AUROC = 1.5 / 2 = 0.75
    y_true = [1, 0, 1]
    scores = [2.0, 2.0, 3.0]
    assert auroc_mann_whitney_exact(y_true, scores) == pytest.approx(0.75)


def test_refused_inputs():
    """Test that ValueError is raised for invalid inputs."""
    # Empty sequences
    with pytest.raises(ValueError):
        auroc_mann_whitney_exact([], [])
    # Sequences of different lengths
    with pytest.raises(ValueError):
        auroc_mann_whitney_exact([1, 0], [1.0])
    # Labels of a single class
    with pytest.raises(ValueError):
        auroc_mann_whitney_exact([1, 1, 1], [3.0, 2.0, 1.0])
    with pytest.raises(ValueError):
        auroc_mann_whitney_exact([0, 0, 0], [3.0, 2.0, 1.0])
