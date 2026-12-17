/-
  Wave 6 (QC4-P4 / Q4-12) — 2D Product Code H₈ [8, 4, 4] ⊗ Rep₅ [5, 1, 5]
  on the 5 × 8 = 40-Cat-Qubit Grid (Felis EMU:40Q:PHYSICAL_CATS) and
  Zero-Multiplier Damped Min-Sum Check-to-Variable Extrinsic Message Passing.

  Standalone Mathlib-free Lean 4.34.1 module (proposed tier A — awaiting H-TIER):
  - Zero imports (compiles standalone with `lean ProductCodeLDPCCat.lean`).
  - Depends solely on standard Lean kernel axioms within
    `{propext, Classical.choice, Quot.sound}`.
-/

namespace CatCircuits.ProductCodeLDPCCat

/-! ============================================================================
1. 2D PRODUCT CODE H₈ [8, 4, 4] ⊗ Rep₅ [5, 1, 5] ON THE 5 × 8 = 40-QUBIT GRID
   (`Felis` `EMU:40Q:PHYSICAL_CATS`, `[n = 40, k = 4, d = 20]`)
============================================================================ -/

/-- Systematic generator and self-dual parity-check matrix `G = [I₄ | J₄ - I₄]`
    of the extended Hamming code `H₈ = [8, 4, 4]`. -/
def G_H8 : Fin 4 → Fin 8 → Bool
  | 0, 0 => true  | 0, 1 => false | 0, 2 => false | 0, 3 => false
  | 0, 4 => false | 0, 5 => true  | 0, 6 => true  | 0, 7 => true
  | 1, 0 => false | 1, 1 => true  | 1, 2 => false | 1, 3 => false
  | 1, 4 => true  | 1, 5 => false | 1, 6 => true  | 1, 7 => true
  | 2, 0 => false | 2, 1 => false | 2, 2 => true  | 2, 3 => false
  | 2, 4 => true  | 2, 5 => true  | 2, 6 => false | 2, 7 => true
  | 3, 0 => false | 3, 1 => false | 3, 2 => false | 3, 3 => true
  | 3, 4 => true  | 3, 5 => true  | 3, 6 => true  | 3, 7 => false

/-- Binary inner product modulo 2 on 8-bit row vectors over `GF(2)`. -/
def dotMod2_8 (u v : Fin 8 → Bool) : Bool :=
  xor
    (xor (xor (u 0 && v 0) (u 1 && v 1)) (xor (u 2 && v 2) (u 3 && v 3)))
    (xor (xor (u 4 && v 4) (u 5 && v 5)) (xor (u 6 && v 6) (u 7 && v 7)))

/-- Encode a 4-bit logical message `m : Fin 4 → Bool` into an 8-bit `H₈ = [8, 4, 4]` row codeword. -/
def encodeH8Row (m : Fin 4 → Bool) (c : Fin 8) : Bool :=
  xor (xor (m 0 && G_H8 0 c) (m 1 && G_H8 1 c))
      (xor (m 2 && G_H8 2 c) (m 3 && G_H8 3 c))

/-- Compute the 4-bit `H₈` parity-check syndrome of an 8-bit row vector. -/
def syndromeH8Row (row : Fin 8 → Bool) (i : Fin 4) : Bool :=
  dotMod2_8 (G_H8 i) row

/-- Bijection from `Fin 16` (`0..15`) to 4-bit logical message vectors `Fin 4 → Bool`. -/
def msg4FromFin16 (k : Fin 16) : Fin 4 → Bool :=
  fun i => (k.val / (2 ^ i.val)) % 2 == 1

/-- Physical `5 × 8 = 40`-cat-qubit 2D register matching `Felis` `EMU:40Q:PHYSICAL_CATS`. -/
abbrev Grid5x8 : Type := Fin 5 → Fin 8 → Bool

/-- Encode a 4-bit logical word into the 40-qubit 2D product code `H₈ [8, 4, 4] ⊗ Rep₅ [5, 1, 5]`
    by repeating the 8-bit `H₈` row codeword across all 5 vertical rows. -/
def encodeProduct40 (m : Fin 4 → Bool) : Grid5x8 :=
  fun _r c => encodeH8Row m c

/-- Boolean test that all 4 `H₈` parity checks on a single 8-qubit row vanish. -/
def rowSyndromeZero (row : Fin 8 → Bool) : Bool :=
  !(syndromeH8Row row 0) && !(syndromeH8Row row 1) &&
  !(syndromeH8Row row 2) && !(syndromeH8Row row 3)

/-- Conjunction of all `5 × 4 = 20` horizontal `H₈` row syndrome checks on `Grid5x8`. -/
def allRowSyndromesZero (G : Grid5x8) : Bool :=
  rowSyndromeZero (G 0) && rowSyndromeZero (G 1) &&
  rowSyndromeZero (G 2) && rowSyndromeZero (G 3) &&
  rowSyndromeZero (G 4)

