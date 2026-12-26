"""Unit tests for the within-task pairwise AUROC of honest_auroc.py, on hand-computed cases."""

import pytest

from honest_auroc import pairwise_within_task_auroc


def test_one_task_perfectly_ordered():
    assert pairwise_within_task_auroc(["a", "a", "a"], [1, 0, 0], [0.9, 0.2, 0.1]) == 1.0


def test_one_task_reversed():
    assert pairwise_within_task_auroc(["a", "a"], [1, 0], [0.1, 0.7]) == 0.0


def test_equal_scores_count_one_half():
    assert pairwise_within_task_auroc(["a", "a"], [1, 0], [0.4, 0.4]) == 0.5


def test_mean_is_taken_over_tasks_not_over_pairs():
    # task a: one pair, won -> 1.0; task b: positive 0.5 against negatives 0.5, 0.9, 0.1 -> (0.5 + 0 + 1) / 3 = 0.5
    task_ids = ["a", "a", "b", "b", "b", "b"]
    y_true = [1, 0, 1, 0, 0, 0]
    scores = [0.8, 0.3, 0.5, 0.5, 0.9, 0.1]
    assert pairwise_within_task_auroc(task_ids, y_true, scores) == pytest.approx(0.75, abs=1e-9)


def test_single_class_task_is_ignored():
    base = pairwise_within_task_auroc(["a", "a"], [1, 0], [0.9, 0.2])
    more = pairwise_within_task_auroc(["a", "a", "b", "b", "c"], [1, 0, 1, 1, 0], [0.9, 0.2, 0.0, 0.1, 1.0])
    assert base == more == 1.0


def test_no_usable_task_is_refused():
    with pytest.raises(ValueError):
        pairwise_within_task_auroc(["a", "b"], [1, 0], [0.9, 0.2])
