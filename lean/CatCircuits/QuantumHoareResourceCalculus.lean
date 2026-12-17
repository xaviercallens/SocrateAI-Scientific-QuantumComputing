/-
  CatCircuits/QuantumHoareResourceCalculus.lean
  QC Stream 2 / QC Stream 4 — Classical-Quantum Hoare Resource Calculus,
  Exact Integer Space-Time ERUB Survival & Gouzien Table IV Anchors
  (`arXiv:2302.06639` App. C.10–C.11), and Boson-4 Noise-Aware Transpiler
  Soundness vs Unitary Folding (`NC-LEAN-W11B-01`).

  Inspired by Google DeepMind `formal-quantum-computation` (`arXiv:2611.09822`)
  for disjoint-register parallel frame resource composition and weakest-precondition
  resource triples, specialized to bias-preserving cat-qubit `CX`/`CCX`/`measX`
  schedules and Markovian retention tomography.

  Epistemic status:
    Standalone Mathlib-free Lean 4.34.1 formalization
    (proposed tier A — awaiting owner H-TIER review).
    Depends solely on standard Lean 4 kernel axioms within
    `{propext, Classical.choice, Quot.sound}`; no external imports.
-/

namespace CatCircuits.QuantumHoareResourceCalculus

/-! ============================================================================
1. CLASSICAL-QUANTUM PROGRAM AST, PARALLEL FRAME RESOURCE MONOID &
   HOARE WEAKEST-PRECONDITION RESOURCE CALCULUS (`arXiv:2611.09822`)
============================================================================ -/

/-- Exact non-negative integer resource vector tracking cat-qubit CNOT (`cx`),
    Toffoli (`ccx`), non-Clifford `T` (`tGate`), destructive `X`-basis measurement
    (`measX`), and critical-path circuit `depth`. -/
structure GateCost where
  cx    : Nat
  ccx   : Nat
  tGate : Nat
  measX : Nat
  depth : Nat
  deriving DecidableEq, Repr

/-- Zero-cost identity resource vector for `CQProg.skip`. -/
def GateCost.zero : GateCost :=
  { cx := 0, ccx := 0, tGate := 0, measX := 0, depth := 0 }

/-- Sequential resource composition: additive across all gate counters and `depth`. -/
def GateCost.seqCost (a b : GateCost) : GateCost :=
  { cx    := a.cx + b.cx
    ccx   := a.ccx + b.ccx
    tGate := a.tGate + b.tGate
    measX := a.measX + b.measX
    depth := a.depth + b.depth }

/-- Disjoint-register parallel frame composition: additive on active hardware
    gate counters (`cx, ccx, tGate, measX`) with critical-path `depth` given by
    `Nat.max a.depth b.depth` (no sequentialization penalty on independent slices). -/
def GateCost.parCost (a b : GateCost) : GateCost :=
  { cx    := a.cx + b.cx
    ccx   := a.ccx + b.ccx
    tGate := a.tGate + b.tGate
    measX := a.measX + b.measX
    depth := Nat.max a.depth b.depth }

/-- Worst-case mid-circuit `X`-measurement feed-forward cost (`ifMeas`):
    `Nat.max` across each branch unitary gate counter (`cx, ccx, tGate`), plus
    `1 + Nat.max` on `measX` and `depth` for the conditioning measurement step
    followed by the selected classical branch. -/
def GateCost.ifMeasCost (bTrue bFalse : GateCost) : GateCost :=
  { cx    := Nat.max bTrue.cx bFalse.cx
    ccx   := Nat.max bTrue.ccx bFalse.ccx
    tGate := Nat.max bTrue.tGate bFalse.tGate
    measX := 1 + Nat.max bTrue.measX bFalse.measX
    depth := 1 + Nat.max bTrue.depth bFalse.depth }

/-- Iterated sequential resource accumulation for `k` loop iterations. -/
def GateCost.repeatSeqCost : Nat → GateCost → GateCost
  | 0, _ => GateCost.zero
  | k + 1, c => GateCost.seqCost (GateCost.repeatSeqCost k c) c

/-- Closed-form scalar multiple `k · c` of a `GateCost` resource vector. -/
def GateCost.scaleCost (k : Nat) (c : GateCost) : GateCost :=
  { cx    := k * c.cx
    ccx   := k * c.ccx
    tGate := k * c.tGate
    measX := k * c.measX
    depth := k * c.depth }

/-- Componentwise dominance partial order on `GateCost` resource budgets. -/
def GateCost.le (a b : GateCost) : Prop :=
  a.cx ≤ b.cx ∧ a.ccx ≤ b.ccx ∧ a.tGate ≤ b.tGate ∧
  a.measX ≤ b.measX ∧ a.depth ≤ b.depth

/-- Classical-quantum structured control-flow AST supporting identity (`skip`),
    primitive gate blocks (`prim`), sequential composition (`seq`), disjoint-frame
    parallel composition (`par`), bounded loop iteration (`repeatN`), and
    mid-circuit measurement feed-forward branching (`ifMeas`). -/
inductive CQProg where
  | skip
  | prim (c : GateCost)
  | seq (p q : CQProg)
  | par (p q : CQProg)
  | repeatN (k : Nat) (body : CQProg)
  | ifMeas (onOne onZero : CQProg)
  deriving DecidableEq, Repr