/-- Conjunction of the 4 independent vertical repetition checks `xor (G 0 c) (G r c) == false`
    (`r ∈ {1, 2, 3, 4}`) on column `c : Fin 8`. -/
def colParityConsistentAt (G : Grid5x8) (c : Fin 8) : Bool :=
  (xor (G 0 c) (G 1 c) == false) &&
  (xor (G 0 c) (G 2 c) == false) &&
  (xor (G 0 c) (G 3 c) == false) &&
  (xor (G 0 c) (G 4 c) == false)

/-- Conjunction of all `4 × 8 = 32` vertical repetition parity checks across the 8 columns. -/
def allColParityConsistent (G : Grid5x8) : Bool :=
  colParityConsistentAt G 0 && colParityConsistentAt G 1 &&
  colParityConsistentAt G 2 && colParityConsistentAt G 3 &&
  colParityConsistentAt G 4 && colParityConsistentAt G 5 &&
  colParityConsistentAt G 6 && colParityConsistentAt G 7

/-- Convert a Boolean bit into `0` or `1` as a natural number. -/
def bitNat (b : Bool) : Nat :=
  if b then 1 else 0

/-- Hamming weight of a single 8-qubit row (`0..8`). -/
def weightRow8 (row : Fin 8 → Bool) : Nat :=
  bitNat (row 0) + bitNat (row 1) + bitNat (row 2) + bitNat (row 3) +
  bitNat (row 4) + bitNat (row 5) + bitNat (row 6) + bitNat (row 7)

/-- Total Hamming weight across all `5 × 8 = 40` physical cat qubits of `Grid5x8`. -/
def weight40 (G : Grid5x8) : Nat :=
  weightRow8 (G 0) + weightRow8 (G 1) + weightRow8 (G 2) +
  weightRow8 (G 3) + weightRow8 (G 4)

/-- Pointwise `GF(2)` XOR superposition of two `5 × 8` grids (codeword plus error pattern). -/
def xorGrid (A B : Grid5x8) : Grid5x8 :=
  fun r c => xor (A r c) (B r c)

/-- Single-qubit phase/bit-flip error supported uniquely at 2D grid coordinate `(r0, c0)`. -/
def errGrid (r0 : Fin 5) (c0 : Fin 8) : Grid5x8 :=
  fun r c => (r == r0) && (c == c0)

/-- Vertical double-error pattern supported on rows `r1` and `r2` inside a single column `c0`. -/
def twoColErrGrid (r1 r2 : Fin 5) (c0 : Fin 8) : Grid5x8 :=
  fun r c => (c == c0) && ((r == r1) || (r == r2))

/-- Vertical triple-error pattern supported on rows `r1`, `r2`, `r3` inside a single column `c0`. -/
def threeColErrGrid (r1 r2 r3 : Fin 5) (c0 : Fin 8) : Grid5x8 :=
  fun r c => (c == c0) && ((r == r1) || (r == r2) || (r == r3))

/-- Vertical Hamming weight (`0..5`) of column `c : Fin 8` across the 5 rows. -/
def colWeight5 (G : Grid5x8) (c : Fin 8) : Nat :=
  bitNat (G 0 c) + bitNat (G 1 c) + bitNat (G 2 c) + bitNat (G 3 c) + bitNat (G 4 c)

/-- 5-row vertical majority vote (`Rep₅ [5, 1, 5]`) at column `c : Fin 8`:
    outputs `true` iff at least 3 of the 5 rows in column `c` are `true`. -/
def colMajority5 (G : Grid5x8) (c : Fin 8) : Bool :=
  decide (3 ≤ colWeight5 G c)

/-- Test whether the 4-bit `H₈` syndrome of `row` coincides with column `c` of `G_H8`. -/
def syndromeMatchesH8Col (row : Fin 8 → Bool) (c : Fin 8) : Bool :=
  (syndromeH8Row row 0 == G_H8 0 c) &&
  (syndromeH8Row row 1 == G_H8 1 c) &&
  (syndromeH8Row row 2 == G_H8 2 c) &&
  (syndromeH8Row row 3 == G_H8 3 c)

/-- Decode the unique column index `c0 : Fin 8` of a single-qubit error in `row`
    from its 4-bit `H₈` syndrome. -/
def decodeH8SingleErrorCol (row : Fin 8 → Bool) : Option (Fin 8) :=
  (List.finRange 8).find? (fun c => syndromeMatchesH8Col row c)

/-- Decode the faulty row index `r0 : Fin 5` as the row with non-vanishing `H₈` syndrome. -/
def decodeFaultyRow5 (G : Grid5x8) : Option (Fin 5) :=
  (List.finRange 5).find? (fun r => !(rowSyndromeZero (G r)))

/-- Self-orthogonality `G · Gᵀ = 0 (mod 2)` of the 4 rows of `G_H8`. -/
theorem h8_row_self_orthogonal :
    ∀ i j : Fin 4, dotMod2_8 (G_H8 i) (G_H8 j) = false := by
  decide

