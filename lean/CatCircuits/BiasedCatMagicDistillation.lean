/-
  CatCircuits/BiasedCatMagicDistillation.lean
  Wave 12 (QC-W12-RTL-DISTILL-LEAN-ORACLE / Q2-23) — Constructive [[15, 1, 3]]
  Punctured Reed-Muller Magic-State Distillation, Triorthogonal Transversal T-Gate
  Coset Weights, Exact Integer Cubic Error Suppression, and Biased-Cat Toffoli /
  Magic Factory Advantage (with Falsifiable Negative Controls NC-W12-02a & NC-W12-02b).

  Literature anchors (Tier L -> formalized constructively at proposed Tier A):
  - S. Bravyi and A. Kitaev, Phys. Rev. A 71, 022316 (2005), arXiv:quant-ph/0403025
    (15-to-1 [[15, 1, 3]] punctured Reed-Muller magic-state distillation, 35 p^3).
  - É. Gouzien et al., Phys. Rev. Lett. 131, 040602 (2023), arXiv:2302.06639
    (1D repetition-cat biased-noise magic/Toffoli architecture).
  - D. Ruiz et al., Nature Communications 16, 1040 (2025), arXiv:2401.09541
    (low-overhead biased cat fault-tolerant architecture).

  Epistemic status:
    Standalone Mathlib-free Lean 4.34.1 formalization (proposed tier A — awaiting H-TIER).
    Strictly constructive: 0 Classical.choice across all declarations; depends only
    on kernel axioms within `{propext, Quot.sound}`, with no external imports.
-/

namespace SocrateAI.CatCircuits.MagicDistillation

/-! ============================================================================
1. CONSTRUCTIVE [[15, 1, 3]] PUNCTURED REED-MULLER (`RM(1, 4)*` / `RM(2, 4)*`)
   CSS CHECK MATRICES, TRIORTHOGONALITY, AND SYNDROME DISTANCE
============================================================================ -/

/-- Convert a Boolean bit to `0` or `1` in `Nat`. -/
def bitNat (b : Bool) : Nat :=
  if b then 1 else 0

/-- 4-bit non-zero binary coordinate vector `v(j) = binary(j + 1) ∈ {0, 1}⁴ \ {0}`
    indexing the 15 punctured hypercube points `j : Fin 15` (`j.val + 1 ∈ {1..15}`). -/
def puncturedVec4 (j : Fin 15) (a : Fin 4) : Bool :=
  match a.val, j.val with
  | 0, 0 | 0, 2 | 0, 4 | 0, 6 | 0, 8  | 0, 10 | 0, 12 | 0, 14 => true
  | 1, 1 | 1, 2 | 1, 5 | 1, 6 | 1, 9  | 1, 10 | 1, 13 | 1, 14 => true
  | 2, 3 | 2, 4 | 2, 5 | 2, 6 | 2, 11 | 2, 12 | 2, 13 | 2, 14 => true
  | 3, 7 | 3, 8 | 3, 9 | 3, 10 | 3, 11 | 3, 12 | 3, 13 | 3, 14 => true
  | _, _ => false

/-- Exact equivalence between `puncturedVec4 j a` and bit `a` of `j.val + 1 ∈ {1..15}`. -/
theorem rm15_puncturedVec4_eq_binary_bit :
    ∀ (j : Fin 15) (a : Fin 4),
      puncturedVec4 j a = (((j.val + 1) / (2 ^ a.val)) % 2 == 1) := by
  decide

/-- `4 × 15` weight-8 `X`-stabilizer check matrix `H_X` of the `[[15, 1, 3]]` punctured
    Reed-Muller code (`RM(1, 4)*` simplex generator `[15, 4, 8]`, dual `[15, 11, 3]` Hamming). -/
def H_X (a : Fin 4) (j : Fin 15) : Bool :=
  puncturedVec4 j a

/-- `10 × 15` weight-4 `Z`-stabilizer check matrix `H_Z` of the `[[15, 1, 3]]` punctured
    Reed-Muller code, spanned by 6 quadratic facets `x_a ∧ x_b` (`0 ≤ a < b < 4`) and
    4 complementary cube facets `x_a ∧ ¬x_{a+1 mod 4}` (generating `RM(2, 4)* = [15, 10, 4]`). -/
def H_Z (r : Fin 10) (j : Fin 15) : Bool :=
  let x0 := puncturedVec4 j 0
  let x1 := puncturedVec4 j 1
  let x2 := puncturedVec4 j 2
  let x3 := puncturedVec4 j 3
  match r.val with
  | 0 => x0 && x1
  | 1 => x0 && x2
  | 2 => x0 && x3
  | 3 => x1 && x2
  | 4 => x1 && x3
  | 5 => x2 && x3
  | 6 => x0 && !x1
  | 7 => x1 && !x2
  | 8 => x2 && !x3
  | _ => x3 && !x0

/-- Binary inner product modulo 2 on 15-qubit binary Pauli support vectors. -/
def dotMod2_15 (u v : Fin 15 → Bool) : Bool :=
  xor (xor (xor (xor (u 0 && v 0) (u 1 && v 1))
                (xor (u 2 && v 2) (u 3 && v 3)))
           (xor (xor (u 4 && v 4) (u 5 && v 5))
                (xor (u 6 && v 6) (u 7 && v 7))))
      (xor (xor (xor (u 8 && v 8) (u 9 && v 9))
                (xor (u 10 && v 10) (u 11 && v 11)))
           (xor (xor (u 12 && v 12) (u 13 && v 13))
                (u 14 && v 14)))

/-- Hamming weight (`0..15`) of a 15-qubit binary support vector. -/
def weight15 (u : Fin 15 → Bool) : Nat :=
  bitNat (u 0)  + bitNat (u 1)  + bitNat (u 2)  + bitNat (u 3)  + bitNat (u 4)  +
  bitNat (u 5)  + bitNat (u 6)  + bitNat (u 7)  + bitNat (u 8)  + bitNat (u 9)  +
  bitNat (u 10) + bitNat (u 11) + bitNat (u 12) + bitNat (u 13) + bitNat (u 14)

