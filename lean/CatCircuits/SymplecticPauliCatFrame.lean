/-
  CatCircuits/SymplecticPauliCatFrame.lean
  QC Stream 2 / QC Stream 4 — Binary Symplectic Pauli-Frame Algebra,
  Bias-Preserving Cat-Qubit Clifford Conjugation, and Dynamic Teleportation
  Feed-Forward Verification (with Falsifiable Negative Controls
  NC-LEAN-W11A-01 & NC-LEAN-W11A-02).

  Epistemic status:
    Standalone Mathlib-free Lean 4.34.1 formalization
    (proposed tier A — awaiting owner H-TIER review).
    Depends solely on standard Lean 4 kernel axioms (subset of
    {propext, Classical.choice, Quot.sound}); no external imports.
-/

namespace CatCircuits.SymplecticPauliCatFrame

/-! ## 1. Single-Qubit Phased Pauli Group (`Phase4`, `PauliAxis`, `Pauli1`) -/

/-- Single-qubit unsigned Pauli basis axis `{I, X, Y, Z}`. -/
inductive PauliAxis where
  | I
  | X
  | Y
  | Z
  deriving DecidableEq, Repr

/-- Discrete 4-th root of unity exponent `k ∈ Fin 4` representing `i^k ∈ {+1, +i, -1, -i}`. -/
abbrev Phase4 := Fin 4

/-- Exact 16-element single-qubit phased Pauli operator `i^phase · axis`. -/
structure Pauli1 where
  phase : Phase4
  axis  : PauliAxis
  deriving DecidableEq, Repr

/-- Universal quantifier decidability over the 4 single-qubit Pauli axes `{I, X, Y, Z}`. -/
instance instDecidableForallPauliAxis {P : PauliAxis → Prop} [∀ a, Decidable (P a)] :
    Decidable (∀ a : PauliAxis, P a) :=
  if hI : P .I then
    if hX : P .X then
      if hY : P .Y then
        if hZ : P .Z then
          isTrue (fun a => by cases a <;> assumption)
        else isFalse (fun h => hZ (h .Z))
      else isFalse (fun h => hY (h .Y))
    else isFalse (fun h => hX (h .X))
  else isFalse (fun h => hI (h .I))

/-- Universal quantifier decidability over the 16-element phased single-qubit Pauli group `Pauli1`. -/
instance instDecidableForallPauli1 {P : Pauli1 → Prop} [∀ p, Decidable (P p)] :
    Decidable (∀ p : Pauli1, P p) :=
  if h : ∀ ph : Phase4, ∀ ax : PauliAxis, P ⟨ph, ax⟩ then
    isTrue (fun ⟨ph, ax⟩ => h ph ax)
  else
    isFalse (fun hall => h (fun ph ax => hall ⟨ph, ax⟩))

/-- Universal quantifier decidability over binary symplectic bit-pairs `Bool × Bool`. -/
instance instDecidableForallBoolPair {P : Bool × Bool → Prop} [∀ ab, Decidable (P ab)] :
    Decidable (∀ ab : Bool × Bool, P ab) :=
  if h : ∀ b1 : Bool, ∀ b2 : Bool, P (b1, b2) then
    isTrue (fun ⟨b1, b2⟩ => h b1 b2)
  else
    isFalse (fun hall => h (fun b1 b2 => hall (b1, b2)))

/-- Map a single-qubit Pauli axis to its `(x, z)` binary symplectic coordinates (`Y ↔ (true, true)`). -/
def toSymp : PauliAxis → Bool × Bool
  | .I => (false, false)
  | .X => (true,  false)
  | .Y => (true,  true)
  | .Z => (false, true)

/-- Reconstruct a single-qubit Pauli axis from its `(x, z)` binary symplectic coordinates. -/
def ofSymp : Bool × Bool → PauliAxis
  | (false, false) => .I
  | (true,  false) => .X
  | (true,  true)  => .Y
  | (false, true)  => .Z

/-- Exact product `(δ, c)` of two unsigned Pauli axes satisfying `σ_a · σ_b = i^δ · σ_c`. -/
def axisMul : PauliAxis → PauliAxis → Phase4 × PauliAxis
  | .I, b  => (0, b)
  | a,  .I => (0, a)
  | .X, .X => (0, .I)
  | .Y, .Y => (0, .I)
  | .Z, .Z => (0, .I)
  | .X, .Y => (1, .Z)
  | .Y, .Z => (1, .X)
  | .Z, .X => (1, .Y)
  | .Y, .X => (3, .Z)
  | .Z, .Y => (3, .X)
  | .X, .Z => (3, .Y)

/-- Identity element `+I` of the single-qubit phased Pauli group `Pauli1`. -/
def pauliOne : Pauli1 := ⟨0, .I⟩

/-- Canonical `+X` single-qubit Pauli operator. -/
def pauliX : Pauli1 := ⟨0, .X⟩

