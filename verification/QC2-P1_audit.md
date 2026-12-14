# Rapport d'Audit Indépendant `T1-Verifier` — `QC2-P1` (Workstream W4 : Lean 4 `DelayedMBU.lean` & `solvers/schar_audit/`)

- **Identifiant de pré-enregistrement :** `prereg/QC2-P1.json` (tag git `prereg/qc2-P1` sur le commit `2c5fc9caf418e102189e9ed56b203f70765cd13f`, `2026-12-14 15:06:14 UTC`, scellé antérieurement à toute création des fichiers `lean/` et `solvers/schar_audit/`)
- **Branche auditée :** `wave1/h-go-1-implementation`
- **Rôle d'audit :** `T1-Verifier` (Règle 2 de `AGENTS.md` : `Producteur ≠ Vérificateur`, lecture seule stricte sur `lean/`, `solvers/` et `prereg/`)
- **Transparence d'exécution multi-agents (Règles 2 & 3) :** Cet audit `T1-Verifier` a été exécuté dans un contexte de sous-agent isolé (`Model: inherit`). Toute revue croisée inter-modèles ainsi que la validation finale et le gel permanent des énoncés demeurent suivis explicitement sous la porte humaine **`H-TIER`**.
- **Verdict final :** **`PASS (proposed tier A [Lean 4 unconditional theorems] + proposed tier B/N [Qualtran static DAG audit, symbolic RSA-2048 cost reconciliation & FeMoco portability] — awaiting H-TIER)`**

---

## 1. Vérification du pré-enregistrement (Règle 5)

Le commit `2c5fc9caf418e102189e9ed56b203f70765cd13f` porte le tag `prereg/qc2-P1` (`15:06:14 UTC`), antérieur aux horodatages de création de `lean/` (`15:08–15:17 UTC`) et de `solvers/schar_audit/` (`15:17–15:19 UTC`). Aucune réécriture rétroactive de `prereg/QC2-P1.json` n'a été détectée (`git status` propre sur `prereg/`).

---

## 2. Vérification par le noyau Lean 4.34.1 et audit des axiomes

### 2.1 Compilation complète et ré-élaboration directe depuis les sources

Commandes exécutées dans `lean/` (`leanprover/lean4:v4.34.1`) :

```text
$ /home/antigravity/.elan/bin/lake build
Build completed successfully (4 jobs).

$ /home/antigravity/.elan/bin/lake env lean CatCircuits/DelayedMBU.lean
(code de sortie 0, aucun avertissement ni erreur)
```

### 2.2 Scan lexical hors commentaires (`sorry`, `admit`, `axiom`, `native_decide`, `unsafe`)

Un analyseur Python indépendant retirant les commentaires imbriqués `/- ... -/` et les commentaires de ligne `-- ...` a inspecté tous les fichiers `.lean` du projet :

```text
CatCircuits/DelayedMBU.lean: stripped_bytes=34528, hits={}
CatCircuits.lean: stripped_bytes=30, hits={}
```

Aucune occurrence de `sorry`, `admit`, `axiom `, `native_decide` ou `unsafe` n'est présente dans le code Lean.

### 2.3 Inspection indépendante `#print axioms` via `lake env lean --stdin`

Sortie exacte du noyau Lean 4.34.1 sur les 10 théorèmes audités :

```text
'CatCircuits.DelayedMBU.mx_commutes_diag_ctrl' depends on axioms: [propext]
'CatCircuits.DelayedMBU.mx_commutes_diag_ctrl_wave' depends on axioms: [propext, Quot.sound]
'CatCircuits.DelayedMBU.phaseup_merge_xor' depends on axioms: [propext]
'CatCircuits.DelayedMBU.phaseup_merge_xor_wave' depends on axioms: [propext, Quot.sound]
'CatCircuits.DelayedMBU.delayed_mbu_phase_equiv' depends on axioms: [propext, Quot.sound]
'CatCircuits.DelayedMBU.delayed_mbu_phase_equiv_wave' depends on axioms: [propext, Quot.sound]
'CatCircuits.DelayedMBU.stepRawWave_eq_full_projection' depends on axioms: [propext, Quot.sound]
'CatCircuits.DelayedMBU.underflow_xor_phasefix_equiv' depends on axioms: [propext, Classical.choice, Quot.sound]
'CatCircuits.DelayedMBU.concrete_three_round_nonvacuity' depends on axioms: [propext, Quot.sound]
'CatCircuits.DelayedMBU.hadamard_breaks_mx_commutation' depends on axioms: [propext, Quot.sound]
```

Chaque théorème dépend uniquement d'un sous-ensemble de `{propext, Classical.choice, Quot.sound}`, conformément aux critères du Tier A de `AGENTS.md` §2.

---

## 3. Audit de fidélité des énoncés Lean vis-à-vis de `Alice-Bob-SW/schar-code`