/-- Componentwise `GF(2)` addition (`xor`) on 15-qubit binary vectors. -/
def xorVec15 (u v : Fin 15 → Bool) : Fin 15 → Bool :=
  fun j => xor (u j) (v j)

/-- Componentwise `GF(2)` Hadamard product (`&&`) on 15-qubit binary vectors. -/
def andVec15 (u v : Fin 15 → Bool) : Fin 15 → Bool :=
  fun j => u j && v j

/-- Logical all-ones operator support `1₁₅` (`X_L = X^{⊗ 15}`, `Z_L = Z^{⊗ 15}`). -/
def allOnes15 : Fin 15 → Bool :=
  fun _ => true

/-- Boolean equality test across all 15 physical qubit coordinates. -/
def vec15Eq (u v : Fin 15 → Bool) : Bool :=
  (u 0 == v 0)   && (u 1 == v 1)   && (u 2 == v 2)   && (u 3 == v 3)   && (u 4 == v 4)   &&
  (u 5 == v 5)   && (u 6 == v 6)   && (u 7 == v 7)   && (u 8 == v 8)   && (u 9 == v 9)   &&
  (u 10 == v 10) && (u 11 == v 11) && (u 12 == v 12) && (u 13 == v 13) && (u 14 == v 14)

/-- Boolean test whether a 15-qubit binary support vector vanishes identically. -/
def vec15IsZero (u : Fin 15 → Bool) : Bool :=
  !(u 0)  && !(u 1)  && !(u 2)  && !(u 3)  && !(u 4)  &&
  !(u 5)  && !(u 6)  && !(u 7)  && !(u 8)  && !(u 9)  &&
  !(u 10) && !(u 11) && !(u 12) && !(u 13) && !(u 14)

/-- Linear combination of the 4 rows of `H_X` indexed by `k : Fin 16` (`2⁴ = 16` `X`-stabilizers). -/
def encodeHX (k : Fin 16) (j : Fin 15) : Bool :=
  let b0 := (k.val / 1) % 2 == 1
  let b1 := (k.val / 2) % 2 == 1
  let b2 := (k.val / 4) % 2 == 1
  let b3 := (k.val / 8) % 2 == 1
  xor (xor (b0 && H_X 0 j) (b1 && H_X 1 j))
      (xor (b2 && H_X 2 j) (b3 && H_X 3 j))

/-- Linear combination of the 10 rows of `H_Z` given 10 explicit Boolean coefficients
    (`2¹⁰ = 1024` `Z`-stabilizers in `RM(2, 4)* = [15, 10, 4]`). -/
def encodeHZBits (b0 b1 b2 b3 b4 b5 b6 b7 b8 b9 : Bool) (j : Fin 15) : Bool :=
  xor (xor (xor (b0 && H_Z 0 j) (b1 && H_Z 1 j))
           (xor (b2 && H_Z 2 j) (b3 && H_Z 3 j)))
      (xor (xor (b4 && H_Z 4 j) (b5 && H_Z 5 j))
           (xor (xor (b6 && H_Z 6 j) (b7 && H_Z 7 j))
                (xor (b8 && H_Z 8 j) (b9 && H_Z 9 j))))

/-- Linear combination `u · H_Z` of the 10 rows of `H_Z` for any `u : Fin 10 → Bool`. -/
def encodeHZVec (u : Fin 10 → Bool) (j : Fin 15) : Bool :=
  encodeHZBits (u 0) (u 1) (u 2) (u 3) (u 4) (u 5) (u 6) (u 7) (u 8) (u 9) j

/-- Boolean test that at least one of the 10 `Z`-stabilizer generator coefficients is `true`. -/
def anyBit10 (u : Fin 10 → Bool) : Bool :=
  u 0 || u 1 || u 2 || u 3 || u 4 || u 5 || u 6 || u 7 || u 8 || u 9

/-- Single-qubit error support localized at physical wire `j0 : Fin 15`. -/
def singleErr15 (j0 : Fin 15) : Fin 15 → Bool :=
  fun j => j == j0

/-- Two-qubit error support on distinct wires `j1, j2 : Fin 15` (`e_{j1} ⊕ e_{j2}`). -/
def twoErr15 (j1 j2 : Fin 15) : Fin 15 → Bool :=
  fun j => xor (j == j1) (j == j2)

/-- Three-qubit error support on wires `j1, j2, j3 : Fin 15` (`e_{j1} ⊕ e_{j2} ⊕ e_{j3}`). -/
def threeErr15 (j1 j2 j3 : Fin 15) : Fin 15 → Bool :=
  fun j => xor (xor (j == j1) (j == j2)) (j == j3)

/-- 4-bit `H_X` syndrome of a 15-qubit `Z`-error pattern `e`. -/
def syndromeHX (e : Fin 15 → Bool) (a : Fin 4) : Bool :=
  dotMod2_15 (H_X a) e

/-- Boolean test that all 4 `H_X` checks vanish on `e`. -/
def syndromeHXZero (e : Fin 15 → Bool) : Bool :=
  !(syndromeHX e 0) && !(syndromeHX e 1) && !(syndromeHX e 2) && !(syndromeHX e 3)

/-- Boolean equality of two 4-bit `H_X` syndromes. -/
def syndromeHXEq (e1 e2 : Fin 15 → Bool) : Bool :=
  (syndromeHX e1 0 == syndromeHX e2 0) &&
  (syndromeHX e1 1 == syndromeHX e2 1) &&
  (syndromeHX e1 2 == syndromeHX e2 2) &&
  (syndromeHX e1 3 == syndromeHX e2 3)