/-- Canonical `+Y` single-qubit Pauli operator. -/
def pauliY : Pauli1 := ⟨0, .Y⟩

/-- Canonical `+Z` single-qubit Pauli operator. -/
def pauliZ : Pauli1 := ⟨0, .Z⟩

/-- Group multiplication on the 16-element single-qubit phased Pauli group `Pauli1`. -/
def mul1 (p q : Pauli1) : Pauli1 :=
  let (d, ax) := axisMul p.axis q.axis
  ⟨p.phase + q.phase + d, ax⟩

/-- Multiply a phased Pauli operator by `-1 = i^2` (`phase ↦ (phase + 2) mod 4`). -/
def negPhase (p : Pauli1) : Pauli1 :=
  ⟨p.phase + 2, p.axis⟩

/-- Multiplicative inverse `(i^k σ_a)⁻¹ = i^(-k mod 4) σ_a` in `Pauli1`. -/
def inv1 (p : Pauli1) : Pauli1 :=
  ⟨0 - p.phase, p.axis⟩

/-- Single-wire binary symplectic inner product `ω((x₁, z₁), (x₂, z₂)) = (x₁ ∧ z₂) ⊕ (z₁ ∧ x₂)`. -/
def sympInnerBit (a b : Bool × Bool) : Bool :=
  xor (a.1 && b.2) (a.2 && b.1)

/-- Right-inverse half of the bijection between `PauliAxis` and `Bool × Bool`. -/
theorem toSymp_ofSymp : ∀ ab : Bool × Bool, toSymp (ofSymp ab) = ab := by
  decide

/-- Left-inverse half of the bijection between `PauliAxis` and `Bool × Bool`. -/
theorem ofSymp_toSymp : ∀ a : PauliAxis, ofSymp (toSymp a) = a := by
  decide

/-- Standard textbook Pauli multiplication laws (`XY = iZ`, `YZ = iX`, `ZX = iY`, `XZ = -iY`, `X² = Y² = Z² = I`). -/
theorem pauli1_canonical_mul :
    mul1 pauliX pauliY = ⟨1, .Z⟩ ∧
    mul1 pauliY pauliZ = ⟨1, .X⟩ ∧
    mul1 pauliZ pauliX = ⟨1, .Y⟩ ∧
    mul1 pauliX pauliZ = ⟨3, .Y⟩ ∧
    mul1 pauliX pauliX = pauliOne ∧
    mul1 pauliY pauliY = pauliOne ∧
    mul1 pauliZ pauliZ = pauliOne := by
  decide

/-- Associativity of modular phase addition on `Phase4 = Fin 4`. -/
theorem phase4_add_assoc : ∀ a b c : Phase4, a + b + c = a + (b + c) := by
  decide

/-- Commutativity of modular phase addition on `Phase4 = Fin 4`. -/
theorem phase4_add_comm : ∀ a b : Phase4, a + b = b + a := by
  decide

/-- Associativity and 2-cocycle coherence of unsigned `axisMul` across all `4 × 4 × 4 = 64` triples. -/
theorem axisMul_cocycle_assoc :
    ∀ a b c : PauliAxis,
      (axisMul (axisMul a b).2 c).2 = (axisMul a (axisMul b c).2).2 ∧
      (axisMul a b).1 + (axisMul (axisMul a b).2 c).1 =
        (axisMul b c).1 + (axisMul a (axisMul b c).2).1 := by
  decide

/-- Full associativity of `mul1` across all `16 × 16 × 16 = 4096` triples in `Pauli1`. -/
theorem pauli1_mul_assoc (p q r : Pauli1) :
    mul1 (mul1 p q) r = mul1 p (mul1 q r) := by
  rcases p with ⟨kp, ap⟩
  rcases q with ⟨kq, aq⟩
  rcases r with ⟨kr, ar⟩
  have ⟨hax, hcoc⟩ := axisMul_cocycle_assoc ap aq ar
  unfold mul1
  simp only [Pauli1.mk.injEq]
  refine ⟨?_, hax⟩
  have hL :
      kp + kq + (axisMul ap aq).1 + kr + (axisMul (axisMul ap aq).2 ar).1 =
        kp + kq + kr + ((axisMul ap aq).1 + (axisMul (axisMul ap aq).2 ar).1) := by
    rw [phase4_add_assoc (kp + kq) (axisMul ap aq).1 kr,
        phase4_add_comm (axisMul ap aq).1 kr,
        ← phase4_add_assoc (kp + kq) kr (axisMul ap aq).1,
        phase4_add_assoc (kp + kq + kr) (axisMul ap aq).1]
  have hR :
      kp + (kq + kr + (axisMul aq ar).1) + (axisMul ap (axisMul aq ar).2).1 =
        kp + kq + kr + ((axisMul aq ar).1 + (axisMul ap (axisMul aq ar).2).1) := by
    rw [← phase4_add_assoc kp (kq + kr) (axisMul aq ar).1,
        ← phase4_add_assoc kp kq kr,
        phase4_add_assoc (kp + kq + kr) (axisMul aq ar).1]
  rw [hL, hcoc, ← hR]

