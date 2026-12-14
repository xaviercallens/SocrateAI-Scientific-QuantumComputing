/-
Astrolabe-QEC E₈ — Niveau 1 (Temporel 8 tranches sur qubit unique, cible Boson 4 / Alice & Bob)
SocrateAI Lab — Module Lean 4 autonome, sans dépendance lourde (Tier A : 0 sorry, 0 axiome ad hoc)

Contenu certifié au noyau Lean 4 :
1. Décodeur complet Conway-Sloane `decodeE8Int` (échelle entière S = 4, zéro flottant, zéro multiplication
   via additions/décalages et table bornée `{0, 1, 4, 9, 16}` comparant les cosets `D₈` et `D₈ + 1/2·1`).
2. Théorème d'optimalité euclidienne globale `decodeE8Int_optimal` :
   pour tout point `w` du réseau `E₈` (représenté en unités demi-entières `w = 2 x_réel ∈ 2 E₈`),
   `distSqE8 y (decodeE8Int y) ≤ distSqE8 y w`.
3. Théorèmes de robustesse temporelle sur 8 tranches d'une lecture IQ :
   - Tout point propre `w ∈ 2 E₈` affecté par un parasite isolé sur 1 seule tranche (`|δ| ≤ 2`)
     est restauré intact : `decodeE8Int (addVec (scale2 w) (singleSliceGlitch k δ)) = w`.
   - Témoin de vulnérabilité du seuillage dur sur la moyenne face à un pic isolé fort (`+18`), là où
     le vote majoritaire des tranches décodées sur `E₈` conserve l'état logique.
   - Une bascule persistante en milieu de mesure (`t = 4`) est projetée sur une racine paroi-de-domaine de `E₈`
     dont la signature temporelle `(temporalHalfDiff, temporalVariation) = (±8, 2)` est strictement séparable
     des états propres stationnaires `(0, 0)` (même sous parasite isolé) et s'effondre sous permutation
     temporelle alternée `(0, 14)`.
-/
namespace SocrateAI.AstrolabeQEC.Temporal8

/-! ============================================================================
1. VECTEURS 8-TRANCHES & GÉOMÉTRIE ENTIÈRE DU RÉSEAU E₈ (ÉCHELLE S = 4)
============================================================================ -/

structure Vec8 where
  x0 : Int
  x1 : Int
  x2 : Int
  x3 : Int
  x4 : Int
  x5 : Int
  x6 : Int
  x7 : Int
  deriving DecidableEq, Repr

def Vec8.sum (v : Vec8) : Int :=
  v.x0 + v.x1 + v.x2 + v.x3 + v.x4 + v.x5 + v.x6 + v.x7

def Vec8.isEvenParity (v : Vec8) : Prop :=
  v.sum % 2 = 0

def doubleInt (z : Int) : Int := z + z
def quadInt (z : Int) : Int := (z + z) + (z + z)

def scale2 (u : Vec8) : Vec8 :=
  ⟨doubleInt u.x0, doubleInt u.x1, doubleInt u.x2, doubleInt u.x3,
   doubleInt u.x4, doubleInt u.x5, doubleInt u.x6, doubleInt u.x7⟩

def shift1 (v : Vec8) : Vec8 :=
  ⟨v.x0 + 1, v.x1 + 1, v.x2 + 1, v.x3 + 1,
   v.x4 + 1, v.x5 + 1, v.x6 + 1, v.x7 + 1⟩

def sub2All (y : Vec8) : Vec8 :=
  ⟨y.x0 - 2, y.x1 - 2, y.x2 - 2, y.x3 - 2,
   y.x4 - 2, y.x5 - 2, y.x6 - 2, y.x7 - 2⟩

def addVec (a b : Vec8) : Vec8 :=
  ⟨a.x0 + b.x0, a.x1 + b.x1, a.x2 + b.x2, a.x3 + b.x3,
   a.x4 + b.x4, a.x5 + b.x5, a.x6 + b.x6, a.x7 + b.x7⟩

def InD8EvenHalf (w : Vec8) : Prop :=
  (w.x0 % 2 = 0 ∧ w.x1 % 2 = 0 ∧ w.x2 % 2 = 0 ∧ w.x3 % 2 = 0 ∧
   w.x4 % 2 = 0 ∧ w.x5 % 2 = 0 ∧ w.x6 % 2 = 0 ∧ w.x7 % 2 = 0) ∧
  w.sum % 4 = 0

def InD8OddHalf (w : Vec8) : Prop :=
  (w.x0 % 2 ≠ 0 ∧ w.x1 % 2 ≠ 0 ∧ w.x2 % 2 ≠ 0 ∧ w.x3 % 2 ≠ 0 ∧
   w.x4 % 2 ≠ 0 ∧ w.x5 % 2 ≠ 0 ∧ w.x6 % 2 ≠ 0 ∧ w.x7 % 2 ≠ 0) ∧
  w.sum % 4 = 0

/-- Appartenance exacte au réseau `E₈` en coordonnées demi-entières (`w ∈ 2 E₈`). -/
def InE8Half (w : Vec8) : Prop :=
  InD8EvenHalf w ∨ InD8OddHalf w

/-- Équivalence algébrique exacte entre `InE8Half` et l'union des deux cosets `D₈ ∪ (D₈ + 1/2·1)`. -/
theorem inE8Half_iff_cosets (w : Vec8) :
    InE8Half w ↔
      (∃ u : Vec8, u.isEvenParity ∧ w = scale2 u) ∨
      (∃ u : Vec8, u.isEvenParity ∧ w = shift1 (scale2 u)) := by
  constructor
  · rcases w with ⟨w0, w1, w2, w3, w4, w5, w6, w7⟩
    intro hw
    rcases hw with ⟨⟨h0, h1, h2, h3, h4, h5, h6, h7⟩, hsum⟩ | ⟨⟨h0, h1, h2, h3, h4, h5, h6, h7⟩, hsum⟩
    · left
      refine ⟨⟨w0 / 2, w1 / 2, w2 / 2, w3 / 2, w4 / 2, w5 / 2, w6 / 2, w7 / 2⟩, ?_, ?_⟩
      · unfold Vec8.isEvenParity Vec8.sum at *; dsimp only at *; omega
      · unfold scale2 doubleInt; dsimp only at *; congr 1 <;> omega
    · right
      refine ⟨⟨(w0 - 1) / 2, (w1 - 1) / 2, (w2 - 1) / 2, (w3 - 1) / 2,
               (w4 - 1) / 2, (w5 - 1) / 2, (w6 - 1) / 2, (w7 - 1) / 2⟩, ?_, ?_⟩
      · unfold Vec8.isEvenParity Vec8.sum at *; dsimp only at *; omega
      · unfold shift1 scale2 doubleInt; dsimp only at *; congr 1 <;> omega
  · intro hcos
    rcases hcos with ⟨⟨u0, u1, u2, u3, u4, u5, u6, u7⟩, hu, rfl⟩ | ⟨⟨u0, u1, u2, u3, u4, u5, u6, u7⟩, hu, rfl⟩
    · left
      unfold Vec8.isEvenParity Vec8.sum at hu
      unfold InD8EvenHalf scale2 doubleInt Vec8.sum
      dsimp only at *
      refine ⟨⟨by omega, by omega, by omega, by omega, by omega, by omega, by omega, by omega⟩, by omega⟩
    · right
      unfold Vec8.isEvenParity Vec8.sum at hu
      unfold InD8OddHalf shift1 scale2 doubleInt Vec8.sum
      dsimp only at *
      refine ⟨⟨by omega, by omega, by omega, by omega, by omega, by omega, by omega, by omega⟩, by omega⟩

/-- Distance euclidienne carrée exacte à l'échelle `S = 4` : `∑ (y_i - 2 w_i)²`. -/
def sqInt (z : Int) : Int := z * z

def distSqE8 (y w : Vec8) : Int :=
  sqInt (y.x0 - 2 * w.x0) + sqInt (y.x1 - 2 * w.x1) +
  sqInt (y.x2 - 2 * w.x2) + sqInt (y.x3 - 2 * w.x3) +
  sqInt (y.x4 - 2 * w.x4) + sqInt (y.x5 - 2 * w.x5) +
  sqInt (y.x6 - 2 * w.x6) + sqInt (y.x7 - 2 * w.x7)

/-! ============================================================================
2. DÉCODEUR CONWAY-SLOANE COMPLET `decodeE8Int` (ZÉRO FLOTTANT, ZÉRO MULTIPLIEUR)
============================================================================ -/

