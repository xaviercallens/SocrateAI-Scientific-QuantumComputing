/-
  CatCircuits/AstrolabeFpgaPipelineEquiv.lean
  Wave 12 (QC-W12-RTL-DISTILL-LEAN-ORACLE / Q4-16) — Formal Bit-Exact Equivalence,
  Voronoi Covering Radius Bound, and Signed 16-Bit Overflow-Freedom for the
  2-Stage Synthesizable Verilog-2005 Astrolabe-QEC E₈ Hardware Decoder
  (`solvers/astrolabe_qec/rtl/astrolabe_e8_decoder.v`).

  Main results certified by the Lean 4.34.1 kernel:
  1. Balanced 3-level parallel comparator tree `treeArgmax8` equals sequential
     left-fold `argmaxAbsErr` across all `e : Vec8` via associativity of strict
     left-biased pair comparison (`cmpPair_assoc`), whereas non-strict right-biased
     tie-breaking `≥` (`NC-W12-01a`) selects a distinct coordinate and alters the
     decoded lattice vector on multi-tie and deep-hole inputs.
  2. Post-flip residual confinement `|y_k - 2 w_k| ≤ 4` holds across all `y ∈ ℤ⁸`
     for both cosets `D₈` and `D₈ + (1/2)·1`, establishing exactness of the
     multiplierless 5-entry square LUT `{0, 1, 4, 9, 16}`, whereas a truncated
     4-entry LUT `{0, 1, 4, 9}` (`NC-W12-01b`) miscomputes squared distance on
     deep holes and reverses coset ranking between valid `E₈` lattice points.
  3. Global Voronoi covering radius bound `distSqE8 y (decodeE8Int y) ≤ 16` for
     every `y : Vec8` (`R_cov(E₈) = 1` at integer scale `S = 4`, Conway & Sloane
     1982), attained tightly at the deep hole `(4, 0, 0, 0, 0, 0, 0, 0)`.
  4. Complete signed 16-bit (`[-32768, 32767]`) datapath overflow-freedom for all
     Stage 1 and Stage 2 wires/registers across `[-4092, 4092]⁸` (13-bit signed ADC),
     together with 2-clock-cycle synchronous RTL pipeline equivalence and absence
     of inter-cycle data hazards.

  Epistemic status:
    Standalone Mathlib-free Lean 4.34.1 formalization importing only
    `CatCircuits.AstrolabeQEC_Temporal8_E8` (proposed tier A — awaiting H-TIER).
    Depends solely on standard Lean 4 kernel axioms within
    `{propext, Classical.choice, Quot.sound}`.
-/

import CatCircuits.AstrolabeQEC_Temporal8_E8

namespace SocrateAI.AstrolabeQEC.FpgaPipeline

open SocrateAI.AstrolabeQEC.Temporal8

/-! ============================================================================
1. BALANCED 3-LEVEL COMPARATOR TREE (`treeArgmax8`) VS SEQUENTIAL `argmaxAbsErr`
   AND NEGATIVE CONTROL `NC-W12-01a` (NON-STRICT `≥` TIE-BREAK CORRUPTION)
============================================================================ -/

/-- Strict `>` hardware comparator pair returning the candidate with larger magnitude
    and preserving the left (lower-index) candidate on ties. -/
def cmpPair (a b : Fin 8 × Int) : Fin 8 × Int :=
  if b.2 > a.2 then b else a

/-- Balanced 3-level parallel hardware comparator tree (`((0 vs 1) vs (2 vs 3)) vs ((4 vs 5) vs (6 vs 7))`)
    computing the lowest-index maximum-magnitude residual coordinate in depth 3. -/
def treeArgmax8 (e : Vec8) : Fin 8 :=
  let l01 := cmpPair ((0 : Fin 8), absInt e.x0) ((1 : Fin 8), absInt e.x1)
  let l23 := cmpPair ((2 : Fin 8), absInt e.x2) ((3 : Fin 8), absInt e.x3)
  let l45 := cmpPair ((4 : Fin 8), absInt e.x4) ((5 : Fin 8), absInt e.x5)
  let l67 := cmpPair ((6 : Fin 8), absInt e.x6) ((7 : Fin 8), absInt e.x7)
  let m03 := cmpPair l01 l23
  let m47 := cmpPair l45 l67
  (cmpPair m03 m47).1

/-- Hardware LSB odd-parity check corresponding to Verilog `sum_q[0] != 1'b0`. -/
def lsbOdd (z : Int) : Bool :=
  z % 2 != 0

/-- Hardware `D₈` coset decoder using LSB odd-parity test `lsbOdd` and 3-level `treeArgmax8`. -/
def decodeD8TreeHw (y : Vec8) : Vec8 :=
  let q := roundVec4 y
  if !(lsbOdd q.sum) then
    q
  else
    let e := errVec4 y
    let idx := treeArgmax8 e
    flipCoord q idx (flipStep (coordAt e idx))

/-- Hardware `E₈` Conway-Sloane combinational decoder driven by `decodeD8TreeHw` and `distSqLutHw`. -/
def decodeE8TreeHw (y : Vec8) : Vec8 :=
  let wEven := scale2 (decodeD8TreeHw y)
  let wOdd  := shift1 (scale2 (decodeD8TreeHw (sub2All y)))
  if distSqLutHw y wEven ≤ distSqLutHw y wOdd then wEven else wOdd

/-- Buggy non-strict `≥` comparator pair (`NC-W12-01a`) breaking ties toward the right subtree. -/
def cmpPairBuggyGe (a b : Fin 8 × Int) : Fin 8 × Int :=
  if b.2 ≥ a.2 then b else a

/-- Buggy 3-level comparator tree (`NC-W12-01a`) using `cmpPairBuggyGe`. -/
def treeArgmax8BuggyGe (e : Vec8) : Fin 8 :=
  let l01 := cmpPairBuggyGe ((0 : Fin 8), absInt e.x0) ((1 : Fin 8), absInt e.x1)
  let l23 := cmpPairBuggyGe ((2 : Fin 8), absInt e.x2) ((3 : Fin 8), absInt e.x3)
  let l45 := cmpPairBuggyGe ((4 : Fin 8), absInt e.x4) ((5 : Fin 8), absInt e.x5)
  let l67 := cmpPairBuggyGe ((6 : Fin 8), absInt e.x6) ((7 : Fin 8), absInt e.x7)
  let m03 := cmpPairBuggyGe l01 l23
  let m47 := cmpPairBuggyGe l45 l67
  (cmpPairBuggyGe m03 m47).1

/-- Buggy `D₈` decoder (`NC-W12-01a`) driven by `treeArgmax8BuggyGe`. -/
def decodeD8BuggyGe (y : Vec8) : Vec8 :=
  let q := roundVec4 y
  if q.sum % 2 == 0 then
    q
  else
    let e := errVec4 y
    let idx := treeArgmax8BuggyGe e
    flipCoord q idx (flipStep (coordAt e idx))

/-- Deep-hole witness `(4, 0, 0, 0, 0, 0, 0, 0)` at scale `S = 4` (`z = (1, 0⁷) ∈ ℝ⁸ \ E₈`). -/
def yDeepHole : Vec8 := ⟨4, 0, 0, 0, 0, 0, 0, 0⟩

/-- Three-way residual-tie witness `(2, 2, 2, 0, 0, 0, 0, 0)` triggering odd-parity flip under tied `|e| = 2`. -/
def yThreeWayTie : Vec8 := ⟨2, 2, 2, 0, 0, 0, 0, 0⟩

/-- Associativity of the strict left-biased hardware comparator `cmpPair`:
    re-bracketing a sequential comparator chain into a balanced parallel tree
    preserves both the winning magnitude and the lowest-index tie-breaker. -/
theorem cmpPair_assoc (p q r : Fin 8 × Int) :
    cmpPair (cmpPair p q) r = cmpPair p (cmpPair q r) := by
  rcases p with ⟨ip, vp⟩
  rcases q with ⟨iq, vq⟩
  rcases r with ⟨ir, vr⟩
  unfold cmpPair
  dsimp only
  by_cases hqp : vq > vp <;> by_cases hrq : vr > vq <;> by_cases hrp : vr > vp <;>
    simp only [hqp, hrq, hrp, ↓reduceIte]
  all_goals omega

/-- Strict `>` tie-breaking in `cmpPair` always retains the left (lower-index) candidate on equal magnitudes. -/
theorem cmpPair_preserves_lowest_tie (a b : Fin 8 × Int) (htie : a.2 = b.2) :
    cmpPair a b = a := by
  unfold cmpPair
  have hnot : ¬ (b.2 > a.2) := by omega
  simp only [hnot, ↓reduceIte]

/-- Exact equivalence between the depth-3 parallel hardware comparator tree `treeArgmax8`
    and the sequential Verilog `for`-loop / Lean `argmaxAbsErr` across all `e : Vec8`. -/
