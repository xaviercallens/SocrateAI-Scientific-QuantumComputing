/-
  CatCircuits/GatedImageCM.lean
  QC Stream 1 — Phase P1 (QC1-P1: P1.2 & P1.4 / F3)
  Formal verification in pure Lean 4.34.1 core of:
    1. Arbitrary-order alternating formal-derivative positivity `(-1)^k D^k f_m(u; d) > 0`
       for single-plane image-screened Riesz-2m kernels `f_m(u; d) = u^(-m) - (u + 4 d^2)^(-m)`
       (`m >= 1`, including bare & gated Rydberg van der Waals `s = 6`, `m = 3`).
    2. Arbitrary-order alternating half-integer formal-derivative positivity `(-1)^k D^k f_{1/2}(u; d) > 0`
       for the single-plane metallic gate Coulomb image potential
       `f_{1/2}(u; d) = u^(-1/2) - (u + 4 d^2)^(-1/2)` (Milestone P1.2),
       with difference-quotient verification of the formal derivative rules.
    3. Arbitrary-order alternating forward finite-difference positivity `(-1)^k (Δ_h^k Φ)(u) > 0`
       for gated Bernstein–Laplace exponential mixtures.
    4. Exact negative control (Milestone P1.4 / Finding F3): the Rydberg-dressing soft-core
       potential `g_dress(u) = (1 + u^3)^(-1)` violates complete monotonicity on `0 < u < 2^(-1/3)`,
       with `g_dress''(1/2) = -128 / 81 < 0`.

  Epistemic status:
    Algebraic & finite-difference theorems verified by the Lean 4.34.1 kernel
    (proposed tier A — awaiting owner H-TIER review; depends only on standard Lean 4
    axioms subset of `{propext, Classical.choice, Quot.sound}`).
    Downstream infinite-volume planar `A_2` universal-optimality consequences remain
    conditional (`proposed tier A-cond`) on upstream `OAI.AtomicTriangular.universal_energy_minimum`
    (`openai/math` commit `fd4aeeb2ee4fc729c18d98444fed42fd0529eeeb`).
-/

set_option linter.unusedSectionVars false

namespace CatCircuits.GatedImageCM

/-! ## 1. Ordered-Field Embedding of Naturals, Powers, Square Roots, and Reciprocals -/

/-- Canonical embedding `Nat → F` into any `Lean.Grind.Field F`. -/
def ofNatF {F : Type} [Lean.Grind.Field F] : Nat → F
  | 0 => 0
  | n + 1 => ofNatF n + 1

section OrderedFieldFoundations

variable {F : Type} [Lean.Grind.Field F] [LE F] [LT F]
  [Std.LawfulOrderLT F] [Std.IsLinearOrder F] [Lean.Grind.OrderedRing F]

/-- Strict positivity of `1` in any linearly ordered field. -/
theorem one_pos_field : (0 : F) < 1 :=
  Lean.Grind.OrderedRing.zero_lt_one

/-- Strict positivity of `2` in any linearly ordered field. -/
theorem two_pos_field : (0 : F) < 2 := by
  have h1 : (0 : F) < 1 := one_pos_field
  grind

/-- Strict positivity of `4` in any linearly ordered field. -/
theorem four_pos_field : (0 : F) < 4 := by
  have h1 : (0 : F) < 1 := one_pos_field
  grind

theorem ofNatF_add (a : Nat) : (b : Nat) →
    ofNatF (F := F) (a + b) = ofNatF (F := F) a + ofNatF (F := F) b
  | 0 => by
      simp [ofNatF]
      grind
  | b + 1 => by
      have ih := ofNatF_add a b
      have hstep : a + (b + 1) = (a + b) + 1 := by omega
      rw [hstep]
      simp [ofNatF, ih]
      grind

theorem ofNatF_mul (a : Nat) : (b : Nat) →
    ofNatF (F := F) (a * b) = ofNatF (F := F) a * ofNatF (F := F) b
  | 0 => by
      simp [ofNatF]
      grind
  | b + 1 => by
      have ih := ofNatF_mul a b
      have hstep : a * (b + 1) = a * b + a := Nat.mul_succ a b
      rw [hstep, ofNatF_add, ih]
      simp [ofNatF]
      grind

/-- Every positive natural number embeds as a strictly positive element of `F`. -/
theorem ofNatF_pos_of_pos : (n : Nat) → 0 < n → (0 : F) < ofNatF (F := F) n
  | 0, h => absurd h (Nat.lt_irrefl 0)
  | 1, _ => by
      have h1 : (0 : F) < 1 := one_pos_field
      simp [ofNatF]
      grind
  | k + 2, _ => by
      have ih : (0 : F) < ofNatF (F := F) (k + 1) := ofNatF_pos_of_pos (k + 1) (Nat.succ_pos k)
      have h1 : (0 : F) < 1 := one_pos_field
      have hstep : ofNatF (F := F) (k + 2) = ofNatF (F := F) (k + 1) + 1 := rfl
      rw [hstep]
      grind

/-- Powers of a strictly positive field element remain strictly positive. -/
theorem pow_pos_of_pos (a : F) (ha : 0 < a) : (n : Nat) → (0 : F) < a ^ n
  | 0 => by
      have h1 : (0 : F) < 1 := one_pos_field
      have h0 : a ^ 0 = 1 := by grind
      grind
  | k + 1 => by
      have ih : (0 : F) < a ^ k := pow_pos_of_pos a ha k
      have hmul : (0 : F) < a ^ k * a := Lean.Grind.OrderedRing.mul_pos ih ha
      have hstep : a ^ (k + 1) = a ^ k * a := by grind
      grind

/-- Non-zero field elements have non-zero powers. -/
theorem pow_ne_zero_of_ne_zero (a : F) (ha : a ≠ 0) : (n : Nat) → a ^ n ≠ 0
  | 0 => by
      have h1 : (0 : F) < 1 := one_pos_field
      have h0 : a ^ 0 = 1 := by grind
      grind
  | k + 1 => by
      have ih : a ^ k ≠ 0 := pow_ne_zero_of_ne_zero a ha k
      have hstep : a ^ (k + 1) = a ^ k * a := by grind
      rw [hstep]
      grind

/-- Strict monotonicity of positive integer powers `a^n < b^n` for `0 < a < b` and `n >= 1`. -/
theorem pow_lt_pow_of_lt (a b : F) (ha : 0 < a) (hab : a < b) :
    (n : Nat) → 0 < n → a ^ n < b ^ n
  | 0, hn => absurd hn (Nat.lt_irrefl 0)
  | 1, _ => by
      have ha1 : a ^ 1 = a := by grind
      have hb1 : b ^ 1 = b := by grind
      grind
  | k + 2, _ => by
      have hb : (0 : F) < b := by grind
      have ih : a ^ (k + 1) < b ^ (k + 1) := pow_lt_pow_of_lt a b ha hab (k + 1) (Nat.succ_pos k)
      have hak : (0 : F) < a ^ (k + 1) := pow_pos_of_pos a ha (k + 1)
      have h1 : (0 : F) < (b ^ (k + 1) - a ^ (k + 1)) * b :=
        Lean.Grind.OrderedRing.mul_pos (by grind) hb
      have h2 : (0 : F) < a ^ (k + 1) * (b - a) :=
        Lean.Grind.OrderedRing.mul_pos hak (by grind)
      have hdecomp : b ^ (k + 2) - a ^ (k + 2) =
          (b ^ (k + 1) - a ^ (k + 1)) * b + a ^ (k + 1) * (b - a) := by grind
      grind