def roundDiv4 (y : Int) : Int :=
  if y ≥ 0 then (y + 2) / 4 else -((-y + 2) / 4)

def absInt (z : Int) : Int :=
  if z ≥ 0 then z else -z

def roundErr4 (y : Int) : Int :=
  y - quadInt (roundDiv4 y)

def flipStep (err : Int) : Int :=
  if err ≥ 0 then 1 else -1

def argmaxAbsErr (e : Vec8) : Fin 8 :=
  let c0 := ((0 : Fin 8), absInt e.x0)
  let c1 := if absInt e.x1 > c0.2 then ((1 : Fin 8), absInt e.x1) else c0
  let c2 := if absInt e.x2 > c1.2 then ((2 : Fin 8), absInt e.x2) else c1
  let c3 := if absInt e.x3 > c2.2 then ((3 : Fin 8), absInt e.x3) else c2
  let c4 := if absInt e.x4 > c3.2 then ((4 : Fin 8), absInt e.x4) else c3
  let c5 := if absInt e.x5 > c4.2 then ((5 : Fin 8), absInt e.x5) else c4
  let c6 := if absInt e.x6 > c5.2 then ((6 : Fin 8), absInt e.x6) else c5
  let c7 := if absInt e.x7 > c6.2 then ((7 : Fin 8), absInt e.x7) else c6
  c7.1

def coordAt (v : Vec8) (idx : Fin 8) : Int :=
  match idx with
  | ⟨0, _⟩ => v.x0 | ⟨1, _⟩ => v.x1 | ⟨2, _⟩ => v.x2 | ⟨3, _⟩ => v.x3
  | ⟨4, _⟩ => v.x4 | ⟨5, _⟩ => v.x5 | ⟨6, _⟩ => v.x6 | ⟨7, _⟩ => v.x7

def flipCoord (v : Vec8) (idx : Fin 8) (d : Int) : Vec8 :=
  match idx with
  | ⟨0, _⟩ => { v with x0 := v.x0 + d }
  | ⟨1, _⟩ => { v with x1 := v.x1 + d }
  | ⟨2, _⟩ => { v with x2 := v.x2 + d }
  | ⟨3, _⟩ => { v with x3 := v.x3 + d }
  | ⟨4, _⟩ => { v with x4 := v.x4 + d }
  | ⟨5, _⟩ => { v with x5 := v.x5 + d }
  | ⟨6, _⟩ => { v with x6 := v.x6 + d }
  | ⟨7, _⟩ => { v with x7 := v.x7 + d }

def roundVec4 (y : Vec8) : Vec8 :=
  ⟨roundDiv4 y.x0, roundDiv4 y.x1, roundDiv4 y.x2, roundDiv4 y.x3,
   roundDiv4 y.x4, roundDiv4 y.x5, roundDiv4 y.x6, roundDiv4 y.x7⟩

def errVec4 (y : Vec8) : Vec8 :=
  ⟨roundErr4 y.x0, roundErr4 y.x1, roundErr4 y.x2, roundErr4 y.x3,
   roundErr4 y.x4, roundErr4 y.x5, roundErr4 y.x6, roundErr4 y.x7⟩

/-- Décodeur `D₈` sans multiplication. -/
def decodeD8Int (y : Vec8) : Vec8 :=
  let q := roundVec4 y
  if q.sum % 2 == 0 then
    q
  else
    let e := errVec4 y
    let idx := argmaxAbsErr e
    flipCoord q idx (flipStep (coordAt e idx))

/-- Table matérielle à 5 entrées `{0, 1, 4, 9, 16}` (0 multiplieur, 0 bloc DSP). -/
def sqLut5Hw (r : Int) : Int :=
  let a := absInt r
  if a == 0 then 0
  else if a == 1 then 1
  else if a == 2 then 4
  else if a == 3 then 9
  else 16

def distSqLutHw (y w : Vec8) : Int :=
  sqLut5Hw (y.x0 - doubleInt w.x0) + sqLut5Hw (y.x1 - doubleInt w.x1) +
  sqLut5Hw (y.x2 - doubleInt w.x2) + sqLut5Hw (y.x3 - doubleInt w.x3) +
  sqLut5Hw (y.x4 - doubleInt w.x4) + sqLut5Hw (y.x5 - doubleInt w.x5) +
  sqLut5Hw (y.x6 - doubleInt w.x6) + sqLut5Hw (y.x7 - doubleInt w.x7)

/-- Décodeur Conway-Sloane `E₈` complet sans aucune multiplication (`0` FPU, `0` multiplieur entier). -/
def decodeE8Int (y : Vec8) : Vec8 :=
  let wEven := scale2 (decodeD8Int y)
  let wOdd  := shift1 (scale2 (decodeD8Int (sub2All y)))
  if distSqLutHw y wEven ≤ distSqLutHw y wOdd then wEven else wOdd

/-! ============================================================================
3. PREUVE D'APPARTENANCE À E₈ ET D'OPTIMALITÉ EUCLIDIENNE GLOBALE
============================================================================ -/

theorem sum_flipCoord (v : Vec8) (idx : Fin 8) (d : Int) :
    (flipCoord v idx d).sum = v.sum + d := by
  rcases idx with ⟨n, hn⟩
  match n, hn with
  | 0, _ | 1, _ | 2, _ | 3, _ | 4, _ | 5, _ | 6, _ | 7, _ =>
      dsimp only [flipCoord, Vec8.sum]; omega
  | k + 8, hn => omega

theorem decodeD8Int_even (y : Vec8) : (decodeD8Int y).isEvenParity := by
  unfold decodeD8Int Vec8.isEvenParity
  dsimp only
  split
  · next h => exact beq_iff_eq.mp h
  · next h =>
      have hneq : (roundVec4 y).sum % 2 ≠ 0 := by
        intro heq; exact h (beq_iff_eq.mpr heq)
      rw [sum_flipCoord]
      unfold flipStep
      split <;> omega

/-- `decodeE8Int y` appartient toujours au réseau `E₈` (`InE8Half`). -/
theorem decodeE8Int_in_E8 (y : Vec8) : InE8Half (decodeE8Int y) := by
  rw [inE8Half_iff_cosets]
  unfold decodeE8Int
  dsimp only
  split
  · left; exact ⟨decodeD8Int y, decodeD8Int_even y, rfl⟩
  · right; exact ⟨decodeD8Int (sub2All y), decodeD8Int_even (sub2All y), rfl⟩

/-- Borne fondamentale du résidu d'arrondi : `|y - 4 roundDiv4 y| ≤ 2`. -/
theorem roundErr4_bounds (y : Int) : -2 ≤ roundErr4 y ∧ roundErr4 y ≤ 2 := by
  unfold roundErr4 quadInt roundDiv4
  split <;> omega

theorem unflipped_err_abs_le_4 (y : Int) :
    -4 ≤ y - 4 * roundDiv4 y ∧ y - 4 * roundDiv4 y ≤ 4 := by
  have hb := roundErr4_bounds y
  unfold roundErr4 quadInt at hb
  omega

/-- Tout résidu borné par 4 est évalué sans approximation par la LUT matérielle `{0,1,4,9,16}`. -/
theorem sqLut5Hw_eq_sqInt_of_abs_le_4 (r : Int) (h : -4 ≤ r ∧ r ≤ 4) :
    sqLut5Hw r = sqInt r := by
  have hcases : r = -4 ∨ r = -3 ∨ r = -2 ∨ r = -1 ∨ r = 0 ∨ r = 1 ∨ r = 2 ∨ r = 3 ∨ r = 4 := by omega
  rcases hcases with rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl <;> decide

theorem flipped_err_abs_le_4 (y : Int) :
    -4 ≤ y - 4 * (roundDiv4 y + flipStep (roundErr4 y)) ∧
    y - 4 * (roundDiv4 y + flipStep (roundErr4 y)) ≤ 4 := by
  have hb := roundErr4_bounds y
  unfold flipStep roundErr4 quadInt at *
  split <;> omega