/-- All `5 × 4 = 20` horizontal `H₈` row checks vanish on every encoded 40-qubit product codeword. -/
theorem encodeProduct40_row_syndromes_zero :
    ∀ k : Fin 16, allRowSyndromesZero (encodeProduct40 (msg4FromFin16 k)) = true := by
  decide

/-- All `4 × 8 = 32` vertical repetition parity checks vanish on every encoded 40-qubit product codeword. -/
theorem encodeProduct40_col_parity_consistent :
    ∀ k : Fin 16, allColParityConsistent (encodeProduct40 (msg4FromFin16 k)) = true := by
  decide

/-- Helper equivalence on 5 Booleans: the 4 vertical parity checks `xor b0 br == false`
    vanish iff all 4 lower bits equal `b0`. -/
theorem xor_rep5_consistent_iff (b0 b1 b2 b3 b4 : Bool) :
    ((xor b0 b1 == false) && (xor b0 b2 == false) &&
     (xor b0 b3 == false) && (xor b0 b4 == false)) = true ↔
    (b1 = b0 ∧ b2 = b0 ∧ b3 = b0 ∧ b4 = b0) := by
  cases b0 <;> cases b1 <;> cases b2 <;> cases b3 <;> cases b4 <;> decide

/-- Helper projection for an 8-way Boolean conjunction `b0 && ... && b7 = true`. -/
theorem and8_eq_true (b0 b1 b2 b3 b4 b5 b6 b7 : Bool)
    (h : (b0 && b1 && b2 && b3 && b4 && b5 && b6 && b7) = true) :
    b0 = true ∧ b1 = true ∧ b2 = true ∧ b3 = true ∧
    b4 = true ∧ b5 = true ∧ b6 = true ∧ b7 = true := by
  cases b0; · cases h
  cases b1; · cases h
  cases b2; · cases h
  cases b3; · cases h
  cases b4; · cases h
  cases b5; · cases h
  cases b6; · cases h
  cases b7; · cases h
  exact ⟨rfl, rfl, rfl, rfl, rfl, rfl, rfl, rfl⟩

/-- Algebraic characterization over arbitrary `5 × 8` grids (`2⁴⁰` configurations):
    if `allColParityConsistent G = true`, then every row `r : Fin 5` equals row `0`
    across all 8 columns `c : Fin 8`. -/
theorem allColParityConsistent_implies_rows_equal
    (G : Grid5x8) (hCol : allColParityConsistent G = true) :
    ∀ r : Fin 5, ∀ c : Fin 8, G r c = G 0 c := by
  intro r c
  have hCols :=
    and8_eq_true
      (colParityConsistentAt G 0) (colParityConsistentAt G 1)
      (colParityConsistentAt G 2) (colParityConsistentAt G 3)
      (colParityConsistentAt G 4) (colParityConsistentAt G 5)
      (colParityConsistentAt G 6) (colParityConsistentAt G 7) hCol
  have hAt : colParityConsistentAt G c = true := by
    match c with
    | ⟨0, _⟩ => exact hCols.1
    | ⟨1, _⟩ => exact hCols.2.1
    | ⟨2, _⟩ => exact hCols.2.2.1
    | ⟨3, _⟩ => exact hCols.2.2.2.1
    | ⟨4, _⟩ => exact hCols.2.2.2.2.1
    | ⟨5, _⟩ => exact hCols.2.2.2.2.2.1
    | ⟨6, _⟩ => exact hCols.2.2.2.2.2.2.1
    | ⟨7, _⟩ => exact hCols.2.2.2.2.2.2.2
  unfold colParityConsistentAt at hAt
  have hEqs := (xor_rep5_consistent_iff (G 0 c) (G 1 c) (G 2 c) (G 3 c) (G 4 c)).mp hAt
  match r with
  | ⟨0, _⟩ => rfl
  | ⟨1, _⟩ => exact hEqs.1
  | ⟨2, _⟩ => exact hEqs.2.1
  | ⟨3, _⟩ => exact hEqs.2.2.1
  | ⟨4, _⟩ => exact hEqs.2.2.2

/-- Injectivity of `encodeProduct40 ∘ msg4FromFin16`: the 4 logical qubits map to
    `2⁴ = 16` pairwise distinct 40-qubit product codewords. -/
theorem encodeProduct40_injective :
    ∀ k1 k2 : Fin 16,
      (∀ r c, encodeProduct40 (msg4FromFin16 k1) r c = encodeProduct40 (msg4FromFin16 k2) r c) →
      k1 = k2 := by
  intro k1 k2 h
  have hSys : ∀ c : Fin 4,
      encodeProduct40 (msg4FromFin16 k1) 0 ⟨c.val, by omega⟩ =
      encodeProduct40 (msg4FromFin16 k2) 0 ⟨c.val, by omega⟩ :=
    fun c => h 0 ⟨c.val, by omega⟩
  revert k1 k2 hSys
  decide