/-- 10-bit `H_Z` syndrome of a 15-qubit `X`-error pattern `e`. -/
def syndromeHZ (e : Fin 15 → Bool) (r : Fin 10) : Bool :=
  dotMod2_15 (H_Z r) e

/-- Boolean test that all 10 `H_Z` checks vanish on `e`. -/
def syndromeHZZero (e : Fin 15 → Bool) : Bool :=
  !(syndromeHZ e 0) && !(syndromeHZ e 1) && !(syndromeHZ e 2) && !(syndromeHZ e 3) && !(syndromeHZ e 4) &&
  !(syndromeHZ e 5) && !(syndromeHZ e 6) && !(syndromeHZ e 7) && !(syndromeHZ e 8) && !(syndromeHZ e 9)

/-- Boolean equality of two 10-bit `H_Z` syndromes. -/
def syndromeHZEq (e1 e2 : Fin 15 → Bool) : Bool :=
  (syndromeHZ e1 0 == syndromeHZ e2 0) && (syndromeHZ e1 1 == syndromeHZ e2 1) &&
  (syndromeHZ e1 2 == syndromeHZ e2 2) && (syndromeHZ e1 3 == syndromeHZ e2 3) &&
  (syndromeHZ e1 4 == syndromeHZ e2 4) && (syndromeHZ e1 5 == syndromeHZ e2 5) &&
  (syndromeHZ e1 6 == syndromeHZ e2 6) && (syndromeHZ e1 7 == syndromeHZ e2 7) &&
  (syndromeHZ e1 8 == syndromeHZ e2 8) && (syndromeHZ e1 9 == syndromeHZ e2 9)

/-- Tail-recursive counter over all `C(15, 3) = 455` unordered 3-qubit subsets `(j1, j2, j3)`
    with `j1 < j2 < j3` satisfying `pred j1 j2 j3 = true` (recursion depth 15). -/
def countUnorderedTriples15 (pred : Fin 15 → Fin 15 → Fin 15 → Bool) : Nat :=
  (List.finRange 15).foldl (fun acc1 j1 =>
    acc1 + (List.finRange 15).foldl (fun acc2 j2 =>
      if j1.val < j2.val then
        acc2 + (List.finRange 15).foldl (fun acc3 j3 =>
          if (j2.val < j3.val) && pred j1 j2 j3 then acc3 + 1 else acc3) 0
      else acc2) 0) 0

/-- Every punctured 4-cube coordinate `j : Fin 15` is non-zero and pairwise distinct. -/
theorem rm15_punctured_coords_nonzero :
    (∀ j : Fin 15,
      (puncturedVec4 j 0 || puncturedVec4 j 1 || puncturedVec4 j 2 || puncturedVec4 j 3) = true) ∧
    (∀ j1 j2 : Fin 15,
      (puncturedVec4 j1 0 == puncturedVec4 j2 0) &&
      (puncturedVec4 j1 1 == puncturedVec4 j2 1) &&
      (puncturedVec4 j1 2 == puncturedVec4 j2 2) &&
      (puncturedVec4 j1 3 == puncturedVec4 j2 3) = true → j1 = j2) := by
  decide

/-- Every row of the `4 × 15` `X`-stabilizer matrix `H_X` has exact Hamming weight `8` (`0 mod 8`). -/
theorem rm15_hx_rows_weight_8 :
    ∀ a : Fin 4, weight15 (H_X a) = 8 := by
  decide

/-- Every row of the `10 × 15` `Z`-stabilizer matrix `H_Z` has exact Hamming weight `4` (`0 mod 4`). -/
theorem rm15_hz_rows_weight_4 :
    ∀ r : Fin 10, weight15 (H_Z r) = 4 := by
  decide

/-- CSS stabilizer commutativity `H_X · H_Zᵀ = 0 (mod 2)` across all `4 × 10 = 40` generator pairs. -/
theorem rm15_css_orthogonality :
    ∀ (a : Fin 4) (r : Fin 10), dotMod2_15 (H_X a) (H_Z r) = false := by
  decide

/-- Full `GF(2)` row rank `4` of `H_X`: all `2⁴ = 16` combinations `encodeHX k` are distinct. -/
theorem rm15_hx_full_rank_4 :
    ∀ k1 k2 : Fin 16, vec15Eq (encodeHX k1) (encodeHX k2) = true → k1 = k2 := by
  decide

private instance instDecidableForallBool {P : Bool → Prop} [∀ b, Decidable (P b)] :
    Decidable (∀ b : Bool, P b) :=
  if hf : P false then
    if ht : P true then
      isTrue (fun b => by cases b <;> assumption)
    else isFalse (fun h => ht (h true))
  else isFalse (fun h => hf (h false))

private theorem rm15_hz_bits_rank_check :
    ∀ (b0 b1 b2 b3 b4 b5 b6 b7 b8 b9 : Bool),
      (b0 || b1 || b2 || b3 || b4 || b5 || b6 || b7 || b8 || b9) = true →
        4 ≤ weight15 (encodeHZBits b0 b1 b2 b3 b4 b5 b6 b7 b8 b9) ∧
        weight15 (encodeHZBits b0 b1 b2 b3 b4 b5 b6 b7 b8 b9) % 2 = 0 ∧
        vec15IsZero (encodeHZBits b0 b1 b2 b3 b4 b5 b6 b7 b8 b9) = false := by
  decide

private theorem or_false_split (a b : Bool) (h : (a || b) = false) : a = false ∧ b = false := by
  cases a
  · cases b
    · exact ⟨rfl, rfl⟩
    · cases h
  · cases h

/-- Full `GF(2)` row rank `10` and `[15, 10, 4]` even weight structure of `H_Z`:
    every non-zero combination `u : Fin 10 → Bool` (`anyBit10 u = true`) has even Hamming weight `≥ 4`,
    and `vec15IsZero (encodeHZVec u) = true` forces `u r = false` for every `r : Fin 10`
    (`ker(H_Zᵀ) = {0}`, encoding `k = 15 - 4 - 10 = 1` logical qubit). -/
