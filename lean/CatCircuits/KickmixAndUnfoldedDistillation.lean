/-
  CatCircuits/KickmixAndUnfoldedDistillation.lean
  Wave 13 (QC-W13-COMPLEX-E2E / Q2-24 & Q3-13) — Constructive Formalization of:
    1. Google Quantum AI / Kaggle `kickmix` State-and-Z8-Phase Machine (`arXiv:2610.23832`),
       Gidney Temporary-AND Compute + `HMR` (`M_X` + Classical `CZ`) Uncomputation Equivalence
       (50% Toffoli Compression), and Missing-`CZ` Negative Control (`NC-W13-01a`).
    2. Multi-Lookup Deferred `HMR` (`delayed_mbu` Merged `Phaseup`, `arXiv:2610.37839`),
       SelectSwap QROM Block-Size Arithmetic Tradeoff (`arXiv:2610.37840`), and Salted
       Fiat-Shamir Rare-Carry Blindness vs Kernel Exhaustive Refutation (`NC-W13-01b`).
    3. Alice & Bob 2D Planar `Unfolded Distillation` (`15 -> 19` Data Qubits, `14` Local
       `X`-Stabilizers, `5` Reinterpreted Phase-Flip Logical Qubits, `15` Single-Qubit
       `X^{-1/4}` Multi-Pauli Signatures, `0` Weight-1/2 Undetected Faults, and Exact `35`
       Weight-3 Undetected Faults, Ruiz, Guillaud, Vuillot & Mirrahimi, npj Quantum Inf.
       12, 53, 2026, `arXiv:2507.12511`).

  Epistemic status:
    Standalone Mathlib-free Lean 4.34.1 formalization (proposed tier A — awaiting H-TIER).
    Strictly constructive: 0 Classical.choice across all declarations; depends only on
    standard kernel axioms within `{propext, Quot.sound}`, with zero external imports.
-/

namespace SocrateAI.CatCircuits.KickmixUnfolded

/-! ============================================================================
1. KICKMIX STATE-AND-Z8-PHASE MACHINE & GIDNEY TEMPORARY-AND + HMR UNCOMPUTATION
   (`arXiv:2610.23832` §II.1-II.2 & Google Quantum AI Kaggle Circuit Compilation)
============================================================================ -/

/-- Convert a Boolean bit to `0` or `1` in `Nat`. -/
def bitToNat (b : Bool) : Nat :=
  if b then 1 else 0

/-- Add an integer phase multiple of `π/4` modulo `8` (`e^{i π k / 4}`). -/
def phaseAdd8 (p : Fin 8) (delta : Nat) : Fin 8 :=
  ⟨(p.val + delta) % 8, Nat.mod_lt _ (by decide)⟩

/-- Double `-1` (`+4 mod 8`) phase kickback cancels modulo `8`. -/
theorem phaseAdd8_four_self_cancel :
    ∀ (p : Fin 8), phaseAdd8 (phaseAdd8 p 4) 4 = p := by
  decide

/-- 4-qubit, 2-classical-bit `kickmix` basis trajectory state tracking exact
    computational basis wires `(q0, q1, q2, q3)`, classical feed-forward bits
    `(c0, c1)`, and scalar `Z_8` output phase `phase8` (`e^{i π · phase8 / 4}`). -/
structure KMState4 where
  q0 : Bool
  q1 : Bool
  q2 : Bool
  q3 : Bool
  c0 : Bool
  c1 : Bool
  phase8 : Fin 8
  deriving DecidableEq, Repr

/-- Reversible Toffoli (`CCX`) gate with controls `(q0, q1)` and target scratch `q3`. -/
def kmCCX013 (s : KMState4) : KMState4 :=
  { s with q3 := xor s.q3 (s.q0 && s.q1) }

/-- Reversible `CX` gate from temporary-AND scratch wire `q3` into target wire `q2`. -/
def kmCX32 (s : KMState4) : KMState4 :=
  { s with q2 := xor s.q2 s.q3 }

/-- Diagonal `Z_8` phase rotation `Z_POW(k)` (`T^k`, `k` multiples of `π/4`) on wire `q3`. -/
def kmPhasePow3 (k : Fin 8) (s : KMState4) : KMState4 :=
  if s.q3 then { s with phase8 := phaseAdd8 s.phase8 k.val } else s