/-- Every codeword of `H₈ [8, 4, 4] ⊗ Rep₅ [5, 1, 5]` has 40-qubit Hamming weight divisible by `20`. -/
theorem encodeProduct40_weight_divisible_by_20 :
    ∀ k : Fin 16, weight40 (encodeProduct40 (msg4FromFin16 k)) % 20 = 0 := by
  decide

/-- Minimum distance lower bound `d ≥ 20`: every nonzero encoded codeword (`k.val ≠ 0`)
    has 40-qubit Hamming weight at least `20 = 4 × 5`. -/
theorem encodeProduct40_min_distance_20 :
    ∀ k : Fin 16, k.val ≠ 0 → weight40 (encodeProduct40 (msg4FromFin16 k)) ≥ 20 := by
  decide

/-- Tightness of minimum distance `d = 20`: there exists a nonzero logical message whose
    encoded 40-qubit product codeword attains exact Hamming weight `20`. -/
theorem encodeProduct40_min_distance_tight :
    ∃ k : Fin 16, k.val ≠ 0 ∧ weight40 (encodeProduct40 (msg4FromFin16 k)) = 20 := by
  decide

/-- Exact count of minimum-weight codewords: `14` of the `16` codewords of `H₈ ⊗ Rep₅`
    have Hamming weight `20` (inheriting the `14` Steiner `S(3, 4, 8)` words of `H₈`). -/
theorem product40_weight20_count_14 :
    ((List.finRange 16).filter
      (fun k => weight40 (encodeProduct40 (msg4FromFin16 k)) == 20)).length = 14 := by
  decide

/-- Complete weight distribution `(1, 14, 1)` supported on `{0, 20, 40}` across all `16` codewords. -/
theorem product40_weight_distribution_1_14_1 :
    ((List.finRange 16).filter
      (fun k => weight40 (encodeProduct40 (msg4FromFin16 k)) == 0)).length = 1 ∧
    ((List.finRange 16).filter
      (fun k => weight40 (encodeProduct40 (msg4FromFin16 k)) == 20)).length = 14 ∧
    ((List.finRange 16).filter
      (fun k => weight40 (encodeProduct40 (msg4FromFin16 k)) == 40)).length = 1 := by
  decide

/-- Unique bounded-distance decoding radius `t = ⌊(20 - 1) / 2⌋ = 9` of `[40, 4, 20]`:
    for every error weight `t ≤ 9`, `2 * t + 1 ≤ 20`. -/
theorem product40_unique_decoding_radius_9 :
    ∀ t : Nat, t ≤ 9 → 2 * t + 1 ≤ 20 := by
  omega

/-- Exact 2D localization of any single-qubit error `errGrid r0 c0` across all `5 × 8 = 40`
    physical cat-qubit coordinates:
    (1) `r0` is the unique row with nonzero `H₈` row syndrome (`decodeFaultyRow5` returns `some r0`),
    (2) `c0` is the unique column matching the `H₈` single-error syndrome on row `r0`
        (`decodeH8SingleErrorCol` returns `some c0`), and
    (3) 5-row vertical majority vote `colMajority5` clears the error across all 8 columns and
        uniquely isolates `c0` against row `r0`. -/
theorem single_qubit_error_unique_2d_coord :
    ∀ r0 : Fin 5, ∀ c0 : Fin 8,
      let E := errGrid r0 c0
      (∀ r : Fin 5, rowSyndromeZero (E r) = decide (r ≠ r0)) ∧
      decodeFaultyRow5 E = some r0 ∧
      (∀ c : Fin 8, syndromeMatchesH8Col (E r0) c = decide (c = c0)) ∧
      decodeH8SingleErrorCol (E r0) = some c0 ∧
      (∀ c : Fin 8, colMajority5 E c = false) ∧
      (∀ c : Fin 8, xor (E r0 c) (colMajority5 E c) = decide (c = c0)) := by
  decide

/-- Core 5-row repetition majority lemma for a single error at row `r0 : Fin 5`:
    `colMajority5` recovers `b` and XORing row `r0` against `b` recovers `sameCol`. -/
theorem colMajority5_const_xor_one (b sameCol : Bool) :
    ∀ r0 : Fin 5,
      let col : Fin 5 → Bool := fun r => xor b (sameCol && (r == r0))
      decide (3 ≤ bitNat (col 0) + bitNat (col 1) + bitNat (col 2) +
                  bitNat (col 3) + bitNat (col 4)) = b ∧
      xor (col r0) b = sameCol := by
  cases b <;> cases sameCol <;> decide

/-- 1D `H₈` syndrome covariance across all `16` logical messages and all `8` error columns:
    an uncorrupted row (`hasErr = false`) has vanishing syndrome, whereas a single-bit flip at `c0`
    (`hasErr = true`) yields nonzero row syndrome and decodes uniquely to `some c0`. -/