/-- Exact structural worst-case `GateCost` resource evaluator on `CQProg`. -/
def costOf : CQProg → GateCost
  | .skip => GateCost.zero
  | .prim c => c
  | .seq p q => GateCost.seqCost (costOf p) (costOf q)
  | .par p q => GateCost.parCost (costOf p) (costOf q)
  | .repeatN k body => GateCost.repeatSeqCost k (costOf body)
  | .ifMeas onOne onZero => GateCost.ifMeasCost (costOf onOne) (costOf onZero)

/-- Associativity of sequential resource composition `GateCost.seqCost`. -/
theorem seqCost_assoc (a b c : GateCost) :
    GateCost.seqCost (GateCost.seqCost a b) c =
      GateCost.seqCost a (GateCost.seqCost b c) := by
  cases a; cases b; cases c
  simp [GateCost.seqCost, Nat.add_assoc]

/-- Left identity law for `GateCost.zero` under `GateCost.seqCost`. -/
theorem seqCost_zero_left (a : GateCost) :
    GateCost.seqCost GateCost.zero a = a := by
  cases a
  simp [GateCost.seqCost, GateCost.zero]

/-- Right identity law for `GateCost.zero` under `GateCost.seqCost`. -/
theorem seqCost_zero_right (a : GateCost) :
    GateCost.seqCost a GateCost.zero = a := by
  cases a
  simp [GateCost.seqCost, GateCost.zero]

/-- Commutativity of disjoint-register parallel resource composition `GateCost.parCost`. -/
theorem parCost_comm (a b : GateCost) :
    GateCost.parCost a b = GateCost.parCost b a := by
  cases a with | mk cx1 ccx1 t1 m1 d1 =>
  cases b with | mk cx2 ccx2 t2 m2 d2 =>
  have hd : Nat.max d1 d2 = Nat.max d2 d1 := by
    simp [Nat.max_def]
    split <;> split <;> omega
  simp [GateCost.parCost, Nat.add_comm, hd]

/-- Associativity of disjoint-register parallel resource composition `GateCost.parCost`. -/
theorem parCost_assoc (a b c : GateCost) :
    GateCost.parCost (GateCost.parCost a b) c =
      GateCost.parCost a (GateCost.parCost b c) := by
  cases a with | mk cx1 ccx1 t1 m1 d1 =>
  cases b with | mk cx2 ccx2 t2 m2 d2 =>
  cases c with | mk cx3 ccx3 t3 m3 d3 =>
  have hd : Nat.max (Nat.max d1 d2) d3 = Nat.max d1 (Nat.max d2 d3) := by
    simp [Nat.max_def]
    repeat (first | omega | split)
  simp [GateCost.parCost, Nat.add_assoc, hd]

/-- Right identity law for `GateCost.zero` under `GateCost.parCost`. -/
theorem parCost_zero_right (a : GateCost) :
    GateCost.parCost a GateCost.zero = a := by
  cases a
  simp [GateCost.parCost, GateCost.zero]

/-- Disjoint-frame parallel composition evaluates critical-path depth via `Nat.max`
    and never exceeds the sequentialized depth sum `a.depth + b.depth`. -/
theorem parCost_depth_frame_no_penalty (a b : GateCost) :
    (GateCost.parCost a b).depth = Nat.max a.depth b.depth ∧
    Nat.max a.depth b.depth ≤ a.depth + b.depth := by
  refine ⟨rfl, ?_⟩
  simp [Nat.max_def]
  split <;> omega

/-- Strict parallel frame depth advantage: whenever both parallel slices have
    positive circuit depth, `parCost` depth is strictly smaller than `seqCost` depth. -/
theorem parCost_depth_strictly_beats_seq (a b : GateCost)
    (ha : 0 < a.depth) (hb : 0 < b.depth) :
    (GateCost.parCost a b).depth < (GateCost.seqCost a b).depth := by
  simp [GateCost.parCost, GateCost.seqCost, Nat.max_def]
  split <;> omega

/-- Equivalence between `k`-fold sequential unrolling `costOf (.repeatN k body)`
    and closed-form scalar multiplication `GateCost.scaleCost k (costOf body)`. -/
theorem costOf_repeatN_eq_scaleCost (k : Nat) (body : CQProg) :
    costOf (CQProg.repeatN k body) = GateCost.scaleCost k (costOf body) := by
  induction k with
  | zero =>
    simp [costOf, GateCost.repeatSeqCost, GateCost.zero, GateCost.scaleCost]
  | succ k ih =>
    simp only [costOf] at ih
    simp [costOf, GateCost.repeatSeqCost, ih, GateCost.seqCost, GateCost.scaleCost,
          Nat.succ_mul]

/-- Exact `CX` count scaling under bounded loop iteration `CQProg.repeatN`. -/
theorem costOf_repeatN_cx (k : Nat) (body : CQProg) :
    (costOf (CQProg.repeatN k body)).cx = k * (costOf body).cx := by
  rw [costOf_repeatN_eq_scaleCost]
  rfl

/-- Exact critical-path `depth` scaling under bounded loop iteration `CQProg.repeatN`. -/
theorem costOf_repeatN_depth (k : Nat) (body : CQProg) :
    (costOf (CQProg.repeatN k body)).depth = k * (costOf body).depth := by
  rw [costOf_repeatN_eq_scaleCost]
  rfl