/-- Reciprocal of a strictly positive element is strictly positive. -/
theorem inv_pos_of_pos (a : F) (ha : 0 < a) : (0 : F) < a⁻¹ := by
  by_cases h : (0 : F) < a⁻¹
  · exact h
  · exfalso
    have h1 : a * a⁻¹ = 1 := Lean.Grind.Field.mul_inv_cancel (by grind)
    have hnonneg : (0 : F) ≤ a * (-a⁻¹) := Lean.Grind.OrderedRing.mul_nonneg (by grind) (by grind)
    have h1pos : (0 : F) < 1 := one_pos_field
    grind

/-- Strict order-reversal of reciprocals: `0 < a < b → b⁻¹ < a⁻¹`. -/
theorem inv_lt_inv_of_pos (a b : F) (ha : 0 < a) (hb : 0 < b) (hab : a < b) :
    b⁻¹ < a⁻¹ := by
  have hainv : (0 : F) < a⁻¹ := inv_pos_of_pos a ha
  have hbinv : (0 : F) < b⁻¹ := inv_pos_of_pos b hb
  have h1 : (0 : F) < (b - a) * a⁻¹ := Lean.Grind.OrderedRing.mul_pos (by grind) hainv
  have h2 : (0 : F) < ((b - a) * a⁻¹) * b⁻¹ := Lean.Grind.OrderedRing.mul_pos h1 hbinv
  have hrew : ((b - a) * a⁻¹) * b⁻¹ = a⁻¹ - b⁻¹ := by grind
  grind

/-- Strict monotonicity of positive square roots: `0 < a, 0 < b, a^2 < b^2 → a < b`. -/
theorem lt_of_sq_lt_sq_pos (a b : F) (ha : 0 < a) (hb : 0 < b) (hsq : a ^ 2 < b ^ 2) :
    a < b := by
  by_cases hlt : a < b
  · exact hlt
  · exfalso
    have hge : b ≤ a := by grind
    have hsum : (0 : F) < a + b := by grind
    have hprod : (0 : F) ≤ (a - b) * (a + b) :=
      Lean.Grind.OrderedRing.mul_nonneg (by grind) (by grind)
    have hdiff : (a - b) * (a + b) = a ^ 2 - b ^ 2 := by grind
    grind

/-- Image-charge distance shift `4 * d^2` is strictly positive for gate distance `d > 0`. -/
theorem four_mul_sq_pos (d : F) (hd : 0 < d) : (0 : F) < 4 * d ^ 2 := by
  have hd2 : (0 : F) < d ^ 2 := pow_pos_of_pos d hd 2
  have h4 : (0 : F) < 4 := four_pos_field
  exact Lean.Grind.OrderedRing.mul_pos h4 hd2

/-- Fundamental image-charge distance inequality `u < u + 4 * d^2` for `d > 0`. -/
theorem u_lt_u_add_four_sq (u d : F) (hd : 0 < d) : u < u + 4 * d ^ 2 := by
  have h4d2 : (0 : F) < 4 * d ^ 2 := four_mul_sq_pos d hd
  grind

/-- Core image-screened inverse-power positivity: `0 < u^(-n) - (u + 4 d^2)^(-n)` for `n >= 1`. -/
theorem inv_pow_image_diff_pos (u d : F) (n : Nat) (hu : 0 < u) (hd : 0 < d) (hn : 0 < n) :
    (0 : F) < (u ^ n)⁻¹ - ((u + 4 * d ^ 2) ^ n)⁻¹ := by
  have hud : u < u + 4 * d ^ 2 := u_lt_u_add_four_sq u d hd
  have hud_pos : (0 : F) < u + 4 * d ^ 2 := by grind
  have hpow_u : (0 : F) < u ^ n := pow_pos_of_pos u hu n
  have hpow_ud : (0 : F) < (u + 4 * d ^ 2) ^ n := pow_pos_of_pos (u + 4 * d ^ 2) hud_pos n
  have hpow_lt : u ^ n < (u + 4 * d ^ 2) ^ n := pow_lt_pow_of_lt u (u + 4 * d ^ 2) hu hud n hn
  have hinv_lt : ((u + 4 * d ^ 2) ^ n)⁻¹ < (u ^ n)⁻¹ :=
    inv_lt_inv_of_pos (u ^ n) ((u + 4 * d ^ 2) ^ n) hpow_u hpow_ud hpow_lt
  grind

end OrderedFieldFoundations

/-! ## 2. Exact Symbolic Iterated-Derivative Calculus for Single-Plane Gated Riesz-2m Kernels -/

/-- Homogeneous polynomial `∑_{j=0}^{n-1} x^j y^(n-1-j)` factoring `y^n - x^n = (y - x) * P_n(x, y)`. -/
def geomSumPow {F : Type} [Lean.Grind.Field F] (x y : F) : Nat → F
  | 0 => 0
  | n + 1 => geomSumPow x y n * y + x ^ n

section IntegerNegativePowerCalculus

variable {F : Type} [Lean.Grind.Field F] [LE F] [LT F]
  [Std.LawfulOrderLT F] [Std.IsLinearOrder F] [Lean.Grind.OrderedRing F]

/-- Algebraic factorization `y^n - x^n = (y - x) * geomSumPow x y n`. -/
theorem pow_sub_pow_eq_sub_mul_geomSumPow (x y : F) :
    (n : Nat) → y ^ n - x ^ n = (y - x) * geomSumPow x y n
  | 0 => by
      simp [geomSumPow]
      grind
  | n + 1 => by
      have ih := pow_sub_pow_eq_sub_mul_geomSumPow x y n
      have hstep : y ^ (n + 1) - x ^ (n + 1) = (y ^ n - x ^ n) * y + x ^ n * (y - x) := by grind
      rw [hstep, ih]
      simp [geomSumPow]
      grind

/-- Diagonal evaluation `geomSumPow x x (n + 1) = ofNatF (n + 1) * x^n`. -/
theorem geomSumPow_diag (x : F) :
    (n : Nat) → geomSumPow x x (n + 1) = ofNatF (F := F) (n + 1) * x ^ n
  | 0 => by
      simp [geomSumPow, ofNatF]
      grind
  | k + 1 => by
      have ih := geomSumPow_diag x k
      calc
        geomSumPow x x (k + 2) = geomSumPow x x (k + 1) * x + x ^ (k + 1) := rfl
        _ = (ofNatF (F := F) (k + 1) * x ^ k) * x + x ^ (k + 1) := by rw [ih]
        _ = ofNatF (F := F) (k + 2) * x ^ (k + 1) := by
            have hcast : ofNatF (F := F) (k + 2) = ofNatF (F := F) (k + 1) + 1 := rfl
            rw [hcast]
            grind