Comparaison directe ligne à ligne contre le clone de référence en lecture seule `Alice-Bob-SW/schar-code` au commit `a109835912105981d73d35bf95f103d702149590` :

1. **Allocation et `Lookup` (`allocCleanTarget`, `applyLookupKet`, `applyLookupWave` vs `operations/lookup.py:86-101`) :**
   - Dans `schar-code`, `LookupAbstract.build_composite_bloq` alloue un registre cible propre `|0⋯0⟩` de taille `n` et effectue un XOR bit-à-bit de `T[selection]` sur `target` sans altérer `selection`.
   - Dans `DelayedMBU.lean:135-149`, `allocCleanTarget` injecte `ψ : Wave S` sur `t = zeroVec n` et `applyLookupKet`/`applyLookupWave` applique `bxorVec t (table (addrProj s))`. L'involutivité et la linéarité sur toute superposition `Wave (S × BitVecF2 n)` sont représentées sans hypothèse simplificatrice.
2. **Opérations contrôlées diagonales en `Z` sur la cible (`DiagCtrlOp` vs `QQAdder` & `UnderflowPhasefix`) :**
   - `DiagCtrlOp` (`DelayedMBU.lean:153-175`) exige une bijection réversible `fwd`/`inv` sur l'espace de travail `S` paramétrée en lecture seule dans la base `Z` par `t : BitVecF2 n`, assortie d'une phase diagonale `(-1)^(phaseBit s t)`.
   - Cela modélise fidèlement le port de contrôle `i` de `QQAdder` / `QQAdder.adjoint()` (`compute_exponent.py:91`, `compute_residue.py:256`, `accumulate_residue.py:135`) ainsi que le conjugué `HalfCompare ; ZGate ; HalfCompare.adjoint()` (`underflow_phasefix.py:64-76`).
3. **Mesure projective en base `X` et sommation sur `2^n` états (`measureXKet`, `measureXWave`, `stepRawWave_eq_full_projection`) :**
   - `measureXWave` (`DelayedMBU.lean:238-240`) somme explicitement `(-1)^⟨m, t⟩ Φ(s, t)` sur les `2^n` vecteurs énumérés par `allBitVecs n`.
   - Le théorème de pont `stepRawWave_eq_full_projection` (`DelayedMBU.lean:747-775`) démontre que cette projection complète sur l'espace de Hilbert `S × 𝔽₂ⁿ` coïncide exactement avec l'opérateur réduit `stepRawWave`, écartant tout raccourci définitionnel.
4. **Conservation / reconstruction déterministe d'adresse et fusion XOR des tables `Phaseup` (`MBURound`, `applyPhaseupWave`, `delayed_mbu_phase_equiv_wave`) :**
   - En paramétrant l'adresse par une projection générale `addrProj : S → Addr` préservée par `ctrlOp.fwd` et `ctrlOp.inv`, `MBURound` couvre simultanément les registres d'adresse fixes (`e` dans `ComputeExponent`, `r_chunk[j]` dans `AccumulateResidue`) et l'adresse jointe `(s_chunk[j_a], r_chunk[j_b])` reconstruite de manière déterministe entre `ComputeResidue` et `ComputeResidueAdjoint` (`compute_residue.py:409-417`).
   - La non-vacuité est attestée par `concrete_three_round_nonvacuity` (`DelayedMBU.lean:939-948`), tandis que la nécessité stricte de la diagonalité sur la cible est établie par le contre-exemple formel `hadamard_breaks_mx_commutation` (`DelayedMBU.lean:964-983`).
5. **Appariement d'underflow modulaire avant/arrière (`underflowFwd`, `underflowBwd`, `underflowPhasefixPred`, `underflow_xor_phasefix_equiv` vs `factoring/_common.py:222-304` & `underflow_phasefix.py:85-89`) :**
   - Dans `_common.py:293-303`, l'étape directe charge `V_fwd = (p - T) mod p` (`p_minus_t3`) et soustrait `V_fwd` à `h < p` : il y a underflow ssi `0 < T ∧ h < p - T`, ce qui correspond exactement à `underflowFwd h T p`.
   - La seconde boucle interne de `ComputeResidueAdjoint` (`compute_residue.py:450`) soustrait `V_bwd = T` (`t3`) à `h' = (h + T) mod p` : il y a underflow ssi `(h + T) % p < T`, ce qui correspond exactement à `underflowBwd h T p`.
   - `UnderflowPhasefix.basis_state_phase` (`underflow_phasefix.py:85-89`) avec la table `complement(t3) = p - T` renvoie `-1` ssi `reg >= p - T`, soit exactement `underflowPhasefixPred h T p = decide (p - T ≤ h)` — y compris au cas limite `T = 0` où `p - 0 = p > h` donne `false` des deux côtés. Les hypothèses `(hh : h < p) (hT : T < p)` sont minimales et non vacantes pour tout module premier `p ≥ 2`.

