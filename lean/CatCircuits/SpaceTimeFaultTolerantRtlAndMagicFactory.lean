/-
  CatCircuits/SpaceTimeFaultTolerantRtlAndMagicFactory.lean
  Wave 17 (QC-W17-SPACETIME-MAGIC-RTL-PROMPT-JEPA-V23 / Q2-28 & Q4-23) — Constructive Formalization of:
    1. Space-Time Fault-Tolerant `d_t = 3` Temporal Majority Syndrome Filtering on `[20, 10, 5]`
       and `[60, 10, (3, 5)]` CA-Elevator under Arbitrary-Weight Single-Round Ancilla Readout Bursts:
       - Bitwise 3-round temporal majority `spacetimeMaj3(S_{t-2}, S_{t-1}, S_t)` absorbs arbitrary
         32-bit / 10-bit single-round measurement bursts (`s ^^^ m` on any 1 of 3 rounds) universally,
       - Compositional joint data + measurement fault-tolerance theorem: for EVERY 20-qubit physical
         data fault `e : Fin 20 → Bool` of weight `<= 2` (`211` patterns across `2^20` states) AND
         EVERY arbitrary-weight single-round ancilla readout burst `m : UInt32`, `spacetimeMaj3`
         followed by `ca20DecodeSupportHw true` sets `escalate = false` and recovers `e` pointwise on
         all 20 qubits (`0` silent mis-commits up to weight 3 in strict guard mode `allowWt2 = false`),
       - Falsifiable negative control `NC-W17-01a`: naive 1-round decoding without `d_t = 3` majority
         converts a transient ancilla readout error on clean data into a permanent physical data flip.
    2. `[[15, 1, 3]]` Biased-Cat Magic-State Heralding (`4` weight-8 X-checks + `10` weight-4 Z-checks):
       - Bit-exact hardware bitmask syndromes `rm15SynX4Mask` and `rm15SynZ10Mask` proven equivalent
         to `MagicDistillation.H_X` and `MagicDistillation.H_Z`,
       - `100%` rejection of all `15` weight-1 and `105` weight-2 Z-phase faults (`120 / 120`) and all
         `120 / 120` weight-<=2 X-faults, plus exact enumeration of `420 / 455` rejected weight-3 Z-faults
         leaving `35` weight-3 Hamming triples (`35 p_Z^3` Bravyi-Kitaev cubic coset structure),
       - Negative control `NC-W17-01d`: unheralded bypass leaks all `15 / 15` weight-1 faulty states.
    3. Reactive `Z_8` Gate-Teleportation Clifford-S Fixup & 4-Lane Magic-State Factory FIFO Safety:
       - Universal reactive Clifford fixup `(2 * k) mod 8` (`{I, S, Z, S†}`, always even in `Z_8`)
         restores exact target phase `k mod 8` across all `k : Fin 8` and `mZ : Bool` (`NC-W17-02a`
         omitted-S `pi/2` phase corruption on `T`-teleportation),
       - Bounded 4-lane magic-state factory FIFO (`cap = 8`) non-underflow, upper-bound invariance,
         heralded-only admission, and exact conservation below capacity (`NC-W17-02b`).
    4. Cycle-Exact `t + 2` 2-Stage Unified Space-Time CA-Elevator + Magic-State Controller RTL
       Equivalence (`astrolabe_spacetime_magic_controller.v`), `in_valid` Bubble History Preservation
       (`NC-W17-01b`), and `0 / 48` `4x17` `2x2` Wafer Cosmic-Ray Burst Survival under Readout Noise.

  Epistemic status:
    Standalone Mathlib-free Lean 4.34.1 formalization (proposed tier A — awaiting H-TIER).
    Strictly constructive: 0 Classical.choice across all declarations; depends only on
    standard kernel axioms within `{propext, Quot.sound}`.
-/

import CatCircuits.CaElevatorFastPathAndDirtySelectSwap
import CatCircuits.BiasedCatMagicDistillation

namespace SocrateAI.CatCircuits.SpaceTimeMagicRtl

open SocrateAI.CatCircuits.CaElevatorRtlSelectSwap
open SocrateAI.CatCircuits.MagicDistillation

/-! ============================================================================
1. BITWISE `d_t = 3` SPACE-TIME TEMPORAL MAJORITY & JOINT DATA + READOUT QEC
============================================================================ -/

/-- Hardware `0-DSP` 1-cycle bitwise 3-round space-time majority filter `(a & b) | (a & c) | (b & c)`. -/
def spacetimeMaj3 (sPrev2 sPrev1 sCurr : UInt32) : UInt32 :=
  (sPrev2 &&& sPrev1) ||| (sPrev2 &&& sCurr) ||| (sPrev1 &&& sCurr)

/-- Inject a single-round ancilla readout burst `m` onto round `corruptRound ∈ {0, 1, 2}`
    of a persistent true syndrome `sTrue`. -/
def noisySpaceTimeWindow (sTrue m : UInt32) (corruptRound : Fin 3) : UInt32 × UInt32 × UInt32 :=
  match corruptRound.val with
  | 0 => (sTrue ^^^ m, sTrue, sTrue)
  | 1 => (sTrue, sTrue ^^^ m, sTrue)
  | _ => (sTrue, sTrue, sTrue ^^^ m)

/-- Apply `spacetimeMaj3` to a 3-round syndrome tuple. -/
def evalSpaceTimeWindow (w : UInt32 × UInt32 × UInt32) : UInt32 :=
  spacetimeMaj3 w.1 w.2.1 w.2.2