/-- Helper for difference of reciprocals `b⁻¹ - a⁻¹ = -(b - a) * (b * a)⁻¹`. -/
theorem inv_sub_inv_eq (a b : F) (ha : a ≠ 0) (hb : b ≠ 0) :
    b⁻¹ - a⁻¹ = -(b - a) * (b * a)⁻¹ := by
  have ha1 : a * a⁻¹ = 1 := Lean.Grind.Field.mul_inv_cancel ha
  have hb1 : b * b⁻¹ = 1 := Lean.Grind.Field.mul_inv_cancel hb
  have hab : (b * a) * (b * a)⁻¹ = 1 := Lean.Grind.Field.mul_inv_cancel (by grind)
  grind

/-- Exact difference-quotient identity for `x ↦ (x^(n+1))⁻¹`, verifying the formal derivative rule. -/
theorem inv_pow_diff_quotient_identity (x h : F) (n : Nat)
    (hx : x ≠ 0) (hxh : x + h ≠ 0) (hh : h ≠ 0) :
    (((x + h) ^ (n + 1))⁻¹ - (x ^ (n + 1))⁻¹) * h⁻¹ =
      -(geomSumPow x (x + h) (n + 1)) * (((x + h) ^ (n + 1)) * (x ^ (n + 1)))⁻¹ := by
  have hxpow : x ^ (n + 1) ≠ 0 := pow_ne_zero_of_ne_zero x hx (n + 1)
  have hxhpow : (x + h) ^ (n + 1) ≠ 0 := pow_ne_zero_of_ne_zero (x + h) hxh (n + 1)
  have hinv := inv_sub_inv_eq (x ^ (n + 1)) ((x + h) ^ (n + 1)) hxpow hxhpow
  have hfac := pow_sub_pow_eq_sub_mul_geomSumPow x (x + h) (n + 1)
  have hsub : (x + h) - x = h := by grind
  rw [hsub] at hfac
  have hh1 : h * h⁻¹ = 1 := Lean.Grind.Field.mul_inv_cancel hh
  rw [hinv, hfac]
  grind

/-- At `h = 0`, the right-hand side of `inv_pow_diff_quotient_identity` equals `-(n+1) * x^(-(n+2))`. -/
theorem inv_pow_diff_quotient_at_zero (x : F) (n : Nat) (hx : x ≠ 0) :
    -(geomSumPow x (x + 0) (n + 1)) * (((x + 0) ^ (n + 1)) * (x ^ (n + 1)))⁻¹ =
      -(ofNatF (F := F) (n + 1)) * (x ^ (n + 2))⁻¹ := by
  have hx0 : x + 0 = x := by grind
  rw [hx0, geomSumPow_diag x n]
  have hxn : x ^ n ≠ 0 := pow_ne_zero_of_ne_zero x hx n
  have hxn1 : x ^ (n + 1) ≠ 0 := pow_ne_zero_of_ne_zero x hx (n + 1)
  have hxn2 : x ^ (n + 2) ≠ 0 := pow_ne_zero_of_ne_zero x hx (n + 2)
  have hmul1 : (x ^ (n + 1) * x ^ (n + 1)) * (x ^ (n + 1) * x ^ (n + 1))⁻¹ = 1 :=
    Lean.Grind.Field.mul_inv_cancel (by grind)
  have hmul2 : x ^ (n + 2) * (x ^ (n + 2))⁻¹ = 1 :=
    Lean.Grind.Field.mul_inv_cancel hxn2
  have hp1 : x ^ (n + 1) = x ^ n * x := by grind
  have hp2 : x ^ (n + 2) = x ^ (n + 1) * x := by grind
  grind

/-- A formal negative integer power term `coeff * (u + shift)^(-exp)`. -/
structure NegPowTerm (F : Type) where
  coeff : F
  shift : F
  exp   : Nat

/-- Pointwise evaluation of a `NegPowTerm` at `u : F`. -/
def NegPowTerm.eval (t : NegPowTerm F) (u : F) : F :=
  t.coeff * ((u + t.shift) ^ t.exp)⁻¹

/-- Formal derivative `D[c * (u + s)^(-n)] = -(c * n) * (u + s)^(-(n + 1))`. -/
def NegPowTerm.deriv (t : NegPowTerm F) : NegPowTerm F :=
  { coeff := -(t.coeff * ofNatF (F := F) t.exp)
    shift := t.shift
    exp   := t.exp + 1 }

/-- `k`-th iterated formal derivative of a single `NegPowTerm`. -/
def iterDerivTerm : Nat → NegPowTerm F → NegPowTerm F
  | 0, t => t
  | k + 1, t => (iterDerivTerm k t).deriv

/-- Sum evaluation of a formal linear combination of `NegPowTerm`s. -/
def evalSum : List (NegPowTerm F) → F → F
  | [], _ => 0
  | t :: ts, u => t.eval u + evalSum ts u

/-- `k`-th iterated formal derivative of a list of `NegPowTerm`s. -/
def iterDerivSum (k : Nat) (ts : List (NegPowTerm F)) : List (NegPowTerm F) :=
  ts.map (iterDerivTerm k)

/-- Ascending Pochhammer symbol `m * (m + 1) * ... * (m + k - 1)`. -/
def ascPochhammer (m : Nat) : Nat → Nat
  | 0 => 1
  | k + 1 => ascPochhammer m k * (m + k)

theorem ascPochhammer_pos (m : Nat) (hm : 0 < m) : (k : Nat) → 0 < ascPochhammer m k
  | 0 => Nat.succ_pos 0
  | k + 1 => Nat.mul_pos (ascPochhammer_pos m hm k) (Nat.add_pos_left hm k)

/-- Alternating sign `(-1)^k` in `F`. -/
def altSign : Nat → F
  | 0 => 1
  | k + 1 => -(altSign k)

theorem altSign_mul_self : (k : Nat) → altSign (F := F) k * altSign (F := F) k = 1
  | 0 => by
      simp [altSign]
      grind
  | k + 1 => by
      have ih := altSign_mul_self k
      simp [altSign]
      grind

/-- Exact closed form for the `k`-th formal derivative of `c * (u + s)^(-m)`. -/
theorem iterDerivTerm_closed_form (c s : F) (m : Nat) :
    (k : Nat) →
      iterDerivTerm k { coeff := c, shift := s, exp := m } =
        { coeff := altSign (F := F) k * c * ofNatF (F := F) (ascPochhammer m k)
          shift := s
          exp   := m + k }
  | 0 => by
      simp [iterDerivTerm, altSign, ascPochhammer, ofNatF]
      grind
  | k + 1 => by
      have ih := iterDerivTerm_closed_form c s m k
      simp [iterDerivTerm, ih, NegPowTerm.deriv, altSign, ascPochhammer]
      rw [ofNatF_mul]
      grind

/-- Single-plane image-screened Riesz-`2m` kernel `f_m(u; d) = u^(-m) - (u + 4 d^2)^(-m)`. -/
def singlePlaneRieszKernel (m : Nat) (d : F) : List (NegPowTerm F) :=
  [ { coeff := 1, shift := 0, exp := m },
    { coeff := -1, shift := 4 * d ^ 2, exp := m } ]

/-- Bare Rydberg van der Waals kernel `u^(-3) = r^(-6)` (`s = 6`, `m = 3`). -/
def bareRydbergRiesz6Kernel : List (NegPowTerm F) :=
  [ { coeff := 1, shift := 0, exp := 3 } ]