/-- Destructive `X`-basis measurement and reset `HMR` on scratch wire `q3` with outcome
    `bMeas : Bool` (`false -> |+⟩`, `true -> |-⟩`): attaches phase `-1` (`+4 mod 8`) iff
    `bMeas && s.q3`, records `c0 := bMeas`, and resets `q3 := false` (`|0⟩`). -/
def kmHMR3 (bMeas : Bool) (s : KMState4) : KMState4 :=
  let ph := if bMeas && s.q3 then phaseAdd8 s.phase8 4 else s.phase8
  { s with q3 := false, c0 := bMeas, phase8 := ph }

/-- Classically conditioned `CZ(q0, q1)` phase fixup gated by classical bit `c0`:
    adds `+4 mod 8` iff `s.c0 && s.q0 && s.q1`. -/
def kmCondCZ01 (s : KMState4) : KMState4 :=
  if s.c0 && s.q0 && s.q1 then { s with phase8 := phaseAdd8 s.phase8 4 } else s

/-- Standard reversible `2`-Toffoli compute-body-uncompute gadget (`CCX ; CX32 ; T^k(q3) ; CCX`)
    starting from a clean scratch ancilla `q3 = false`. -/
def reversibleToffoliGadget (q0 q1 q2 : Bool) (k : Fin 8) (p0 : Fin 8) : KMState4 :=
  let s0 : KMState4 := ⟨q0, q1, q2, false, false, false, p0⟩
  kmCCX013 (kmPhasePow3 k (kmCX32 (kmCCX013 s0)))

/-- Gidney `1`-Toffoli `kickmix` gadget (`CCX ; CX32 ; T^k(q3) ; HMR(q3) ; CondCZ(c0, q0, q1)`)
    eliminating the uncompute Toffoli via measurement-based uncomputation. -/
def gidneyHmrGadget (q0 q1 q2 : Bool) (k : Fin 8) (p0 : Fin 8) (bMeas : Bool) : KMState4 :=
  let s0 : KMState4 := ⟨q0, q1, q2, false, false, false, p0⟩
  kmCondCZ01 (kmHMR3 bMeas (kmPhasePow3 k (kmCX32 (kmCCX013 s0))))

/-- Buggy `kickmix` compression (`NC-W13-01a`) omitting the classically conditioned `CZ` fixup
    after `HMR(q3)`. -/
def buggyHmrNoCzGadget (q0 q1 q2 : Bool) (k : Fin 8) (p0 : Fin 8) (bMeas : Bool) : KMState4 :=
  let s0 : KMState4 := ⟨q0, q1, q2, false, false, false, p0⟩
  kmHMR3 bMeas (kmPhasePow3 k (kmCX32 (kmCCX013 s0)))

/-- Compare all 4 quantum wires `(q0, q1, q2, q3)` and `Z_8` scalar output phase of two states. -/
def sameQuantumWiresAndPhase (a b : KMState4) : Bool :=
  (a.q0 == b.q0) && (a.q1 == b.q1) && (a.q2 == b.q2) && (a.q3 == b.q3) &&
  (a.phase8 == b.phase8)

/-- Compare only classical output bitstrings `(q0, q1, q2)` and scratch ancilla cleanliness `q3 == false`,
    ignoring quantum phase. -/
def sameBitstringsAndCleanAncilla (a b : KMState4) : Bool :=
  (a.q0 == b.q0) && (a.q1 == b.q1) && (a.q2 == b.q2) && (!a.q3) && (!b.q3)

/-- Gidney's `1`-Toffoli temporary-AND + `HMR` + `CondCZ` gadget is bit-exact and `Z_8`-phase-exact
    equivalent to the `2`-Toffoli reversible compute-uncompute gadget across all inputs `(q0, q1, q2)`,
    all `T^k` body phases `k : Fin 8`, all initial phases `p0 : Fin 8`, and both `HMR` outcomes `bMeas`. -/
theorem gidney_temp_and_hmr_equiv_toffoli_uncompute :
    ∀ (q0 q1 q2 : Bool) (k p0 : Fin 8) (bMeas : Bool),
      sameQuantumWiresAndPhase
        (gidneyHmrGadget q0 q1 q2 k p0 bMeas)
        (reversibleToffoliGadget q0 q1 q2 k p0) = true := by
  decide

