"""Unit tests for the length check of pairwise_within_task_auroc (honest_auroc.py)."""

import pytest

from honest_auroc import pairwise_within_task_auroc


def test_fewer_labels_than_identifiers_is_refused():
    with pytest.raises(ValueError):
        pairwise_within_task_auroc(["a", "a", "b"], [1, 0], [0.9, 0.1, 0.5])


def test_fewer_scores_than_labels_is_refused():
    with pytest.raises(ValueError):
        pairwise_within_task_auroc(["a", "a", "b", "b"], [1, 0, 1, 0], [0.9, 0.1])


def test_fewer_identifiers_than_labels_is_refused():
    with pytest.raises(ValueError):
        pairwise_within_task_auroc(["a", "a"], [1, 0, 1], [0.9, 0.1, 0.5])


def test_valid_input_keeps_its_value():
    # task a: 1.0; task b: the positive (0.2) is below the negative (0.7): 0.0; mean 0.5
    assert pairwise_within_task_auroc(["a", "a", "b", "b"], [1, 0, 1, 0], [0.9, 0.1, 0.2, 0.7]) == 0.5