/-- Coût exact d'une bascule de parité ±1 sur une coordonnée : `+ 8 * (2 - |err|)`. -/
theorem sq_flipStep_cost (y : Int) :
    sqInt (y - 4 * (roundDiv4 y + flipStep (roundErr4 y))) =
    sqInt (y - 4 * roundDiv4 y) + 8 * (2 - absInt (roundErr4 y)) := by
  have hb := roundErr4_bounds y
  have heq : y - 4 * roundDiv4 y = roundErr4 y := by unfold roundErr4 quadInt; omega
  have hrew : y - 4 * (roundDiv4 y + flipStep (roundErr4 y)) =
              roundErr4 y - 4 * flipStep (roundErr4 y) := by
    unfold roundErr4 quadInt; omega
  rw [hrew, heq]
  generalize roundErr4 y = e at hb
  have hcases : e = -2 ∨ e = -1 ∨ e = 0 ∨ e = 1 ∨ e = 2 := by omega
  rcases hcases with rfl | rfl | rfl | rfl | rfl <;> decide

/-- Monotonie élémentaire du carré entier hors de `[-5, 5]`. -/
theorem sqInt_ge_36_of_ge_6 (z : Int) (hz : z ≥ 6 ∨ z ≤ -6) : sqInt z ≥ 36 := by
  unfold sqInt
  rcases hz with h | h
  · have k_nonneg : 0 ≤ z - 6 := by omega
    have prod_nonneg : 0 ≤ (z - 6) * (z - 6) := Int.mul_nonneg k_nonneg k_nonneg
    have expand : (z - 6) * (z - 6) = z * z - 12 * z + 36 := by
      rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]
      omega
    omega
  · have k_nonneg : 0 ≤ -6 - z := by omega
    have prod_nonneg : 0 ≤ (-6 - z) * (-6 - z) := Int.mul_nonneg k_nonneg k_nonneg
    have expand : (-6 - z) * (-6 - z) = 36 + 12 * z + z * z := by
      rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]
      omega
    omega

/-- Optimalité coordonnée par coordonnée de `roundDiv4` et minoration du saut `u ≠ roundDiv4 y`. -/
theorem coord_roundDiv4_optimal (y u : Int) :
    sqInt (y - 4 * roundDiv4 y) ≤ sqInt (y - 4 * u) ∧
    (u ≠ roundDiv4 y →
      sqInt (y - 4 * roundDiv4 y) + 8 * (2 - absInt (roundErr4 y)) ≤ sqInt (y - 4 * u)) := by
  have hb := roundErr4_bounds y
  have heq : y - 4 * roundDiv4 y = roundErr4 y := by unfold roundErr4 quadInt; omega
  have hrew : y - 4 * u = roundErr4 y - 4 * (u - roundDiv4 y) := by
    unfold roundErr4 quadInt; omega
  have hne_iff : u ≠ roundDiv4 y ↔ (u - roundDiv4 y) ≠ 0 := by omega
  rw [heq, hrew, hne_iff]
  generalize roundErr4 y = e at hb
  generalize u - roundDiv4 y = d
  have he_cases : e = -2 ∨ e = -1 ∨ e = 0 ∨ e = 1 ∨ e = 2 := by omega
  have hd_cases : d = 0 ∨ d = 1 ∨ d = -1 ∨ d ≥ 2 ∨ d ≤ -2 := by omega
  rcases hd_cases with rfl | rfl | rfl | hdge2 | hdle2
  · constructor
    · rcases he_cases with rfl | rfl | rfl | rfl | rfl <;> decide
    · intro hne; exfalso; exact hne rfl
  · constructor
    · rcases he_cases with rfl | rfl | rfl | rfl | rfl <;> decide
    · intro _; rcases he_cases with rfl | rfl | rfl | rfl | rfl <;> decide
  · constructor
    · rcases he_cases with rfl | rfl | rfl | rfl | rfl <;> decide
    · intro _; rcases he_cases with rfl | rfl | rfl | rfl | rfl <;> decide
  · have hz : e - 4 * d ≥ 6 ∨ e - 4 * d ≤ -6 := by right; omega
    have h36 := sqInt_ge_36_of_ge_6 (e - 4 * d) hz
    have he_ub : sqInt e + 8 * (2 - absInt e) ≤ 20 ∧ 0 ≤ 8 * (2 - absInt e) := by
      rcases he_cases with rfl | rfl | rfl | rfl | rfl <;> decide
    omega
  · have hz : e - 4 * d ≥ 6 ∨ e - 4 * d ≤ -6 := by left; omega
    have h36 := sqInt_ge_36_of_ge_6 (e - 4 * d) hz
    have he_ub : sqInt e + 8 * (2 - absInt e) ≤ 20 ∧ 0 ≤ 8 * (2 - absInt e) := by
      rcases he_cases with rfl | rfl | rfl | rfl | rfl <;> decide
    omega

/-- `argmaxAbsErr` maximise `|e_i|` sur les 8 tranches. -/
theorem argmaxAbsErr_ge_all (e : Vec8) :
    absInt e.x0 ≤ absInt (coordAt e (argmaxAbsErr e)) ∧
    absInt e.x1 ≤ absInt (coordAt e (argmaxAbsErr e)) ∧
    absInt e.x2 ≤ absInt (coordAt e (argmaxAbsErr e)) ∧
    absInt e.x3 ≤ absInt (coordAt e (argmaxAbsErr e)) ∧
    absInt e.x4 ≤ absInt (coordAt e (argmaxAbsErr e)) ∧
    absInt e.x5 ≤ absInt (coordAt e (argmaxAbsErr e)) ∧
    absInt e.x6 ≤ absInt (coordAt e (argmaxAbsErr e)) ∧
    absInt e.x7 ≤ absInt (coordAt e (argmaxAbsErr e)) := by
  unfold argmaxAbsErr
  dsimp only
  split <;> split <;> split <;> split <;> split <;> split <;> split <;>
    dsimp only [coordAt] <;> omega