theorem h8_encoded_plus_opt_err_row (hasErr : Bool) :
    ∀ k : Fin 16, ∀ c0 : Fin 8,
      let row : Fin 8 → Bool :=
        fun c => xor (encodeH8Row (msg4FromFin16 k) c) (hasErr && (c == c0))
      rowSyndromeZero row = !hasErr ∧
      (hasErr = true → decodeH8SingleErrorCol row = some c0) := by
  cases hasErr <;> decide

/-- Codeword-covariant single-error recovery across all `16` logical messages and all `40` coordinates:
    adding `errGrid r0 c0` to `encodeProduct40 (msg4FromFin16 k)` uniquely identifies `(r0, c0)`
    while `colMajority5` restores the exact encoded `H₈` codeword across all 8 columns. -/
theorem single_qubit_error_on_any_codeword_recovered
    (k : Fin 16) (r0 : Fin 5) (c0 : Fin 8) :
    let cw := encodeProduct40 (msg4FromFin16 k)
    let rx := xorGrid cw (errGrid r0 c0)
    decodeFaultyRow5 rx = some r0 ∧
    decodeH8SingleErrorCol (rx r0) = some c0 ∧
    (∀ c : Fin 8, colMajority5 rx c = cw 0 c) ∧
    (∀ c : Fin 8, xor (rx r0 c) (colMajority5 rx c) = (c == c0)) := by
  have hRowPred :
      (fun r : Fin 5 => !(rowSyndromeZero (xorGrid (encodeProduct40 (msg4FromFin16 k)) (errGrid r0 c0) r))) =
      (fun r : Fin 5 => (r == r0)) := by
    funext r
    have h1 := (h8_encoded_plus_opt_err_row (r == r0) k c0).1
    unfold xorGrid encodeProduct40 errGrid
    rw [h1, Bool.not_not]
  have hFind : ∀ t : Fin 5, ((List.finRange 5).find? (fun r : Fin 5 => (r == t))) = some t := by
    decide
  have hSelfRow : (r0 == r0) = true := by simp
  refine ⟨?_, ?_, ?_, ?_⟩
  · unfold decodeFaultyRow5
    rw [hRowPred]
    exact hFind r0
  · have h2 := (h8_encoded_plus_opt_err_row true k c0).2 rfl
    have hEqRow :
        xorGrid (encodeProduct40 (msg4FromFin16 k)) (errGrid r0 c0) r0 =
        (fun c => xor (encodeH8Row (msg4FromFin16 k) c) (true && (c == c0))) := by
      funext c
      unfold xorGrid encodeProduct40 errGrid
      rw [hSelfRow]
    rw [hEqRow]
    exact h2
  · intro c
    have hMaj := (colMajority5_const_xor_one (encodeH8Row (msg4FromFin16 k) c) (c == c0) r0).1
    have hComm :
        ∀ r : Fin 5,
          xorGrid (encodeProduct40 (msg4FromFin16 k)) (errGrid r0 c0) r c =
          xor (encodeH8Row (msg4FromFin16 k) c) ((c == c0) && (r == r0)) := by
      intro r
      unfold xorGrid encodeProduct40 errGrid
      rw [Bool.and_comm]
    unfold colMajority5 colWeight5
    rw [hComm 0, hComm 1, hComm 2, hComm 3, hComm 4]
    exact hMaj
  · intro c
    have hOne := colMajority5_const_xor_one (encodeH8Row (msg4FromFin16 k) c) (c == c0) r0
    have hComm :
        ∀ r : Fin 5,
          xorGrid (encodeProduct40 (msg4FromFin16 k)) (errGrid r0 c0) r c =
          xor (encodeH8Row (msg4FromFin16 k) c) ((c == c0) && (r == r0)) := by
      intro r
      unfold xorGrid encodeProduct40 errGrid
      rw [Bool.and_comm]
    unfold colMajority5 colWeight5
    rw [hComm 0, hComm 1, hComm 2, hComm 3, hComm 4, hOne.1]
    have hAtR0 := hComm r0
    -- rewrite rx r0 c if r0 was not among 0..4 syntactically
    change xor (xorGrid (encodeProduct40 (msg4FromFin16 k)) (errGrid r0 c0) r0 c)
      (encodeH8Row (msg4FromFin16 k) c) = (c == c0)
    rw [hAtR0]
    exact hOne.2

/-- Core 5-row repetition majority lemma: flipping at most 2 distinct positions `r1 ≠ r2`
    of a constant-`b` 5-bit column preserves majority output `b`. -/
theorem colMajority5_const_xor_two (b sameCol : Bool) :
    ∀ r1 r2 : Fin 5, r1 ≠ r2 →
      let col : Fin 5 → Bool := fun r => xor b (sameCol && ((r == r1) || (r == r2)))
      decide (3 ≤ bitNat (col 0) + bitNat (col 1) + bitNat (col 2) +
                  bitNat (col 3) + bitNat (col 4)) = b := by
  cases b <;> cases sameCol <;> decide