/-- For either measurement outcome `b : Bool`, the executed conditional branch of
    `CQProg.ifMeas onOne onZero` uses at most the `ifMeas` `CX` budget and strictly
    less critical-path `depth` than the enclosing `ifMeas` block. -/
theorem ifMeas_bounds_both_branches (onOne onZero : CQProg) (b : Bool) :
    (if b then costOf onOne else costOf onZero).cx ≤
      (costOf (CQProg.ifMeas onOne onZero)).cx ∧
    (if b then costOf onOne else costOf onZero).depth <
      (costOf (CQProg.ifMeas onOne onZero)).depth := by
  cases b <;> {
    simp [costOf, GateCost.ifMeasCost, Nat.max_def]
    constructor <;> (split <;> omega)
  }

/-- Reflexivity of the componentwise resource budget order `GateCost.le`. -/
theorem gateCost_le_refl (a : GateCost) : GateCost.le a a := by
  exact ⟨Nat.le_refl _, Nat.le_refl _, Nat.le_refl _, Nat.le_refl _, Nat.le_refl _⟩

/-- Transitivity of the componentwise resource budget order `GateCost.le`. -/
theorem gateCost_le_trans {a b c : GateCost}
    (hab : GateCost.le a b) (hbc : GateCost.le b c) : GateCost.le a c := by
  rcases hab with ⟨h1, h2, h3, h4, h5⟩
  rcases hbc with ⟨g1, g2, g3, g4, g5⟩
  exact ⟨Nat.le_trans h1 g1, Nat.le_trans h2 g2, Nat.le_trans h3 g3,
         Nat.le_trans h4 g4, Nat.le_trans h5 g5⟩

/-- Monotonicity of `GateCost.seqCost` in both resource arguments. -/
theorem seqCost_mono {a1 a2 b1 b2 : GateCost}
    (ha : GateCost.le a1 b1) (hb : GateCost.le a2 b2) :
    GateCost.le (GateCost.seqCost a1 a2) (GateCost.seqCost b1 b2) := by
  rcases ha with ⟨ha1, ha2, ha3, ha4, ha5⟩
  rcases hb with ⟨hb1, hb2, hb3, hb4, hb5⟩
  refine ⟨?_, ?_, ?_, ?_, ?_⟩ <;> simp [GateCost.seqCost] <;> omega

/-- Monotonicity of `GateCost.parCost` in both resource arguments. -/
theorem parCost_mono {a1 a2 b1 b2 : GateCost}
    (ha : GateCost.le a1 b1) (hb : GateCost.le a2 b2) :
    GateCost.le (GateCost.parCost a1 a2) (GateCost.parCost b1 b2) := by
  rcases ha with ⟨ha1, ha2, ha3, ha4, ha5⟩
  rcases hb with ⟨hb1, hb2, hb3, hb4, hb5⟩
  refine ⟨?_, ?_, ?_, ?_, ?_⟩
  · simp [GateCost.parCost]; omega
  · simp [GateCost.parCost]; omega
  · simp [GateCost.parCost]; omega
  · simp [GateCost.parCost]; omega
  · simp [GateCost.parCost, Nat.max_def]
    split <;> split <;> omega

/-- Monotonicity of `GateCost.ifMeasCost` in both branch resource arguments. -/
theorem ifMeasCost_mono {a1 a0 b1 b0 : GateCost}
    (h1 : GateCost.le a1 b1) (h0 : GateCost.le a0 b0) :
    GateCost.le (GateCost.ifMeasCost a1 a0) (GateCost.ifMeasCost b1 b0) := by
  rcases h1 with ⟨h1a, h1b, h1c, h1d, h1e⟩
  rcases h0 with ⟨h0a, h0b, h0c, h0d, h0e⟩
  refine ⟨?_, ?_, ?_, ?_, ?_⟩ <;> {
    simp [GateCost.ifMeasCost, Nat.max_def]
    split <;> split <;> omega
  }

/-- Classical / computational-basis boolean register store (`Nat → Bool`), where
    index `0` serves as the designated ancilla syndrome feed-forward bit for `ifMeas`. -/
abbrev CQState : Type := Nat → Bool

/-- Deterministic `k`-fold state transition iterator for `CQProg.repeatN`. -/
def iterateState : Nat → (CQState → CQState) → CQState → CQState
  | 0, _, s => s
  | k + 1, f, s => f (iterateState k f s)

/-- Deterministic reference operational semantics of `CQProg` parameterized by a
    primitive gate state transformer `step : GateCost → CQState → CQState`. -/
def evalDeterministic : CQProg → (GateCost → CQState → CQState) → CQState → CQState
  | .skip, _, s => s
  | .prim c, step, s => step c s
  | .seq p q, step, s => evalDeterministic q step (evalDeterministic p step s)
  | .par p q, step, s => evalDeterministic q step (evalDeterministic p step s)
  | .repeatN k body, step, s => iterateState k (evalDeterministic body step) s
  | .ifMeas onOne onZero, step, s =>
      if s 0 then evalDeterministic onOne step s else evalDeterministic onZero step s