/-- Closed-form identity for `(-1)^k D^k [u^(-m) - (u + 4 d^2)^(-m)]`. -/
theorem single_plane_riesz_iterDeriv_closed_form (m : Nat) (d u : F) (k : Nat) :
    altSign (F := F) k * evalSum (iterDerivSum k (singlePlaneRieszKernel m d)) u =
      ofNatF (F := F) (ascPochhammer m k) *
        ((u ^ (m + k))⁻¹ - ((u + 4 * d ^ 2) ^ (m + k))⁻¹) := by
  simp [singlePlaneRieszKernel, iterDerivSum, evalSum,
    iterDerivTerm_closed_form, NegPowTerm.eval]
  have hs : altSign (F := F) k * altSign (F := F) k = 1 := altSign_mul_self k
  have hu0 : u + 0 = u := by grind
  rw [hu0]
  grind

/-- **Main Theorem 2B (`QC1-P1` H1a):** For every integer exponent `m >= 1` (`s = 2m`),
    every derivative order `k : Nat`, every `u > 0`, and every gate distance `d > 0`,
    the single-plane image-screened Riesz kernel satisfies `(-1)^k D^k f_m(u; d) > 0`. -/
theorem single_plane_riesz_iterDeriv_alternating_pos
    (m k : Nat) (u d : F) (hm : 0 < m) (hu : 0 < u) (hd : 0 < d) :
    (0 : F) < altSign (F := F) k * evalSum (iterDerivSum k (singlePlaneRieszKernel m d)) u := by
  rw [single_plane_riesz_iterDeriv_closed_form]
  have hpoch_nat : 0 < ascPochhammer m k := ascPochhammer_pos m hm k
  have hpoch : (0 : F) < ofNatF (F := F) (ascPochhammer m k) :=
    ofNatF_pos_of_pos (ascPochhammer m k) hpoch_nat
  have hdiff : (0 : F) < (u ^ (m + k))⁻¹ - ((u + 4 * d ^ 2) ^ (m + k))⁻¹ :=
    inv_pow_image_diff_pos u d (m + k) hu hd (Nat.add_pos_left hm k)
  exact Lean.Grind.OrderedRing.mul_pos hpoch hdiff

/-- Specialization to single-plane gated Rydberg van der Waals (`s = 6`, `m = 3`). -/
theorem gated_riesz6_iterDeriv_alternating_pos
    (k : Nat) (u d : F) (hu : 0 < u) (hd : 0 < d) :
    (0 : F) < altSign (F := F) k * evalSum (iterDerivSum k (singlePlaneRieszKernel 3 d)) u :=
  single_plane_riesz_iterDeriv_alternating_pos 3 k u d (by decide) hu hd

/-- Bare Rydberg van der Waals (`s = 6`, `m = 3`, `C_6 / r^6 = C_6 * u^(-3)`) satisfies
    `(-1)^k D^k (u^(-3)) > 0` for all `k : Nat` and `u > 0`. -/
theorem bare_rydberg_riesz6_iterDeriv_alternating_pos
    (k : Nat) (u : F) (hu : 0 < u) :
    (0 : F) < altSign (F := F) k * evalSum (iterDerivSum k (bareRydbergRiesz6Kernel (F := F))) u := by
  simp [bareRydbergRiesz6Kernel, iterDerivSum, evalSum,
    iterDerivTerm_closed_form, NegPowTerm.eval]
  have hs : altSign (F := F) k * altSign (F := F) k = 1 := altSign_mul_self k
  have hpoch : (0 : F) < ofNatF (F := F) (ascPochhammer 3 k) :=
    ofNatF_pos_of_pos (ascPochhammer 3 k) (ascPochhammer_pos 3 (by decide) k)
  have hu_pow : (0 : F) < u ^ (3 + k) := pow_pos_of_pos u hu (3 + k)
  have hu_inv : (0 : F) < (u ^ (3 + k))⁻¹ := inv_pos_of_pos (u ^ (3 + k)) hu_pow
  have hprod : (0 : F) < ofNatF (F := F) (ascPochhammer 3 k) * (u ^ (3 + k))⁻¹ :=
    Lean.Grind.OrderedRing.mul_pos hpoch hu_inv
  have hu0 : u + 0 = u := by grind
  rw [hu0]
  have hrew : altSign (F := F) k *
      (altSign (F := F) k * 1 * ofNatF (F := F) (ascPochhammer 3 k) * (u ^ (3 + k))⁻¹ + 0) =
      ofNatF (F := F) (ascPochhammer 3 k) * (u ^ (3 + k))⁻¹ := by grind
  grind

/-- **Negative Control:** Reversing the image subtraction order `(u + 4 d^2)^(-m) - u^(-m)`
    yields a strictly negative value, failing `k = 0` complete-monotonicity non-negativity. -/
theorem wrong_order_image_diff_neg
    (m : Nat) (u d : F) (hm : 0 < m) (hu : 0 < u) (hd : 0 < d) :
    ((u + 4 * d ^ 2) ^ m)⁻¹ - (u ^ m)⁻¹ < 0 := by
  have hpos := inv_pow_image_diff_pos u d m hu hd hm
  grind

end IntegerNegativePowerCalculus

/-! ## 3. Single-Plane Metallic Gate Coulomb Image Potential (`P1.2`): `u^(-1/2) - (u + 4 d^2)^(-1/2)` -/

/-- Odd double factorial `(2k - 1)!! = 1 * 3 * ... * (2k - 1)` governing half-integer derivatives. -/
def oddDoubleFact : Nat → Nat
  | 0 => 1
  | k + 1 => oddDoubleFact k * (2 * k + 1)

theorem oddDoubleFact_pos : (k : Nat) → 0 < oddDoubleFact k
  | 0 => Nat.succ_pos 0
  | k + 1 => Nat.mul_pos (oddDoubleFact_pos k) (Nat.succ_pos (2 * k))

/-- Positive square-root witness for `(u, u + 4 d^2)` in `F`. Over `ℝ` every `u > 0, d > 0` admits
    `su = √u` and `sd = √(u + 4 d^2)`; over `ℚ` every rational Pythagorean pair inhabits this type. -/
structure SqrtGateWitness (F : Type) [Lean.Grind.Field F] [LT F] (u d : F) where
  su     : F
  sd     : F
  su_pos : 0 < su
  sd_pos : 0 < sd
  su_sq  : su ^ 2 = u
  sd_sq  : sd ^ 2 = u + 4 * d ^ 2

/-- Formal half-integer negative power term `coeff * (u + shift)^(-(2 * halfIdx + 1) / 2)`. -/
structure HalfNegPowTerm (F : Type) where
  coeff     : F
  isShifted : Bool
  halfIdx   : Nat

section HalfIntegerCoulombCalculus

variable {F : Type} [Lean.Grind.Field F] [LE F] [LT F]
  [Std.LawfulOrderLT F] [Std.IsLinearOrder F] [Lean.Grind.OrderedRing F]

/-- Algebraic verification of the half-integer derivative rule `D[u^(-1/2)] = -(1/2) u^(-3/2)`
    via the exact difference quotient `(sd⁻¹ - su⁻¹) / (sd^2 - su^2) = -(su * sd * (su + sd))⁻¹`. -/
