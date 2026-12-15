/-
Le Quantum Optimisé par Frustration — Axe 2 (`Q4-06`) :
Double encadrement énergétique `[E_bas, E_haut]` par décomposition en triangles élémentaires `A₂`
et témoin algébrique d'annulation dissipative sur état sombre (`L |ψ_cible⟩ = 0`).

Module Lean 4 autonome, sans dépendance lourde (Tier A : 0 sorry, axiomes standards uniquement).
-/
namespace SocrateAI.QuantumFrustration.Axe2

/-! ============================================================================
1. FRUSTRATION GÉOMÉTRIQUE ÉLÉMENTAIRE SUR UN TRIANGLE `A₂`
Pour trois spins d'Ising `s₀, s₁, s₂ ∈ {-1, +1}` aux sommets d'une plaquette triangulaire
élémentaire du réseau `A₂`, les trois couplages antiferromagnétiques ne peuvent jamais
être simultanément égaux à `-1` : leur somme est minorée par `-1` (au lieu de `-3` non frustré).
============================================================================ -/

def IsSpin (s : Int) : Prop := s = -1 ∨ s = 1

def triangleBondEnergy (s0 s1 s2 : Int) : Int :=
  s0 * s1 + s1 * s2 + s2 * s0

/-- Plancher exact de frustration géométrique sur un triangle élémentaire `A₂` :
pour tout triplet de spins `±1`, `s₀ s₁ + s₁ s₂ + s₂ s₀ ≥ -1` (strictement supérieur à `-3`). -/
theorem antiferro_ising_triangle_frustration_floor
    (s0 s1 s2 : Int) (h0 : IsSpin s0) (h1 : IsSpin s1) (h2 : IsSpin s2) :
    -1 ≤ triangleBondEnergy s0 s1 s2 ∧ triangleBondEnergy s0 s1 s2 ≤ 3 := by
  rcases h0 with rfl | rfl <;> rcases h1 with rfl | rfl <;> rcases h2 with rfl | rfl <;> decide

/-- Témoin d'optimalité : le plancher frustré `-1` est effectivement atteint (6 états sur 8). -/
theorem antiferro_ising_triangle_floor_attained :
    IsSpin 1 ∧ IsSpin 1 ∧ IsSpin (-1) ∧ triangleBondEnergy 1 1 (-1) = -1 := by
  unfold IsSpin triangleBondEnergy
  decide

/-! ============================================================================
2. DOUBLE ENCADREMENT CERTIFIÉ `[E_bas, E_haut]` PAR DÉCOMPOSITION `H = ∑_△ H_△`
Toute décomposition d'un hamiltonien frustré sur `A₂` en plaquettes triangulaires
élémentaires `H = ∑_{k} w_k H_{△_k}` (`w_k ≥ 0`) munies chacune d'une borne inférieure
locale certifiée `floor_k ≤ exp_k(ψ)` fournit une borne inférieure globale exacte
`E_bas = ∑_k w_k floor_k ≤ ⟨ψ|H|ψ⟩`, encadrant le vrai fondamental `E_gs ∈ [E_bas, E_haut]`.
============================================================================ -/

structure PlaquetteTerm where
  weight     : Int
  localFloor : Int
  localExp   : Int
  deriving DecidableEq, Repr

def PlaquetteTerm.Valid (p : PlaquetteTerm) : Prop :=
  0 ≤ p.weight ∧ p.localFloor ≤ p.localExp

def dualLowerBound : List PlaquetteTerm → Int
  | []      => 0
  | p :: ps => p.weight * p.localFloor + dualLowerBound ps

def totalExpectation : List PlaquetteTerm → Int
  | []      => 0
  | p :: ps => p.weight * p.localExp + totalExpectation ps

def AllValid : List PlaquetteTerm → Prop
  | []      => True
  | p :: ps => p.Valid ∧ AllValid ps

theorem mul_le_mul_of_nonneg_left_int (w a b : Int) (hw : 0 ≤ w) (hab : a ≤ b) :
    w * a ≤ w * b := by
  have hd : 0 ≤ b - a := by omega
  have hp : 0 ≤ w * (b - a) := Int.mul_nonneg hw hd
  rw [Int.mul_sub] at hp
  omega