/-- Dijkstra weakest-precondition predicate transformer for `evalDeterministic`. -/
def wpDet (step : GateCost → CQState → CQState) (prog : CQProg)
    (Q : CQState → Prop) (s : CQState) : Prop :=
  Q (evalDeterministic prog step s)

/-- Quantitative Hoare resource triple validity: functional correctness
    `∀ s, P s → Q (evalDeterministic prog step s)` paired with componentwise
    resource budget adherence `GateCost.le (costOf prog) budget`. -/
def ValidResourceTriple (step : GateCost → CQState → CQState)
    (P : CQState → Prop) (prog : CQProg) (Q : CQState → Prop)
    (budget : GateCost) : Prop :=
  (∀ s : CQState, P s → Q (evalDeterministic prog step s)) ∧
  GateCost.le (costOf prog) budget

/-- Bundled classical-quantum Hoare resource triple record pairing pre/post
    assertions, program AST, resource budget, and proof of validity. -/
structure CQHoareTriple (step : GateCost → CQState → CQState) where
  pre     : CQState → Prop
  prog    : CQProg
  post    : CQState → Prop
  budget  : GateCost
  isValid : ValidResourceTriple step pre prog post budget

/-- Compositional sequential decomposition law for the weakest precondition `wpDet`. -/
theorem wpDet_seq (step : GateCost → CQState → CQState)
    (p q : CQProg) (Q : CQState → Prop) (s : CQState) :
    wpDet step (CQProg.seq p q) Q s ↔ wpDet step p (wpDet step q Q) s := by
  rfl

/-- Canonical weakest-precondition completeness witness: `wpDet step prog Q` forms
    a valid resource triple with tight budget `costOf prog`. -/
theorem wpDet_canonical_triple (step : GateCost → CQState → CQState)
    (prog : CQProg) (Q : CQState → Prop) :
    ValidResourceTriple step (wpDet step prog Q) prog Q (costOf prog) := by
  exact ⟨fun _ hs => hs, gateCost_le_refl (costOf prog)⟩

/-- Soundness of the `CQProg.skip` Hoare resource rule with `GateCost.zero` budget. -/
theorem hoare_skip_sound (step : GateCost → CQState → CQState)
    (P Q : CQState → Prop) (himp : ∀ s : CQState, P s → Q s) :
    ValidResourceTriple step P CQProg.skip Q GateCost.zero := by
  exact ⟨fun s hp => himp s hp, gateCost_le_refl GateCost.zero⟩

/-- Soundness of the primitive gate block `CQProg.prim c` Hoare resource rule. -/
theorem hoare_prim_sound (step : GateCost → CQState → CQState)
    (c : GateCost) (Q : CQState → Prop) :
    ValidResourceTriple step (fun s => Q (step c s)) (CQProg.prim c) Q c := by
  exact ⟨fun _ hq => hq, gateCost_le_refl c⟩

/-- Soundness of sequential Hoare resource composition `CQProg.seq p q`, adding
    intermediate budgets via `GateCost.seqCost b1 b2`. -/
theorem hoare_seq_sound (step : GateCost → CQState → CQState)
    {P R Q : CQState → Prop} {p q : CQProg} {b1 b2 : GateCost}
    (hp : ValidResourceTriple step P p R b1)
    (hq : ValidResourceTriple step R q Q b2) :
    ValidResourceTriple step P (CQProg.seq p q) Q (GateCost.seqCost b1 b2) := by
  rcases hp with ⟨hpFunc, hpCost⟩
  rcases hq with ⟨hqFunc, hqCost⟩
  refine ⟨fun s hPs => hqFunc (evalDeterministic p step s) (hpFunc s hPs), ?_⟩
  exact seqCost_mono hpCost hqCost

/-- Soundness of disjoint-frame parallel Hoare resource composition `CQProg.par p q`,
    combining budgets via `GateCost.parCost b1 b2` (`Nat.max` depth). -/
theorem hoare_par_sound (step : GateCost → CQState → CQState)
    {P R Q : CQState → Prop} {p q : CQProg} {b1 b2 : GateCost}
    (hp : ValidResourceTriple step P p R b1)
    (hq : ValidResourceTriple step R q Q b2) :
    ValidResourceTriple step P (CQProg.par p q) Q (GateCost.parCost b1 b2) := by
  rcases hp with ⟨hpFunc, hpCost⟩
  rcases hq with ⟨hqFunc, hqCost⟩
  refine ⟨fun s hPs => hqFunc (evalDeterministic p step s) (hpFunc s hPs), ?_⟩
  exact parCost_mono hpCost hqCost

/-- Soundness of mid-circuit measurement feed-forward branching `CQProg.ifMeas`,
    conditioned on ancilla wire `s 0` with budget `GateCost.ifMeasCost b1 b0`. -/
theorem hoare_ifMeas_sound (step : GateCost → CQState → CQState)
    {P Q : CQState → Prop} {onOne onZero : CQProg} {b1 b0 : GateCost}
    (hOne : ValidResourceTriple step (fun s => P s ∧ s 0 = true) onOne Q b1)
    (hZero : ValidResourceTriple step (fun s => P s ∧ s 0 = false) onZero Q b0) :
    ValidResourceTriple step P (CQProg.ifMeas onOne onZero) Q
      (GateCost.ifMeasCost b1 b0) := by
  rcases hOne with ⟨hOneFunc, hOneCost⟩
  rcases hZero with ⟨hZeroFunc, hZeroCost⟩
  refine ⟨?_, ifMeasCost_mono hOneCost hZeroCost⟩
  intro s hPs
  simp only [evalDeterministic]
  cases hs0 : s 0 with
  | true =>
    simp
    exact hOneFunc s ⟨hPs, hs0⟩
  | false =>
    simp
    exact hZeroFunc s ⟨hPs, hs0⟩