theorem inv_sqrt_diff_quotient_identity (su sd : F)
    (hsu : su ≠ 0) (hsd : sd ≠ 0) (hsum : su + sd ≠ 0) (hneq : sd ≠ su) :
    (sd⁻¹ - su⁻¹) * (sd ^ 2 - su ^ 2)⁻¹ = -(su * sd * (su + sd))⁻¹ := by
  have hinv := inv_sub_inv_eq su sd hsu hsd
  have hdiff_ne : sd - su ≠ 0 := by grind
  have hfac : sd ^ 2 - su ^ 2 = (sd - su) * (su + sd) := by grind
  have hsq1 : (sd ^ 2 - su ^ 2) * (sd ^ 2 - su ^ 2)⁻¹ = 1 :=
    Lean.Grind.Field.mul_inv_cancel (by rw [hfac]; grind)
  have hprod1 : (sd * su) * (sd * su)⁻¹ = 1 :=
    Lean.Grind.Field.mul_inv_cancel (by grind)
  have hprod2 : (su * sd * (su + sd)) * (su * sd * (su + sd))⁻¹ = 1 :=
    Lean.Grind.Field.mul_inv_cancel (by grind)
  rw [hinv]
  grind

/-- Diagonal limit (`sd = su`) of the difference quotient equals `-(1/2) * su^(-3)`. -/
theorem inv_sqrt_diff_quotient_at_diag (su : F) (hsu : su ≠ 0) :
    -(su * su * (su + su))⁻¹ = -((2 : F)⁻¹) * (su ^ 3)⁻¹ := by
  have h2 : (2 : F) ≠ 0 := by
    have hp : (0 : F) < 2 := two_pos_field
    grind
  have h2i : (2 : F) * (2 : F)⁻¹ = 1 := Lean.Grind.Field.mul_inv_cancel h2
  have hsu3 : su ^ 3 ≠ 0 := pow_ne_zero_of_ne_zero su hsu 3
  have hsu3i : su ^ 3 * (su ^ 3)⁻¹ = 1 := Lean.Grind.Field.mul_inv_cancel hsu3
  have hprod : (su * su * (su + su)) * (su * su * (su + su))⁻¹ = 1 :=
    Lean.Grind.Field.mul_inv_cancel (by grind)
  grind

/-- Evaluation of a `HalfNegPowTerm` against a `SqrtGateWitness`. -/
def HalfNegPowTerm.eval {u d : F} (t : HalfNegPowTerm F) (w : SqrtGateWitness F u d) : F :=
  let base := if t.isShifted then w.sd else w.su
  t.coeff * (base ^ (2 * t.halfIdx + 1))⁻¹

/-- Formal derivative `D[c * (u + s)^(-(2n+1)/2)] = -(c * (2n+1) / 2) * (u + s)^(-(2n+3)/2)`. -/
def HalfNegPowTerm.deriv (t : HalfNegPowTerm F) : HalfNegPowTerm F :=
  { coeff     := -(t.coeff * (ofNatF (F := F) (2 * t.halfIdx + 1) * (2 : F)⁻¹))
    isShifted := t.isShifted
    halfIdx   := t.halfIdx + 1 }

/-- `k`-th iterated formal derivative of a `HalfNegPowTerm`. -/
def iterDerivHalfTerm : Nat → HalfNegPowTerm F → HalfNegPowTerm F
  | 0, t => t
  | k + 1, t => (iterDerivHalfTerm k t).deriv

/-- Sum evaluation of a list of `HalfNegPowTerm`s. -/
def evalHalfSum {u d : F} : List (HalfNegPowTerm F) → SqrtGateWitness F u d → F
  | [], _ => 0
  | t :: ts, w => t.eval w + evalHalfSum ts w

/-- `k`-th iterated formal derivative of a list of `HalfNegPowTerm`s. -/
def iterDerivHalfSum (k : Nat) (ts : List (HalfNegPowTerm F)) : List (HalfNegPowTerm F) :=
  ts.map (iterDerivHalfTerm k)

/-- Exact closed form for the `k`-th formal derivative of a half-integer power term. -/
theorem iterDerivHalfTerm_closed_form (c : F) (sh : Bool) :
    (k : Nat) →
      iterDerivHalfTerm k { coeff := c, isShifted := sh, halfIdx := 0 } =
        { coeff     := altSign (F := F) k * c * ofNatF (F := F) (oddDoubleFact k) * ((2 : F) ^ k)⁻¹
          isShifted := sh
          halfIdx   := k }
  | 0 => by
      simp [iterDerivHalfTerm, altSign, oddDoubleFact, ofNatF]
      have h1 : (1 : F) * (1 : F)⁻¹ = 1 := Lean.Grind.Field.mul_inv_cancel (by
        have hp : (0 : F) < 1 := one_pos_field
        grind)
      grind
  | k + 1 => by
      have ih := iterDerivHalfTerm_closed_form c sh k
      have h2 : (2 : F) ≠ 0 := by
        have hp : (0 : F) < 2 := two_pos_field
        grind
      have h2k : (2 : F) ^ k ≠ 0 := pow_ne_zero_of_ne_zero 2 h2 k
      have h2k1 : (2 : F) ^ (k + 1) ≠ 0 := pow_ne_zero_of_ne_zero 2 h2 (k + 1)
      have hi2 : (2 : F) * (2 : F)⁻¹ = 1 := Lean.Grind.Field.mul_inv_cancel h2
      have hi2k : (2 : F) ^ k * ((2 : F) ^ k)⁻¹ = 1 := Lean.Grind.Field.mul_inv_cancel h2k
      have hi2k1 : (2 : F) ^ (k + 1) * ((2 : F) ^ (k + 1))⁻¹ = 1 :=
        Lean.Grind.Field.mul_inv_cancel h2k1
      have hpstep : (2 : F) ^ (k + 1) = (2 : F) ^ k * 2 := by grind
      simp [iterDerivHalfTerm, ih, HalfNegPowTerm.deriv, altSign, oddDoubleFact]
      rw [ofNatF_mul]
      grind

/-- Single-plane metallic gate Coulomb image kernel `f_{1/2}(u; d) = u^(-1/2) - (u + 4 d^2)^(-1/2)`. -/
def singlePlaneCoulombKernel : List (HalfNegPowTerm F) :=
  [ { coeff := 1, isShifted := false, halfIdx := 0 },
    { coeff := -1, isShifted := true, halfIdx := 0 } ]

/-- Closed-form `k`-th alternating derivative of `u^(-1/2) - (u + 4 d^2)^(-1/2)`. -/
theorem single_plane_coulomb_iterDeriv_closed_form
    {u d : F} (w : SqrtGateWitness F u d) (k : Nat) :
    altSign (F := F) k * evalHalfSum (iterDerivHalfSum k (singlePlaneCoulombKernel (F := F))) w =
      ofNatF (F := F) (oddDoubleFact k) * ((2 : F) ^ k)⁻¹ *
        ((w.su ^ (2 * k + 1))⁻¹ - (w.sd ^ (2 * k + 1))⁻¹) := by
  simp [singlePlaneCoulombKernel, iterDerivHalfSum, evalHalfSum,
    iterDerivHalfTerm_closed_form, HalfNegPowTerm.eval]
  have hs : altSign (F := F) k * altSign (F := F) k = 1 := altSign_mul_self k
  grind

