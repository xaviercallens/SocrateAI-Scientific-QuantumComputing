#!/usr/bin/env python3
"""Additive Wave-12 CPU 2-Turn Constructive Lean 4 Quantum Shard Builder (`QC-W12-RTL-DISTILL-LEAN-ORACLE` / `Q3-12`).

Preserves all 4 prior sealed shards (`q1_cpu_bootstrap_shard.jsonl`, `wave3_*`, `wave4_*`, `wave10_*`)
and held-out catalogs (`amendment_q1_tasks.json`, `ood_w5_tasks.json`) byte-for-byte untouched
(`AGENTS.md` Rule 5), while generating a 16-task SHA-256-sealed constructive Lean 4 quantum 2-turn shard:
  `shards/wave12_lean4_quantum_constructive_2turn_cpu.jsonl`

All 16 tasks compile in standalone Mathlib-free Lean 4 (`v4.34.1`) with:
  - `0` `sorry`, `0` `admit`, `0` `native_decide`, `0` custom axioms, and `0` `Classical.choice`
    (every required theorem depends solely on a subset of `{"propext", "Quot.sound"}`),
  - `16/16` realistic Turn-1 failure modes (`NC-W12-03`) deterministically rejected by
    `lean4_quantum_oracle.py` with structured diagnostics,
  - `16/16` Turn-2 constructive proofs (`chosen_code`) AND `16/16` identifier-renamed symmetry
    twins (`view_a_prime_code`) accepted by `lean4_quantum_oracle.py` under exact
    `extra_harness_lean` type-signature and definitional checks,
  - strict length deconfounding (`AUROC(char_len), AUROC(line_count), AUROC(token_count) in [0.42, 0.58]`),
  - strict `< 0.85` `difflib.SequenceMatcher` similarity against all historical held-out tasks,
    `amendment_q1_tasks.json`, `ood_w5_tasks.json`, all 4 prior shards, and pairwise within Wave 12.
"""

from __future__ import annotations

import difflib
import hashlib
import json
from pathlib import Path
import re
from typing import Any