theorem treeArgmax8_eq_argmaxAbsErr (e : Vec8) :
    treeArgmax8 e = argmaxAbsErr e := by
  let p0 : Fin 8 × Int := ((0 : Fin 8), absInt e.x0)
  let p1 : Fin 8 × Int := ((1 : Fin 8), absInt e.x1)
  let p2 : Fin 8 × Int := ((2 : Fin 8), absInt e.x2)
  let p3 : Fin 8 × Int := ((3 : Fin 8), absInt e.x3)
  let p4 : Fin 8 × Int := ((4 : Fin 8), absInt e.x4)
  let p5 : Fin 8 × Int := ((5 : Fin 8), absInt e.x5)
  let p6 : Fin 8 × Int := ((6 : Fin 8), absInt e.x6)
  let p7 : Fin 8 × Int := ((7 : Fin 8), absInt e.x7)
  have hSeq :
      argmaxAbsErr e =
        (cmpPair (cmpPair (cmpPair (cmpPair (cmpPair (cmpPair (cmpPair p0 p1) p2) p3) p4) p5) p6) p7).1 := rfl
  have hTree :
      treeArgmax8 e =
        (cmpPair (cmpPair (cmpPair p0 p1) (cmpPair p2 p3))
                 (cmpPair (cmpPair p4 p5) (cmpPair p6 p7))).1 := rfl
  rw [hTree, hSeq]
  simp only [cmpPair_assoc]

/-- Boolean equivalence between `(!lsbOdd z)` (`sum_q[0] == 1'b0`) and `(z % 2 == 0)`. -/
theorem lsbOdd_neg_eq_mod2_beq_zero (z : Int) :
    (!lsbOdd z) = (z % 2 == 0) := by
  unfold lsbOdd
  cases h : (z % 2 == 0) <;> simp_all [bne]

/-- Bit-exact equivalence between hardware `decodeD8TreeHw` and reference `decodeD8Int` for all `y : Vec8`. -/
theorem decodeD8TreeHw_eq_decodeD8Int (y : Vec8) :
    decodeD8TreeHw y = decodeD8Int y := by
  unfold decodeD8TreeHw decodeD8Int
  simp only [lsbOdd_neg_eq_mod2_beq_zero, treeArgmax8_eq_argmaxAbsErr]

/-- Bit-exact equivalence between hardware `decodeE8TreeHw` and reference `decodeE8Int` for all `y : Vec8`. -/
theorem decodeE8TreeHw_eq_decodeE8Int (y : Vec8) :
    decodeE8TreeHw y = decodeE8Int y := by
  unfold decodeE8TreeHw decodeE8Int
  simp only [decodeD8TreeHw_eq_decodeD8Int]

/-- Negative Control `NC-W12-01a` (Part 1): replacing strict `>` by non-strict `≥` in the comparator tree
    changes the selected argmax index on both `yThreeWayTie` (`2 ≠ 0`) and `yDeepHole` (`7 ≠ 0`). -/
theorem nc_w12_01a_buggy_ge_breaks_tie_index :
    treeArgmax8 (errVec4 yThreeWayTie) = ⟨0, by omega⟩ ∧
    treeArgmax8BuggyGe (errVec4 yThreeWayTie) = ⟨2, by omega⟩ ∧
    treeArgmax8BuggyGe (errVec4 yThreeWayTie) ≠ argmaxAbsErr (errVec4 yThreeWayTie) ∧
    treeArgmax8 (errVec4 yDeepHole) = ⟨0, by omega⟩ ∧
    treeArgmax8BuggyGe (errVec4 yDeepHole) = ⟨7, by omega⟩ ∧
    treeArgmax8BuggyGe (errVec4 yDeepHole) ≠ argmaxAbsErr (errVec4 yDeepHole) := by
  decide

/-- Negative Control `NC-W12-01a` (Part 2): non-strict `≥` tie-breaking produces a different decoded
    lattice point than `decodeD8Int` (and breaks bit-exact RTL agreement) on both `yThreeWayTie` and `yDeepHole`. -/
theorem nc_w12_01a_buggy_ge_corrupts_decoded_point :
    decodeD8BuggyGe yThreeWayTie ≠ decodeD8Int yThreeWayTie ∧
    decodeD8BuggyGe yDeepHole ≠ decodeD8Int yDeepHole := by
  decide

/-! ============================================================================
2. POST-FLIP RESIDUAL CONFINEMENT (`|y_k - 2 w_k| ≤ 4`), `LUT5` EXACTNESS,
   AND NEGATIVE CONTROL `NC-W12-01b` (TRUNCATED 4-ENTRY `LUT4` FAILURE)
============================================================================ -/

/-- Truncated 4-entry square LUT `{0, 1, 4, 9}` (`NC-W12-01b`) omitting `16` at `|r| = 4`. -/
def sqLut4Buggy (r : Int) : Int :=
  let a := absInt r
  if a == 0 then 0
  else if a == 1 then 1
  else if a == 2 then 4
  else 9

/-- Sum of 8 coordinate squared residuals evaluated with the buggy 4-entry LUT (`NC-W12-01b`). -/
def distSqLut4Buggy (y w : Vec8) : Int :=
  sqLut4Buggy (y.x0 - doubleInt w.x0) + sqLut4Buggy (y.x1 - doubleInt w.x1) +
  sqLut4Buggy (y.x2 - doubleInt w.x2) + sqLut4Buggy (y.x3 - doubleInt w.x3) +
  sqLut4Buggy (y.x4 - doubleInt w.x4) + sqLut4Buggy (y.x5 - doubleInt w.x5) +
  sqLut4Buggy (y.x6 - doubleInt w.x6) + sqLut4Buggy (y.x7 - doubleInt w.x7)

/-- Witness vector `(4, 2, 2, 1, 0, 0, 0, 0)` on which `distSqLut4Buggy` reverses the ranking
    between the origin `0 ∈ 2 E₈` (even coset) and `catEigenstatePlus = 1⁸ ∈ 2 E₈` (odd coset). -/
def yLut4CosetFlip : Vec8 := ⟨4, 2, 2, 1, 0, 0, 0, 0⟩

/-- Origin vector `0 ∈ 2 E₈`. -/
def zeroVec8 : Vec8 := ⟨0, 0, 0, 0, 0, 0, 0, 0⟩

/-- Every post-flip scaled coordinate residual `y_k - 2 w_ev,k` of the even `D₈` coset candidate
    lies inside `[-4, 4]`, confirming that `sqLut5Hw` never receives an out-of-range `|r| ≥ 5` input. -/
theorem even_coset_residual_abs_le_4 (y : Vec8) (k : Fin 8) :
    -4 ≤ coordAt y k - doubleInt (coordAt (scale2 (decodeD8Int y)) k) ∧
    coordAt y k - doubleInt (coordAt (scale2 (decodeD8Int y)) k) ≤ 4 := by
  have h4 : ∀ z : Int, doubleInt (doubleInt z) = 4 * z := by
    intro z; unfold doubleInt; omega
  have hb0 := unflipped_err_abs_le_4 y.x0; have hb1 := unflipped_err_abs_le_4 y.x1
  have hb2 := unflipped_err_abs_le_4 y.x2; have hb3 := unflipped_err_abs_le_4 y.x3
  have hb4 := unflipped_err_abs_le_4 y.x4; have hb5 := unflipped_err_abs_le_4 y.x5
  have hb6 := unflipped_err_abs_le_4 y.x6; have hb7 := unflipped_err_abs_le_4 y.x7
  have hf0 := flipped_err_abs_le_4 y.x0; have hf1 := flipped_err_abs_le_4 y.x1
  have hf2 := flipped_err_abs_le_4 y.x2; have hf3 := flipped_err_abs_le_4 y.x3
  have hf4 := flipped_err_abs_le_4 y.x4; have hf5 := flipped_err_abs_le_4 y.x5
  have hf6 := flipped_err_abs_le_4 y.x6; have hf7 := flipped_err_abs_le_4 y.x7
  unfold decodeD8Int
  dsimp only
  split
  · rcases k with ⟨n, hn⟩
    match n, hn with
    | 0, _ | 1, _ | 2, _ | 3, _ | 4, _ | 5, _ | 6, _ | 7, _ =>
        dsimp only [coordAt, scale2, roundVec4]; simp only [h4]; omega
    | m + 8, hn => omega
  · generalize argmaxAbsErr (errVec4 y) = idx
    rcases idx with ⟨i, hi⟩
    rcases k with ⟨n, hn⟩
    match i, hi, n, hn with
    | 0, _, 0, _ | 0, _, 1, _ | 0, _, 2, _ | 0, _, 3, _ | 0, _, 4, _ | 0, _, 5, _ | 0, _, 6, _ | 0, _, 7, _
    | 1, _, 0, _ | 1, _, 1, _ | 1, _, 2, _ | 1, _, 3, _ | 1, _, 4, _ | 1, _, 5, _ | 1, _, 6, _ | 1, _, 7, _
    | 2, _, 0, _ | 2, _, 1, _ | 2, _, 2, _ | 2, _, 3, _ | 2, _, 4, _ | 2, _, 5, _ | 2, _, 6, _ | 2, _, 7, _
    | 3, _, 0, _ | 3, _, 1, _ | 3, _, 2, _ | 3, _, 3, _ | 3, _, 4, _ | 3, _, 5, _ | 3, _, 6, _ | 3, _, 7, _
    | 4, _, 0, _ | 4, _, 1, _ | 4, _, 2, _ | 4, _, 3, _ | 4, _, 4, _ | 4, _, 5, _ | 4, _, 6, _ | 4, _, 7, _
    | 5, _, 0, _ | 5, _, 1, _ | 5, _, 2, _ | 5, _, 3, _ | 5, _, 4, _ | 5, _, 5, _ | 5, _, 6, _ | 5, _, 7, _
    | 6, _, 0, _ | 6, _, 1, _ | 6, _, 2, _ | 6, _, 3, _ | 6, _, 4, _ | 6, _, 5, _ | 6, _, 6, _ | 6, _, 7, _
    | 7, _, 0, _ | 7, _, 1, _ | 7, _, 2, _ | 7, _, 3, _ | 7, _, 4, _ | 7, _, 5, _ | 7, _, 6, _ | 7, _, 7, _ =>
        dsimp only [coordAt, scale2, flipCoord, roundVec4, errVec4]; simp only [h4]; omega
    | i + 8, hi, _, _ => omega
    | _, _, m + 8, hn => omega