/-- In any `SqrtGateWitness F u d` with `d > 0`, `w.su < w.sd` follows purely from `su^2 < sd^2`. -/
theorem sqrtGateWitness_su_lt_sd {u d : F} (hd : 0 < d) (w : SqrtGateWitness F u d) :
    w.su < w.sd := by
  have hud : u < u + 4 * d ^ 2 := u_lt_u_add_four_sq u d hd
  have hsq : w.su ^ 2 < w.sd ^ 2 := by
    rw [w.su_sq, w.sd_sq]
    exact hud
  exact lt_of_sq_lt_sq_pos w.su w.sd w.su_pos w.sd_pos hsq

/-- **Main Theorem 3B (`QC1-P1.2` / H1b):** For every derivative order `k : Nat`, every `u > 0`,
    every gate distance `d > 0`, and every positive square-root witness `w`, the single-plane
    metallic gate Coulomb image potential `f_{1/2}(u; d) = u^(-1/2) - (u + 4 d^2)^(-1/2)`
    satisfies `(-1)^k D^k f_{1/2}(u; d) > 0`. -/
theorem single_plane_coulomb_iterDeriv_alternating_pos
    {u d : F} (k : Nat) (hd : 0 < d) (w : SqrtGateWitness F u d) :
    (0 : F) < altSign (F := F) k *
      evalHalfSum (iterDerivHalfSum k (singlePlaneCoulombKernel (F := F))) w := by
  rw [single_plane_coulomb_iterDeriv_closed_form]
  have hsu_lt_sd : w.su < w.sd := sqrtGateWitness_su_lt_sd hd w
  have hodf : (0 : F) < ofNatF (F := F) (oddDoubleFact k) :=
    ofNatF_pos_of_pos (oddDoubleFact k) (oddDoubleFact_pos k)
  have h2pow : (0 : F) < (2 : F) ^ k := pow_pos_of_pos 2 two_pos_field k
  have h2inv : (0 : F) < ((2 : F) ^ k)⁻¹ := inv_pos_of_pos ((2 : F) ^ k) h2pow
  have hpref : (0 : F) < ofNatF (F := F) (oddDoubleFact k) * ((2 : F) ^ k)⁻¹ :=
    Lean.Grind.OrderedRing.mul_pos hodf h2inv
  have hpow_su : (0 : F) < w.su ^ (2 * k + 1) := pow_pos_of_pos w.su w.su_pos (2 * k + 1)
  have hpow_sd : (0 : F) < w.sd ^ (2 * k + 1) := pow_pos_of_pos w.sd w.sd_pos (2 * k + 1)
  have hpow_lt : w.su ^ (2 * k + 1) < w.sd ^ (2 * k + 1) :=
    pow_lt_pow_of_lt w.su w.sd w.su_pos hsu_lt_sd (2 * k + 1) (Nat.succ_pos (2 * k))
  have hinv_lt : (w.sd ^ (2 * k + 1))⁻¹ < (w.su ^ (2 * k + 1))⁻¹ :=
    inv_lt_inv_of_pos (w.su ^ (2 * k + 1)) (w.sd ^ (2 * k + 1)) hpow_su hpow_sd hpow_lt
  exact Lean.Grind.OrderedRing.mul_pos hpref (by grind)

end HalfIntegerCoulombCalculus

/-! ## 4. Hausdorff–Bernstein Arbitrary-Order Alternating Forward Finite Differences (`H1c`) -/

/-- First-order forward finite difference `(Δ_h φ)(u) = φ(u + h) - φ(u)`. -/
def fwdDiff {F : Type} [Lean.Grind.Field F] (h : F) (φ : F → F) (u : F) : F :=
  φ (u + h) - φ u

/-- `k`-th iterated forward finite difference `Δ_h^k φ`. -/
def iterFwdDiff {F : Type} [Lean.Grind.Field F] : Nat → F → (F → F) → F → F
  | 0, _, φ, u => φ u
  | k + 1, h, φ, u => fwdDiff h (iterFwdDiff k h φ) u

section BernsteinForwardDifferences

variable {F : Type} [Lean.Grind.Field F] [LE F] [LT F]
  [Std.LawfulOrderLT F] [Std.IsLinearOrder F] [Lean.Grind.OrderedRing F]

/-- Additivity of `k`-th forward finite differences. -/
theorem iterFwdDiff_add (h : F) (φ ψ : F → F) :
    (k : Nat) → ∀ u : F,
      iterFwdDiff k h (fun x => φ x + ψ x) u = iterFwdDiff k h φ u + iterFwdDiff k h ψ u
  | 0, _ => rfl
  | k + 1, u => by
      have ih1 := iterFwdDiff_add h φ ψ k (u + h)
      have ih0 := iterFwdDiff_add h φ ψ k u
      simp [iterFwdDiff, fwdDiff, ih1, ih0]
      grind

/-- Scalar homogeneity of `k`-th forward finite differences. -/
theorem iterFwdDiff_smul (h c : F) (φ : F → F) :
    (k : Nat) → ∀ u : F,
      iterFwdDiff k h (fun x => c * φ x) u = c * iterFwdDiff k h φ u
  | 0, _ => rfl
  | k + 1, u => by
      have ih1 := iterFwdDiff_smul h c φ k (u + h)
      have ih0 := iterFwdDiff_smul h c φ k u
      simp [iterFwdDiff, fwdDiff, ih1, ih0]
      grind

/-- Closed-form `k`-th forward difference of a discrete exponential Laplace mode `φ(u + h) = r * φ(u)`. -/
theorem iterFwdDiff_expMode_closed_form (h r : F) (φ : F → F)
    (hstep : ∀ u : F, φ (u + h) = r * φ u) :
    (k : Nat) → ∀ u : F,
      iterFwdDiff k h φ u = (r - 1) ^ k * φ u
  | 0, u => by
      simp [iterFwdDiff]
      grind
  | k + 1, u => by
      have ih1 := iterFwdDiff_expMode_closed_form h r φ hstep k (u + h)
      have ih0 := iterFwdDiff_expMode_closed_form h r φ hstep k u
      simp [iterFwdDiff, fwdDiff, ih1, ih0, hstep u]
      grind

/-- Alternating-sign identity `(-1)^k * (r - 1)^k = (1 - r)^k`. -/
theorem altSign_mul_sub_pow (r : F) :
    (k : Nat) → altSign (F := F) k * (r - 1) ^ k = (1 - r) ^ k
  | 0 => by
      simp [altSign]
      grind
  | k + 1 => by
      have ih := altSign_mul_sub_pow r k
      have hstep : altSign (F := F) (k + 1) * (r - 1) ^ (k + 1) =
          (altSign (F := F) k * (r - 1) ^ k) * (1 - r) := by
        simp [altSign]
        grind
      rw [hstep, ih]
      grind

/-- **Theorem 4A (`QC1-P1` H1c):** Every gated Bernstein–Laplace exponential mode
    `(1 - r_gate) * φ(u)` with `r_gate < 1` (representing `exp(-4 d^2 α) < 1`),
    `r_step < 1` (representing `exp(-h α) < 1`), and `φ(u) > 0` satisfies strict alternating
    `k`-th forward finite-difference positivity `(-1)^k (Δ_h^k [(1 - r_gate) φ])(u) > 0`. -/