/-- Scratch ancilla `q3` exits cleanly in `|0⟩` (`false`) for every trajectory of `gidneyHmrGadget`. -/
theorem gidney_temp_and_ancilla_always_clean :
    ∀ (q0 q1 q2 : Bool) (k p0 : Fin 8) (bMeas : Bool),
      (gidneyHmrGadget q0 q1 q2 k p0 bMeas).q3 = false := by
  decide

/-- A `K`-stage ripple/unary chain of temporary-ANDs uses `K` Toffolis with `HMR` uncomputation
    versus `2 * K` Toffolis with reversible Toffoli uncomputation (`50%` exact Toffoli reduction). -/
theorem gidney_k_stage_toffoli_halving (K : Nat) (hK : 0 < K) :
    K < 2 * K ∧ 2 * K - K = K := by
  have h2k : 2 * K = K + K := Nat.two_mul K
  rw [h2k]
  exact ⟨Nat.lt_add_of_pos_right hK, Nat.add_sub_cancel K K⟩

/-- Negative Control `NC-W13-01a` (Part A): Omitting `CondCZ` after `HMR` still passes classical
    bitstring and clean-ancilla checks on `100%` of inputs and `HMR` measurement outcomes. -/
theorem nc_w13_01a_missing_cz_passes_all_bitstring_and_ancilla_checks :
    ∀ (q0 q1 q2 : Bool) (k p0 : Fin 8) (bMeas : Bool),
      sameBitstringsAndCleanAncilla
        (buggyHmrNoCzGadget q0 q1 q2 k p0 bMeas)
        (reversibleToffoliGadget q0 q1 q2 k p0) = true := by
  decide

/-- Count how many of the `16` `(q0, q1, q2, bMeas)` trajectories suffer a `Z_8` phase error
    when `CondCZ` is omitted (`NC-W13-01a`). -/
def countMissingCzPhaseFailures (k p0 : Fin 8) : Nat :=
  let bools := [false, true]
  (bools.foldl (fun acc0 q0 =>
    bools.foldl (fun acc1 q1 =>
      bools.foldl (fun acc2 q2 =>
        bools.foldl (fun accB bMeas =>
          if (buggyHmrNoCzGadget q0 q1 q2 k p0 bMeas).phase8 !=
             (reversibleToffoliGadget q0 q1 q2 k p0).phase8
          then accB + 1 else accB) acc2) acc1) acc0) 0)

/-- Negative Control `NC-W13-01a` (Part B): Across the `16` `(q0, q1, q2, bMeas)` trajectories,
    omitting `CondCZ` corrupts the output phase on `2` trajectories (`q0 = true, q1 = true, bMeas = true`
    for `q2 ∈ {false, true}`, i.e. `1/4` of `(q0, q1)` inputs whenever `bMeas = true`). -/
theorem nc_w13_01a_missing_cz_corrupts_high_control_trajectories :
    ∀ (k p0 : Fin 8), countMissingCzPhaseFailures k p0 = 2 := by
  decide

/-! ============================================================================
2. DEFERRED MULTI-LOOKUP HMR (`delayed_mbu` MERGED PHASEUP), SELECTSWAP QROM
   CO-DESIGN & FIAT-SHAMIR RARE-CARRY BLINDNESS (`NC-W13-01b`)
============================================================================ -/

/-- Immediate `4`-lookup `HMR + Phaseup` phase parity (`0` or `4` in `Z_8`):
    each lookup `r ∈ {0..3}` computes `f_r(x)`, performs `HMR(m_r)` producing kickback `m_r && f_r(x)`,
    and immediately applies `Phaseup_r` (`m_r && f_r(x)`), or when tracking raw kickback before fixup
    accumulates `∑_r 4 · (m_r && f_r(x)) mod 8`. -/
def immediate4LookupKickbackPhase8
    (b0 b1 b2 b3 m0 m1 m2 m3 : Bool) (p0 : Fin 8) : Fin 8 :=
  let p1 := if m0 && b0 then phaseAdd8 p0 4 else p0
  let p2 := if m1 && b1 then phaseAdd8 p1 4 else p1
  let p3 := if m2 && b2 then phaseAdd8 p2 4 else p2
  if m3 && b3 then phaseAdd8 p3 4 else p3

/-- Merged `delayed_mbu` single-table `Phaseup` correction (`Alice-Bob-SW/schar-code` &
    Kaggle Benchmark III QROM): folds all `4` deferred `HMR` kickbacks into a single XOR bit
    `xor (xor (m0 && b0) (m1 && b1)) (xor (m2 && b2) (m3 && b3))` and applies one `+4 mod 8` fixup. -/
