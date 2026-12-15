/-
  Le Quantum Optimisé par Frustration — QC4-P3 (Q4-09)
  Barrière de capacité t = 1 du décodage syndromique dur vs recouvrement exact
  assisté par confiance souple / effacement analogique sur Steane [[7, 1, 3]] et H₈ = [8, 4, 4].

  Module Lean 4.34.1 autonome (proposed tier A — awaiting H-TIER) :
  - 0 sorry, 0 admit, 0 native_decide
  - Dépend uniquement des axiomes standards ⊆ {propext, Classical.choice, Quot.sound}
  - Ne modifie aucun énoncé verrouillé amont (AGENTS.md Règle 1).
-/
import CatCircuits.QuantumFrustration_Piste3_E8_QEC

namespace SocrateAI.QuantumFrustration.SoftCapacity

open SocrateAI.QuantumFrustration.Piste3

/-! ============================================================================
1. CODE QUANTIQUE CSS DE STEANE [[7, 1, 3]] :
   BARRIÈRE DURE t = 1 (COLLISION 100 % DES ERREURS DE POIDS 2)
   CONTRE RECOUVREMENT UNIQUE À 2 EFFACEMENTS ANALOGIQUES (d - 1 = 2)
============================================================================ -/

/-- Erreur double de poids 2 supportée sur deux qubits distincts `p` et `q` parmi 7. -/
def pairErr7 (p q : Fin 7) : Fin 7 → Bool :=
  fun j => xor (j == p) (j == q)

/-- Motif d'erreur candidat supporté sur au plus 2 positions de faible confiance `{a, b}`
    encodé par un masque 2 bits `m ∈ Fin 4`. -/
def twoErasurePattern7 (a b : Fin 7) (m : Fin 4) : Fin 7 → Bool :=
  let bit0 := (m.val % 2) == 1
  let bit1 := ((m.val / 2) % 2) == 1
  fun j => xor (bit0 && (j == a)) (bit1 && (j == b))

/-- Toute erreur de poids 2 (`p ≠ q`) sur Steane [[7, 1, 3]] produit un syndrome 3 bits non nul
    (détectabilité à 100 % des erreurs doubles, distance minimale d = 3). -/
theorem steane_weight2_nonzero_syndrome :
    ∀ p q : Fin 7, p < q →
      ∃ i : Fin 3, syndromeSteane (pairErr7 p q) i = true := by
  decide

/-- Barrière algébrique du décodage binaire dur sur Steane [[7, 1, 3]] (Amélioration 4 QC4) :
    pour TOUTE paire de qubits distincts `p < q`, l'erreur de poids 2 `pairErr7 p q` possède
    exactement le même syndrome 3 bits qu'une erreur simple `unitErr7 r` sur un troisième
    qubit `r ∉ {p, q}` — un décodeur syndromique dur à poids minimal échoue donc sur 100 %
    des erreurs doubles en complétant le triplet en opérateur logique / stabilisateur de poids 3. -/
theorem steane_weight2_syndrome_collision_all_pairs :
    ∀ p q : Fin 7, p < q →
      ∃ r : Fin 7, r ≠ p ∧ r ≠ q ∧
        (∀ i : Fin 3, syndromeSteane (pairErr7 p q) i = syndromeSteane (unitErr7 r) i) := by
  decide

/-- Levée de la barrière t = 1 par information analogique de confiance (effacement souple) :
    dès que les résidus analogiques localisent l'incertitude sur 2 positions candidates `a < b`,
    les 4 motifs d'erreur possibles sur `{a, b}` (aucune erreur, `a` seul, `b` seul, `a` et `b`)
    produisent 4 syndromes 3 bits deux à deux distincts (recouvrement algébrique unique d - 1 = 2). -/
theorem steane_two_erasure_unique_recovery :
    ∀ a b : Fin 7, a < b →
      ∀ m1 m2 : Fin 4, m1 < m2 →
        ∃ i : Fin 3,
          syndromeSteane (twoErasurePattern7 a b m1) i ≠
          syndromeSteane (twoErasurePattern7 a b m2) i := by
  decide

/-! ============================================================================
2. CODE DE HAMMING ÉTENDU H₈ = [8, 4, 4] (SOUS-JACENT À E₈ ET ASTROLABE-CAT-LLR) :
   COLLISION DURE UNIVERSELLE DES POIDS 2 (SYSTÈME DE STEINER S(3, 4, 8))
   CONTRE RECOUVREMENT UNIQUE À 3 EFFACEMENTS ANALOGIQUES (d - 1 = 3)
============================================================================ -/