/-- Left identity law `+I · p = p` on `Pauli1`. -/
theorem pauli1_one_mul : ∀ p : Pauli1, mul1 pauliOne p = p := by
  decide

/-- Right identity law `p · +I = p` on `Pauli1`. -/
theorem pauli1_mul_one : ∀ p : Pauli1, mul1 p pauliOne = p := by
  decide

/-- Left inverse law `p⁻¹ · p = +I` on `Pauli1`. -/
theorem pauli1_mul_left_inv : ∀ p : Pauli1, mul1 (inv1 p) p = pauliOne := by
  decide

/-- Right inverse law `p · p⁻¹ = +I` on `Pauli1`. -/
theorem pauli1_mul_right_inv : ∀ p : Pauli1, mul1 p (inv1 p) = pauliOne := by
  decide

/-- Quotient group homomorphism `Pauli1 → 𝔽₂²`: `toSymp` maps `mul1` to componentwise `xor`. -/
theorem toSymp_mul1_hom :
    ∀ p q : Pauli1,
      toSymp (mul1 p q).axis =
        (xor (toSymp p.axis).1 (toSymp q.axis).1, xor (toSymp p.axis).2 (toSymp q.axis).2) := by
  decide

/-- Two 1-qubit phased Paulis commute (`mul1 p q = mul1 q p`) iff their symplectic bit inner product is `false`. -/
theorem pauli1_commutes_iff_sympInner_false :
    ∀ p q : Pauli1,
      mul1 p q = mul1 q p ↔ sympInnerBit (toSymp p.2) (toSymp q.2) = false := by
  decide

/-- Two 1-qubit phased Paulis anticommute (`mul1 p q = negPhase (mul1 q p)`) iff their symplectic bit inner product is `true`. -/
theorem pauli1_anticommutes_iff_sympInner_true :
    ∀ p q : Pauli1,
      mul1 p q = negPhase (mul1 q p) ↔ sympInnerBit (toSymp p.2) (toSymp q.2) = true := by
  decide

/-! ## 2. `n`-Qubit Binary Symplectic Pauli Frame (`SympVec n`) -/

/-- `n`-qubit projective Pauli frame `(x, z) ∈ 𝔽₂ⁿ × 𝔽₂ⁿ` modulo global phase `{±1, ±i}`. -/
structure SympVec (n : Nat) where
  x : Fin n → Bool
  z : Fin n → Bool

/-- Identity `n`-qubit Pauli frame `(0, 0)` representing `I^{⊗ n}`. -/
def sympId (n : Nat) : SympVec n where
  x := fun _ => false
  z := fun _ => false

/-- Componentwise binary symplectic product `(x₁ ⊕ x₂, z₁ ⊕ z₂)` on `SympVec n`. -/
def sympMul {n : Nat} (P Q : SympVec n) : SympVec n where
  x := fun i => xor (P.x i) (Q.x i)
  z := fun i => xor (P.z i) (Q.z i)

/-- `n`-qubit binary symplectic inner product `Ω(P, Q) = ⨁_{i < n} ((P.xᵢ ∧ Q.zᵢ) ⊕ (P.zᵢ ∧ Q.xᵢ))`. -/
def sympInner {n : Nat} (P Q : SympVec n) : Bool :=
  (List.finRange n).foldl
    (fun acc i => xor acc (sympInnerBit (P.x i, P.z i) (Q.x i, Q.z i)))
    false

/-- Extensionality principle for `n`-qubit binary symplectic Pauli frames. -/
theorem sympVec_ext {n : Nat} {P Q : SympVec n}
    (hx : ∀ i : Fin n, P.x i = Q.x i) (hz : ∀ i : Fin n, P.z i = Q.z i) : P = Q := by
  cases P
  cases Q
  simp only [SympVec.mk.injEq]
  exact ⟨funext hx, funext hz⟩

/-- Every projective `n`-qubit Pauli frame squares to the identity frame `sympId n` in `𝔽₂^{2n}`. -/
theorem sympMul_self_cancel {n : Nat} (P : SympVec n) :
    sympMul P P = sympId n := by
  apply sympVec_ext
  · intro i
    simp only [sympMul, sympId]
    cases P.x i <;> rfl
  · intro i
    simp only [sympMul, sympId]
    cases P.z i <;> rfl

/-- Alternation of the single-wire binary symplectic form: `ω(a, a) = false`. -/
theorem sympInnerBit_self (a : Bool × Bool) :
    sympInnerBit a a = false := by
  rcases a with ⟨ax, az⟩
  cases ax <;> cases az <;> rfl