/-- La LUT matérielle `{0,1,4,9,16}` coïncide avec la distance euclidienne exacte sur `scale2 (decodeD8Int y)`. -/
theorem distSqLutHw_eq_even (y : Vec8) :
    distSqLutHw y (scale2 (decodeD8Int y)) = distSqE8 y (scale2 (decodeD8Int y)) := by
  unfold distSqLutHw distSqE8 decodeD8Int
  dsimp only
  have h2 : ∀ z : Int, doubleInt (doubleInt z) = 4 * z := by intro z; unfold doubleInt; omega
  have h2' : ∀ z : Int, 2 * doubleInt z = 4 * z := by intro z; unfold doubleInt; omega
  have hb0 := unflipped_err_abs_le_4 y.x0; have hb1 := unflipped_err_abs_le_4 y.x1
  have hb2 := unflipped_err_abs_le_4 y.x2; have hb3 := unflipped_err_abs_le_4 y.x3
  have hb4 := unflipped_err_abs_le_4 y.x4; have hb5 := unflipped_err_abs_le_4 y.x5
  have hb6 := unflipped_err_abs_le_4 y.x6; have hb7 := unflipped_err_abs_le_4 y.x7
  have hf0 := flipped_err_abs_le_4 y.x0; have hf1 := flipped_err_abs_le_4 y.x1
  have hf2 := flipped_err_abs_le_4 y.x2; have hf3 := flipped_err_abs_le_4 y.x3
  have hf4 := flipped_err_abs_le_4 y.x4; have hf5 := flipped_err_abs_le_4 y.x5
  have hf6 := flipped_err_abs_le_4 y.x6; have hf7 := flipped_err_abs_le_4 y.x7
  split
  · dsimp only [scale2, roundVec4]
    simp only [h2, h2']
    rw [sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb0, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb1,
        sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb2, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb3,
        sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb4, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb5,
        sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb6, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb7]
  · generalize hidx : argmaxAbsErr (errVec4 y) = idx
    rcases idx with ⟨n, hn⟩
    match n, hn with
    | 0, _ =>
        dsimp only [flipCoord, scale2, roundVec4, errVec4, coordAt]; simp only [h2, h2']
        rw [sqLut5Hw_eq_sqInt_of_abs_le_4 _ hf0, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb1,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb2, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb3,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb4, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb5,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb6, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb7]
    | 1, _ =>
        dsimp only [flipCoord, scale2, roundVec4, errVec4, coordAt]; simp only [h2, h2']
        rw [sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb0, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hf1,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb2, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb3,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb4, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb5,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb6, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb7]
    | 2, _ =>
        dsimp only [flipCoord, scale2, roundVec4, errVec4, coordAt]; simp only [h2, h2']
        rw [sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb0, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb1,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hf2, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb3,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb4, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb5,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb6, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb7]
    | 3, _ =>
        dsimp only [flipCoord, scale2, roundVec4, errVec4, coordAt]; simp only [h2, h2']
        rw [sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb0, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb1,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb2, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hf3,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb4, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb5,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb6, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb7]
    | 4, _ =>
        dsimp only [flipCoord, scale2, roundVec4, errVec4, coordAt]; simp only [h2, h2']
        rw [sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb0, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb1,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb2, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb3,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hf4, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb5,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb6, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb7]
    | 5, _ =>
        dsimp only [flipCoord, scale2, roundVec4, errVec4, coordAt]; simp only [h2, h2']
        rw [sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb0, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb1,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb2, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb3,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb4, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hf5,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb6, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb7]
    | 6, _ =>
        dsimp only [flipCoord, scale2, roundVec4, errVec4, coordAt]; simp only [h2, h2']
        rw [sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb0, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb1,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb2, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb3,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb4, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb5,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hf6, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb7]
    | 7, _ =>
        dsimp only [flipCoord, scale2, roundVec4, errVec4, coordAt]; simp only [h2, h2']
        rw [sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb0, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb1,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb2, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb3,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb4, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb5,
            sqLut5Hw_eq_sqInt_of_abs_le_4 _ hb6, sqLut5Hw_eq_sqInt_of_abs_le_4 _ hf7]
    | k + 8, hn => omega

/-- Identité de décalage pour le coset impair `D₈ + 1/2·1`. -/
theorem distSq_shift1_eq_sub2All (y u : Vec8) :
    distSqLutHw y (shift1 (scale2 u)) = distSqLutHw (sub2All y) (scale2 u) ∧
    distSqE8 y (shift1 (scale2 u)) = distSqE8 (sub2All y) (scale2 u) := by
  have hl : ∀ a b : Int, a - doubleInt (doubleInt b + 1) = (a - 2) - doubleInt (doubleInt b) := by
    intro a b; unfold doubleInt; omega
  have hr : ∀ a b : Int, a - 2 * (doubleInt b + 1) = (a - 2) - 2 * doubleInt b := by
    intro a b; unfold doubleInt; omega
  constructor
  · unfold distSqLutHw shift1 scale2 sub2All; dsimp only; simp only [hl]
  · unfold distSqE8 shift1 scale2 sub2All; dsimp only; simp only [hr]

theorem distSqLutHw_eq_odd (y : Vec8) :
    distSqLutHw y (shift1 (scale2 (decodeD8Int (sub2All y)))) =
    distSqE8 y (shift1 (scale2 (decodeD8Int (sub2All y)))) := by
  have hs := distSq_shift1_eq_sub2All y (decodeD8Int (sub2All y))
  rw [hs.1, hs.2]
  exact distSqLutHw_eq_even (sub2All y)

/-- Optimalité euclidienne globale de `decodeD8Int` sur tout `u ∈ D₈`. -/
theorem decodeD8Int_optimal (y u : Vec8) (hu : u.isEvenParity) :
    distSqE8 y (scale2 (decodeD8Int y)) ≤ distSqE8 y (scale2 u) := by
  have h2 : ∀ z : Int, 2 * doubleInt z = 4 * z := by intro z; unfold doubleInt; omega
  have c0 := coord_roundDiv4_optimal y.x0 u.x0
  have c1 := coord_roundDiv4_optimal y.x1 u.x1
  have c2 := coord_roundDiv4_optimal y.x2 u.x2
  have c3 := coord_roundDiv4_optimal y.x3 u.x3
  have c4 := coord_roundDiv4_optimal y.x4 u.x4
  have c5 := coord_roundDiv4_optimal y.x5 u.x5
  have c6 := coord_roundDiv4_optimal y.x6 u.x6
  have c7 := coord_roundDiv4_optimal y.x7 u.x7
  unfold decodeD8Int
  dsimp only
  split
  · dsimp only [distSqE8, scale2, roundVec4]
    simp only [h2]
    omega
  · next h_odd =>
      have hq_odd : (roundVec4 y).sum % 2 ≠ 0 := by
        intro heq; exact h_odd (beq_iff_eq.mpr heq)
      have hdiff : u.x0 ≠ roundDiv4 y.x0 ∨ u.x1 ≠ roundDiv4 y.x1 ∨
                   u.x2 ≠ roundDiv4 y.x2 ∨ u.x3 ≠ roundDiv4 y.x3 ∨
                   u.x4 ≠ roundDiv4 y.x4 ∨ u.x5 ≠ roundDiv4 y.x5 ∨
                   u.x6 ≠ roundDiv4 y.x6 ∨ u.x7 ≠ roundDiv4 y.x7 := by
        unfold Vec8.isEvenParity Vec8.sum at hu
        unfold roundVec4 Vec8.sum at hq_odd
        dsimp only at hq_odd
        omega
      have hmax := argmaxAbsErr_ge_all (errVec4 y)
      generalize hidx : argmaxAbsErr (errVec4 y) = idx
      rw [hidx] at hmax
      dsimp only [errVec4] at hmax
      have hf0 := sq_flipStep_cost y.x0; have hf1 := sq_flipStep_cost y.x1
      have hf2 := sq_flipStep_cost y.x2; have hf3 := sq_flipStep_cost y.x3
      have hf4 := sq_flipStep_cost y.x4; have hf5 := sq_flipStep_cost y.x5
      have hf6 := sq_flipStep_cost y.x6; have hf7 := sq_flipStep_cost y.x7
      have hcost_eq :
          distSqE8 y (scale2 (flipCoord (roundVec4 y) idx (flipStep (coordAt (errVec4 y) idx)))) =
          distSqE8 y (scale2 (roundVec4 y)) + 8 * (2 - absInt (coordAt (errVec4 y) idx)) := by
        rcases idx with ⟨n, hn⟩
        match n, hn with
        | 0, _ | 1, _ | 2, _ | 3, _ | 4, _ | 5, _ | 6, _ | 7, _ =>
            dsimp only [distSqE8, scale2, flipCoord, roundVec4, errVec4, coordAt]
            simp only [h2]
            omega
        | k + 8, hn => omega
      rw [hcost_eq]
      have hmax_bound :
          absInt (roundErr4 y.x0) ≤ absInt (coordAt (errVec4 y) idx) ∧
          absInt (roundErr4 y.x1) ≤ absInt (coordAt (errVec4 y) idx) ∧
          absInt (roundErr4 y.x2) ≤ absInt (coordAt (errVec4 y) idx) ∧
          absInt (roundErr4 y.x3) ≤ absInt (coordAt (errVec4 y) idx) ∧
          absInt (roundErr4 y.x4) ≤ absInt (coordAt (errVec4 y) idx) ∧
          absInt (roundErr4 y.x5) ≤ absInt (coordAt (errVec4 y) idx) ∧
          absInt (roundErr4 y.x6) ≤ absInt (coordAt (errVec4 y) idx) ∧
          absInt (roundErr4 y.x7) ≤ absInt (coordAt (errVec4 y) idx) := hmax
      dsimp only [distSqE8, scale2, roundVec4]
      simp only [h2]
      rcases hdiff with h0 | h1 | h2d | h3 | h4 | h5 | h6 | h7
      · have s := c0.2 h0; omega
      · have s := c1.2 h1; omega
      · have s := c2.2 h2d; omega
      · have s := c3.2 h3; omega
      · have s := c4.2 h4; omega
      · have s := c5.2 h5; omega
      · have s := c6.2 h6; omega
      · have s := c7.2 h7; omega

/-- THÉORÈME MAJEUR 1 (Optimalité Euclidienne Globale sur E₈) :
Pour toute mesure 8-tranches `y` et tout point `w` du réseau `E₈` (`InE8Half w`),
le décodeur entier sans multiplication `decodeE8Int y` minimise la distance euclidienne carrée. -/
theorem decodeE8Int_optimal (y w : Vec8) (hw : InE8Half w) :
    distSqE8 y (decodeE8Int y) ≤ distSqE8 y w := by
  rw [inE8Half_iff_cosets] at hw
  unfold decodeE8Int
  dsimp only
  have hev := distSqLutHw_eq_even y
  have hod := distSqLutHw_eq_odd y
  rcases hw with ⟨u, hu, rfl⟩ | ⟨u, hu, rfl⟩
  · have hopt := decodeD8Int_optimal y u hu
    split <;> omega
  · have hs_cand := (distSq_shift1_eq_sub2All y (decodeD8Int (sub2All y))).2
    have hs_u    := (distSq_shift1_eq_sub2All y u).2
    have hopt    := decodeD8Int_optimal (sub2All y) u hu
    split <;> omega

/-! ============================================================================
4. THÉORÈMES DE ROBUSTESSE TEMPORELLE SUR 8 TRANCHES (PARASITE ISOLÉ VS SAUT)
============================================================================ -/

/-- Parasite transitoire isolé d'amplitude `δ` affectant une seule tranche temporelle `k ∈ Fin 8`. -/
def singleSliceGlitch (k : Fin 8) (δ : Int) : Vec8 :=
  match k with
  | ⟨0, _⟩ => ⟨δ, 0, 0, 0, 0, 0, 0, 0⟩
  | ⟨1, _⟩ => ⟨0, δ, 0, 0, 0, 0, 0, 0⟩
  | ⟨2, _⟩ => ⟨0, 0, δ, 0, 0, 0, 0, 0⟩
  | ⟨3, _⟩ => ⟨0, 0, 0, δ, 0, 0, 0, 0⟩
  | ⟨4, _⟩ => ⟨0, 0, 0, 0, δ, 0, 0, 0⟩
  | ⟨5, _⟩ => ⟨0, 0, 0, 0, 0, δ, 0, 0⟩
  | ⟨6, _⟩ => ⟨0, 0, 0, 0, 0, 0, δ, 0⟩
  | ⟨7, _⟩ => ⟨0, 0, 0, 0, 0, 0, 0, δ⟩

theorem sqInt_nonneg (z : Int) : 0 ≤ sqInt z := by
  unfold sqInt
  by_cases h : 0 ≤ z
  · exact Int.mul_nonneg h h
  · have hn : 0 ≤ -z := by omega
    have hp := Int.mul_nonneg hn hn
    have heq : (-z) * (-z) = z * z := by
      rw [Int.neg_mul, Int.mul_neg, Int.neg_neg]
    omega

theorem sqInt_ge_4_of_abs_ge_2 (z : Int) (hz : z ≥ 2 ∨ z ≤ -2) : 4 ≤ sqInt z := by
  unfold sqInt
  rcases hz with h | h
  · have hk : 0 ≤ z - 2 := by omega
    have hp := Int.mul_nonneg hk hk
    have hex : (z - 2) * (z - 2) = z * z - 4 * z + 4 := by
      rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]; omega
    omega
  · have hk : 0 ≤ -2 - z := by omega
    have hp := Int.mul_nonneg hk hk
    have hex : (-2 - z) * (-2 - z) = 4 + 4 * z + z * z := by
      rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]; omega
    omega

theorem sqInt_ge_16_of_abs_ge_4 (z : Int) (hz : z ≥ 4 ∨ z ≤ -4) : 16 ≤ sqInt z := by
  unfold sqInt
  rcases hz with h | h
  · have hk : 0 ≤ z - 4 := by omega
    have hp := Int.mul_nonneg hk hk
    have hex : (z - 4) * (z - 4) = z * z - 8 * z + 16 := by
      rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]; omega
    omega
  · have hk : 0 ≤ -4 - z := by omega
    have hp := Int.mul_nonneg hk hk
    have hex : (-4 - z) * (-4 - z) = 16 + 8 * z + z * z := by
      rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]; omega
    omega

theorem sqInt_odd_mul2_ge_4 (d : Int) (hodd : d % 2 ≠ 0) : 4 ≤ sqInt (0 - 2 * d) := by
  have hz : (0 - 2 * d) ≥ 2 ∨ (0 - 2 * d) ≤ -2 := by omega
  exact sqInt_ge_4_of_abs_ge_2 (0 - 2 * d) hz

theorem sqInt_even_nonzero_mul2_ge_16 (d : Int) (heven : d % 2 = 0) (hne : d ≠ 0) :
    16 ≤ sqInt (0 - 2 * d) := by
  have hz : (0 - 2 * d) ≥ 4 ∨ (0 - 2 * d) ≤ -4 := by omega
  exact sqInt_ge_16_of_abs_ge_4 (0 - 2 * d) hz

theorem sqInt_div4_nonzero_glitch_ge_36 (δ d : Int) (hδ : -2 ≤ δ ∧ δ ≤ 2)
    (hdiv4 : d % 4 = 0) (hne : d ≠ 0) : 36 ≤ sqInt (δ - 2 * d) := by
  have hz : δ - 2 * d ≥ 6 ∨ δ - 2 * d ≤ -6 := by omega
  exact sqInt_ge_36_of_ge_6 (δ - 2 * d) hz

/-- Lemme générique à 8 coordonnées paires : si le vecteur pair `(d_active, r1..r7)` est non nul et de somme
multiple de 4, alors `(δ - 2 d_active)² + ∑_{j=1}^7 (0 - 2 r_j)² ≥ 16 > 4 ≥ δ²`. -/
theorem even_8tuple_glitch_ge_16
    (δ da r1 r2 r3 r4 r5 r6 r7 : Int)
    (hδ : -2 ≤ δ ∧ δ ≤ 2)
    (ea : da % 2 = 0) (e1 : r1 % 2 = 0) (e2 : r2 % 2 = 0) (e3 : r3 % 2 = 0)
    (e4 : r4 % 2 = 0) (e5 : r5 % 2 = 0) (e6 : r6 % 2 = 0) (e7 : r7 % 2 = 0)
    (hsum4 : (da + r1 + r2 + r3 + r4 + r5 + r6 + r7) % 4 = 0)
    (hnz : da ≠ 0 ∨ r1 ≠ 0 ∨ r2 ≠ 0 ∨ r3 ≠ 0 ∨ r4 ≠ 0 ∨ r5 ≠ 0 ∨ r6 ≠ 0 ∨ r7 ≠ 0) :
    16 ≤ sqInt (δ - 2 * da) + sqInt (0 - 2 * r1) + sqInt (0 - 2 * r2) + sqInt (0 - 2 * r3) +
         sqInt (0 - 2 * r4) + sqInt (0 - 2 * r5) + sqInt (0 - 2 * r6) + sqInt (0 - 2 * r7) := by
  have nna := sqInt_nonneg (δ - 2 * da)
  have n1 := sqInt_nonneg (0 - 2 * r1); have n2 := sqInt_nonneg (0 - 2 * r2)
  have n3 := sqInt_nonneg (0 - 2 * r3); have n4 := sqInt_nonneg (0 - 2 * r4)
  have n5 := sqInt_nonneg (0 - 2 * r5); have n6 := sqInt_nonneg (0 - 2 * r6)
  have n7 := sqInt_nonneg (0 - 2 * r7)
  by_cases h1 : r1 ≠ 0
  · have b := sqInt_even_nonzero_mul2_ge_16 r1 e1 h1; omega
  · by_cases h2 : r2 ≠ 0
    · have b := sqInt_even_nonzero_mul2_ge_16 r2 e2 h2; omega
    · by_cases h3 : r3 ≠ 0
      · have b := sqInt_even_nonzero_mul2_ge_16 r3 e3 h3; omega
      · by_cases h4 : r4 ≠ 0
        · have b := sqInt_even_nonzero_mul2_ge_16 r4 e4 h4; omega
        · by_cases h5 : r5 ≠ 0
          · have b := sqInt_even_nonzero_mul2_ge_16 r5 e5 h5; omega
          · by_cases h6 : r6 ≠ 0
            · have b := sqInt_even_nonzero_mul2_ge_16 r6 e6 h6; omega
            · by_cases h7 : r7 ≠ 0
              · have b := sqInt_even_nonzero_mul2_ge_16 r7 e7 h7; omega
              · have hda_ne : da ≠ 0 := by rcases hnz with h|h|h|h|h|h|h|h <;> omega
                have hda_4  : da % 4 = 0 := by omega
                have b := sqInt_div4_nonzero_glitch_ge_36 δ da hδ hda_4 hda_ne; omega

theorem odd_8tuple_glitch_ge_28
    (δ da r1 r2 r3 r4 r5 r6 r7 : Int)
    (o1 : r1 % 2 ≠ 0) (o2 : r2 % 2 ≠ 0) (o3 : r3 % 2 ≠ 0)
    (o4 : r4 % 2 ≠ 0) (o5 : r5 % 2 ≠ 0) (o6 : r6 % 2 ≠ 0) (o7 : r7 % 2 ≠ 0) :
    28 ≤ sqInt (δ - 2 * da) + sqInt (0 - 2 * r1) + sqInt (0 - 2 * r2) + sqInt (0 - 2 * r3) +
         sqInt (0 - 2 * r4) + sqInt (0 - 2 * r5) + sqInt (0 - 2 * r6) + sqInt (0 - 2 * r7) := by
  have nna := sqInt_nonneg (δ - 2 * da)
  have b1 := sqInt_odd_mul2_ge_4 r1 o1; have b2 := sqInt_odd_mul2_ge_4 r2 o2
  have b3 := sqInt_odd_mul2_ge_4 r3 o3; have b4 := sqInt_odd_mul2_ge_4 r4 o4
  have b5 := sqInt_odd_mul2_ge_4 r5 o5; have b6 := sqInt_odd_mul2_ge_4 r6 o6
  have b7 := sqInt_odd_mul2_ge_4 r7 o7
  omega

/-- Séparation stricte de Voronoï sous parasite 1-tranche (`|δ| ≤ 2`) : tout autre point `w' ≠ w`
de `2 E₈` est à distance carrée au moins `16 > 4 ≥ δ²`. -/
theorem glitch_strictly_closer_to_true_point
    (w w' : Vec8) (k : Fin 8) (δ : Int)
    (hw : InE8Half w) (hw' : InE8Half w') (hne : w' ≠ w) (hδ : -2 ≤ δ ∧ δ ≤ 2) :
    distSqE8 (addVec (scale2 w) (singleSliceGlitch k δ)) w <
    distSqE8 (addVec (scale2 w) (singleSliceGlitch k δ)) w' := by
  have hδ_sq : sqInt δ ≤ 4 := by
    have hc : δ = -2 ∨ δ = -1 ∨ δ = 0 ∨ δ = 1 ∨ δ = 2 := by omega
    rcases hc with rfl | rfl | rfl | rfl | rfl <;> decide
  have hlin0 : ∀ a b g : Int, (doubleInt a + g) - 2 * b = g - 2 * (b - a) := by
    intro a b g; unfold doubleInt; omega
  have hself : distSqE8 (addVec (scale2 w) (singleSliceGlitch k δ)) w = sqInt δ := by
    rcases k with ⟨n, hn⟩
    match n, hn with
    | 0, _ | 1, _ | 2, _ | 3, _ | 4, _ | 5, _ | 6, _ | 7, _ =>
        dsimp only [distSqE8, addVec, scale2, singleSliceGlitch]
        simp only [hlin0]
        have hz0 : w.x0 - w.x0 = 0 := by omega
        have hz1 : w.x1 - w.x1 = 0 := by omega
        have hz2 : w.x2 - w.x2 = 0 := by omega
        have hz3 : w.x3 - w.x3 = 0 := by omega
        have hz4 : w.x4 - w.x4 = 0 := by omega
        have hz5 : w.x5 - w.x5 = 0 := by omega
        have hz6 : w.x6 - w.x6 = 0 := by omega
        have hz7 : w.x7 - w.x7 = 0 := by omega
        rw [hz0, hz1, hz2, hz3, hz4, hz5, hz6, hz7]
        have hs0 : sqInt (0 - 2 * 0) = 0 := by decide
        have hsd : δ - 2 * 0 = δ := by omega
        simp only [hs0, hsd]
        omega
    | m + 8, hn => omega
  rw [hself]
  let d0 := w'.x0 - w.x0; let d1 := w'.x1 - w.x1; let d2 := w'.x2 - w.x2; let d3 := w'.x3 - w.x3
  let d4 := w'.x4 - w.x4; let d5 := w'.x5 - w.x5; let d6 := w'.x6 - w.x6; let d7 := w'.x7 - w.x7
  have hdiff_coord : d0 ≠ 0 ∨ d1 ≠ 0 ∨ d2 ≠ 0 ∨ d3 ≠ 0 ∨ d4 ≠ 0 ∨ d5 ≠ 0 ∨ d6 ≠ 0 ∨ d7 ≠ 0 := by
    by_cases h0 : d0 = 0
    · by_cases h1 : d1 = 0
      · by_cases h2 : d2 = 0
        · by_cases h3 : d3 = 0
          · by_cases h4 : d4 = 0
            · by_cases h5 : d5 = 0
              · by_cases h6 : d6 = 0
                · by_cases h7 : d7 = 0
                  · exfalso; apply hne
                    dsimp only [d0, d1, d2, d3, d4, d5, d6, d7] at *
                    rcases w with ⟨a0,a1,a2,a3,a4,a5,a6,a7⟩
                    rcases w' with ⟨b0,b1,b2,b3,b4,b5,b6,b7⟩
                    dsimp only at *; congr 1 <;> omega
                  · exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr h7))))))
                · exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h6))))))
              · exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h5)))))
            · exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h4))))
          · exact Or.inr (Or.inr (Or.inr (Or.inl h3)))
        · exact Or.inr (Or.inr (Or.inl h2))
      · exact Or.inr (Or.inl h1)
    · exact Or.inl h0
  have hcoset :
      (d0 % 2 ≠ 0 ∧ d1 % 2 ≠ 0 ∧ d2 % 2 ≠ 0 ∧ d3 % 2 ≠ 0 ∧
       d4 % 2 ≠ 0 ∧ d5 % 2 ≠ 0 ∧ d6 % 2 ≠ 0 ∧ d7 % 2 ≠ 0) ∨
      ((d0 % 2 = 0 ∧ d1 % 2 = 0 ∧ d2 % 2 = 0 ∧ d3 % 2 = 0 ∧
        d4 % 2 = 0 ∧ d5 % 2 = 0 ∧ d6 % 2 = 0 ∧ d7 % 2 = 0) ∧
       (d0 + d1 + d2 + d3 + d4 + d5 + d6 + d7) % 4 = 0) := by
    dsimp only [d0, d1, d2, d3, d4, d5, d6, d7]
    rcases hw with ⟨_, _⟩ | ⟨_, _⟩ <;> rcases hw' with ⟨_, _⟩ | ⟨_, _⟩
    · right; unfold Vec8.sum at *; omega
    · left; omega
    · left; omega
    · right; unfold Vec8.sum at *; omega
  rcases hcoset with ⟨o0, o1, o2, o3, o4, o5, o6, o7⟩ | ⟨⟨e0, e1, e2, e3, e4, e5, e6, e7⟩, hsum4⟩
  · rcases k with ⟨n, hn⟩
    match n, hn with
    | 0, _ =>
        dsimp only [distSqE8, addVec, scale2, singleSliceGlitch]; simp only [hlin0]
        have h28 := odd_8tuple_glitch_ge_28 δ d0 d1 d2 d3 d4 d5 d6 d7 o1 o2 o3 o4 o5 o6 o7
        dsimp only [d0, d1, d2, d3, d4, d5, d6, d7] at h28; omega
    | 1, _ =>
        dsimp only [distSqE8, addVec, scale2, singleSliceGlitch]; simp only [hlin0]
        have h28 := odd_8tuple_glitch_ge_28 δ d1 d0 d2 d3 d4 d5 d6 d7 o0 o2 o3 o4 o5 o6 o7
        dsimp only [d0, d1, d2, d3, d4, d5, d6, d7] at h28; omega
    | 2, _ =>
        dsimp only [distSqE8, addVec, scale2, singleSliceGlitch]; simp only [hlin0]
        have h28 := odd_8tuple_glitch_ge_28 δ d2 d0 d1 d3 d4 d5 d6 d7 o0 o1 o3 o4 o5 o6 o7
        dsimp only [d0, d1, d2, d3, d4, d5, d6, d7] at h28; omega
    | 3, _ =>
        dsimp only [distSqE8, addVec, scale2, singleSliceGlitch]; simp only [hlin0]
        have h28 := odd_8tuple_glitch_ge_28 δ d3 d0 d1 d2 d4 d5 d6 d7 o0 o1 o2 o4 o5 o6 o7
        dsimp only [d0, d1, d2, d3, d4, d5, d6, d7] at h28; omega
    | 4, _ =>
        dsimp only [distSqE8, addVec, scale2, singleSliceGlitch]; simp only [hlin0]
        have h28 := odd_8tuple_glitch_ge_28 δ d4 d0 d1 d2 d3 d5 d6 d7 o0 o1 o2 o3 o5 o6 o7
        dsimp only [d0, d1, d2, d3, d4, d5, d6, d7] at h28; omega
    | 5, _ =>
        dsimp only [distSqE8, addVec, scale2, singleSliceGlitch]; simp only [hlin0]
        have h28 := odd_8tuple_glitch_ge_28 δ d5 d0 d1 d2 d3 d4 d6 d7 o0 o1 o2 o3 o4 o6 o7
        dsimp only [d0, d1, d2, d3, d4, d5, d6, d7] at h28; omega
    | 6, _ =>
        dsimp only [distSqE8, addVec, scale2, singleSliceGlitch]; simp only [hlin0]
        have h28 := odd_8tuple_glitch_ge_28 δ d6 d0 d1 d2 d3 d4 d5 d7 o0 o1 o2 o3 o4 o5 o7
        dsimp only [d0, d1, d2, d3, d4, d5, d6, d7] at h28; omega
    | 7, _ =>
        dsimp only [distSqE8, addVec, scale2, singleSliceGlitch]; simp only [hlin0]
        have h28 := odd_8tuple_glitch_ge_28 δ d7 d0 d1 d2 d3 d4 d5 d6 o0 o1 o2 o3 o4 o5 o6
        dsimp only [d0, d1, d2, d3, d4, d5, d6, d7] at h28; omega
    | m + 8, hn => omega
  · rcases k with ⟨n, hn⟩
    match n, hn with
    | 0, _ =>
        dsimp only [distSqE8, addVec, scale2, singleSliceGlitch]; simp only [hlin0]
        have h16 := even_8tuple_glitch_ge_16 δ d0 d1 d2 d3 d4 d5 d6 d7 hδ e0 e1 e2 e3 e4 e5 e6 e7
          (by omega) hdiff_coord
        dsimp only [d0, d1, d2, d3, d4, d5, d6, d7] at h16; omega
    | 1, _ =>
        dsimp only [distSqE8, addVec, scale2, singleSliceGlitch]; simp only [hlin0]
        have hnz : d1 ≠ 0 ∨ d0 ≠ 0 ∨ d2 ≠ 0 ∨ d3 ≠ 0 ∨ d4 ≠ 0 ∨ d5 ≠ 0 ∨ d6 ≠ 0 ∨ d7 ≠ 0 := by
          rcases hdiff_coord with h|h|h|h|h|h|h|h; exact Or.inr (Or.inl h); exact Or.inl h
          exact Or.inr (Or.inr (Or.inl h)); exact Or.inr (Or.inr (Or.inr (Or.inl h)))
          exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h)))); exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h)))))
          exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h)))))); exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr h))))))
        have h16 := even_8tuple_glitch_ge_16 δ d1 d0 d2 d3 d4 d5 d6 d7 hδ e1 e0 e2 e3 e4 e5 e6 e7 (by omega) hnz
        dsimp only [d0, d1, d2, d3, d4, d5, d6, d7] at h16; omega
    | 2, _ =>
        dsimp only [distSqE8, addVec, scale2, singleSliceGlitch]; simp only [hlin0]
        have hnz : d2 ≠ 0 ∨ d0 ≠ 0 ∨ d1 ≠ 0 ∨ d3 ≠ 0 ∨ d4 ≠ 0 ∨ d5 ≠ 0 ∨ d6 ≠ 0 ∨ d7 ≠ 0 := by
          rcases hdiff_coord with h|h|h|h|h|h|h|h; exact Or.inr (Or.inl h); exact Or.inr (Or.inr (Or.inl h))
          exact Or.inl h; exact Or.inr (Or.inr (Or.inr (Or.inl h)))
          exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h)))); exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h)))))
          exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h)))))); exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr h))))))
        have h16 := even_8tuple_glitch_ge_16 δ d2 d0 d1 d3 d4 d5 d6 d7 hδ e2 e0 e1 e3 e4 e5 e6 e7 (by omega) hnz
        dsimp only [d0, d1, d2, d3, d4, d5, d6, d7] at h16; omega
    | 3, _ =>
        dsimp only [distSqE8, addVec, scale2, singleSliceGlitch]; simp only [hlin0]
        have hnz : d3 ≠ 0 ∨ d0 ≠ 0 ∨ d1 ≠ 0 ∨ d2 ≠ 0 ∨ d4 ≠ 0 ∨ d5 ≠ 0 ∨ d6 ≠ 0 ∨ d7 ≠ 0 := by
          rcases hdiff_coord with h|h|h|h|h|h|h|h; exact Or.inr (Or.inl h); exact Or.inr (Or.inr (Or.inl h))
          exact Or.inr (Or.inr (Or.inr (Or.inl h))); exact Or.inl h
          exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h)))); exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h)))))
          exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h)))))); exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr h))))))
        have h16 := even_8tuple_glitch_ge_16 δ d3 d0 d1 d2 d4 d5 d6 d7 hδ e3 e0 e1 e2 e4 e5 e6 e7 (by omega) hnz
        dsimp only [d0, d1, d2, d3, d4, d5, d6, d7] at h16; omega
    | 4, _ =>
        dsimp only [distSqE8, addVec, scale2, singleSliceGlitch]; simp only [hlin0]
        have hnz : d4 ≠ 0 ∨ d0 ≠ 0 ∨ d1 ≠ 0 ∨ d2 ≠ 0 ∨ d3 ≠ 0 ∨ d5 ≠ 0 ∨ d6 ≠ 0 ∨ d7 ≠ 0 := by
          rcases hdiff_coord with h|h|h|h|h|h|h|h; exact Or.inr (Or.inl h); exact Or.inr (Or.inr (Or.inl h))
          exact Or.inr (Or.inr (Or.inr (Or.inl h))); exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h))))
          exact Or.inl h; exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h)))))
          exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h)))))); exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr h))))))
        have h16 := even_8tuple_glitch_ge_16 δ d4 d0 d1 d2 d3 d5 d6 d7 hδ e4 e0 e1 e2 e3 e5 e6 e7 (by omega) hnz
        dsimp only [d0, d1, d2, d3, d4, d5, d6, d7] at h16; omega
    | 5, _ =>
        dsimp only [distSqE8, addVec, scale2, singleSliceGlitch]; simp only [hlin0]
        have hnz : d5 ≠ 0 ∨ d0 ≠ 0 ∨ d1 ≠ 0 ∨ d2 ≠ 0 ∨ d3 ≠ 0 ∨ d4 ≠ 0 ∨ d6 ≠ 0 ∨ d7 ≠ 0 := by
          rcases hdiff_coord with h|h|h|h|h|h|h|h; exact Or.inr (Or.inl h); exact Or.inr (Or.inr (Or.inl h))
          exact Or.inr (Or.inr (Or.inr (Or.inl h))); exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h))))
          exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h))))); exact Or.inl h
          exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h)))))); exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr h))))))
        have h16 := even_8tuple_glitch_ge_16 δ d5 d0 d1 d2 d3 d4 d6 d7 hδ e5 e0 e1 e2 e3 e4 e6 e7 (by omega) hnz
        dsimp only [d0, d1, d2, d3, d4, d5, d6, d7] at h16; omega
    | 6, _ =>
        dsimp only [distSqE8, addVec, scale2, singleSliceGlitch]; simp only [hlin0]
        have hnz : d6 ≠ 0 ∨ d0 ≠ 0 ∨ d1 ≠ 0 ∨ d2 ≠ 0 ∨ d3 ≠ 0 ∨ d4 ≠ 0 ∨ d5 ≠ 0 ∨ d7 ≠ 0 := by
          rcases hdiff_coord with h|h|h|h|h|h|h|h; exact Or.inr (Or.inl h); exact Or.inr (Or.inr (Or.inl h))
          exact Or.inr (Or.inr (Or.inr (Or.inl h))); exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h))))
          exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h))))); exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h))))))
          exact Or.inl h; exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr h))))))
        have h16 := even_8tuple_glitch_ge_16 δ d6 d0 d1 d2 d3 d4 d5 d7 hδ e6 e0 e1 e2 e3 e4 e5 e7 (by omega) hnz
        dsimp only [d0, d1, d2, d3, d4, d5, d6, d7] at h16; omega
    | 7, _ =>
        dsimp only [distSqE8, addVec, scale2, singleSliceGlitch]; simp only [hlin0]
        have hnz : d7 ≠ 0 ∨ d0 ≠ 0 ∨ d1 ≠ 0 ∨ d2 ≠ 0 ∨ d3 ≠ 0 ∨ d4 ≠ 0 ∨ d5 ≠ 0 ∨ d6 ≠ 0 := by
          rcases hdiff_coord with h|h|h|h|h|h|h|h; exact Or.inr (Or.inl h); exact Or.inr (Or.inr (Or.inl h))
          exact Or.inr (Or.inr (Or.inr (Or.inl h))); exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h))))
          exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h))))); exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl h))))))
          exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr h)))))); exact Or.inl h
        have h16 := even_8tuple_glitch_ge_16 δ d7 d0 d1 d2 d3 d4 d5 d6 hδ e7 e0 e1 e2 e3 e4 e5 e6 (by omega) hnz
        dsimp only [d0, d1, d2, d3, d4, d5, d6, d7] at h16; omega
    | m + 8, hn => omega

