/-
  CatCircuits/TwoPhotonCatHalfAngleAndShor.lean
  QC Stream 2 / QC Stream 4 — Gaussian Integer Ring Z[i], Two-Photon
  Buffer-Memory Cat-Qubit Steady-State Locus and Quadratic Half-Angle Pump
  Rotation (Mirrahimi et al., New J. Phys. 16, 045014 (2014); ETH Hackathon
  2026 T12; Wave 10 NC-AB-TUT-10), Exact 4-Knob Complex Multiplicative Drift
  Pre-Compensation without Division, and Constructive Shor Even-Order
  Difference-of-Squares Factorization (with Falsifiable Negative Controls
  NC-LEAN-W11B-02, NC-LEAN-W11B-03, and NC-LEAN-W11B-04).

  Epistemic status:
    Standalone Mathlib-free Lean 4.34.1 formalization
    (proposed tier A — awaiting owner H-TIER review).
    Depends solely on standard Lean 4 kernel axioms (subset of
    {propext, Classical.choice, Quot.sound}); no external imports.
-/

namespace CatCircuits.TwoPhotonCatHalfAngleAndShor

/-! ============================================================================
1. GAUSSIAN INTEGER RING Z[i] & TWO-PHOTON BUFFER-MEMORY CAT STEADY-STATE LOCUS
   (`GaussInt`, `isSteadyCatLobe`, and Negative Control `NC-LEAN-W11B-02`)
============================================================================ -/

/-- Gaussian integer `re + i · im ∈ Z[i]` representing exact lattice phase-space
    amplitudes, two-photon exchange couplings `g₂`, and buffer pump drives `ε_d`. -/
structure GaussInt where
  re : Int
  im : Int
  deriving DecidableEq, Repr

/-- Additive identity `0 + 0i` in the Gaussian integer ring `Z[i]`. -/
def zero : GaussInt := ⟨0, 0⟩

/-- Multiplicative identity `1 + 0i` in the Gaussian integer ring `Z[i]`. -/
def one : GaussInt := ⟨1, 0⟩

/-- Imaginary unit `+i = 0 + 1i` (`90°` counterclockwise phase rotation in `Z[i]`). -/
def iUnit : GaussInt := ⟨0, 1⟩

/-- Canonical embedding `n ↦ n + 0i` of rational integers `Z` into `Z[i]`. -/
def ofInt (n : Int) : GaussInt := ⟨n, 0⟩

/-- Exact addition `(a.re + b.re) + i(a.im + b.im)` in `Z[i]`. -/
def add (a b : GaussInt) : GaussInt :=
  ⟨a.re + b.re, a.im + b.im⟩

/-- Exact subtraction `(a.re - b.re) + i(a.im - b.im)` in `Z[i]`. -/
def sub (a b : GaussInt) : GaussInt :=
  ⟨a.re - b.re, a.im - b.im⟩

/-- Additive negation `-a = (-a.re) + i(-a.im)` (`180°` phase inversion in `Z[i]`). -/
def neg (a : GaussInt) : GaussInt :=
  ⟨-a.re, -a.im⟩

/-- Complex multiplication `(a.re·b.re - a.im·b.im) + i(a.re·b.im + a.im·b.re)` in `Z[i]`. -/
def mul (a b : GaussInt) : GaussInt :=
  ⟨a.re * b.re - a.im * b.im, a.re * b.im + a.im * b.re⟩

/-- Complex conjugation `a* = a.re - i·a.im` on `Z[i]`. -/
def conj (a : GaussInt) : GaussInt :=
  ⟨a.re, -a.im⟩

/-- Squared Euclidean modulus `|a|² = a.re² + a.im² ∈ Z` (mean photon number on lattice coherent states). -/
def normSq (a : GaussInt) : Int :=
  a.re * a.re + a.im * a.im

/-- Quadratic complex square `a² = mul a a` appearing in the two-photon annihilator `a_m²`. -/
def sq (a : GaussInt) : GaussInt :=
  mul a a