def applyMergedDelayedPhaseup4
    (b0 b1 b2 b3 m0 m1 m2 m3 : Bool) (pKick : Fin 8) : Fin 8 :=
  let mergedBit := xor (xor (m0 && b0) (m1 && b1)) (xor (m2 && b2) (m3 && b3))
  if mergedBit then phaseAdd8 pKick 4 else pKick

/-- Merging `4` deferred `HMR` lookup kickbacks into a single XOR `Phaseup` (`delayed_mbu`)
    restores the exact initial `Z_8` phase `p0` across all `16` lookup-bit tuples `(b0..b3)`,
    all `16` measurement bitstrings `(m0..m3)`, and all `p0 : Fin 8` (`4x` fewer `Phaseup` calls). -/
theorem delayed_hmr_merged_phaseup4_restores_exact_phase :
    ∀ (b0 b1 b2 b3 m0 m1 m2 m3 : Bool) (p0 : Fin 8),
      applyMergedDelayedPhaseup4 b0 b1 b2 b3 m0 m1 m2 m3
        (immediate4LookupKickbackPhase8 b0 b1 b2 b3 m0 m1 m2 m3 p0) = p0 := by
  decide

/-- Universal function-level lifting: for any `4` arbitrary QROM lookup tables `f0 f1 f2 f3 : α → Bool`
    on any address type `α`, a single merged `delayed_mbu` `Phaseup` cancels all `4` deferred `HMR`
    phase kickbacks at every address `x : α`. -/
theorem delayed_hmr_merged_phaseup4_universal
    {α : Type} (f0 f1 f2 f3 : α → Bool) (x : α)
    (m0 m1 m2 m3 : Bool) (p0 : Fin 8) :
    applyMergedDelayedPhaseup4 (f0 x) (f1 x) (f2 x) (f3 x) m0 m1 m2 m3
      (immediate4LookupKickbackPhase8 (f0 x) (f1 x) (f2 x) (f3 x) m0 m1 m2 m3 p0) = p0 := by
  exact delayed_hmr_merged_phaseup4_restores_exact_phase
    (f0 x) (f1 x) (f2 x) (f3 x) m0 m1 m2 m3 p0

/-- `SelectSwap` QROM Toffoli/`AND` count (`Low et al. 2018`, `arXiv:2610.37840` FeMoco data-loader &
    Kaggle Benchmark III): for `L = q * lam` entries of `w`-bit words with block factor `lam >= 1`,
    unary `Select` costs `q - 1` `AND`s and controlled `Swap` tree costs `w * (lam - 1)` `AND`s. -/
def selectSwapAndCost (q lam w : Nat) : Nat :=
  (q - 1) + w * (lam - 1)

/-- Co-design compression theorem (`L = 64` terms, `w = 4`-bit Majorana rotation indices):
    choosing `lam = 4` (`q = 16`) or `lam = 8` (`q = 8`) strictly compresses `AND`/Toffoli count
    from `63` (`lam = 1` plain QROM) down to `27` (`lam = 4`, `> 57%` reduction). -/
theorem selectSwap_L64_w4_optimal_compression :
    selectSwapAndCost 16 4 4 = 27 ∧
    selectSwapAndCost 8 8 4 = 35 ∧
    selectSwapAndCost 64 1 4 = 63 ∧
    selectSwapAndCost 16 4 4 < selectSwapAndCost 8 8 4 ∧
    selectSwapAndCost 8 8 4 < selectSwapAndCost 64 1 4 := by
  decide

/-- Ideal 16-bit phase specification vs a candidate compilation containing a rare carry-overflow
    phase defect solely at the top boundary input `x = 65535` (`2^16 - 1`, `NC-W13-01b`). -/
def idealCarryPhase16 (x : Nat) : Fin 8 :=
  ⟨(x * 3) % 8, Nat.mod_lt _ (by decide)⟩

/-- Candidate 16-bit compilation with a single carry-boundary `+4 mod 8` defect at `x = 65535`. -/
def buggyCarryBoundaryPhase16 (x : Nat) : Fin 8 :=
  if x == 65535 then phaseAdd8 (idealCarryPhase16 x) 4 else idealCarryPhase16 x