/-- Soundness of loop-invariant iteration for `CQProg.repeatN k body` with
    linearly scaled resource budget `GateCost.scaleCost k b`. -/
theorem hoare_repeatN_invariant_sound (step : GateCost → CQState → CQState)
    {Inv : CQState → Prop} {body : CQProg} {b : GateCost} (k : Nat)
    (hBody : ValidResourceTriple step Inv body Inv b) :
    ValidResourceTriple step Inv (CQProg.repeatN k body) Inv
      (GateCost.scaleCost k b) := by
  rcases hBody with ⟨hFunc, hCost⟩
  rcases hCost with ⟨hc1, hc2, hc3, hc4, hc5⟩
  refine ⟨?_, ?_⟩
  · intro s hInv
    simp only [evalDeterministic]
    induction k with
    | zero => exact hInv
    | succ k ih =>
      simp only [iterateState]
      exact hFunc _ ih
  · rw [costOf_repeatN_eq_scaleCost]
    exact ⟨Nat.mul_le_mul (Nat.le_refl k) hc1,
           Nat.mul_le_mul (Nat.le_refl k) hc2,
           Nat.mul_le_mul (Nat.le_refl k) hc3,
           Nat.mul_le_mul (Nat.le_refl k) hc4,
           Nat.mul_le_mul (Nat.le_refl k) hc5⟩

/-- Budget weakening (consequence) rule for `ValidResourceTriple`. -/
theorem hoare_weaken_budget (step : GateCost → CQState → CQState)
    {P Q : CQState → Prop} {prog : CQProg} {b1 b2 : GateCost}
    (h : ValidResourceTriple step P prog Q b1) (hle : GateCost.le b1 b2) :
    ValidResourceTriple step P prog Q b2 := by
  exact ⟨h.1, gateCost_le_trans h.2 hle⟩


/-! ============================================================================
2. EXACT INTEGER SPACE-TIME LOGICAL SURVIVAL / ERUB BERNOULLI BOUND &
   GOUZIEN TABLE IV ANCHORS (`arXiv:2302.06639` App. C.10–C.11)
============================================================================ -/

/-- Positivity preservation of natural exponentiation `b ^ n` for `0 < b`. -/
theorem pow_pos_of_pos {b : Nat} (n : Nat) (hb : 0 < b) : 0 < b ^ n := by
  induction n with
  | zero => simp
  | succ n ih =>
    rw [Nat.pow_succ]
    exact Nat.mul_pos ih hb

/-- Left-base monotonicity of natural exponentiation `a ^ n ≤ b ^ n` for `a ≤ b`. -/
theorem pow_le_pow_left_of_le {a b : Nat} (n : Nat) (h : a ≤ b) : a ^ n ≤ b ^ n := by
  induction n with
  | zero => simp
  | succ n ih =>
    rw [Nat.pow_succ, Nat.pow_succ]
    exact Nat.mul_le_mul ih h

/-- Exact float-free homogeneous integer Bernoulli survival bound (successor form):
    for `err ≤ scale` and space-time volume `V + 1`,
    `scale ^ (V + 1) ≤ (scale - err) ^ (V + 1) + (V + 1) * err * scale ^ V`,
    bounding compound logical failure `1 - (1 - err/scale)^(V+1)` by `(V+1) · err/scale`. -/