/-- Two-photon buffer-memory cat-qubit steady-state dark-state locus (`Mirrahimi et al. 2014`):
    in the adiabatic buffer regime (`H_2ph = g₂ a_m² b† + g₂* (a_m†)² b + ε_d b† + ε_d* b`),
    eliminating the lossy buffer yields `L_eff ∝ g₂* a_m² - ε_d`, whose coherent dark-state
    lobes `|α⟩` satisfy `α² · g₂* = ε_d`. -/
def isSteadyCatLobe (alpha g2 eps_d : GaussInt) : Prop :=
  mul (sq alpha) (conj g2) = eps_d

/-- Kernel decidability of the two-photon steady-state cat lobe equation over `Z[i]`. -/
instance instDecidableIsSteadyCatLobe (alpha g2 eps_d : GaussInt) :
    Decidable (isSteadyCatLobe alpha g2 eps_d) :=
  inferInstanceAs (Decidable (mul (sq alpha) (conj g2) = eps_d))

/-- Multiplication in the Gaussian integer ring `Z[i]` is commutative. -/
theorem gauss_mul_comm (a b : GaussInt) : mul a b = mul b a := by
  cases a; cases b; simp [mul]; grind

/-- Multiplication in the Gaussian integer ring `Z[i]` is associative. -/
theorem gauss_mul_assoc (a b c : GaussInt) : mul (mul a b) c = mul a (mul b c) := by
  cases a; cases b; cases c; simp [mul]; grind

/-- Multiplication in the Gaussian integer ring `Z[i]` distributes over addition. -/
theorem gauss_mul_add (a b c : GaussInt) : mul a (add b c) = add (mul a b) (mul a c) := by
  cases a; cases b; cases c; simp [mul, add]; grind

/-- Exact imaginary-unit identity `i² = -1` in `Z[i]`. -/
theorem gauss_iUnit_sq : sq iUnit = ⟨-1, 0⟩ := by
  decide

/-- Complex conjugation is a multiplicative ring endomorphism on `Z[i]`: `(a · b)* = a* · b*`. -/
theorem gauss_conj_mul (a b : GaussInt) : conj (mul a b) = mul (conj a) (conj b) := by
  cases a; cases b; simp [conj, mul]; grind

/-- Multiplying any Gaussian integer by its complex conjugate yields the real integer `|a|² + 0i`. -/
theorem gauss_mul_conj_eq_normSq (a : GaussInt) : mul a (conj a) = ⟨normSq a, 0⟩ := by
  cases a; simp [mul, conj, normSq]; grind

/-- Every Gaussian integer has non-negative squared Euclidean norm `0 ≤ |a|²`. -/
theorem gauss_normSq_nonneg (a : GaussInt) : 0 ≤ normSq a := by
  cases a with
  | mk x y =>
    simp [normSq]
    have hx : 0 ≤ x * x := by
      by_cases h : 0 ≤ x
      · exact Int.mul_nonneg h h
      · have h' : 0 ≤ -x := by omega
        have hm : (-x) * (-x) = x * x := by grind
        rw [← hm]
        exact Int.mul_nonneg h' h'
    have hy : 0 ≤ y * y := by
      by_cases h : 0 ≤ y
      · exact Int.mul_nonneg h h
      · have h' : 0 ≤ -y := by omega
        have hm : (-y) * (-y) = y * y := by grind
        rw [← hm]
        exact Int.mul_nonneg h' h'
    omega