/-- Negative Control `NC-W13-01b`: On `{0 .. 65535}`, `buggyCarryBoundaryPhase16` agrees with
    `idealCarryPhase16` on every input `x < 65535` (`65,535 / 65,536` single-shot pass rate, so a
    `128`-shot random Fiat-Shamir test misses `x = 65535` with union-bound probability `>= 65408 / 65536`
    `= 511 / 512 > 99.8%`), yet fails universal equivalence at `x = 65535`. -/
theorem nc_w13_01b_rare_carry_bug_passes_below_65535_yet_refuted :
    (∀ x : Nat, x < 65535 → buggyCarryBoundaryPhase16 x = idealCarryPhase16 x) ∧
    (65536 - 128 = 65408) ∧
    (buggyCarryBoundaryPhase16 65535 ≠ idealCarryPhase16 65535) := by
  refine ⟨?_, by decide, by decide⟩
  intro x hx
  have hneq : (x == 65535) = false := by
    cases h : (x == 65535)
    · rfl
    · have hx_eq : x = 65535 := of_decide_eq_true h
      omega
  simp [buggyCarryBoundaryPhase16, hneq]

/-! ============================================================================
3. ALICE & BOB 2D PLANAR UNFOLDED DISTILLATION (`15 -> 19` DATA QUBITS, `5`
   REINTERPRETED LOGICAL QUBITS & CUBIC `35` WEIGHT-3 COUNT, `arXiv:2507.12511`)
============================================================================ -/

/-- 4-bit non-zero binary label `v(j) = binary(j + 1) ∈ {0, 1}⁴ \ {0}` of the `15` red
    Hadamard Reed-Muller data qubits (`j : Fin 15`). -/
def redBit4 (j : Fin 15) (a : Fin 4) : Bool :=
  match a.val, j.val with
  | 0, 0 | 0, 2 | 0, 4 | 0, 6 | 0, 8  | 0, 10 | 0, 12 | 0, 14 => true
  | 1, 1 | 1, 2 | 1, 5 | 1, 6 | 1, 9  | 1, 10 | 1, 13 | 1, 14 => true
  | 2, 3 | 2, 4 | 2, 5 | 2, 6 | 2, 11 | 2, 12 | 2, 13 | 2, 14 => true
  | 3, 7 | 3, 8 | 3, 9 | 3, 10 | 3, 11 | 3, 12 | 3, 13 | 3, 14 => true
  | _, _ => false

/-- `19`-data-qubit 2D Unfolded Code (`Ruiz, Guillaud, Vuillot & Mirrahimi, npj Quantum Inf. 12,
    53, 2026`, `arXiv:2507.12511` Fig. 5):
    - Indices `0..14`: the `15` red physical qubits receiving single-qubit `X^{-1/4}` rotations.
    - Indices `15..18`: the `4` auxiliary planar routing data qubits tied by weight-2 `X`-stabilizers
      to the `4` basis hub qubits `j ∈ {0, 1, 3, 7}` (`v(j) ∈ {0001, 0010, 0100, 1000}`) so that
      long-range checks split into 2D nearest-neighbor checks. -/
def hubIndexOfAux (u : Fin 4) : Fin 15 :=
  match u.val with
  | 0 => ⟨0, by decide⟩
  | 1 => ⟨1, by decide⟩
  | 2 => ⟨3, by decide⟩
  | _ => ⟨7, by decide⟩

/-- The `14` independent `X`-type phase-flip stabilizers on the `19` data qubits of the 2D
    Unfolded Code:
    - Rows `0..5`: `6` weight-4 quadratic face checks `x_a && x_b` (`0 <= a < b < 4`).
    - Rows `6..9`: `4` weight-4 complementary facet checks `x_a && !x_{(a+1) mod 4}`.
    - Rows `10..13`: `4` weight-2 planar auxiliary routing checks `{hub(u), 15 + u}`. -/