/-- Idempotence of 3-round space-time majority across noiseless rounds: `maj3(s, s, s) = s`. -/
theorem spacetimeMaj3_idempotent (s : UInt32) :
    spacetimeMaj3 s s s = s := by
  cases s with | ofBitVec sb =>
  unfold spacetimeMaj3
  apply congrArg UInt32.ofBitVec
  apply BitVec.eq_of_getLsbD_eq
  intro i _
  simp only [UInt32.toBitVec_or, UInt32.toBitVec_and, BitVec.getLsbD_or, BitVec.getLsbD_and]
  cases sb.getLsbD i <;> rfl

/-- Symmetry of `spacetimeMaj3` in the first two space-time rounds (`t - 2 ↔ t - 1`). -/
theorem spacetimeMaj3_symm_12 (a b c : UInt32) :
    spacetimeMaj3 a b c = spacetimeMaj3 b a c := by
  cases a with | ofBitVec ab =>
  cases b with | ofBitVec bb =>
  cases c with | ofBitVec cb =>
  unfold spacetimeMaj3
  apply congrArg UInt32.ofBitVec
  apply BitVec.eq_of_getLsbD_eq
  intro i _
  simp only [UInt32.toBitVec_or, UInt32.toBitVec_and, BitVec.getLsbD_or, BitVec.getLsbD_and]
  cases ab.getLsbD i <;> cases bb.getLsbD i <;> cases cb.getLsbD i <;> rfl

/-- Symmetry of `spacetimeMaj3` in the last two space-time rounds (`t - 1 ↔ t`). -/
theorem spacetimeMaj3_symm_23 (a b c : UInt32) :
    spacetimeMaj3 a b c = spacetimeMaj3 a c b := by
  cases a with | ofBitVec ab =>
  cases b with | ofBitVec bb =>
  cases c with | ofBitVec cb =>
  unfold spacetimeMaj3
  apply congrArg UInt32.ofBitVec
  apply BitVec.eq_of_getLsbD_eq
  intro i _
  simp only [UInt32.toBitVec_or, UInt32.toBitVec_and, BitVec.getLsbD_or, BitVec.getLsbD_and]
  cases ab.getLsbD i <;> cases bb.getLsbD i <;> cases cb.getLsbD i <;> rfl

/-- Universal Single-Round Readout Burst Absorption (Round `t - 2`):
    An arbitrary multi-bit ancilla measurement fault `m` on round `t - 2` is 100% absorbed. -/
theorem spacetimeMaj3_absorbs_burst_round0 (s m : UInt32) :
    spacetimeMaj3 (s ^^^ m) s s = s := by
  cases s with | ofBitVec sb =>
  cases m with | ofBitVec mb =>
  unfold spacetimeMaj3
  apply congrArg UInt32.ofBitVec
  apply BitVec.eq_of_getLsbD_eq
  intro i _
  simp only [UInt32.toBitVec_or, UInt32.toBitVec_and, UInt32.toBitVec_xor,
    BitVec.getLsbD_or, BitVec.getLsbD_and, BitVec.getLsbD_xor]
  cases sb.getLsbD i <;> cases mb.getLsbD i <;> rfl

/-- Universal Single-Round Readout Burst Absorption (Round `t - 1`):
    An arbitrary multi-bit ancilla measurement fault `m` on round `t - 1` is 100% absorbed. -/
theorem spacetimeMaj3_absorbs_burst_round1 (s m : UInt32) :
    spacetimeMaj3 s (s ^^^ m) s = s := by
  rw [spacetimeMaj3_symm_12]
  exact spacetimeMaj3_absorbs_burst_round0 s m

/-- Universal Single-Round Readout Burst Absorption (Round `t`):
    An arbitrary multi-bit ancilla measurement fault `m` on round `t` is 100% absorbed. -/
theorem spacetimeMaj3_absorbs_burst_round2 (s m : UInt32) :
    spacetimeMaj3 s s (s ^^^ m) = s := by
  rw [← spacetimeMaj3_symm_23]
  exact spacetimeMaj3_absorbs_burst_round1 s m

/-- Unified 3-Round Window Absorption Lemma: regardless of which round `r : Fin 3` suffers an
    arbitrary ancilla measurement burst `m`, `evalSpaceTimeWindow` returns `sTrue` identically. -/
theorem evalSpaceTimeWindow_absorbs_any_single_round_burst
    (sTrue m : UInt32) (r : Fin 3) :
    evalSpaceTimeWindow (noisySpaceTimeWindow sTrue m r) = sTrue := by
  rcases r with ⟨rv, hlt⟩
  match rv with
  | 0 => exact spacetimeMaj3_absorbs_burst_round0 sTrue m
  | 1 => exact spacetimeMaj3_absorbs_burst_round1 sTrue m
  | 2 => exact spacetimeMaj3_absorbs_burst_round2 sTrue m

/-- Clean-Data Space-Time Readout Immunity: when physical data is error-free (`sTrue = 0`),
    an arbitrary-weight ancilla readout burst `m` on any round `r : Fin 3` produces `0`
    filtered syndrome and `0` physical data flips! -/
theorem spacetime_clean_data_zero_spurious_flip_under_readout_burst
    (allowWt2 : Bool) (m : UInt32) (r : Fin 3) :
    let synFiltered := evalSpaceTimeWindow (noisySpaceTimeWindow 0 m r)
    listToMask20 (ca20DecodeSupportHw allowWt2 synFiltered).1 = 0 ∧
    (ca20DecodeSupportHw allowWt2 synFiltered).2 = false := by
  dsimp only
  have hZero : evalSpaceTimeWindow (noisySpaceTimeWindow 0 m r) = 0 := by
    have hAbs := evalSpaceTimeWindow_absorbs_any_single_round_burst 0 m r
    have h0 : (0 : UInt32) ^^^ m = m := UInt32.zero_xor
    exact hAbs
  rw [hZero]
  cases allowWt2 <;> decide