from build_amendment_q1_tasks import TASKS_DIR, _canonical_id_for_bucket
from harvest_2turn_cpu import (
    SHARDS_DIR,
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


SHARD_FILENAME = "wave12_lean4_quantum_constructive_2turn_cpu.jsonl"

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


def build_lean4_view_a_prime(code: str, renamings: list[tuple[str, str]]) -> str:
    """Apply collision-free identifier renaming on bound variables/hypotheses while preserving
    public top-level `def`, `structure`, `inductive`, and `theorem` identifiers.
    """
    placeholders: list[tuple[str, str]] = []
    out = code
    for idx, (src, dst) in enumerate(renamings):
        tok = f"__W12_SYM_PH_{idx}__"
        out_next = re.sub(rf"\b{re.escape(src)}\b", tok, out)
        placeholders.append((tok, dst))
        out = out_next
    for tok, dst in placeholders:
        out = out.replace(tok, dst)
    return out


def build_wave12_lean4_quantum_specs() -> list[dict[str, Any]]:
    """Construct the 16 self-contained constructive Lean 4 quantum computing task specifications."""
    raw_specs: list[dict[str, Any]] = [
        # 1. Cat-qubit Z-bias preservation under CZ symplectic conjugation
        {
            "prefix": "w12_lean4_cat_cz_zbias_symplectic",
            "bucket": 2,
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0` `Classical.choice`), define 2-qubit binary symplectic "
                "conjugation `czConj (p : Bool × Bool × Bool × Bool) : Bool × Bool × Bool × Bool` mapping "
                "`(x1, z1, x2, z2) ↦ (x1, xor z1 x2, x2, xor z2 x1)` and `isPureZ (p : Bool × Bool × Bool × Bool) : Bool` "
                "checking `(!p.1) && (!p.2.2.1)`. Prove `cz_symplectic_involution` and `cz_preserves_cat_z_bias`."
            ),
            "required_theorems": ["cz_symplectic_involution", "cz_preserves_cat_z_bias"],
            "extra_harness_lean": (
                "example : czConj (true, false, false, true) = (true, false, false, false) := rfl\n"
                "example : czConj (false, false, true, false) = (false, true, true, false) := rfl\n"
                "example : isPureZ (false, true, false, true) = true := rfl\n"
                "example : isPureZ (true, false, false, false) = false := rfl\n"
                "example : ∀ (x1 z1 x2 z2 : Bool),\n"
                "  czConj (czConj (x1, z1, x2, z2)) = (x1, z1, x2, z2) := @cz_symplectic_involution\n"
                "example : ∀ (z1 z2 : Bool),\n"
                "  czConj (false, z1, false, z2) = (false, z1, false, z2) ∧\n"
                "  isPureZ (czConj (false, z1, false, z2)) = true := @cz_preserves_cat_z_bias\n"
            ),
            "chosen_code": (
                "def czConj (p : Bool × Bool × Bool × Bool) : Bool × Bool × Bool × Bool :=\n"
                "  match p with\n"
                "  | (x1, z1, x2, z2) => (x1, xor z1 x2, x2, xor z2 x1)\n\n"
                "def isPureZ (p : Bool × Bool × Bool × Bool) : Bool :=\n"
                "  (!p.1) && (!p.2.2.1)\n\n"
                "theorem cz_symplectic_involution (x1 z1 x2 z2 : Bool) :\n"
                "    czConj (czConj (x1, z1, x2, z2)) = (x1, z1, x2, z2) := by\n"
                "  cases x1 <;> cases z1 <;> cases x2 <;> cases z2 <;> rfl\n\n"
                "theorem cz_preserves_cat_z_bias (z1 z2 : Bool) :\n"
                "    czConj (false, z1, false, z2) = (false, z1, false, z2) ∧\n"
                "    isPureZ (czConj (false, z1, false, z2)) = true := by\n"
                "  cases z1 <;> cases z2 <;> decide\n"
            ),
            "rejected_turn1_code": (
                "def czConj (p : Bool × Bool × Bool × Bool) : Bool × Bool × Bool × Bool :=\n"
                "  match p with\n"
                "  | (x1, z1, x2, z2) => (x1, z1 || x2, x2, z2 || x1)\n\n"
                "def isPureZ (p : Bool × Bool × Bool × Bool) : Bool :=\n"
                "  (!p.1) && (!p.2.2.1)\n\n"
                "theorem cz_symplectic_involution (x1 z1 x2 z2 : Bool) :\n"
                "    czConj (czConj (x1, z1, x2, z2)) = (x1, z1, x2, z2) := by\n"
                "  revert x1 z1 x2 z2\n"
                "  decide\n\n"
                "theorem cz_preserves_cat_z_bias (z1 z2 : Bool) :\n"
                "    czConj (false, z1, false, z2) = (false, z1, false, z2) ∧\n"
                "    isPureZ (czConj (false, z1, false, z2)) = true := by\n"
                "  cases z1 <;> cases z2 <;> decide\n"
            ),
            "renamings": [("x1", "bx1"), ("z1", "bz1"), ("x2", "bx2"), ("z2", "bz2")],
        },
        # 2. Transmon Hadamard Z -> X bias-breaking witness
        {
            "prefix": "w12_lean4_hadamard_breaks_cat_bias",
            "bucket": 3,
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0` `Classical.choice`), define 1-qubit symplectic Hadamard "
                "`hadamardSymp (p : Bool × Bool) : Bool × Bool := (p.2, p.1)` and `hasBitFlipX (p : Bool × Bool) : Bool := p.1`. "
                "Prove constructively `hadamard_symp_involution` and `hadamard_converts_z_to_x_bitflip` exhibiting a "
                "pure-Z input mapped to an X bit-flip."
            ),
            "required_theorems": ["hadamard_symp_involution", "hadamard_converts_z_to_x_bitflip"],
            "extra_harness_lean": (
                "example : hadamardSymp (false, true) = (true, false) := rfl\n"
                "example : hasBitFlipX (false, true) = false := rfl\n"
                "example : ∀ (x z : Bool), hadamardSymp (hadamardSymp (x, z)) = (x, z) := @hadamard_symp_involution\n"
                "example : hasBitFlipX (false, true) = false ∧\n"
                "  hasBitFlipX (hadamardSymp (false, true)) = true ∧\n"
                "  (∃ p : Bool × Bool, hasBitFlipX p = false ∧ hasBitFlipX (hadamardSymp p) = true) :=\n"
                "  @hadamard_converts_z_to_x_bitflip\n"
            ),
            "chosen_code": (
                "def hadamardSymp (p : Bool × Bool) : Bool × Bool :=\n"
                "  (p.2, p.1)\n\n"
                "def hasBitFlipX (p : Bool × Bool) : Bool :=\n"
                "  p.1\n\n"
                "theorem hadamard_symp_involution (x z : Bool) :\n"
                "    hadamardSymp (hadamardSymp (x, z)) = (x, z) := by\n"
                "  cases x <;> cases z <;> rfl\n\n"
                "theorem hadamard_converts_z_to_x_bitflip :\n"
                "    hasBitFlipX (false, true) = false ∧\n"
                "    hasBitFlipX (hadamardSymp (false, true)) = true ∧\n"
                "    (∃ p : Bool × Bool, hasBitFlipX p = false ∧ hasBitFlipX (hadamardSymp p) = true) :=\n"
                "  ⟨rfl, rfl, ⟨(false, true), rfl, rfl⟩⟩\n"
            ),
            "rejected_turn1_code": (
                "def hadamardSymp (p : Bool × Bool) : Bool × Bool :=\n"
                "  (p.2, p.1)\n\n"
                "def hasBitFlipX (p : Bool × Bool) : Bool :=\n"
                "  p.1\n\n"
                "theorem hadamard_symp_involution (x z : Bool) :\n"
                "    hadamardSymp (hadamardSymp (x, z)) = (x, z) := by\n"
                "  rcases Classical.em (x = true) with hx | hx\n"
                "  · subst hx; cases z <;> rfl\n"
                "  · cases x\n"
                "    · cases z <;> rfl\n"
                "    · contradiction\n\n"
                "theorem hadamard_converts_z_to_x_bitflip :\n"
                "    hasBitFlipX (false, true) = false ∧\n"
                "    hasBitFlipX (hadamardSymp (false, true)) = true ∧\n"
                "    (∃ p : Bool × Bool, hasBitFlipX p = false ∧ hasBitFlipX (hadamardSymp p) = true) :=\n"
                "  ⟨rfl, rfl, ⟨(false, true), rfl, rfl⟩⟩\n"
            ),
            "renamings": [("p", "pauliPair"), ("x", "xBit"), ("z", "zBit")],
        },
        # 3. DelayedMBU XOR phase-kick folding over 2 measurements
        {
            "prefix": "w12_lean4_delayed_mbu_xor_phase",
            "bucket": 2,
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0` `Classical.choice`), define `signBit (b : Bool) : Int := "
                "if b then -1 else 1` modeling an X-basis MBU phase kick `(-1)^b`. Prove `signBit_mul_eq_xor` and "
                "`delayed_mbu_two_meas_equiv` showing sequential immediate kicks `(x1 && m1)` and `(x2 && m2)` multiply "
                "to the single delayed XOR kick `signBit (xor (x1 && m1) (x2 && m2))`."
            ),
            "required_theorems": ["signBit_mul_eq_xor", "delayed_mbu_two_meas_equiv"],
            "extra_harness_lean": (
                "example : signBit false = 1 ∧ signBit true = -1 := ⟨rfl, rfl⟩\n"
                "example : ∀ (a b : Bool), signBit a * signBit b = signBit (xor a b) := @signBit_mul_eq_xor\n"
                "example : ∀ (x1 x2 m1 m2 : Bool),\n"
                "  signBit (x1 && m1) * signBit (x2 && m2) = signBit (xor (x1 && m1) (x2 && m2)) :=\n"
                "  @delayed_mbu_two_meas_equiv\n"
            ),
            "chosen_code": (
                "def signBit (b : Bool) : Int :=\n"
                "  if b then -1 else 1\n\n"
                "theorem signBit_mul_eq_xor (a b : Bool) :\n"
                "    signBit a * signBit b = signBit (xor a b) := by\n"
                "  cases a <;> cases b <;> rfl\n\n"
                "theorem delayed_mbu_two_meas_equiv (x1 x2 m1 m2 : Bool) :\n"
                "    signBit (x1 && m1) * signBit (x2 && m2) =\n"
                "    signBit (xor (x1 && m1) (x2 && m2)) :=\n"
                "  signBit_mul_eq_xor (x1 && m1) (x2 && m2)\n"
            ),
            "rejected_turn1_code": (
                "def signBit (b : Bool) : Int :=\n"
                "  if b then -1 else 1\n\n"
                "theorem signBit_mul_eq_xor (a b : Bool) :\n"
                "    signBit a * signBit b = signBit (xor a b) := by\n"
                "  cases a\n"
                "  · cases b <;> rfl\n\n"
                "theorem delayed_mbu_two_meas_equiv (x1 x2 m1 m2 : Bool) :\n"
                "    signBit (x1 && m1) * signBit (x2 && m2) =\n"
                "    signBit (xor (x1 && m1) (x2 && m2)) :=\n"
                "  signBit_mul_eq_xor (x1 && m1) (x2 && m2)\n"
            ),
            "renamings": [("a", "k1"), ("b", "k2"), ("x1", "q1"), ("x2", "q2"), ("m1", "meas1"), ("m2", "meas2")],
        },
        # 4. Boson 4 Z^2 = I noiseless vs (q - 2e)^2 < q^2 noisy retention inequality
        {
            "prefix": "w12_lean4_boson4_z2_noisy_retention",
            "bucket": 3,
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0` `Classical.choice`), model Boson 4 `P+ | Z^2 | Mx` "
                "characterization: prove `boson4_noiseless_z2_cancel` that two ideal `±1` Z-phase kicks square to `+1`, "
                "and `boson4_noisy_z2_strict_decay` that for `q e : Nat` with `0 < e` and `2 * e < q`, physical "
                "2-gate retention `(q - 2 * e) * (q - 2 * e)` is strictly smaller than folded noiseless `q * q`."
            ),
            "required_theorems": ["boson4_noiseless_z2_cancel", "boson4_noisy_z2_strict_decay"],
            "extra_harness_lean": (
                "example : ∀ (kick : Bool),\n"
                "  (if kick then (-1 : Int) else 1) * (if kick then (-1 : Int) else 1) = 1 :=\n"
                "  @boson4_noiseless_z2_cancel\n"
                "example : ∀ (q e : Nat), 0 < e → 2 * e < q →\n"
                "  (q - 2 * e) * (q - 2 * e) < q * q := @boson4_noisy_z2_strict_decay\n"
            ),
            "chosen_code": (
                "theorem boson4_noiseless_z2_cancel (kick : Bool) :\n"
                "    (if kick then (-1 : Int) else 1) * (if kick then (-1 : Int) else 1) = 1 := by\n"
                "  cases kick <;> rfl\n\n"
                "theorem boson4_noisy_z2_strict_decay (q e : Nat) (he : 0 < e) (hsub : 2 * e < q) :\n"
                "    (q - 2 * e) * (q - 2 * e) < q * q := by\n"
                "  have hlt : q - 2 * e < q := by omega\n"
                "  have hpos : 0 < q := by omega\n"
                "  have hstep1 : (q - 2 * e) * (q - 2 * e) ≤ (q - 2 * e) * q :=\n"
                "    Nat.mul_le_mul_left (q - 2 * e) (Nat.le_of_lt hlt)\n"
                "  have hstep2 : (q - 2 * e) * q < q * q :=\n"
                "    Nat.mul_lt_mul_of_pos_right hlt hpos\n"
                "  exact Nat.lt_of_le_of_lt hstep1 hstep2\n"
            ),
            "rejected_turn1_code": (
                "theorem boson4_noiseless_z2_cancel (kick : Bool) :\n"
                "    (if kick then (-1 : Int) else 1) * (if kick then (-1 : Int) else 1) = 1 := by\n"
                "  cases kick <;> rfl\n\n"
                "theorem boson4_noisy_z2_strict_decay (q e : Nat) (he : 0 < e) (hsub : 2 * e < q) :\n"
                "    (q - 2 * e) * (q - 2 * e) < q * q := by\n"
                "  have hlt : q - 2 * e < q := by omega\n"
                "  have hpos : 0 < q - 2 * e := by omega\n"
                "  have htwo : 2 ≤ 2 * e := by omega\n"
                "  have hq3 : 3 ≤ q := by omega\n"
                "  have hweak : (q - 2 * e) * (q - 2 * e) ≤ (q - 2 * e) * q :=\n"
                "    Nat.mul_le_mul_left (q - 2 * e) (Nat.le_of_lt hlt)\n"
                "  omega\n"
            ),
            "renamings": [
                ("kick", "flipFlag"),
                ("q", "denomQ"),
                ("e", "errNum"),
                ("he", "hErrPos"),
                ("hsub", "hBelowHalf"),
            ],
        },
        # 5. Gouzien arXiv:2302.06639 9*n + w_e + 4 secp256k1 (2326) & strict bit-length monotonicity
        {
            "prefix": "w12_lean4_gouzien_secp256k1_qubits",
            "bucket": 2,
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0` `Classical.choice`), define Gouzien et al. (`arXiv:2302.06639` "
                "App. C.10) windowed elliptic-curve logical qubit formula `gouzienEllipticQubits (n w_e : Nat) : Nat := "
                "9 * n + w_e + 4`. Prove `gouzien_secp256k1_exact` (`n = 256, w_e = 18 -> 2326`) and "
                "`gouzien_qubits_strict_mono_bits` (`n1 < n2 -> gouzienEllipticQubits n1 w_e + 9 ≤ gouzienEllipticQubits n2 w_e`)."
            ),
            "required_theorems": ["gouzien_secp256k1_exact", "gouzien_qubits_strict_mono_bits"],
            "extra_harness_lean": (
                "example : gouzienEllipticQubits 1 1 = 14 := rfl\n"
                "example : gouzienEllipticQubits 384 20 = 3480 := rfl\n"
                "example : gouzienEllipticQubits 256 18 = 2326 := @gouzien_secp256k1_exact\n"
                "example : ∀ (n1 n2 w_e : Nat), n1 < n2 →\n"
                "  gouzienEllipticQubits n1 w_e + 9 ≤ gouzienEllipticQubits n2 w_e :=\n"
                "  @gouzien_qubits_strict_mono_bits\n"
            ),
            "chosen_code": (
                "def gouzienEllipticQubits (n w_e : Nat) : Nat :=\n"
                "  9 * n + w_e + 4\n\n"
                "theorem gouzien_secp256k1_exact :\n"
                "    gouzienEllipticQubits 256 18 = 2326 := by\n"
                "  decide\n\n"
                "theorem gouzien_qubits_strict_mono_bits (n1 n2 w_e : Nat) (h : n1 < n2) :\n"
                "    gouzienEllipticQubits n1 w_e + 9 ≤ gouzienEllipticQubits n2 w_e := by\n"
                "  unfold gouzienEllipticQubits\n"
                "  omega\n"
            ),
            "rejected_turn1_code": (
                "def gouzienEllipticQubits (n w_e : Nat) : Nat :=\n"
                "  9 * n + w_e + 10\n\n"
                "theorem gouzien_secp256k1_exact :\n"
                "    gouzienEllipticQubits 256 18 = 2326 := by\n"
                "  decide\n\n"
                "theorem gouzien_qubits_strict_mono_bits (n1 n2 w_e : Nat) (h : n1 < n2) :\n"
                "    gouzienEllipticQubits n1 w_e + 9 ≤ gouzienEllipticQubits n2 w_e := by\n"
                "  unfold gouzienEllipticQubits\n"
                "  omega\n"
            ),
            "renamings": [("n", "bitsN"), ("w_e", "winE"), ("n1", "bitsA"), ("n2", "bitsB"), ("h", "hLt")],
        },
        # 6. 1D repetition-cat saturation cliff d*(d-1)*p_sat at d = 23 vs d = 22
        {
            "prefix": "w12_lean4_repcat_saturation_cliff_d23",
            "bucket": 3,
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0` `Classical.choice`), define the 1D repetition-cat saturated "
                "bit-flip scaling `repCatBitFlipScaled (d p_sat : Nat) : Nat := d * (d - 1) * p_sat`. Against a "
                "per-cycle budget of `500 * p_sat`, prove `repcat_d22_within_budget` (`d = 22` gives `462 * p_sat ≤ 500 * p_sat`) "
                "and `repcat_d23_breaches_cliff` (`0 < p_sat -> 500 * p_sat < repCatBitFlipScaled 23 p_sat`)."
            ),
            "required_theorems": ["repcat_d22_within_budget", "repcat_d23_breaches_cliff"],
            "extra_harness_lean": (
                "example : repCatBitFlipScaled 22 1 = 462 := rfl\n"
                "example : repCatBitFlipScaled 23 1 = 506 := rfl\n"
                "example : ∀ (p_sat : Nat), repCatBitFlipScaled 22 p_sat ≤ 500 * p_sat := @repcat_d22_within_budget\n"
                "example : ∀ (p_sat : Nat), 0 < p_sat → 500 * p_sat < repCatBitFlipScaled 23 p_sat :=\n"
                "  @repcat_d23_breaches_cliff\n"
            ),
            "chosen_code": (
                "def repCatBitFlipScaled (d p_sat : Nat) : Nat :=\n"
                "  d * (d - 1) * p_sat\n\n"
                "theorem repcat_d22_within_budget (p_sat : Nat) :\n"
                "    repCatBitFlipScaled 22 p_sat ≤ 500 * p_sat := by\n"
                "  unfold repCatBitFlipScaled\n"
                "  omega\n\n"
                "theorem repcat_d23_breaches_cliff (p_sat : Nat) (hp : 0 < p_sat) :\n"
                "    500 * p_sat < repCatBitFlipScaled 23 p_sat := by\n"
                "  unfold repCatBitFlipScaled\n"
                "  omega\n"
            ),
            "rejected_turn1_code": (
                "def repCatBitFlipScaled (d p_sat : Nat) : Nat :=\n"
                "  (d * (d - 1) / 2) * p_sat\n\n"
                "theorem repcat_d22_within_budget (p_sat : Nat) :\n"
                "    repCatBitFlipScaled 22 p_sat ≤ 500 * p_sat := by\n"
                "  unfold repCatBitFlipScaled\n"
                "  omega\n\n"
                "theorem repcat_d23_breaches_cliff (p_sat : Nat) (hp : 0 < p_sat) :\n"
                "    500 * p_sat < repCatBitFlipScaled 23 p_sat := by\n"
                "  unfold repCatBitFlipScaled\n"
                "  have hpos : 1 ≤ p_sat := hp\n"
                "  omega\n"
            ),
            "renamings": [("d", "distD"), ("p_sat", "pFloor"), ("hp", "hFloorPos")],
        },
        # 7. Extended Hamming H_8 [8,4,4] self-orthogonality / zero syndrome
        {
            "prefix": "w12_lean4_hamming_h8_self_dual",
            "bucket": 2,
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0` `Classical.choice`), define the `4 × 8` extended Hamming "
                "`H_8 [8,4,4]` generator matrix `h8Bit (r : Fin 4) (c : Fin 8) : Bool` with rows "
                "`[1,0,0,0,0,1,1,1]`, `[0,1,0,0,1,0,1,1]`, `[0,0,1,0,1,1,0,1]`, `[0,0,0,1,1,1,1,0]`, row weight "
                "`weight8 (u : Fin 8 → Bool) : Nat`, and GF(2) inner product `dot8 (u v : Fin 8 → Bool) : Bool`. "
                "Prove `h8_rows_doubly_even` (`weight8 (h8Bit i) = 4`) and `h8_self_orthogonal` (`dot8 (h8Bit i) (h8Bit j) = false`)."
            ),
            "required_theorems": ["h8_rows_doubly_even", "h8_self_orthogonal"],
            "extra_harness_lean": (
                "example : h8Bit ⟨0, by decide⟩ ⟨0, by decide⟩ = true := rfl\n"
                "example : h8Bit ⟨0, by decide⟩ ⟨4, by decide⟩ = false := rfl\n"
                "example : h8Bit ⟨3, by decide⟩ ⟨6, by decide⟩ = true := rfl\n"
                "example : h8Bit ⟨3, by decide⟩ ⟨7, by decide⟩ = false := rfl\n"
                "example : ∀ (i : Fin 4), weight8 (h8Bit i) = 4 := @h8_rows_doubly_even\n"
                "example : ∀ (i j : Fin 4), dot8 (h8Bit i) (h8Bit j) = false := @h8_self_orthogonal\n"
            ),
            "chosen_code": (
                "def h8Bit (r : Fin 4) (c : Fin 8) : Bool :=\n"
                "  match r.1, c.1 with\n"
                "  | 0, 0 | 0, 5 | 0, 6 | 0, 7 => true\n"
                "  | 1, 1 | 1, 4 | 1, 6 | 1, 7 => true\n"
                "  | 2, 2 | 2, 4 | 2, 5 | 2, 7 => true\n"
                "  | 3, 3 | 3, 4 | 3, 5 | 3, 6 => true\n"
                "  | _, _ => false\n\n"
                "def b2n (b : Bool) : Nat := if b then 1 else 0\n\n"
                "def weight8 (u : Fin 8 → Bool) : Nat :=\n"
                "  b2n (u ⟨0, by decide⟩) + b2n (u ⟨1, by decide⟩) + b2n (u ⟨2, by decide⟩) + b2n (u ⟨3, by decide⟩) +\n"
                "  b2n (u ⟨4, by decide⟩) + b2n (u ⟨5, by decide⟩) + b2n (u ⟨6, by decide⟩) + b2n (u ⟨7, by decide⟩)\n\n"
                "def dot8 (u v : Fin 8 → Bool) : Bool :=\n"
                "  xor (xor (xor (u ⟨0, by decide⟩ && v ⟨0, by decide⟩) (u ⟨1, by decide⟩ && v ⟨1, by decide⟩))\n"
                "           (xor (u ⟨2, by decide⟩ && v ⟨2, by decide⟩) (u ⟨3, by decide⟩ && v ⟨3, by decide⟩)))\n"
                "      (xor (xor (u ⟨4, by decide⟩ && v ⟨4, by decide⟩) (u ⟨5, by decide⟩ && v ⟨5, by decide⟩))\n"
                "           (xor (u ⟨6, by decide⟩ && v ⟨6, by decide⟩) (u ⟨7, by decide⟩ && v ⟨7, by decide⟩)))\n\n"
                "theorem h8_rows_doubly_even (i : Fin 4) : weight8 (h8Bit i) = 4 := by\n"
                "  rcases i with ⟨iv, hi⟩\n"
                "  have hiv : iv = 0 ∨ iv = 1 ∨ iv = 2 ∨ iv = 3 := by omega\n"
                "  rcases hiv with rfl | rfl | rfl | rfl <;> rfl\n\n"
                "theorem h8_self_orthogonal (i j : Fin 4) : dot8 (h8Bit i) (h8Bit j) = false := by\n"
                "  rcases i with ⟨iv, hi⟩\n"
                "  rcases j with ⟨jv, hj⟩\n"
                "  have hiv : iv = 0 ∨ iv = 1 ∨ iv = 2 ∨ iv = 3 := by omega\n"
                "  have hjv : jv = 0 ∨ jv = 1 ∨ jv = 2 ∨ jv = 3 := by omega\n"
                "  rcases hiv with rfl | rfl | rfl | rfl <;> rcases hjv with rfl | rfl | rfl | rfl <;> rfl\n"
            ),
            "rejected_turn1_code": (
                "def h8Bit (r : Fin 4) (c : Fin 8) : Bool :=\n"
                "  match r.1, c.1 with\n"
                "  | 0, 0 | 0, 5 | 0, 6 | 0, 7 => true\n"
                "  | 1, 1 | 1, 4 | 1, 6 | 1, 7 => true\n"
                "  | 2, 2 | 2, 4 | 2, 5 | 2, 7 => true\n"
                "  | 3, 3 | 3, 4 | 3, 5 | 3, 7 => true\n"
                "  | _, _ => false\n\n"
                "def b2n (b : Bool) : Nat := if b then 1 else 0\n\n"
                "def weight8 (u : Fin 8 → Bool) : Nat :=\n"
                "  b2n (u ⟨0, by decide⟩) + b2n (u ⟨1, by decide⟩) + b2n (u ⟨2, by decide⟩) + b2n (u ⟨3, by decide⟩) +\n"
                "  b2n (u ⟨4, by decide⟩) + b2n (u ⟨5, by decide⟩) + b2n (u ⟨6, by decide⟩) + b2n (u ⟨7, by decide⟩)\n\n"
                "def dot8 (u v : Fin 8 → Bool) : Bool :=\n"
                "  xor (xor (xor (u ⟨0, by decide⟩ && v ⟨0, by decide⟩) (u ⟨1, by decide⟩ && v ⟨1, by decide⟩))\n"
                "           (xor (u ⟨2, by decide⟩ && v ⟨2, by decide⟩) (u ⟨3, by decide⟩ && v ⟨3, by decide⟩)))\n"
                "      (xor (xor (u ⟨4, by decide⟩ && v ⟨4, by decide⟩) (u ⟨5, by decide⟩ && v ⟨5, by decide⟩))\n"
                "           (xor (u ⟨6, by decide⟩ && v ⟨6, by decide⟩) (u ⟨7, by decide⟩ && v ⟨7, by decide⟩)))\n\n"
                "theorem h8_rows_doubly_even (i : Fin 4) : weight8 (h8Bit i) = 4 := by\n"
                "  rcases i with ⟨iv, hi⟩\n"
                "  have hiv : iv = 0 ∨ iv = 1 ∨ iv = 2 ∨ iv = 3 := by omega\n"
                "  rcases hiv with rfl | rfl | rfl | rfl <;> decide +revert\n\n"
                "theorem h8_self_orthogonal (i j : Fin 4) : dot8 (h8Bit i) (h8Bit j) = false := by\n"
                "  rcases i with ⟨iv, hi⟩\n"
                "  rcases j with ⟨jv, hj⟩\n"
                "  have hiv : iv = 0 ∨ iv = 1 ∨ iv = 2 ∨ iv = 3 := by omega\n"
                "  have hjv : jv = 0 ∨ jv = 1 ∨ jv = 2 ∨ jv = 3 := by omega\n"
                "  rcases hiv with rfl | rfl | rfl | rfl <;> rcases hjv with rfl | rfl | rfl | rfl <;> decide +revert\n"
            ),
            "renamings": [("iv", "rowA"), ("jv", "rowB"), ("u", "vecA"), ("v", "vecB")],
        },
        # 8. Steane [[7,1,3]] CSS stabilizer commutation
        {
            "prefix": "w12_lean4_steane_css_commutation",
            "bucket": 3,
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0` `Classical.choice`), define the `3 × 7` Steane `[[7,1,3]]` "
                "parity-check matrix `steaneH (r : Fin 3) (c : Fin 7) : Bool` with rows `[1,0,0,1,1,0,1]`, "
                "`[0,1,0,1,0,1,1]`, `[0,0,1,0,1,1,1]`, GF(2) inner product `dot7 (u v : Fin 7 → Bool) : Bool`, "
                "and column syndrome `steaneSyndrome (c : Fin 7) : Bool × Bool × Bool`. Prove `steane_css_orthogonality` "
                "and `steane_single_error_distinct_syndromes`."
            ),
            "required_theorems": ["steane_css_orthogonality", "steane_single_error_distinct_syndromes"],
            "extra_harness_lean": (
                "example : steaneSyndrome ⟨0, by decide⟩ = (true, false, false) := rfl\n"
                "example : steaneSyndrome ⟨6, by decide⟩ = (true, true, true) := rfl\n"
                "example : ∀ (i j : Fin 3), dot7 (steaneH i) (steaneH j) = false := @steane_css_orthogonality\n"
                "example : ∀ (c1 c2 : Fin 7), c1 ≠ c2 →\n"
                "  steaneSyndrome c1 ≠ steaneSyndrome c2 ∧ steaneSyndrome c1 ≠ (false, false, false) :=\n"
                "  @steane_single_error_distinct_syndromes\n"
            ),
            "chosen_code": (
                "def steaneH (r : Fin 3) (c : Fin 7) : Bool :=\n"
                "  match r.1, c.1 with\n"
                "  | 0, 0 | 0, 3 | 0, 4 | 0, 6 => true\n"
                "  | 1, 1 | 1, 3 | 1, 5 | 1, 6 => true\n"
                "  | 2, 2 | 2, 4 | 2, 5 | 2, 6 => true\n"
                "  | _, _ => false\n\n"
                "def dot7 (u v : Fin 7 → Bool) : Bool :=\n"
                "  xor (xor (xor (u ⟨0, by decide⟩ && v ⟨0, by decide⟩) (u ⟨1, by decide⟩ && v ⟨1, by decide⟩))\n"
                "           (xor (u ⟨2, by decide⟩ && v ⟨2, by decide⟩) (u ⟨3, by decide⟩ && v ⟨3, by decide⟩)))\n"
                "      (xor (xor (u ⟨4, by decide⟩ && v ⟨4, by decide⟩) (u ⟨5, by decide⟩ && v ⟨5, by decide⟩))\n"
                "           (u ⟨6, by decide⟩ && v ⟨6, by decide⟩))\n\n"
                "def steaneSyndrome (c : Fin 7) : Bool × Bool × Bool :=\n"
                "  (steaneH ⟨0, by decide⟩ c, steaneH ⟨1, by decide⟩ c, steaneH ⟨2, by decide⟩ c)\n\n"
                "theorem steane_css_orthogonality (i j : Fin 3) : dot7 (steaneH i) (steaneH j) = false := by\n"
                "  rcases i with ⟨iv, hi⟩\n"
                "  rcases j with ⟨jv, hj⟩\n"
                "  have hiv : iv = 0 ∨ iv = 1 ∨ iv = 2 := by omega\n"
                "  have hjv : jv = 0 ∨ jv = 1 ∨ jv = 2 := by omega\n"
                "  rcases hiv with rfl | rfl | rfl <;> rcases hjv with rfl | rfl | rfl <;> rfl\n\n"
                "theorem steane_single_error_distinct_syndromes (c1 c2 : Fin 7) (hne : c1 ≠ c2) :\n"
                "    steaneSyndrome c1 ≠ steaneSyndrome c2 ∧ steaneSyndrome c1 ≠ (false, false, false) := by\n"
                "  rcases c1 with ⟨a, ha⟩\n"
                "  rcases c2 with ⟨b, hb⟩\n"
                "  have ha7 : a = 0 ∨ a = 1 ∨ a = 2 ∨ a = 3 ∨ a = 4 ∨ a = 5 ∨ a = 6 := by omega\n"
                "  have hb7 : b = 0 ∨ b = 1 ∨ b = 2 ∨ b = 3 ∨ b = 4 ∨ b = 5 ∨ b = 6 := by omega\n"
                "  rcases ha7 with rfl | rfl | rfl | rfl | rfl | rfl | rfl <;>\n"
                "  rcases hb7 with rfl | rfl | rfl | rfl | rfl | rfl | rfl <;>\n"
                "  decide +revert\n"
            ),
            "rejected_turn1_code": (
                "def steaneH (r : Fin 3) (c : Fin 7) : Bool :=\n"
                "  match r.1, c.1 with\n"
                "  | 0, 0 | 0, 3 | 0, 4 => true\n"
                "  | 1, 1 | 1, 3 | 1, 5 | 1, 6 => true\n"
                "  | 2, 2 | 2, 4 | 2, 5 | 2, 6 => true\n"
                "  | _, _ => false\n\n"
                "def dot7 (u v : Fin 7 → Bool) : Bool :=\n"
                "  xor (xor (xor (u ⟨0, by decide⟩ && v ⟨0, by decide⟩) (u ⟨1, by decide⟩ && v ⟨1, by decide⟩))\n"
                "           (xor (u ⟨2, by decide⟩ && v ⟨2, by decide⟩) (u ⟨3, by decide⟩ && v ⟨3, by decide⟩)))\n"
                "      (xor (xor (u ⟨4, by decide⟩ && v ⟨4, by decide⟩) (u ⟨5, by decide⟩ && v ⟨5, by decide⟩))\n"
                "           (u ⟨6, by decide⟩ && v ⟨6, by decide⟩))\n\n"
                "def steaneSyndrome (c : Fin 7) : Bool × Bool × Bool :=\n"
                "  (steaneH ⟨0, by decide⟩ c, steaneH ⟨1, by decide⟩ c, steaneH ⟨2, by decide⟩ c)\n\n"
                "theorem steane_css_orthogonality (i j : Fin 3) : dot7 (steaneH i) (steaneH j) = false := by\n"
                "  rcases i with ⟨iv, hi⟩\n"
                "  rcases j with ⟨jv, hj⟩\n"
                "  have hiv : iv = 0 ∨ iv = 1 ∨ iv = 2 := by omega\n"
                "  have hjv : jv = 0 ∨ jv = 1 ∨ jv = 2 := by omega\n"
                "  rcases hiv with rfl | rfl | rfl <;> rcases hjv with rfl | rfl | rfl <;> decide +revert\n\n"
                "theorem steane_single_error_distinct_syndromes (c1 c2 : Fin 7) (hne : c1 ≠ c2) :\n"
                "    steaneSyndrome c1 ≠ steaneSyndrome c2 ∧ steaneSyndrome c1 ≠ (false, false, false) := by\n"
                "  rcases c1 with ⟨a, ha⟩\n"
                "  rcases c2 with ⟨b, hb⟩\n"
                "  have ha7 : a = 0 ∨ a = 1 ∨ a = 2 ∨ a = 3 ∨ a = 4 ∨ a = 5 ∨ a = 6 := by omega\n"
                "  have hb7 : b = 0 ∨ b = 1 ∨ b = 2 ∨ b = 3 ∨ b = 4 ∨ b = 5 ∨ b = 6 := by omega\n"
                "  rcases ha7 with rfl | rfl | rfl | rfl | rfl | rfl | rfl <;>\n"
                "  rcases hb7 with rfl | rfl | rfl | rfl | rfl | rfl | rfl <;>\n"
                "  decide +revert\n"
            ),
            "renamings": [("c1", "colA"), ("c2", "colB"), ("hne", "hDistinct"), ("iv", "rA"), ("jv", "rB")],
        },
        # 9. Astrolabe-QEC D_8 parity restoration (roundDiv4 + single-coordinate +-1 flip gives even sum)
        {
            "prefix": "w12_lean4_astrolabe_d8_parity_flip",
            "bucket": 2,
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0` `Classical.choice`), define `roundDiv4 (y : Nat) : Nat := (y + 2) / 4` "
                "and `fixD8SumNat (rawSum : Nat) (stepUp : Bool) : Nat` leaving even sums unchanged and flipping odd sums "
                "by `+1` (when `stepUp` or `rawSum = 0`) or `-1` (when `!stepUp` and `0 < rawSum`). Prove "
                "`roundDiv4_residual_bounds` (`y ≤ 4 * roundDiv4 y + 2 ∧ 4 * roundDiv4 y ≤ y + 2`) and "
                "`d8_single_flip_restores_even_sum` (`(fixD8SumNat rawSum stepUp) % 2 = 0`)."
            ),
            "required_theorems": ["roundDiv4_residual_bounds", "d8_single_flip_restores_even_sum"],
            "extra_harness_lean": (
                "example : roundDiv4 0 = 0 ∧ roundDiv4 2 = 1 ∧ roundDiv4 5 = 1 ∧ roundDiv4 6 = 2 := ⟨rfl, rfl, rfl, rfl⟩\n"
                "example : fixD8SumNat 7 true = 8 ∧ fixD8SumNat 7 false = 6 ∧ fixD8SumNat 6 false = 6 := ⟨rfl, rfl, rfl⟩\n"
                "example : ∀ (y : Nat), y ≤ 4 * roundDiv4 y + 2 ∧ 4 * roundDiv4 y ≤ y + 2 := @roundDiv4_residual_bounds\n"
                "example : ∀ (rawSum : Nat) (stepUp : Bool), (fixD8SumNat rawSum stepUp) % 2 = 0 :=\n"
                "  @d8_single_flip_restores_even_sum\n"
            ),
            "chosen_code": (
                "def roundDiv4 (y : Nat) : Nat :=\n"
                "  (y + 2) / 4\n\n"
                "def fixD8SumNat (rawSum : Nat) (stepUp : Bool) : Nat :=\n"
                "  if rawSum % 2 = 0 then rawSum\n"
                "  else if stepUp then rawSum + 1\n"
                "  else if 0 < rawSum then rawSum - 1\n"
                "  else rawSum + 1\n\n"
                "theorem roundDiv4_lin_aux (y q r : Nat) (hd : 4 * q + r = y + 2) (hm : r < 4) :\n"
                "    y ≤ 4 * q + 2 ∧ 4 * q ≤ y + 2 := by\n"
                "  constructor <;> omega\n\n"
                "theorem roundDiv4_residual_bounds (y : Nat) :\n"
                "    y ≤ 4 * roundDiv4 y + 2 ∧ 4 * roundDiv4 y ≤ y + 2 :=\n"
                "  roundDiv4_lin_aux y ((y + 2) / 4) ((y + 2) % 4)\n"
                "    (Nat.div_add_mod (y + 2) 4) (Nat.mod_lt (y + 2) (by decide))\n\n"
                "theorem d8_parity_aux (s q r : Nat) (stepUp : Bool) (hd : 2 * q + r = s) (hm : r < 2) :\n"
                "    (if r = 0 then s else if stepUp then s + 1 else if 0 < s then s - 1 else s + 1) % 2 = 0 := by\n"
                "  have hr : r = 0 ∨ r = 1 := by omega\n"
                "  rcases hr with rfl | rfl\n"
                "  · simp; have hs : s = 2 * q := by omega\n"
                "    rw [hs, Nat.mul_mod_right]\n"
                "  · cases stepUp\n"
                "    · have hpos : 0 < s := by omega\n"
                "      simp [hpos]; have hs : s - 1 = 2 * q := by omega\n"
                "      rw [hs, Nat.mul_mod_right]\n"
                "    · simp; have hs : s + 1 = 2 * (q + 1) := by omega\n"
                "      rw [hs, Nat.mul_mod_right]\n\n"
                "theorem d8_single_flip_restores_even_sum (rawSum : Nat) (stepUp : Bool) :\n"
                "    (fixD8SumNat rawSum stepUp) % 2 = 0 :=\n"
                "  d8_parity_aux rawSum (rawSum / 2) (rawSum % 2) stepUp\n"
                "    (Nat.div_add_mod rawSum 2) (Nat.mod_lt rawSum (by decide))\n"
            ),
            "rejected_turn1_code": (
                "def roundDiv4 (y : Nat) : Nat :=\n"
                "  (y + 2) / 4\n\n"
                "def fixD8SumNat (rawSum : Nat) (stepUp : Bool) : Nat :=\n"
                "  if rawSum % 2 = 0 then rawSum\n"
                "  else if stepUp then rawSum + 2\n"
                "  else if 0 < rawSum then rawSum - 1\n"
                "  else rawSum + 1\n\n"
                "theorem roundDiv4_lin_aux (y q r : Nat) (hd : 4 * q + r = y + 2) (hm : r < 4) :\n"
                "    y ≤ 4 * q + 2 ∧ 4 * q ≤ y + 2 := by\n"
                "  constructor <;> omega\n\n"
                "theorem roundDiv4_residual_bounds (y : Nat) :\n"
                "    y ≤ 4 * roundDiv4 y + 2 ∧ 4 * roundDiv4 y ≤ y + 2 :=\n"
                "  roundDiv4_lin_aux y ((y + 2) / 4) ((y + 2) % 4)\n"
                "    (Nat.div_add_mod (y + 2) 4) (Nat.mod_lt (y + 2) (by decide))\n\n"
                "theorem d8_single_flip_restores_even_sum (rawSum : Nat) (stepUp : Bool) :\n"
                "    (fixD8SumNat rawSum stepUp) % 2 = 0 := by\n"
                "  unfold fixD8SumNat\n"
                "  cases stepUp <;> omega\n"
            ),
            "renamings": [("rawSum", "coordSum"), ("stepUp", "dirPos"), ("y", "valY")],
        },
        # 10. Astrolabe-QEC LUT5 {0,1,4,9,16} exactness on |r| <= 4
        {
            "prefix": "w12_lean4_astrolabe_lut5_exact_sq",
            "bucket": 3,
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0` `Classical.choice`), define the 0-DSP 5-entry Astrolabe-QEC "
                "residual square lookup table `lut5Sq : Nat → Int` (`0 ↦ 0, 1 ↦ 1, 2 ↦ 4, 3 ↦ 9, _ ↦ 16`) and "
                "truncated 4-entry negative control `lut4Sq : Nat → Int` (`0 ↦ 0, 1 ↦ 1, 2 ↦ 4, _ ↦ 9`). Prove "
                "`lut5_matches_exact_mul_sq` for all `r : Int` with `-4 ≤ r ≤ 4` and `lut4_fails_deep_hole_r4`."
            ),
            "required_theorems": ["lut5_matches_exact_mul_sq", "lut4_fails_deep_hole_r4"],
            "extra_harness_lean": (
                "example : lut5Sq 0 = 0 ∧ lut5Sq 1 = 1 ∧ lut5Sq 2 = 4 ∧ lut5Sq 3 = 9 ∧ lut5Sq 4 = 16 :=\n"
                "  ⟨rfl, rfl, rfl, rfl, rfl⟩\n"
                "example : lut4Sq 4 = 9 := rfl\n"
                "example : ∀ (r : Int), -4 ≤ r → r ≤ 4 → lut5Sq r.natAbs = r * r := @lut5_matches_exact_mul_sq\n"
                "example : lut4Sq (4 : Int).natAbs ≠ (4 : Int) * 4 := @lut4_fails_deep_hole_r4\n"
            ),
            "chosen_code": (
                "def lut5Sq : Nat → Int\n"
                "  | 0 => 0\n"
                "  | 1 => 1\n"
                "  | 2 => 4\n"
                "  | 3 => 9\n"
                "  | _ => 16\n\n"
                "def lut4Sq : Nat → Int\n"
                "  | 0 => 0\n"
                "  | 1 => 1\n"
                "  | 2 => 4\n"
                "  | _ => 9\n\n"
                "theorem lut5_matches_exact_mul_sq (r : Int) (hlo : -4 ≤ r) (hhi : r ≤ 4) :\n"
                "    lut5Sq r.natAbs = r * r := by\n"
                "  have hcases : r = -4 ∨ r = -3 ∨ r = -2 ∨ r = -1 ∨ r = 0 ∨ r = 1 ∨ r = 2 ∨ r = 3 ∨ r = 4 := by\n"
                "    omega\n"
                "  rcases hcases with rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl <;> rfl\n\n"
                "theorem lut4_fails_deep_hole_r4 :\n"
                "    lut4Sq (4 : Int).natAbs ≠ (4 : Int) * 4 := by\n"
                "  decide\n"
            ),
            "rejected_turn1_code": (
                "def lut5Sq : Nat → Int\n"
                "  | 0 => 0\n"
                "  | 1 => 1\n"
                "  | 2 => 4\n"
                "  | 3 => 9\n"
                "  | _ => 16\n\n"
                "def lut4Sq : Nat → Int\n"
                "  | 0 => 0\n"
                "  | 1 => 1\n"
                "  | 2 => 4\n"
                "  | _ => 9\n\n"
                "theorem lut5_matches_exact_mul_sq (r : Int) (hlo : -4 ≤ r) (hhi : r ≤ 4) :\n"
                "    lut5Sq r.natAbs = r * r := by\n"
                "  -- Bug: omits deep-hole boundary r = -4 and r = 4!\n"
                "  have hcases : r = -3 ∨ r = -2 ∨ r = -1 ∨ r = 0 ∨ r = 1 ∨ r = 2 ∨ r = 3 := by\n"
                "    omega\n"
                "  rcases hcases with rfl | rfl | rfl | rfl | rfl | rfl | rfl <;> rfl\n\n"
                "theorem lut4_fails_deep_hole_r4 :\n"
                "    lut4Sq (4 : Int).natAbs ≠ (4 : Int) * 4 := by\n"
                "  decide\n"
            ),
            "renamings": [("r", "resVal"), ("hlo", "hLower"), ("hhi", "hUpper"), ("hcases", "hNine")],
        },
        # 11. Balanced comparator tree cmpPair associativity (left-biased >)
        {
            "prefix": "w12_lean4_fpga_cmppair_tiebreak_assoc",
            "bucket": 2,
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0` `Classical.choice`), define the FPGA `(absErr, idx)` "
                "comparator `cmpPair (a b : Nat × Nat) : Nat × Nat := if b.1 > a.1 then b else a` with strict `>` "
                "left-biased lowest-index tie-breaking. Prove `cmpPair_preserves_left_on_tie`, `cmpPair_assoc`, and "
                "`cmpPair_4way_tree_eq_seq` equating a 2-level balanced comparator tree with sequential left-fold."
            ),
            "required_theorems": ["cmpPair_preserves_left_on_tie", "cmpPair_assoc", "cmpPair_4way_tree_eq_seq"],
            "extra_harness_lean": (
                "example : cmpPair (3, 1) (3, 5) = (3, 1) := rfl\n"
                "example : cmpPair (2, 1) (4, 5) = (4, 5) := rfl\n"
                "example : ∀ (v i j : Nat), cmpPair (v, i) (v, j) = (v, i) := @cmpPair_preserves_left_on_tie\n"
                "example : ∀ (a b c : Nat × Nat), cmpPair (cmpPair a b) c = cmpPair a (cmpPair b c) := @cmpPair_assoc\n"
                "example : ∀ (c0 c1 c2 c3 : Nat × Nat),\n"
                "  cmpPair (cmpPair c0 c1) (cmpPair c2 c3) = cmpPair (cmpPair (cmpPair c0 c1) c2) c3 :=\n"
                "  @cmpPair_4way_tree_eq_seq\n"
            ),
            "chosen_code": (
                "def cmpPair (a b : Nat × Nat) : Nat × Nat :=\n"
                "  if b.1 > a.1 then b else a\n\n"
                "theorem cmpPair_preserves_left_on_tie (v i j : Nat) :\n"
                "    cmpPair (v, i) (v, j) = (v, i) := by\n"
                "  unfold cmpPair\n"
                "  have hnot : ¬ (v > v) := Nat.lt_irrefl v\n"
                "  simp [hnot]\n\n"
                "theorem cmpPair_assoc (a b c : Nat × Nat) :\n"
                "    cmpPair (cmpPair a b) c = cmpPair a (cmpPair b c) := by\n"
                "  unfold cmpPair\n"
                "  by_cases hba : b.1 > a.1\n"
                "  · by_cases hcb : c.1 > b.1\n"
                "    · have hca : c.1 > a.1 := Nat.lt_trans hba hcb\n"
                "      simp [hba, hcb, hca]\n"
                "    · simp [hba, hcb]\n"
                "  · by_cases hcb : c.1 > b.1\n"
                "    · by_cases hca : c.1 > a.1\n"
                "      · simp [hba, hcb, hca]\n"
                "      · simp [hba, hcb, hca]\n"
                "    · have hnca : ¬ (c.1 > a.1) := by omega\n"
                "      simp [hba, hcb, hnca]\n\n"
                "theorem cmpPair_4way_tree_eq_seq (c0 c1 c2 c3 : Nat × Nat) :\n"
                "    cmpPair (cmpPair c0 c1) (cmpPair c2 c3) =\n"
                "    cmpPair (cmpPair (cmpPair c0 c1) c2) c3 := by\n"
                "  rw [cmpPair_assoc (cmpPair c0 c1) c2 c3]\n"
            ),
            "rejected_turn1_code": (
                "def cmpPair (a b : Nat × Nat) : Nat × Nat :=\n"
                "  if b.1 ≥ a.1 then b else a\n\n"
                "theorem cmpPair_preserves_left_on_tie (v i j : Nat) :\n"
                "    cmpPair (v, i) (v, j) = (v, i) := by\n"
                "  unfold cmpPair\n"
                "  simp\n\n"
                "theorem cmpPair_assoc (a b c : Nat × Nat) :\n"
                "    cmpPair (cmpPair a b) c = cmpPair a (cmpPair b c) := by\n"
                "  unfold cmpPair\n"
                "  by_cases hba : b.1 ≥ a.1\n"
                "  · by_cases hcb : c.1 ≥ b.1\n"
                "    · have hca : c.1 ≥ a.1 := Nat.le_trans hba hcb\n"
                "      simp [hba, hcb, hca]\n"
                "    · simp [hba, hcb]\n"
                "  · simp [hba]\n\n"
                "theorem cmpPair_4way_tree_eq_seq (c0 c1 c2 c3 : Nat × Nat) :\n"
                "    cmpPair (cmpPair c0 c1) (cmpPair c2 c3) =\n"
                "    cmpPair (cmpPair (cmpPair c0 c1) c2) c3 := by\n"
                "  rw [cmpPair_assoc (cmpPair c0 c1) c2 c3]\n"
            ),
            "renamings": [("a", "lhsP"), ("b", "midP"), ("c", "rhsP"), ("c0", "p0"), ("c1", "p1")],
        },
        # 12. [[15,1,3]] Reed-Muller 15-to-1 cubic magic distillation 35 * e^3 < e * q^2 for 6 * e <= q
        {
            "prefix": "w12_lean4_rm15_cubic_distillation",
            "bucket": 3,
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0` `Classical.choice`), formalize the Bravyi-Kitaev "
                "(`arXiv:quant-ph/0403025`) `[[15,1,3]]` punctured Reed-Muller `15-to-1` cubic magic-state error "
                "suppression inequality in exact cross-multiplied integer form: prove `rm15_cubic_suppression_below_sixth` "
                "(`0 < e -> 6 * e ≤ q -> 35 * e * e * e < e * q * q`) and negative control `rm15_above_threshold_degrades` "
                "(`¬ (35 * 1 * 1 * 1 < 1 * 5 * 5)`)."
            ),
            "required_theorems": ["rm15_cubic_suppression_below_sixth", "rm15_above_threshold_degrades"],
            "extra_harness_lean": (
                "example : ∀ (e q : Nat), 0 < e → 6 * e ≤ q →\n"
                "  35 * e * e * e < e * q * q := @rm15_cubic_suppression_below_sixth\n"
                "example : ¬ (35 * 1 * 1 * 1 < 1 * 5 * 5) := @rm15_above_threshold_degrades\n"
            ),
            "chosen_code": (
                "theorem rm15_cubic_suppression_below_sixth (e q : Nat) (he : 0 < e) (hth : 6 * e ≤ q) :\n"
                "    35 * e * e * e < e * q * q := by\n"
                "  have hsq : (6 * e) * (6 * e) ≤ q * q := Nat.mul_le_mul hth hth\n"
                "  have he2 : 0 < e * e := Nat.mul_pos he he\n"
                "  have he3 : 0 < e * (e * e) := Nat.mul_pos he he2\n"
                "  have hmul : e * ((6 * e) * (6 * e)) ≤ e * (q * q) := Nat.mul_le_mul_left e hsq\n"
                "  have h36 : e * ((6 * e) * (6 * e)) = 36 * (e * (e * e)) := by\n"
                "    simp [Nat.mul_assoc, Nat.mul_left_comm, Nat.mul_comm]\n"
                "  have hlhs : 35 * e * e * e = 35 * (e * (e * e)) := by\n"
                "    simp [Nat.mul_assoc]\n"
                "  have hrhs : e * q * q = e * (q * q) := by\n"
                "    simp [Nat.mul_assoc]\n"
                "  omega\n\n"
                "theorem rm15_above_threshold_degrades :\n"
                "    ¬ (35 * 1 * 1 * 1 < 1 * 5 * 5) := by\n"
                "  decide\n"
            ),
            "rejected_turn1_code": (
                "theorem rm15_cubic_suppression_below_sixth (e q : Nat) (he : 0 < e) (hth : 6 * e ≤ q) :\n"
                "    35 * e * e * e < e * q * q := by\n"
                "  have hqpos : 6 ≤ q := by omega\n"
                "  have hlin : 35 * e < 36 * e := by omega\n"
                "  have he2 : 0 < e * e := Nat.mul_pos he he\n"
                "  have hlhs : 35 * e * e * e = 35 * (e * (e * e)) := by\n"
                "    simp [Nat.mul_assoc]\n"
                "  have hrhs : e * q * q = e * (q * q) := by\n"
                "    simp [Nat.mul_assoc]\n"
                "  omega\n\n"
                "theorem rm15_above_threshold_degrades :\n"
                "    ¬ (35 * 1 * 1 * 1 < 1 * 5 * 5) := by\n"
                "  decide\n"
            ),
            "renamings": [("e", "errN"), ("q", "denQ"), ("he", "hPosE"), ("hth", "hSubSix")],
        },
        # 13. Gaussian integer Z[i] two-photon cat half-angle (1 + i)^2 = 2i & (2i)^2 = -4
        {
            "prefix": "w12_lean4_gaussint_cat_half_angle",
            "bucket": 2,
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0` `Classical.choice`), define Gaussian integers "
                "`structure GaussInt where (re : Int) (im : Int) deriving DecidableEq, Repr`, complex product "
                "`gMul (a b : GaussInt) : GaussInt`, and square `gSq (z : GaussInt) : GaussInt := gMul z z`. "
                "Prove `cat_half_angle_45deg_pump_90deg` (`gSq ⟨1, 1⟩ = ⟨0, 2⟩ ∧ gSq (gSq ⟨1, 1⟩) = ⟨-4, 0⟩`) "
                "and `cat_lobe_sign_invariance` (`gSq ⟨-a.re, -a.im⟩ = gSq a`)."
            ),
            "required_theorems": ["cat_half_angle_45deg_pump_90deg", "cat_lobe_sign_invariance"],
            "extra_harness_lean": (
                "example : gMul ⟨0, 1⟩ ⟨0, 1⟩ = ⟨-1, 0⟩ := rfl\n"
                "example : gMul ⟨2, 1⟩ ⟨1, -3⟩ = ⟨5, -5⟩ := rfl\n"
                "example : gSq ⟨1, 1⟩ = ⟨0, 2⟩ ∧ gSq (gSq ⟨1, 1⟩) = ⟨-4, 0⟩ :=\n"
                "  @cat_half_angle_45deg_pump_90deg\n"
                "example : ∀ (a : GaussInt), gSq ⟨-a.re, -a.im⟩ = gSq a := @cat_lobe_sign_invariance\n"
            ),
            "chosen_code": (
                "structure GaussInt where\n"
                "  re : Int\n"
                "  im : Int\n"
                "  deriving DecidableEq, Repr\n\n"
                "def gMul (a b : GaussInt) : GaussInt :=\n"
                "  ⟨a.re * b.re - a.im * b.im, a.re * b.im + a.im * b.re⟩\n\n"
                "def gSq (z : GaussInt) : GaussInt :=\n"
                "  gMul z z\n\n"
                "theorem cat_half_angle_45deg_pump_90deg :\n"
                "    gSq ⟨1, 1⟩ = ⟨0, 2⟩ ∧ gSq (gSq ⟨1, 1⟩) = ⟨-4, 0⟩ := by\n"
                "  decide\n\n"
                "theorem cat_lobe_sign_invariance (a : GaussInt) :\n"
                "    gSq ⟨-a.re, -a.im⟩ = gSq a := by\n"
                "  cases a with\n"
                "  | mk r m =>\n"
                "    simp [gSq, gMul, Int.neg_mul, Int.mul_neg]\n"
            ),
            "rejected_turn1_code": (
                "structure GaussInt where\n"
                "  re : Int\n"
                "  im : Int\n"
                "  deriving DecidableEq, Repr\n\n"
                "def gMul (a b : GaussInt) : GaussInt :=\n"
                "  ⟨a.re * b.re + a.im * b.im, a.re * b.im + a.im * b.re⟩\n\n"
                "def gSq (z : GaussInt) : GaussInt :=\n"
                "  gMul z z\n\n"
                "theorem cat_half_angle_45deg_pump_90deg :\n"
                "    gSq ⟨1, 1⟩ = ⟨0, 2⟩ ∧ gSq (gSq ⟨1, 1⟩) = ⟨-4, 0⟩ := by\n"
                "  decide\n\n"
                "theorem cat_lobe_sign_invariance (a : GaussInt) :\n"
                "    gSq ⟨-a.re, -a.im⟩ = gSq a := by\n"
                "  cases a with\n"
                "  | mk r m =>\n"
                "    simp [gSq, gMul, Int.neg_mul, Int.mul_neg]\n"
            ),
            "renamings": [("a", "alphaLobe"), ("b", "betaLobe"), ("z", "zVal"), ("r", "rePart"), ("m", "imPart")],
        },
        # 14. Shor even-order difference-of-squares (a^half - 1) * (a^half + 1) = a^(2*half) - 1
        {
            "prefix": "w12_lean4_shor_even_order_diff_sq",
            "bucket": 3,
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0` `Classical.choice`, without Mathlib's `ring` tactic), "
                "prove `int_pow_two_mul_eq_sq` (`(a ^ half) * (a ^ half) = a ^ (2 * half)`) and Shor's even-order "
                "factorization identity `shor_even_order_factor_identity` "
                "(`(a ^ half - 1) * (a ^ half + 1) = a ^ (2 * half) - 1`) for all `a : Int` and `half : Nat`."
            ),
            "required_theorems": ["int_pow_two_mul_eq_sq", "shor_even_order_factor_identity"],
            "extra_harness_lean": (
                "example : ∀ (a : Int) (half : Nat),\n"
                "  (a ^ half) * (a ^ half) = a ^ (2 * half) := @int_pow_two_mul_eq_sq\n"
                "example : ∀ (a : Int) (half : Nat),\n"
                "  (a ^ half - 1) * (a ^ half + 1) = a ^ (2 * half) - 1 := @shor_even_order_factor_identity\n"
            ),
            "chosen_code": (
                "theorem int_pow_two_mul_eq_sq (a : Int) (half : Nat) :\n"
                "    (a ^ half) * (a ^ half) = a ^ (2 * half) := by\n"
                "  have hdouble : 2 * half = half + half := by omega\n"
                "  rw [hdouble, Int.pow_add]\n\n"
                "theorem shor_even_order_factor_identity (a : Int) (half : Nat) :\n"
                "    (a ^ half - 1) * (a ^ half + 1) = a ^ (2 * half) - 1 := by\n"
                "  rw [Int.sub_mul, Int.mul_add, Int.one_mul, Int.mul_one, int_pow_two_mul_eq_sq]\n"
                "  omega\n"
            ),
            "rejected_turn1_code": (
                "theorem int_pow_two_mul_eq_sq (a : Int) (half : Nat) :\n"
                "    (a ^ half) * (a ^ half) = a ^ (2 * half) := by\n"
                "  have hdouble : 2 * half = half + half := by omega\n"
                "  rw [hdouble, Int.pow_add]\n\n"
                "theorem shor_even_order_factor_identity (a : Int) (half : Nat) :\n"
                "    (a ^ half - 1) * (a ^ half + 1) = a ^ (2 * half) - 1 := by\n"
                "  -- Bug: Mathlib `ring` tactic does not exist in standalone Lean 4 kernel!\n"
                "  rw [← int_pow_two_mul_eq_sq]\n"
                "  ring\n"
            ),
            "renamings": [("a", "baseA"), ("half", "halfOrd"), ("hdouble", "hTwoMul")],
        },
        # 15. Certified quantum branch pruning zero-false-rejection
        {
            "prefix": "w12_lean4_certified_branch_pruning",
            "bucket": 2,
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0` `Classical.choice`), define integer interval distance "
                "`absDiff (a b : Int) : Int := if b ≤ a then a - b else b - a`. Prove `absDiff_triangle` "
                "(`absDiff a c ≤ absDiff a b + absDiff b c`) and `certified_pruning_no_false_rejection`: whenever "
                "`absDiff h_hat h ≤ eps` and `eps < absDiff h_hat e0`, pruning never rejects a true root (`h ≠ e0`)."
            ),
            "required_theorems": ["absDiff_triangle", "certified_pruning_no_false_rejection"],
            "extra_harness_lean": (
                "example : absDiff 3 10 = 7 ∧ absDiff 10 3 = 7 := ⟨rfl, rfl⟩\n"
                "example : ∀ (a b c : Int), absDiff a c ≤ absDiff a b + absDiff b c := @absDiff_triangle\n"
                "example : ∀ (h_hat h e0 eps : Int),\n"
                "  absDiff h_hat h ≤ eps → eps < absDiff h_hat e0 → h ≠ e0 :=\n"
                "  @certified_pruning_no_false_rejection\n"
            ),
            "chosen_code": (
                "def absDiff (a b : Int) : Int :=\n"
                "  if b ≤ a then a - b else b - a\n\n"
                "theorem absDiff_triangle (a b c : Int) :\n"
                "    absDiff a c ≤ absDiff a b + absDiff b c := by\n"
                "  unfold absDiff\n"
                "  by_cases hac : c ≤ a <;> by_cases hab : b ≤ a <;> by_cases hcb : c ≤ b <;>\n"
                "  simp [hac, hab, hcb] <;> omega\n\n"
                "theorem certified_pruning_no_false_rejection\n"
                "    (h_hat h e0 eps : Int)\n"
                "    (hcert : absDiff h_hat h ≤ eps)\n"
                "    (hprune : eps < absDiff h_hat e0) : h ≠ e0 := by\n"
                "  intro heq\n"
                "  subst heq\n"
                "  omega\n"
            ),
            "rejected_turn1_code": (
                "def absDiff (a b : Int) : Int :=\n"
                "  if 0 ≤ a then a - b else b - a\n\n"
                "theorem absDiff_triangle (a b c : Int) :\n"
                "    absDiff a c ≤ absDiff a b + absDiff b c := by\n"
                "  unfold absDiff\n"
                "  by_cases ha : 0 ≤ a <;> by_cases hb : 0 ≤ b <;>\n"
                "  simp [ha, hb] <;> omega\n\n"
                "theorem certified_pruning_no_false_rejection\n"
                "    (h_hat h e0 eps : Int)\n"
                "    (hcert : absDiff h_hat h ≤ eps)\n"
                "    (hprune : eps < absDiff h_hat e0) : h ≠ e0 := by\n"
                "  intro heq\n"
                "  subst heq\n"
                "  omega\n"
            ),
            "renamings": [
                ("h_hat", "estH"),
                ("e0", "refE"),
                ("eps", "radEps"),
                ("hcert", "hBall"),
                ("hprune", "hGap"),
            ],
        },
        # 16. Hybrid classical + PQC security combiner Nat.max >= 256-bit floor under QPU collapse
        {
            "prefix": "w12_lean4_hybrid_pqc_security_floor",
            "bucket": 3,
            "prompt": (
                "In standalone Mathlib-free Lean 4 (`0` `Classical.choice`), define the concatenated HKDF "
                "classical+PQC security combiner `hybridCombinerBits (sec_ecdh sec_pqc : Nat) : Nat := Nat.max sec_ecdh sec_pqc`. "
                "Prove `hybrid_combiner_survives_qpu_shor` (`256 ≤ sec_pqc -> 256 ≤ hybridCombinerBits sec_ecdh sec_pqc`, "
                "even when QPU Shor reduces `sec_ecdh = 0`) and `nonhybrid_min_collapses_under_shor` (`Nat.min 0 sec_pqc = 0`)."
            ),
            "required_theorems": ["hybrid_combiner_survives_qpu_shor", "nonhybrid_min_collapses_under_shor"],
            "extra_harness_lean": (
                "example : hybridCombinerBits 0 256 = 256 := rfl\n"
                "example : hybridCombinerBits 128 256 = 256 := rfl\n"
                "example : ∀ (sec_ecdh sec_pqc : Nat), 256 ≤ sec_pqc →\n"
                "  256 ≤ hybridCombinerBits sec_ecdh sec_pqc := @hybrid_combiner_survives_qpu_shor\n"
                "example : ∀ (sec_pqc : Nat), Nat.min 0 sec_pqc = 0 := @nonhybrid_min_collapses_under_shor\n"
            ),
            "chosen_code": (
                "def hybridCombinerBits (sec_ecdh sec_pqc : Nat) : Nat :=\n"
                "  Nat.max sec_ecdh sec_pqc\n\n"
                "theorem hybrid_combiner_survives_qpu_shor (sec_ecdh sec_pqc : Nat) (hpqc : 256 ≤ sec_pqc) :\n"
                "    256 ≤ hybridCombinerBits sec_ecdh sec_pqc := by\n"
                "  unfold hybridCombinerBits\n"
                "  have hle : sec_pqc ≤ Nat.max sec_ecdh sec_pqc := Nat.le_max_right sec_ecdh sec_pqc\n"
                "  exact Nat.le_trans hpqc hle\n\n"
                "theorem nonhybrid_min_collapses_under_shor (sec_pqc : Nat) :\n"
                "    Nat.min 0 sec_pqc = 0 := by\n"
                "  exact Nat.zero_min sec_pqc\n"
            ),
            "rejected_turn1_code": (
                "def hybridCombinerBits (sec_ecdh sec_pqc : Nat) : Nat :=\n"
                "  Nat.min sec_ecdh sec_pqc\n\n"
                "theorem hybrid_combiner_survives_qpu_shor (sec_ecdh sec_pqc : Nat) (hpqc : 256 ≤ sec_pqc) :\n"
                "    256 ≤ hybridCombinerBits sec_ecdh sec_pqc := by\n"
                "  unfold hybridCombinerBits\n"
                "  have hmin : Nat.min sec_ecdh sec_pqc ≤ sec_pqc := Nat.min_le_right sec_ecdh sec_pqc\n"
                "  have hpos : 0 < sec_pqc := by omega\n"
                "  omega\n\n"
                "theorem nonhybrid_min_collapses_under_shor (sec_pqc : Nat) :\n"
                "    Nat.min 0 sec_pqc = 0 := by\n"
                "  exact Nat.zero_min sec_pqc\n"
            ),
            "renamings": [("sec_ecdh", "bitsClassical"), ("sec_pqc", "bitsMlKem"), ("hpqc", "hFloor256")],
        },
    ]

    assert len(raw_specs) == 16, f"Expected 16 Wave 12 tasks, got {len(raw_specs)}"

    tasks: list[dict[str, Any]] = []
    for spec in raw_specs:
        cid = _canonical_id_for_bucket(spec["prefix"], int(spec["bucket"]))
        assert deterministic_split_from_task_id(cid) == "train", f"Task {cid} did not land in train split"
        view_ap = build_lean4_view_a_prime(spec["chosen_code"], spec["renamings"])
        if view_ap == spec["chosen_code"]:
            raise RuntimeError(f"Symmetry View A' renaming was a no-op on {cid}")

        for field_name in ("prompt", "chosen_code", "rejected_turn1_code", "extra_harness_lean"):
            if _FORBIDDEN_LEXICAL_RE.search(spec[field_name]):
                raise RuntimeError(f"Forbidden lexical term detected in {cid}.{field_name}")

        tasks.append(
            {
                "task_id": cid,
                "domain": "lean4_quantum_formal",
                "language": "lean4",
                "split": "train",
                "prompt": spec["prompt"],
                "required_theorems": list(spec["required_theorems"]),
                "extra_harness_lean": spec["extra_harness_lean"],
                "chosen_code": spec["chosen_code"],
                "view_a_prime_code": view_ap,
                "rejected_turn1_code": spec["rejected_turn1_code"],
            }
        )
    return tasks