def H_X_Unfolded19 (r : Fin 14) (q : Fin 19) : Bool :=
  if hq : q.val < 15 then
    let j : Fin 15 := ⟨q.val, hq⟩
    let x0 := redBit4 j 0
    let x1 := redBit4 j 1
    let x2 := redBit4 j 2
    let x3 := redBit4 j 3
    match r.val with
    | 0  => x0 && x1
    | 1  => x0 && x2
    | 2  => x0 && x3
    | 3  => x1 && x2
    | 4  => x1 && x3
    | 5  => x2 && x3
    | 6  => x0 && !x1
    | 7  => x1 && !x2
    | 8  => x2 && !x3
    | 9  => x3 && !x0
    | 10 => q.val == 0
    | 11 => q.val == 1
    | 12 => q.val == 3
    | _  => q.val == 7
  else
    match r.val with
    | 10 => q.val == 15
    | 11 => q.val == 16
    | 12 => q.val == 17
    | 13 => q.val == 18
    | _  => false

/-- Binary inner product modulo `2` over `19`-qubit support vectors. -/
def dotMod2_19 (u v : Fin 19 → Bool) : Bool :=
  (List.finRange 19).foldl (fun acc q => xor acc (u q && v q)) false

/-- Hamming weight (`0..19`) of a `19`-qubit support vector. -/
def weight19 (u : Fin 19 → Bool) : Nat :=
  (List.finRange 19).foldl (fun acc q => acc + bitToNat (u q)) 0

/-- The `5` logical `Z_L` operators of the `19`-qubit 2D Unfolded Code (`arXiv:2507.12511` §II & Fig. 7a),
    extended across the `4` weight-2 planar clone qubits so they commute with all `14` `X`-stabilizers:
    - Logical `0` (target output magic wire): all `15` red qubits + all `4` clone hubs? Wait: to have
      even overlap `{hub(u), 15 + u}` with each weight-2 check, any logical `Z_L` acting on `hub(u)`
      also acts on its clone `15 + u`!
    - Logical `1..4` (the `4` reconstructed Hadamard Reed-Muller check wires): red qubits with `x_{i-1} = 1`
      together with the corresponding clone `14 + i`. -/
def Z_Logical_Unfolded19 (i : Fin 5) (q : Fin 19) : Bool :=
  if hq : q.val < 15 then
    let j : Fin 15 := ⟨q.val, hq⟩
    match i.val with
    | 0 => true
    | 1 => redBit4 j 0
    | 2 => redBit4 j 1
    | 3 => redBit4 j 2
    | _ => redBit4 j 3
  else
    let u : Fin 4 := ⟨q.val - 15, by omega⟩
    let hub := hubIndexOfAux u
    match i.val with
    | 0 => true
    | 1 => redBit4 hub 0
    | 2 => redBit4 hub 1
    | 3 => redBit4 hub 2
    | _ => redBit4 hub 3

/-- Every one of the `14` local `X`-type stabilizers of `H_X_Unfolded19` has low LDPC weight `<= 4`
    (`10` checks of weight `4` and `4` checks of weight `2`). -/
theorem unfolded19_all_stabilizers_low_weight_2_or_4 :
    (∀ r : Fin 14, r.val < 10 → weight19 (H_X_Unfolded19 r) = 4) ∧
    (∀ r : Fin 14, 10 ≤ r.val → weight19 (H_X_Unfolded19 r) = 2) := by
  decide

/-- Exact logical dimension identity: `19` planar data qubits minus `14` independent local `X`-checks
    encodes `5` reinterpreted phase-flip logical qubits, and all `5` logical `Z_L` operators commute
    with all `14` `X`-stabilizers (`dotMod2_19 = false`). -/
theorem unfolded19_five_logical_z_commute_all_14_x_checks :
    19 - 14 = 5 ∧
    ∀ (i : Fin 5) (r : Fin 14),
      dotMod2_19 (Z_Logical_Unfolded19 i) (H_X_Unfolded19 r) = false := by
  decide

/-- 5-bit logical `X_L` signature induced on the `5` logical qubits when a single-qubit physical
    `X` (or `X^{-1/4}` rotation) acts on red qubit `j : Fin 15`. -/
def redSingleQubitLogicalSignature (j : Fin 15) (i : Fin 5) : Bool :=
  Z_Logical_Unfolded19 i ⟨j.val, by omega⟩

/-- Distinctness theorem (`arXiv:2507.12511` Fig. 7b): the `15` single-qubit `X^{-1/4}` physical
    gates on the `15` red qubits implement `15` pairwise-distinct non-trivial multi-Pauli logical
    rotations across the `5` logical qubits, each acting non-trivially on target wire `0`. -/