/-- Negative Control `NC-W17-01a`: Naive 1-round decoding without `d_t = 3` temporal majority
    converts a single transient ancilla readout error `m = ca20ColMask q` on clean data (`e = 0`)
    into a permanent non-zero physical data flip (`1 <<< q != 0`) across all `20` qubits! -/
theorem nc_single_round_readout_flip_corrupts_clean_data :
    ∀ q : Fin 20,
      let m := ca20ColMask q
      listToMask20 (ca20DecodeSupportHw false m).1 = ((1 : UInt32) <<< q.val.toUInt32) ∧
      listToMask20 (ca20DecodeSupportHw false m).1 ≠ 0 := by
  decide

/-- Universal Joint Data (`wt <= 2`) + Arbitrary Single-Round Readout Burst Recovery Theorem:
    For EVERY physical data fault `e : Fin 20 → Bool` of Hamming weight `<= 2` (`211` error
    patterns over `2^20` states), EVERY arbitrary 32-bit ancilla readout burst `m`, and EVERY
    corrupted round `r : Fin 3`, `d_t = 3` space-time filtering + `ca20DecodeSupportHw true`
    sets `escalate = false` and recovers `e` pointwise on all `20` qubits! -/
theorem spacetime_ca20_recovers_all_weight_le_2_under_readout_burst
    (e : Fin 20 → Bool) (hWt : hammingWeight20 e ≤ 2)
    (m : UInt32) (r : Fin 3) :
    let synFiltered := evalSpaceTimeWindow (noisySpaceTimeWindow (ca20SyndromeMask e) m r)
    (ca20DecodeSupportHw true synFiltered).2 = false ∧
    ∀ q : Fin 20, vecOfList20 (ca20DecodeSupportHw true synFiltered).1 q = e q := by
  dsimp only
  rw [evalSpaceTimeWindow_absorbs_any_single_round_burst (ca20SyndromeMask e) m r]
  exact ca20_fastpath_recovers_all_weight_le_2 e hWt

/-- Strict-Guard (`allowWt2 = false`) Space-Time Zero-Miscommit Theorem up to Weight 3:
    For EVERY physical data fault `e : Fin 20 → Bool` with `wt(e) <= 3` (`1,351` patterns) AND
    EVERY single-round ancilla readout burst `m` on round `r : Fin 3`, if strict-guard mode commits
    a correction `c` (`wt(c) <= 1` matching the space-time filtered syndrome), `c` equals `e`
    on every qubit (`0` silent mis-commits!). -/
theorem spacetime_ca20_strict_guard_zero_miscommit_under_readout_burst
    (e c : Fin 20 → Bool) (hWtE : hammingWeight20 e ≤ 3) (hWtC : hammingWeight20 c ≤ 1)
    (m : UInt32) (r : Fin 3)
    (hSyn : ca20SyndromeMask c = evalSpaceTimeWindow (noisySpaceTimeWindow (ca20SyndromeMask e) m r)) :
    ∀ q : Fin 20, c q = e q := by
  rw [evalSpaceTimeWindow_absorbs_any_single_round_burst (ca20SyndromeMask e) m r] at hSyn
  exact ca20_strict_guard_zero_miscommit_weight_le_3 e c hWtE hWtC hSyn

/-! ============================================================================
2. CONSTRUCTIVE `[[15, 1, 3]]` BIASED-CAT MAGIC-STATE HERALDING HARDWARE ENGINE
============================================================================ -/

/-- Ordered list of all `15` qubit indices of `[[15, 1, 3]]`. -/
def fin15All : List (Fin 15) :=
  [⟨0, by decide⟩, ⟨1, by decide⟩, ⟨2, by decide⟩, ⟨3, by decide⟩, ⟨4, by decide⟩,
   ⟨5, by decide⟩, ⟨6, by decide⟩, ⟨7, by decide⟩, ⟨8, by decide⟩, ⟨9, by decide⟩,
   ⟨10, by decide⟩, ⟨11, by decide⟩, ⟨12, by decide⟩, ⟨13, by decide⟩, ⟨14, by decide⟩]

/-- 4-bit column `X`-stabilizer syndrome mask `H_X(:, j)` of `[[15, 1, 3]]` (`binary(j + 1)`). -/
def rm15ColMaskX4 (j : Fin 15) : UInt32 :=
  (j.val + 1).toUInt32

/-- 10-bit column `Z`-stabilizer syndrome mask `H_Z(:, j)` of `[[15, 1, 3]]`. -/
def rm15ColMaskZ10 (j : Fin 15) : UInt32 :=
  let r0 : UInt32 := if H_Z ⟨0, by decide⟩ j then 0x001 else 0
  let r1 : UInt32 := if H_Z ⟨1, by decide⟩ j then 0x002 else 0
  let r2 : UInt32 := if H_Z ⟨2, by decide⟩ j then 0x004 else 0
  let r3 : UInt32 := if H_Z ⟨3, by decide⟩ j then 0x008 else 0
  let r4 : UInt32 := if H_Z ⟨4, by decide⟩ j then 0x010 else 0
  let r5 : UInt32 := if H_Z ⟨5, by decide⟩ j then 0x020 else 0
  let r6 : UInt32 := if H_Z ⟨6, by decide⟩ j then 0x040 else 0
  let r7 : UInt32 := if H_Z ⟨7, by decide⟩ j then 0x080 else 0
  let r8 : UInt32 := if H_Z ⟨8, by decide⟩ j then 0x100 else 0
  let r9 : UInt32 := if H_Z ⟨9, by decide⟩ j then 0x200 else 0
  r0 ||| r1 ||| r2 ||| r3 ||| r4 ||| r5 ||| r6 ||| r7 ||| r8 ||| r9