/-- THÉORÈME MAJEUR 2A (Robustesse Temporelle Universelle aux Parasites Isolés 1-Tranche) :
Pour TOUT point propre `w ∈ 2 E₈`, toute tranche temporelle `k ∈ Fin 8` et tout parasite
isolé `δ` avec `|δ| ≤ 2` (boule de Voronoï entière), `decodeE8Int` restaure `w` intact. -/
theorem decodeE8Int_restores_single_slice_glitch
    (w : Vec8) (k : Fin 8) (δ : Int) (hw : InE8Half w) (hδ : -2 ≤ δ ∧ δ ≤ 2) :
    decodeE8Int (addVec (scale2 w) (singleSliceGlitch k δ)) = w := by
  have h_in  := decodeE8Int_in_E8 (addVec (scale2 w) (singleSliceGlitch k δ))
  have h_opt := decodeE8Int_optimal (addVec (scale2 w) (singleSliceGlitch k δ)) w hw
  by_cases heq : decodeE8Int (addVec (scale2 w) (singleSliceGlitch k δ)) = w
  · exact heq
  · have h_strict := glitch_strictly_closer_to_true_point w
      (decodeE8Int (addVec (scale2 w) (singleSliceGlitch k δ))) k δ hw h_in heq hδ
    omega

/-! ============================================================================
5. SIGNATURES SÉPARABLES : ÉTATS PROPRES STATIONNAIRES VS SAUT EN MILIEU DE MESURE
   & CONTRÔLE NÉGATIF DE PERMUTATION TEMPORELLE