/-- Every post-flip scaled coordinate residual `y_k - 2 w_od,k` of the odd `D₈ + (1/2)·1` coset candidate
    lies inside `[-4, 4]`. -/
theorem odd_coset_residual_abs_le_4 (y : Vec8) (k : Fin 8) :
    -4 ≤ coordAt y k - doubleInt (coordAt (shift1 (scale2 (decodeD8Int (sub2All y)))) k) ∧
    coordAt y k - doubleInt (coordAt (shift1 (scale2 (decodeD8Int (sub2All y)))) k) ≤ 4 := by
  have hev := even_coset_residual_abs_le_4 (sub2All y) k
  have hshift :
      coordAt y k - doubleInt (coordAt (shift1 (scale2 (decodeD8Int (sub2All y)))) k) =
      coordAt (sub2All y) k - doubleInt (coordAt (scale2 (decodeD8Int (sub2All y))) k) := by
    rcases k with ⟨n, hn⟩
    match n, hn with
    | 0, _ | 1, _ | 2, _ | 3, _ | 4, _ | 5, _ | 6, _ | 7, _ =>
        dsimp only [coordAt, shift1, sub2All]; unfold doubleInt; omega
    | m + 8, hn => omega
  rw [hshift]
  exact hev

/-- Every coordinate residual `y_k - 2 (decodeE8Int y)_k` of the winning `E₈` lattice point lies in `[-4, 4]`. -/
theorem decodeE8Int_residual_abs_le_4 (y : Vec8) (k : Fin 8) :
    -4 ≤ coordAt y k - doubleInt (coordAt (decodeE8Int y) k) ∧
    coordAt y k - doubleInt (coordAt (decodeE8Int y) k) ≤ 4 := by
  unfold decodeE8Int
  dsimp only
  split
  · exact even_coset_residual_abs_le_4 y k
  · exact odd_coset_residual_abs_le_4 y k

/-- The 5-entry multiplierless hardware LUT distance `distSqLutHw` equals the exact Euclidean
    squared distance `distSqE8` on the winning decoded point `decodeE8Int y` for every `y : Vec8`. -/
theorem distSqLutHw_eq_distSqE8_decoded (y : Vec8) :
    distSqLutHw y (decodeE8Int y) = distSqE8 y (decodeE8Int y) := by
  unfold decodeE8Int
  dsimp only
  split
  · exact distSqLutHw_eq_even y
  · exact distSqLutHw_eq_odd y

/-- Negative Control `NC-W12-01b` (Part 1): truncating the 5-entry LUT `{0, 1, 4, 9, 16}` to 4 entries
    `{0, 1, 4, 9}` corrupts the deep-hole distance output (`9 ≠ 16`) on `yDeepHole = (4, 0⁷)`. -/
theorem nc_w12_01b_lut4_deep_hole_corrupts_dist :
    distSqLut4Buggy yDeepHole (scale2 (decodeD8Int yDeepHole)) = 9 ∧
    distSqE8 yDeepHole (scale2 (decodeD8Int yDeepHole)) = 16 ∧
    distSqLut4Buggy yDeepHole (decodeE8Int yDeepHole) ≠
      distSqE8 yDeepHole (decodeE8Int yDeepHole) := by
  decide

/-- Negative Control `NC-W12-01b` (Part 2): on `yLut4CosetFlip = (4, 2, 2, 1, 0, 0, 0, 0)`,
    the odd-coset point `1⁸ ∈ 2 E₈` is strictly closer in Euclidean distance than `0⁸ ∈ 2 E₈`
    (`21 < 25`), but `distSqLut4Buggy` reverses the comparison (`18 < 21`). -/
theorem nc_w12_01b_lut4_reverses_coset_ranking :
    InE8Half zeroVec8 ∧
    InE8Half catEigenstatePlus ∧
    distSqE8 yLut4CosetFlip catEigenstatePlus < distSqE8 yLut4CosetFlip zeroVec8 ∧
    distSqLut4Buggy yLut4CosetFlip zeroVec8 < distSqLut4Buggy yLut4CosetFlip catEigenstatePlus := by
  refine ⟨?_, catEigenstatePlus_in_E8, by decide, by decide⟩
  left
  unfold InD8EvenHalf zeroVec8 Vec8.sum
  decide

/-! ============================================================================
3. GLOBAL VORONOI COVERING RADIUS BOUND (`R_cov(E₈) = 1`, `distSqE8 ≤ 16`)
============================================================================ -/

/-- Unflipped pre-parity-adjustment squared rounding residual `∑ (roundErr4 z_i)²`. -/
def distSqPre (z : Vec8) : Int :=
  sqInt (roundErr4 z.x0) + sqInt (roundErr4 z.x1) +
  sqInt (roundErr4 z.x2) + sqInt (roundErr4 z.x3) +
  sqInt (roundErr4 z.x4) + sqInt (roundErr4 z.x5) +
  sqInt (roundErr4 z.x6) + sqInt (roundErr4 z.x7)

/-- Exact zero rounding residual on every multiple of 4 (`t % 4 = 0 → roundErr4 t = 0`). -/
theorem roundErr4_eq_zero_of_mod4_zero (t : Int) (ht : t % 4 = 0) :
    roundErr4 t = 0 := by
  unfold roundErr4 quadInt roundDiv4
  split <;> omega

/-- Per-coordinate complementarity between even (`t`) and odd (`t - 2`) coset rounding errors:
    `(roundErr4 t)² + (roundErr4 (t - 2))² ≤ 4` holds for every integer `t ∈ ℤ`. -/
theorem sq_roundErr4_plus_sub2_le_4 (t : Int) :
    sqInt (roundErr4 t) + sqInt (roundErr4 (t - 2)) ≤ 4 := by
  have hb1 := roundErr4_bounds t
  have hb2 := roundErr4_bounds (t - 2)
  have hsq_le4 : ∀ e : Int, -2 ≤ e ∧ e ≤ 2 → sqInt e ≤ 4 := by
    intro e he
    have hc : e = -2 ∨ e = -1 ∨ e = 0 ∨ e = 1 ∨ e = 2 := by omega
    rcases hc with rfl | rfl | rfl | rfl | rfl <;> decide
  have hmod : t % 4 = 0 ∨ (t - 2) % 4 = 0 ∨ t % 2 ≠ 0 := by omega
  rcases hmod with h0 | h2 | hodd
  · rw [roundErr4_eq_zero_of_mod4_zero t h0]
    have hle := hsq_le4 (roundErr4 (t - 2)) hb2
    have hz : sqInt 0 = 0 := rfl
    omega
  · rw [roundErr4_eq_zero_of_mod4_zero (t - 2) h2]
    have hle := hsq_le4 (roundErr4 t) hb1
    have hz : sqInt 0 = 0 := rfl
    omega
  · have hodd1 : roundErr4 t % 2 ≠ 0 := by unfold roundErr4 quadInt; omega
    have hodd2 : roundErr4 (t - 2) % 2 ≠ 0 := by unfold roundErr4 quadInt; omega
    have hc1 : roundErr4 t = -1 ∨ roundErr4 t = 1 := by omega
    have hc2 : roundErr4 (t - 2) = -1 ∨ roundErr4 (t - 2) = 1 := by omega
    rcases hc1 with h1 | h1 <;> rcases hc2 with h2 | h2 <;> rw [h1, h2] <;> decide

private theorem distSqE8_decodeD8Int_upper (z : Vec8) :
    distSqE8 z (scale2 (decodeD8Int z)) = distSqPre z ∨
    distSqE8 z (scale2 (decodeD8Int z)) =
      distSqPre z + 8 * (2 - absInt (coordAt (errVec4 z) (argmaxAbsErr (errVec4 z)))) := by
  have h2 : ∀ u : Int, 2 * doubleInt u = 4 * u := by intro u; unfold doubleInt; omega
  have heq_err : ∀ u : Int, u - 4 * roundDiv4 u = roundErr4 u := by
    intro u; unfold roundErr4 quadInt; omega
  unfold decodeD8Int
  dsimp only
  split
  · left
    dsimp only [distSqE8, scale2, roundVec4, distSqPre]
    simp only [h2, heq_err]
  · right
    have hf0 := sq_flipStep_cost z.x0; have hf1 := sq_flipStep_cost z.x1
    have hf2 := sq_flipStep_cost z.x2; have hf3 := sq_flipStep_cost z.x3
    have hf4 := sq_flipStep_cost z.x4; have hf5 := sq_flipStep_cost z.x5
    have hf6 := sq_flipStep_cost z.x6; have hf7 := sq_flipStep_cost z.x7
    generalize argmaxAbsErr (errVec4 z) = idx
    rcases idx with ⟨n, hn⟩
    match n, hn with
    | 0, _ | 1, _ | 2, _ | 3, _ | 4, _ | 5, _ | 6, _ | 7, _ =>
        dsimp only [distSqE8, scale2, flipCoord, roundVec4, errVec4, coordAt, distSqPre]
        simp only [h2] at *
        simp only [heq_err] at hf0 hf1 hf2 hf3 hf4 hf5 hf6 hf7 ⊢
        omega
    | m + 8, hn => omega