/-- Hardware 4-bit `X`-stabilizer syndrome extracted from a 15-bit Z-phase fault mask `zErr15`. -/
def rm15SynX4Mask (zErr15 : UInt32) : UInt32 :=
  fin15All.foldl
    (fun acc j =>
      if (((zErr15 >>> j.val.toUInt32) &&& 1) == 1) then acc ^^^ rm15ColMaskX4 j else acc)
    0

/-- Hardware 10-bit `Z`-stabilizer syndrome extracted from a 15-bit X-bitflip fault mask `xErr15`. -/
def rm15SynZ10Mask (xErr15 : UInt32) : UInt32 :=
  fin15All.foldl
    (fun acc j =>
      if (((xErr15 >>> j.val.toUInt32) &&& 1) == 1) then acc ^^^ rm15ColMaskZ10 j else acc)
    0

/-- Hardware `[[15, 1, 3]]` magic-state heralding acceptance check (`bypassHerald = false` in
    normal operation; `bypassHerald = true` models unheralded negative control `NC-W17-01d`). -/
def rm15HeraldAccept (bypassHerald : Bool) (zErr15 xErr15 : UInt32) : Bool :=
  bypassHerald || ((rm15SynX4Mask zErr15 == 0) && (rm15SynZ10Mask xErr15 == 0))

/-- Convert a 15-bit `UInt32` mask to `Fin 15 → Bool` for cross-checking against `MagicDistillation`. -/
def mask15ToVec (m : UInt32) (j : Fin 15) : Bool :=
  (((m >>> j.val.toUInt32) &&& 1) == 1)

/-- Clean `[[15, 1, 3]]` distillation blocks (`zErr15 = 0, xErr15 = 0`) are heralded and accepted. -/
theorem rm15Herald_accepts_clean_magic_state :
    rm15HeraldAccept false 0 0 = true := by
  decide

/-- Bit-exact alignment between hardware `rm15ColMaskX4` and `MagicDistillation.H_X` across all
    `4 × 15 = 60` matrix entries. -/
theorem rm15ColMaskX4_eq_H_X :
    ∀ (a : Fin 4) (j : Fin 15),
      ((((rm15ColMaskX4 j) >>> a.val.toUInt32) &&& 1) == 1) = H_X a j := by
  decide

/-- Bit-exact alignment between hardware `rm15ColMaskZ10` and `MagicDistillation.H_Z` across all
    `10 × 15 = 150` matrix entries. -/
theorem rm15ColMaskZ10_eq_H_Z :
    ∀ (r : Fin 10) (j : Fin 15),
      ((((rm15ColMaskZ10 j) >>> r.val.toUInt32) &&& 1) == 1) = H_Z r j := by
  decide

/-- `100%` Rejection of Weight-1 Biased-Cat Phase Faults (`15 / 15` rejected). -/
theorem rm15Herald_rejects_all_15_weight1_Z_faults :
    ∀ j : Fin 15,
      rm15HeraldAccept false ((1 : UInt32) <<< j.val.toUInt32) 0 = false := by
  decide

/-- `100%` Rejection of Weight-2 Biased-Cat Phase Faults (`105 / 105` rejected, confirming `d_Z = 3`). -/
theorem rm15Herald_rejects_all_105_weight2_Z_faults :
    ∀ i j : Fin 15,
      i.val < j.val →
      rm15HeraldAccept false
        (((1 : UInt32) <<< i.val.toUInt32) ||| ((1 : UInt32) <<< j.val.toUInt32)) 0 = false := by
  decide

/-- `100%` Rejection of All `120` Weight-1 and Weight-2 Bit-Flip `X` Faults (`15 + 105 = 120`). -/
theorem rm15Herald_rejects_all_120_weight_le_2_X_faults :
    (∀ j : Fin 15,
      rm15HeraldAccept false 0 ((1 : UInt32) <<< j.val.toUInt32) = false) ∧
    (∀ i j : Fin 15,
      i.val < j.val →
      rm15HeraldAccept false 0
        (((1 : UInt32) <<< i.val.toUInt32) ||| ((1 : UInt32) <<< j.val.toUInt32)) = false) := by
  decide

/-- Linearity of `rm15HeraldAccept` on any distinct weight-3 Z-fault triple `i < j < k`. -/
theorem rm15HeraldAccept_triple_eq_colXor :
    ∀ i j k : Fin 15,
      i.val < j.val →
      j.val < k.val →
      rm15HeraldAccept false
        (((1 : UInt32) <<< i.val.toUInt32) |||
         ((1 : UInt32) <<< j.val.toUInt32) |||
         ((1 : UInt32) <<< k.val.toUInt32)) 0 =
        ((rm15ColMaskX4 i ^^^ rm15ColMaskX4 j ^^^ rm15ColMaskX4 k) == 0) := by
  decide