theorem rm15_hz_kernel_trivial_rank_10 (u : Fin 10 → Bool) :
    (anyBit10 u = true → 4 ≤ weight15 (encodeHZVec u) ∧ weight15 (encodeHZVec u) % 2 = 0) ∧
    (vec15IsZero (encodeHZVec u) = true → ∀ r : Fin 10, u r = false) := by
  refine ⟨fun hu =>
    let hc := rm15_hz_bits_rank_check (u 0) (u 1) (u 2) (u 3) (u 4) (u 5) (u 6) (u 7) (u 8) (u 9) hu
    ⟨hc.1, hc.2.1⟩, ?_⟩
  intro hz r
  have hany : anyBit10 u = false := by
    cases h : anyBit10 u
    · rfl
    · have hc := rm15_hz_bits_rank_check (u 0) (u 1) (u 2) (u 3) (u 4) (u 5) (u 6) (u 7) (u 8) (u 9) h
      have hzf : vec15IsZero (encodeHZVec u) = false := hc.2.2
      rw [hz] at hzf
      cases hzf
  unfold anyBit10 at hany
  have s8 := or_false_split _ (u 9) hany
  have s7 := or_false_split _ (u 8) s8.1
  have s6 := or_false_split _ (u 7) s7.1
  have s5 := or_false_split _ (u 6) s6.1
  have s4 := or_false_split _ (u 5) s5.1
  have s3 := or_false_split _ (u 4) s4.1
  have s2 := or_false_split _ (u 3) s3.1
  have s1 := or_false_split _ (u 2) s2.1
  have s0 := or_false_split (u 0) (u 1) s1.1
  match r with
  | ⟨0, _⟩ => exact s0.1
  | ⟨1, _⟩ => exact s0.2
  | ⟨2, _⟩ => exact s1.2
  | ⟨3, _⟩ => exact s2.2
  | ⟨4, _⟩ => exact s3.2
  | ⟨5, _⟩ => exact s4.2
  | ⟨6, _⟩ => exact s5.2
  | ⟨7, _⟩ => exact s6.2
  | ⟨8, _⟩ => exact s7.2
  | ⟨9, _⟩ => exact s8.2
  | ⟨n + 10, hn⟩ =>
      exfalso
      exact Nat.not_lt_zero n (Nat.lt_of_add_lt_add_right hn)

/-- Simplex `[15, 4, 8]` constant-weight property: all `15` non-zero `X`-stabilizers in `rowspace(H_X)`
    have exact Hamming weight `8`. -/
theorem rm15_hx_simplex_nonzero_weight_8 :
    ∀ k : Fin 16, k.val ≠ 0 → weight15 (encodeHX k) = 8 := by
  decide

/-- Pairwise triorthogonality of `H_X`: every distinct pair of `H_X` rows overlaps on `4` qubits (`0 mod 4`). -/
theorem rm15_triorthogonal_pair_weights_4 :
    ∀ a b : Fin 4, a.val < b.val → weight15 (andVec15 (H_X a) (H_X b)) = 4 := by
  decide

/-- Triple-wise triorthogonality of `H_X`: every distinct triple of `H_X` rows overlaps on `2` qubits (`0 mod 2`). -/
theorem rm15_triorthogonal_triple_weights_2 :
    ∀ a b c : Fin 4, a.val < b.val → b.val < c.val →
      weight15 (andVec15 (andVec15 (H_X a) (H_X b)) (H_X c)) = 2 := by
  decide

/-- The logical support `allOnes15 = 1₁₅` (`X_L = X^{⊗ 15}`, `Z_L = Z^{⊗ 15}`) commutes with
    all 4 `X`-stabilizer rows and all 10 `Z`-stabilizer rows. -/
theorem rm15_logical_allOnes_stabilizer_commutation :
    (∀ a : Fin 4, dotMod2_15 allOnes15 (H_X a) = false) ∧
    (∀ r : Fin 10, dotMod2_15 allOnes15 (H_Z r) = false) := by
  decide

/-- Logical `X_L` and `Z_L` supported on `allOnes15` anticommute (`1₁₅ · 1₁₅ = 1 mod 2`)
    and satisfy `wt(1₁₅) = 15 ≡ 7 (mod 8)` for transversal `T` / `T†` implementation. -/
theorem rm15_logical_anticommutation_and_mod8 :
    dotMod2_15 allOnes15 allOnes15 = true ∧
    weight15 allOnes15 = 15 ∧
    weight15 allOnes15 % 8 = 7 := by
  decide

private theorem rm15_hz_bits_not_allOnes :
    ∀ (b0 b1 b2 b3 b4 b5 b6 b7 b8 b9 : Bool),
      vec15Eq (encodeHZBits b0 b1 b2 b3 b4 b5 b6 b7 b8 b9) allOnes15 = false := by
  decide

/-- Non-triviality of logical `allOnes15`: `1₁₅` lies outside both `rowspace(H_X)` (`16` elements)
    and `rowspace(H_Z)` (`1024` elements). -/
theorem rm15_logical_outside_stabilizer_spans :
    (∀ k : Fin 16, vec15Eq (encodeHX k) allOnes15 = false) ∧
    (∀ u : Fin 10 → Bool, vec15Eq (encodeHZVec u) allOnes15 = false) :=
  ⟨by decide,
   fun u => rm15_hz_bits_not_allOnes (u 0) (u 1) (u 2) (u 3) (u 4) (u 5) (u 6) (u 7) (u 8) (u 9)⟩

/-- Transversal `T`-gate logical `|0_L⟩` coset condition: every basis string `c ∈ rowspace(H_X)`
    supporting `|0_L⟩` has Hamming weight `0 (mod 8)`, so `(T†)^{⊗ 15}` acts with trivial phase `+1`. -/