theorem bernoulli_survival_succ (scale err V : Nat) (herr : err ≤ scale) :
    scale ^ (V + 1) ≤ (scale - err) ^ (V + 1) + (V + 1) * err * (scale ^ V) := by
  induction V with
  | zero =>
    simp [Nat.pow_zero, Nat.pow_succ]
    omega
  | succ V ih =>
    have hsplit : scale = (scale - err) + err := by omega
    have hstep1 : scale ^ (V + 1 + 1) = scale ^ (V + 1) * scale :=
      Nat.pow_succ scale (V + 1)
    have hstep2 :
        scale ^ (V + 1) * scale ≤
          ((scale - err) ^ (V + 1) + (V + 1) * err * (scale ^ V)) * scale :=
      Nat.mul_le_mul ih (Nat.le_refl scale)
    rw [Nat.add_mul] at hstep2
    have hfirst :
        (scale - err) ^ (V + 1) * scale =
          (scale - err) ^ (V + 1 + 1) + (scale - err) ^ (V + 1) * err := by
      conv => lhs; rhs; rw [hsplit]
      rw [Nat.mul_add, ← Nat.pow_succ]
    have hpowle : (scale - err) ^ (V + 1) ≤ scale ^ (V + 1) :=
      pow_le_pow_left_of_le (V + 1) (Nat.sub_le scale err)
    have herr_term : (scale - err) ^ (V + 1) * err ≤ err * (scale ^ (V + 1)) := by
      have hm : (scale - err) ^ (V + 1) * err ≤ (scale ^ (V + 1)) * err :=
        Nat.mul_le_mul hpowle (Nat.le_refl err)
      rw [Nat.mul_comm (scale ^ (V + 1)) err] at hm
      exact hm
    have hsecond :
        (V + 1) * err * (scale ^ V) * scale = (V + 1) * err * (scale ^ (V + 1)) := by
      rw [Nat.mul_assoc ((V + 1) * err) (scale ^ V) scale, ← Nat.pow_succ]
    have hsum :
        err * (scale ^ (V + 1)) + (V + 1) * err * (scale ^ (V + 1)) =
          (V + 1 + 1) * err * (scale ^ (V + 1)) := by
      have hsucc : V + 1 + 1 = 1 + (V + 1) := by omega
      rw [hsucc, Nat.add_mul 1 (V + 1) err,
          Nat.add_mul (1 * err) ((V + 1) * err) (scale ^ (V + 1)), Nat.one_mul]
    rw [hstep1]
    calc
      scale ^ (V + 1) * scale
          ≤ (scale - err) ^ (V + 1) * scale +
              (V + 1) * err * (scale ^ V) * scale := hstep2
      _ = ((scale - err) ^ (V + 1 + 1) + (scale - err) ^ (V + 1) * err) +
            (V + 1) * err * (scale ^ (V + 1)) := by rw [hfirst, hsecond]
      _ ≤ ((scale - err) ^ (V + 1 + 1) + err * (scale ^ (V + 1))) +
            (V + 1) * err * (scale ^ (V + 1)) :=
            Nat.add_le_add_right (Nat.add_le_add_left herr_term _) _
      _ = (scale - err) ^ (V + 1 + 1) +
            (err * (scale ^ (V + 1)) + (V + 1) * err * (scale ^ (V + 1))) := by
            rw [Nat.add_assoc]
      _ = (scale - err) ^ (V + 1 + 1) +
            (V + 1 + 1) * err * (scale ^ (V + 1)) := by rw [hsum]

/-- General homogeneous integer Bernoulli space-time survival bound for all `V : Nat`
    (including `V = 0`): `scale ^ V ≤ (scale - err) ^ V + V * err * scale ^ (V - 1)`. -/
theorem bernoulli_survival_bound (scale err V : Nat) (herr : err ≤ scale) :
    scale ^ V ≤ (scale - err) ^ V + V * err * (scale ^ (V - 1)) := by
  cases V with
  | zero => simp
  | succ V =>
    have hsub : V + 1 - 1 = V := by omega
    rw [hsub]
    exact bernoulli_survival_succ scale err V herr

/-- First-order ERUB space-time error budget transfer: if the union-bound numerator
    `V * err * scale ^ (V - 1)` lies within `budgetScaled`, then logical failure
    `scale ^ V - (scale - err) ^ V` is bounded by `budgetScaled`. -/
theorem erub_first_order_budget_sound (scale err V budgetScaled : Nat)
    (herr : err ≤ scale)
    (hbud : V * err * (scale ^ (V - 1)) ≤ budgetScaled) :
    scale ^ V ≤ (scale - err) ^ V + budgetScaled := by
  exact Nat.le_trans (bernoulli_survival_bound scale err V herr)
    (Nat.add_le_add_left hbud ((scale - err) ^ V))

/-- Exact integer ceiling division `⌈num / den⌉ = (num + den - 1) / den`. -/
def ceilDiv (num den : Nat) : Nat :=
  (num + den - 1) / den

/-- Gouzien et al. (`arXiv:2302.06639` App. C.10 & Table IV) logical qubit count
    `9n + w_e + 4` for `n`-bit elliptic-curve discrete logarithm with window `w_e`. -/
def gouzienEcdlpQubits (n w_e : Nat) : Nat :=
  9 * n + w_e + 4

/-- Gouzien et al. (`arXiv:2302.06639` App. C.11 & Table IV) leading-order `CX`
    gate count `⌈448 n³ / w_e⌉` for `n`-bit windowed ECDLP. -/
def gouzienEcdlpCx (n w_e : Nat) : Nat :=
  ceilDiv (448 * n * n * n) w_e

/-- Gouzien et al. (`arXiv:2302.06639` App. C.11 & Table IV) leading-order `CCX`
    (Toffoli) gate count `⌈348 n³ / w_e⌉` for `n`-bit windowed ECDLP. -/
def gouzienEcdlpCcx (n w_e : Nat) : Nat :=
  ceilDiv (348 * n * n * n) w_e

/-- Embedding of Gouzien et al. (`arXiv:2302.06639`) Toffoli-native cat-qubit ECDLP
    gate totals into `GateCost` (`tGate = 0`, sequential depth upper bound `cx + ccx`). -/
def gouzienEcdlpGateCost (n w_e : Nat) : GateCost :=
  let cxCount := gouzienEcdlpCx n w_e
  let ccxCount := gouzienEcdlpCcx n w_e
  { cx    := cxCount
    ccx   := ccxCount
    tGate := 0
    measX := 0
    depth := cxCount + ccxCount }

/-- Ceiling division soundness: for `0 < den`, `ceilDiv num den * den` never
    undercounts `num`. -/