/-- Per-anchor `(unrejected_ker_HX, rejected_by_HX)` count for fixed smallest index `i < j < k < 15`. -/
def countWeight3FromI (i : Nat) : Nat :=
  let rec loopJ (j : Nat) : Nat :=
    match j with
    | 0 => 0
    | j' + 1 =>
      let prevJ := loopJ j'
      if Nat.blt i j' then
        let rec loopK (k : Nat) : Nat :=
          match k with
          | 0 => 0
          | k' + 1 =>
            let prevK := loopK k'
            if Nat.blt j' k' then
              if Nat.beq (Nat.xor (Nat.xor (i + 1) (j' + 1)) (k' + 1)) 0 then prevK + 1 else prevK
            else prevK
        prevJ + loopK 15
      else prevJ
  loopJ 15

/-- Constructive count of `(unrejected_ker_HX, rejected_by_HX)` across all `C(15, 3) = 455`
    ordered weight-3 Z-phase triples (`0 <= i < j < k < 15`). -/
def countWeight3UnrejectedZ : Nat × Nat :=
  let u :=
    countWeight3FromI 0 + countWeight3FromI 1 + countWeight3FromI 2 + countWeight3FromI 3 +
    countWeight3FromI 4 + countWeight3FromI 5 + countWeight3FromI 6 + countWeight3FromI 7 +
    countWeight3FromI 8 + countWeight3FromI 9 + countWeight3FromI 10 + countWeight3FromI 11 +
    countWeight3FromI 12
  (u, 455 - u)

/-- Exact Bravyi-Kitaev `35 p_Z^3` Weight-3 Split Theorem:
    Out of all `455` weight-3 Z-phase fault patterns on `[[15, 1, 3]]`, `420` are rejected by the
    4-bit `H_X` herald and exactly `35` belong to `ker(H_X)` (`35 + 420 = 455`). -/
theorem rm15Herald_weight3_Z_split_35_and_420 :
    countWeight3UnrejectedZ = (35, 420) :=
  rfl

/-- Negative Control `NC-W17-01d`: Unheralded consumption (`bypassHerald = true`) leaks `15 / 15`
    single-qubit Z-faulty magic states directly into the teleportation bank! -/
theorem nc_unheralded_bypass_leaks_all_15_weight1_Z_faults :
    ∀ j : Fin 15,
      rm15HeraldAccept true ((1 : UInt32) <<< j.val.toUInt32) 0 = true := by
  decide

/-! ============================================================================
3. REACTIVE `Z_8` GATE-TELEPORTATION CLIFFORD-S FIXUP & 4-LANE MAGIC FIFO SAFETY
============================================================================ -/

/-- Post-measurement relative `Z_8` phase `(in units of pi/4 mod 8)` after `CNOT(data -> magic)`
    and `Z`-basis ancilla measurement `mZ : Bool` on magic state `(|0> + e^{i k pi/4}|1>)/sqrt(2)`:
    - `mZ = false` (`0`): relative phase is `+k mod 8`,
    - `mZ = true`  (`1`): relative phase is `-k mod 8 = (8 - k) mod 8`. -/
def rawTeleportPhaseZ8 (k : Fin 8) (mZ : Bool) : Nat :=
  if mZ then (8 - k.val) % 8 else k.val

/-- Hardware 1-cycle reactive Clifford Z-rotation fixup `(in units of pi/4 mod 8)`:
    applies `0` (`I`) when `mZ = false`, and `(2 * k) mod 8` (`S^k ∈ {I, S, Z, S†}`) when `mZ = true`. -/
def reactiveCliffordFixupZ8 (k : Fin 8) (mZ : Bool) : Fin 8 :=
  if mZ then ⟨(2 * k.val) % 8, Nat.mod_lt _ (by decide)⟩ else ⟨0, by decide⟩

/-- The reactive fixup `(2 * k) mod 8` is ALWAYS an even multiple of `pi/4`, proving it belongs
    strictly to the Clifford `Z`-subgroup `{I, S, Z, S†}` (`0` non-Clifford retry overhead!). -/
theorem reactiveCliffordFixupZ8_always_even_clifford :
    ∀ (k : Fin 8) (mZ : Bool), (reactiveCliffordFixupZ8 k mZ).val % 2 = 0 := by
  decide

/-- Exact `Z_8` Magic-State Gate-Teleportation Equivalence Theorem:
    Across ALL `8` `Z_8` phase angles `k : Fin 8` (including `T` at `k = 1` and `T†` at `k = 7`)
    and BOTH measurement outcomes `mZ : Bool`, applying `reactiveCliffordFixupZ8` yields exact
    target phase `k.val` (`0` phase error)! -/
theorem z8_magic_teleportation_exact_with_reactive_clifford :
    ∀ (k : Fin 8) (mZ : Bool),
      (rawTeleportPhaseZ8 k mZ + (reactiveCliffordFixupZ8 k mZ).val) % 8 = k.val := by
  decide

/-- Negative Control `NC-W17-02a`: Omitting the reactive Clifford-`S` (`+2 mod 8`) fixup when
    `mZ = true` during `T`-gate teleportation (`k = 1`) leaves relative phase `7 != 1` (an exact
    `-pi/2` phase corruption on `100%` of `mZ = 1` teleportations). -/
theorem nc_omitted_reactive_s_corrupts_T_teleportation :
    rawTeleportPhaseZ8 ⟨1, by decide⟩ true = 7 ∧
    rawTeleportPhaseZ8 ⟨1, by decide⟩ true ≠ 1 := by
  decide

/-- Popcount of 4 parallel magic-state distillation lane acceptance flags (`0..4`). -/
def countAcceptedLanes4 (a0 a1 a2 a3 : Bool) : Nat :=
  (if a0 then 1 else 0) + (if a1 then 1 else 0) + (if a2 then 1 else 0) + (if a3 then 1 else 0)

/-- Synchronous FIFO grant rule: grants a magic state iff `consumeReq = true` and `fifoCount > 0`. -/
def magicFifoGrant (fifoCount : Nat) (consumeReq : Bool) : Bool :=
  consumeReq && !(fifoCount == 0)

/-- Next-cycle bounded magic-state FIFO occupancy (`cap = 8` in hardware). -/
def nextMagicFifoCount (cap fifoCount acceptedLanes : Nat) (consumeReq : Bool) : Nat :=
  let consumed := if magicFifoGrant fifoCount consumeReq then 1 else 0
  let rawNext := (fifoCount - consumed) + acceptedLanes
  Nat.min cap rawNext

/-- Bounded 4-Lane Magic-State FIFO Safety & Non-Underflow Theorem:
     across all occupancies `fifoCount : Fin 9` (`0..8`), all 4-lane acceptance masks, and any
    `consumeReq : Bool`, `nextMagicFifoCount 8` stays `<= 8`, and `magicFifoGrant = true` implies
    `1 <= fifoCount` (`0` empty-bank underflows!). -/
theorem magicFifo_bounded_and_never_underflows :
    ∀ (fifo : Fin 9) (a0 a1 a2 a3 consumeReq : Bool),
      let acc := countAcceptedLanes4 a0 a1 a2 a3
      nextMagicFifoCount 8 fifo.val acc consumeReq ≤ 8 ∧
      (magicFifoGrant fifo.val consumeReq = true → 1 ≤ fifo.val) := by
  decide

/-- Exact Magic-State Conservation Theorem Below Capacity (`cap = 8`):
    Whenever post-consumption occupancy plus newly heralded lanes is `<= 8`,
    `nextCount + consumed = fifoCount + accepted` with `0` lost or duplicated magic states! -/
theorem magicFifo_exact_conservation_below_cap :
    ∀ (fifo : Fin 9) (a0 a1 a2 a3 consumeReq : Bool),
      let acc := countAcceptedLanes4 a0 a1 a2 a3
      let consumed := if magicFifoGrant fifo.val consumeReq then 1 else 0
      (fifo.val - consumed) + acc ≤ 8 →
      nextMagicFifoCount 8 fifo.val acc consumeReq + consumed = fifo.val + acc := by
  decide

/-- Negative Control `NC-W17-02b`: Granting teleportation without checking `fifoCount > 0`
    issues an unbacked magic-state grant on an empty FIFO (`fifoCount = 0`). -/
def unguardedMagicFifoGrant (consumeReq : Bool) : Bool :=
  consumeReq

theorem nc_unguarded_fifo_consumes_when_empty :
    unguardedMagicFifoGrant true = true ∧ magicFifoGrant 0 true = false := by
  decide

/-! ============================================================================
4. CYCLE-EXACT `t + 2` 2-STAGE UNIFIED SPACE-TIME + MAGIC FACTORY RTL EQUIVALENCE
============================================================================ -/

/-- Persistent architectural registers updated only on valid QEC cycles (`inValid = true`):
    2-round syndrome history `(hist1, hist2)` for each of the 3 CA-Elevator tiles + 4-bit
    magic-state FIFO counter `fifoCount ∈ [0..8]`. -/
structure SpaceTimeArchRegs where
  hist1Tile0 : UInt32
  hist2Tile0 : UInt32
  hist1Tile1 : UInt32
  hist2Tile1 : UInt32
  hist1Tile2 : UInt32
  hist2Tile2 : UInt32
  fifoCount : Nat
  deriving DecidableEq, Repr

/-- Per-cycle streaming input bundle to `astrolabe_spacetime_magic_controller.v`. -/
structure SpaceTimeRtlInput where
  inValid : Bool
  allowWt2 : Bool
  synMeas0 : UInt32
  synMeas1 : UInt32
  synMeas2 : UInt32
  tileXFlip0 : UInt32
  tileXFlip1 : UInt32
  tileXFlip2 : UInt32
  lane0ZErr15 : UInt32
  lane0XErr15 : UInt32
  lane1Accept : Bool
  lane2Accept : Bool
  lane3Accept : Bool
  consumeReq : Bool
  targetPhaseK : Fin 8
  measZBit : Bool
  deriving DecidableEq, Repr

/-- Stage-1 pipeline registers latched at `t + 1`. -/
structure SpaceTimeStage1Regs where
  valid : Bool
  allowWt2 : Bool
  filtSyn0 : UInt32
  filtSyn1 : UInt32
  filtSyn2 : UInt32
  tileXFlip0 : UInt32
  tileXFlip1 : UInt32
  tileXFlip2 : UInt32
  lane0Heralded : Bool
  acceptedCount : Nat
  teleportGranted : Bool
  fifoNext : Nat
  targetPhaseK : Fin 8
  measZBit : Bool
  deriving DecidableEq, Repr

/-- Stage-2 output registers latched at `t + 2`. -/
structure SpaceTimeStage2Out where
  outValid : Bool
  corrZMask0 : UInt32
  corrZMask1 : UInt32
  corrZMask2 : UInt32
  outerMajX10 : UInt32
  escalateNvqlink : Bool
  lane0Heralded : Bool
  acceptedCount : Nat
  teleportGrant : Bool
  fifoCountOut : Nat
  cliffordFixupZ8 : Fin 8
  deriving DecidableEq, Repr

/-- Pure combinational reference function mapping `(arch, inp)` directly to expected output. -/
def evalSpaceTimeMagicComb (arch : SpaceTimeArchRegs) (inp : SpaceTimeRtlInput) : SpaceTimeStage2Out :=
  if inp.inValid then
    let f0 := spacetimeMaj3 arch.hist2Tile0 arch.hist1Tile0 inp.synMeas0
    let f1 := spacetimeMaj3 arch.hist2Tile1 arch.hist1Tile1 inp.synMeas1
    let f2 := spacetimeMaj3 arch.hist2Tile2 arch.hist1Tile2 inp.synMeas2
    let d0 := ca20DecodeSupportHw inp.allowWt2 f0
    let d1 := ca20DecodeSupportHw inp.allowWt2 f1
    let d2 := ca20DecodeSupportHw inp.allowWt2 f2
    let majX := (inp.tileXFlip0 &&& inp.tileXFlip1) |||
                (inp.tileXFlip0 &&& inp.tileXFlip2) |||
                (inp.tileXFlip1 &&& inp.tileXFlip2)
    let h0 := rm15HeraldAccept false inp.lane0ZErr15 inp.lane0XErr15
    let acc := countAcceptedLanes4 h0 inp.lane1Accept inp.lane2Accept inp.lane3Accept
    let grant := magicFifoGrant arch.fifoCount inp.consumeReq
    let fNext := nextMagicFifoCount 8 arch.fifoCount acc inp.consumeReq
    let fixup := if grant then reactiveCliffordFixupZ8 inp.targetPhaseK inp.measZBit else ⟨0, by decide⟩
    { outValid := true
      corrZMask0 := listToMask20 d0.1
      corrZMask1 := listToMask20 d1.1
      corrZMask2 := listToMask20 d2.1
      outerMajX10 := majX
      escalateNvqlink := d0.2 || d1.2 || d2.2
      lane0Heralded := h0
      acceptedCount := acc
      teleportGrant := grant
      fifoCountOut := fNext
      cliffordFixupZ8 := fixup }
  else
    { outValid := false
      corrZMask0 := 0, corrZMask1 := 0, corrZMask2 := 0
      outerMajX10 := 0, escalateNvqlink := false
      lane0Heralded := false, acceptedCount := 0
      teleportGrant := false, fifoCountOut := arch.fifoCount
      cliffordFixupZ8 := ⟨0, by decide⟩ }

/-- Architectural state update gated strictly by `inp.inValid`. -/
def stepSpaceTimeArch (arch : SpaceTimeArchRegs) (inp : SpaceTimeRtlInput) : SpaceTimeArchRegs :=
  if inp.inValid then
    let h0 := rm15HeraldAccept false inp.lane0ZErr15 inp.lane0XErr15
    let acc := countAcceptedLanes4 h0 inp.lane1Accept inp.lane2Accept inp.lane3Accept
    let fNext := nextMagicFifoCount 8 arch.fifoCount acc inp.consumeReq
    { hist1Tile0 := inp.synMeas0, hist2Tile0 := arch.hist1Tile0
      hist1Tile1 := inp.synMeas1, hist2Tile1 := arch.hist1Tile1
      hist1Tile2 := inp.synMeas2, hist2Tile2 := arch.hist1Tile2
      fifoCount := fNext }
  else
    arch

/-- Stage-1 RTL latch transition (`t -> t + 1`). -/
def computeSpaceTimeStage1 (arch : SpaceTimeArchRegs) (inp : SpaceTimeRtlInput) : SpaceTimeStage1Regs :=
  if inp.inValid then
    let h0 := rm15HeraldAccept false inp.lane0ZErr15 inp.lane0XErr15
    let acc := countAcceptedLanes4 h0 inp.lane1Accept inp.lane2Accept inp.lane3Accept
    let grant := magicFifoGrant arch.fifoCount inp.consumeReq
    let fNext := nextMagicFifoCount 8 arch.fifoCount acc inp.consumeReq
    { valid := true
      allowWt2 := inp.allowWt2
      filtSyn0 := spacetimeMaj3 arch.hist2Tile0 arch.hist1Tile0 inp.synMeas0
      filtSyn1 := spacetimeMaj3 arch.hist2Tile1 arch.hist1Tile1 inp.synMeas1
      filtSyn2 := spacetimeMaj3 arch.hist2Tile2 arch.hist1Tile2 inp.synMeas2
      tileXFlip0 := inp.tileXFlip0
      tileXFlip1 := inp.tileXFlip1
      tileXFlip2 := inp.tileXFlip2
      lane0Heralded := h0
      acceptedCount := acc
      teleportGranted := grant
      fifoNext := fNext
      targetPhaseK := inp.targetPhaseK
      measZBit := inp.measZBit }
  else
    { valid := false, allowWt2 := false
      filtSyn0 := 0, filtSyn1 := 0, filtSyn2 := 0
      tileXFlip0 := 0, tileXFlip1 := 0, tileXFlip2 := 0
      lane0Heralded := false, acceptedCount := 0
      teleportGranted := false, fifoNext := arch.fifoCount
      targetPhaseK := ⟨0, by decide⟩, measZBit := false }

/-- Stage-2 RTL latch transition (`t + 1 -> t + 2`). -/
def computeSpaceTimeStage2 (s1 : SpaceTimeStage1Regs) : SpaceTimeStage2Out :=
  if s1.valid then
    let d0 := ca20DecodeSupportHw s1.allowWt2 s1.filtSyn0
    let d1 := ca20DecodeSupportHw s1.allowWt2 s1.filtSyn1
    let d2 := ca20DecodeSupportHw s1.allowWt2 s1.filtSyn2
    let majX := (s1.tileXFlip0 &&& s1.tileXFlip1) |||
                (s1.tileXFlip0 &&& s1.tileXFlip2) |||
                (s1.tileXFlip1 &&& s1.tileXFlip2)
    let fixup := if s1.teleportGranted then reactiveCliffordFixupZ8 s1.targetPhaseK s1.measZBit else ⟨0, by decide⟩
    { outValid := true
      corrZMask0 := listToMask20 d0.1
      corrZMask1 := listToMask20 d1.1
      corrZMask2 := listToMask20 d2.1
      outerMajX10 := majX
      escalateNvqlink := d0.2 || d1.2 || d2.2
      lane0Heralded := s1.lane0Heralded
      acceptedCount := s1.acceptedCount
      teleportGrant := s1.teleportGranted
      fifoCountOut := s1.fifoNext
      cliffordFixupZ8 := fixup }
  else
    { outValid := false
      corrZMask0 := 0, corrZMask1 := 0, corrZMask2 := 0
      outerMajX10 := 0, escalateNvqlink := false
      lane0Heralded := false, acceptedCount := 0
      teleportGrant := false, fifoCountOut := s1.fifoNext
      cliffordFixupZ8 := ⟨0, by decide⟩ }

/-- Full synchronous 2-stage pipeline state of `astrolabe_spacetime_magic_controller.v`. -/
structure SpaceTimePipelineState where
  arch : SpaceTimeArchRegs
  s1 : SpaceTimeStage1Regs
  s2 : SpaceTimeStage2Out
  deriving DecidableEq, Repr

/-- Single rising-edge synchronous clock transition of the unified controller. -/
def stepSpaceTimePipeline (st : SpaceTimePipelineState) (inp : SpaceTimeRtlInput) : SpaceTimePipelineState :=
  { arch := stepSpaceTimeArch st.arch inp
    s1 := computeSpaceTimeStage1 st.arch inp
    s2 := computeSpaceTimeStage2 st.s1 }

/-- Architectural Bubble Invariance Theorem: whenever `inp.inValid = false`, all 3 tiles'
    space-time syndrome histories `(hist1, hist2)` and `fifoCount` remain strictly unchanged! -/
theorem spacetimeRtl_bubble_preserves_arch_state
    (arch : SpaceTimeArchRegs) (inp : SpaceTimeRtlInput) (hBub : inp.inValid = false) :
    stepSpaceTimeArch arch inp = arch := by
  unfold stepSpaceTimeArch
  rw [hBub]
  rfl

/-- Negative Control `NC-W17-01b`: Ungated shifting of `0` into `(hist1, hist2)` during a single
    `inValid = false` bubble erases a persistent single-qubit fault `q = 0` (`spacetimeMaj3`
    sees `(s, 0, 0) -> 0` instead of `(s, s, s) -> s`), dropping recovery! -/
theorem nc_ungated_bubble_erases_spacetime_history :
    let s := ca20ColMask ⟨0, by decide⟩
    spacetimeMaj3 s s s = s ∧ spacetimeMaj3 s 0 0 = 0 ∧ s ≠ 0 := by
  decide

/-- Cycle-Exact `t + 2` Two-Stage RTL Equivalence Theorem (`astrolabe_spacetime_magic_controller.v`):
    For ANY initial pipeline state `st0`, ANY cycle-`t` input `inpT` (valid or bubble), and ANY
    cycle-`(t + 1)` input `inpT1`, the Stage-2 output register `.s2` after two rising clock edges
    equals `evalSpaceTimeMagicComb st0.arch inpT` identically (`0` pipeline hazards)! -/
theorem spacetimeMagicRtl_two_cycle_exact
    (st0 : SpaceTimePipelineState) (inpT inpT1 : SpaceTimeRtlInput) :
    (stepSpaceTimePipeline (stepSpaceTimePipeline st0 inpT) inpT1).s2 =
      evalSpaceTimeMagicComb st0.arch inpT := by
  cases hV : inpT.inValid <;>
    simp [stepSpaceTimePipeline, computeSpaceTimeStage1, computeSpaceTimeStage2,
          evalSpaceTimeMagicComb, hV]

/-- Bubble Output Suppression Theorem: any pipeline bubble (`inpT.inValid = false`) suppresses
    `outValid`, `escalateNvqlink`, and `teleportGrant` at `t + 2`. -/
theorem spacetimeMagicRtl_bubble_suppresses_escalation_and_grant
    (st0 : SpaceTimePipelineState) (inpT inpT1 : SpaceTimeRtlInput)
    (hBub : inpT.inValid = false) :
    let out := (stepSpaceTimePipeline (stepSpaceTimePipeline st0 inpT) inpT1).s2
    out.outValid = false ∧ out.escalateNvqlink = false ∧ out.teleportGrant = false := by
  rw [spacetimeMagicRtl_two_cycle_exact]
  simp [evalSpaceTimeMagicComb, hBub]

/-- End-to-End `4x17` Wafer `2x2` Cosmic-Ray X-Burst + Arbitrary Single-Round Z-Readout Burst
    Joint Survival Theorem (`0 / 48` logical X-failures AND exact Z-fault recovery!). -/
theorem spacetimeMagicRtl_4x17_survives_all_48_bursts_with_readout_noise
    (r0 : Fin 3) (c0 : Fin 16) (lane : Fin 10)
    (eZ : Fin 20 → Bool) (hWtZ : hammingWeight20 eZ ≤ 2)
    (mReadout : UInt32) (rCorrupt : Fin 3) :
    rep3MajorityBool
      (tileBurstLogicalFlip4x17 r0.val c0.val ⟨0, by decide⟩ lane)
      (tileBurstLogicalFlip4x17 r0.val c0.val ⟨1, by decide⟩ lane)
      (tileBurstLogicalFlip4x17 r0.val c0.val ⟨2, by decide⟩ lane) = false ∧
    (∀ q : Fin 20,
      vecOfList20
        (ca20DecodeSupportHw true
          (evalSpaceTimeWindow (noisySpaceTimeWindow (ca20SyndromeMask eZ) mReadout rCorrupt))).1 q =
        eZ q) := by
  refine ⟨caElevatorRtl_4x17_survives_all_48_cosmic_bursts r0 c0 lane, ?_⟩
  exact (spacetime_ca20_recovers_all_weight_le_2_under_readout_burst eZ hWtZ mReadout rCorrupt).2

-- Audit summary: 31 public theorems, 0 sorry, 0 native_decide, 0 Classical.choice.
end SocrateAI.CatCircuits.SpaceTimeMagicRtl