theorem rm15_transversal_T_zero_coset_mod8 :
    ∀ k : Fin 16, weight15 (encodeHX k) % 8 = 0 := by
  decide

/-- Transversal `T`-gate logical `|1_L⟩` coset condition and asymmetric `X`-distance `d_X = 7`:
    every basis string `1₁₅ ⊕ c` supporting `|1_L⟩` has weight `≥ 7` and `wt ≡ 7 (mod 8)`,
    so `(T†)^{⊗ 15}` acts uniformly with phase `exp(-i π/4 · (-7)) = exp(+i π/4)` (`T_L`). -/
theorem rm15_transversal_T_one_coset_mod8_and_dX7 :
    ∀ k : Fin 16,
      weight15 (xorVec15 allOnes15 (encodeHX k)) % 8 = 7 ∧
      7 ≤ weight15 (xorVec15 allOnes15 (encodeHX k)) := by
  decide

/-- Every single-qubit `Z` error on `[[15, 1, 3]]` triggers a non-zero, uniquely identifiable
    4-bit `H_X` syndrome across all `15` physical wires. -/
theorem rm15_single_Z_syndromes_nonzero_and_unique :
    (∀ j : Fin 15, syndromeHXZero (singleErr15 j) = false) ∧
    (∀ j1 j2 : Fin 15, syndromeHXEq (singleErr15 j1) (singleErr15 j2) = true → j1 = j2) := by
  decide

/-- Every 2-qubit `Z` error triggers a non-zero `H_X` syndrome (`d_Z ≥ 3`), while the weight-3
    logical `Z` operator `Z_0 Z_1 Z_2` (`1 ⊕ 2 ⊕ 3 = 0`, odd overlap with `1₁₅`) has zero `H_X` syndrome,
    proving exact `Z`-distance `d_Z = 3`. -/
theorem rm15_double_Z_syndromes_nonzero_and_dZ3_tight :
    (∀ j1 j2 : Fin 15, j1.val < j2.val → syndromeHXZero (twoErr15 j1 j2) = false) ∧
    syndromeHXZero (threeErr15 0 1 2) = true ∧
    dotMod2_15 allOnes15 (threeErr15 0 1 2) = true := by
  decide

/-- Every single-qubit `X` error on `[[15, 1, 3]]` triggers a non-zero, uniquely identifiable
    10-bit `H_Z` syndrome across all `15` physical wires. -/
theorem rm15_single_X_syndromes_nonzero_and_unique :
    (∀ j : Fin 15, syndromeHZZero (singleErr15 j) = false) ∧
    (∀ j1 j2 : Fin 15, syndromeHZEq (singleErr15 j1) (singleErr15 j2) = true → j1 = j2) := by
  decide

/-- Every 2-qubit `X` error triggers a non-zero 10-bit `H_Z` syndrome (`X`-detection up to weight 2
    and correction/post-selection compatible with `d = min(d_X, d_Z) = 3`). -/
theorem rm15_double_X_syndromes_nonzero :
    ∀ j1 j2 : Fin 15, j1.val < j2.val → syndromeHZZero (twoErr15 j1 j2) = false := by
  decide

/-- COMBINATORIAL ORIGIN OF THE `35 p³` BRAVYI-KITAEV COEFFICIENT:
    among all `C(15, 3) = 455` three-qubit `Z`-error subsets, exactly `35` (`105 / 3`)
    produce a vanishing `H_X` syndrome (and every one of those `35` anticommutes with `X_L = 1₁₅`,
    inducing a logical `Z_L` magic-state phase flip). -/
theorem rm15_weight3_undetected_Z_count_eq_35 :
    countUnorderedTriples15 (fun _ _ _ => true) = 455 ∧
    countUnorderedTriples15 (fun j1 j2 j3 => syndromeHXZero (threeErr15 j1 j2 j3)) = 35 ∧
    countUnorderedTriples15
      (fun j1 j2 j3 =>
        syndromeHXZero (threeErr15 j1 j2 j3) &&
        dotMod2_15 allOnes15 (threeErr15 j1 j2 j3)) = 35 := by
  decide

/-! ============================================================================
2. EXACT INTEGER CUBIC `15-TO-1` MAGIC-STATE DISTILLATION SUPPRESSION
   AND NEGATIVE CONTROL `NC-W12-02a` (ABOVE-THRESHOLD DEGRADATION)
============================================================================ -/

/-- Exact cleared-denominator cubic `15-to-1` distillation suppression (`35 p³ < p` for `p = e / q ≤ 1 / 6`):
    whenever `0 < e` and `6 * e ≤ q`, `35 * e * e * e < e * q * q`. -/
theorem distill15to1_cubic_suppression (e q : Nat) (he : 0 < e) (hsub : 6 * e ≤ q) :
    35 * e * e * e < e * q * q := by
  have h35_36 : 35 < 36 := by decide
  have hlt1 : 35 * e < 36 * e := Nat.mul_lt_mul_of_pos_right h35_36 he
  have hlt2 : 35 * e * e < 36 * e * e := Nat.mul_lt_mul_of_pos_right hlt1 he
  have hlt3 : 35 * e * e * e < 36 * e * e * e := Nat.mul_lt_mul_of_pos_right hlt2 he
  have hid : 36 * e * e * e = e * (6 * e) * (6 * e) :=
    calc 36 * e * e * e
      _ = (6 * 6) * e * e * e     := rfl
      _ = (6 * (6 * e)) * e * e   := by rw [Nat.mul_assoc 6 6 e]
      _ = ((6 * e) * 6) * e * e   := by rw [Nat.mul_comm 6 (6 * e)]
      _ = (6 * e) * (6 * e) * e   := by rw [Nat.mul_assoc (6 * e) 6 e]
      _ = e * ((6 * e) * (6 * e)) := by rw [Nat.mul_comm ((6 * e) * (6 * e)) e]
      _ = e * (6 * e) * (6 * e)   := by rw [← Nat.mul_assoc e (6 * e) (6 * e)]
  have hle1 : e * (6 * e) ≤ e * q := Nat.mul_le_mul_left e hsub
  have hle2 : e * (6 * e) * (6 * e) ≤ e * q * q := Nat.mul_le_mul hle1 hsub
  rw [hid] at hlt3
  exact Nat.lt_of_lt_of_le hlt3 hle2