/-- Positive-definiteness of the squared Euclidean norm on `Z[i]`: `|a|² = 0 ↔ a = 0`. -/
theorem gauss_normSq_eq_zero_iff (a : GaussInt) : normSq a = 0 ↔ a = ⟨0, 0⟩ := by
  cases a with
  | mk x y =>
    constructor
    · intro h
      have hx_nn : 0 ≤ normSq ⟨x, 0⟩ := gauss_normSq_nonneg ⟨x, 0⟩
      have hy_nn : 0 ≤ normSq ⟨y, 0⟩ := gauss_normSq_nonneg ⟨y, 0⟩
      simp [normSq] at h hx_nn hy_nn
      have hx2 : x * x = 0 := by omega
      have hy2 : y * y = 0 := by omega
      have hx0 : x = 0 := by cases Int.mul_eq_zero.mp hx2 <;> assumption
      have hy0 : y = 0 := by cases Int.mul_eq_zero.mp hy2 <;> assumption
      subst hx0; subst hy0; rfl
    · intro h
      injection h with hx hy
      subst hx; subst hy
      decide

/-- Brahmagupta-Fibonacci multiplicativity of the Gaussian norm: `|a · b|² = |a|² · |b|²`. -/
theorem gauss_normSq_mul (a b : GaussInt) : normSq (mul a b) = normSq a * normSq b := by
  cases a; cases b; simp [normSq, mul]; grind

/-- Parity-manifold opposite-lobe symmetry: if `|α⟩` satisfies the two-photon steady-state
    dark-state condition `α² g₂* = ε_d`, then the opposite coherent lobe `|-α⟩` also satisfies
    `(-α)² g₂* = ε_d`, spanning the 2D cat-qubit manifold `span{|+α⟩, |-α⟩}`. -/
theorem steady_cat_opposite_lobe_symmetry (alpha g2 eps_d : GaussInt) :
    isSteadyCatLobe alpha g2 eps_d → isSteadyCatLobe (neg alpha) g2 eps_d := by
  intro h
  have hsq : sq (neg alpha) = sq alpha := by
    cases alpha; simp [sq, neg, mul]; grind
  unfold isSteadyCatLobe at h ⊢
  rw [hsq]
  exact h

/-- Steady-state cat mean-photon-number law: `α² g₂* = ε_d` implies `(|α|²)² · |g₂|² = |ε_d|²`,
    corresponding to steady-state mean photon number `n̄ = |α|² = |ε_d| / |g₂|`. -/
theorem steady_cat_photon_number_law (alpha g2 eps_d : GaussInt) :
    isSteadyCatLobe alpha g2 eps_d →
    (normSq alpha) * (normSq alpha) * (normSq g2) = normSq eps_d := by
  intro h
  unfold isSteadyCatLobe at h
  have hnorm : normSq (mul (sq alpha) (conj g2)) = normSq eps_d :=
    congrArg normSq h
  have hconj : normSq (conj g2) = normSq g2 := by
    cases g2; simp [normSq, conj]; grind
  rw [gauss_normSq_mul, sq, gauss_normSq_mul, hconj] at hnorm
  exact hnorm

/-- Quadratic half-angle rotation under a `+90°` (`Δφ_p = π/2`) buffer pump phase shift:
    for `g₂ = 1` and `ε_d = +2i`, the `+45°` diagonal lobes `α = ±(1 + i)` (`Δφ_cat = Δφ_p / 2 = π/4`,
    `n̄ = |1 + i|² = 2`) satisfy `isSteadyCatLobe`, whereas neither purely real (`⟨x, 0⟩`)
    nor purely imaginary (`⟨0, y⟩`) lobes satisfy the dark-state equation. -/
theorem quadratic_half_angle_pi_over_2_pump :
    isSteadyCatLobe ⟨1, 1⟩ ⟨1, 0⟩ ⟨0, 2⟩ ∧
    isSteadyCatLobe ⟨-1, -1⟩ ⟨1, 0⟩ ⟨0, 2⟩ ∧
    (∀ x : Int, ¬ isSteadyCatLobe ⟨x, 0⟩ ⟨1, 0⟩ ⟨0, 2⟩) ∧
    (∀ y : Int, ¬ isSteadyCatLobe ⟨0, y⟩ ⟨1, 0⟩ ⟨0, 2⟩) := by
  refine ⟨by decide, by decide, ?_, ?_⟩
  · intro x hx
    have him : (mul (sq ⟨x, 0⟩) (conj ⟨1, 0⟩)).im = (⟨0, 2⟩ : GaussInt).im :=
      congrArg GaussInt.im hx
    simp [sq, mul, conj] at him
  · intro y hy
    have him : (mul (sq ⟨0, y⟩) (conj ⟨1, 0⟩)).im = (⟨0, 2⟩ : GaussInt).im :=
      congrArg GaussInt.im hy
    simp [sq, mul, conj] at him