============================================================================ -/

def catEigenstateMinus    : Vec8 := ⟨-1, -1, -1, -1, -1, -1, -1, -1⟩
def catEigenstatePlus     : Vec8 := ⟨ 1,  1,  1,  1,  1,  1,  1,  1⟩
def catMidJumpMinusToPlus : Vec8 := ⟨-1, -1, -1, -1,  1,  1,  1,  1⟩
def catMidJumpPlusToMinus : Vec8 := ⟨ 1,  1,  1,  1, -1, -1, -1, -1⟩
def catPermutedAlternating : Vec8 := ⟨-1,  1, -1,  1, -1,  1, -1,  1⟩

def temporalHalfDiff (w : Vec8) : Int :=
  (w.x4 + w.x5 + w.x6 + w.x7) - (w.x0 + w.x1 + w.x2 + w.x3)

def temporalVariation (w : Vec8) : Int :=
  absInt (w.x1 - w.x0) + absInt (w.x2 - w.x1) + absInt (w.x3 - w.x2) +
  absInt (w.x4 - w.x3) + absInt (w.x5 - w.x4) + absInt (w.x6 - w.x5) + absInt (w.x7 - w.x6)

def signVote (z : Int) : Int := if z > 0 then 1 else if z < 0 then -1 else 0

def sliceMajorityVote (w : Vec8) : Int :=
  signVote w.x0 + signVote w.x1 + signVote w.x2 + signVote w.x3 +
  signVote w.x4 + signVote w.x5 + signVote w.x6 + signVote w.x7

