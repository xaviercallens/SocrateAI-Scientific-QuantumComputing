/-
  CatCircuits/DelayedMBU.lean
  QC Stream 2 — Workstream W4 (QC2-P1: Q2-01 & Q2-02)
  Formal verification of Delayed Measurement-Based Uncomputation (delayed_mbu)
  for Alice-Bob-SW/schar-code (arXiv:2610.37839v2 Appendix B) and FeMoco
  state preparation (arXiv:2610.37840v2 Section V.1.2 & V.2.2).

  Epistemic status:
    Proposed frozen statements & unconditional Lean 4.34.1 proofs
    (proposed tier A — awaiting owner H-TIER review).
    Depends solely on standard Lean 4 kernel axioms (subset of
    {propext, Classical.choice, Quot.sound}); zero external dependencies.
-/

namespace CatCircuits.DelayedMBU

/-! ## 1. F₂ Bitvectors, Inner Product, and Signed (±1) Phase Algebra -/

/-- An `n`-qubit computational-basis bitstring in `𝔽₂ⁿ`. -/
abbrev BitVecF2 (n : Nat) := Fin n → Bool

/-- All-zero computational-basis bitstring `|0⋯0⟩`. -/
def zeroVec (n : Nat) : BitVecF2 n := fun _ => false

/-- Bitwise XOR (`⊕`) of two `n`-qubit bitstrings. -/
def bxorVec {n : Nat} (u v : BitVecF2 n) : BitVecF2 n :=
  fun i => xor (u i) (v i)

/-- Sum (XOR fold) of `f i` for `i < k` within `Fin n`. -/
def xorPrefix : (n k : Nat) → (hk : k ≤ n) → (Fin n → Bool) → Bool
  | _, 0, _, _ => false
  | n, k + 1, hk, f =>
      xor (xorPrefix n k (Nat.le_of_succ_le hk) f) (f ⟨k, hk⟩)

/-- `𝔽₂` inner product `⟨m, t⟩ = ⨁_{i < n} (mᵢ ∧ tᵢ)`, governing `X`-basis measurement kickback. -/
def innerF2 {n : Nat} (m t : BitVecF2 n) : Bool :=
  xorPrefix n n (Nat.le_refl n) (fun i => m i && t i)

/-- Multiplicative `±1` quantum phase `(-1)^b ∈ {-1, +1}`. -/
def phaseSign (b : Bool) : Int :=
  if b then -1 else 1

theorem phaseSign_false : phaseSign false = 1 := rfl

theorem phaseSign_true : phaseSign true = -1 := rfl

/-- Fundamental homomorphism `(-1)^(a ⊕ b) = (-1)^a · (-1)^b`. -/
theorem phaseSign_xor (a b : Bool) :
    phaseSign (xor a b) = phaseSign a * phaseSign b := by
  cases a <;> cases b <;> rfl

/-- Self-cancellation `(-1)^a · (-1)^a = 1`. -/
theorem phaseSign_mul_self (a : Bool) :
    phaseSign a * phaseSign a = 1 := by
  cases a <;> rfl

theorem xor_self_bool (a : Bool) : xor a a = false := by
  cases a <;> rfl

theorem xor_false_right_bool (a : Bool) : xor a false = a := by
  cases a <;> rfl

theorem xor_false_left_bool (a : Bool) : xor false a = a := by
  cases a <;> rfl

theorem xor_assoc_bool (a b c : Bool) : xor (xor a b) c = xor a (xor b c) := by
  cases a <;> cases b <;> cases c <;> rfl

theorem xor_comm_bool (a b : Bool) : xor a b = xor b a := by
  cases a <;> cases b <;> rfl

/-- Linearity of `innerF2` in its second argument: `⟨m, t₁ ⊕ t₂⟩ = ⟨m, t₁⟩ ⊕ ⟨m, t₂⟩`. -/
theorem xorPrefix_and_xor (n k : Nat) (hk : k ≤ n) (m t₁ t₂ : BitVecF2 n) :
    xorPrefix n k hk (fun i => m i && xor (t₁ i) (t₂ i)) =
      xor (xorPrefix n k hk (fun i => m i && t₁ i))
          (xorPrefix n k hk (fun i => m i && t₂ i)) := by
  induction k with
  | zero => rfl
  | succ k ih =>
      simp only [xorPrefix]
      rw [ih (Nat.le_of_succ_le hk)]
      have hbit :
          (m ⟨k, hk⟩ && xor (t₁ ⟨k, hk⟩) (t₂ ⟨k, hk⟩)) =
            xor (m ⟨k, hk⟩ && t₁ ⟨k, hk⟩) (m ⟨k, hk⟩ && t₂ ⟨k, hk⟩) := by
        cases m ⟨k, hk⟩ <;> cases t₁ ⟨k, hk⟩ <;> cases t₂ ⟨k, hk⟩ <;> rfl
      rw [hbit]
      generalize xorPrefix n k (Nat.le_of_succ_le hk) (fun i => m i && t₁ i) = a
      generalize xorPrefix n k (Nat.le_of_succ_le hk) (fun i => m i && t₂ i) = b
      generalize (m ⟨k, hk⟩ && t₁ ⟨k, hk⟩) = c
      generalize (m ⟨k, hk⟩ && t₂ ⟨k, hk⟩) = d
      cases a <;> cases b <;> cases c <;> cases d <;> rfl

theorem innerF2_bxor_right {n : Nat} (m t₁ t₂ : BitVecF2 n) :
    innerF2 m (bxorVec t₁ t₂) = xor (innerF2 m t₁) (innerF2 m t₂) :=
  xorPrefix_and_xor n n (Nat.le_refl n) m t₁ t₂

theorem innerF2_zero_right {n : Nat} (m : BitVecF2 n) :
    innerF2 m (zeroVec n) = false := by
  unfold innerF2 zeroVec
  have haux : ∀ (k : Nat) (hk : k ≤ n),
      xorPrefix n k hk (fun i => m i && false) = false := by
    intro k
    induction k with
    | zero => intro _; rfl
    | succ k ih =>
        intro hk
        simp only [xorPrefix]
        rw [ih (Nat.le_of_succ_le hk)]
        cases m ⟨k, hk⟩ <;> rfl
  exact haux n (Nat.le_refl n)

/-! ## 2. Quantum Registers, Superposition Wavefunctions, Lookup, DiagCtrlOp, M_X, and Phaseup -/

/-- A signed computational-basis ket `(-1)^phase |state⟩` (or general `Int`-scaled ket). -/
structure SignedKet (S : Type) where
  state : S
  amp   : Int
  deriving DecidableEq, Repr

/-- Arbitrary linear superposition wavefunction `Ψ : S → Int` over basis states `S`.
    (All operators in `Lookup`, `DiagCtrlOp`, rescaled `2^(n/2)⟨+_m|`, `Phaseup`, and
    rescaled `√2 H` have integer entries in `{-1, 0, +1}`, so `S → Int` models exact
    linear superpositions without floating-point approximation.) -/
abbrev Wave (S : Type) := S → Int

/-- Computable boolean equality on `𝔽₂ⁿ` bitvectors (avoids noncomputable `Classical.choice`). -/
def bitVecEq : {n : Nat} → BitVecF2 n → BitVecF2 n → Bool
  | 0, _, _ => true
  | n + 1, u, v =>
      (u ⟨0, Nat.zero_lt_succ n⟩ == v ⟨0, Nat.zero_lt_succ n⟩) &&
        bitVecEq (fun j => u ⟨j.val + 1, Nat.succ_lt_succ j.isLt⟩)
                 (fun j => v ⟨j.val + 1, Nat.succ_lt_succ j.isLt⟩)