/-- Numerical distillation anchor at physical phase-error `p = 10⁻³` (`e = 1, q = 1000`):
    leading `35 p³ = 3.5 × 10⁻⁸` achieves a `> 28,571×` single-round error reduction. -/
theorem distill15to1_anchor_1e3_gain_28571x :
    35 * 1 * 1 * 1 = 35 ∧
    1 * 1000 * 1000 = 1000000 ∧
    28571 * (35 * 1 * 1 * 1) < 1 * 1000 * 1000 := by
  decide

/-- Two-round concatenated `15-to-1` distillation cascade (`225` raw magic ancillas) starting at
    `p₀ = 10⁻²` (`e₀ = 1, q₀ = 100`):
    Round 1 yields `p₁ = 35 / 10⁶ = 3.5 × 10⁻⁵`, and Round 2 yields
    `p₂ = 1,500,625 / 10¹⁸ ≈ 1.50 × 10⁻¹² < 2 × 10⁻¹²` (algorithmic FTQC regime). -/
theorem distill15to1_two_round_cascade_1e2 :
    let e0 := 1
    let q0 := 100
    let e1 := 35 * e0 * e0 * e0
    let q1 := q0 * q0 * q0
    let e2 := 35 * e1 * e1 * e1
    let q2 := q1 * q1 * q1
    e1 = 35 ∧
    q1 = 1000000 ∧
    e2 = 1500625 ∧
    q2 = 1000000000000000000 ∧
    500000000000 * e2 < q2 := by
  decide

/-- Negative Control `NC-W12-02a` (Concrete Witness `p = 1/5 = 0.20`, `e = 1, q = 5`):
    above the `6 * e ≤ q` sub-threshold regime, the leading `15-to-1` cubic error `35 * e³ = 35`
    exceeds the unencoded input error `e * q² = 25`, degrading magic-state fidelity. -/
theorem nc_w12_02a_above_threshold_at_p_one_fifth :
    1 * 5 * 5 < 35 * 1 * 1 * 1 ∧ ¬ (6 * 1 ≤ 5) := by
  decide

/-- Negative Control `NC-W12-02a` (General Above-Threshold Reversal):
    for every `e, q : Nat` with `0 < e` and `q ≤ 5 * e` (`p ≥ 0.20`), `e * q * q < 35 * e * e * e`. -/
theorem nc_w12_02a_above_threshold_general (e q : Nat) (he : 0 < e) (habove : q ≤ 5 * e) :
    e * q * q < 35 * e * e * e := by
  have hle1 : e * q ≤ e * (5 * e) := Nat.mul_le_mul_left e habove
  have hle2 : e * q * q ≤ e * (5 * e) * (5 * e) := Nat.mul_le_mul hle1 habove
  have hid : e * (5 * e) * (5 * e) = 25 * e * e * e :=
    calc e * (5 * e) * (5 * e)
      _ = e * ((5 * e) * (5 * e)) := by rw [Nat.mul_assoc e (5 * e) (5 * e)]
      _ = (5 * e) * (5 * e) * e   := by rw [Nat.mul_comm e ((5 * e) * (5 * e))]
      _ = ((5 * e) * 5) * e * e   := by rw [← Nat.mul_assoc (5 * e) 5 e]
      _ = (5 * (5 * e)) * e * e   := by rw [Nat.mul_comm (5 * e) 5]
      _ = (5 * 5) * e * e * e     := by rw [← Nat.mul_assoc 5 5 e]
      _ = 25 * e * e * e          := rfl
  have h25_35 : 25 < 35 := by decide
  have hlt1 : 25 * e < 35 * e := Nat.mul_lt_mul_of_pos_right h25_35 he
  have hlt2 : 25 * e * e < 35 * e * e := Nat.mul_lt_mul_of_pos_right hlt1 he
  have hlt3 : 25 * e * e * e < 35 * e * e * e := Nat.mul_lt_mul_of_pos_right hlt2 he
  rw [hid] at hle2
  exact Nat.lt_of_le_of_lt hle2 hlt3

/-! ============================================================================
3. BIASED-CAT TOFFOLI / PHASE-ONLY MAGIC FACTORY ADVANTAGE VS SYMMETRIC
   DEPOLARIZING NOISE AND NEGATIVE CONTROL `NC-W12-02b`
============================================================================ -/

/-- Cleared-denominator (`q³`) logical failure numerator of a 15-ancilla phase-only biased-cat
    magic factory: `Z` errors (`p_Z = eZ / q`) are suppressed to third order `35 p_Z³`, while
    exponentially suppressed cat bit-flips (`p_X = eX / q`) enter linearly across the 15 wires
    (`15 p_X = 15 eX q² / q³`, Gouzien et al. `arXiv:2302.06639`). -/
def factoryPhaseOnlyNum15 (eX eZ q : Nat) : Nat :=
  35 * eZ * eZ * eZ + 15 * eX * q * q

/-- 1D repetition-cat magic factory spacetime qubit-cycle volume at phase distance `dZ`
    (`2 dZ - 1` cat + ancilla qubits per logical wire × `15` factory wires × `dZ` rounds). -/
def catFactorySpacetimeVol (dZ : Nat) : Nat :=
  15 * (2 * dZ - 1) * dZ

/-- 2D rotated surface-code magic factory spacetime qubit-cycle volume at symmetric distance `dZ`
    (`2 dZ² - 1` physical + syndrome qubits per logical wire × `15` factory wires × `dZ` rounds). -/