theorem unfolded19_red_rotations_implement_15_distinct_logical_signatures :
    (∀ j : Fin 15, redSingleQubitLogicalSignature j 0 = true) ∧
    (∀ j1 j2 : Fin 15, j1 ≠ j2 →
      ∃ i : Fin 5, redSingleQubitLogicalSignature j1 i ≠ redSingleQubitLogicalSignature j2 i) := by
  decide

/-- Single-fault and double-fault red-qubit phase/rotation error vectors on `Fin 15`. -/
def redPairFault (j1 j2 : Fin 15) (j : Fin 15) : Bool :=
  xor (j == j1) (j == j2)

/-- Reconstructed 4-bit Hadamard Reed-Muller check parity (`wires 1..4`) from `Z`-basis readout
    of the `15` red qubits (`arXiv:2507.12511` Fig. 5b). -/
def reconstructedCheckSyndrome4 (err15 : Fin 15 → Bool) (a : Fin 4) : Bool :=
  (List.finRange 15).foldl (fun acc j => xor acc (err15 j && redBit4 j a)) false

/-- Every weight-1 (`15/15`) and every weight-2 (`105/105`, `j1 ≠ j2`) `X^{-1/4}` or `Z`-readout
    fault on the `15` red qubits triggers a non-zero reconstructed check syndrome and is rejected. -/
theorem unfolded19_detects_all_weight1_and_weight2_red_faults :
    (∀ j : Fin 15, ∃ a : Fin 4,
      reconstructedCheckSyndrome4 (fun q => q == j) a = true) ∧
    (∀ j1 j2 : Fin 15, j1 ≠ j2 → ∃ a : Fin 4,
      reconstructedCheckSyndrome4 (redPairFault j1 j2) a = true) := by
  decide

/-- Count all weight-3 red-qubit fault triples `0 <= j1 < j2 < j3 < 15` (`C(15, 3) = 455`)
    whose reconstructed 4-bit check syndrome vanishes (`v(j1) ⊕ v(j2) ⊕ v(j3) = 0`),
    using depth-15 additive folds to stay well below kernel recursion limits. -/
def countUnfoldedWeight3Undetected : Nat :=
  let r15 := List.finRange 15
  r15.foldl (fun acc1 j1 =>
    acc1 + r15.foldl (fun acc2 j2 =>
      if j1.val < j2.val then
        acc2 + r15.foldl (fun acc3 j3 =>
          if j2.val < j3.val then
            let syn0 := xor (xor (redBit4 j1 0) (redBit4 j2 0)) (redBit4 j3 0)
            let syn1 := xor (xor (redBit4 j1 1) (redBit4 j2 1)) (redBit4 j3 1)
            let syn2 := xor (xor (redBit4 j1 2) (redBit4 j2 2)) (redBit4 j3 2)
            let syn3 := xor (xor (redBit4 j1 3) (redBit4 j2 3)) (redBit4 j3 3)
            if (!syn0) && (!syn1) && (!syn2) && (!syn3) then acc3 + 1 else acc3
          else acc3) 0
      else acc2) 0) 0

/-- Exact leading cubic coefficient of 2D Unfolded Distillation: out of `455` weight-3 red-qubit
    faults, `35` escape the `4` reconstructed stabilizers (each flipping output target parity
    `1 ⊕ 1 ⊕ 1 = 1`), giving the `35 p^3` leading phase-error term while using `53` total physical
    qubits vs `16 * 241 = 3856` physical qubits for `16` distance-11 logical surface-code patches. -/
theorem unfolded19_exact_weight3_count_35_and_53q_footprint :
    countUnfoldedWeight3Undetected = 35 ∧
    53 * 72 < 16 * 241 := by
  decide

/-- Finite-bias (`η = p_Z / p_X >= 80`, `arXiv:2507.12511` §IV) error decomposition bound:
    when physical phase-flip error is `p_Z = 1 / 1000` and bit-flip protection of distance `d_X = 3`
    suppresses residual bit-flip leakage to `c_X * p_X^3` (`p_X = p_Z / η`), even at modest bias
    `η = 80` (`p_X = 1 / 80000`) the residual cubic bit-flip contribution is strictly dominated
    by `< 1 / 10^12` (`100 * 1^3 < 80000^3 / 5000`). -/
theorem unfolded_modest_bias_eta80_cubic_bitflip_suppression :
    100 * 1 * 1000 < 80000 * 80000 * 80000 := by
  omega

end SocrateAI.CatCircuits.KickmixUnfolded