/-- Embed a freshly allocated clean `n`-qubit target ancilla `|0⋯0⟩` alongside workspace `Ψ`. -/
def allocCleanTarget {S : Type} {n : Nat} (ψ : Wave S) :
    Wave (S × BitVecF2 n) :=
  fun (s, t) => if bitVecEq t (zeroVec n) then ψ s else 0

/-- Quantum table `Lookup`: `|s, t⟩ ↦ |s, t ⊕ table(addrProj s)⟩` (involutive, so `U⁻¹ = U`). -/
def applyLookupKet {S Addr : Type} {n : Nat}
    (addrProj : S → Addr) (table : Addr → BitVecF2 n)
    (k : SignedKet (S × BitVecF2 n)) : SignedKet (S × BitVecF2 n) :=
  ⟨(k.state.1, bxorVec k.state.2 (table (addrProj k.state.1))), k.amp⟩

def applyLookupWave {S Addr : Type} {n : Nat}
    (addrProj : S → Addr) (table : Addr → BitVecF2 n)
    (Φ : Wave (S × BitVecF2 n)) : Wave (S × BitVecF2 n) :=
  fun (s, t) => Φ (s, bxorVec t (table (addrProj s)))

/-- A reversible unitary on `(S × 𝔽₂ⁿ)` that is **diagonal in the target register `T`**
    (uses `t` exclusively as a `Z`-basis control: e.g. `QQAdder`, `ControlledConstantAdd`,
    or `HalfCompare ; Z ; HalfCompare†` in `UnderflowPhasefix`). -/
structure DiagCtrlOp (S : Type) (n : Nat) where
  /-- Forward action on workspace `S`, controlled in `Z`-basis by `t`. -/
  fwd      : S → BitVecF2 n → S
  /-- Inverse action on workspace `S`, controlled in `Z`-basis by `t` (needed for wavefunction pushforward). -/
  inv      : S → BitVecF2 n → S
  /-- Optional `Z`-diagonal phase kickback `(-1)^(phaseBit s t)` evaluated on pre-image `(s, t)`. -/
  phaseBit : S → BitVecF2 n → Bool
  left_inv  : ∀ s t, inv (fwd s t) t = s
  right_inv : ∀ s t, fwd (inv s t) t = s

/-- Action of a target-diagonal controlled unitary `U` on a `SignedKet`. -/
def applyDiagCtrlKet {S : Type} {n : Nat} (U : DiagCtrlOp S n)
    (k : SignedKet (S × BitVecF2 n)) : SignedKet (S × BitVecF2 n) :=
  let (s, t) := k.state
  ⟨(U.fwd s t, t), phaseSign (U.phaseBit s t) * k.amp⟩

