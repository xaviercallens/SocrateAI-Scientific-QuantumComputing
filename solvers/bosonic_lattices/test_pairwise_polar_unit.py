#!/usr/bin/env python3


import numpy as np
from crosstalk_2d_chip import pairwise_polar


def test_pairwise_polar_four_points():
    """Test pairwise_polar with four points: (0, 0), (3, 4), (1, 0), (0, 2)."""
    pts = np.array([[0.0, 0.0], [3.0, 4.0], [1.0, 0.0], [0.0, 2.0]], dtype=float)
    r_mat, cos2_mat, bulk_mask = pairwise_polar(pts)

    # Check diagonal of r_mat is inf
    assert np.all(np.isinf(r_mat[np.arange(len(pts)), np.arange(len(pts))]))

    # Specific distances
    assert np.isclose(r_mat[0, 1], 5.0)
    assert np.isclose(r_mat[0, 2], 1.0)
    assert np.isclose(r_mat[0, 3], 2.0)

    # Symmetry of r_mat
    assert np.allclose(r_mat, r_mat.T)

    # Specific cos2 values (diagonal should be zero)
    assert np.isclose(cos2_mat[0, 1], 0.36)
    assert np.isclose(cos2_mat[0, 2], 1.0)
    assert np.isclose(cos2_mat[0, 3], 0.0)

    # Symmetry of cos2_mat
    assert np.allclose(cos2_mat, cos2_mat.T)

    # Diagonal of cos2_mat is zero
    assert np.all(np.isclose(cos2_mat[np.arange(len(pts)), np.arange(len(pts))], 0.0))


def test_pairwise_polar_mask():
    """Test that bulk_mask selects the point closest to origin among four points."""
    pts = np.array([[0.0, 0.0], [3.0, 4.0], [1.0, 0.0], [0.0, 2.0]], dtype=float)
    r_mat, cos2_mat, bulk_mask = pairwise_polar(pts)

    # Only the first point (0, 0) should be in the bulk mask for n=4 -> max(1, 4//4)=1
    assert np.array_equal(bulk_mask, [True, False, False, False])


def test_pairwise_polar_two_points():
    """Test pairwise_polar with two points: (0, 0) and (3, 4)."""
    pts = np.array([[0.0, 0.0], [3.0, 4.0]], dtype=float)
    r_mat, cos2_mat, bulk_mask = pairwise_polar(pts)

    # Distance between points
    assert np.isclose(r_mat[0, 1], 5.0)
    # Squared cosine (dx/r)^2 = (3/5)^2 = 0.36
    assert np.isclose(cos2_mat[0, 1], 0.36)

    # Diagonal is inf or zero as appropriate
    assert np.all(np.isinf(r_mat[np.arange(len(pts)), np.arange(len(pts))]))
    assert np.all(np.isclose(cos2_mat[np.arange(len(pts)), np.arange(len(pts))], 0.0))