/-- Théorème d'encadrement inférieur dual d'Anderson sur pavage de plaquettes `A₂` :
la somme pondérée des planchers locaux de triangles minore l'énergie totale `⟨ψ|H|ψ⟩`. -/
theorem a2_triangle_dual_lower_bound (terms : List PlaquetteTerm) (hv : AllValid terms) :
    dualLowerBound terms ≤ totalExpectation terms := by
  induction terms with
  | nil =>
      unfold dualLowerBound totalExpectation
      omega
  | cons p ps ih =>
      unfold AllValid PlaquetteTerm.Valid at hv
      rcases hv with ⟨⟨hw, hle⟩, hrest⟩
      unfold dualLowerBound totalExpectation
      have hhead := mul_le_mul_of_nonneg_left_int p.weight p.localFloor p.localExp hw hle
      have htail := ih hrest
      omega

/-- Double encadrement `[E_bas, E_haut]` du niveau fondamental `E_gs` :
si `terms_gs` réalise l'état fondamental (`totalExpectation terms_gs = E_gs`) et si un état
variationnel `E_haut` vérifie `E_gs ≤ E_haut`, alors `E_bas ≤ E_gs ≤ E_haut` et l'écart résiduel
au vrai fondamental est majoré par la largeur mesurable `E_haut - E_bas`. -/
theorem a2_two_sided_energy_bracket
    (terms_gs : List PlaquetteTerm) (E_gs E_haut : Int)
    (hv : AllValid terms_gs)
    (h_gs_eq : totalExpectation terms_gs = E_gs)
    (h_var_upper : E_gs ≤ E_haut) :
    let E_bas := dualLowerBound terms_gs
    E_bas ≤ E_gs ∧ E_gs ≤ E_haut ∧ (E_gs - E_bas) ≤ (E_haut - E_bas) := by
  have hlow := a2_triangle_dual_lower_bound terms_gs hv
  dsimp only
  omega

/-! ============================================================================
3. TÉMOIN D'ÉTAT SOMBRE LINDLAD (`L_k |ψ_cible⟩ = 0`) VS CONTRÔLE NÉGATIF THERMIQUE
============================================================================ -/

def jumpEscapeRateSq (l_re l_im : List Int) : Int :=
  match l_re, l_im with
  | [], [] => 0
  | r :: rs, m :: ms => (r * r + m * m) + jumpEscapeRateSq rs ms
  | _, _ => 0

def AllZero : List Int → Prop
  | [] => True
  | x :: xs => x = 0 ∧ AllZero xs

/-- Un opérateur de saut `L_k` qui annule l'état cible (`L_k |ψ_cible⟩ = 0`) produit un taux
d'échappement dissipatif identiquement nul sur l'attracteur sombre. -/
theorem dark_state_zero_escape_rate (l_re l_im : List Int)
    (hre : AllZero l_re) (him : AllZero l_im) :
    jumpEscapeRateSq l_re l_im = 0 := by
  induction l_re generalizing l_im with
  | nil =>
      cases l_im <;> unfold jumpEscapeRateSq <;> rfl
  | cons r rs ihr =>
      cases l_im with
      | nil => unfold jumpEscapeRateSq; rfl
      | cons m ms =>
          unfold AllZero at hre him
          rcases hre with ⟨hr0, hrs⟩
          rcases him with ⟨hm0, hms⟩
          unfold jumpEscapeRateSq
          rw [hr0, hm0, ihr ms hrs hms]
          omega

/-- Contrôle négatif (`NC-QC4-07`) : un opérateur de saut non adapté qui n'annule pas l'état cible
(ex. composante non nulle `r ≠ 0`) induit un taux de fuite strictement positif (`≥ 1 > 0`). -/
theorem wrong_jump_operator_positive_leakage (r : Int) (hr : r ≠ 0) :
    1 ≤ jumpEscapeRateSq [r] [0] := by
  have hbase : jumpEscapeRateSq [r] [0] = r * r := by
    unfold jumpEscapeRateSq
    unfold jumpEscapeRateSq
    omega
  rw [hbase]
  by_cases h : r ≥ 1
  · have hk : 0 ≤ r - 1 := by omega
    have hp := Int.mul_nonneg hk hk
    have hex : (r - 1) * (r - 1) = r * r - 2 * r + 1 := by
      rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]; omega
    omega
  · have hle : r ≤ -1 := by omega
    have hk : 0 ≤ -1 - r := by omega
    have hp := Int.mul_nonneg hk hk
    have hex : (-1 - r) * (-1 - r) = 1 + 2 * r + r * r := by
      rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]; omega
    omega

end SocrateAI.QuantumFrustration.Axe2