/-- Negative Control `NC-LEAN-W11B-02` (universal real-axis obstruction under `π`-inverted pump):
    when `g₂ = 1` and the buffer pump sign is inverted to `ε_d = -4` (`Δφ_p = π`), NO purely real
    Gaussian integer `⟨x, 0⟩` can satisfy `isSteadyCatLobe ⟨x, 0⟩ ⟨1, 0⟩ ⟨-4, 0⟩` (`x² ≥ 0 > -4`),
    refuting linear `1:1` phase-tracking models that predict a `180°` lobe flip `|+2⟩ ↔ |-2⟩`
    along the real axis (Wave 10 `NC-AB-TUT-10`). -/
theorem no_real_cat_lobe_under_inverted_pump :
    ∀ x : Int, ¬ isSteadyCatLobe ⟨x, 0⟩ ⟨1, 0⟩ ⟨-4, 0⟩ := by
  intro x hx
  have hre : (mul (sq ⟨x, 0⟩) (conj ⟨1, 0⟩)).re = (⟨-4, 0⟩ : GaussInt).re :=
    congrArg GaussInt.re hx
  have hnn : 0 ≤ normSq ⟨x, 0⟩ := gauss_normSq_nonneg ⟨x, 0⟩
  simp [sq, mul, conj, normSq] at hre hnn
  omega

/-- Combined half-angle `Δφ_p = π` pump-inversion theorem (`NC-LEAN-W11B-02` positive & negative
    controls): for `g₂ = 1` and `ε_d = -4`, the `90°`-rotated purely imaginary lobes `α = ±2i`
    (`⟨0, 2⟩` and `⟨0, -2⟩`, `α.re = 0`) satisfy `isSteadyCatLobe`, whereas every purely real
    candidate `⟨x, 0⟩` is algebraically excluded. -/
theorem quadratic_half_angle_pi_pump_imaginary_lobes :
    isSteadyCatLobe ⟨0, 2⟩ ⟨1, 0⟩ ⟨-4, 0⟩ ∧
    isSteadyCatLobe ⟨0, -2⟩ ⟨1, 0⟩ ⟨-4, 0⟩ ∧
    (∀ x : Int, ¬ isSteadyCatLobe ⟨x, 0⟩ ⟨1, 0⟩ ⟨-4, 0⟩) :=
  ⟨by decide, by decide, no_real_cat_lobe_under_inverted_pump⟩

/-! ============================================================================
2. EXACT 4-KNOB COMPLEX MULTIPLICATIVE DRIFT CANCELLATION OVER Z[i]
   (`precompG2Cmd`, `precompPumpCmd`, and Negative Control `NC-LEAN-W11B-03`)
============================================================================ -/

/-- Cleared-denominator integer pre-compensated two-photon coupling command
    `g2_cmd = |m_e|² · g2_nom · m_g*` canceling complex multiplicative drift
    `g2_eff = g2_cmd · m_g` without division in `Z[i]`. -/
def precompG2Cmd (g2_nom m_g m_e : GaussInt) : GaussInt :=
  mul ⟨normSq m_e, 0⟩ (mul g2_nom (conj m_g))

/-- Cleared-denominator integer pre-compensated two-photon pump command
    `eps_cmd = |m_g|² · eps_nom · m_e*` canceling complex multiplicative drift
    `eps_eff = eps_cmd · m_e` without division in `Z[i]`. -/
def precompPumpCmd (eps_nom m_g m_e : GaussInt) : GaussInt :=
  mul ⟨normSq m_g, 0⟩ (mul eps_nom (conj m_e))