/-- Symmetry of the single-wire binary symplectic form over `𝔽₂` (characteristic 2: `-1 = +1`). -/
theorem sympInnerBit_symm (a b : Bool × Bool) :
    sympInnerBit a b = sympInnerBit b a := by
  rcases a with ⟨ax, az⟩
  rcases b with ⟨bx, bz⟩
  cases ax <;> cases az <;> cases bx <;> cases bz <;> rfl

/-- Left `𝔽₂`-bilinearity of `sympInnerBit` under componentwise `xor`. -/
theorem sympInnerBit_xor_left (a b c : Bool × Bool) :
    sympInnerBit (xor a.1 b.1, xor a.2 b.2) c =
      xor (sympInnerBit a c) (sympInnerBit b c) := by
  rcases a with ⟨ax, az⟩
  rcases b with ⟨bx, bz⟩
  rcases c with ⟨cx, cz⟩
  cases ax <;> cases az <;> cases bx <;> cases bz <;> cases cx <;> cases cz <;> rfl

/-- Accumulator extraction for a left `xor`-fold over an arbitrary list. -/
theorem foldl_xor_init {α : Type} (l : List α) (f : α → Bool) (init : Bool) :
    l.foldl (fun acc i => xor acc (f i)) init =
      xor init (l.foldl (fun acc i => xor acc (f i)) false) := by
  induction l generalizing init with
  | nil =>
      cases init <;> rfl
  | cons a t ih =>
      simp only [List.foldl]
      rw [ih (xor init (f a)), ih (xor false (f a))]
      generalize t.foldl (fun acc i => xor acc (f i)) false = r
      cases init <;> cases f a <;> cases r <;> rfl

/-- Pointwise congruence for a left `xor`-fold over an arbitrary list. -/
theorem foldl_xor_congr {α : Type} (l : List α) (f g : α → Bool)
    (hfg : ∀ i : α, f i = g i) (init : Bool) :
    l.foldl (fun acc i => xor acc (f i)) init =
      l.foldl (fun acc i => xor acc (g i)) init := by
  have hfun : (fun acc i => xor acc (f i)) = (fun acc i => xor acc (g i)) := by
    funext acc i
    rw [hfg i]
  rw [hfun]

/-- Left `xor`-fold of an identically `false` function evaluates to `false`. -/
theorem foldl_xor_const_false {α : Type} (l : List α) :
    l.foldl (fun acc (_ : α) => xor acc false) false = false := by
  induction l with
  | nil => rfl
  | cons _ t ih =>
      simp only [List.foldl]
      exact ih

/-- Additivity of a left `xor`-fold over pointwise `xor` of two boolean functions. -/
theorem foldl_xor_distribute {α : Type} (l : List α) (f g : α → Bool) :
    l.foldl (fun acc i => xor acc (xor (f i) (g i))) false =
      xor (l.foldl (fun acc i => xor acc (f i)) false)
          (l.foldl (fun acc i => xor acc (g i)) false) := by
  induction l with
  | nil => rfl
  | cons a t ih =>
      simp only [List.foldl]
      rw [foldl_xor_init t (fun i => xor (f i) (g i)),
          foldl_xor_init t f,
          foldl_xor_init t g,
          ih]
      generalize t.foldl (fun acc i => xor acc (f i)) false = rf
      generalize t.foldl (fun acc i => xor acc (g i)) false = rg
      cases f a <;> cases g a <;> cases rf <;> cases rg <;> rfl

/-- Every `n`-qubit Pauli operator commutes with itself (`sympInner P P = false`). -/
theorem sympInner_self_zero {n : Nat} (P : SympVec n) :
    sympInner P P = false := by
  unfold sympInner
  rw [foldl_xor_congr (List.finRange n)
        (fun i => sympInnerBit (P.x i, P.z i) (P.x i, P.z i))
        (fun _ => false)
        (fun i => sympInnerBit_self (P.x i, P.z i))]
  exact foldl_xor_const_false (List.finRange n)

/-- Symmetry of the `n`-qubit binary symplectic inner product (`sympInner P Q = sympInner Q P`). -/
theorem sympInner_symm {n : Nat} (P Q : SympVec n) :
    sympInner P Q = sympInner Q P := by
  unfold sympInner
  exact foldl_xor_congr (List.finRange n)
    (fun i => sympInnerBit (P.x i, P.z i) (Q.x i, Q.z i))
    (fun i => sympInnerBit (Q.x i, Q.z i) (P.x i, P.z i))
    (fun i => sympInnerBit_symm (P.x i, P.z i) (Q.x i, Q.z i))
    false

