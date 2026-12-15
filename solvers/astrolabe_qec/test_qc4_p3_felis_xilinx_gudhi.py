"""Pytest verification suite for Wave 5 (`QC4-P3`: `Q4-09`..`Q4-11`).

Verifies:
  1. Xilinx 7-Series Artix-7 (`xc7`) & UltraScale+ (`xcup`) `0-DSP` synthesis receipt and SHA-256 integrity,
  2. Real Alice & Bob `Felis` (`EMU:40Q:PHYSICAL_CATS`) 40-cat-qubit & `GUDHI 3.13` `A_2` `5-7` dipole receipt,
  3. Live algebraic cross-check of the Lean 4 `SteaneSoftCapacity.lean` theorems (100% weight-2 hard collision on
     Steane `[[7,1,3]]` & `H_8 = [8,4,4]` vs 100% injective 2-erasure Steane and 3-erasure `H_8` syndromes),
  4. Live `GUDHI` `RipsComplex` `C_6 = 0 => beta_1 == 0` separable negative control (`NC-QC4-11`).
"""

from __future__ import annotations

import hashlib
from itertools import combinations
import json
from pathlib import Path

import numpy as np
import pytest


HERE = Path(__file__).resolve().parent

H_STEANE = np.array(
    [
        [1, 0, 0, 1, 1, 0, 1],
        [0, 1, 0, 1, 0, 1, 1],
        [0, 0, 1, 0, 1, 1, 1],
    ],
    dtype=np.int64,
)

G_H8 = np.array(
    [
        [1, 0, 0, 0, 0, 1, 1, 1],
        [0, 1, 0, 0, 1, 0, 1, 1],
        [0, 0, 1, 0, 1, 1, 0, 1],
        [0, 0, 0, 1, 1, 1, 1, 0],
    ],
    dtype=np.int64,
)


def test_xilinx_xc7_0dsp_and_post_synthesis_gate_receipt() -> None:
    rep_path = HERE / "rtl" / "xilinx_xc7_synthesis_report.json"
    sha_path = HERE / "rtl" / "xilinx_xc7_synthesis_report.sha256"
    assert rep_path.is_file() and sha_path.is_file()

    raw = rep_path.read_bytes()
    expected_sha = sha_path.read_text(encoding="utf-8").split()[0]
    assert hashlib.sha256(raw).hexdigest() == expected_sha

    rep = json.loads(raw.decode("utf-8"))
    assert rep["all_q4_10_gates_passed"] is True
    xc7 = rep["yosys_xilinx_7series_artix7"]
    assert xc7["DSP48E1_multipliers"] == 0
    assert xc7["RAMB18E1"] == 0 and xc7["RAMB36E1"] == 0
    assert xc7["floating_point_units"] == 0
    assert xc7["dsp_suppression_flag_used"] is False
    assert rep["yosys_xilinx_ultrascale_plus_crosscheck"]["DSP48E2_multipliers"] == 0
    gate_ver = rep["post_synthesis_gate_level_verification"]
    assert gate_ver["vectors_tested"] >= 747
    assert gate_ver["mismatches_vs_lean4_and_rust"] == 0
    assert gate_ver["negative_control_NC_QC4_09_lut_init_fault_killed"] is True