/-- Erreur double de poids 2 supportée sur deux canaux distincts `p` et `q` parmi 8. -/
def pairErr8 (p q : Fin 8) : Fin 8 → Bool :=
  fun j => xor (j == p) (j == q)

/-- Motif d'erreur candidat supporté sur au plus 3 canaux de faible confiance `{a, b, c}`
    encodé par un masque 3 bits `m ∈ Fin 8`. -/
def threeErasurePattern8 (a b c : Fin 8) (m : Fin 8) : Fin 8 → Bool :=
  let bit0 := (m.val % 2) == 1
  let bit1 := ((m.val / 2) % 2) == 1
  let bit2 := ((m.val / 4) % 2) == 1
  fun j => xor (xor (bit0 && (j == a)) (bit1 && (j == b))) (bit2 && (j == c))

/-- Toute erreur de poids 2 (`p < q`) dans H₈ = [8, 4, 4] possède un syndrome 4 bits non nul. -/
theorem h8_weight2_detectable_all_pairs :
    ∀ p q : Fin 8, p < q →
      ∃ i : Fin 4, syndromeH8 (pairErr8 p q) i = true := by
  decide

/-- Barrière universelle du seuillage dur 1-bit sur H₈ = [8, 4, 4] :
    pour TOUTE paire `p < q`, il existe une paire disjointe `r < s` (`{p, q} ∩ {r, s} = ∅`)
    produisant exactement le même syndrome 4 bits (conséquence de la géométrie des 14 mots
    de poids 4 formant le système de Steiner S(3, 4, 8)). Aucun décodeur syndromique dur 1-bit
    ne peut identifier sans ambiguïté les erreurs de poids 2. -/
theorem h8_weight2_syndrome_collision_all_pairs :
    ∀ p q : Fin 8, p < q →
      ∃ r s : Fin 8, r < s ∧ r ≠ p ∧ r ≠ q ∧ s ≠ p ∧ s ≠ q ∧
        (∀ i : Fin 4, syndromeH8 (pairErr8 p q) i = syndromeH8 (pairErr8 r s) i) := by
  decide

/-- Théorème de capacité souple / effacement sur H₈ = [8, 4, 4] (d - 1 = 3 > t_dur = 1) :
    pour TOUT triplet de canaux de faible confiance `a < b < c` signalés par les résidus
    analogiques d'Astrolabe-QEC / Astrolabe-Cat-LLR, les 8 motifs d'erreur sur `{a, b, c}`
    (incluant toutes les erreurs de poids 2 et de poids 3 sur ces canaux) possèdent des
    syndromes 4 bits strictement distincts. -/
theorem h8_three_erasure_unique_recovery :
    ∀ a b c : Fin 8, a < b → b < c →
      ∀ m1 m2 : Fin 8, m1 < m2 →
        ∃ i : Fin 4,
          syndromeH8 (threeErasurePattern8 a b c m1) i ≠
          syndromeH8 (threeErasurePattern8 a b c m2) i := by
  decide

/-- Synthèse formelle (Domination stricte de la décision assistée par confiance sur t_dur = 1) :
    sur H₈ = [8, 4, 4], toute erreur double souffre d'une collision syndromique dure avec une
    paire disjointe, tandis que la localisation souple sur tout triplet `a < b < c` lève
    intégralement l'ambiguïté entre les 8 configurations candidates. -/
theorem soft_reliability_strictly_dominates_hard_t1_on_h8 :
    (∀ p q : Fin 8, p < q →
      ∃ r s : Fin 8, r < s ∧ r ≠ p ∧ r ≠ q ∧ s ≠ p ∧ s ≠ q ∧
        (∀ i : Fin 4, syndromeH8 (pairErr8 p q) i = syndromeH8 (pairErr8 r s) i)) ∧
    (∀ a b c : Fin 8, a < b → b < c →
      ∀ m1 m2 : Fin 8, m1 < m2 →
        ∃ i : Fin 4,
          syndromeH8 (threeErasurePattern8 a b c m1) i ≠
          syndromeH8 (threeErasurePattern8 a b c m2) i) :=
  ⟨h8_weight2_syndrome_collision_all_pairs, h8_three_erasure_unique_recovery⟩

#print axioms steane_weight2_nonzero_syndrome
#print axioms steane_weight2_syndrome_collision_all_pairs
#print axioms steane_two_erasure_unique_recovery
#print axioms h8_weight2_detectable_all_pairs
#print axioms h8_weight2_syndrome_collision_all_pairs
#print axioms h8_three_erasure_unique_recovery
#print axioms soft_reliability_strictly_dominates_hard_t1_on_h8

end SocrateAI.QuantumFrustration.SoftCapacity
