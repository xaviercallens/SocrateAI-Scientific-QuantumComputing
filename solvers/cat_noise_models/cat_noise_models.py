"""QC-W21 shared cat-qubit noise models (single source for Python callers).

REFERENCE model = arXiv:2302.06639 Eqs. (3), (4), (D8), (E1) as implemented in
solvers/cat_minimax/src/codes.rs (logical_error_rate_2023, which reduces to anb-estimator). Tier L model; the Python
copy is checked against the Rust one by test_cat_noise_models.py (relative 1e-12).

VARIANTS reproduce *other files' formulas verbatim* so the divergence is explicit and testable; they are NOT endorsed.
Which formula is right for a given use is a decision for the owner (see LL-36).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, TypedDict


class ConstantEntry(TypedDict):
    value: float
    source: str
    status: str


CONSTANTS: dict[str, ConstantEntry] = {
    "p_threshold_2302_06639": {
        "value": 0.013,
        "source": "arXiv:2302.06639 Eq. (4) (as stated in solvers/cat_minimax/src/codes.rs docs; not re-read here)",
        "status": "reference",
    },
    "prefactor_phase": {
        "value": 5.6e-2,
        "source": "solvers/cat_minimax/src/codes.rs (logical_error_rate_2023)",
        "status": "reference",
    },
    "phase_exponent_alpha": {
        "value": 0.86,
        "source": "solvers/cat_minimax/src/codes.rs",
        "status": "reference",
    },
    "harness_threshold_wave10": {
        "value": 0.00113,
        "source": "UNSOURCED: solvers/quantumlm_loop/harvest_wave10_sdk_examples_cpu.py:300,306",
        "status": "divergent-unsourced",
    },
}


def cx_bitflip_prob(alpha_sq: float, px_sat: float = 0.0) -> float:
    """Bit-flip probability of a CX gate with optional saturation floor."""
    if not math.isfinite(alpha_sq) or alpha_sq <= 0:
        raise ValueError("invalid alpha_sq")
    if not math.isfinite(px_sat) or px_sat < 0:
        raise ValueError("invalid px_sat")
    return min(0.5 * math.exp(-2.0 * alpha_sq) + px_sat, 0.5)


def rep_cat_ler_2302_06639(
    d: int,
    alpha_sq: float,
    k1_k2: float = 1e-5,
    px_sat: float = 0.0,
) -> float | None:
    """Reference repetition-cat LER. Returns None at or above threshold (Rust returns Err)."""
    if d < 1 or not math.isfinite(alpha_sq) or alpha_sq <= 0:
        raise ValueError("invalid args")
    if not math.isfinite(k1_k2) or k1_k2 < 0 or not math.isfinite(px_sat) or px_sat < 0:
        raise ValueError("invalid noise parameters")
    c = CONSTANTS
    ratio = (alpha_sq ** c["phase_exponent_alpha"]["value"] * k1_k2) / c["p_threshold_2302_06639"]["value"]
    if ratio >= 1.0:
        return None
    lzp = c["prefactor_phase"]["value"] * ratio ** ((d + 1) // 2)
    lxp = 2 * (d - 1) * (0.5 * math.exp(-2.0 * alpha_sq) + px_sat)
    return d * (lzp + lxp)


def variant_harness_wave10(d: int, nbar: float, k1_over_k2: float) -> float:
    """Verbatim formula of harvest_wave10_sdk_examples_cpu.py:300-306 (divergent threshold, no 2(d-1)/0.5 factor)."""
    if d < 1 or not math.isfinite(nbar) or nbar <= 0 or not math.isfinite(k1_over_k2) or k1_over_k2 < 0:
        raise ValueError("invalid args")
    bf = d * (d - 1) * math.exp(-2.0 * nbar)
    pf = 0.056 * d * (nbar ** (0.86 - 0.035 * math.log10(nbar))) * ((k1_over_k2 / 0.00113) ** (0.5 * (d + 1)))
    return bf + pf


def divergence_at(d: int, alpha_sq: float, k1_k2: float) -> dict[str, float | None]:
    ref = rep_cat_ler_2302_06639(d, alpha_sq, k1_k2)
    var = variant_harness_wave10(d, alpha_sq, k1_k2)
    return {"ref": ref, "harness_wave10": var, "ratio": (var / ref) if ref else None}


def load_profiles() -> dict[str, Any]:
    return json.loads(Path(__file__).with_name("calibration_profiles.json").read_text(encoding="utf-8"))