/-- For any 4-bit logical message `m`, any column `c0 : Fin 8`, and any 2 distinct faulty rows
    `r1 ≠ r2` flipped in column `c0`, 5-row vertical majority vote `colMajority5` restores
    the exact encoded bit `encodeProduct40 m 0 c` at every column `c : Fin 8`. -/
theorem two_errors_same_column_recovered_by_colMajority5
    (m : Fin 4 → Bool) (c0 : Fin 8) (r1 r2 : Fin 5) (hNe : r1 ≠ r2) (c : Fin 8) :
    colMajority5 (xorGrid (encodeProduct40 m) (twoColErrGrid r1 r2 c0)) c =
      encodeProduct40 m 0 c := by
  exact colMajority5_const_xor_two (encodeH8Row m c) (c == c0) r1 r2 hNe

/-- Core 5-row repetition majority inversion lemma under 3 distinct flips `a1 < a2 < a3`. -/
theorem colMajority5_const_xor_three (b : Bool) :
    ∀ a1 a2 a3 : Fin 5, a1 < a2 → a2 < a3 →
      let col : Fin 5 → Bool := fun r => xor b (true && ((r == a1) || (r == a2) || (r == a3)))
      decide (3 ≤ bitNat (col 0) + bitNat (col 1) + bitNat (col 2) +
                  bitNat (col 3) + bitNat (col 4)) = !b := by
  cases b <;> decide

/-- Sharpness of the 5-row vertical repetition radius (`t_col = 2` negative control):
    3 distinct flips `r1 < r2 < r3` in column `c0` invert `colMajority5` at column `c0`. -/
theorem three_errors_same_column_flips_colMajority5
    (m : Fin 4 → Bool) (c0 : Fin 8) (r1 r2 r3 : Fin 5)
    (h12 : r1 < r2) (h23 : r2 < r3) :
    colMajority5 (xorGrid (encodeProduct40 m) (threeColErrGrid r1 r2 r3 c0)) c0 =
      !(encodeProduct40 m 0 c0) := by
  have hSelf : (c0 == c0) = true := by simp
  unfold colMajority5 colWeight5 xorGrid encodeProduct40 threeColErrGrid
  rw [hSelf]
  exact colMajority5_const_xor_three (encodeH8Row m c0) r1 r2 r3 h12 h23

/-! ============================================================================
2. ZERO-MULTIPLIER DAMPED MIN-SUM CHECK-TO-VARIABLE EXTRINSIC MESSAGE PASSING
   (`dampedShift4`, `extrinsicMag4`, `extrinsicSign4`, `extrinsicMsg4`)
============================================================================ -/

/-- Multiplier-free `3/4` shift-subtract damping `m - (m >> 2)` modeled in exact `Nat`
    arithmetic as `m - m / 4` (`0` hardware DSP multipliers). -/
def dampedShift4 (m : Nat) : Nat :=
  m - m / 4

/-- Zero maps to zero under shift-subtract damping `dampedShift4`. -/
theorem dampedShift4_zero :
    dampedShift4 0 = 0 := by
  unfold dampedShift4
  omega

/-- Shift-subtract damping is contractive (`dampedShift4 m ≤ m` for all `m : Nat`). -/
theorem dampedShift4_le (m : Nat) :
    dampedShift4 m ≤ m := by
  unfold dampedShift4
  omega

/-- Monotonicity of shift-subtract damping `m - m / 4` across all `a ≤ b` in `Nat`. -/
theorem dampedShift4_monotone (a b : Nat) (h : a ≤ b) :
    dampedShift4 a ≤ dampedShift4 b := by
  unfold dampedShift4
  omega

/-- Strict positivity preservation above floor `2`: any magnitude `m ≥ 2` remains `≥ 1`
    after `dampedShift4` (avoiding premature LLR collapse to zero). -/
theorem dampedShift4_pos_of_ge_two (m : Nat) (h : 2 ≤ m) :
    1 ≤ dampedShift4 m := by
  unfold dampedShift4
  omega

/-- Minimum of three natural numbers via nested `Nat.min`. -/
def min3Nat (a b c : Nat) : Nat :=
  Nat.min a (Nat.min b c)

/-- Degree-4 check-to-variable damped Min-Sum extrinsic magnitude:
    applies `dampedShift4` to the minimum of the 3 neighbor magnitudes `j ≠ target`. -/
def extrinsicMag4 (m0 m1 m2 m3 : Nat) (target : Fin 4) : Nat :=
  match target with
  | ⟨0, _⟩ => dampedShift4 (min3Nat m1 m2 m3)
  | ⟨1, _⟩ => dampedShift4 (min3Nat m0 m2 m3)
  | ⟨2, _⟩ => dampedShift4 (min3Nat m0 m1 m3)
  | ⟨3, _⟩ => dampedShift4 (min3Nat m0 m1 m2)