def surfaceFactorySpacetimeVol (dZ : Nat) : Nat :=
  15 * (2 * dZ * dZ - 1) * dZ

/-- Under cat noise bias `eX < eZ`, the two-channel effective cubic distillation error
    `35 * (eX + eZ)³` is strictly smaller than the symmetric two-channel error `35 * (eZ + eZ)³`. -/
theorem biased_cat_cubic_effective_strictly_lower (eX eZ : Nat) (hbias : eX < eZ) :
    35 * (eX + eZ) * (eX + eZ) * (eX + eZ) <
    35 * (eZ + eZ) * (eZ + eZ) * (eZ + eZ) := by
  have heZ : 0 < eZ := Nat.zero_lt_of_lt hbias
  have ha : 0 < eX + eZ := Nat.add_pos_right eX heZ
  have hab : eX + eZ < eZ + eZ := Nat.add_lt_add_right hbias eZ
  have hle : eX + eZ ≤ eZ + eZ := Nat.le_of_lt hab
  have h35 : 0 < 35 := by decide
  have h1 : 35 * (eX + eZ) < 35 * (eZ + eZ) := Nat.mul_lt_mul_of_pos_left hab h35
  have h2a : 35 * (eX + eZ) * (eX + eZ) < 35 * (eZ + eZ) * (eX + eZ) :=
    Nat.mul_lt_mul_of_pos_right h1 ha
  have h2b : 35 * (eZ + eZ) * (eX + eZ) ≤ 35 * (eZ + eZ) * (eZ + eZ) :=
    Nat.mul_le_mul_left (35 * (eZ + eZ)) hle
  have h2 : 35 * (eX + eZ) * (eX + eZ) < 35 * (eZ + eZ) * (eZ + eZ) :=
    Nat.lt_of_lt_of_le h2a h2b
  have h3a : 35 * (eX + eZ) * (eX + eZ) * (eX + eZ) < 35 * (eZ + eZ) * (eZ + eZ) * (eX + eZ) :=
    Nat.mul_lt_mul_of_pos_right h2 ha
  have h3b : 35 * (eZ + eZ) * (eZ + eZ) * (eX + eZ) ≤ 35 * (eZ + eZ) * (eZ + eZ) * (eZ + eZ) :=
    Nat.mul_le_mul_left (35 * (eZ + eZ) * (eZ + eZ)) hle
  exact Nat.lt_of_lt_of_le h3a h3b

/-- Under cat noise bias `eX < eZ` (`0 < q`), phase-only 15-ancilla magic distillation achieves
    strictly lower total logical failure than symmetric noise `eX = eZ`. -/
theorem biased_cat_phase_only_factory_strictly_lower
    (eX eZ q : Nat) (hq : 0 < q) (hbias : eX < eZ) :
    factoryPhaseOnlyNum15 eX eZ q < factoryPhaseOnlyNum15 eZ eZ q := by
  unfold factoryPhaseOnlyNum15
  have h15 : 0 < 15 := by decide
  have h1 : 15 * eX < 15 * eZ := Nat.mul_lt_mul_of_pos_left hbias h15
  have h2 : 15 * eX * q < 15 * eZ * q := Nat.mul_lt_mul_of_pos_right h1 hq
  have h3 : 15 * eX * q * q < 15 * eZ * q * q := Nat.mul_lt_mul_of_pos_right h2 hq
  exact Nat.add_lt_add_left h3 (35 * eZ * eZ * eZ)

/-- Biased-cat phase-only net distillation suppression: when `0 < eZ`, `6 * eZ ≤ q`, and
    exponential cat bit-flip suppression satisfies `15 * eX * q² < eZ³` (`15 p_X < p_Z³`),
    total logical failure `35 p_Z³ + 15 p_X` is strictly smaller than raw phase error `p_Z`
    without 2D `X`-code concatenation. -/
theorem biased_cat_phase_only_net_suppression
    (eX eZ q : Nat) (_heZ : 0 < eZ) (hsub : 6 * eZ ≤ q)
    (hcat : 15 * eX * q * q < eZ * eZ * eZ) :
    factoryPhaseOnlyNum15 eX eZ q < eZ * q * q := by
  unfold factoryPhaseOnlyNum15
  have hlt : 35 * eZ * eZ * eZ + 15 * eX * q * q < 35 * eZ * eZ * eZ + eZ * eZ * eZ :=
    Nat.add_lt_add_left hcat (35 * eZ * eZ * eZ)
  have h36 : 35 * eZ * eZ * eZ + eZ * eZ * eZ = 36 * eZ * eZ * eZ := by
    have hcube : ∀ n : Nat, n * eZ * eZ * eZ = n * (eZ * eZ * eZ) := by
      intro n
      rw [Nat.mul_assoc n eZ eZ, Nat.mul_assoc n (eZ * eZ) eZ]
    rw [hcube 35, hcube 36]
    have h1 : eZ * eZ * eZ = 1 * (eZ * eZ * eZ) := by rw [Nat.one_mul]
    conv => lhs; rhs; rw [h1]
    rw [← Nat.add_mul 35 1 (eZ * eZ * eZ)]
  have hid : 36 * eZ * eZ * eZ = eZ * (6 * eZ) * (6 * eZ) :=
    calc 36 * eZ * eZ * eZ
      _ = (6 * 6) * eZ * eZ * eZ       := rfl
      _ = (6 * (6 * eZ)) * eZ * eZ     := by rw [Nat.mul_assoc 6 6 eZ]
      _ = ((6 * eZ) * 6) * eZ * eZ     := by rw [Nat.mul_comm 6 (6 * eZ)]
      _ = (6 * eZ) * (6 * eZ) * eZ     := by rw [Nat.mul_assoc (6 * eZ) 6 eZ]
      _ = eZ * ((6 * eZ) * (6 * eZ))   := by rw [Nat.mul_comm ((6 * eZ) * (6 * eZ)) eZ]
      _ = eZ * (6 * eZ) * (6 * eZ)     := by rw [← Nat.mul_assoc eZ (6 * eZ) (6 * eZ)]
  have hle1 : eZ * (6 * eZ) ≤ eZ * q := Nat.mul_le_mul_left eZ hsub
  have hle2 : eZ * (6 * eZ) * (6 * eZ) ≤ eZ * q * q := Nat.mul_le_mul hle1 hsub
  rw [h36, hid] at hlt
  exact Nat.lt_of_lt_of_le hlt hle2