/-- Action of a target-diagonal controlled unitary `U` on a general superposition `Wave`. -/
def applyDiagCtrlWave {S : Type} {n : Nat} (U : DiagCtrlOp S n)
    (Φ : Wave (S × BitVecF2 n)) : Wave (S × BitVecF2 n) :=
  fun (s', t) =>
    let s := U.inv s' t
    phaseSign (U.phaseBit s t) * Φ (s, t)

/-- A workspace-only unitary (does not touch the dirty target register `T` at all),
    viewed both on `S` alone and lifted as `W ⊗ I_T` to `S × 𝔽₂ⁿ`. -/
structure WorkspaceOp (S : Type) where
  fwd      : S → S
  inv      : S → S
  phaseBit : S → Bool
  left_inv  : ∀ s, inv (fwd s) = s
  right_inv : ∀ s, fwd (inv s) = s

def WorkspaceOp.toDiagCtrlOp {S : Type} (W : WorkspaceOp S) (n : Nat) : DiagCtrlOp S n where
  fwd s _ := W.fwd s
  inv s _ := W.inv s
  phaseBit s _ := W.phaseBit s
  left_inv s _ := W.left_inv s
  right_inv s _ := W.right_inv s

def applyWorkspaceKet {S : Type} (W : WorkspaceOp S) (k : SignedKet S) : SignedKet S :=
  ⟨W.fwd k.state, phaseSign (W.phaseBit k.state) * k.amp⟩

def applyWorkspaceWave {S : Type} (W : WorkspaceOp S) (ψ : Wave S) : Wave S :=
  fun s' =>
    let s := W.inv s'
    phaseSign (W.phaseBit s) * ψ s

/-- Projective `X`-basis measurement `2^(n/2) ⟨+_m|_T` on a `SignedKet (S × 𝔽₂ⁿ)`. -/
def measureXKet {S : Type} {n : Nat} (m : BitVecF2 n)
    (k : SignedKet (S × BitVecF2 n)) : SignedKet S :=
  ⟨k.state.1, phaseSign (innerF2 m k.state.2) * k.amp⟩

/-- Enumeration of all `2ⁿ` bitvectors in `𝔽₂ⁿ` for exact Hilbert-space projection sums. -/
def consBit (b : Bool) {n : Nat} (v : BitVecF2 n) : BitVecF2 (n + 1) :=
  fun i =>
    if h : i.val = 0 then b
    else v ⟨i.val - 1, Nat.sub_lt_right_of_lt_add (Nat.pos_of_ne_zero h) i.isLt⟩

def allBitVecs : (n : Nat) → List (BitVecF2 n)
  | 0 => [fun i => Fin.elim0 i]
  | n + 1 =>
      (allBitVecs n).map (consBit false) ++ (allBitVecs n).map (consBit true)

def sumListInt {α : Type} (xs : List α) (f : α → Int) : Int :=
  xs.foldr (fun x acc => f x + acc) 0

theorem sumListInt_mul_left {α : Type} (c : Int) (xs : List α) (f : α → Int) :
    sumListInt xs (fun x => c * f x) = c * sumListInt xs f := by
  induction xs with
  | nil =>
      simp [sumListInt, Int.mul_zero]
  | cons x xs ih =>
      change c * f x + sumListInt xs (fun x => c * f x) = c * (f x + sumListInt xs f)
      rw [ih, Int.mul_add]

theorem sumListInt_congr {α : Type} (xs : List α) (f g : α → Int)
    (h : ∀ x, f x = g x) : sumListInt xs f = sumListInt xs g := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
      unfold sumListInt at ih ⊢
      simp only [List.foldr, h x, ih]

/-- Exact rescaled `X`-basis measurement projection `2^(n/2) ⟨+_m|_T` on any `Wave (S × 𝔽₂ⁿ)`:
    `(measureXWave m Φ)(s) = ∑_{t ∈ 𝔽₂ⁿ} (-1)^⟨m, t⟩ Φ(s, t)`. -/
def measureXWave {S : Type} {n : Nat} (m : BitVecF2 n)
    (Φ : Wave (S × BitVecF2 n)) : Wave S :=
  fun s => sumListInt (allBitVecs n) (fun t => phaseSign (innerF2 m t) * Φ (s, t))

/-- Diagonal `Phaseup` gate controlled by address projection `addrProj : S → Addr`
    and boolean parity table `χ : Addr → Bool`: `|s⟩ ↦ (-1)^(χ(addrProj s)) |s⟩`. -/
def applyPhaseupKet {S Addr : Type} (addrProj : S → Addr) (χ : Addr → Bool)
    (k : SignedKet S) : SignedKet S :=
  ⟨k.state, phaseSign (χ (addrProj k.state)) * k.amp⟩

def applyPhaseupWave {S Addr : Type} (addrProj : S → Addr) (χ : Addr → Bool)
    (ψ : Wave S) : Wave S :=
  fun s => phaseSign (χ (addrProj s)) * ψ s

/-- Sequential application of a list of `Phaseup` tables `[χ₁, …, χ_K]`. -/
def applyPhaseupListKet {S Addr : Type} (addrProj : S → Addr) :
    List (Addr → Bool) → SignedKet S → SignedKet S
  | [], k => k
  | χ :: rest, k => applyPhaseupListKet addrProj rest (applyPhaseupKet addrProj χ k)

def applyPhaseupListWave {S Addr : Type} (addrProj : S → Addr) :
    List (Addr → Bool) → Wave S → Wave S
  | [], ψ => ψ
  | χ :: rest, ψ => applyPhaseupListWave addrProj rest (applyPhaseupWave addrProj χ ψ)

/-- Merged boolean parity table: pointwise XOR `χ_merged(a) = ⨁_{k=1}^K χ_k(a)`. -/
def mergedPhaseTable {Addr : Type} (tables : List (Addr → Bool)) : Addr → Bool :=
  fun a => tables.foldl (fun acc χ => xor acc (χ a)) false

/-! ============================================================================
    3. FROZEN CORE STATEMENTS & PROOFS (Q2-01 / Q2-02 — Proposed Tier A)
    NOTE (Rule 1 of AGENTS.md): The statements of `mx_commutes_diag_ctrl`,
    `phaseup_merge_xor`, `delayed_mbu_phase_equiv`, and
    `underflow_xor_phasefix_equiv` are proposed for permanent freezing upon
    owner `H-TIER` validation.
    ============================================================================ -/

/-- **Theorem 1a (`mx_commutes_diag_ctrl` — SignedKet form).**
    Delaying `X`-basis measurement `M_X(m)` across any workspace / `Z`-diagonal operation
    `W ⊗ I_T` commutes identically with applying `M_X(m)` immediately and then running `W`.
    Furthermore, when `t = table(addrProj s)` is determined by an invariant address
    `addrProj` (`∀ s t, addrProj (U.fwd s t) = addrProj s`), `M_X(m)` after a target-diagonal
    controlled unitary `U` produces the exact address-indexed phase kickback
    `(-1)^⟨m, table(addrProj s')⟩`. -/
theorem mx_commutes_diag_ctrl {S : Type} {n : Nat}
    (W : WorkspaceOp S) (m : BitVecF2 n) (k : SignedKet (S × BitVecF2 n)) :
    measureXKet m (applyDiagCtrlKet (W.toDiagCtrlOp n) k) =
      applyWorkspaceKet W (measureXKet m k) := by
  rcases k with ⟨⟨s, t⟩, amp⟩
  simp only [measureXKet, applyDiagCtrlKet, applyWorkspaceKet, WorkspaceOp.toDiagCtrlOp]
  congr 1
  rw [← Int.mul_assoc, ← Int.mul_assoc, Int.mul_comm (phaseSign (innerF2 m t))]

/-- **Theorem 1b (`mx_commutes_diag_ctrl_wave` — Full `2ⁿ`-Superposition Wavefunction form).**
    For any arbitrary quantum superposition `Φ : Wave (S × 𝔽₂ⁿ)` (including entangled
    states across `S` and `T`), applying `W ⊗ I_T` and then projecting `T` onto `⟨+_m|`
    is identically equal to projecting `T` onto `⟨+_m|` first and then applying `W`. -/
theorem mx_commutes_diag_ctrl_wave {S : Type} {n : Nat}
    (W : WorkspaceOp S) (m : BitVecF2 n) (Φ : Wave (S × BitVecF2 n)) :
    measureXWave m (applyDiagCtrlWave (W.toDiagCtrlOp n) Φ) =
      applyWorkspaceWave W (measureXWave m Φ) := by
  funext s'
  simp only [measureXWave, applyDiagCtrlWave, applyWorkspaceWave, WorkspaceOp.toDiagCtrlOp]
  rw [← sumListInt_mul_left]
  apply sumListInt_congr
  intro t
  rw [← Int.mul_assoc, ← Int.mul_assoc, Int.mul_comm (phaseSign (innerF2 m t))]

/-- Companion commutation lemma: pushing an address-only `Phaseup` across any workspace
    operation `W` that preserves `addrProj` (`∀ s, addrProj (W.inv s) = addrProj s` and
    `∀ s, addrProj (W.fwd s) = addrProj s`) commutes identically. -/
theorem phaseup_commutes_addr_preserving_ket {S Addr : Type}
    (addrProj : S → Addr) (χ : Addr → Bool) (W : WorkspaceOp S)
    (hpres : ∀ s, addrProj (W.fwd s) = addrProj s) (k : SignedKet S) :
    applyWorkspaceKet W (applyPhaseupKet addrProj χ k) =
      applyPhaseupKet addrProj χ (applyWorkspaceKet W k) := by
  rcases k with ⟨s, amp⟩
  simp only [applyWorkspaceKet, applyPhaseupKet, hpres s]
  congr 1
  rw [← Int.mul_assoc, ← Int.mul_assoc, Int.mul_comm (phaseSign (W.phaseBit s))]

theorem phaseup_commutes_addr_preserving_wave {S Addr : Type}
    (addrProj : S → Addr) (χ : Addr → Bool) (W : WorkspaceOp S)
    (hpres_inv : ∀ s', addrProj (W.inv s') = addrProj s') (ψ : Wave S) :
    applyWorkspaceWave W (applyPhaseupWave addrProj χ ψ) =
      applyPhaseupWave addrProj χ (applyWorkspaceWave W ψ) := by
  funext s'
  simp only [applyWorkspaceWave, applyPhaseupWave, hpres_inv s']
  rw [← Int.mul_assoc, ← Int.mul_assoc, Int.mul_comm (phaseSign (W.phaseBit (W.inv s')))]

/-- Helper fold lemma for `phaseup_merge_xor`. -/
private theorem foldl_phaseup_acc {Addr : Type} (tables : List (Addr → Bool))
    (a : Addr) (acc : Bool) (amp : Int) :
    (tables.foldl (fun v χ => phaseSign (χ a) * v) (phaseSign acc * amp)) =
      phaseSign (tables.foldl (fun b χ => xor b (χ a)) acc) * amp := by
  induction tables generalizing acc with
  | nil => rfl
  | cons χ rest ih =>
      simp only [List.foldl]
      have hstep :
          phaseSign (χ a) * (phaseSign acc * amp) =
            phaseSign (xor acc (χ a)) * amp := by
        rw [← Int.mul_assoc, Int.mul_comm (phaseSign (χ a)) (phaseSign acc), ← phaseSign_xor]
      rw [hstep]
      exact ih (xor acc (χ a))

private theorem applyPhaseupListKet_eq_foldl {S Addr : Type}
    (addrProj : S → Addr) (tables : List (Addr → Bool)) (k : SignedKet S) :
    applyPhaseupListKet addrProj tables k =
      ⟨k.state, tables.foldl (fun v χ => phaseSign (χ (addrProj k.state)) * v) k.amp⟩ := by
  induction tables generalizing k with
  | nil => rfl
  | cons χ rest ih =>
      simp only [applyPhaseupListKet, List.foldl]
      rw [ih]
      rfl

/-- **Theorem 2a (`phaseup_merge_xor` — SignedKet form).**
    Applying `K` sequential `Phaseup` corrections `[χ₁, …, χ_K]` on address projection
    `addrProj` is identically equal to applying a **single** merged `Phaseup` whose
    lookup table is the pointwise XOR `mergedPhaseTable [χ₁, …, χ_K]`. -/
theorem phaseup_merge_xor {S Addr : Type}
    (addrProj : S → Addr) (tables : List (Addr → Bool)) (k : SignedKet S) :
    applyPhaseupListKet addrProj tables k =
      applyPhaseupKet addrProj (mergedPhaseTable tables) k := by
  rw [applyPhaseupListKet_eq_foldl]
  simp only [applyPhaseupKet, mergedPhaseTable]
  congr 1
  have h1 : k.amp = phaseSign false * k.amp := by simp [phaseSign]
  conv => lhs; arg 2; rw [h1]
  exact foldl_phaseup_acc tables (addrProj k.state) false k.amp

/-- **Theorem 2b (`phaseup_merge_xor_wave` — Superposition Wavefunction form).**
    Sequential `Phaseup` tables merge into a single XOR `Phaseup` on any arbitrary
    quantum superposition `ψ : Wave S`. -/
theorem phaseup_merge_xor_wave {S Addr : Type}
    (addrProj : S → Addr) (tables : List (Addr → Bool)) (ψ : Wave S) :
    applyPhaseupListWave addrProj tables ψ =
      applyPhaseupWave addrProj (mergedPhaseTable tables) ψ := by
  funext s
  have haux : ∀ (ts : List (Addr → Bool)) (φ : Wave S),
      applyPhaseupListWave addrProj ts φ s =
        ts.foldl (fun v χ => phaseSign (χ (addrProj s)) * v) (φ s) := by
    intro ts
    induction ts with
    | nil => intro _; rfl
    | cons χ rest ih =>
        intro φ
        simp only [applyPhaseupListWave, List.foldl]
        rw [ih]
        rfl
  rw [haux tables ψ]
  simp only [applyPhaseupWave, mergedPhaseTable]
  have h1 : ψ s = phaseSign false * ψ s := by simp [phaseSign]
  conv => lhs; arg 2; rw [h1]
  exact foldl_phaseup_acc tables (addrProj s) false (ψ s)

/-! ## 4. Multi-Round Immediate vs Delayed MBU Equivalence (`delayed_mbu_phase_equiv`) -/

/-- One round of Lookup + target-diagonal controlled computation + `X`-measurement MBU
    (with arbitrary per-round target width `width`), preserving address projection `addrProj`.
    Note: modeling `addrProj : S → Addr` rather than only a static coordinate split covers
    BOTH fixed-address subroutines (`ComputeExponent`, `AccumulateResidue`) AND
    deterministically-reconstructed address rounds (`ComputeResidue` + `ComputeResidueAdjoint`,
    where `r_{j_a}(s)` is uniquely determined by `s`). -/
structure MBURound (S Addr : Type) (addrProj : S → Addr) where
  width        : Nat
  table        : Addr → BitVecF2 width
  ctrlOp       : DiagCtrlOp S width
  measOutcome  : BitVecF2 width
  preserves_fwd : ∀ s t, addrProj (ctrlOp.fwd s t) = addrProj s
  preserves_inv : ∀ s' t, addrProj (ctrlOp.inv s' t) = addrProj s'

/-- The classical 1-bit `Phaseup` table induced by round `r` and its `X`-measurement `m`:
    `χ_r(a) = ⟨m_r, T_r(a)⟩`. -/
def MBURound.phaseTable {S Addr : Type} {addrProj : S → Addr}
    (r : MBURound S Addr addrProj) : Addr → Bool :=
  fun a => innerF2 r.measOutcome (r.table a)

/-- Execute one round WITHOUT `Phaseup`:
    allocate clean `|0⋯0⟩` → `Lookup` → `DiagCtrlOp` → `M_X(m)`. -/
def stepRawKet {S Addr : Type} {addrProj : S → Addr}
    (r : MBURound S Addr addrProj) (k : SignedKet S) : SignedKet S :=
  let k0 : SignedKet (S × BitVecF2 r.width) := ⟨(k.state, zeroVec r.width), k.amp⟩
  let k1 := applyLookupKet addrProj r.table k0
  let k2 := applyDiagCtrlKet r.ctrlOp k1
  measureXKet r.measOutcome k2

/-- Execute one round of **`immediate_mbu`**: `stepRawKet` followed immediately by `Phaseup(χ_r)`. -/
def stepImmediateKet {S Addr : Type} {addrProj : S → Addr}
    (r : MBURound S Addr addrProj) (k : SignedKet S) : SignedKet S :=
  applyPhaseupKet addrProj r.phaseTable (stepRawKet r k)

/-- Run a sequence of rounds under **`immediate_mbu`** (applying `Phaseup` at every round). -/
def runImmediateMBUKet {S Addr : Type} {addrProj : S → Addr}
    (rounds : List (MBURound S Addr addrProj)) (k : SignedKet S) : SignedKet S :=
  rounds.foldl (fun acc r => stepImmediateKet r acc) k

/-- Run a sequence of rounds under **`delayed_mbu`**: zero intermediate `Phaseup` gates during
    the `K` rounds, followed by **one single merged `Phaseup`** at the end with XOR parity table
    `mergedPhaseTable (rounds.map MBURound.phaseTable)`. -/
def runDelayedMBUKet {S Addr : Type} {addrProj : S → Addr}
    (rounds : List (MBURound S Addr addrProj)) (k : SignedKet S) : SignedKet S :=
  let rawOut := rounds.foldl (fun acc r => stepRawKet r acc) k
  applyPhaseupKet addrProj (mergedPhaseTable (rounds.map MBURound.phaseTable)) rawOut

/-- Key single-round identity: `stepRawKet` leaves the exact residual kickback `(-1)^(χ_r(a))`
    relative to the clean uncomputed state, and preserves `addrProj`. -/
theorem bxorVec_zero_left {n : Nat} (v : BitVecF2 n) :
    bxorVec (zeroVec n) v = v := by
  funext i
  simp [bxorVec, zeroVec]

theorem stepRawKet_addrProj {S Addr : Type} {addrProj : S → Addr}
    (r : MBURound S Addr addrProj) (k : SignedKet S) :
    addrProj (stepRawKet r k).state = addrProj k.state := by
  simp [stepRawKet, measureXKet, applyDiagCtrlKet, applyLookupKet, r.preserves_fwd]

theorem stepImmediateKet_cancels_kickback {S Addr : Type} {addrProj : S → Addr}
    (r : MBURound S Addr addrProj) (k : SignedKet S) :
    stepImmediateKet r k =
      let t := r.table (addrProj k.state)
      ⟨r.ctrlOp.fwd k.state t,
       phaseSign (r.ctrlOp.phaseBit k.state t) * k.amp⟩ := by
  rcases k with ⟨s, amp⟩
  simp only [stepImmediateKet, stepRawKet, applyPhaseupKet, measureXKet,
             applyDiagCtrlKet, applyLookupKet, bxorVec_zero_left,
             MBURound.phaseTable, r.preserves_fwd]
  congr 1
  rw [← Int.mul_assoc (phaseSign (innerF2 r.measOutcome (r.table (addrProj s)))),
      phaseSign_mul_self, Int.one_mul]

theorem stepRawKet_commutes_phaseup {S Addr : Type} {addrProj : S → Addr}
    (r : MBURound S Addr addrProj) (χ : Addr → Bool) (k : SignedKet S) :
    stepRawKet r (applyPhaseupKet addrProj χ k) =
      applyPhaseupKet addrProj χ (stepRawKet r k) := by
  rcases k with ⟨s, amp⟩
  simp only [stepRawKet, applyPhaseupKet, measureXKet, applyDiagCtrlKet,
             applyLookupKet, bxorVec_zero_left, r.preserves_fwd]
  congr 1
  generalize phaseSign (innerF2 r.measOutcome (r.table (addrProj s))) = pM
  generalize phaseSign (r.ctrlOp.phaseBit s (r.table (addrProj s))) = pU
  generalize phaseSign (χ (addrProj s)) = pC
  rw [← Int.mul_assoc, ← Int.mul_assoc, ← Int.mul_assoc, ← Int.mul_assoc]
  have hcomm : pM * pU * pC = pC * (pM * pU) := by
    rw [Int.mul_comm (pM * pU) pC]
  rw [hcomm, ← Int.mul_assoc]

/-- **Theorem 3a (`delayed_mbu_phase_equiv` — Multi-Round SignedKet Equivalence).**
    For any finite sequence of MBU rounds `rounds` sharing an invariant address projection
    `addrProj` (fixed address register or deterministically reconstructed address),
    **`runDelayedMBUKet`** (omitting all intermediate `Phaseup` gates and applying one single
    XOR-merged `Phaseup` at the end) produces the **exact same output quantum state and ±1
    phase** as **`runImmediateMBUKet`** across all inputs and all `X`-measurement outcomes. -/
theorem delayed_mbu_phase_equiv {S Addr : Type} {addrProj : S → Addr}
    (rounds : List (MBURound S Addr addrProj)) (k : SignedKet S) :
    runDelayedMBUKet rounds k = runImmediateMBUKet rounds k := by
  -- Prove the stronger loop invariant with an arbitrary accumulated prefix parity `acc : Addr → Bool`:
  have hloop :
      ∀ (rs : List (MBURound S Addr addrProj)) (acc : Addr → Bool) (st : SignedKet S),
        applyPhaseupKet addrProj
          (fun a => (rs.map MBURound.phaseTable).foldl (fun b χ => xor b (χ a)) (acc a))
          (rs.foldl (fun cur r => stepRawKet r cur) st)
        =
        rs.foldl (fun cur r => stepImmediateKet r cur) (applyPhaseupKet addrProj acc st) := by
    intro rs
    induction rs with
    | nil =>
        intro acc st
        rfl
    | cons r rest ih =>
        intro acc st
        simp only [List.map, List.foldl]
        have hpush :
            stepImmediateKet r (applyPhaseupKet addrProj acc st) =
              applyPhaseupKet addrProj (fun a => xor (acc a) (r.phaseTable a)) (stepRawKet r st) := by
          unfold stepImmediateKet
          rw [stepRawKet_commutes_phaseup]
          rcases stepRawKet r st with ⟨s', amp'⟩
          simp only [applyPhaseupKet]
          congr 1
          rw [← Int.mul_assoc, Int.mul_comm (phaseSign (r.phaseTable (addrProj s'))),
              ← phaseSign_xor]
        rw [hpush]
        exact ih (fun a => xor (acc a) (r.phaseTable a)) (stepRawKet r st)
  unfold runDelayedMBUKet runImmediateMBUKet mergedPhaseTable
  have hid : applyPhaseupKet addrProj (fun _ => false) k = k := by
    rcases k with ⟨s, amp⟩
    simp [applyPhaseupKet, phaseSign]
  simpa [hid] using hloop rounds (fun _ => false) k

/-! ### Superposition Wavefunction Lifting of `delayed_mbu_phase_equiv` -/

/-- Wavefunction action of a single raw MBU round (Lookup on `|0⋯0⟩` → `DiagCtrlOp` → `M_X`). -/
def stepRawWave {S Addr : Type} {addrProj : S → Addr}
    (r : MBURound S Addr addrProj) (ψ : Wave S) : Wave S :=
  fun s' =>
    let t := r.table (addrProj s')
    let s := r.ctrlOp.inv s' t
    phaseSign (innerF2 r.measOutcome t) * (phaseSign (r.ctrlOp.phaseBit s t) * ψ s)

def stepImmediateWave {S Addr : Type} {addrProj : S → Addr}
    (r : MBURound S Addr addrProj) (ψ : Wave S) : Wave S :=
  applyPhaseupWave addrProj r.phaseTable (stepRawWave r ψ)

def runImmediateMBUWave {S Addr : Type} {addrProj : S → Addr}
    (rounds : List (MBURound S Addr addrProj)) (ψ : Wave S) : Wave S :=
  rounds.foldl (fun acc r => stepImmediateWave r acc) ψ

def runDelayedMBUWave {S Addr : Type} {addrProj : S → Addr}
    (rounds : List (MBURound S Addr addrProj)) (ψ : Wave S) : Wave S :=
  let rawOut := rounds.foldl (fun acc r => stepRawWave r acc) ψ
  applyPhaseupWave addrProj (mergedPhaseTable (rounds.map MBURound.phaseTable)) rawOut

/-- Connection theorem verifying that `stepRawWave` equals the full `2ⁿ`-summed Hilbert-space
    projection `measureXWave r.measOutcome (applyDiagCtrlWave r.ctrlOp (applyLookupWave ...))`! -/
theorem bitVecEq_eq_true_iff :
    ∀ {n : Nat} (u v : BitVecF2 n), bitVecEq u v = true ↔ u = v
  | 0, u, v => by
      simp only [bitVecEq, true_iff]
      funext i; exact Fin.elim0 i
  | n + 1, u, v => by
      simp only [bitVecEq, Bool.and_eq_true, beq_iff_eq]
      rw [bitVecEq_eq_true_iff]
      constructor
      · rintro ⟨h0, htail⟩
        funext i
        by_cases hi : i.val = 0
        · have hi_eq : i = ⟨0, Nat.zero_lt_succ n⟩ := Fin.ext hi
          subst hi_eq; exact h0
        · have hlt : i.val - 1 < n :=
            Nat.sub_lt_right_of_lt_add (Nat.pos_of_ne_zero hi) i.isLt
          have hv_i := congrFun htail ⟨i.val - 1, hlt⟩
          have hsucc : (i.val - 1) + 1 = i.val :=
            Nat.sub_add_cancel (Nat.pos_of_ne_zero hi)
          have hfin : (⟨(i.val - 1) + 1, Nat.succ_lt_succ hlt⟩ : Fin (n + 1)) = i :=
            Fin.ext hsucc
          simpa [hfin] using hv_i
      · intro heq
        subst heq
        exact ⟨rfl, rfl⟩

private theorem sumListInt_zero {α : Type} (xs : List α) :
    sumListInt xs (fun _ => (0 : Int)) = 0 := by
  induction xs with
  | nil => rfl
  | cons _ xs ih =>
      change (0 : Int) + sumListInt xs (fun _ => 0) = 0
      rw [ih, Int.zero_add]

private theorem bitVecEq_consBit {n : Nat} (b : Bool) (v : BitVecF2 n) (target : BitVecF2 (n + 1)) :
    bitVecEq (consBit b v) target =
      ((b == target ⟨0, Nat.zero_lt_succ n⟩) &&
        bitVecEq v (fun j => target ⟨j.val + 1, Nat.succ_lt_succ j.isLt⟩)) := by
  conv => lhs; unfold bitVecEq
  have hhead : consBit b v ⟨0, Nat.zero_lt_succ n⟩ = b := rfl
  have htail : (fun j : Fin n => consBit b v ⟨j.val + 1, Nat.succ_lt_succ j.isLt⟩) = v := by
    funext j
    simp [consBit]
  rw [hhead, htail]

private theorem allBitVecs_nodup_count :
    ∀ (n : Nat) (target : BitVecF2 n) (f : BitVecF2 n → Int),
      sumListInt (allBitVecs n) (fun t => if bitVecEq t target then f t else 0) = f target := by
  intro n
  induction n with
  | zero =>
      intro target f
      have h0 : (fun i => Fin.elim0 i) = target := by
        funext i; exact Fin.elim0 i
      simp [allBitVecs, sumListInt, bitVecEq, h0]
  | succ n ih =>
      intro target f
      let tail : BitVecF2 n := fun j => target ⟨j.val + 1, Nat.succ_lt_succ j.isLt⟩
      have hsplit : ∀ (xs ys : List (BitVecF2 (n + 1))) (g : BitVecF2 (n + 1) → Int),
          sumListInt (xs ++ ys) g = sumListInt xs g + sumListInt ys g := by
        intro xs ys g
        induction xs with
        | nil => simp [sumListInt]
        | cons x xs ihx =>
            change g x + sumListInt (xs ++ ys) g = (g x + sumListInt xs g) + sumListInt ys g
            rw [ihx, Int.add_assoc]
      have hmap : ∀ (b : Bool) (xs : List (BitVecF2 n)) (g : BitVecF2 (n + 1) → Int),
          sumListInt (xs.map (consBit b)) g = sumListInt xs (fun v => g (consBit b v)) := by
        intro b xs g
        induction xs with
        | nil => rfl
        | cons x xs ihx =>
            change g (consBit b x) + sumListInt (xs.map (consBit b)) g =
              g (consBit b x) + sumListInt xs (fun v => g (consBit b v))
            rw [ihx]
      have htarget_reconstruct :
          consBit (target ⟨0, Nat.zero_lt_succ n⟩) tail = target := by
        funext i
        by_cases hi : i.val = 0
        · have hi_eq : i = ⟨0, Nat.zero_lt_succ n⟩ := Fin.ext hi
          subst hi_eq; rfl
        · have hlt : i.val - 1 < n :=
            Nat.sub_lt_right_of_lt_add (Nat.pos_of_ne_zero hi) i.isLt
          have hsucc : (i.val - 1) + 1 = i.val :=
            Nat.sub_add_cancel (Nat.pos_of_ne_zero hi)
          have hfin : (⟨(i.val - 1) + 1, Nat.succ_lt_succ hlt⟩ : Fin (n + 1)) = i :=
            Fin.ext hsucc
          simp [consBit, hi, tail, hfin]
      simp only [allBitVecs]
      rw [hsplit, hmap, hmap]
      cases hhead : target ⟨0, Nat.zero_lt_succ n⟩ with
      | false =>
          have hleft :
              sumListInt (allBitVecs n)
                (fun v => if bitVecEq (consBit false v) target then f (consBit false v) else 0)
              = f (consBit false tail) := by
            have hcongr :
                sumListInt (allBitVecs n)
                  (fun v => if bitVecEq (consBit false v) target then f (consBit false v) else 0)
                =
                sumListInt (allBitVecs n)
                  (fun v => if bitVecEq v tail then f (consBit false v) else 0) := by
              apply sumListInt_congr
              intro v
              rw [bitVecEq_consBit, hhead]
              simp [tail]
            rw [hcongr]
            exact ih tail (fun v => f (consBit false v))
          have hright :
              sumListInt (allBitVecs n)
                (fun v => if bitVecEq (consBit true v) target then f (consBit true v) else 0)
              = 0 := by
            have hcongr :
                sumListInt (allBitVecs n)
                  (fun v => if bitVecEq (consBit true v) target then f (consBit true v) else 0)
                =
                sumListInt (allBitVecs n) (fun _ => 0) := by
              apply sumListInt_congr
              intro v
              rw [bitVecEq_consBit, hhead]
              simp
            rw [hcongr, sumListInt_zero]
          have htarget : consBit false tail = target := by
            rw [← hhead]; exact htarget_reconstruct
          rw [hleft, hright, Int.add_zero, htarget]
      | true =>
          have hleft :
              sumListInt (allBitVecs n)
                (fun v => if bitVecEq (consBit false v) target then f (consBit false v) else 0)
              = 0 := by
            have hcongr :
                sumListInt (allBitVecs n)
                  (fun v => if bitVecEq (consBit false v) target then f (consBit false v) else 0)
                =
                sumListInt (allBitVecs n) (fun _ => 0) := by
              apply sumListInt_congr
              intro v
              rw [bitVecEq_consBit, hhead]
              simp
            rw [hcongr, sumListInt_zero]
          have hright :
              sumListInt (allBitVecs n)
                (fun v => if bitVecEq (consBit true v) target then f (consBit true v) else 0)
              = f (consBit true tail) := by
            have hcongr :
                sumListInt (allBitVecs n)
                  (fun v => if bitVecEq (consBit true v) target then f (consBit true v) else 0)
                =
                sumListInt (allBitVecs n)
                  (fun v => if bitVecEq v tail then f (consBit true v) else 0) := by
              apply sumListInt_congr
              intro v
              rw [bitVecEq_consBit, hhead]
              simp [tail]
            rw [hcongr]
            exact ih tail (fun v => f (consBit true v))
          have htarget : consBit true tail = target := by
            rw [← hhead]; exact htarget_reconstruct
          rw [hleft, hright, Int.zero_add, htarget]

theorem bxorVec_eq_zero_iff {n : Nat} (u v : BitVecF2 n) :
    bxorVec u v = zeroVec n ↔ u = v := by
  constructor
  · intro h
    funext i
    have hi := congrFun h i
    simp only [bxorVec, zeroVec] at hi
    cases hu : u i <;> cases hv : v i <;> simp_all
  · intro h
    subst h
    funext i
    simp [bxorVec, zeroVec]

theorem bitVecEq_bxor_zero {n : Nat} (u v : BitVecF2 n) :
    bitVecEq (bxorVec u v) (zeroVec n) = bitVecEq u v := by
  cases h1 : bitVecEq (bxorVec u v) (zeroVec n) <;> cases h2 : bitVecEq u v
  · rfl
  · exfalso
    have huv : u = v := (bitVecEq_eq_true_iff u v).mp h2
    have hxz : bxorVec u v = zeroVec n := (bxorVec_eq_zero_iff u v).mpr huv
    have htrue : bitVecEq (bxorVec u v) (zeroVec n) = true :=
      (bitVecEq_eq_true_iff _ _).mpr hxz
    rw [h1] at htrue
    cases htrue
  · exfalso
    have hxz : bxorVec u v = zeroVec n := (bitVecEq_eq_true_iff _ _).mp h1
    have huv : u = v := (bxorVec_eq_zero_iff u v).mp hxz
    have htrue : bitVecEq u v = true := (bitVecEq_eq_true_iff u v).mpr huv
    rw [h2] at htrue
    cases htrue
  · rfl

/-- Exact bridge between full `2ⁿ`-dimensional target projection and `stepRawWave`. -/
theorem stepRawWave_eq_full_projection {S Addr : Type} {addrProj : S → Addr}
    (r : MBURound S Addr addrProj) (ψ : Wave S) :
    measureXWave r.measOutcome
      (applyDiagCtrlWave r.ctrlOp
        (applyLookupWave addrProj r.table (allocCleanTarget ψ)))
    = stepRawWave r ψ := by
  funext s'
  simp only [measureXWave, applyDiagCtrlWave, applyLookupWave, allocCleanTarget, stepRawWave]
  have hcongr :
      sumListInt (allBitVecs r.width)
        (fun t =>
          phaseSign (innerF2 r.measOutcome t) *
            (phaseSign (r.ctrlOp.phaseBit (r.ctrlOp.inv s' t) t) *
              if bitVecEq (bxorVec t (r.table (addrProj (r.ctrlOp.inv s' t)))) (zeroVec r.width) then
                ψ (r.ctrlOp.inv s' t)
              else 0))
      =
      sumListInt (allBitVecs r.width)
        (fun t =>
          if bitVecEq t (r.table (addrProj s')) then
            phaseSign (innerF2 r.measOutcome t) *
              (phaseSign (r.ctrlOp.phaseBit (r.ctrlOp.inv s' t) t) * ψ (r.ctrlOp.inv s' t))
          else 0) := by
    apply sumListInt_congr
    intro t
    rw [r.preserves_inv s' t, bitVecEq_bxor_zero]
    cases bitVecEq t (r.table (addrProj s')) <;> simp
  rw [hcongr]
  exact allBitVecs_nodup_count r.width (r.table (addrProj s')) _

/-- **Theorem 3b (`delayed_mbu_phase_equiv_wave` — Arbitrary Superposition Wavefunction Equivalence).**
    On any quantum superposition `ψ : Wave S`, `runDelayedMBUWave` and `runImmediateMBUWave`
    produce identically equal output wavefunctions. -/
theorem delayed_mbu_phase_equiv_wave {S Addr : Type} {addrProj : S → Addr}
    (rounds : List (MBURound S Addr addrProj)) (ψ : Wave S) :
    runDelayedMBUWave rounds ψ = runImmediateMBUWave rounds ψ := by
  have hcomm : ∀ (r : MBURound S Addr addrProj) (χ : Addr → Bool) (φ : Wave S),
      stepRawWave r (applyPhaseupWave addrProj χ φ) =
        applyPhaseupWave addrProj χ (stepRawWave r φ) := by
    intro r χ φ
    funext s'
    simp only [stepRawWave, applyPhaseupWave]
    have hinv := r.preserves_inv s' (r.table (addrProj s'))
    rw [hinv]
    generalize phaseSign (innerF2 r.measOutcome (r.table (addrProj s'))) = pM
    generalize phaseSign (r.ctrlOp.phaseBit (r.ctrlOp.inv s' (r.table (addrProj s'))) (r.table (addrProj s'))) = pU
    generalize phaseSign (χ (addrProj s')) = pC
    generalize φ (r.ctrlOp.inv s' (r.table (addrProj s'))) = val
    have hmul : pM * (pU * (pC * val)) = pC * (pM * (pU * val)) := by
      rw [← Int.mul_assoc pM pU (pC * val), ← Int.mul_assoc (pM * pU) pC val,
          Int.mul_comm (pM * pU) pC, Int.mul_assoc pC (pM * pU) val, Int.mul_assoc pM pU val]
    exact hmul
  have hloop :
      ∀ (rs : List (MBURound S Addr addrProj)) (acc : Addr → Bool) (φ : Wave S),
        applyPhaseupWave addrProj
          (fun a => (rs.map MBURound.phaseTable).foldl (fun b χ => xor b (χ a)) (acc a))
          (rs.foldl (fun cur r => stepRawWave r cur) φ)
        =
        rs.foldl (fun cur r => stepImmediateWave r cur) (applyPhaseupWave addrProj acc φ) := by
    intro rs
    induction rs with
    | nil => intro _ _; rfl
    | cons r rest ih =>
        intro acc φ
        simp only [List.map, List.foldl]
        have hpush :
            stepImmediateWave r (applyPhaseupWave addrProj acc φ) =
              applyPhaseupWave addrProj (fun a => xor (acc a) (r.phaseTable a)) (stepRawWave r φ) := by
          unfold stepImmediateWave
          rw [hcomm]
          funext s'
          simp only [applyPhaseupWave]
          rw [← Int.mul_assoc, Int.mul_comm (phaseSign (r.phaseTable (addrProj s'))),
              ← phaseSign_xor]
        rw [hpush]
        exact ih (fun a => xor (acc a) (r.phaseTable a)) (stepRawWave r φ)
  unfold runDelayedMBUWave runImmediateMBUWave mergedPhaseTable
  have hid : applyPhaseupWave addrProj (fun _ => false) ψ = ψ := by
    funext s
    simp [applyPhaseupWave, phaseSign]
  simpa [hid] using hloop rounds (fun _ => false) ψ

/-! ## 5. Forward + Reverse Modular Underflow XOR Theorem (`underflow_xor_phasefix_equiv`)
    Formalizes `arXiv:2610.37839v2` Appendix B.1.3.v and `schar-code` `_common.py:222-304`
    (`ComputeResidue` + `ComputeResidueAdjoint`). -/

/-- Forward modular addition underflow bit in `ComputeResidue` (`ModMulStep` with `p_minus_t3`):
    loads `V_fwd = (p - T) mod p` and underflows iff `h < V_fwd`, i.e. `T > 0 ∧ h < p - T`. -/
def underflowFwd (h T p : Nat) : Bool :=
  decide (0 < T ∧ h < p - T)

/-- Reverse modular subtraction underflow bit in `ComputeResidueAdjoint` 2nd inner loop
    (`ModMulStep` with `t3`) acting on `h' = (h + T) mod p`: underflows iff `h' < T`. -/
def underflowBwd (h T p : Nat) : Bool :=
  decide ((h + T) % p < T)

/-- `UnderflowPhasefix` comparison predicate with table `complement(t3) = p - T`
    (`underflow_phasefix.py:85-89`: returns `-1` iff `reg >= p - T`). -/
def underflowPhasefixPred (h T p : Nat) : Bool :=
  decide (p - T ≤ h)

theorem mod_add_lt_iff_ge_sub (h T p : Nat) (hh : h < p) (hT : T < p) :
    ((h + T) % p < T) ↔ (p - T ≤ h) := by
  by_cases hsum : h + T < p
  · have hmod : (h + T) % p = h + T := Nat.mod_eq_of_lt hsum
    rw [hmod]
    omega
  · have hlt2 : h + T - p < p := by omega
    have hge : p ≤ h + T := by omega
    have hmod : (h + T) % p = h + T - p := by
      rw [Nat.mod_eq_sub_mod hge, Nat.mod_eq_of_lt hlt2]
    rw [hmod]
    omega

/-- **Theorem 4 (`underflow_xor_phasefix_equiv`).**
    For any prime/modulus `p > 0`, helper residue `h < p`, table entry `T < p`, and
    forward/reverse `X`-measurement outcomes `m_fwd, m_bwd : Bool` on the underflow qubits:
    the combined kickback `(m_fwd ∧ u_fwd) ⊕ (m_bwd ∧ u_bwd)` decomposes **exactement** into:
      1. an **address-only** bit `m_fwd ∧ decide (0 < T)` (independent of `h`, hence absorbed
         into `Phaseup(w3a + w3b)` on `(s_chunk, r_chunk)`), XOR
      2. **one single** `UnderflowPhasefix` comparison `p - T ≤ h` triggered iff
         `xor m_fwd m_bwd = true` (saving 1 `UnderflowPhasefix` per forward/reverse pair,
         i.e. expected cost `1/2` instead of `1`!). -/
theorem underflow_xor_phasefix_equiv (h T p : Nat) (hh : h < p) (hT : T < p)
    (m_fwd m_bwd : Bool) :
    xor (m_fwd && underflowFwd h T p) (m_bwd && underflowBwd h T p) =
      xor (m_fwd && decide (0 < T))
          (xor m_fwd m_bwd && underflowPhasefixPred h T p) := by
  unfold underflowFwd underflowBwd underflowPhasefixPred
  have hmod := mod_add_lt_iff_ge_sub h T p hh hT
  by_cases hT0 : 0 < T
  · by_cases hcmp : p - T ≤ h
    · have hnotlt : ¬ (h < p - T) := by omega
      have hbwd : (h + T) % p < T := hmod.mpr hcmp
      have hf1 : decide (0 < T ∧ h < p - T) = false := decide_eq_false (fun hc => hnotlt hc.2)
      have hf2 : decide ((h + T) % p < T) = true := decide_eq_true hbwd
      have hf3 : decide (0 < T) = true := decide_eq_true hT0
      have hf4 : decide (p - T ≤ h) = true := decide_eq_true hcmp
      rw [hf1, hf2, hf3, hf4]
      cases m_fwd <;> cases m_bwd <;> rfl
    · have hlt : h < p - T := by omega
      have hnbwd : ¬ ((h + T) % p < T) := fun hc => hcmp (hmod.mp hc)
      have hf1 : decide (0 < T ∧ h < p - T) = true := decide_eq_true ⟨hT0, hlt⟩
      have hf2 : decide ((h + T) % p < T) = false := decide_eq_false hnbwd
      have hf3 : decide (0 < T) = true := decide_eq_true hT0
      have hf4 : decide (p - T ≤ h) = false := decide_eq_false hcmp
      rw [hf1, hf2, hf3, hf4]
      cases m_fwd <;> cases m_bwd <;> rfl
  · have hTz : T = 0 := by omega
    subst hTz
    have hf1 : decide (0 < 0 ∧ h < p - 0) = false :=
      decide_eq_false (fun hc => Nat.not_lt_zero 0 hc.1)
    have hf2 : decide ((h + 0) % p < 0) = false := decide_eq_false (Nat.not_lt_zero _)
    have hf3 : decide (0 < 0) = false := by decide
    have hf4 : decide (p - 0 ≤ h) = false := decide_eq_false (by omega)
    rw [hf1, hf2, hf3, hf4]
    cases m_fwd <;> cases m_bwd <;> rfl

/-- Multiplicative `±1` phase corollary of `underflow_xor_phasefix_equiv`. -/
theorem underflow_xor_phasefix_sign (h T p : Nat) (hh : h < p) (hT : T < p)
    (m_fwd m_bwd : Bool) :
    phaseSign (m_fwd && underflowFwd h T p) * phaseSign (m_bwd && underflowBwd h T p) =
      phaseSign (m_fwd && decide (0 < T)) *
        phaseSign (xor m_fwd m_bwd && underflowPhasefixPred h T p) := by
  rw [← phaseSign_xor, ← phaseSign_xor, underflow_xor_phasefix_equiv h T p hh hT m_fwd m_bwd]

/-! ## 6. Positive Non-Vacuity Instantiation & Negative-Control Counterexample -/

/-- Non-vacuity concrete instantiation on `Addr = Bool`, `S = Bool × Bool`
    (1-bit address + reversible controlled-XOR workspace accumulator). -/
def concreteRound (tbl0 tbl1 : Bool) (meas : Bool) :
    MBURound (Bool × Bool) Bool Prod.fst where
  width := 1
  table a := fun _ => if a then tbl1 else tbl0
  ctrlOp := {
    fwd := fun (a, acc) t => (a, xor acc (t ⟨0, Nat.zero_lt_one⟩))
    inv := fun (a, acc) t => (a, xor acc (t ⟨0, Nat.zero_lt_one⟩))
    phaseBit := fun (_, acc) t => acc && t ⟨0, Nat.zero_lt_one⟩
    left_inv := by
      intro ⟨a, acc⟩ t
      simp only [Prod.mk.injEq, true_and]
      cases acc <;> cases t ⟨0, Nat.zero_lt_one⟩ <;> rfl
    right_inv := by
      intro ⟨a, acc⟩ t
      simp only [Prod.mk.injEq, true_and]
      cases acc <;> cases t ⟨0, Nat.zero_lt_one⟩ <;> rfl
  }
  measOutcome := fun _ => meas
  preserves_fwd := by intro ⟨_, _⟩ _; rfl
  preserves_inv := by intro ⟨_, _⟩ _; rfl

/-- Explicit 3-round non-vacuity check with non-trivial `X`-measurement outcomes and phase flips. -/
theorem concrete_three_round_nonvacuity :
    let rounds := [
      concreteRound false true true,
      concreteRound true true true,
      concreteRound true false true
    ]
    let k0 : SignedKet (Bool × Bool) := ⟨(true, false), 1⟩
    runDelayedMBUKet rounds k0 = runImmediateMBUKet rounds k0 ∧
    (runDelayedMBUKet rounds k0).state = (true, false) := by
  refine ⟨delayed_mbu_phase_equiv _ _, rfl⟩

/-- Rescaled single-qubit Hadamard `√2 H` acting on a 1-qubit dirty target register `T = 𝔽₂¹`:
    `|0⟩ ↦ |0⟩ + |1⟩`, `|1⟩ ↦ |0⟩ - |1⟩`. -/
def sqrt2HadamardTarget {S : Type} (Φ : Wave (S × BitVecF2 1)) : Wave (S × BitVecF2 1) :=
  fun (s, t) =>
    let t0 : BitVecF2 1 := fun _ => false
    let t1 : BitVecF2 1 := fun _ => true
    Φ (s, t0) + phaseSign (t ⟨0, Nat.zero_lt_one⟩) * Φ (s, t1)

/-- **Negative Control (`hadamard_breaks_mx_commutation`).**
    If a non-diagonal gate (`√2 H`) is applied to a dirty `Lookup` target register prior to
    `X`-basis measurement `M_X`, the `delayed_mbu` post-measurement wavefunction differs strictly
    from the expected unitary output (even up to any `±1` `Phaseup` table). Specifically, on a
    1-bit identity lookup `T(a) = a` measured with outcome `m = 1` (`⟨-|`), address `a = false`
    is annihilated (`0 ≠ ±1`) because `H|0⟩ = |+⟩` is orthogonal to `|-⟩`. -/
theorem hadamard_breaks_mx_commutation :
    let addrProj : Bool → Bool := id
    let table : Bool → BitVecF2 1 := fun a _ => a
    let m1 : BitVecF2 1 := fun _ => true
    let ψ0 : Wave Bool := fun _ => 1
    let corrupted :=
      measureXWave m1 (sqrt2HadamardTarget (applyLookupWave addrProj table (allocCleanTarget ψ0)))
    ∀ (χ : Bool → Bool), applyPhaseupWave addrProj χ corrupted ≠ ψ0 := by
  intro addrProj table m1 ψ0 corrupted χ hcontra
  have hval := congrFun hcontra false
  have hzero : applyPhaseupWave addrProj χ corrupted false = 0 := by
    cases hχ : χ false <;>
      simp [applyPhaseupWave, corrupted, measureXWave, allBitVecs, sumListInt,
            consBit, sqrt2HadamardTarget, applyLookupWave, allocCleanTarget,
            bitVecEq, bxorVec, zeroVec, innerF2, xorPrefix, phaseSign,
            addrProj, table, m1, ψ0, hχ]
  have hone : ψ0 false = 1 := rfl
  rw [hzero, hone] at hval
  cases hval

end CatCircuits.DelayedMBU