/-- Degree-4 check-to-variable extrinsic sign bit (`false` = `+1` favoring bit `0`,
    `true` = `-1` favoring bit `1`): XOR of the 3 neighbor sign bits `j ≠ target`. -/
def extrinsicSign4 (s0 s1 s2 s3 : Bool) (target : Fin 4) : Bool :=
  match target with
  | ⟨0, _⟩ => xor (xor s1 s2) s3
  | ⟨1, _⟩ => xor (xor s0 s2) s3
  | ⟨2, _⟩ => xor (xor s0 s1) s3
  | ⟨3, _⟩ => xor (xor s0 s1) s2

/-- Extract the sign bit (`true` iff `x < 0`) of a signed integer LLR `x : Int`. -/
def llrSign (x : Int) : Bool :=
  decide (x < 0)

/-- Extract the nonnegative magnitude `|x|` of a signed integer LLR `x : Int`. -/
def llrMag (x : Int) : Nat :=
  x.natAbs

/-- Reconstruct a signed integer LLR from its sign bit `s` (`true` => negative) and magnitude `m`. -/
def signedFromSignMag (s : Bool) (m : Nat) : Int :=
  if s then -(m : Int) else (m : Int)

/-- Degree-4 check-to-variable zero-multiplier damped Min-Sum signed integer message (`Int`). -/
def extrinsicMsg4 (x0 x1 x2 x3 : Int) (target : Fin 4) : Int :=
  signedFromSignMag
    (extrinsicSign4 (llrSign x0) (llrSign x1) (llrSign x2) (llrSign x3) target)
    (extrinsicMag4 (llrMag x0) (llrMag x1) (llrMag x2) (llrMag x3) target)

/-- Replace entry `target : Fin 4` of a 4-tuple of magnitudes `(m0, m1, m2, m3)` with `mNew`. -/
def updateTuple4Mag (m0 m1 m2 m3 : Nat) (target : Fin 4) (mNew : Nat) :
    Nat × Nat × Nat × Nat :=
  match target with
  | ⟨0, _⟩ => (mNew, m1, m2, m3)
  | ⟨1, _⟩ => (m0, mNew, m2, m3)
  | ⟨2, _⟩ => (m0, m1, mNew, m3)
  | ⟨3, _⟩ => (m0, m1, m2, mNew)

/-- Evaluate `extrinsicMag4` on a 4-tuple of magnitudes `(m0, m1, m2, m3)`. -/
def extrinsicMag4Tuple (t : Nat × Nat × Nat × Nat) (target : Fin 4) : Nat :=
  match t with
  | (m0, m1, m2, m3) => extrinsicMag4 m0 m1 m2 m3 target

/-- Replace entry `target : Fin 4` of a 4-tuple of sign bits `(s0, s1, s2, s3)` with `sNew`. -/
def updateTuple4Sign (s0 s1 s2 s3 : Bool) (target : Fin 4) (sNew : Bool) :
    Bool × Bool × Bool × Bool :=
  match target with
  | ⟨0, _⟩ => (sNew, s1, s2, s3)
  | ⟨1, _⟩ => (s0, sNew, s2, s3)
  | ⟨2, _⟩ => (s0, s1, sNew, s3)
  | ⟨3, _⟩ => (s0, s1, s2, sNew)

/-- Evaluate `extrinsicSign4` on a 4-tuple of sign bits `(s0, s1, s2, s3)`. -/
def extrinsicSign4Tuple (t : Bool × Bool × Bool × Bool) (target : Fin 4) : Bool :=
  match t with
  | (s0, s1, s2, s3) => extrinsicSign4 s0 s1 s2 s3 target

/-- Replace entry `target : Fin 4` of a 4-tuple of signed integer LLRs `(x0, x1, x2, x3)` with `xNew`. -/
def updateTuple4Msg (x0 x1 x2 x3 : Int) (target : Fin 4) (xNew : Int) :
    Int × Int × Int × Int :=
  match target with
  | ⟨0, _⟩ => (xNew, x1, x2, x3)
  | ⟨1, _⟩ => (x0, xNew, x2, x3)
  | ⟨2, _⟩ => (x0, x1, xNew, x3)
  | ⟨3, _⟩ => (x0, x1, x2, xNew)

/-- Evaluate `extrinsicMsg4` on a 4-tuple of signed integer LLRs `(x0, x1, x2, x3)`. -/
def extrinsicMsg4Tuple (t : Int × Int × Int × Int) (target : Fin 4) : Int :=
  match t with
  | (x0, x1, x2, x3) => extrinsicMsg4 x0 x1 x2 x3 target

/-- Exact extrinsic magnitude self-independence: modifying variable `target`'s own input
    magnitude to any `mNew : Nat` leaves the check-to-variable magnitude sent to `target`
    identically unchanged across all `target : Fin 4`. -/