/-- Left `𝔽₂`-bilinearity of the `n`-qubit symplectic inner product over `sympMul`. -/
theorem sympInner_mul_left {n : Nat} (P Q R : SympVec n) :
    sympInner (sympMul P Q) R = xor (sympInner P R) (sympInner Q R) := by
  unfold sympInner
  rw [foldl_xor_congr (List.finRange n)
        (fun i => sympInnerBit ((sympMul P Q).x i, (sympMul P Q).z i) (R.x i, R.z i))
        (fun i => xor (sympInnerBit (P.x i, P.z i) (R.x i, R.z i))
                      (sympInnerBit (Q.x i, Q.z i) (R.x i, R.z i)))
        (fun i => sympInnerBit_xor_left (P.x i, P.z i) (Q.x i, Q.z i) (R.x i, R.z i))]
  exact foldl_xor_distribute (List.finRange n)
    (fun i => sympInnerBit (P.x i, P.z i) (R.x i, R.z i))
    (fun i => sympInnerBit (Q.x i, Q.z i) (R.x i, R.z i))

/-- Right `𝔽₂`-bilinearity of the `n`-qubit symplectic inner product over `sympMul`. -/
theorem sympInner_mul_right {n : Nat} (P Q R : SympVec n) :
    sympInner P (sympMul Q R) = xor (sympInner P Q) (sympInner P R) := by
  rw [sympInner_symm P (sympMul Q R), sympInner_mul_left, sympInner_symm Q P, sympInner_symm R P]

/-- Isotropic / stabilizer commutation closure: if `P` and `Q` both commute with `R`, so does `sympMul P Q`. -/
theorem isotropic_mul_closed {n : Nat} {P Q R : SympVec n}
    (hPR : sympInner P R = false) (hQR : sympInner Q R = false) :
    sympInner (sympMul P Q) R = false := by
  rw [sympInner_mul_left, hPR, hQR]
  rfl

/-! ## 3. Bias-Preserving Cat-Qubit Clifford Conjugation & Negative Controls -/

/-- Pure phase-flip (`Z`-only) Pauli-frame predicate characterizing dominant cat-qubit noise (`x = 0`). -/
def isPureZ {n : Nat} (P : SympVec n) : Prop :=
  ∀ i : Fin n, P.x i = false

/-- Single-wire phase-flip error `Z_q` supported solely on wire `q : Fin n`. -/
def singleZ {n : Nat} (q : Fin n) : SympVec n where
  x := fun _ => false
  z := fun i => if i = q then true else false

/-- Heisenberg Pauli-frame conjugation by Hadamard `H` on wire `q` (`x_q ↔ z_q`). -/
def conjH {n : Nat} (q : Fin n) (P : SympVec n) : SympVec n where
  x := fun i => if i = q then P.z q else P.x i
  z := fun i => if i = q then P.x q else P.z i

/-- Heisenberg Pauli-frame conjugation by phase gate `S` on wire `q` (`z'_q = z_q ⊕ x_q`, `x' = x`). -/
def conjS {n : Nat} (q : Fin n) (P : SympVec n) : SympVec n where
  x := P.x
  z := fun i => if i = q then xor (P.z q) (P.x q) else P.z i

/-- Heisenberg Pauli-frame conjugation by controlled-NOT `CX_{c, t}` (`x'_t = x_t ⊕ x_c`, `z'_c = z_c ⊕ z_t`). -/
def conjCX {n : Nat} (c t : Fin n) (P : SympVec n) : SympVec n where
  x := fun i => if i = t then xor (P.x t) (P.x c) else P.x i
  z := fun i => if i = c then xor (P.z c) (P.z t) else P.z i

/-- Heisenberg Pauli-frame conjugation by controlled-Z `CZ_{a, b}` (`z'_a = z_a ⊕ x_b`, `z'_b = z_b ⊕ x_a`). -/
def conjCZ {n : Nat} (a b : Fin n) (P : SympVec n) : SympVec n where
  x := P.x
  z := fun i =>
    if i = a then xor (P.z a) (P.x b)
    else if i = b then xor (P.z b) (P.x a)
    else P.z i

/-- Phase gate `S` preserves pure `Z` cat-qubit error frames (`isPureZ`). -/
theorem conjS_preserves_pureZ {n : Nat} (q : Fin n) {P : SympVec n}
    (hP : isPureZ P) : isPureZ (conjS q P) :=
  fun i => hP i

/-- Controlled-NOT `CX` is bias-preserving on pure `Z` cat-qubit phase-flip frames (`isPureZ`). -/
theorem conjCX_preserves_pureZ {n : Nat} (c t : Fin n) {P : SympVec n}
    (hP : isPureZ P) : isPureZ (conjCX c t P) := by
  intro i
  simp only [conjCX]
  by_cases hit : i = t
  · simp only [hit, ↓reduceIte, hP t, hP c]
    rfl
  · simp only [hit, ↓reduceIte]
    exact hP i

/-- Controlled-Z `CZ` is bias-preserving on pure `Z` cat-qubit phase-flip frames (`isPureZ`). -/
theorem conjCZ_preserves_pureZ {n : Nat} (a b : Fin n) {P : SympVec n}
    (hP : isPureZ P) : isPureZ (conjCZ a b P) :=
  fun i => hP i