/-- Covering Lemma A: if all 8 coordinate rounding residuals of `z` satisfy `|roundErr4 z_i| ≤ 1`,
    then `distSqE8 z (scale2 (decodeD8Int z)) ≤ 16`. -/
theorem dist_d8_le_16_of_all_abs_err_le_1 (z : Vec8)
    (h0 : absInt (roundErr4 z.x0) ≤ 1) (h1 : absInt (roundErr4 z.x1) ≤ 1)
    (h2 : absInt (roundErr4 z.x2) ≤ 1) (h3 : absInt (roundErr4 z.x3) ≤ 1)
    (h4 : absInt (roundErr4 z.x4) ≤ 1) (h5 : absInt (roundErr4 z.x5) ≤ 1)
    (h6 : absInt (roundErr4 z.x6) ≤ 1) (h7 : absInt (roundErr4 z.x7) ≤ 1) :
    distSqE8 z (scale2 (decodeD8Int z)) ≤ 16 := by
  have hsq_le1 : ∀ e : Int, absInt e ≤ 1 → sqInt e ≤ 1 ∧ (absInt e = 0 → sqInt e = 0) := by
    intro e he
    have hc : e = -1 ∨ e = 0 ∨ e = 1 := by unfold absInt at he; split at he <;> omega
    rcases hc with rfl | rfl | rfl <;> decide
  have s0 := hsq_le1 _ h0; have s1 := hsq_le1 _ h1
  have s2 := hsq_le1 _ h2; have s3 := hsq_le1 _ h3
  have s4 := hsq_le1 _ h4; have s5 := hsq_le1 _ h5
  have s6 := hsq_le1 _ h6; have s7 := hsq_le1 _ h7
  have hmax :
      absInt (roundErr4 z.x0) ≤ absInt (coordAt (errVec4 z) (argmaxAbsErr (errVec4 z))) ∧
      absInt (roundErr4 z.x1) ≤ absInt (coordAt (errVec4 z) (argmaxAbsErr (errVec4 z))) ∧
      absInt (roundErr4 z.x2) ≤ absInt (coordAt (errVec4 z) (argmaxAbsErr (errVec4 z))) ∧
      absInt (roundErr4 z.x3) ≤ absInt (coordAt (errVec4 z) (argmaxAbsErr (errVec4 z))) ∧
      absInt (roundErr4 z.x4) ≤ absInt (coordAt (errVec4 z) (argmaxAbsErr (errVec4 z))) ∧
      absInt (roundErr4 z.x5) ≤ absInt (coordAt (errVec4 z) (argmaxAbsErr (errVec4 z))) ∧
      absInt (roundErr4 z.x6) ≤ absInt (coordAt (errVec4 z) (argmaxAbsErr (errVec4 z))) ∧
      absInt (roundErr4 z.x7) ≤ absInt (coordAt (errVec4 z) (argmaxAbsErr (errVec4 z))) :=
    argmaxAbsErr_ge_all (errVec4 z)
  have hmax_nonneg : 0 ≤ absInt (coordAt (errVec4 z) (argmaxAbsErr (errVec4 z))) := by
    unfold absInt; split <;> omega
  have hcases := distSqE8_decodeD8Int_upper z
  by_cases hall0 :
      absInt (roundErr4 z.x0) = 0 ∧ absInt (roundErr4 z.x1) = 0 ∧
      absInt (roundErr4 z.x2) = 0 ∧ absInt (roundErr4 z.x3) = 0 ∧
      absInt (roundErr4 z.x4) = 0 ∧ absInt (roundErr4 z.x5) = 0 ∧
      absInt (roundErr4 z.x6) = 0 ∧ absInt (roundErr4 z.x7) = 0
  · rcases hall0 with ⟨z0, z1, z2, z3, z4, z5, z6, z7⟩
    have hpre0 : distSqPre z = 0 := by
      unfold distSqPre
      rw [s0.2 z0, s1.2 z1, s2.2 z2, s3.2 z3, s4.2 z4, s5.2 z5, s6.2 z6, s7.2 z7]
      rfl
    rcases hcases with heq | heq <;> omega
  · have hmax_ge1 : 1 ≤ absInt (coordAt (errVec4 z) (argmaxAbsErr (errVec4 z))) := by
      have ha0 : 0 ≤ absInt (roundErr4 z.x0) := by unfold absInt; split <;> omega
      have ha1 : 0 ≤ absInt (roundErr4 z.x1) := by unfold absInt; split <;> omega
      have ha2 : 0 ≤ absInt (roundErr4 z.x2) := by unfold absInt; split <;> omega
      have ha3 : 0 ≤ absInt (roundErr4 z.x3) := by unfold absInt; split <;> omega
      have ha4 : 0 ≤ absInt (roundErr4 z.x4) := by unfold absInt; split <;> omega
      have ha5 : 0 ≤ absInt (roundErr4 z.x5) := by unfold absInt; split <;> omega
      have ha6 : 0 ≤ absInt (roundErr4 z.x6) := by unfold absInt; split <;> omega
      have ha7 : 0 ≤ absInt (roundErr4 z.x7) := by unfold absInt; split <;> omega
      omega
    have hpre8 : distSqPre z ≤ 8 := by unfold distSqPre; omega
    rcases hcases with heq | heq <;> omega

/-- Covering Lemma B: if at least one coordinate of `z` attains `|roundErr4 z_i| ≥ 2`,
    then the parity flip on `argmaxAbsErr` incurs zero distance penalty (`2² = (-2)² = 4`),
    so `distSqE8 z (scale2 (decodeD8Int z)) = distSqPre z`. -/
theorem dist_d8_eq_pre_of_exists_abs_err_ge_2 (z : Vec8)
    (hex :
      2 ≤ absInt (roundErr4 z.x0) ∨ 2 ≤ absInt (roundErr4 z.x1) ∨
      2 ≤ absInt (roundErr4 z.x2) ∨ 2 ≤ absInt (roundErr4 z.x3) ∨
      2 ≤ absInt (roundErr4 z.x4) ∨ 2 ≤ absInt (roundErr4 z.x5) ∨
      2 ≤ absInt (roundErr4 z.x6) ∨ 2 ≤ absInt (roundErr4 z.x7)) :
    distSqE8 z (scale2 (decodeD8Int z)) = distSqPre z := by
  have hmax :
      absInt (roundErr4 z.x0) ≤ absInt (coordAt (errVec4 z) (argmaxAbsErr (errVec4 z))) ∧
      absInt (roundErr4 z.x1) ≤ absInt (coordAt (errVec4 z) (argmaxAbsErr (errVec4 z))) ∧
      absInt (roundErr4 z.x2) ≤ absInt (coordAt (errVec4 z) (argmaxAbsErr (errVec4 z))) ∧
      absInt (roundErr4 z.x3) ≤ absInt (coordAt (errVec4 z) (argmaxAbsErr (errVec4 z))) ∧
      absInt (roundErr4 z.x4) ≤ absInt (coordAt (errVec4 z) (argmaxAbsErr (errVec4 z))) ∧
      absInt (roundErr4 z.x5) ≤ absInt (coordAt (errVec4 z) (argmaxAbsErr (errVec4 z))) ∧
      absInt (roundErr4 z.x6) ≤ absInt (coordAt (errVec4 z) (argmaxAbsErr (errVec4 z))) ∧
      absInt (roundErr4 z.x7) ≤ absInt (coordAt (errVec4 z) (argmaxAbsErr (errVec4 z))) :=
    argmaxAbsErr_ge_all (errVec4 z)
  have hmax_le2 : absInt (coordAt (errVec4 z) (argmaxAbsErr (errVec4 z))) ≤ 2 := by
    generalize argmaxAbsErr (errVec4 z) = idx
    rcases idx with ⟨n, hn⟩
    match n, hn with
    | 0, _ => dsimp only [errVec4, coordAt]; have hb := roundErr4_bounds z.x0; unfold absInt; split <;> omega
    | 1, _ => dsimp only [errVec4, coordAt]; have hb := roundErr4_bounds z.x1; unfold absInt; split <;> omega
    | 2, _ => dsimp only [errVec4, coordAt]; have hb := roundErr4_bounds z.x2; unfold absInt; split <;> omega
    | 3, _ => dsimp only [errVec4, coordAt]; have hb := roundErr4_bounds z.x3; unfold absInt; split <;> omega
    | 4, _ => dsimp only [errVec4, coordAt]; have hb := roundErr4_bounds z.x4; unfold absInt; split <;> omega
    | 5, _ => dsimp only [errVec4, coordAt]; have hb := roundErr4_bounds z.x5; unfold absInt; split <;> omega
    | 6, _ => dsimp only [errVec4, coordAt]; have hb := roundErr4_bounds z.x6; unfold absInt; split <;> omega
    | 7, _ => dsimp only [errVec4, coordAt]; have hb := roundErr4_bounds z.x7; unfold absInt; split <;> omega
    | m + 8, hn => omega
  have hmax_eq2 : absInt (coordAt (errVec4 z) (argmaxAbsErr (errVec4 z))) = 2 := by
    rcases hex with h | h | h | h | h | h | h | h <;> omega
  rcases distSqE8_decodeD8Int_upper z with heq | heq <;> omega