/-- Exact division-free 4-knob complex multiplicative drift cancellation over `Z[i]`:
    if `|α⟩` is a nominal steady-state cat lobe for `(g2_nom, eps_nom)`, then under arbitrary
    complex multiplicative hardware drifts `(m_g, m_e)` acting via `g2_eff = g2_cmd · m_g`
    and `eps_eff = eps_cmd · m_e`, the conjugated cross-norm pre-compensated commands
    `(precompG2Cmd, precompPumpCmd)` preserve `isSteadyCatLobe alpha g2_eff eps_eff` identically. -/
theorem four_knob_drift_compensation_exact (alpha g2_nom eps_nom m_g m_e : GaussInt) :
    isSteadyCatLobe alpha g2_nom eps_nom →
    isSteadyCatLobe alpha
      (mul (precompG2Cmd g2_nom m_g m_e) m_g)
      (mul (precompPumpCmd eps_nom m_g m_e) m_e) := by
  intro h
  cases alpha; cases g2_nom; cases eps_nom; cases m_g; cases m_e
  simp [isSteadyCatLobe, precompG2Cmd, precompPumpCmd, sq, mul, conj, normSq] at h ⊢
  grind

/-- Non-degenerate projective equivalence of 4-knob complex drift compensation: whenever
    `0 < |m_g|²` and `0 < |m_e|²`, a phase-space amplitude `α ∈ Z[i]` satisfies the drifted
    pre-compensated dark-state equation if and only if it satisfies the nominal equation
    (ruling out spurious `0 = 0` projective collapse). -/
theorem four_knob_drift_compensation_iff (alpha g2_nom eps_nom m_g m_e : GaussInt)
    (hmg : 0 < normSq m_g) (hme : 0 < normSq m_e) :
    isSteadyCatLobe alpha
      (mul (precompG2Cmd g2_nom m_g m_e) m_g)
      (mul (precompPumpCmd eps_nom m_g m_e) m_e) ↔
    isSteadyCatLobe alpha g2_nom eps_nom := by
  constructor
  · intro h
    have hs : 0 < normSq m_g * normSq m_e := Int.mul_pos hmg hme
    have hkey :
        mul (sq alpha) (conj (mul (precompG2Cmd g2_nom m_g m_e) m_g)) =
          mul ⟨normSq m_g * normSq m_e, 0⟩ (mul (sq alpha) (conj g2_nom)) ∧
        mul (precompPumpCmd eps_nom m_g m_e) m_e =
          mul ⟨normSq m_g * normSq m_e, 0⟩ eps_nom := by
      cases alpha; cases g2_nom; cases eps_nom; cases m_g; cases m_e
      simp [precompG2Cmd, precompPumpCmd, sq, mul, conj, normSq]
      grind
    unfold isSteadyCatLobe at h ⊢
    rw [hkey.1, hkey.2] at h
    cases h_lhs : mul (sq alpha) (conj g2_nom) with
    | mk lre lim =>
      cases eps_nom with
      | mk ere eim =>
        rw [h_lhs] at h
        simp [mul] at h
        have hre : lre = ere := Int.eq_of_mul_eq_mul_left (by omega) h.1
        have him : lim = eim := Int.eq_of_mul_eq_mul_left (by omega) h.2
        subst hre; subst him; rfl
  · exact four_knob_drift_compensation_exact alpha g2_nom eps_nom m_g m_e

/-- Negative Control `NC-LEAN-W11B-03`: for nominal `α = 2`, `g₂ = 1`, `ε_d = 4`, under pure
    `+90°` pump phase drift (`m_g = 1`, `m_e = +i`), both (i) uncompensated commands and
    (ii) naive unconjugated multiplication `eps_naive = eps_d · m_e` (yielding effective pump
    `eps_naive · m_e = -4`) break the steady-state cat lobe `|2⟩`, whereas conjugated 4-knob
    pre-compensation restores `|2⟩` exactly. -/