/-- Elementary bias-preserving Clifford gate set `{S, CX, CZ}` on an `n`-cat-qubit register. -/
inductive BiasPreservingGate (n : Nat) where
  | s  (q : Fin n)
  | cx (c t : Fin n)
  | cz (a b : Fin n)

/-- Sequential Pauli-frame propagation across a list of bias-preserving `{S, CX, CZ}` cat-qubit gates. -/
def applyBiasPreservingCircuit {n : Nat}
    (circ : List (BiasPreservingGate n)) (P : SympVec n) : SympVec n :=
  match circ with
  | [] => P
  | g :: rest =>
      let P' := match g with
        | .s q    => conjS q P
        | .cx c t => conjCX c t P
        | .cz a b => conjCZ a b P
      applyBiasPreservingCircuit rest P'

/-- Arbitrary-depth circuits composed of `{S, CX, CZ}` gates preserve pure `Z` cat-qubit noise (`isPureZ`). -/
theorem biasPreservingCircuit_preserves_pureZ {n : Nat}
    (circ : List (BiasPreservingGate n)) {P : SympVec n} (hP : isPureZ P) :
    isPureZ (applyBiasPreservingCircuit circ P) := by
  induction circ generalizing P with
  | nil => exact hP
  | cons g rest ih =>
      cases g with
      | s q    => exact ih (conjS_preserves_pureZ q hP)
      | cx c t => exact ih (conjCX_preserves_pureZ c t hP)
      | cz a b => exact ih (conjCZ_preserves_pureZ a b hP)

/-- Hadamard Pauli-frame conjugation `conjH q` is an involution on `SympVec n`. -/
theorem conjH_involution {n : Nat} (q : Fin n) (P : SympVec n) :
    conjH q (conjH q P) = P := by
  apply sympVec_ext
  · intro i
    simp only [conjH]
    by_cases hiq : i = q
    · simp only [hiq, ↓reduceIte]
    · simp only [hiq, ↓reduceIte]
  · intro i
    simp only [conjH]
    by_cases hiq : i = q
    · simp only [hiq, ↓reduceIte]
    · simp only [hiq, ↓reduceIte]

/-- Controlled-NOT Pauli-frame conjugation `conjCX c t` (`c ≠ t`) is an involution on `SympVec n`. -/
theorem conjCX_involution {n : Nat} (c t : Fin n) (hct : c ≠ t) (P : SympVec n) :
    conjCX c t (conjCX c t P) = P := by
  apply sympVec_ext
  · intro i
    simp only [conjCX]
    by_cases hit : i = t
    · simp only [hit, hct, ↓reduceIte]
      cases P.x t <;> cases P.x c <;> rfl
    · simp only [hit, ↓reduceIte]
  · intro i
    simp only [conjCX]
    by_cases hic : i = c
    · simp only [hic, Ne.symm hct, ↓reduceIte]
      cases P.z c <;> cases P.z t <;> rfl
    · simp only [hic, ↓reduceIte]

/-- Controlled-Z Pauli-frame conjugation `conjCZ a b` (`a ≠ b`) is an involution on `SympVec n`. -/
theorem conjCZ_involution {n : Nat} (a b : Fin n) (hab : a ≠ b) (P : SympVec n) :
    conjCZ a b (conjCZ a b P) = P := by
  apply sympVec_ext
  · intro _; rfl
  · intro i
    simp only [conjCZ]
    by_cases hia : i = a
    · simp only [hia, ↓reduceIte]
      cases P.z a <;> cases P.x b <;> rfl
    · simp only [hia, ↓reduceIte]
      by_cases hib : i = b
      · simp only [hib, Ne.symm hab, ↓reduceIte]
        cases P.z b <;> cases P.x a <;> rfl
      · simp only [hib, ↓reduceIte]

/-- Symplectic gate synthesis identity `H_t ∘ CX_{c, t} ∘ H_t = CZ_{c, t}` on `SympVec n` (`c ≠ t`). -/
theorem conjH_conjCX_conjH_eq_conjCZ {n : Nat} (c t : Fin n) (hct : c ≠ t) (P : SympVec n) :
    conjH t (conjCX c t (conjH t P)) = conjCZ c t P := by
  apply sympVec_ext
  · intro i
    simp only [conjH, conjCX, conjCZ]
    by_cases hit : i = t
    · simp only [hit, Ne.symm hct, ↓reduceIte]
    · simp only [hit, ↓reduceIte]
  · intro i
    simp only [conjH, conjCX, conjCZ]
    by_cases hit : i = t
    · simp only [hit, hct, Ne.symm hct, ↓reduceIte]
    · simp only [hit, ↓reduceIte]
      by_cases hic : i = c
      · simp only [hic, hct, ↓reduceIte]
      · simp only [hic, ↓reduceIte]