theorem ceilDiv_mul_ge (num den : Nat) (hden : 0 < den) :
    num ≤ ceilDiv num den * den := by
  unfold ceilDiv
  have hdm := Nat.div_add_mod (num + den - 1) den
  have hmod : (num + den - 1) % den < den := Nat.mod_lt (num + den - 1) hden
  rw [Nat.mul_comm]
  omega

/-- Across all key sizes `n` and window widths `w_e`, Gouzien ECDLP `CX` count
    dominates `CCX` Toffoli count (`348 n³ ≤ 448 n³`). -/
theorem gouzien_cx_ge_ccx (n w_e : Nat) :
    gouzienEcdlpCcx n w_e ≤ gouzienEcdlpCx n w_e := by
  unfold gouzienEcdlpCcx gouzienEcdlpCx ceilDiv
  have hnum : 348 * n * n * n + w_e - 1 ≤ 448 * n * n * n + w_e - 1 := by
    have hmul : 348 * n * n * n ≤ 448 * n * n * n := by
      have h1 : 348 * n ≤ 448 * n := by omega
      have h2 : 348 * n * n ≤ 448 * n * n := Nat.mul_le_mul h1 (Nat.le_refl n)
      exact Nat.mul_le_mul h2 (Nat.le_refl n)
    omega
  exact Nat.div_le_div_right hnum

/-- Exact Gouzien et al. (`arXiv:2302.06639` Table IV) logical qubit anchors for
    `n ∈ {8, 16, 128, 256}` with optimal window sizes `w_e ∈ {9, 11, 17, 18}`. -/
theorem gouzien_table_iv_anchors :
    gouzienEcdlpQubits 8 9 = 85 ∧
    gouzienEcdlpQubits 16 11 = 159 ∧
    gouzienEcdlpQubits 128 17 = 1173 ∧
    gouzienEcdlpQubits 256 18 = 2326 := by
  exact ⟨rfl, rfl, rfl, rfl⟩

/-- Exact Gouzien et al. (`arXiv:2302.06639` Table IV, `n = 256, w_e = 18`)
    cryptographic 256-bit ECDLP `CX` (`417,566,265`) and `CCX` (`324,359,510`) counts. -/
theorem gouzien_secp256k1_gates_exact :
    gouzienEcdlpCx 256 18 = 417566265 ∧
    gouzienEcdlpCcx 256 18 = 324359510 := by
  exact ⟨rfl, rfl⟩


/-! ============================================================================
3. BOSON-4 NOISE-AWARE TRANSPILER SOUNDNESS VS UNITARY EQUIVALENCE
   (NEGATIVE CONTROL `NC-LEAN-W11B-01`)
============================================================================ -/

/-- Cat-qubit dual-rail `|+⟩ / |-⟩` phase basis state (`false ↔ |+⟩`, `true ↔ |-⟩`). -/
abbrev PlusMinus : Type := Bool

/-- Ideal noiseless `Z` gate action on the `|+⟩ / |-⟩` cat-qubit basis (`Z |±⟩ = |∓⟩`). -/
def applyNoiselessZ (s : Bool) : Bool :=
  !s

/-- In noiseless unitary semantics, applying an even power `Z^(2k)` acts as the
    exact identity on `|+⟩ / |-⟩` (`Z^(2k) = I`). -/
theorem noiseless_z_even_is_id (k : Nat) (s : Bool) :
    Nat.rec s (fun _ acc => !acc) (2 * k) = s := by
  induction k with
  | zero => rfl
  | succ k ih =>
    have h2 : 2 * (k + 1) = (2 * k) + 2 := by omega
    rw [h2]
    show (!(!(Nat.rec s (fun _ acc => !acc) (2 * k)))) = s
    rw [ih]
    cases s <;> rfl

/-- In noiseless unitary semantics, applying an odd power `Z^(2k+1)` equals a
    single `Z` phase flip `applyNoiselessZ s`. -/
theorem noiseless_z_odd_is_flip (k : Nat) (s : Bool) :
    Nat.rec s (fun _ acc => !acc) (2 * k + 1) = applyNoiselessZ s := by
  have h1 : 2 * k + 1 = (2 * k) + 1 := rfl
  rw [h1]
  show (!(Nat.rec s (fun _ acc => !acc) (2 * k))) = applyNoiselessZ s
  rw [noiseless_z_even_is_id k s]
  rfl

/-- Strict base monotonicity of natural exponentiation `a ^ m < b ^ m` for
    `a < b` and positive exponent `1 ≤ m`. -/
theorem pow_lt_pow_left_of_lt {a b m : Nat} (h : a < b) (hm : 1 ≤ m) :
    a ^ m < b ^ m := by
  have hb : 0 < b := by omega
  have hle : a ≤ b := Nat.le_of_lt h
  cases m with
  | zero => omega
  | succ n =>
    rw [Nat.pow_succ, Nat.pow_succ]
    have h1 : a ^ n * a ≤ b ^ n * a :=
      Nat.mul_le_mul (pow_le_pow_left_of_le n hle) (Nat.le_refl a)
    have h2 : b ^ n * a < b ^ n * b :=
      Nat.mul_lt_mul_of_pos_left h (pow_pos_of_pos n hb)
    exact Nat.lt_of_le_of_lt h1 h2