theorem extrinsicMag4_independent_of_self
    (m0 m1 m2 m3 mNew : Nat) (target : Fin 4) :
    extrinsicMag4Tuple (updateTuple4Mag m0 m1 m2 m3 target mNew) target =
      extrinsicMag4 m0 m1 m2 m3 target := by
  match target with
  | ⟨0, _⟩ => rfl
  | ⟨1, _⟩ => rfl
  | ⟨2, _⟩ => rfl
  | ⟨3, _⟩ => rfl

/-- Exact extrinsic sign self-independence: modifying variable `target`'s own input sign
    to any `sNew : Bool` leaves the check-to-variable sign sent to `target` identically unchanged. -/
theorem extrinsicSign4_independent_of_self
    (s0 s1 s2 s3 sNew : Bool) (target : Fin 4) :
    extrinsicSign4Tuple (updateTuple4Sign s0 s1 s2 s3 target sNew) target =
      extrinsicSign4 s0 s1 s2 s3 target := by
  match target with
  | ⟨0, _⟩ => rfl
  | ⟨1, _⟩ => rfl
  | ⟨2, _⟩ => rfl
  | ⟨3, _⟩ => rfl

/-- Full signed extrinsic message self-independence: modifying variable `target`'s own signed LLR
    to any `xNew : Int` leaves `extrinsicMsg4` at `target` identically unchanged. -/
theorem extrinsicMsg4_independent_of_self
    (x0 x1 x2 x3 xNew : Int) (target : Fin 4) :
    extrinsicMsg4Tuple (updateTuple4Msg x0 x1 x2 x3 target xNew) target =
      extrinsicMsg4 x0 x1 x2 x3 target := by
  match target with
  | ⟨0, _⟩ => rfl
  | ⟨1, _⟩ => rfl
  | ⟨2, _⟩ => rfl
  | ⟨3, _⟩ => rfl

/-- Two-minimum `(min₁, min₂)` hardware decomposition of degree-4 check nodes:
    when `m0 ≤ m1 ≤ m2 ≤ m3`, argmin node `0` receives the damped second minimum
    `dampedShift4 m1`, whereas non-argmin nodes `1, 2, 3` receive the damped first minimum
    `dampedShift4 m0`. -/
theorem extrinsicMag4_two_min_split
    (m0 m1 m2 m3 : Nat)
    (h01 : m0 ≤ m1) (h12 : m1 ≤ m2) (h23 : m2 ≤ m3) :
    extrinsicMag4 m0 m1 m2 m3 0 = dampedShift4 m1 ∧
    extrinsicMag4 m0 m1 m2 m3 1 = dampedShift4 m0 ∧
    extrinsicMag4 m0 m1 m2 m3 2 = dampedShift4 m0 ∧
    extrinsicMag4 m0 m1 m2 m3 3 = dampedShift4 m0 := by
  refine ⟨congrArg dampedShift4 ?_, congrArg dampedShift4 ?_,
          congrArg dampedShift4 ?_, congrArg dampedShift4 ?_⟩ <;>
    (unfold min3Nat Nat.min; omega)

/-- Concrete Wave 6 (`QC4-P4`) degree-4 check-node witness:
    input LLR tuple `(-4, 12, 20, -16)` maps to damped extrinsic output `(-9, 3, 3, -3)`. -/
theorem extrinsicMsg4_wave6_witness :
    extrinsicMsg4 (-4) 12 20 (-16) 0 = -9 ∧
    extrinsicMsg4 (-4) 12 20 (-16) 1 = 3 ∧
    extrinsicMsg4 (-4) 12 20 (-16) 2 = 3 ∧
    extrinsicMsg4 (-4) 12 20 (-16) 3 = -3 := by
  decide

/-- Naive non-extrinsic global minimum across all 4 check variables (including `target` itself). -/
def naiveGlobalMin4 (m0 m1 m2 m3 : Nat) : Nat :=
  dampedShift4 (Nat.min m0 (Nat.min m1 (Nat.min m2 m3)))

/-- Negative Control `NC-LEAN-W11A-03`: replacing extrinsic neighbor minimum by `naiveGlobalMin4`
    creates self-feedback (`3 ≠ 0`) when `target = 0`'s own magnitude drops from `4` to `0`. -/
theorem naiveGlobalMin4_violates_extrinsic_independence :
    naiveGlobalMin4 4 12 20 16 ≠ naiveGlobalMin4 0 12 20 16 := by
  decide

/-- Explicit numerical contrast for `NC-LEAN-W11A-03`: `naiveGlobalMin4` collapses from `3` to `0`
    under self-perturbation `4 → 0`, whereas `extrinsicMag4 ... 0` remains invariant at `9`. -/
theorem naiveGlobalMin4_vs_extrinsicMag4_contrast :
    naiveGlobalMin4 4 12 20 16 = 3 ∧
    naiveGlobalMin4 0 12 20 16 = 0 ∧
    extrinsicMag4 4 12 20 16 0 = 9 ∧
    extrinsicMag4 0 12 20 16 0 = 9 := by
  decide

end CatCircuits.ProductCodeLDPCCat