/-- Non-negativity of the decoded squared Euclidean distance `0 ≤ distSqE8 y (decodeE8Int y)`. -/
theorem decodeE8Int_distSq_nonneg (y : Vec8) :
    0 ≤ distSqE8 y (decodeE8Int y) := by
  let w := decodeE8Int y
  change 0 ≤ distSqE8 y w
  unfold distSqE8
  have n0 := sqInt_nonneg (y.x0 - 2 * w.x0); have n1 := sqInt_nonneg (y.x1 - 2 * w.x1)
  have n2 := sqInt_nonneg (y.x2 - 2 * w.x2); have n3 := sqInt_nonneg (y.x3 - 2 * w.x3)
  have n4 := sqInt_nonneg (y.x4 - 2 * w.x4); have n5 := sqInt_nonneg (y.x5 - 2 * w.x5)
  have n6 := sqInt_nonneg (y.x6 - 2 * w.x6); have n7 := sqInt_nonneg (y.x7 - 2 * w.x7)
  omega

/-- GLOBAL VORONOI COVERING RADIUS BOUND (`R_cov(E₈) = 1` at scale `S = 4`, Conway & Sloane 1982):
    for EVERY integer 8-vector `y : Vec8`, `distSqE8 y (decodeE8Int y) ≤ 16`. -/
theorem decodeE8Int_distSq_le_16 (y : Vec8) :
    distSqE8 y (decodeE8Int y) ≤ 16 := by
  have hle_ev : distSqE8 y (decodeE8Int y) ≤ distSqE8 y (scale2 (decodeD8Int y)) :=
    decodeE8Int_optimal y (scale2 (decodeD8Int y))
      ((inE8Half_iff_cosets _).mpr (Or.inl ⟨decodeD8Int y, decodeD8Int_even y, rfl⟩))
  have hle_od :
      distSqE8 y (decodeE8Int y) ≤ distSqE8 (sub2All y) (scale2 (decodeD8Int (sub2All y))) := by
    have hopt :=
      decodeE8Int_optimal y (shift1 (scale2 (decodeD8Int (sub2All y))))
        ((inE8Half_iff_cosets _).mpr (Or.inr ⟨decodeD8Int (sub2All y), decodeD8Int_even (sub2All y), rfl⟩))
    rw [(distSq_shift1_eq_sub2All y (decodeD8Int (sub2All y))).2] at hopt
    exact hopt
  by_cases hev1 :
      absInt (roundErr4 y.x0) ≤ 1 ∧ absInt (roundErr4 y.x1) ≤ 1 ∧
      absInt (roundErr4 y.x2) ≤ 1 ∧ absInt (roundErr4 y.x3) ≤ 1 ∧
      absInt (roundErr4 y.x4) ≤ 1 ∧ absInt (roundErr4 y.x5) ≤ 1 ∧
      absInt (roundErr4 y.x6) ≤ 1 ∧ absInt (roundErr4 y.x7) ≤ 1
  · rcases hev1 with ⟨h0, h1, h2, h3, h4, h5, h6, h7⟩
    have hb := dist_d8_le_16_of_all_abs_err_le_1 y h0 h1 h2 h3 h4 h5 h6 h7
    omega
  · by_cases hod1 :
        absInt (roundErr4 (sub2All y).x0) ≤ 1 ∧ absInt (roundErr4 (sub2All y).x1) ≤ 1 ∧
        absInt (roundErr4 (sub2All y).x2) ≤ 1 ∧ absInt (roundErr4 (sub2All y).x3) ≤ 1 ∧
        absInt (roundErr4 (sub2All y).x4) ≤ 1 ∧ absInt (roundErr4 (sub2All y).x5) ≤ 1 ∧
        absInt (roundErr4 (sub2All y).x6) ≤ 1 ∧ absInt (roundErr4 (sub2All y).x7) ≤ 1
    · rcases hod1 with ⟨h0, h1, h2, h3, h4, h5, h6, h7⟩
      have hb := dist_d8_le_16_of_all_abs_err_le_1 (sub2All y) h0 h1 h2 h3 h4 h5 h6 h7
      omega
    · have hex_ev :
          2 ≤ absInt (roundErr4 y.x0) ∨ 2 ≤ absInt (roundErr4 y.x1) ∨
          2 ≤ absInt (roundErr4 y.x2) ∨ 2 ≤ absInt (roundErr4 y.x3) ∨
          2 ≤ absInt (roundErr4 y.x4) ∨ 2 ≤ absInt (roundErr4 y.x5) ∨
          2 ≤ absInt (roundErr4 y.x6) ∨ 2 ≤ absInt (roundErr4 y.x7) := by omega
      have hex_od :
          2 ≤ absInt (roundErr4 (sub2All y).x0) ∨ 2 ≤ absInt (roundErr4 (sub2All y).x1) ∨
          2 ≤ absInt (roundErr4 (sub2All y).x2) ∨ 2 ≤ absInt (roundErr4 (sub2All y).x3) ∨
          2 ≤ absInt (roundErr4 (sub2All y).x4) ∨ 2 ≤ absInt (roundErr4 (sub2All y).x5) ∨
          2 ≤ absInt (roundErr4 (sub2All y).x6) ∨ 2 ≤ absInt (roundErr4 (sub2All y).x7) := by omega
      have hpre_ev := dist_d8_eq_pre_of_exists_abs_err_ge_2 y hex_ev
      have hpre_od := dist_d8_eq_pre_of_exists_abs_err_ge_2 (sub2All y) hex_od
      have c0 := sq_roundErr4_plus_sub2_le_4 y.x0
      have c1 := sq_roundErr4_plus_sub2_le_4 y.x1
      have c2 := sq_roundErr4_plus_sub2_le_4 y.x2
      have c3 := sq_roundErr4_plus_sub2_le_4 y.x3
      have c4 := sq_roundErr4_plus_sub2_le_4 y.x4
      have c5 := sq_roundErr4_plus_sub2_le_4 y.x5
      have c6 := sq_roundErr4_plus_sub2_le_4 y.x6
      have c7 := sq_roundErr4_plus_sub2_le_4 y.x7
      have hsum32 : distSqPre y + distSqPre (sub2All y) ≤ 32 := by
        unfold distSqPre sub2All; dsimp only; omega
      omega

/-- Constructive covering witness for `2 E₈` at scale `S = 4`: every `y ∈ ℤ⁸` lies within
    squared distance `16` of a certified lattice point `w ∈ 2 E₈`. -/
theorem e8_voronoi_covering_radius_bound (y : Vec8) :
    ∃ w : Vec8, InE8Half w ∧ distSqE8 y w ≤ 16 :=
  ⟨decodeE8Int y, decodeE8Int_in_E8 y, decodeE8Int_distSq_le_16 y⟩

/-- Tightness of the Voronoi covering radius bound `16`: at the deep hole `yDeepHole = (4, 0⁷)`,
    `distSqE8 yDeepHole (decodeE8Int yDeepHole) = 16`, so no `w ∈ 2 E₈` has `distSqE8 yDeepHole w < 16`. -/
theorem decodeE8Int_distSq_deep_hole_eq_16 :
    distSqE8 yDeepHole (decodeE8Int yDeepHole) = 16 ∧
    (∀ w : Vec8, InE8Half w → 16 ≤ distSqE8 yDeepHole w) := by
  have heq : distSqE8 yDeepHole (decodeE8Int yDeepHole) = 16 := by decide
  refine ⟨heq, ?_⟩
  intro w hw
  have hopt := decodeE8Int_optimal yDeepHole w hw
  omega

/-! ============================================================================
4. SIGNED 16-BIT (`[-32768, 32767]`) DATAPATH OVERFLOW-FREEDOM UNDER 13-BIT ADC
============================================================================ -/

/-- Signed 16-bit two's-complement hardware register range `[-32768, 32767]`. -/
def InInt16 (z : Int) : Prop :=
  -32768 ≤ z ∧ z ≤ 32767

/-- Componentwise signed 16-bit register confinement across all 8 coordinates of a `Vec8`. -/
def InVecInt16 (v : Vec8) : Prop :=
  InInt16 v.x0 ∧ InInt16 v.x1 ∧ InInt16 v.x2 ∧ InInt16 v.x3 ∧
  InInt16 v.x4 ∧ InInt16 v.x5 ∧ InInt16 v.x6 ∧ InInt16 v.x7

/-- 13-bit signed ADC slice range `[-4092, 4092]` (`±1023` lattice units at scale `S = 4`). -/
def InAdc13Coord (z : Int) : Prop :=
  -4092 ≤ z ∧ z ≤ 4092

/-- 8-slice 13-bit signed ADC input vector domain `[-4092, 4092]⁸`. -/
def InAdc13 (y : Vec8) : Prop :=
  InAdc13Coord y.x0 ∧ InAdc13Coord y.x1 ∧ InAdc13Coord y.x2 ∧ InAdc13Coord y.x3 ∧
  InAdc13Coord y.x4 ∧ InAdc13Coord y.x5 ∧ InAdc13Coord y.x6 ∧ InAdc13Coord y.x7