**Verdict de fidélité des énoncés :** **CONFORME** (aucune hypothèse vacante, alignement exact sur la sémantique opérationnelle de `schar-code`).

---

## 4. Rejeu `pytest` et contrôles négatifs indépendants sur `solvers/schar_audit/`

### 4.1 Rejeu de la suite de tests existante (avec clone `schar-code` live)

```text
$ .../qc_venv/bin/python -m pytest -v solvers/schar_audit/test_audit_mbu.py
solvers/schar_audit/test_audit_mbu.py::test_positive_schar_code_audit_embedded_and_live PASSED [ 14%]
solvers/schar_audit/test_audit_mbu.py::test_negative_control_planted_hadamard_on_dirty_target_rejected PASSED [ 28%]
solvers/schar_audit/test_audit_mbu.py::test_negative_control_mutating_dirty_target_on_qqadder_t_port_rejected PASSED [ 42%]
solvers/schar_audit/test_audit_mbu.py::test_negative_control_address_mutated_before_merged_phaseup_rejected PASSED [ 57%]
solvers/schar_audit/test_audit_mbu.py::test_exact_statevector_multiround_delayed_vs_immediate_mbu PASSED [ 71%]
solvers/schar_audit/test_audit_mbu.py::test_exact_underflow_xor_phasefix_statevector_on_primes PASSED [ 85%]
solvers/schar_audit/test_audit_mbu.py::test_femoco_portability_table PASSED [100%]
============================== 7 passed in 8.32s ===============================
```

Chiffres clés vérifiés sur le clone live `schar-code` (`analysis/costs.py`, paramètres RSA-2048) :
- Appels `Phaseup` totaux : `8 179 752` (`immediate_mbu`) → `1 699 564` (`delayed_mbu`), soit un facteur de réduction **`4,8129x`** (`Last Phaseup = 214`).
- Appels `UnderflowPhasefix` totaux : **`838 346`** (`793 030` dans `ComputeResidueAdjoint` + `45 316` dans `AccumulateResidue`), réconciliés exactement entre formules analytiques et `Qualtran` / `SymPy`.
- Divergences amont bénignes isolées (`FINDING-SCHAR-01`) : dans `delayed_mbu/compute_exponent.py:100-104`, `build_composite_bloq` applique `self.qrom(...).adjoint()` sur la dernière fenêtre `address_last` (et conserve une docstring héritée de `immediate_mbu` aux lignes 31–32), tandis que `build_call_graph` omet `.adjoint()` et délègue la correction à `Last Phaseup` dans `ApproxModExp:241`. Les comptes de ressources publiés dans `arXiv:2610.37839v2` ne sont pas affectés (aucune action externe effectuée, Règle 9 `H-EXT`).
- Portabilité FeMoco (`arXiv:2610.37840v2` §V.1.2 & §V.2.2) : `4/6` sous-routines couvertes par `delayed_mbu_phase_equiv` (`OuterPrep`, `InnerPrep`, `RPrep + Rot`, `Dirty SelectSwap`) et `2/6` (`OuterPrep†`, `InnerPrep†`) correctement identifiées hors précondition de conservation d'adresse, conformément au planning non fusionné de l'article.

### 4.2 Contrôles négatifs synthétiques supplémentaires de `T1-Verifier`

Quatre snippets AST inédits (distincts des tests unitaires du producteur) ont été soumis directement à `audit_bloq_ast_source(..., expect_phaseup_in_self_or_caller="self")` :

```text
REJECTED OK: SyntheticYGateDirty -> NON_DIAGONAL_OR_MUTATING_OP_ON_DIRTY_TARGET: Dirty target 'target' (from Lookup at line 4) passed to non-diagonal or mutating operation YGate(port=q, line=6)
REJECTED OK: SyntheticRxAddress -> ADDRESS_MUTATED_BEFORE_MERGED_PHASEUP: Address register 'addr' (from Lookup at line 4) mutated by Rx(port=q) at line 7 prior to merged Phaseup
REJECTED OK: SyntheticUnclosedHalfCompare -> UNCLOSED_HALF_COMPARE_ON_DIRTY_TARGET: Dirty target 'target' freed at line 7 before HalfCompare.adjoint()
REJECTED OK: SyntheticMissingPhaseup -> MISSING_MERGED_PHASEUP: Deferred address registers never received merged Phaseup inside SyntheticMissingPhaseup: {'addr': 4}
```

Taux de rejet des contrôles négatifs (suite producteur + contrôles indépendants `T1-Verifier`) : **`7/7 = 100 %`**.

---

## 5. Conclusion et décision de porte

Tous les critères de succès de `prereg/QC2-P1.json` sont remplis et aucun critère d'arrêt (*kill criterion*) n'est déclenché.

- **Verdict :** **`PASS (proposed tier A [Lean 4.34.1 DelayedMBU.lean] + proposed tier B/N [solvers/schar_audit/] — awaiting H-TIER)`**