def isPersistentMidJumpSignature (w : Vec8) : Bool :=
  (absInt (temporalHalfDiff w) ≥ 6) && (temporalVariation w == 2)

theorem catEigenstateMinus_in_E8 : InE8Half catEigenstateMinus := by
  right; unfold InD8OddHalf catEigenstateMinus Vec8.sum; decide

theorem catEigenstatePlus_in_E8 : InE8Half catEigenstatePlus := by
  right; unfold InD8OddHalf catEigenstatePlus Vec8.sum; decide

theorem catMidJumpMinusToPlus_in_E8 : InE8Half catMidJumpMinusToPlus := by
  right; unfold InD8OddHalf catMidJumpMinusToPlus Vec8.sum; decide

theorem catMidJumpPlusToMinus_in_E8 : InE8Half catMidJumpPlusToMinus := by
  right; unfold InD8OddHalf catMidJumpPlusToMinus Vec8.sum; decide

theorem catPermutedAlternating_in_E8 : InE8Half catPermutedAlternating := by
  right; unfold InD8OddHalf catPermutedAlternating Vec8.sum; decide

/-- THÉORÈME MAJEUR 2B (Séparabilité Exacte État Stationnaire + Parasite vs Bascule en Milieu de Mesure) :
1) Tout état propre stationnaire (`|-⟩` ou `|+⟩`) affecté d'un parasite isolé `|δ| ≤ 2` sur n'importe quelle
   tranche `k` est restauré intact avec signature de saut `false` (`temporalHalfDiff = 0`, `temporalVariation = 0`).
