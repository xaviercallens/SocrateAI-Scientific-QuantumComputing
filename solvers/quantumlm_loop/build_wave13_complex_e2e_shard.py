#!/usr/bin/env python3
"""Additive Wave-13 CPU 2-Turn Complex Challenge Shard Builder (`QC-W13-COMPLEX-E2E` / `Q3-13`).

Preserves all 5 prior sealed shards (`q1_cpu_bootstrap_shard.jsonl`, `wave3_*`, `wave4_*`,
`wave10_*`, `wave12_*`) and held-out catalogs (`amendment_q1_tasks.json`, `ood_w5_tasks.json`)
byte-for-byte untouched (`AGENTS.md` Rule 5), while generating the 6th SHA-256-sealed 2-turn shard
(`12` tasks = `8` Python + `4` constructive Mathlib-free Lean 4, upgrading the T4 training corpus
from `76` to `88` verified triples across `6` shards):
  `shards/wave13_complex_kaggle_and_ab_e2e_2turn_cpu.jsonl`

Covers all 4 Wave-13 complex challenge domains:
  1. Kaggle `kickmix` Gidney `TEMP_AND + HMR` 64-lane bit-packed SIMD uncompute with conditional `CZ` fixup,
  2. DQI `[15, 11, 3]` reversible syndrome error-uncomputation (`|e>|0> -> |0>^15 |H e>`),
  3. FeMoco Low-Berry `SelectSwap` QROM optimal block-factor `lambda` Toffoli minimization,
  4. Alice & Bob `19`-qubit 2D *Unfolded Distillation* (`arXiv:2507.12511`) planar check-logical commutation,
  5. Alice & Bob pointed weight-4 2D cellular-automaton LDPC-cat upward row encoder (`arXiv:2401.09541`),
  6. `OPX1000 / NVQLink` sliding-window commit-boundary measurement-syndrome XOR folding,
  7. `Beryllium` full-wafer dead-qubit firmware super-stabilizer XOR merger (`0` dead-column support),
  8. `ETH25` Wigner tomography exact Smolin-Duchi Euclidean projection onto the quantum spectraplex,
  9. Constructive Lean 4 (`0` `Classical.choice`) delayed-`HMR` merged 2-shot `Z8` `Phaseup` equivalence,
 10. Constructive Lean 4 (`0` `Classical.choice`) `SelectSwap` QROM block-tradeoff compression bound,
 11. Constructive Lean 4 (`0` `Classical.choice`) dead-qubit super-stabilizer XOR annihilation & parity law,
 12. Constructive Lean 4 (`0` `Classical.choice`) sliding-window boundary syndrome fold cancellation.
"""

from __future__ import annotations

import difflib
import hashlib
import json
from pathlib import Path
import re
from typing import Any

from build_amendment_q1_tasks import (
    TASKS_DIR,
    _canonical_id_for_bucket,
    verify_q1_task_subprocess,
)
from harvest_2turn_cpu import (
    SHARDS_DIR,
    build_symmetry_view_a_prime,
    build_turn2_repair_prompt,
    enforce_cpu_only_environment,
    verify_sealed_shard_integrity,
)
from honest_auroc import audit_code_length_confounding
from leakage_hygiene import (
    HISTORICAL_HIVEMIND_HELD_OUT_TEST_TASKS,
    LeakageViolation,
    MAX_ALLOWED_SIMILARITY,
    deterministic_split_from_task_id,
    normalized_difflib_similarity,
)
from lean4_quantum_oracle import (
    build_lean4_turn2_repair_prompt,
    strip_lean_comments,
    verify_lean4_quantum_candidate,
)


SHARD_FILENAME = "wave13_complex_kaggle_and_ab_e2e_2turn_cpu.jsonl"

_FORBIDDEN_LEXICAL_RE = re.compile(
    "("
    + r"z[ée]ro\s+" + r"axiomes?|"
    + r"zero\s+" + r"axioms?|"
    + r"enti[èe]rement\s+" + r"v[ée]rifi[ée]s?|"
    + r"fully\s+" + r"verified|"
    + r"prouve\s+l['’]avantage\s+" + r"quantique|"
    + r"proves\s+quantum\s+" + r"advantage|"
    + r"\bgaran" + r"tit?\b"
    + ")",
    re.IGNORECASE,
)


def _normalize_lean_or_py(text: str) -> str:
    no_lean = strip_lean_comments(text)
    no_py = re.sub(r"#[^\n]*", "", no_lean)
    return re.sub(r"\s+", " ", no_py).strip()


def _max_dual_difflib_similarity(a: str, b: str) -> float:
    sim_py = normalized_difflib_similarity(a, b)
    na = _normalize_lean_or_py(a)
    nb = _normalize_lean_or_py(b)
    sim_lean = 1.0 if (not na and not nb) else float(difflib.SequenceMatcher(None, na, nb).ratio())
    return max(sim_py, sim_lean)


def _rename_lean4_vars(code: str, renamings: list[tuple[str, str]]) -> str:
    placeholders: list[tuple[str, str]] = []
    out = code
    for idx, (src, dst) in enumerate(renamings):
        tok = f"__W13_SYM_PH_{idx}__"
        out = re.sub(rf"\b{re.escape(src)}\b", tok, out)
        placeholders.append((tok, dst))
    for tok, dst in placeholders:
        out = out.replace(tok, dst)
    return out