private theorem roundDiv4_adc13_bounds (z : Int) (hz : -4094 ≤ z ∧ z ≤ 4092) :
    -1024 ≤ roundDiv4 z ∧ roundDiv4 z ≤ 1023 := by
  unfold roundDiv4
  split <;> omega

private theorem decodeD8Int_coord_bounds (z : Vec8)
    (h0 : -4094 ≤ z.x0 ∧ z.x0 ≤ 4092) (h1 : -4094 ≤ z.x1 ∧ z.x1 ≤ 4092)
    (h2 : -4094 ≤ z.x2 ∧ z.x2 ≤ 4092) (h3 : -4094 ≤ z.x3 ∧ z.x3 ≤ 4092)
    (h4 : -4094 ≤ z.x4 ∧ z.x4 ≤ 4092) (h5 : -4094 ≤ z.x5 ∧ z.x5 ≤ 4092)
    (h6 : -4094 ≤ z.x6 ∧ z.x6 ≤ 4092) (h7 : -4094 ≤ z.x7 ∧ z.x7 ≤ 4092) :
    let u := decodeD8Int z
    (-1025 ≤ u.x0 ∧ u.x0 ≤ 1024) ∧ (-1025 ≤ u.x1 ∧ u.x1 ≤ 1024) ∧
    (-1025 ≤ u.x2 ∧ u.x2 ≤ 1024) ∧ (-1025 ≤ u.x3 ∧ u.x3 ≤ 1024) ∧
    (-1025 ≤ u.x4 ∧ u.x4 ≤ 1024) ∧ (-1025 ≤ u.x5 ∧ u.x5 ≤ 1024) ∧
    (-1025 ≤ u.x6 ∧ u.x6 ≤ 1024) ∧ (-1025 ≤ u.x7 ∧ u.x7 ≤ 1024) := by
  have q0 := roundDiv4_adc13_bounds z.x0 h0; have q1 := roundDiv4_adc13_bounds z.x1 h1
  have q2 := roundDiv4_adc13_bounds z.x2 h2; have q3 := roundDiv4_adc13_bounds z.x3 h3
  have q4 := roundDiv4_adc13_bounds z.x4 h4; have q5 := roundDiv4_adc13_bounds z.x5 h5
  have q6 := roundDiv4_adc13_bounds z.x6 h6; have q7 := roundDiv4_adc13_bounds z.x7 h7
  have hf_step : ∀ e : Int, -1 ≤ flipStep e ∧ flipStep e ≤ 1 := by
    intro e; unfold flipStep; split <;> omega
  dsimp only
  unfold decodeD8Int
  dsimp only
  split
  · dsimp only [roundVec4]; omega
  · generalize argmaxAbsErr (errVec4 z) = idx
    have hs := hf_step (coordAt (errVec4 z) idx)
    rcases idx with ⟨n, hn⟩
    match n, hn with
    | 0, _ | 1, _ | 2, _ | 3, _ | 4, _ | 5, _ | 6, _ | 7, _ =>
        dsimp only [flipCoord, roundVec4]; omega
    | m + 8, hn => omega

/-- Stage 1 signed 16-bit overflow-freedom: for any `y` in `InAdc13`, shifted inputs `sub2All y`,
    rounded quotients, parity sums `sum_q_ev`/`sum_q_od`, coset candidates `w_ev_c`/`w_od_c`,
    and LUT distances `dist_ev_c`/`dist_od_c` all lie strictly inside `[-32768, 32767]`. -/
theorem adc13_stage1_wires_in_int16 (y : Vec8) (hy : InAdc13 y) :
    InVecInt16 y ∧
    InVecInt16 (sub2All y) ∧
    InVecInt16 (roundVec4 y) ∧
    InVecInt16 (roundVec4 (sub2All y)) ∧
    InInt16 (roundVec4 y).sum ∧
    InInt16 (roundVec4 (sub2All y)).sum ∧
    InVecInt16 (scale2 (decodeD8Int y)) ∧
    InVecInt16 (shift1 (scale2 (decodeD8Int (sub2All y)))) ∧
    InInt16 (distSqLutHw y (scale2 (decodeD8Int y))) ∧
    InInt16 (distSqLutHw y (shift1 (scale2 (decodeD8Int (sub2All y))))) := by
  rcases hy with ⟨a0, a1, a2, a3, a4, a5, a6, a7⟩
  unfold InAdc13Coord at *
  have qev0 := roundDiv4_adc13_bounds y.x0 (by omega); have qev1 := roundDiv4_adc13_bounds y.x1 (by omega)
  have qev2 := roundDiv4_adc13_bounds y.x2 (by omega); have qev3 := roundDiv4_adc13_bounds y.x3 (by omega)
  have qev4 := roundDiv4_adc13_bounds y.x4 (by omega); have qev5 := roundDiv4_adc13_bounds y.x5 (by omega)
  have qev6 := roundDiv4_adc13_bounds y.x6 (by omega); have qev7 := roundDiv4_adc13_bounds y.x7 (by omega)
  have qod0 := roundDiv4_adc13_bounds (y.x0 - 2) (by omega); have qod1 := roundDiv4_adc13_bounds (y.x1 - 2) (by omega)
  have qod2 := roundDiv4_adc13_bounds (y.x2 - 2) (by omega); have qod3 := roundDiv4_adc13_bounds (y.x3 - 2) (by omega)
  have qod4 := roundDiv4_adc13_bounds (y.x4 - 2) (by omega); have qod5 := roundDiv4_adc13_bounds (y.x5 - 2) (by omega)
  have qod6 := roundDiv4_adc13_bounds (y.x6 - 2) (by omega); have qod7 := roundDiv4_adc13_bounds (y.x7 - 2) (by omega)
  have dev := decodeD8Int_coord_bounds y
    (by omega) (by omega) (by omega) (by omega) (by omega) (by omega) (by omega) (by omega)
  have dod := decodeD8Int_coord_bounds (sub2All y)
    (by dsimp only [sub2All]; omega) (by dsimp only [sub2All]; omega)
    (by dsimp only [sub2All]; omega) (by dsimp only [sub2All]; omega)
    (by dsimp only [sub2All]; omega) (by dsimp only [sub2All]; omega)
    (by dsimp only [sub2All]; omega) (by dsimp only [sub2All]; omega)
  dsimp only at dev dod
  have hlut_bnd : ∀ r : Int, 0 ≤ sqLut5Hw r ∧ sqLut5Hw r ≤ 16 := by
    intro r
    unfold sqLut5Hw
    dsimp only
    split
    · decide
    · split
      · decide
      · split
        · decide
        · split <;> decide
  have hdist_bnd : ∀ u v : Vec8, 0 ≤ distSqLutHw u v ∧ distSqLutHw u v ≤ 128 := by
    intro u v
    unfold distSqLutHw
    have l0 := hlut_bnd (u.x0 - doubleInt v.x0); have l1 := hlut_bnd (u.x1 - doubleInt v.x1)
    have l2 := hlut_bnd (u.x2 - doubleInt v.x2); have l3 := hlut_bnd (u.x3 - doubleInt v.x3)
    have l4 := hlut_bnd (u.x4 - doubleInt v.x4); have l5 := hlut_bnd (u.x5 - doubleInt v.x5)
    have l6 := hlut_bnd (u.x6 - doubleInt v.x6); have l7 := hlut_bnd (u.x7 - doubleInt v.x7)
    omega
  have b_ev := hdist_bnd y (scale2 (decodeD8Int y))
  have b_od := hdist_bnd y (shift1 (scale2 (decodeD8Int (sub2All y))))
  unfold InVecInt16 InInt16 sub2All roundVec4 Vec8.sum scale2 shift1 doubleInt at *
  dsimp only at *
  refine ⟨?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_⟩ <;> omega