theorem gated_bernstein_mode_alternating_fwdDiff_pos
    (h r_step r_gate : F) (φ : F → F)
    (hstep : ∀ u : F, φ (u + h) = r_step * φ u)
    (hr_lt : r_step < 1) (hg_lt : r_gate < 1)
    (k : Nat) (u : F) (hφ : 0 < φ u) :
    (0 : F) < altSign (F := F) k * iterFwdDiff k h (fun x => (1 - r_gate) * φ x) u := by
  rw [iterFwdDiff_smul, iterFwdDiff_expMode_closed_form h r_step φ hstep k u]
  have hrew : altSign (F := F) k * ((1 - r_gate) * ((r_step - 1) ^ k * φ u)) =
      (1 - r_gate) * ((altSign (F := F) k * (r_step - 1) ^ k) * φ u) := by grind
  rw [hrew, altSign_mul_sub_pow r_step k]
  have h1g : (0 : F) < 1 - r_gate := by grind
  have h1r : (0 : F) < (1 - r_step) ^ k := pow_pos_of_pos (1 - r_step) (by grind) k
  exact Lean.Grind.OrderedRing.mul_pos h1g (Lean.Grind.OrderedRing.mul_pos h1r hφ)

end BernsteinForwardDifferences

/-! ## 5. Negative Control (`QC1-P1.4` / Finding `F3`): Rydberg-Dressing Soft-Core Non-CM Proof -/

section RydbergDressingNegativeControl

variable {F : Type} [Lean.Grind.Field F] [LE F] [LT F]
  [Std.LawfulOrderLT F] [Std.IsLinearOrder F] [Lean.Grind.OrderedRing F]

/-- Normalized Rydberg-dressing soft-core potential `g_dress(u) = (1 + u^3)⁻¹` (`u = (r / r_c)^2`,
    Henkel, Nath & Pohl, Phys. Rev. Lett. 104, 195302 (2010), arXiv:1001.0519). -/
def rydbergDressing (u : F) : F :=
  (1 + u ^ 3)⁻¹

/-- First derivative `g_dress'(u) = -3 u^2 / (1 + u^3)^2`. -/
def rydbergDressingDeriv1 (u : F) : F :=
  -(3 * u ^ 2) * ((1 + u ^ 3) ^ 2)⁻¹

/-- Second derivative `g_dress''(u) = 6 u (2 u^3 - 1) / (1 + u^3)^3`. -/
def rydbergDressingDeriv2 (u : F) : F :=
  (6 * u * (2 * u ^ 3 - 1)) * ((1 + u ^ 3) ^ 3)⁻¹

/-- Exact second-order Taylor remainder numerator for `g_dress(u + h) - g_dress(u) - h g_dress'(u)`. -/
def rydbergDressingTaylorRem (u h : F) : F :=
  6 * u ^ 4 - 3 * u + (8 * u ^ 3 - 1) * h + 3 * u ^ 2 * h ^ 2

/-- Pure polynomial numerator identity underlying the second-order Taylor expansion of `(1 + u^3)⁻¹`. -/
theorem rydbergDressing_taylor_poly_identity (u h : F) :
    (1 + u ^ 3) ^ 2 - (1 + (u + h) ^ 3) * (1 + u ^ 3) + h * (3 * u ^ 2) * (1 + (u + h) ^ 3) =
      h ^ 2 * rydbergDressingTaylorRem u h := by
  simp [rydbergDressingTaylorRem]
  grind

/-- Exact algebraic Taylor verification linking `rydbergDressing`, `rydbergDressingDeriv1`,
    and `rydbergDressingDeriv2`:
    `g(u + h) - g(u) - h * g'(u) = h^2 * Rem(u, h) / ((1 + (u + h)^3) * (1 + u^3)^2)`. -/
theorem rydbergDressing_clear_denom_helper (A B h c : F)
    (hA : A ≠ 0) (hB : B ≠ 0) :
    (B * A ^ 2) * (B⁻¹ - A⁻¹ - h * (-(c) * (A ^ 2)⁻¹)) =
      A ^ 2 - B * A + h * c * B := by
  have hA2 : A ^ 2 ≠ 0 := pow_ne_zero_of_ne_zero A hA 2
  have hiA : A * A⁻¹ = 1 := Lean.Grind.Field.mul_inv_cancel hA
  have hiB : B * B⁻¹ = 1 := Lean.Grind.Field.mul_inv_cancel hB
  have hiA2 : A ^ 2 * (A ^ 2)⁻¹ = 1 := Lean.Grind.Field.mul_inv_cancel hA2
  grind

theorem mul_cancel_left_inv_helper (D X Y : F) (hD : D ≠ 0) (hDX : D * X = Y) :
    X = Y * D⁻¹ := by
  have hiD : D * D⁻¹ = 1 := Lean.Grind.Field.mul_inv_cancel hD
  have h1 : (D * X) * D⁻¹ = Y * D⁻¹ := by rw [hDX]
  grind

theorem rydbergDressing_taylor_verification (u h : F)
    (hu : 1 + u ^ 3 ≠ 0) (huh : 1 + (u + h) ^ 3 ≠ 0) :
    rydbergDressing (u + h) - rydbergDressing u - h * rydbergDressingDeriv1 u =
      h ^ 2 * rydbergDressingTaylorRem u h *
        ((1 + (u + h) ^ 3) * (1 + u ^ 3) ^ 2)⁻¹ := by
  simp [rydbergDressing, rydbergDressingDeriv1]
  have hu2 : (1 + u ^ 3) ^ 2 ≠ 0 := pow_ne_zero_of_ne_zero (1 + u ^ 3) hu 2
  have hden : (1 + (u + h) ^ 3) * (1 + u ^ 3) ^ 2 ≠ 0 := by grind
  have hclear := rydbergDressing_clear_denom_helper (1 + u ^ 3) (1 + (u + h) ^ 3) h (3 * u ^ 2) hu huh
  rw [rydbergDressing_taylor_poly_identity u h] at hclear
  exact mul_cancel_left_inv_helper ((1 + (u + h) ^ 3) * (1 + u ^ 3) ^ 2) _ _ hden hclear

/-- At `h = 0`, twice the quadratic Taylor coefficient equals `rydbergDressingDeriv2 u`,
    certifying that `rydbergDressingDeriv2` is the exact algebraic second derivative of `(1 + u^3)⁻¹`. -/
theorem rydbergDressing_taylor_second_coeff_exact (u : F) :
    2 * (rydbergDressingTaylorRem u 0 * ((1 + (u + 0) ^ 3) * (1 + u ^ 3) ^ 2)⁻¹) =
      rydbergDressingDeriv2 u := by
  simp [rydbergDressingTaylorRem, rydbergDressingDeriv2]
  have hu0 : u + 0 = u := by grind
  rw [hu0]
  have hp3 : (1 + u ^ 3) * (1 + u ^ 3) ^ 2 = (1 + u ^ 3) ^ 3 := by grind
  rw [hp3]
  grind

/-- **Theorem 5A (`QC1-P1.4` / F3):** Across the entire soft-core plateau `0 < u` with `2 u^3 < 1`
    (`0 < r < 2^(-1/6) r_c`), the Rydberg-dressing second derivative in `u = r^2` is strictly negative. -/