def audit_wave12_disjointness_and_length(
    w12_tasks: list[dict[str, Any]],
    shards_dir: Path = SHARDS_DIR,
) -> dict[str, Any]:
    """Fail-closed `< 0.85` `difflib.SequenceMatcher` leakage check against ALL prior benchmarks & shards,
    plus strict `[0.42, 0.58]` length-deconfounding audit (`honest_auroc.audit_code_length_confounding`).
    """
    q1_tasks = json.loads((TASKS_DIR / "amendment_q1_tasks.json").read_text(encoding="utf-8"))
    ood_tasks = json.loads((TASKS_DIR / "ood_w5_tasks.json").read_text(encoding="utf-8"))

    prior_shard_files = (
        "q1_cpu_bootstrap_shard.jsonl",
        "wave3_qc1_qc2_expansion_2turn_cpu.jsonl",
        "wave4_qc4_frustration_2turn_cpu.jsonl",
        "wave10_alice_bob_sdk_examples_2turn_cpu.jsonl",
    )
    prior_shard_records: list[dict[str, Any]] = []
    for sname in prior_shard_files:
        spath = shards_dir / sname
        assert verify_sealed_shard_integrity(spath) is True
        for line in spath.read_text(encoding="utf-8").splitlines():
            if line.strip():
                prior_shard_records.append(json.loads(line))

    max_vs_hist = 0.0
    max_vs_q1 = 0.0
    max_vs_q1_heldout = 0.0
    max_vs_ood = 0.0
    max_vs_prior_shards = 0.0
    max_internal = 0.0

    for idx, t in enumerate(w12_tasks):
        for hist in HISTORICAL_HIVEMIND_HELD_OUT_TEST_TASKS:
            sim = max(
                _max_dual_difflib_similarity(t["chosen_code"], hist["reference_code"]),
                _max_dual_difflib_similarity(t["prompt"], hist["prompt"]),
            )
            max_vs_hist = max(max_vs_hist, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"Wave 12 {t['task_id']} leaked historical {hist['task_id']} ({sim:.4f})")

        for q1 in q1_tasks:
            sim = max(
                _max_dual_difflib_similarity(t["chosen_code"], q1["reference_code"]),
                _max_dual_difflib_similarity(t["prompt"], q1["prompt"]),
            )
            max_vs_q1 = max(max_vs_q1, sim)
            if q1["split"] in ("validation", "test_ext"):
                max_vs_q1_heldout = max(max_vs_q1_heldout, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"Wave 12 {t['task_id']} too similar to Q1 {q1['task_id']} ({sim:.4f})")

        for ood in ood_tasks:
            sim = max(
                _max_dual_difflib_similarity(t["chosen_code"], ood["reference_code"]),
                _max_dual_difflib_similarity(t["prompt"], ood["prompt"]),
            )
            max_vs_ood = max(max_vs_ood, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(f"Wave 12 {t['task_id']} too similar to OOD_W5 {ood['task_id']} ({sim:.4f})")

        for rec in prior_shard_records:
            rec_pos = rec.get("chosen_code") or rec.get("turn2_verified_code") or ""
            rec_neg = rec.get("rejected_turn1_code") or rec.get("rejected_hard_negative") or ""
            sim = max(
                _max_dual_difflib_similarity(t["chosen_code"], rec_pos),
                _max_dual_difflib_similarity(t["rejected_turn1_code"], rec_neg),
                _max_dual_difflib_similarity(t["prompt"], rec["prompt"]),
            )
            max_vs_prior_shards = max(max_vs_prior_shards, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(
                    f"Wave 12 {t['task_id']} too similar to prior shard record {rec['task_id']} ({sim:.4f})"
                )

        for jdx in range(idx + 1, len(w12_tasks)):
            other = w12_tasks[jdx]
            sim = max(
                _max_dual_difflib_similarity(t["chosen_code"], other["chosen_code"]),
                _max_dual_difflib_similarity(t["prompt"], other["prompt"]),
            )
            max_internal = max(max_internal, sim)
            if sim >= MAX_ALLOWED_SIMILARITY:
                raise LeakageViolation(
                    f"Wave 12 internal near-duplicate {t['task_id']} vs {other['task_id']} ({sim:.4f})"
                )

    codes = [t["chosen_code"] for t in w12_tasks] + [t["rejected_turn1_code"] for t in w12_tasks]
    labels = [1] * len(w12_tasks) + [0] * len(w12_tasks)
    len_audit = audit_code_length_confounding(codes, labels, max_allowed_bias=0.08)
    if not len_audit["length_deconfounded"]:
        raise RuntimeError(f"Wave 12 shard failed length-deconfounding audit (`[0.42, 0.58]`): {len_audit}")
    if not (0.42 <= float(len_audit["auroc_line_count"]) <= 0.58):
        raise RuntimeError(f"Wave 12 line-count AUROC outside [0.42, 0.58]: {len_audit}")

    overall_max = max(max_vs_hist, max_vs_q1, max_vs_ood, max_vs_prior_shards, max_internal)
    return {
        "max_similarity_vs_historical_test": round(max_vs_hist, 4),
        "max_similarity_vs_amendment_q1_all": round(max_vs_q1, 4),
        "max_similarity_vs_q1_val_and_test_ext": round(max_vs_q1_heldout, 4),
        "max_similarity_vs_ood_w5": round(max_vs_ood, 4),
        "max_similarity_vs_4_prior_shards": round(max_vs_prior_shards, 4),
        "max_similarity_internal": round(max_internal, 4),
        "max_similarity_overall": round(overall_max, 4),
        "length_deconfounding_audit": len_audit,
    }


def build_and_seal_wave12_lean4_shard(
    shard_name: str = SHARD_FILENAME,
    shards_dir: Path = SHARDS_DIR,
) -> dict[str, Any]:
    """Verify all 16 Turn-1 rejections, 16 Turn-2 constructive proofs, and 16 View A' twins
    in the real Lean 4.34.1 kernel, then seal the JSONL shard + `.sha256.json` receipt.
    """
    enforce_cpu_only_environment()
    tasks = build_wave12_lean4_quantum_specs()
    hygiene = audit_wave12_disjointness_and_length(tasks, shards_dir=SHARDS_DIR)

    shards_dir.mkdir(parents=True, exist_ok=True)
    shard_path = shards_dir / shard_name
    receipt_path = shards_dir / f"{shard_name}.sha256.json"

    records: list[dict[str, Any]] = []
    category_histogram: dict[str, int] = {}

    for task in tasks:
        tid = task["task_id"]
        req_thms = task["required_theorems"]
        harness = task["extra_harness_lean"]

        # 1. Turn-1 realistic Lean 4 failure MUST be rejected (`NC-W12-03`)
        t1_res = verify_lean4_quantum_candidate(
            task["rejected_turn1_code"],
            req_thms,
            extra_harness_lean=harness,
            forbid_classical_choice=True,
        )
        if t1_res["passed"]:
            raise RuntimeError(f"NC-W12-03 VIOLATION: Turn-1 candidate unexpectedly passed on {tid}!")

        cat = str(t1_res["diagnostic_category"])
        category_histogram[cat] = category_histogram.get(cat, 0) + 1
        repair_prompt = build_lean4_turn2_repair_prompt(task["prompt"], task["rejected_turn1_code"], t1_res)

        # 2. Turn-2 constructive proof MUST pass with `0 Classical.choice`
        t2_res = verify_lean4_quantum_candidate(
            task["chosen_code"],
            req_thms,
            extra_harness_lean=harness,
            forbid_classical_choice=True,
        )
        if not t2_res["passed"] or not t2_res["classical_choice_free"]:
            raise RuntimeError(f"Wave 12 Turn-2 chosen_code failed Lean 4 kernel on {tid}: {t2_res}")

        # 3. Identifier-renamed symmetry twin View A' MUST also pass with `0 Classical.choice`
        sym_res = verify_lean4_quantum_candidate(
            task["view_a_prime_code"],
            req_thms,
            extra_harness_lean=harness,
            forbid_classical_choice=True,
        )
        if not sym_res["passed"] or not sym_res["classical_choice_free"]:
            raise RuntimeError(f"Wave 12 View A' failed Lean 4 kernel on {tid}: {sym_res}")

        record = {
            "task_id": tid,
            "domain": task["domain"],
            "language": "lean4",
            "split": "train",
            "wave": "wave12_lean4_quantum_constructive",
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
        records.append(record)

    jsonl_bytes = ("\n".join(json.dumps(r, sort_keys=True) for r in records) + "\n").encode("utf-8")
    if _FORBIDDEN_LEXICAL_RE.search(jsonl_bytes.decode("utf-8")):
        raise RuntimeError("Forbidden lexical string detected in serialized Wave 12 JSONL shard!")

    shard_sha = hashlib.sha256(jsonl_bytes).hexdigest()
    shard_path.write_bytes(jsonl_bytes)

    receipt = {
        "experiment_id": "QC-W12-RTL-DISTILL-LEAN-ORACLE",
        "milestone": "Q3-12",
        "shard_file": shard_path.name,
        "shard_sha256": shard_sha,
        "wave": "wave12_lean4_quantum_constructive",
        "language": "lean4",
        "preserves_wave1_amendment_q1_untouched": True,
        "preserves_wave3_shard_untouched": True,
        "preserves_wave4_shard_untouched": True,
        "preserves_wave10_shard_untouched": True,
        "preserves_ood_w5_untouched": True,
        "cpu_only_enforced": True,
        "gpu_hours_used": 0.0,
        "tasks_evaluated": len(tasks),
        "turn1_rejections": len(tasks),
        "turn2_repairs": len(records),
        "view_a_prime_verified": len(records),
        "classical_choice_count": 0,
        "sealed_records_count": len(records),
        "turn1_diagnostic_category_counts": category_histogram,
        "leakage_audit": hygiene,
    }
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    assert verify_sealed_shard_integrity(shard_path) is True
    return receipt


if __name__ == "__main__":
    out_receipt = build_and_seal_wave12_lean4_shard()
    print(json.dumps(out_receipt, indent=2))