/-- Hadamard conjugation preserves the `n`-qubit binary symplectic inner product (`conjH ∈ Sp(2n, 𝔽₂)`). -/
theorem conjH_preserves_sympInner {n : Nat} (q : Fin n) (P Q : SympVec n) :
    sympInner (conjH q P) (conjH q Q) = sympInner P Q := by
  unfold sympInner
  apply foldl_xor_congr
  intro i
  simp only [conjH]
  by_cases hiq : i = q
  · subst hiq
    simp only [↓reduceIte]
    cases P.x i <;> cases P.z i <;> cases Q.x i <;> cases Q.z i <;> rfl
  · simp only [hiq, ↓reduceIte]

/-- Phase-gate conjugation preserves the `n`-qubit binary symplectic inner product (`conjS ∈ Sp(2n, 𝔽₂)`). -/
theorem conjS_preserves_sympInner {n : Nat} (q : Fin n) (P Q : SympVec n) :
    sympInner (conjS q P) (conjS q Q) = sympInner P Q := by
  unfold sympInner
  apply foldl_xor_congr
  intro i
  simp only [conjS]
  by_cases hiq : i = q
  · subst hiq
    simp only [↓reduceIte]
    cases P.x i <;> cases P.z i <;> cases Q.x i <;> cases Q.z i <;> rfl
  · simp only [hiq, ↓reduceIte]

/-- Delta indicator `xor`-fold vanishes when the target element `q` is absent from the list `l`. -/
theorem foldl_xor_delta_not_mem {α : Type} [DecidableEq α]
    (l : List α) (q : α) (d : Bool) (hq : q ∉ l) :
    l.foldl (fun acc i => xor acc (if i = q then d else false)) false = false := by
  induction l with
  | nil => rfl
  | cons a t ih =>
      have hne : a ≠ q := fun h => hq (by simp [h])
      have hqt : q ∉ t := fun h => hq (by simp [h])
      simp only [List.foldl, hne, ↓reduceIte]
      exact ih hqt

/-- Delta indicator `xor`-fold over a duplicate-free list containing `q` evaluates to `d`. -/
theorem foldl_xor_delta_nodup {α : Type} [DecidableEq α]
    (l : List α) (q : α) (d : Bool) (hnodup : l.Nodup) (hmem : q ∈ l) :
    l.foldl (fun acc i => xor acc (if i = q then d else false)) false = d := by
  induction l with
  | nil => cases hmem
  | cons a t ih =>
      rw [List.nodup_cons] at hnodup
      rcases hnodup with ⟨hanot, htnodup⟩
      by_cases haq : a = q
      · subst haq
        simp only [List.foldl, ↓reduceIte]
        rw [foldl_xor_init, foldl_xor_delta_not_mem t a d hanot]
        cases d <;> rfl
      · have hqt : q ∈ t := by
          cases List.mem_cons.mp hmem with
          | inl h => exact absurd h.symm haq
          | inr h => exact h
        simp only [List.foldl, haq, ↓reduceIte]
        exact ih htnodup hqt