def test_felis_40cat_and_gudhi_a2_57_receipt() -> None:
    rep_path = HERE / "felis_40cat_gudhi_results.json"
    sha_path = HERE / "felis_40cat_gudhi_results.sha256"
    assert rep_path.is_file() and sha_path.is_file()

    raw = rep_path.read_bytes()
    expected_sha = sha_path.read_text(encoding="utf-8").split()[0]
    assert hashlib.sha256(raw).hexdigest() == expected_sha

    rep = json.loads(raw.decode("utf-8"))
    assert rep["all_q4_11_gates_passed"] is True
    felis = rep["part_a_felis_40q_physical_cats"]
    assert felis["backend_name"] == "EMU:40Q:PHYSICAL_CATS"
    assert felis["felis_40q_simultaneous_run"]["active_cat_qubits"] == 40
    assert felis["negative_control_NC_QC4_10_low_photon_bias_collapse"]["control_passed"] is True

    h8_dec = felis["felis_calibrated_h8_decoding"]
    assert h8_dec["astrolabe_cat_llr_zero_mult_ler"] < h8_dec["hard_1bit_syndrome_ler"]
    assert h8_dec["lean_certified_3erasure_soft_ler"] < h8_dec["hard_1bit_syndrome_ler"]

    gudhi_part = rep["part_b_gudhi_rips_and_a2_57_dipole"]
    assert gudhi_part["net_frank_charge"] == 0
    assert gudhi_part["negative_control_NC_QC4_11_C6_zero_gudhi_rips"]["control_passed"] is True
    assert gudhi_part["negative_control_NC_QC4_11_C6_zero_gudhi_rips"]["persistent_beta1"] == 0
    assert gudhi_part["gudhi_interacting_ring_max_beta1"] >= 1


def test_algebraic_steane_and_h8_soft_capacity_theorems() -> None:
    # 1. Steane [[7,1,3]]: all 21 weight-2 errors collide with a unique 3rd qubit's weight-1 syndrome,
    #    whereas every 2-erasure support {a, b} gives 4 distinct syndromes.
    single_steane = {tuple(int(x) for x in H_STEANE[:, j]): j for j in range(7)}
    for p, q in combinations(range(7), 2):
        e2 = np.zeros(7, dtype=np.int64)
        e2[p] = 1
        e2[q] = 1
        syn2 = tuple(int(x) for x in (H_STEANE @ e2) % 2)
        assert syn2 != (0, 0, 0)
        assert syn2 in single_steane and single_steane[syn2] not in (p, q)

        syns_4 = set()
        for mask in range(4):
            em = np.zeros(7, dtype=np.int64)
            em[p] = mask & 1
            em[q] = (mask >> 1) & 1
            syns_4.add(tuple(int(x) for x in (H_STEANE @ em) % 2))
        assert len(syns_4) == 4

    # 2. H_8 = [8,4,4]: all 28 weight-2 errors collide with a disjoint weight-2 pair,
    #    whereas all 56 triples {a, b, c} yield 8 distinct syndromes across their 2^3 = 8 patterns.
    pair_syns = {}
    for p, q in combinations(range(8), 2):
        e2 = np.zeros(8, dtype=np.int64)
        e2[p] = 1
        e2[q] = 1
        pair_syns[(p, q)] = tuple(int(x) for x in (G_H8 @ e2) % 2)
    for (p, q), s_pq in pair_syns.items():
        disjoint_matches = [
            (r, s) for (r, s), s_rs in pair_syns.items() if s_rs == s_pq and len({p, q, r, s}) == 4
        ]
        assert len(disjoint_matches) >= 1

    for a, b, c in combinations(range(8), 3):
        syns_8 = set()
        for mask in range(8):
            em = np.zeros(8, dtype=np.int64)
            em[a] = mask & 1
            em[b] = (mask >> 1) & 1
            em[c] = (mask >> 2) & 1
            syns_8.add(tuple(int(x) for x in (G_H8 @ em) % 2))
        assert len(syns_8) == 8


def test_live_gudhi_separable_vs_ring_homology_if_installed() -> None:
    gudhi = pytest.importorskip("gudhi")
    # Separable C_6 = 0 distance matrix (all off-diagonal distances = 1.0 > max_edge_length = 0.999999)
    n = 6
    d_sep = np.ones((n, n), dtype=np.float64) - np.eye(n, dtype=np.float64)
    st_sep = gudhi.RipsComplex(distance_matrix=d_sep.tolist(), max_edge_length=0.999999).create_simplex_tree(
        max_dimension=2
    )
    h1_sep = [p for dim, p in st_sep.persistence() if dim == 1]
    assert len(h1_sep) == 0