theorem uncompensated_phase_drift_breaks_steady_lobe :
    isSteadyCatLobe ⟨2, 0⟩ ⟨1, 0⟩ ⟨4, 0⟩ ∧
    ¬ isSteadyCatLobe ⟨2, 0⟩ (mul ⟨1, 0⟩ ⟨1, 0⟩) (mul ⟨4, 0⟩ ⟨0, 1⟩) ∧
    mul (mul ⟨4, 0⟩ ⟨0, 1⟩) ⟨0, 1⟩ = ⟨-4, 0⟩ ∧
    ¬ isSteadyCatLobe ⟨2, 0⟩ ⟨1, 0⟩ ⟨-4, 0⟩ ∧
    isSteadyCatLobe ⟨2, 0⟩
      (mul (precompG2Cmd ⟨1, 0⟩ ⟨1, 0⟩ ⟨0, 1⟩) ⟨1, 0⟩)
      (mul (precompPumpCmd ⟨4, 0⟩ ⟨1, 0⟩ ⟨0, 1⟩) ⟨0, 1⟩) := by
  decide

/-! ============================================================================
3. CONSTRUCTIVE SHOR EVEN-ORDER DIFFERENCE-OF-SQUARES FACTORIZATION & QPE PEAKS
   (`shor_even_order_divides_product` and Negative Control `NC-LEAN-W11B-04`)
============================================================================ -/

/-- Auxiliary scan returning the first positive candidate exponent `r` in a list
    satisfying `(a ^ r) mod N = 1`. -/
def findMinimalOrderAux (a N : Nat) : List Nat → Option Nat
  | [] => none
  | r :: rs =>
    if 0 < r && (a ^ r) % N == 1 then some r else findMinimalOrderAux a N rs

/-- Constructive search for the minimal multiplicative order `r ∈ {1, ..., maxR}`
    of `a` modulo `N`. -/
def findMinimalOrder (a N maxR : Nat) : Option Nat :=
  findMinimalOrderAux a N ((List.range maxR).map (· + 1))

/-- Constructive Shor classical post-processing from a candidate period `r` of base `a` modulo `N`:
    requires `r` even, `(a ^ r) mod N = 1`, and `a ^ (r / 2) ≢ ±1 (mod N)`, returning the
    canonically ordered non-trivial factor pair `(min(g₁, g₂), max(g₁, g₂))` when valid. -/
def shorFactorsFromCandidateOrder (a N r : Nat) : Option (Nat × Nat) :=
  if 1 < N && 0 < r && r % 2 == 0 && (a ^ r) % N == 1 then
    let x := a ^ (r / 2)
    if x % N != 1 && x % N != N - 1 then
      let g1 := Nat.gcd (x - 1) N
      let g2 := Nat.gcd (x + 1) N
      let p := if g1 ≤ g2 then (g1, g2) else (g2, g1)
      if 1 < p.1 && p.1 < N && 1 < p.2 && p.2 < N && p.1 * p.2 == N then
        some p
      else
        none
    else
      none
  else
    none

/-- Full constructive Shor order-finding and difference-of-squares factor extractor modulo `N`
    with period search horizon `maxR`. -/
def shorExtractFactors (a N maxR : Nat) : Option (Nat × Nat) :=
  if 1 < N && Nat.gcd a N == 1 then
    match findMinimalOrder a N maxR with
    | none => none
    | some r => shorFactorsFromCandidateOrder a N r
  else
    none

/-- Constructive Shor factor extractor specialized to `N = 15` (`maxR = 15`). -/
def shorExtractFactors15 (a : Nat) : Option (Nat × Nat) :=
  shorExtractFactors a 15 15

/-- Reduced fraction denominator `denom / gcd(k, denom)` for an `m`-bit QPE measurement bin `k`
    approximating `s / r ≈ k / denom` (`denom = 2^m`). -/
def qpeReducedDenom (k denom : Nat) : Nat :=
  denom / Nat.gcd k denom