/-- Negative Control `NC-W12-02b` (Part 1 — Symmetric Noise Destroys Phase-Only Factory):
    under symmetric depolarizing bit-flip noise `eX = eZ > 0` (`0 < q`), phase-only magic
    protection always exceeds the raw single-qubit error `eZ * q² < factoryPhaseOnlyNum15 eZ eZ q`
    regardless of how small `eZ / q` is, because unencoded bit-flips contribute `15 p_Z > p_Z`. -/
theorem nc_w12_02b_symmetric_noise_breaks_phase_only_factory
    (eZ q : Nat) (heZ : 0 < eZ) (hq : 0 < q) :
    eZ * q * q < factoryPhaseOnlyNum15 eZ eZ q := by
  unfold factoryPhaseOnlyNum15
  have h1_15 : 1 < 15 := by decide
  have h1 : 1 * eZ < 15 * eZ := Nat.mul_lt_mul_of_pos_right h1_15 heZ
  rw [Nat.one_mul] at h1
  have h2 : eZ * q < 15 * eZ * q := Nat.mul_lt_mul_of_pos_right h1 hq
  have h3 : eZ * q * q < 15 * eZ * q * q := Nat.mul_lt_mul_of_pos_right h2 hq
  have h4 : 15 * eZ * q * q ≤ 35 * eZ * eZ * eZ + 15 * eZ * q * q :=
    Nat.le_add_left (15 * eZ * q * q) (35 * eZ * eZ * eZ)
  exact Nat.lt_of_lt_of_le h3 h4

/-- Negative Control `NC-W12-02b` (Part 2 — `8×` Cubic Inflation under Symmetric Two-Channel Noise):
    replacing pure-phase cat noise `(0, eZ)` by symmetric two-channel noise `(eZ, eZ)` inflates
    the cubic distillation term by an exact factor of `2³ = 8`. -/
theorem nc_w12_02b_symmetric_depolarizing_8x_cubic_inflation (eZ : Nat) :
    35 * (eZ + eZ) * (eZ + eZ) * (eZ + eZ) = 8 * (35 * eZ * eZ * eZ) := by
  have hpull2 : ∀ a x : Nat, a * (2 * x) = (a * 2) * x := by
    intro a x
    rw [← Nat.mul_assoc a 2 x]
  have hswap2 : ∀ a x : Nat, (a * x) * 2 = (a * 2) * x := by
    intro a x
    rw [Nat.mul_assoc a x 2, Nat.mul_comm x 2, ← Nat.mul_assoc a 2 x]
  rw [← Nat.two_mul eZ]
  rw [hpull2 35 eZ]
  rw [hpull2 (35 * 2 * eZ) eZ, hswap2 (35 * 2) eZ]
  rw [hpull2 (35 * 2 * 2 * eZ * eZ) eZ, hswap2 (35 * 2 * 2 * eZ) eZ, hswap2 (35 * 2 * 2) eZ]
  have h70 : 35 * 2 * 2 * 2 = 8 * 35 := by decide
  rw [h70]
  rw [Nat.mul_assoc 8 35 eZ, Nat.mul_assoc 8 (35 * eZ) eZ, Nat.mul_assoc 8 (35 * eZ * eZ) eZ]

/-- Spacetime qubit-cycle overhead theorem (Gouzien et al. `arXiv:2302.06639`, Ruiz et al. `arXiv:2401.09541`):
    for every nontrivial phase code distance `2 ≤ dZ`, the 1D repetition-cat magic factory uses strictly
    fewer qubit-cycles than a symmetric 2D surface-code magic factory (`1,365 < 10,185` at `dZ = 7`). -/
theorem biased_cat_spacetime_volume_strictly_smaller (dZ : Nat) (hd : 2 ≤ dZ) :
    catFactorySpacetimeVol dZ < surfaceFactorySpacetimeVol dZ ∧
    catFactorySpacetimeVol 7 = 1365 ∧
    surfaceFactorySpacetimeVol 7 = 10185 := by
  refine ⟨?_, by decide, by decide⟩
  unfold catFactorySpacetimeVol surfaceFactorySpacetimeVol
  have hd_pos : 0 < dZ := Nat.lt_of_lt_of_le (by decide : 0 < 2) hd
  have hd_gt1 : 1 < dZ := Nat.lt_of_lt_of_le (by decide : 1 < 2) hd
  have h2d_pos : 0 < 2 * dZ := Nat.mul_pos (by decide : 0 < 2) hd_pos
  have hmul : 2 * dZ < 2 * dZ * dZ := by
    have h1 : (2 * dZ) * 1 < (2 * dZ) * dZ := Nat.mul_lt_mul_of_pos_left hd_gt1 h2d_pos
    rw [Nat.mul_one] at h1
    exact h1
  have hsub1 : 2 * dZ - 1 < 2 * dZ * dZ - 1 :=
    Nat.pred_lt_pred (Nat.ne_of_gt h2d_pos) hmul
  have h15 : 15 * (2 * dZ - 1) < 15 * (2 * dZ * dZ - 1) :=
    Nat.mul_lt_mul_of_pos_left hsub1 (by decide : 0 < 15)
  exact Nat.mul_lt_mul_of_pos_right h15 hd_pos

end SocrateAI.CatCircuits.MagicDistillation