private theorem decodeE8Int_coord_bounds (y : Vec8) (hy : InAdc13 y) :
    (-2049 ≤ (decodeE8Int y).x0 ∧ (decodeE8Int y).x0 ≤ 2049) ∧
    (-2049 ≤ (decodeE8Int y).x1 ∧ (decodeE8Int y).x1 ≤ 2049) ∧
    (-2049 ≤ (decodeE8Int y).x2 ∧ (decodeE8Int y).x2 ≤ 2049) ∧
    (-2049 ≤ (decodeE8Int y).x3 ∧ (decodeE8Int y).x3 ≤ 2049) ∧
    (-2049 ≤ (decodeE8Int y).x4 ∧ (decodeE8Int y).x4 ≤ 2049) ∧
    (-2049 ≤ (decodeE8Int y).x5 ∧ (decodeE8Int y).x5 ≤ 2049) ∧
    (-2049 ≤ (decodeE8Int y).x6 ∧ (decodeE8Int y).x6 ≤ 2049) ∧
    (-2049 ≤ (decodeE8Int y).x7 ∧ (decodeE8Int y).x7 ≤ 2049) := by
  rcases hy with ⟨a0, a1, a2, a3, a4, a5, a6, a7⟩
  unfold InAdc13Coord at *
  have hq_ev : ∀ z : Int, -4092 ≤ z ∧ z ≤ 4092 → -1023 ≤ roundDiv4 z ∧ roundDiv4 z ≤ 1023 := by
    intro z hz; unfold roundDiv4; split <;> omega
  have hf_step : ∀ e : Int, -1 ≤ flipStep e ∧ flipStep e ≤ 1 := by
    intro e; unfold flipStep; split <;> omega
  have dev :
      let u := decodeD8Int y
      (-1024 ≤ u.x0 ∧ u.x0 ≤ 1024) ∧ (-1024 ≤ u.x1 ∧ u.x1 ≤ 1024) ∧
      (-1024 ≤ u.x2 ∧ u.x2 ≤ 1024) ∧ (-1024 ≤ u.x3 ∧ u.x3 ≤ 1024) ∧
      (-1024 ≤ u.x4 ∧ u.x4 ≤ 1024) ∧ (-1024 ≤ u.x5 ∧ u.x5 ≤ 1024) ∧
      (-1024 ≤ u.x6 ∧ u.x6 ≤ 1024) ∧ (-1024 ≤ u.x7 ∧ u.x7 ≤ 1024) := by
    have q0 := hq_ev y.x0 a0; have q1 := hq_ev y.x1 a1
    have q2 := hq_ev y.x2 a2; have q3 := hq_ev y.x3 a3
    have q4 := hq_ev y.x4 a4; have q5 := hq_ev y.x5 a5
    have q6 := hq_ev y.x6 a6; have q7 := hq_ev y.x7 a7
    dsimp only; unfold decodeD8Int; dsimp only
    split
    · dsimp only [roundVec4]; omega
    · generalize argmaxAbsErr (errVec4 y) = idx
      have hs := hf_step (coordAt (errVec4 y) idx)
      rcases idx with ⟨n, hn⟩
      match n, hn with
      | 0, _ | 1, _ | 2, _ | 3, _ | 4, _ | 5, _ | 6, _ | 7, _ =>
          dsimp only [flipCoord, roundVec4]; omega
      | m + 8, hn => omega
  have dod := decodeD8Int_coord_bounds (sub2All y)
    (by dsimp only [sub2All]; omega) (by dsimp only [sub2All]; omega)
    (by dsimp only [sub2All]; omega) (by dsimp only [sub2All]; omega)
    (by dsimp only [sub2All]; omega) (by dsimp only [sub2All]; omega)
    (by dsimp only [sub2All]; omega) (by dsimp only [sub2All]; omega)
  dsimp only at dev dod
  have hcoset :
      decodeE8Int y = scale2 (decodeD8Int y) ∨
      decodeE8Int y = shift1 (scale2 (decodeD8Int (sub2All y))) := by
    unfold decodeE8Int
    dsimp only
    split
    · exact Or.inl rfl
    · exact Or.inr rfl
  rcases hcoset with heq | heq
  · rw [heq]; dsimp only [scale2, doubleInt]; omega
  · rw [heq]; dsimp only [shift1, scale2, doubleInt]; omega

/-- Every coordinate of `decodeE8Int y` lies in `[-2049, 2049]` (and `2 · decodeE8Int y` in `[-4098, 4098]`),
    fitting inside `InVecInt16` for all `y` in `InAdc13`. -/
theorem adc13_decoded_e8_in_int16 (y : Vec8) (hy : InAdc13 y) :
    InVecInt16 (decodeE8Int y) ∧ InVecInt16 (scale2 (decodeE8Int y)) := by
  have hw_bnd := decodeE8Int_coord_bounds y hy
  unfold InVecInt16 InInt16 scale2 doubleInt
  dsimp only
  omega

/-- Stage 2 temporal observables (`sliceMajorityVote ∈ [-8, 8]`, `temporalHalfDiff ∈ [-16392, 16392]`,
    `temporalVariation ∈ [0, 28686]`, and `absInt (temporalHalfDiff _) ≤ 16392`) all fit in `InInt16`. -/
theorem adc13_stage2_observables_in_int16 (y : Vec8) (hy : InAdc13 y) :
    let w := decodeE8Int y
    InInt16 (sliceMajorityVote w) ∧
    InInt16 (temporalHalfDiff w) ∧
    InInt16 (absInt (temporalHalfDiff w)) ∧
    InInt16 (temporalVariation w) ∧
    InInt16 (distSqE8 y w) := by
  have hw_bnd := decodeE8Int_coord_bounds y hy
  dsimp only
  have hsv : ∀ z : Int, -1 ≤ signVote z ∧ signVote z ≤ 1 := by
    intro z
    unfold signVote
    split
    · omega
    · split <;> omega
  have v0 := hsv (decodeE8Int y).x0; have v1 := hsv (decodeE8Int y).x1
  have v2 := hsv (decodeE8Int y).x2; have v3 := hsv (decodeE8Int y).x3
  have v4 := hsv (decodeE8Int y).x4; have v5 := hsv (decodeE8Int y).x5
  have v6 := hsv (decodeE8Int y).x6; have v7 := hsv (decodeE8Int y).x7
  have habs_diff : ∀ a b : Int, -2049 ≤ a ∧ a ≤ 2049 → -2049 ≤ b ∧ b ≤ 2049 →
      0 ≤ absInt (a - b) ∧ absInt (a - b) ≤ 4098 := by
    intro a b ha hb; unfold absInt; split <;> omega
  have d01 := habs_diff _ _ hw_bnd.2.1 hw_bnd.1
  have d12 := habs_diff _ _ hw_bnd.2.2.1 hw_bnd.2.1
  have d23 := habs_diff _ _ hw_bnd.2.2.2.1 hw_bnd.2.2.1
  have d34 := habs_diff _ _ hw_bnd.2.2.2.2.1 hw_bnd.2.2.2.1
  have d45 := habs_diff _ _ hw_bnd.2.2.2.2.2.1 hw_bnd.2.2.2.2.1
  have d56 := habs_diff _ _ hw_bnd.2.2.2.2.2.2.1 hw_bnd.2.2.2.2.2.1
  have d67 := habs_diff _ _ hw_bnd.2.2.2.2.2.2.2 hw_bnd.2.2.2.2.2.2.1
  have hd_lo := decodeE8Int_distSq_nonneg y
  have hd_hi := decodeE8Int_distSq_le_16 y
  unfold InInt16 sliceMajorityVote temporalHalfDiff temporalVariation
  refine ⟨by omega, by omega, ?_, by omega, by omega⟩
  unfold absInt
  split <;> omega

/-! ============================================================================
5. 2-STAGE SYNCHRONOUS VERILOG RTL PIPELINE STATE MACHINE & HAZARD-FREEDOM
   (`astrolabe_e8_decoder.v` lines 189–276)
============================================================================ -/

/-- Stage 1 -> Stage 2 inter-stage pipeline flip-flops (`s1_valid`, `s1_w_ev`, `s1_w_od`,
    `s1_dist_ev`, `s1_dist_od` in `astrolabe_e8_decoder.v` lines 190–215). -/
structure Stage1Regs where
  s1Valid  : Bool
  s1WEv    : Vec8
  s1WOd    : Vec8
  s1DistEv : Int
  s1DistOd : Int
  deriving DecidableEq, Repr

/-- Stage 2 registered output ports (`out_valid`, `w0..w7`, `dist_sq_s4`, `is_odd_coset`,
    `slice_majority_vote`, `temporal_half_diff`, `temporal_variation`,
    `mid_measurement_jump_detected` in `astrolabe_e8_decoder.v` lines 27–41 & 254–276). -/
structure Stage2Out where
  outValid                   : Bool
  outW                       : Vec8
  distSqS4                   : Int
  isOddCoset                 : Bool
  sliceMajorityVoteOut       : Int
  temporalHalfDiffOut        : Int
  temporalVariationOut       : Int
  midMeasurementJumpDetected : Bool
  deriving DecidableEq, Repr

/-- Complete synchronous 2-stage RTL register state (`Stage1Regs × Stage2Out`). -/
structure PipelineState where
  s1 : Stage1Regs
  s2 : Stage2Out
  deriving DecidableEq, Repr

/-- Active-low asynchronous hardware reset state (`!rst_n` in `astrolabe_e8_decoder.v`). -/
def rtlReset : PipelineState :=
  { s1 :=
      { s1Valid  := false
        s1WEv    := zeroVec8
        s1WOd    := zeroVec8
        s1DistEv := 0
        s1DistOd := 0 }
    s2 :=
      { outValid                   := false
        outW                       := zeroVec8
        distSqS4                   := 0
        isOddCoset                 := false
        sliceMajorityVoteOut       := 0
        temporalHalfDiffOut        := 0
        temporalVariationOut       := 0
        midMeasurementJumpDetected := false } }

/-- Combinational Stage 1 hardware logic (`astrolabe_e8_decoder.v` lines 125–187)
    using `decodeD8TreeHw` and `distSqLutHw`. -/
def rtlCombStage1 (inValid : Bool) (yIn : Vec8) : Stage1Regs :=
  let wEv := scale2 (decodeD8TreeHw yIn)
  let wOd := shift1 (scale2 (decodeD8TreeHw (sub2All yIn)))
  { s1Valid  := inValid
    s1WEv    := wEv
    s1WOd    := wOd
    s1DistEv := distSqLutHw yIn wEv
    s1DistOd := distSqLutHw yIn wOd }

/-- Combinational Stage 2 hardware logic (`astrolabe_e8_decoder.v` lines 227–252):
    coset comparator mux `s1_dist_ev <= s1_dist_od` and temporal-8 jump invariants. -/