/-- Two-wire balanced symplectic cross-term `d ⊕ d = false` cancels identically over `List.finRange n`. -/
theorem finRange_foldl_two_point_cancel {n : Nat}
    (u v : Fin n) (d : Bool) (f f' : Fin n → Bool)
    (hEq : ∀ i : Fin n,
      f' i = xor (f i) (xor (if i = u then d else false) (if i = v then d else false))) :
    (List.finRange n).foldl (fun acc i => xor acc (f' i)) false =
      (List.finRange n).foldl (fun acc i => xor acc (f i)) false := by
  rw [foldl_xor_congr (List.finRange n) f' _ hEq,
      foldl_xor_distribute,
      foldl_xor_distribute,
      foldl_xor_delta_nodup (List.finRange n) u d (List.nodup_finRange n) (List.mem_finRange u),
      foldl_xor_delta_nodup (List.finRange n) v d (List.nodup_finRange n) (List.mem_finRange v)]
  generalize (List.finRange n).foldl (fun acc i => xor acc (f i)) false = rf
  cases rf <;> cases d <;> rfl

/-- Controlled-NOT conjugation (`c ≠ t`) preserves the `n`-qubit symplectic inner product (`conjCX ∈ Sp(2n, 𝔽₂)`). -/
theorem conjCX_preserves_sympInner {n : Nat} (c t : Fin n) (hct : c ≠ t) (P Q : SympVec n) :
    sympInner (conjCX c t P) (conjCX c t Q) = sympInner P Q := by
  unfold sympInner
  apply finRange_foldl_two_point_cancel c t (xor (P.x c && Q.z t) (P.z t && Q.x c))
  intro i
  simp only [conjCX]
  by_cases hic : i = c
  · subst hic
    simp only [hct, ↓reduceIte]
    cases P.x i <;> cases P.z i <;> cases P.z t <;> cases Q.x i <;> cases Q.z i <;> cases Q.z t <;> rfl
  · simp only [hic, ↓reduceIte]
    by_cases hit : i = t
    · subst hit
      simp only [↓reduceIte]
      cases P.x i <;> cases P.x c <;> cases P.z i <;> cases Q.x i <;> cases Q.x c <;> cases Q.z i <;> rfl
    · simp only [hit, ↓reduceIte]
      generalize sympInnerBit (P.x i, P.z i) (Q.x i, Q.z i) = s
      cases s <;> rfl

/-- Controlled-Z conjugation (`a ≠ b`) preserves the `n`-qubit symplectic inner product (`conjCZ ∈ Sp(2n, 𝔽₂)`). -/
theorem conjCZ_preserves_sympInner {n : Nat} (a b : Fin n) (hab : a ≠ b) (P Q : SympVec n) :
    sympInner (conjCZ a b P) (conjCZ a b Q) = sympInner P Q := by
  unfold sympInner
  apply finRange_foldl_two_point_cancel a b (xor (P.x a && Q.x b) (P.x b && Q.x a))
  intro i
  simp only [conjCZ]
  by_cases hia : i = a
  · subst hia
    simp only [hab, ↓reduceIte]
    cases P.x i <;> cases P.z i <;> cases P.x b <;> cases Q.x i <;> cases Q.z i <;> cases Q.x b <;> rfl
  · simp only [hia, ↓reduceIte]
    by_cases hib : i = b
    · subst hib
      simp only [↓reduceIte]
      cases P.x i <;> cases P.z i <;> cases P.x a <;> cases Q.x i <;> cases Q.z i <;> cases Q.x a <;> rfl
    · simp only [hib, ↓reduceIte]
      generalize sympInnerBit (P.x i, P.z i) (Q.x i, Q.z i) = s
      cases s <;> rfl

/-- Negative Control `NC-LEAN-W11A-01`: physical Hadamard `H` breaks cat-qubit pure-`Z` noise bias,
    converting the pure phase-flip `singleZ q` (`isPureZ`) into a bit-flip `(conjH q (singleZ q)).x q = true`. -/
theorem hadamard_breaks_pureZ_bias {n : Nat} (q : Fin n) :
    isPureZ (singleZ q) ∧
    (conjH q (singleZ q)).x q = true ∧
    ¬ isPureZ (conjH q (singleZ q)) := by
  have hpure : isPureZ (singleZ q) := fun _ => rfl
  have hxtrue : (conjH q (singleZ q)).x q = true := by
    simp [conjH, singleZ]
  refine ⟨hpure, hxtrue, ?_⟩
  intro hbad
  have hfalse : (conjH q (singleZ q)).x q = false := hbad q
  rw [hxtrue] at hfalse
  cases hfalse

/-! ## 4. Dynamic Teleportation Classical `if_test` Pauli-Frame Feed-Forward (`NC-LEAN-W11A-02`) -/

/-- Bell-measurement byproduct Pauli-frame offset `(x, z) = (mx, mz)` induced by outcomes `(mz, mx)`. -/
def bellOutcomeOffset (mz mx : Bool) : Bool × Bool :=
  (mx, mz)

/-- Classical `if_test` dynamic feed-forward applying `X` on `mx` and `Z` on `mz` to `frame = (x, z)`. -/
def applyTeleportFeedForward (frame : Bool × Bool) (mz mx : Bool) : Bool × Bool :=
  (xor frame.1 mx, xor frame.2 mz)

/-- Buggy classical `if_test` feed-forward with swapped classical control wires (`mz` to `X`, `mx` to `Z`). -/
def applySwappedFeedForward (frame : Bool × Bool) (mz mx : Bool) : Bool × Bool :=
  (xor frame.1 mz, xor frame.2 mx)

/-- Exact cancellation of Bell-measurement Pauli-frame byproduct across all 4 classical `if_test` branches. -/
theorem teleport_feedforward_cancels_all_branches :
    ∀ mz mx : Bool,
      applyTeleportFeedForward (bellOutcomeOffset mz mx) mz mx = (false, false) := by
  decide

/-- Dynamic teleportation feed-forward restores any pre-existing logical Pauli error `err` across all 4 branches. -/
theorem teleport_feedforward_preserves_input_frame :
    ∀ (err : Bool × Bool) (mz mx : Bool),
      applyTeleportFeedForward
        (xor err.1 (bellOutcomeOffset mz mx).1, xor err.2 (bellOutcomeOffset mz mx).2)
        mz mx = err := by
  decide

/-- Negative Control `NC-LEAN-W11A-02`: swapping the classical `if_test` feed-forward wires (`mz ↔ mx`)
    leaves a non-zero residual `Y = (true, true)` error on both single-click branches `(true, false)` and `(false, true)`. -/
theorem swapped_teleport_feedforward_fails :
    applySwappedFeedForward (bellOutcomeOffset true false) true false ≠ (false, false) ∧
    applySwappedFeedForward (bellOutcomeOffset false true) false true ≠ (false, false) := by
  decide

end CatCircuits.SymplecticPauliCatFrame