/-- Homogeneous integer Markovian bit-flip retention numerator `(q - 2e)^n` at
    scale `q` (`optLevel = 0`, faithfully executing all `n` physical `Z` gates). -/
def retentionPow (q e n : Nat) : Nat :=
  (q - 2 * e) ^ n

/-- Homogeneous integer retention numerator predicted after `optLevel = 2` unitary
    folding `Z^n ↦ Z^(n mod 2)` normalized to common denominator `q^n`:
    `(q - 2e)^(n % 2) · q^(n - n % 2)`. -/
def foldedRetentionPow (q e n : Nat) : Nat :=
  (q - 2 * e) ^ (n % 2) * (q ^ (n - n % 2))

/-- On even gate counts `n = 2k`, `optLevel = 2` folds `Z^(2k) ↦ I`, predicting
    noiseless full-scale retention `q^(2k)`. -/
theorem foldedRetentionPow_even (q e k : Nat) :
    foldedRetentionPow q e (2 * k) = q ^ (2 * k) := by
  have hmod : (2 * k) % 2 = 0 := by omega
  simp [foldedRetentionPow, hmod]

/-- At `n = 0` (`I`) and `n = 1` (`Z^1`), `optLevel = 0` and `optLevel = 2`
    coincide with zero retention distortion. -/
theorem boson4_opt0_single_gate_exact (q e : Nat) :
    retentionPow q e 0 = foldedRetentionPow q e 0 ∧
    retentionPow q e 1 = foldedRetentionPow q e 1 := by
  simp [retentionPow, foldedRetentionPow]

/-- Negative Control `NC-LEAN-W11B-01`: for every positive even repetition `2k`
    (`k ≥ 1`) under nonzero physical error `0 < e` with `2e ≤ q`, unitary folding
    `Z^(2k) ↦ I` (`optLevel = 2`) strictly overestimates Markovian retention:
    `(q - 2e)^(2k) < q^(2k)` (`retentionPow q e (2k) < foldedRetentionPow q e (2k)`). -/
theorem boson4_opt2_even_zn_overestimates_retention
    (k q e : Nat) (hk : 1 ≤ k) (hq : 0 < q) (he : 0 < e) (hle : 2 * e ≤ q) :
    retentionPow q e (2 * k) < foldedRetentionPow q e (2 * k) ∧
    (q - 2 * e) ^ (2 * k) < q ^ (2 * k) := by
  have h2e_pos : 0 < 2 * e := by omega
  have hlt_base : q - 2 * e < q := Nat.sub_lt hq h2e_pos
  have h2k : 1 ≤ 2 * k := by omega
  have _ := hle
  have hpow : (q - 2 * e) ^ (2 * k) < q ^ (2 * k) :=
    pow_lt_pow_left_of_lt hlt_base h2k
  refine ⟨?_, hpow⟩
  unfold retentionPow
  rw [foldedRetentionPow_even]
  exact hpow

/-- Odd-power companion to `NC-LEAN-W11B-01`: for every `2k + 1` (`k ≥ 1`) in the
    sub-depolarizing regime `0 < e` and `2e < q`, folding `Z^(2k+1) ↦ Z` strictly
    overestimates physical Markovian retention. -/
theorem boson4_opt2_odd_zn_overestimates_retention
    (k q e : Nat) (hk : 1 ≤ k) (he : 0 < e) (hlt : 2 * e < q) :
    retentionPow q e (2 * k + 1) < foldedRetentionPow q e (2 * k + 1) := by
  have hmod : (2 * k + 1) % 2 = 1 := by omega
  have hsub : 2 * k + 1 - 1 = 2 * k := by omega
  have hr_pos : 0 < q - 2 * e := by omega
  have hr_lt : q - 2 * e < q := by omega
  have h2k : 1 ≤ 2 * k := by omega
  have hpow : (q - 2 * e) ^ (2 * k) < q ^ (2 * k) :=
    pow_lt_pow_left_of_lt hr_lt h2k
  unfold retentionPow foldedRetentionPow
  rw [hmod, hsub, Nat.pow_one]
  have hlhs : (q - 2 * e) ^ (2 * k + 1) = (q - 2 * e) * ((q - 2 * e) ^ (2 * k)) := by
    rw [Nat.pow_succ, Nat.mul_comm]
  rw [hlhs]
  exact Nat.mul_lt_mul_of_pos_left hpow hr_pos

/-- Concrete Boson-4 `n̄ = 4` hardware calibration witness (`q = 10000`, `e = 691`
    corresponding to `6.91%` per-gate error in Wave 9 `T9`, `2k = 6` for `Z^6`):
    physical retention `(10000 - 2·691)^6 = 8618^6` (`~40.97%`) is strictly below
    folded `optLevel = 2` retention `10000^6` (`100%`). -/
theorem boson4_nbar4_z6_witness :
    (10000 - 2 * 691) ^ 6 < 10000 ^ 6 ∧
    retentionPow 10000 691 6 < foldedRetentionPow 10000 691 6 ∧
    retentionPow 10000 691 6 = 409674505828785750121024 ∧
    foldedRetentionPow 10000 691 6 = 1000000000000000000000000 := by
  refine ⟨by decide, by decide, rfl, rfl⟩

end CatCircuits.QuantumHoareResourceCalculus