2) Une bascule persistante en milieu de mesure (même affectée d'un parasite isolé `|δ| ≤ 2` sur n'importe
   quelle tranche `k`) est décodée sur la racine paroi-de-domaine de `E₈` avec signature de saut `true`
   (`|temporalHalfDiff| = 8`, `temporalVariation = 2`). -/
theorem temporal_glitch_vs_persistent_jump_separable
    (k : Fin 8) (δ : Int) (hδ : -2 ≤ δ ∧ δ ≤ 2) :
    let wSteadyMinus := decodeE8Int (addVec (scale2 catEigenstateMinus) (singleSliceGlitch k δ))
    let wSteadyPlus  := decodeE8Int (addVec (scale2 catEigenstatePlus)  (singleSliceGlitch k δ))
    let wJumpMP      := decodeE8Int (addVec (scale2 catMidJumpMinusToPlus) (singleSliceGlitch k δ))
    let wJumpPM      := decodeE8Int (addVec (scale2 catMidJumpPlusToMinus) (singleSliceGlitch k δ))
    wSteadyMinus = catEigenstateMinus ∧
    wSteadyPlus  = catEigenstatePlus ∧
    isPersistentMidJumpSignature wSteadyMinus = false ∧
    isPersistentMidJumpSignature wSteadyPlus  = false ∧
    isPersistentMidJumpSignature wJumpMP      = true ∧
    isPersistentMidJumpSignature wJumpPM      = true := by
  dsimp only
  have r1 := decodeE8Int_restores_single_slice_glitch catEigenstateMinus k δ catEigenstateMinus_in_E8 hδ
  have r2 := decodeE8Int_restores_single_slice_glitch catEigenstatePlus k δ catEigenstatePlus_in_E8 hδ
  have r3 := decodeE8Int_restores_single_slice_glitch catMidJumpMinusToPlus k δ catMidJumpMinusToPlus_in_E8 hδ
  have r4 := decodeE8Int_restores_single_slice_glitch catMidJumpPlusToMinus k δ catMidJumpPlusToMinus_in_E8 hδ
  rw [r1, r2, r3, r4]
  refine ⟨rfl, rfl, ?_, ?_, ?_, ?_⟩ <;> decide

/-- Témoin de séparation face au seuillage dur sur la moyenne lors d'un pic saturant isolé (`+18` sur tranche 0) :
la somme brute vaut `+2 > 0` (faux basculement du seuillage dur sur la moyenne), tandis que le point `E₈`
décodé conserve 7 tranches négatives sur 8 (`sliceMajorityVote = -6 < 0`). -/
theorem severe_spike_mean_fails_while_e8_majority_holds :
    let ySpike := addVec (scale2 catEigenstateMinus) (singleSliceGlitch ⟨0, by omega⟩ 18)
    ySpike.sum > 0 ∧ sliceMajorityVote (decodeE8Int ySpike) = -6 := by
  decide

/-- Contrôle négatif formel (`NC-QC4-02`) : permuter l'ordre temporel d'une bascule en milieu de mesure
(`catPermutedAlternating`) laisse la somme moyenne inchangée (`sum = 0`), mais détruit la signature
paroi-de-domaine `E₈` (`isPersistentMidJumpSignature = false`, `temporalVariation = 14 ≠ 2`). -/
theorem temporal_permutation_destroys_jump_signature :
    catPermutedAlternating.sum = catMidJumpMinusToPlus.sum ∧
    isPersistentMidJumpSignature (decodeE8Int (scale2 catMidJumpMinusToPlus)) = true ∧
    isPersistentMidJumpSignature (decodeE8Int (scale2 catPermutedAlternating)) = false := by
  decide

end SocrateAI.AstrolabeQEC.Temporal8