/-- Constructive Shor QPE bin post-processor mapping a measured phase bin `k` (at resolution
    `denom = 2^m`) to its reduced candidate period `r = denom / gcd(k, denom)` and extracted
    non-trivial factors of `N`. -/
def shorPostProcessQpePeak (a N denom k : Nat) : Option (Nat × Nat) :=
  shorFactorsFromCandidateOrder a N (qpeReducedDenom k denom)

/-- Exact difference-of-squares identity on `Nat` without truncated-subtraction pathology
    for `1 ≤ x`: `(x - 1) * (x + 1) = x * x - 1`. -/
theorem diff_of_squares_nat (x : Nat) (hx : 1 ≤ x) :
    (x - 1) * (x + 1) = x * x - 1 := by
  cases x with
  | zero => omega
  | succ y =>
    have h1 : (y + 1 - 1) * (y + 1 + 1) = y * (y + 2) := rfl
    have h2 : y * (y + 2) = y * y + y * 2 := Nat.mul_add y y 2
    have h3 : (y + 1) * (y + 1) = (y + 1) * y + (y + 1) * 1 := Nat.mul_add (y + 1) y 1
    have h4 : (y + 1) * y = y * y + 1 * y := Nat.add_mul y 1 y
    omega

/-- Core Shor even-order divisibility theorem: if `r = 2k` satisfies `a^(2k) mod N = 1`
    with `1 ≤ a^k` and `1 < N`, then `N` divides the difference-of-squares product
    `(a^k - 1) * (a^k + 1)`. -/
theorem shor_even_order_divides_product (a k N : Nat)
    (ha : 1 ≤ a ^ k) (h_ord : (a ^ (2 * k)) % N = 1) (_hN : 1 < N) :
    N ∣ ((a ^ k - 1) * (a ^ k + 1)) := by
  have h2k : 2 * k = k + k := by omega
  have hpow : a ^ (2 * k) = a ^ k * a ^ k := by
    rw [h2k, Nat.pow_add]
  have hdiff : (a ^ k - 1) * (a ^ k + 1) = a ^ (2 * k) - 1 := by
    rw [diff_of_squares_nat (a ^ k) ha, hpow]
  have hdiv : N * (a ^ (2 * k) / N) + a ^ (2 * k) % N = a ^ (2 * k) :=
    Nat.div_add_mod (a ^ (2 * k)) N
  rw [h_ord] at hdiv
  refine ⟨a ^ (2 * k) / N, ?_⟩
  omega

/-- Shor non-trivial square-root exclusion theorem: whenever `a^k mod N ≠ 1` (by minimality
    of even period `2k`) and `a^k mod N ≠ N - 1` (`a^k ≢ -1 (mod N)`), `N` divides neither
    `a^k - 1` nor `a^k + 1` individually, forcing `gcd(a^k ± 1, N)` to yield proper factors
    when combined with `N ∣ (a^k - 1)(a^k + 1)`. -/