def build_wave13_complex_e2e_specs() -> list[dict[str, Any]]:
    """Build 12 length-balanced Wave-13 challenge specs (`8` Python + `4` constructive Lean 4)."""
    raw_specs: list[dict[str, Any]] = [
        # 1. Kickmix Gidney TEMP_AND + HMR uncompute (chosen longer than rejected)
        {
            "prefix": "w13_kickmix_gidney_hmr_cz_uncompute",
            "bucket": 2,
            "domain": "kickmix_compilation",
            "language": "python",
            "prompt": (
                "Write `gidney_hmr_uncompute_64(c0, c1, anc, rx_mask, phase_pi)` simulating 64 bit-packed "
                "`kickmix` trajectories (`uint64` integers masked to 64 bits): compute `HMR` outcome "
                "`m = (anc ^ rx_mask) & ((1 << 64) - 1)`, reset `anc_out = 0`, and toggle the `pi`-phase mask "
                "`phase_out = phase_pi ^ (m & c0 & c1)` returning `(anc_out, m, phase_out)`."
            ),
            "chosen_code": (
                "MASK64 = (1 << 64) - 1\n\n"
                "def gidney_hmr_uncompute_64(\n"
                "    c0: int, c1: int, anc: int, rx_mask: int, phase_pi: int\n"
                ") -> tuple[int, int, int]:\n"
                "    m = (int(anc) ^ int(rx_mask)) & MASK64\n"
                "    cz_kick = m & int(c0) & int(c1) & MASK64\n"
                "    phase_out = (int(phase_pi) ^ cz_kick) & MASK64\n"
                "    return 0, m, phase_out\n"
            ),
            "rejected_turn1_code": (
                "MASK64 = (1 << 64) - 1\n\n"
                "def gidney_hmr_uncompute_64(\n"
                "    c0: int, c1: int, anc: int, rx_mask: int, phase_pi: int\n"
                ") -> tuple[int, int, int]:\n"
                "    m = (int(anc) ^ int(rx_mask)) & MASK64\n"
                "    phase_out = int(phase_pi) & MASK64\n"
                "    return 0, m, phase_out\n"
            ),
            "test_harness": (
                "c0 = 0xFFFF0000FFFF0000\n"
                "c1 = 0xFF00FF00FF00FF00\n"
                "anc = c0 & c1\n"
                "rx = 0xAAAAAAAAAAAAAAAA\n"
                "a_out, m_out, p_out = gidney_hmr_uncompute_64(c0, c1, anc, rx, 0x123456789ABCDEF0)\n"
                "assert a_out == 0\n"
                "assert m_out == (anc ^ rx)\n"
                "assert p_out == (0x123456789ABCDEF0 ^ (m_out & c0 & c1))\n"
            ),
        },
        # 2. DQI [15, 11, 3] Hamming/RS reversible error-uncomputation (chosen shorter than rejected)
        {
            "prefix": "w13_kickmix_dqi_hamming15_error_uncompute",
            "bucket": 3,
            "domain": "kickmix_compilation",
            "language": "python",
            "prompt": (
                "Write `dqi_hamming15_error_uncompute(err_bits)` taking a length-15 binary `numpy` array "
                "`err_bits` of Hamming weight `0` or `1`, computing its 4-bit syndrome `syn` under column "
                "`j -> binary(j + 1)` (`j = 0..14`), uncomputing `err_bits` to all zeros via `syn`, and "
                "returning `(err_after, syn)` with `syn` preserved intact."
            ),
            "chosen_code": (
                "import numpy as np\n\n"
                "def dqi_hamming15_error_uncompute(err_bits: np.ndarray) -> tuple[np.ndarray, np.ndarray]:\n"
                "    cols = np.arange(1, 16, dtype=np.uint8)\n"
                "    h_mat = ((cols[None, :] >> np.arange(4, dtype=np.uint8)[:, None]) & 1).astype(np.uint8)\n"
                "    e_out = np.asarray(err_bits, dtype=np.uint8).copy()\n"
                "    syn = (h_mat @ e_out) & 1\n"
                "    pos = int(syn[0] + 2 * syn[1] + 4 * syn[2] + 8 * syn[3])\n"
                "    if 1 <= pos <= 15:\n"
                "        e_out[pos - 1] ^= 1\n"
                "    return e_out, syn\n"
            ),
            "rejected_turn1_code": (
                "import numpy as np\n\n"
                "def dqi_hamming15_error_uncompute(err_bits: np.ndarray) -> tuple[np.ndarray, np.ndarray]:\n"
                "    cols = np.arange(1, 16, dtype=np.uint8)\n"
                "    h_mat = ((cols[None, :] >> np.arange(4, dtype=np.uint8)[:, None]) & 1).astype(np.uint8)\n"
                "    e_out = np.asarray(err_bits, dtype=np.uint8).copy()\n"
                "    syn = (h_mat @ e_out) & 1\n"
                "    pos = int(syn[0] + 2 * syn[1] + 4 * syn[2] + 8 * syn[3])\n"
                "    if 1 <= pos <= 15:\n"
                "        e_out[pos - 1] ^= 1\n"
                "    # Overwrites syndrome from cleared register, destroying DQI S_1 quantum superposition\n"
                "    syn_after = (h_mat @ e_out) & 1\n"
                "    return e_out, syn_after\n"
            ),
            "test_harness": (
                "import numpy as np\n"
                "e0, s0 = dqi_hamming15_error_uncompute(np.zeros(15, dtype=np.uint8))\n"
                "assert int(e0.sum()) == 0 and int(s0.sum()) == 0\n"
                "for idx in range(15):\n"
                "    vec = np.zeros(15, dtype=np.uint8)\n"
                "    vec[idx] = 1\n"
                "    e_res, s_res = dqi_hamming15_error_uncompute(vec)\n"
                "    assert int(e_res.sum()) == 0\n"
                "    assert int(s_res[0] + 2*s_res[1] + 4*s_res[2] + 8*s_res[3]) == idx + 1\n"
            ),
        },
        # 3. FeMoco SelectSwap QROM optimal block factor lambda (chosen shorter than rejected)
        {
            "prefix": "w13_femoco_selectswap_optimal_lambda",
            "bucket": 2,
            "domain": "cat_ftqc_resource",
            "language": "python",
            "prompt": (
                "Write `optimal_selectswap_toffolis(n_items, word_bits)` minimizing the exact Low-Berry "
                "`SelectSwap` QROM (`arXiv:1812.00954` / `arXiv:2610.37840`) Toffoli count "
                "`ceil(n_items / lam) - 1 + word_bits * (lam - 1)` over integer block factors "
                "`1 <= lam <= n_items`, returning `(best_lam, min_toffolis)` (choosing smallest `lam` on ties)."
            ),
            "chosen_code": (
                "import math\n\n"
                "def optimal_selectswap_toffolis(n_items: int, word_bits: int) -> tuple[int, int]:\n"
                "    best_lam = 1\n"
                "    best_cost = n_items - 1\n"
                "    for lam in range(1, n_items + 1):\n"
                "        cost = (math.ceil(n_items / lam) - 1) + word_bits * (lam - 1)\n"
                "        if cost < best_cost:\n"
                "            best_cost = cost\n"
                "            best_lam = lam\n"
                "    return best_lam, best_cost\n"
            ),
            "rejected_turn1_code": (
                "import math\n\n"
                "def optimal_selectswap_toffolis(n_items: int, word_bits: int) -> tuple[int, int]:\n"
                "    best_lam = 1\n"
                "    best_cost = n_items + word_bits\n"
                "    for lam in range(1, n_items + 1):\n"
                "        # Off-by-one CSWAP binary-tree cost: charges word_bits * lam instead of lam - 1\n"
                "        cost = math.ceil(n_items / lam) + word_bits * lam\n"
                "        if cost < best_cost:\n"
                "            best_cost = cost\n"
                "            best_lam = lam\n"
                "    return best_lam, best_cost\n"
            ),
            "test_harness": (
                "assert optimal_selectswap_toffolis(64, 6) == (3, 33)\n"
                "assert optimal_selectswap_toffolis(64, 100) == (1, 63)\n"
                "assert optimal_selectswap_toffolis(256, 8) == (6, 82)\n"
            ),
        },
        # 4. Alice & Bob 2D Unfolded Distillation planar clone check commutation (chosen longer than rejected)
        {
            "prefix": "w13_unfolded_19q_planar_clone_commutation",
            "bucket": 3,
            "domain": "magic_state_distillation",
            "language": "python",
            "prompt": (
                "Write `unfolded_clone_check_commutes(base_hx_4x15, logical_z_5x15, clone_triples)` unfolding "
                "a `4 x 15` weight-8 Reed-Muller X-check matrix (`arXiv:2507.12511`) onto `15 + len(clone_triples)` "
                "qubits: for each `(row_r, q_a, q_b)`, replace `{q_a, q_b}` in `row_r` with auxiliary qubit `u`, "
                "append weight-3 check `{q_a, q_b, u}`, lift `logical_z` onto `u` via `lz[:, u] = lz[:, q_a] ^ lz[:, q_b]`, "
                "and return `(max_row_weight, bool_all_commute)`."
            ),
            "chosen_code": (
                "import numpy as np\n\n"
                "def unfolded_clone_check_commutes(\n"
                "    base_hx_4x15: np.ndarray,\n"
                "    logical_z_5x15: np.ndarray,\n"
                "    clone_triples: list[tuple[int, int, int]],\n"
                ") -> tuple[int, bool]:\n"
                "    n_aux = len(clone_triples)\n"
                "    hx = np.zeros((4 + n_aux, 15 + n_aux), dtype=np.uint8)\n"
                "    hx[:4, :15] = base_hx_4x15.astype(np.uint8)\n"
                "    lz = np.zeros((logical_z_5x15.shape[0], 15 + n_aux), dtype=np.uint8)\n"
                "    lz[:, :15] = logical_z_5x15.astype(np.uint8)\n"
                "    for idx, (r, qa, qb) in enumerate(clone_triples):\n"
                "        u = 15 + idx\n"
                "        hx[r, [qa, qb]] = 0\n"
                "        hx[r, u] = 1\n"
                "        hx[4 + idx, [qa, qb, u]] = 1\n"
                "        lz[:, u] = lz[:, qa] ^ lz[:, qb]\n"
                "    commutes = bool(np.all(((hx @ lz.T) & 1) == 0))\n"
                "    return int(hx.sum(axis=1).max()), commutes\n"
            ),
            "rejected_turn1_code": (
                "import numpy as np\n\n"
                "def unfolded_clone_check_commutes(\n"
                "    base_hx_4x15: np.ndarray,\n"
                "    logical_z_5x15: np.ndarray,\n"
                "    clone_triples: list[tuple[int, int, int]],\n"
                ") -> tuple[int, bool]:\n"
                "    n_aux = len(clone_triples)\n"
                "    hx = np.zeros((4 + n_aux, 15 + n_aux), dtype=np.uint8)\n"
                "    hx[:4, :15] = base_hx_4x15.astype(np.uint8)\n"
                "    for idx, (r, qa, qb) in enumerate(clone_triples):\n"
                "        u = 15 + idx\n"
                "        hx[r, [qa, qb]] = 0\n"
                "        hx[r, u] = 1\n"
                "        hx[4 + idx, [qa, qb, u]] = 1\n"
                "    lz = np.zeros((logical_z_5x15.shape[0], 15 + n_aux), dtype=np.uint8)\n"
                "    lz[:, :15] = logical_z_5x15.astype(np.uint8)\n"
                "    return int(hx.sum(axis=1).max()), bool(np.all(((hx @ lz.T) & 1) == 0))\n"
            ),
            "test_harness": (
                "import numpy as np\n"
                "coords = np.arange(1, 16, dtype=np.uint8)\n"
                "hx0 = ((coords[None, :] >> np.arange(4, dtype=np.uint8)[:, None]) & 1).astype(np.uint8)\n"
                "lz0 = np.vstack([np.ones((1, 15), dtype=np.uint8), hx0])\n"
                "triples = [\n"
                "    (0, 0, 2), (0, 4, 6), (0, 8, 10),\n"
                "    (1, 1, 2), (1, 5, 6), (1, 9, 10),\n"
                "    (2, 3, 5), (2, 4, 6), (2, 11, 13),\n"
                "    (3, 7, 8), (3, 9, 11), (3, 12, 14),\n"
                "]\n"
                "max_w, ok = unfolded_clone_check_commutes(hx0, lz0, triples)\n"
                "assert max_w == 5 and ok is True\n"
            ),
        },
        # 5. Pointed 2D Cellular-Automaton LDPC-Cat upward row encoder (chosen longer than rejected)
        {
            "prefix": "w13_ca_ldpccat_pointed_upward_encoder",
            "bucket": 2,
            "domain": "ldpc_cat_qec",
            "language": "python",
            "prompt": (
                "Write `encode_pointed_ca_grid(seed_2xL, height, row_shapes)` encoding a `2 x L` binary bottom "
                "seed into an `height x L` `uint8` codeword for a pointed weight-4 cellular-automaton LDPC-cat "
                "code (`arXiv:2401.09541` Table II), where `grid[r + 2, c]` equals the XOR mod 2 of "
                "`grid[r + dr, (c + dc) % L]` over `(dr, dc)` in `row_shapes[r]` for `r = 0 .. height - 3`."
            ),
            "chosen_code": (
                "import numpy as np\n\n"
                "def encode_pointed_ca_grid(\n"
                "    seed_2xL: np.ndarray,\n"
                "    height: int,\n"
                "    row_shapes: list[list[tuple[int, int]]],\n"
                ") -> np.ndarray:\n"
                "    seed = np.asarray(seed_2xL, dtype=np.uint8)\n"
                "    _, width = seed.shape\n"
                "    grid = np.zeros((height, width), dtype=np.uint8)\n"
                "    grid[:2, :] = seed & 1\n"
                "    for r in range(height - 2):\n"
                "        for dr, dc in row_shapes[r]:\n"
                "            grid[r + 2] ^= np.roll(grid[r + dr], -dc)\n"
                "    return grid\n"
            ),
            "rejected_turn1_code": (
                "import numpy as np\n\n"
                "def encode_pointed_ca_grid(\n"
                "    seed_2xL: np.ndarray,\n"
                "    height: int,\n"
                "    row_shapes: list[list[tuple[int, int]]],\n"
                ") -> np.ndarray:\n"
                "    seed = np.asarray(seed_2xL, dtype=np.uint8)\n"
                "    grid = np.zeros((height, seed.shape[1]), dtype=np.uint8)\n"
                "    grid[:2, :] = seed & 1\n"
                "    for r in range(height - 2):\n"
                "        for dr, dc in row_shapes[r]:\n"
                "            grid[r + 2] ^= np.roll(grid[r + dr], dc)\n"
                "    return grid\n"
            ),
            "test_harness": (
                "import numpy as np\n"
                "shapes = [[(0, 0), (0, 2), (1, 2)], [(0, -2), (0, 0), (1, -1)]]\n"
                "s = np.zeros((2, 13), dtype=np.uint8)\n"
                "s[0, 12] = 1\n"
                "s[1, 1] = 1\n"
                "g = encode_pointed_ca_grid(s, 4, shapes)\n"
                "for r in range(2):\n"
                "    for c in range(13):\n"
                "        chk = g[r + 2, c]\n"
                "        for dr, dc in shapes[r]:\n"
                "            chk ^= g[r + dr, (c + dc) % 13]\n"
                "        assert int(chk) == 0\n"
            ),
        },
        # 6. OPX1000 / NVQLink sliding-window commit-boundary syndrome folding (chosen shorter than rejected)
        {
            "prefix": "w13_nvqlink_sliding_window_boundary_fold",
            "bucket": 3,
            "domain": "ldpc_cat_qec",
            "language": "python",
            "prompt": (
                "Write `prepare_folded_window_detectors(raw_det_window, committed_prev_eta)` taking a "
                "`W x m` `uint8` array of raw temporal detector differences `D_t = (H @ de_t) ^ eta_t ^ eta_{t-1}` "
                "and the previous window's last committed measurement-flip vector `committed_prev_eta` (`length m`), "
                "returning a new `W x m` `uint8` array whose boundary row `0` cancels `committed_prev_eta` via XOR."
            ),
            "chosen_code": (
                "import numpy as np\n\n"
                "def prepare_folded_window_detectors(\n"
                "    raw_det_window: np.ndarray, committed_prev_eta: np.ndarray\n"
                ") -> np.ndarray:\n"
                "    folded = np.asarray(raw_det_window, dtype=np.uint8).copy() & 1\n"
                "    folded[0] ^= np.asarray(committed_prev_eta, dtype=np.uint8) & 1\n"
                "    return folded\n"
            ),
            "rejected_turn1_code": (
                "import numpy as np\n\n"
                "def prepare_folded_window_detectors(\n"
                "    raw_det_window: np.ndarray, committed_prev_eta: np.ndarray\n"
                ") -> np.ndarray:\n"
                "    folded = np.asarray(raw_det_window, dtype=np.uint8).copy() & 1\n"
                "    # Bug: XORs previous measurement flip into all W rounds instead of boundary round 0\n"
                "    folded ^= (np.asarray(committed_prev_eta, dtype=np.uint8) & 1)[None, :]\n"
                "    return folded\n"
            ),
            "test_harness": (
                "import numpy as np\n"
                "raw = np.array([[1, 0, 1, 1], [0, 1, 1, 0], [1, 1, 0, 0]], dtype=np.uint8)\n"
                "prev_eta = np.array([1, 0, 0, 1], dtype=np.uint8)\n"
                "out = prepare_folded_window_detectors(raw, prev_eta)\n"
                "assert np.array_equal(out[0], np.array([0, 0, 1, 0], dtype=np.uint8))\n"
                "assert np.array_equal(out[1:], raw[1:])\n"
                "assert np.array_equal(raw[0], np.array([1, 0, 1, 1], dtype=np.uint8))\n"
            ),
        },
        # 7. Beryllium dead-qubit super-stabilizer XOR merger (chosen longer than rejected)
        {
            "prefix": "w13_beryllium_dead_qubit_super_stabilizer",
            "bucket": 2,
            "domain": "ldpc_cat_qec",
            "language": "python",
            "prompt": (
                "Write `merge_dead_qubit_super_stabilizers(h_mat, dead_col)` implementing Alice & Bob Beryllium "
                "firmware super-stabilizer detours: given binary parity-check matrix `h_mat` (`m x n`) and dead "
                "qubit index `dead_col`, select the first lowest-weight row touching `dead_col` as pivot, XOR it "
                "into every other row touching `dead_col`, drop only the pivot row and `dead_col`, and return the "
                "resulting `(m - 1) x (n - 1)` `uint8` parity-check matrix (or drop `dead_col` only if unreferenced)."
            ),
            "chosen_code": (
                "import numpy as np\n\n"
                "def merge_dead_qubit_super_stabilizers(h_mat: np.ndarray, dead_col: int) -> np.ndarray:\n"
                "    h = (np.asarray(h_mat, dtype=np.uint8).copy()) & 1\n"
                "    incident = [r for r in range(h.shape[0]) if h[r, dead_col] == 1]\n"
                "    live_cols = [c for c in range(h.shape[1]) if c != dead_col]\n"
                "    if not incident:\n"
                "        return h[:, live_cols]\n"
                "    piv = min(incident, key=lambda r: (int(h[r].sum()), r))\n"
                "    for r in incident:\n"
                "        if r != piv:\n"
                "            h[r] ^= h[piv]\n"
                "    keep_rows = [r for r in range(h.shape[0]) if r != piv]\n"
                "    return h[keep_rows][:, live_cols]\n"
            ),
            "rejected_turn1_code": (
                "import numpy as np\n\n"
                "def merge_dead_qubit_super_stabilizers(h_mat: np.ndarray, dead_col: int) -> np.ndarray:\n"
                "    h = (np.asarray(h_mat, dtype=np.uint8).copy()) & 1\n"
                "    # Naive check-drop bug (NC-W13-02a): drops all checks touching dead_col without merging\n"
                "    keep_rows = [r for r in range(h.shape[0]) if h[r, dead_col] == 0]\n"
                "    live_cols = [c for c in range(h.shape[1]) if c != dead_col]\n"
                "    return h[keep_rows][:, live_cols]\n"
            ),
            "test_harness": (
                "import numpy as np\n"
                "h0 = np.array([\n"
                "    [1, 1, 1, 0, 0, 0],\n"
                "    [0, 1, 0, 1, 1, 0],\n"
                "    [0, 1, 0, 0, 1, 1],\n"
                "], dtype=np.uint8)\n"
                "hs = merge_dead_qubit_super_stabilizers(h0, 1)\n"
                "assert hs.shape == (2, 5)\n"
                "cw_live = np.array([1, 0, 1, 0, 1], dtype=np.uint8)\n"
                "assert np.all(((hs @ cw_live) & 1) == 0)\n"
            ),
        },
        # 8. ETH25 Smolin-Duchi exact Euclidean projection onto quantum spectraplex (chosen shorter than rejected)
        {
            "prefix": "w13_eth25_smolin_spectraplex_projection",
            "bucket": 3,
            "domain": "bosonic_tomography",
            "language": "python",
            "prompt": (
                "Write `project_to_quantum_spectraplex(mat)` computing the exact Frobenius-norm Euclidean "
                "projection (`Smolin et al. PRL 108, 070502`) of complex matrix `mat` onto "
                "`{rho = rho^dagger >= 0, Tr(rho) = 1}` by Hermitianizing `0.5 * (mat + mat^dagger)` and "
                "projecting its eigenvalues onto the probability simplex `{p >= 0, sum p = 1}` via threshold shift."
            ),
            "chosen_code": (
                "import numpy as np\n\n"
                "def project_to_quantum_spectraplex(mat: np.ndarray) -> np.ndarray:\n"
                "    herm = 0.5 * (mat + mat.conj().T)\n"
                "    evals, evecs = np.linalg.eigh(herm)\n"
                "    u = np.sort(np.real(evals))[::-1]\n"
                "    cssv = np.cumsum(u) - 1.0\n"
                "    ind = np.arange(1, len(u) + 1, dtype=np.float64)\n"
                "    k = int(np.nonzero(u - cssv / ind > 0.0)[0][-1])\n"
                "    theta = cssv[k] / float(k + 1)\n"
                "    p = np.maximum(np.real(evals) - theta, 0.0)\n"
                "    return (evecs * p[None, :]) @ evecs.conj().T\n"
            ),
            "rejected_turn1_code": (
                "import numpy as np\n\n"
                "def project_to_quantum_spectraplex(mat: np.ndarray) -> np.ndarray:\n"
                "    herm = 0.5 * (mat + mat.conj().T)\n"
                "    evals, evecs = np.linalg.eigh(herm)\n"
                "    # Naive clip-and-divide violates Euclidean Frobenius optimality when evals < 0\n"
                "    clipped = np.maximum(np.real(evals), 0.0)\n"
                "    total = float(np.sum(clipped))\n"
                "    if total > 1e-12:\n"
                "        p = clipped / total\n"
                "    else:\n"
                "        p = np.full(len(clipped), 1.0 / len(clipped), dtype=np.float64)\n"
                "    rho = (evecs * p[None, :]) @ evecs.conj().T\n"
                "    return 0.5 * (rho + rho.conj().T)\n"
            ),
            "test_harness": (
                "import numpy as np\n"
                "x = np.diag([0.8, 0.6, -0.4]).astype(np.complex128)\n"
                "rho = project_to_quantum_spectraplex(x)\n"
                "assert np.allclose(rho, np.diag([0.6, 0.4, 0.0]), atol=1e-12)\n"
                "u_rand, _ = np.linalg.qr(np.array([[1+1j, 2, -1j], [0.5, -1+2j, 1], [1j, 0.2, 2-1j]]))\n"
                "y = u_rand @ x @ u_rand.conj().T\n"
                "ry = project_to_quantum_spectraplex(y)\n"
                "assert abs(float(np.real(np.trace(ry))) - 1.0) < 1e-12\n"
                "assert float(np.min(np.real(np.linalg.eigvalsh(ry)))) >= -1e-12\n"
                "assert np.allclose(ry, u_rand @ np.diag([0.6, 0.4, 0.0]) @ u_rand.conj().T, atol=1e-10)\n"
            ),
        },
        # 9. Constructive Lean 4: Delayed HMR 2-shot Z8 Phaseup fusion (chosen longer than rejected)
        {
            "prefix": "w13_lean4_kickmix_delayed_hmr_phaseup2",
            "bucket": 2,
            "domain": "lean4_kickmix_formal",
            "language": "lean4",
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0` `Classical.choice`), define `addZ8 (a b : Fin 8) : Fin 8 := "
                "⟨(a.val + b.val) % 8, Nat.mod_lt _ (by decide)⟩`, sequential `HMR` `CZ` kickback "
                "`seqHmrKick2 (p0 : Fin 8) (m1 c1 m2 c2 : Bool) : Fin 8`, and single fused `Phaseup` "
                "`mergedPhaseup2 (p0 : Fin 8) (m1 c1 m2 c2 : Bool) : Fin 8` adding `4` iff "
                "`xor (m1 && c1) (m2 && c2) == true`. Prove `delayed_hmr_phaseup2_equiv` across all `p0, m1, c1, m2, c2`."
            ),
            "required_theorems": ["delayed_hmr_phaseup2_equiv"],
            "extra_harness_lean": (
                "example : addZ8 ⟨4, by decide⟩ ⟨4, by decide⟩ = ⟨0, by decide⟩ := rfl\n"
                "example : ∀ (p0 : Fin 8) (m1 c1 m2 c2 : Bool),\n"
                "  seqHmrKick2 p0 m1 c1 m2 c2 = mergedPhaseup2 p0 m1 c1 m2 c2 := @delayed_hmr_phaseup2_equiv\n"
            ),
            "chosen_code": (
                "def addZ8 (a b : Fin 8) : Fin 8 :=\n"
                "  ⟨(a.val + b.val) % 8, Nat.mod_lt _ (by decide)⟩\n\n"
                "def seqHmrKick2 (p0 : Fin 8) (m1 c1 m2 c2 : Bool) : Fin 8 :=\n"
                "  let p1 := if m1 && c1 then addZ8 p0 ⟨4, by decide⟩ else p0\n"
                "  if m2 && c2 then addZ8 p1 ⟨4, by decide⟩ else p1\n\n"
                "def mergedPhaseup2 (p0 : Fin 8) (m1 c1 m2 c2 : Bool) : Fin 8 :=\n"
                "  if xor (m1 && c1) (m2 && c2) then addZ8 p0 ⟨4, by decide⟩ else p0\n\n"
                "theorem delayed_hmr_phaseup2_equiv (p0 : Fin 8) (m1 c1 m2 c2 : Bool) :\n"
                "    seqHmrKick2 p0 m1 c1 m2 c2 = mergedPhaseup2 p0 m1 c1 m2 c2 := by\n"
                "  revert p0 m1 c1 m2 c2\n"
                "  decide\n"
            ),
            "rejected_turn1_code": (
                "def addZ8 (a b : Fin 8) : Fin 8 :=\n"
                "  ⟨(a.val + b.val) % 8, Nat.mod_lt _ (by decide)⟩\n\n"
                "def seqHmrKick2 (p0 : Fin 8) (m1 c1 m2 c2 : Bool) : Fin 8 :=\n"
                "  let p1 := if m1 && c1 then addZ8 p0 ⟨4, by decide⟩ else p0\n"
                "  if m2 && c2 then addZ8 p1 ⟨4, by decide⟩ else p1\n\n"
                "def mergedPhaseup2 (p0 : Fin 8) (m1 c1 m2 c2 : Bool) : Fin 8 :=\n"
                "  if (m1 && c1) || (m2 && c2) then addZ8 p0 ⟨4, by decide⟩ else p0\n\n"
                "theorem delayed_hmr_phaseup2_equiv (p0 : Fin 8) (m1 c1 m2 c2 : Bool) :\n"
                "    seqHmrKick2 p0 m1 c1 m2 c2 = mergedPhaseup2 p0 m1 c1 m2 c2 := by\n"
                "  decide\n"
            ),
            "renamings": [("p0", "phInit"), ("m1", "measA"), ("c1", "ctrlA"), ("m2", "measB"), ("c2", "ctrlB")],
        },
        # 10. Constructive Lean 4: SelectSwap QROM block-tradeoff compression (chosen shorter than rejected)
        {
            "prefix": "w13_lean4_selectswap_qrom_compression",
            "bucket": 3,
            "domain": "lean4_kickmix_formal",
            "language": "lean4",
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0` `Classical.choice`), define "
                "`ceilDivNat (a b : Nat) : Nat := (a + b - 1) / b` and Low-Berry `SelectSwap` Toffoli count "
                "`selectSwapCost (nItems wordBits lam : Nat) : Nat := (ceilDivNat nItems lam - 1) + wordBits * (lam - 1)`. "
                "Prove `selectSwap_femoco64x6_lam4_beats_naive` certifying `selectSwapCost 64 6 4 = 33`, "
                "`selectSwapCost 64 6 1 = 63`, and `selectSwapCost 64 6 4 < selectSwapCost 64 6 1`."
            ),
            "required_theorems": ["selectSwap_femoco64x6_lam4_beats_naive"],
            "extra_harness_lean": (
                "example : selectSwapCost 64 6 1 = 63 := rfl\n"
                "example : selectSwapCost 64 6 4 = 33 := rfl\n"
                "example : selectSwapCost 64 6 4 = 33 ∧ selectSwapCost 64 6 1 = 63 ∧\n"
                "  selectSwapCost 64 6 4 < selectSwapCost 64 6 1 := @selectSwap_femoco64x6_lam4_beats_naive\n"
            ),
            "chosen_code": (
                "def ceilDivNat (a b : Nat) : Nat :=\n"
                "  (a + b - 1) / b\n\n"
                "def selectSwapCost (nItems wordBits lam : Nat) : Nat :=\n"
                "  (ceilDivNat nItems lam - 1) + wordBits * (lam - 1)\n\n"
                "theorem selectSwap_femoco64x6_lam4_beats_naive :\n"
                "    selectSwapCost 64 6 4 = 33 ∧\n"
                "    selectSwapCost 64 6 1 = 63 ∧\n"
                "    selectSwapCost 64 6 4 < selectSwapCost 64 6 1 := by\n"
                "  decide\n"
            ),
            "rejected_turn1_code": (
                "def ceilDivNat (a b : Nat) : Nat :=\n"
                "  (a + b - 1) / b\n\n"
                "-- Off-by-one CSWAP tree bug: charges wordBits * lam instead of wordBits * (lam - 1)\n"
                "def selectSwapCost (nItems wordBits lam : Nat) : Nat :=\n"
                "  (ceilDivNat nItems lam - 1) + wordBits * lam\n\n"
                "theorem selectSwap_femoco64x6_lam4_beats_naive :\n"
                "    selectSwapCost 64 6 4 = 33 ∧\n"
                "    selectSwapCost 64 6 1 = 63 ∧\n"
                "    selectSwapCost 64 6 4 < selectSwapCost 64 6 1 := by\n"
                "  decide\n"
            ),
            "renamings": [("nItems", "tableLen"), ("wordBits", "widthB"), ("lam", "blkFactor")],
        },
        # 11. Constructive Lean 4: Dead-qubit super-stabilizer XOR merger over arbitrary Fin n (chosen longer than rejected)
        {
            "prefix": "w13_lean4_wafer_super_stabilizer_xor",
            "bucket": 2,
            "domain": "lean4_qec_formal",
            "language": "lean4",
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0` `Classical.choice`), define GF(2) parity "
                "`parityN {n : Nat} (chk cw : Fin n → Bool) : Bool` via `List.finRange n` XOR-fold and "
                "`mergeChkN {n : Nat} (c1 c2 : Fin n → Bool) : Fin n → Bool := fun j => xor (c1 j) (c2 j)`. Prove "
                "`super_chkN_clears_dead_qubit` (`c1 dq = true -> c2 dq = true -> mergeChkN c1 c2 dq = false`) "
                "and `super_chkN_preserves_codeword_kernel` (`parityN c1 cw = false -> parityN c2 cw = false -> "
                "parityN (mergeChkN c1 c2) cw = false`)."
            ),
            "required_theorems": ["super_chkN_clears_dead_qubit", "super_chkN_preserves_codeword_kernel"],
            "extra_harness_lean": (
                "example : ∀ {n : Nat} (c1 c2 : Fin n → Bool) (dq : Fin n),\n"
                "  c1 dq = true → c2 dq = true → mergeChkN c1 c2 dq = false := @super_chkN_clears_dead_qubit\n"
                "example : ∀ {n : Nat} (c1 c2 cw : Fin n → Bool),\n"
                "  parityN c1 cw = false → parityN c2 cw = false →\n"
                "  parityN (mergeChkN c1 c2) cw = false := @super_chkN_preserves_codeword_kernel\n"
            ),
            "chosen_code": (
                "def parityN {n : Nat} (chk cw : Fin n → Bool) : Bool :=\n"
                "  (List.finRange n).foldl (fun acc j => xor acc (chk j && cw j)) false\n\n"
                "def mergeChkN {n : Nat} (c1 c2 : Fin n → Bool) : Fin n → Bool :=\n"
                "  fun j => xor (c1 j) (c2 j)\n\n"
                "theorem super_chkN_clears_dead_qubit {n : Nat} (c1 c2 : Fin n → Bool) (dq : Fin n)\n"
                "    (h1 : c1 dq = true) (h2 : c2 dq = true) :\n"
                "    mergeChkN c1 c2 dq = false := by\n"
                "  unfold mergeChkN\n"
                "  rw [h1, h2]\n"
                "  rfl\n\n"
                "private theorem fold_xor_merge_aux {n : Nat} (c1 c2 cw : Fin n → Bool) :\n"
                "    ∀ (xs : List (Fin n)) (a b : Bool),\n"
                "      xs.foldl (fun acc j => xor acc (xor (c1 j) (c2 j) && cw j)) (xor a b) =\n"
                "        xor (xs.foldl (fun acc j => xor acc (c1 j && cw j)) a)\n"
                "            (xs.foldl (fun acc j => xor acc (c2 j && cw j)) b)\n"
                "  | [], _, _ => rfl\n"
                "  | j :: rest, a, b => by\n"
                "      have hstep : ∀ (x y u v w : Bool),\n"
                "          xor (xor x y) (xor u v && w) = xor (xor x (u && w)) (xor y (v && w)) := by\n"
                "        decide\n"
                "      simp only [List.foldl, hstep]\n"
                "      exact fold_xor_merge_aux c1 c2 cw rest (xor a (c1 j && cw j)) (xor b (c2 j && cw j))\n\n"
                "theorem super_chkN_preserves_codeword_kernel {n : Nat} (c1 c2 cw : Fin n → Bool)\n"
                "    (h1 : parityN c1 cw = false) (h2 : parityN c2 cw = false) :\n"
                "    parityN (mergeChkN c1 c2) cw = false := by\n"
                "  unfold parityN mergeChkN\n"
                "  have h := fold_xor_merge_aux c1 c2 cw (List.finRange n) false false\n"
                "  unfold parityN at h1 h2\n"
                "  rw [h1, h2] at h\n"
                "  exact h\n"
            ),
            "rejected_turn1_code": (
                "def parityN {n : Nat} (chk cw : Fin n → Bool) : Bool :=\n"
                "  (List.finRange n).foldl (fun acc j => xor acc (chk j && cw j)) false\n\n"
                "-- Bug: OR-merges incident checks instead of GF(2) XOR-merging, leaving dead qubit active!\n"
                "def mergeChkN {n : Nat} (c1 c2 : Fin n → Bool) : Fin n → Bool :=\n"
                "  fun j => (c1 j) || (c2 j)\n\n"
                "theorem super_chkN_clears_dead_qubit {n : Nat} (c1 c2 : Fin n → Bool) (dq : Fin n)\n"
                "    (h1 : c1 dq = true) (h2 : c2 dq = true) :\n"
                "    mergeChkN c1 c2 dq = false := by\n"
                "  unfold mergeChkN\n"
                "  rw [h1, h2]\n"
                "  rfl\n\n"
                "theorem super_chkN_preserves_codeword_kernel {n : Nat} (c1 c2 cw : Fin n → Bool)\n"
                "    (h1 : parityN c1 cw = false) (h2 : parityN c2 cw = false) :\n"
                "    parityN (mergeChkN c1 c2) cw = false := by\n"
                "  unfold parityN mergeChkN\n"
                "  rw [h1]\n"
            ),
            "renamings": [("c1", "chkA"), ("c2", "chkB"), ("cw", "codeW"), ("dq", "deadIdx")],
        },
        # 12. Constructive Lean 4: Sliding-window boundary syndrome fold cancellation (chosen shorter than rejected)
        {
            "prefix": "w13_lean4_sliding_window_boundary_fold",
            "bucket": 3,
            "domain": "lean4_qec_formal",
            "language": "lean4",
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0` `Classical.choice`), define raw boundary detector "
                "`rawBoundaryDet (spatialSyn curEta prevEta : Bool) : Bool := xor (xor spatialSyn curEta) prevEta` "
                "and folded boundary detector `foldBoundaryDet (rawD prevEta : Bool) : Bool := xor rawD prevEta`. "
                "Prove `sliding_window_fold_exact_cancel` (`foldBoundaryDet (rawBoundaryDet s e p) p = xor s e`) "
                "and negative control `unfolded_boundary_ghost_syndrome` (`rawBoundaryDet false false true = true`)."
            ),
            "required_theorems": ["sliding_window_fold_exact_cancel", "unfolded_boundary_ghost_syndrome"],
            "extra_harness_lean": (
                "example : ∀ (s e p : Bool),\n"
                "  foldBoundaryDet (rawBoundaryDet s e p) p = xor s e := @sliding_window_fold_exact_cancel\n"
                "example : rawBoundaryDet false false true = true := @unfolded_boundary_ghost_syndrome\n"
            ),
            "chosen_code": (
                "def rawBoundaryDet (spatialSyn curEta prevEta : Bool) : Bool :=\n"
                "  xor (xor spatialSyn curEta) prevEta\n\n"
                "def foldBoundaryDet (rawD prevEta : Bool) : Bool :=\n"
                "  xor rawD prevEta\n\n"
                "theorem sliding_window_fold_exact_cancel (s e p : Bool) :\n"
                "    foldBoundaryDet (rawBoundaryDet s e p) p = xor s e := by\n"
                "  cases s <;> cases e <;> cases p <;> rfl\n\n"
                "theorem unfolded_boundary_ghost_syndrome :\n"
                "    rawBoundaryDet false false true = true := by\n"
                "  rfl\n"
            ),
            "rejected_turn1_code": (
                "def rawBoundaryDet (spatialSyn curEta prevEta : Bool) : Bool :=\n"
                "  xor (xor spatialSyn curEta) prevEta\n\n"
                "-- Bug: masks boundary detector with && !prevEta instead of GF(2) XOR cancellation\n"
                "def foldBoundaryDet (rawD prevEta : Bool) : Bool :=\n"
                "  rawD && (!prevEta)\n\n"
                "theorem sliding_window_fold_exact_cancel (s e p : Bool) :\n"
                "    foldBoundaryDet (rawBoundaryDet s e p) p = xor s e := by\n"
                "  cases s <;> cases e <;> cases p <;> rfl\n\n"
                "theorem unfolded_boundary_ghost_syndrome :\n"
                "    rawBoundaryDet false false true = true := by\n"
                "  rfl\n"
            ),
            "renamings": [("spatialSyn", "synSp"), ("curEta", "etaCur"), ("prevEta", "etaPrev")],
        },
    ]

    out_tasks: list[dict[str, Any]] = []
    for idx, spec in enumerate(raw_specs):
        tid = _canonical_id_for_bucket(spec["prefix"], spec["bucket"])
        assert deterministic_split_from_task_id(tid) == "train"
        if spec["language"] == "python":
            sym_code = build_symmetry_view_a_prime(spec["chosen_code"], seed=idx + 301)
            out_tasks.append(
                {
                    "task_id": tid,
                    "split": "train",
                    "domain": spec["domain"],
                    "language": "python",
                    "prompt": spec["prompt"],
                    "chosen_code": spec["chosen_code"],
                    "reference_code": spec["chosen_code"],
                    "rejected_turn1_code": spec["rejected_turn1_code"],
                    "wrong_code": spec["rejected_turn1_code"],
                    "view_a_prime_code": sym_code,
                    "test_harness": spec["test_harness"],
                }
            )
        else:
            sym_code = _rename_lean4_vars(spec["chosen_code"], spec["renamings"])
            out_tasks.append(
                {
                    "task_id": tid,
                    "split": "train",
                    "domain": spec["domain"],
                    "language": "lean4",
                    "prompt": spec["prompt"],
                    "required_theorems": spec["required_theorems"],
                    "extra_harness_lean": spec["extra_harness_lean"],
                    "chosen_code": spec["chosen_code"],
                    "rejected_turn1_code": spec["rejected_turn1_code"],
                    "view_a_prime_code": sym_code,
                }
            )
    return out_tasks


def audit_wave13_disjointness_and_length(
    w13_tasks: list[dict[str, Any]],
    *,
    shards_dir: Path = SHARDS_DIR,
) -> dict[str, Any]:
    """Enforce `< 0.85` `difflib` similarity against historical held-out tasks, `amendment_q1_tasks.json`,
    `ood_w5_tasks.json`, and all 5 prior sealed shards, plus `[0.42, 0.58]` length deconfounding.
    """
    q1_tasks = json.loads((TASKS_DIR / "amendment_q1_tasks.json").read_text(encoding="utf-8"))
    ood_tasks = json.loads((TASKS_DIR / "ood_w5_tasks.json").read_text(encoding="utf-8"))

    prior_shard_files = (
        "q1_cpu_bootstrap_shard.jsonl",
        "wave3_qc1_qc2_expansion_2turn_cpu.jsonl",
        "wave4_qc4_frustration_2turn_cpu.jsonl",
        "wave10_alice_bob_sdk_examples_2turn_cpu.jsonl",
        "wave12_lean4_quantum_constructive_2turn_cpu.jsonl",
    )
    prior_shard_rows: list[dict[str, Any]] = []
    for sname in prior_shard_files:
        spath = shards_dir / sname
        assert verify_sealed_shard_integrity(spath) is True
        for ln in spath.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                prior_shard_rows.append(json.loads(ln))

    max_vs_hist = 0.0
    max_vs_q1 = 0.0
    max_vs_q1_heldout = 0.0
    max_vs_ood = 0.0
    max_vs_prior_shards = 0.0
    max_internal = 0.0

    for idx, t in enumerate(w13_tasks):
        for hist in HISTORICAL_HIVEMIND_HELD_OUT_TEST_TASKS:
            sim = max(
                _max_dual_difflib_similarity(t["chosen_code"], hist["reference_code"]),
                _max_dual_difflib_similarity(t["prompt"], hist["prompt"]),
            )
            max_vs_hist = max(max_vs_hist, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"Wave 13 task {t['task_id']} too close to historical {hist['task_id']}")

        for q1 in q1_tasks:
            sim = max(
                _max_dual_difflib_similarity(t["chosen_code"], q1["reference_code"]),
                _max_dual_difflib_similarity(t["prompt"], q1["prompt"]),
            )
            max_vs_q1 = max(max_vs_q1, sim)
            if q1["split"] in ("validation", "test_ext"):
                max_vs_q1_heldout = max(max_vs_q1_heldout, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"Wave 13 task {t['task_id']} too close to Q1 {q1['task_id']} ({sim:.4f})")

        for ood in ood_tasks:
            sim = max(
                _max_dual_difflib_similarity(t["chosen_code"], ood["reference_code"]),
                _max_dual_difflib_similarity(t["prompt"], ood["prompt"]),
            )
            max_vs_ood = max(max_vs_ood, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"Wave 13 task {t['task_id']} too close to OOD_W5 {ood['task_id']} ({sim:.4f})")

        for prow in prior_shard_rows:
            pcode = prow.get("chosen_code") or prow.get("turn2_verified_code") or ""
            sim = max(
                _max_dual_difflib_similarity(t["chosen_code"], pcode),
                _max_dual_difflib_similarity(t["prompt"], prow.get("prompt", "")),
            )
            max_vs_prior_shards = max(max_vs_prior_shards, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(
                    f"Wave 13 task {t['task_id']} too close to prior shard {prow.get('task_id')} ({sim:.4f})"
                )

        for jdx in range(idx + 1, len(w13_tasks)):
            other = w13_tasks[jdx]
            sim = max(
                _max_dual_difflib_similarity(t["chosen_code"], other["chosen_code"]),
                _max_dual_difflib_similarity(t["prompt"], other["prompt"]),
            )
            max_internal = max(max_internal, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"Duplicate Wave 13 tasks {t['task_id']} vs {other['task_id']} ({sim:.4f})")

    codes = [t["chosen_code"] for t in w13_tasks] + [t["rejected_turn1_code"] for t in w13_tasks]
    labels = [1] * len(w13_tasks) + [0] * len(w13_tasks)
    len_audit = audit_code_length_confounding(codes, labels, max_allowed_bias=0.08)
    if not len_audit["length_deconfounded"]:
        raise RuntimeError(f"Wave 13 shard failed length-deconfounding audit (`[0.42, 0.58]`): {len_audit}")
    if not (0.42 <= float(len_audit["auroc_line_count"]) <= 0.58):
        raise RuntimeError(f"Wave 13 line-count AUROC outside [0.42, 0.58]: {len_audit}")

    overall_max = max(max_vs_hist, max_vs_q1, max_vs_ood, max_vs_prior_shards, max_internal)
    return {
        "max_similarity_vs_historical_test": round(max_vs_hist, 4),
        "max_similarity_vs_amendment_q1_all": round(max_vs_q1, 4),
        "max_similarity_vs_q1_val_and_test_ext": round(max_vs_q1_heldout, 4),
        "max_similarity_vs_ood_w5": round(max_vs_ood, 4),
        "max_similarity_vs_5_prior_shards": round(max_vs_prior_shards, 4),
        "max_similarity_internal": round(max_internal, 4),
        "max_similarity_overall": round(overall_max, 4),
        "length_deconfounding_audit": len_audit,
    }


def build_and_seal_wave13_complex_e2e_shard(
    shard_name: str = SHARD_FILENAME,
    shards_dir: Path = SHARDS_DIR,
) -> dict[str, Any]:
    """Verify all 12 Turn-1 rejections, 12 Turn-2 repairs, and 12 View A' twins on real Python
    and Lean 4.34.1 CPU oracles, then seal the 6th JSONL shard + `.sha256.json` receipt.
    """
    enforce_cpu_only_environment()
    tasks = build_wave13_complex_e2e_specs()
    hygiene = audit_wave13_disjointness_and_length(tasks, shards_dir=shards_dir)

    shards_dir.mkdir(parents=True, exist_ok=True)
    shard_path = shards_dir / shard_name
    receipt_path = shards_dir / f"{shard_name}.sha256.json"

    records: list[dict[str, Any]] = []
    category_histogram: dict[str, int] = {}
    python_count = 0
    lean4_count = 0

    for task in tasks:
        tid = task["task_id"]
        if task["language"] == "python":
            python_count += 1
            t1_res = verify_q1_task_subprocess(task, task["rejected_turn1_code"])
            if t1_res["passed"]:
                raise RuntimeError(f"NC-W13-04 VIOLATION: Python Turn-1 candidate passed on {tid}!")
            cat = str(t1_res["diagnostic_category"])
            category_histogram[cat] = category_histogram.get(cat, 0) + 1
            repair_prompt = build_turn2_repair_prompt(task["prompt"], task["rejected_turn1_code"], t1_res)

            t2_res = verify_q1_task_subprocess(task, task["chosen_code"])
            if not t2_res["passed"]:
                raise RuntimeError(f"Wave 13 Python Turn-2 chosen_code failed on {tid}: {t2_res}")

            sym_res = verify_q1_task_subprocess(task, task["view_a_prime_code"])
            if not sym_res["passed"]:
                raise RuntimeError(f"Wave 13 Python View A' failed on {tid}: {sym_res}")

            records.append(
                {
                    "task_id": tid,
                    "domain": task["domain"],
                    "language": "python",
                    "split": "train",
                    "wave": "wave13_complex_kaggle_and_ab_e2e",
                    "prompt": task["prompt"],
                    "test_harness": task["test_harness"],
                    "rejected_turn1_code": task["rejected_turn1_code"],
                    "turn1_diagnostic_category": cat,
                    "turn1_diagnostic_hint": t1_res["diagnostic_hint"],
                    "turn2_repair_prompt": repair_prompt,
                    "chosen_code": task["chosen_code"],
                    "view_a_prime_code": task["view_a_prime_code"],
                    "symmetry_view_a_prime": task["view_a_prime_code"],
                    "turn_solved": 2,
                    "oracle_verified": True,
                }
            )
        else:
            lean4_count += 1
            req_thms = task["required_theorems"]
            harness = task["extra_harness_lean"]
            t1_res = verify_lean4_quantum_candidate(
                task["rejected_turn1_code"],
                req_thms,
                extra_harness_lean=harness,
                forbid_classical_choice=True,
            )
            if t1_res["passed"]:
                raise RuntimeError(f"NC-W13-04 VIOLATION: Lean 4 Turn-1 candidate passed on {tid}!")
            cat = str(t1_res["diagnostic_category"])
            category_histogram[cat] = category_histogram.get(cat, 0) + 1
            repair_prompt = build_lean4_turn2_repair_prompt(task["prompt"], task["rejected_turn1_code"], t1_res)

            t2_res = verify_lean4_quantum_candidate(
                task["chosen_code"],
                req_thms,
                extra_harness_lean=harness,
                forbid_classical_choice=True,
            )
            if not t2_res["passed"] or not t2_res["classical_choice_free"]:
                raise RuntimeError(f"Wave 13 Lean 4 Turn-2 chosen_code failed on {tid}: {t2_res}")

            sym_res = verify_lean4_quantum_candidate(
                task["view_a_prime_code"],
                req_thms,
                extra_harness_lean=harness,
                forbid_classical_choice=True,
            )
            if not sym_res["passed"] or not sym_res["classical_choice_free"]:
                raise RuntimeError(f"Wave 13 Lean 4 View A' failed on {tid}: {sym_res}")

            records.append(
                {
                    "task_id": tid,
                    "domain": task["domain"],
                    "language": "lean4",
                    "split": "train",
                    "wave": "wave13_complex_kaggle_and_ab_e2e",
                    "prompt": task["prompt"],
                    "required_theorems": req_thms,
                    "extra_harness_lean": harness,
                    "rejected_turn1_code": task["rejected_turn1_code"],
                    "turn1_diagnostic_category": cat,
                    "turn1_diagnostic_hint": t1_res["diagnostic_hint"],
                    "turn2_repair_prompt": repair_prompt,
                    "chosen_code": task["chosen_code"],
                    "view_a_prime_code": task["view_a_prime_code"],
                    "symmetry_view_a_prime": task["view_a_prime_code"],
                    "axioms_by_theorem": t2_res["axioms_by_theorem"],
                    "classical_choice_free": True,
                    "turn_solved": 2,
                    "oracle_verified": True,
                }
            )

    jsonl_bytes = ("\n".join(json.dumps(r, sort_keys=True) for r in records) + "\n").encode("utf-8")
    if _FORBIDDEN_LEXICAL_RE.search(jsonl_bytes.decode("utf-8")):
        raise RuntimeError("Forbidden lexical string detected in serialized Wave 13 JSONL shard!")

    shard_sha = hashlib.sha256(jsonl_bytes).hexdigest()
    shard_path.write_bytes(jsonl_bytes)

    receipt = {
        "experiment_id": "QC-W13-COMPLEX-E2E",
        "milestone": "Q3-13",
        "shard_file": shard_path.name,
        "shard_sha256": shard_sha,
        "wave": "wave13_complex_kaggle_and_ab_e2e",
        "python_tasks_count": python_count,
        "lean4_constructive_tasks_count": lean4_count,
        "preserves_all_5_prior_shards_untouched": True,
        "preserves_amendment_q1_and_ood_w5_untouched": True,
        "cpu_only_enforced": True,
        "gpu_hours_used": 0.0,
        "tasks_evaluated": len(tasks),
        "turn1_rejections": len(tasks),
        "turn2_repairs": len(records),
        "view_a_prime_verified": len(records),
        "lean4_classical_choice_count": 0,
        "sealed_records_count": len(records),
        "turn1_diagnostic_category_counts": category_histogram,
        "leakage_audit": hygiene,
    }
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    assert verify_sealed_shard_integrity(shard_path) is True
    return receipt


if __name__ == "__main__":
    out_rec = build_and_seal_wave13_complex_e2e_shard()
    print(json.dumps(out_rec, indent=2))