def rtlCombStage2 (r1 : Stage1Regs) : Stage2Out :=
  let chooseEv := decide (r1.s1DistEv ≤ r1.s1DistOd)
  let winW    := if chooseEv then r1.s1WEv else r1.s1WOd
  let winDist := if chooseEv then r1.s1DistEv else r1.s1DistOd
  let winOdd  := !chooseEv
  { outValid                   := r1.s1Valid
    outW                       := winW
    distSqS4                   := winDist
    isOddCoset                 := winOdd
    sliceMajorityVoteOut       := sliceMajorityVote winW
    temporalHalfDiffOut        := temporalHalfDiff winW
    temporalVariationOut       := temporalVariation winW
    midMeasurementJumpDetected := isPersistentMidJumpSignature winW }

/-- Single synchronous positive-clock-edge transition (`always @(posedge clk)`):
    Stage 1 latches the new combinational decode while Stage 2 simultaneously latches
    the Stage 2 reduction of the *previous* cycle's `st.s1` registers. -/
def rtlStep (st : PipelineState) (inValid : Bool) (yIn : Vec8) : PipelineState :=
  { s1 := rtlCombStage1 inValid yIn
    s2 := rtlCombStage2 st.s1 }

/-- Hardware reset clears both `s1Valid` and `outValid` to `false` and zeroes `outW` and `distSqS4`. -/
theorem rtlReset_outputs_invalid :
    rtlReset.s1.s1Valid = false ∧
    rtlReset.s2.outValid = false ∧
    rtlReset.s2.outW = zeroVec8 ∧
    rtlReset.s2.distSqS4 = 0 := by
  decide

/-- After 1 clock cycle from any state `st`, Stage 1 latches the exact `D₈` and `D₈ + (1/2)·1`
    coset points and exact Euclidean distances of `yA`. -/
theorem rtl_one_cycle_latches_stage1 (st : PipelineState) (inValid : Bool) (yA : Vec8) :
    let st1 := rtlStep st inValid yA
    st1.s1.s1Valid = inValid ∧
    st1.s1.s1WEv = scale2 (decodeD8Int yA) ∧
    st1.s1.s1WOd = shift1 (scale2 (decodeD8Int (sub2All yA))) ∧
    st1.s1.s1DistEv = distSqE8 yA (scale2 (decodeD8Int yA)) ∧
    st1.s1.s1DistOd = distSqE8 yA (shift1 (scale2 (decodeD8Int (sub2All yA)))) := by
  dsimp only [rtlStep, rtlCombStage1]
  rw [decodeD8TreeHw_eq_decodeD8Int yA,
      decodeD8TreeHw_eq_decodeD8Int (sub2All yA),
      distSqLutHw_eq_even yA,
      distSqLutHw_eq_odd yA]
  exact ⟨rfl, rfl, rfl, rfl, rfl⟩

/-- 2-CYCLE SYNCHRONOUS RTL PIPELINE EQUIVALENCE:
    feeding `(true, yA)` at cycle `t` and any `(vB, yB)` at cycle `t + 1` produces at cycle `t + 2`
    `outValid = true`, `outW = decodeE8Int yA`, `distSqS4 = distSqE8 yA (decodeE8Int yA)`,
    and bit-exact match on all temporal-8 cat-qubit readout observables. -/
theorem rtl_two_cycle_exact_equiv (st : PipelineState) (yA yB : Vec8) (vB : Bool) :
    let st2 := rtlStep (rtlStep st true yA) vB yB
    st2.s2.outValid = true ∧
    st2.s2.outW = decodeE8Int yA ∧
    st2.s2.distSqS4 = distSqE8 yA (decodeE8Int yA) ∧
    st2.s2.sliceMajorityVoteOut = sliceMajorityVote (decodeE8Int yA) ∧
    st2.s2.temporalHalfDiffOut = temporalHalfDiff (decodeE8Int yA) ∧
    st2.s2.temporalVariationOut = temporalVariation (decodeE8Int yA) ∧
    st2.s2.midMeasurementJumpDetected = isPersistentMidJumpSignature (decodeE8Int yA) := by
  dsimp only [rtlStep, rtlCombStage1, rtlCombStage2]
  rw [decodeD8TreeHw_eq_decodeD8Int yA, decodeD8TreeHw_eq_decodeD8Int (sub2All yA)]
  have hWinW :
      (if decide (distSqLutHw yA (scale2 (decodeD8Int yA)) ≤
                  distSqLutHw yA (shift1 (scale2 (decodeD8Int (sub2All yA))))) = true
       then scale2 (decodeD8Int yA)
       else shift1 (scale2 (decodeD8Int (sub2All yA)))) = decodeE8Int yA := by
    unfold decodeE8Int
    dsimp only
    by_cases hle :
        distSqLutHw yA (scale2 (decodeD8Int yA)) ≤
        distSqLutHw yA (shift1 (scale2 (decodeD8Int (sub2All yA))))
    · simp only [hle, decide_true, ↓reduceIte]
    · simp only [hle, decide_false, Bool.false_eq_true, ↓reduceIte]
  have hWinDist :
      (if decide (distSqLutHw yA (scale2 (decodeD8Int yA)) ≤
                  distSqLutHw yA (shift1 (scale2 (decodeD8Int (sub2All yA))))) = true
       then distSqLutHw yA (scale2 (decodeD8Int yA))
       else distSqLutHw yA (shift1 (scale2 (decodeD8Int (sub2All yA))))) =
      distSqE8 yA (decodeE8Int yA) := by
    rw [← distSqLutHw_eq_distSqE8_decoded yA]
    unfold decodeE8Int
    dsimp only
    by_cases hle :
        distSqLutHw yA (scale2 (decodeD8Int yA)) ≤
        distSqLutHw yA (shift1 (scale2 (decodeD8Int (sub2All yA))))
    · simp only [hle, decide_true, ↓reduceIte]
    · simp only [hle, decide_false, Bool.false_eq_true, ↓reduceIte]
  rw [hWinW, hWinDist]
  exact ⟨rfl, rfl, rfl, rfl, rfl, rfl, rfl⟩

/-- ZERO INTER-CYCLE PIPELINE HAZARD:
    the Stage 2 output register bundle at cycle `t + 2` depends solely on the cycle-`t` input `(vA, yA)`,
    with zero interference from prior pipeline state (`st` vs `st'`) or cycle-`t + 1` input (`(vB1, yB1)` vs `(vB2, yB2)`). -/
theorem rtl_pipeline_no_hazard
    (st st' : PipelineState) (vA : Bool) (yA : Vec8)
    (vB1 vB2 : Bool) (yB1 yB2 : Vec8) :
    (rtlStep (rtlStep st vA yA) vB1 yB1).s2 =
    (rtlStep (rtlStep st' vA yA) vB2 yB2).s2 := rfl

/-- SUSTAINED 1-VECTOR-PER-CLOCK STREAMING THROUGHPUT:
    injecting `(true, yA)` at `t`, `(true, yB)` at `t + 1`, and `(vC, yC)` at `t + 2`
    yields `decodeE8Int yA` at `t + 2` followed immediately by `decodeE8Int yB` at `t + 3`. -/
theorem rtl_streaming_throughput_back_to_back
    (st : PipelineState) (yA yB yC : Vec8) (vC : Bool) :
    let st2 := rtlStep (rtlStep st true yA) true yB
    let st3 := rtlStep st2 vC yC
    st2.s2.outValid = true ∧
    st2.s2.outW = decodeE8Int yA ∧
    st3.s2.outValid = true ∧
    st3.s2.outW = decodeE8Int yB := by
  have hA := rtl_two_cycle_exact_equiv st yA yB true
  have hB := rtl_two_cycle_exact_equiv (rtlStep st true yA) yB yC vC
  exact ⟨hA.1, hA.2.1, hB.1, hB.2.1⟩

/-- END-TO-END RTL HARDWARE SAFETY COROLLARY:
    for every 13-bit signed ADC vector `yA` (`InAdc13 yA`), the 2-cycle RTL output at `t + 2`
    lies in `2 E₈`, satisfies the Voronoi bound `0 ≤ distSqS4 ≤ 16`, and keeps every signed
    16-bit output register strictly inside `[-32768, 32767]`. -/
theorem rtl_two_cycle_end_to_end_int16_and_voronoi
    (st : PipelineState) (yA yB : Vec8) (vB : Bool) (hAdc : InAdc13 yA) :
    let out := (rtlStep (rtlStep st true yA) vB yB).s2
    out.outValid = true ∧
    InE8Half out.outW ∧
    0 ≤ out.distSqS4 ∧ out.distSqS4 ≤ 16 ∧
    InVecInt16 out.outW ∧
    InInt16 out.distSqS4 ∧
    InInt16 out.sliceMajorityVoteOut ∧
    InInt16 out.temporalHalfDiffOut ∧
    InInt16 out.temporalVariationOut := by
  have heq := rtl_two_cycle_exact_equiv st yA yB vB
  have hw := (adc13_decoded_e8_in_int16 yA hAdc).1
  have hobs := adc13_stage2_observables_in_int16 yA hAdc
  dsimp only at heq hobs ⊢
  rw [heq.1, heq.2.1, heq.2.2.1, heq.2.2.2.1, heq.2.2.2.2.1, heq.2.2.2.2.2.1]
  exact ⟨rfl, decodeE8Int_in_E8 yA, decodeE8Int_distSq_nonneg yA, decodeE8Int_distSq_le_16 yA,
         hw, hobs.2.2.2.2, hobs.1, hobs.2.1, hobs.2.2.2.1⟩

end SocrateAI.AstrolabeQEC.FpgaPipeline
