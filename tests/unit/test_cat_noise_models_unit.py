"""Unit, property, and metamorphic tests for solvers/cat_noise_models/cat_noise_models.py."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "solvers" / "cat_noise_models"))
import cat_noise_models as M  # noqa: E402


def test_cx_bitflip_prob_valid_and_clamped() -> None:
    p_low = M.cx_bitflip_prob(10.0, px_sat=0.0)
    p_mid = M.cx_bitflip_prob(4.0, px_sat=0.0)
    assert 0.0 < p_low < p_mid < 0.5
    assert M.cx_bitflip_prob(0.01, px_sat=0.2) == 0.5
    assert math.isclose(M.cx_bitflip_prob(8.0, px_sat=1e-6), 0.5 * math.exp(-16.0) + 1e-6, rel_tol=1e-12)


@pytest.mark.parametrize("bad_alpha", [0.0, -2.0, float("nan"), float("inf"), float("-inf")])
def test_nc1_cx_bitflip_rejects_invalid_alpha(bad_alpha: float) -> None:
    with pytest.raises(ValueError, match="alpha_sq"):
        M.cx_bitflip_prob(bad_alpha)


@pytest.mark.parametrize("bad_sat", [-1e-9, float("nan"), float("inf")])
def test_nc1_cx_bitflip_rejects_invalid_px_sat(bad_sat: float) -> None:
    with pytest.raises(ValueError, match="px_sat"):
        M.cx_bitflip_prob(4.0, px_sat=bad_sat)


@pytest.mark.parametrize(
    ("d", "a2", "k", "sat"),
    [
        (0, 4.0, 1e-5, 0.0),
        (3, 0.0, 1e-5, 0.0),
        (3, -1.0, 1e-5, 0.0),
        (3, float("nan"), 1e-5, 0.0),
        (3, 4.0, -1e-5, 0.0),
        (3, 4.0, float("nan"), 0.0),
        (3, 4.0, float("inf"), 0.0),
        (3, 4.0, 1e-5, -1e-9),
        (3, 4.0, 1e-5, float("nan")),
    ],
)
def test_nc1_rep_cat_ler_rejects_nan_inf_and_out_of_domain(d: int, a2: float, k: float, sat: float) -> None:
    with pytest.raises(ValueError):
        M.rep_cat_ler_2302_06639(d, a2, k, sat)


def test_rep_cat_ler_metamorphic_properties() -> None:
    # d=1 has zero bit-flip prefactor 2*(d-1) = 0
    v_d1_sat0 = M.rep_cat_ler_2302_06639(1, 6.0, 1e-5, px_sat=0.0)
    v_d1_sat1 = M.rep_cat_ler_2302_06639(1, 6.0, 1e-5, px_sat=1e-3)
    assert v_d1_sat0 is not None and v_d1_sat1 is not None
    assert math.isclose(v_d1_sat0, v_d1_sat1, rel_tol=1e-12)

    # Strict monotonicity in k1_k2 and px_sat below threshold
    v1 = M.rep_cat_ler_2302_06639(7, 8.0, 1e-5, px_sat=0.0)
    v2 = M.rep_cat_ler_2302_06639(7, 8.0, 5e-5, px_sat=0.0)
    v3 = M.rep_cat_ler_2302_06639(7, 8.0, 5e-5, px_sat=1e-6)
    assert v1 is not None and v2 is not None and v3 is not None
    assert v1 < v2 < v3

    # Above threshold returns None
    assert M.rep_cat_ler_2302_06639(5, 8.0, 0.05) is None


def test_variant_harness_and_divergence_branches() -> None:
    v = M.variant_harness_wave10(5, 8.0, 1e-4)
    assert v > 0.0
    with pytest.raises(ValueError):
        M.variant_harness_wave10(0, 8.0, 1e-4)
    with pytest.raises(ValueError):
        M.variant_harness_wave10(5, -1.0, 1e-4)
    with pytest.raises(ValueError):
        M.variant_harness_wave10(5, 8.0, float("nan"))

    div_ok = M.divergence_at(5, 8.0, 1e-4)
    assert div_ok["ref"] is not None and div_ok["ratio"] is not None
    div_above = M.divergence_at(5, 8.0, 0.05)
    assert div_above["ref"] is None and div_above["ratio"] is None


def test_load_profiles_structure() -> None:
    prof = M.load_profiles()
    assert "anb_2023_default" in prof
    assert prof["anb_2023_default"]["k1_k2"] == 1e-5