theorem shor_nontrivial_root_excludes_trivial_divisors (a k N : Nat)
    (ha : 1 ≤ a ^ k) (hN : 1 < N)
    (hne1 : (a ^ k) % N ≠ 1) (hneMinus1 : (a ^ k) % N ≠ N - 1) :
    ¬ (N ∣ (a ^ k - 1)) ∧ ¬ (N ∣ (a ^ k + 1)) := by
  constructor
  · intro ⟨q, hq⟩
    have hx_eq : a ^ k = q * N + 1 := by
      have hcomm : N * q = q * N := Nat.mul_comm N q
      omega
    have hmod : (q * N + 1) % N = 1 % N := by
      rw [Nat.add_comm (q * N) 1, Nat.add_mul_mod_self_right]
    have h1mod : 1 % N = 1 := Nat.mod_eq_of_lt hN
    rw [hx_eq, hmod, h1mod] at hne1
    exact hne1 rfl
  · intro ⟨q, hq⟩
    cases q with
    | zero => omega
    | succ q' =>
      have hmul : N * (q' + 1) = q' * N + N := by
        rw [Nat.mul_add, Nat.mul_one, Nat.mul_comm N q']
      have hx_eq : a ^ k = q' * N + (N - 1) := by omega
      have hmod : (q' * N + (N - 1)) % N = (N - 1) % N := by
        rw [Nat.add_comm (q' * N) (N - 1), Nat.add_mul_mod_self_right]
      have hm1 : (N - 1) % N = N - 1 := Nat.mod_eq_of_lt (by omega)
      rw [hx_eq, hmod, hm1] at hneMinus1
      exact hneMinus1 rfl

/-- Exact Shor `N = 15, a = 2, r = 4` (`a^(r/2) = 2^2 = 4`) factorization certificate
    recovering `(gcd(3, 15), gcd(5, 15)) = (3, 5)` with `3 * 5 = 15`. -/
theorem shor_n15_a2_r4_factors_exact :
    (Nat.gcd (2 ^ 2 - 1) 15, Nat.gcd (2 ^ 2 + 1) 15) = (3, 5) ∧
    3 * 5 = 15 ∧ 1 < 3 ∧ 3 < 15 ∧ 1 < 5 ∧ 5 < 15 := by
  decide

/-- Exhaustive classification of all coprime bases in `(Z / 15Z)× = {1, 2, 4, 7, 8, 11, 13, 14}`:
    all six non-trivial even-order bases `[2, 4, 7, 8, 11, 13]` constructively extract `(3, 5)`,
    while `a = 14` (`14^1 ≡ -1 (mod 15)`) and `a = 1` (`r = 1` odd) are deterministically rejected. -/
theorem shor_n15_all_coprime_bases_classified :
    (∀ a ∈ [2, 4, 7, 8, 11, 13], shorExtractFactors15 a = some (3, 5)) ∧
    shorExtractFactors15 14 = none ∧
    shorExtractFactors15 1 = none := by
  decide

/-- Negative Control `NC-LEAN-W11B-04`: for `N = 15, a = 14`, although the multiplicative order
    `r = 2` is even (`14^2 mod 15 = 1`), the half-period power hits the trivial square root
    `14^1 mod 15 = 15 - 1 ≡ -1 (mod 15)`, causing `(gcd(14 - 1, 15), gcd(14 + 1, 15)) = (1, 15)`
    to collapse to trivial factors `1` and `15`. -/
theorem shor_trivial_minus_one_root_gives_trivial_gcds :
    (14 ^ 2) % 15 = 1 ∧
    14 % 15 = 15 - 1 ∧
    (Nat.gcd (14 - 1) 15, Nat.gcd (14 + 1) 15) = (1, 15) ∧
    shorExtractFactors15 14 = none := by
  decide

/-- Complete 9-bit QPE (`denom = 2^9 = 512`, Wave 9 `T10` Qrisp Shor `N = 15, a = 2`) peak
    classification: phase peaks `k = 128` (`1/4`) and `k = 384` (`3/4`) reduce to denominator `r = 4`
    and extract `(3, 5)`, whereas `k = 0` (`r = 1`, odd) and `k = 256` (`r = 2`, `2^2 mod 15 = 4 ≠ 1`)
    are deterministically rejected. -/
theorem shor_qpe_9bit_continued_fraction_peaks_n15 :
    512 / Nat.gcd 128 512 = 4 ∧
    512 / Nat.gcd 384 512 = 4 ∧
    512 / Nat.gcd 0 512 = 1 ∧
    512 / Nat.gcd 256 512 = 2 ∧
    (2 ^ 2) % 15 ≠ 1 ∧
    shorPostProcessQpePeak 2 15 512 128 = some (3, 5) ∧
    shorPostProcessQpePeak 2 15 512 384 = some (3, 5) ∧
    shorPostProcessQpePeak 2 15 512 0 = none ∧
    shorPostProcessQpePeak 2 15 512 256 = none := by
  decide

end CatCircuits.TwoPhotonCatHalfAngleAndShor