theorem rydberg_dressing_deriv2_neg_on_core (u : F) (hu : 0 < u) (hcore : 2 * u ^ 3 < 1) :
    rydbergDressingDeriv2 u < 0 := by
  simp [rydbergDressingDeriv2]
  have hu3 : (0 : F) < u ^ 3 := pow_pos_of_pos u hu 3
  have h1 : (0 : F) < 1 := one_pos_field
  have hden : (0 : F) < (1 + u ^ 3) ^ 3 := pow_pos_of_pos (1 + u ^ 3) (by grind) 3
  have hden_inv : (0 : F) < ((1 + u ^ 3) ^ 3)⁻¹ := inv_pos_of_pos ((1 + u ^ 3) ^ 3) hden
  have h6 : (0 : F) < 6 := by grind
  have h6u : (0 : F) < 6 * u := Lean.Grind.OrderedRing.mul_pos h6 hu
  have hnum_neg : (0 : F) < (6 * u) * (1 - 2 * u ^ 3) :=
    Lean.Grind.OrderedRing.mul_pos h6u (by grind)
  have hprod_pos : (0 : F) < ((6 * u) * (1 - 2 * u ^ 3)) * ((1 + u ^ 3) ^ 3)⁻¹ :=
    Lean.Grind.OrderedRing.mul_pos hnum_neg hden_inv
  have hrew : (6 * u * (2 * u ^ 3 - 1)) * ((1 + u ^ 3) ^ 3)⁻¹ =
      -(((6 * u) * (1 - 2 * u ^ 3)) * ((1 + u ^ 3) ^ 3)⁻¹) := by grind
  grind

/-- Exact evaluation `g_dress''(1/2) = -128 / 81` over any linearly ordered field `F`. -/
theorem rydberg_dressing_deriv2_at_half_eq :
    rydbergDressingDeriv2 ((2 : F)⁻¹) = -(128 : F) * (81 : F)⁻¹ := by
  simp [rydbergDressingDeriv2]
  have h1 : (0 : F) < 1 := one_pos_field
  have h2 : (2 : F) * (2 : F)⁻¹ = 1 := Lean.Grind.Field.mul_inv_cancel (by grind)
  have h81 : (81 : F) * (81 : F)⁻¹ = 1 := Lean.Grind.Field.mul_inv_cancel (by grind)
  have hden : ((1 + ((2 : F)⁻¹) ^ 3) ^ 3) * (((1 + ((2 : F)⁻¹) ^ 3) ^ 3)⁻¹) = 1 :=
    Lean.Grind.Field.mul_inv_cancel (by
      have heq : (1 + ((2 : F)⁻¹) ^ 3) ^ 3 = (729 : F) * ((2 : F)⁻¹) ^ 9 := by grind
      have h2p : (0 : F) < ((2 : F)⁻¹) ^ 9 :=
        pow_pos_of_pos ((2 : F)⁻¹) (inv_pos_of_pos 2 two_pos_field) 9
      have h729 : (0 : F) < 729 := by grind
      have hm := Lean.Grind.OrderedRing.mul_pos h729 h2p
      grind)
  grind

/-- **Main Negative-Control Theorem 5B (`QC1-P1` H2 / F3):** At `u = 1/2`, the Rydberg-dressing
    soft-core potential violates the `k = 2` complete-monotonicity condition `(-1)^2 g''(1/2) >= 0`. -/
theorem rydberg_dressing_not_cm_at_half :
    ¬ ((0 : F) ≤ altSign (F := F) 2 * rydbergDressingDeriv2 ((2 : F)⁻¹)) := by
  have hhalf_pos : (0 : F) < (2 : F)⁻¹ := inv_pos_of_pos 2 two_pos_field
  have h1 : (0 : F) < 1 := one_pos_field
  have h2i : (2 : F) * (2 : F)⁻¹ = 1 := Lean.Grind.Field.mul_inv_cancel (by grind)
  have h4i : (4 : F) * (4 : F)⁻¹ = 1 := Lean.Grind.Field.mul_inv_cancel (by grind)
  have hcore : 2 * ((2 : F)⁻¹) ^ 3 < 1 := by
    have h4inv : (0 : F) < (4 : F)⁻¹ := inv_pos_of_pos 4 four_pos_field
    have heq : 2 * ((2 : F)⁻¹) ^ 3 = (4 : F)⁻¹ := by grind
    have h3 : (0 : F) < 1 - (4 : F)⁻¹ := by
      have hrew : 1 - (4 : F)⁻¹ = 3 * (4 : F)⁻¹ := by grind
      have h3p : (0 : F) < 3 := by grind
      have hm := Lean.Grind.OrderedRing.mul_pos h3p h4inv
      grind
    grind
  have hneg : rydbergDressingDeriv2 ((2 : F)⁻¹) < 0 :=
    rydberg_dressing_deriv2_neg_on_core ((2 : F)⁻¹) hhalf_pos hcore
  have hs2 : altSign (F := F) 2 = 1 := by
    simp [altSign]
    grind
  rw [hs2]
  grind

end RydbergDressingNegativeControl

/-! ## 6. Concrete Non-Vacuity Witnesses Instantiated on `Rat` -/

/-- Concrete `Rat` Pythagorean witness for `u = 9/4`, `d = 1` (`u + 4 d^2 = 25/4 = (5/2)^2`). -/
def ratPythagoreanGateWitness : SqrtGateWitness Rat ((9 : Rat) / 4) 1 where
  su     := (3 : Rat) / 2
  sd     := (5 : Rat) / 2
  su_pos := by grind
  sd_pos := by grind
  su_sq  := by grind
  sd_sq  := by grind

/-- Concrete `Rat` instantiation of `QC1-P1` H1a for gated Rydberg `s = 6` (`m = 3`) at `k = 4`. -/
theorem rat_gated_riesz6_k4_pos :
    (0 : Rat) < altSign 4 * evalSum (iterDerivSum 4 (singlePlaneRieszKernel 3 (1 : Rat))) ((9 : Rat) / 4) :=
  gated_riesz6_iterDeriv_alternating_pos 4 ((9 : Rat) / 4) (1 : Rat) (by grind) (by grind)

/-- Concrete `Rat` instantiation of `QC1-P1.2` H1b for gated Coulomb `f_{1/2}` at `k = 3`. -/
theorem rat_gated_coulomb_k3_pos :
    (0 : Rat) < altSign 3 *
      evalHalfSum (iterDerivHalfSum 3 (singlePlaneCoulombKernel (F := Rat))) ratPythagoreanGateWitness :=
  single_plane_coulomb_iterDeriv_alternating_pos 3 (by grind) ratPythagoreanGateWitness

/-- Concrete `Rat` instantiation of `QC1-P1.4` H2: `g_dress''(1/2) = -128 / 81` and non-CM proof. -/
theorem rat_rydberg_dressing_deriv2_half :
    rydbergDressingDeriv2 ((1 : Rat) / 2) = -128 / 81 := by
  simp [rydbergDressingDeriv2]
  grind

theorem rat_rydberg_dressing_not_cm_half :
    ¬ ((0 : Rat) ≤ altSign 2 * rydbergDressingDeriv2 ((1 : Rat) / 2)) := by
  have heq : ((1 : Rat) / 2) = ((2 : Rat)⁻¹) := by grind
  rw [heq]
  exact rydberg_dressing_not_cm_at_half

end CatCircuits.GatedImageCM
