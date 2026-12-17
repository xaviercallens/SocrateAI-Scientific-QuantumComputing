# Rapport d'Audit Indépendant `T1-Verifier` — `QC-LEAN-W11A` (`Q2-21` & `Q4-14` : Algèbre de Trame de Pauli Symplectique à Préservation de Biais, Code Produit 2D LDPC-Chat $H_8 \otimes \mathrm{Rep}_5$ `[40, 4, 20]` & Min-Sum Extrinsèque Sans Multiplication, et Revue de Littérature Lean 4 Quantique)

- **Identifiant de pré-enregistrement :** [`prereg/QC-LEAN-W11A.json`](../prereg/QC-LEAN-W11A.json) (tag git `prereg/qc-lean-w11a` sur le commit `b0b2c38696e833e2360a742d4f91656ac8156971`, `2026-12-17 06:38:17 UTC`, epoch `1797489497`, scellé antérieurement à l'ensemble des fichiers d'implémentation et de revue de la Vague 11A)
- **Jalons couverts :** `Q2-21` ([`lean/CatCircuits/SymplecticPauliCatFrame.lean`](../lean/CatCircuits/SymplecticPauliCatFrame.lean), `47` théorèmes publics), `Q4-14` ([`lean/CatCircuits/ProductCodeLDPCCat.lean`](../lean/CatCircuits/ProductCodeLDPCCat.lean), `32` théorèmes publics) et revue de littérature ([`docs/LEAN4_QUANTUM_COMPUTING_LITERATURE_REVIEW.md`](../docs/LEAN4_QUANTUM_COMPUTING_LITERATURE_REVIEW.md))
- **Rôle d'audit :** `T1-Verifier` indépendant (Règle 2 de [`AGENTS.md`](../AGENTS.md) : `Producteur ≠ Vérificateur`, lecture seule stricte sur `lean/`, `prereg/`, `docs/`, `solvers/` et `scripts/` ; aucun `git commit`, aucun `git push`, aucune écriture externe GitHub/Zenodo, aucun démarrage de VM GPU/QPU)
- **Vérifications indépendantes par second chemin (exécutées exclusivement dans `/tmp/`, zéro import du code producteur, intégralement nettoyées après exécution) :**
  - `/tmp/w11a_mut1_SymplecticPauliCatFrame.lean`, `/tmp/w11a_mut2_ProductCodeLDPCCat.lean`, `/tmp/w11a_mut3_ProductCodeLDPCCat.lean` (3 sondes contrefactuelles anti-vacuité soumises directement au noyau `leanprover/lean4:v4.34.1`, toutes rejetées avec `exit code = 1`),
  - `/tmp/verify_w11a_independent.py` (réalisation matricielle unitaire complexe $2\times 2$, $4\times 4$ et $8\times 8$ sous NumPy des `16` opérateurs de `Pauli1`, conjugaison de Heisenberg $U P U^\dagger$ sur `1 152` configurations à 3 qubits pour `{H, S, CX, CZ}`, projection d'état complexe à 3 qubits des `16` branches de téléportation quantique, élimination de Gauss sur $\mathbb{F}_2$ de la matrice de parité $52 \times 40$ du code produit $H_8 \otimes \mathrm{Rep}_5$, recouvrement exhaustif de `640` erreurs simples / `1 280` erreurs doubles / `1 280` erreurs triples, et `10 000` essais aléatoires d'invariance extrinsèque Min-Sum entière sans multiplication).
- **Portes humaines :** Toute promotion épistémique demeure soumise à la porte humaine **`H-TIER`**. Les portes **`H-EXT`**, **`H-PUB`** et **`H-GCP`** restent fermées.
- **Verdict final `T1-Verifier` :** **`PASS (proposed tier A / L — awaiting H-TIER)`**

---

## 1. Point 1 — Antériorité Chronologique Git du Pré-enregistrement & Immuabilité des Énoncés Verrouillés (Règles 1 & 5)

1. **Vérification du tag `prereg/qc-lean-w11a` et de son antériorité stricte :**
   ```text
   $ git tag -l "prereg/qc-lean-w11a" && git show -s --format="%H %ct %ci" prereg/qc-lean-w11a
   prereg/qc-lean-w11a
   b0b2c38696e833e2360a742d4f91656ac8156971 1797489497 2026-12-17 06:38:17 +0000

   $ git diff prereg/qc-lean-w11a -- prereg/QC-LEAN-W11A.json | wc -c
   0
   ```
   Comparaison des horodatages Unix (`stat -c "%Y %y %n"`) :
   - [`prereg/QC-LEAN-W11A.json`](../prereg/QC-LEAN-W11A.json) : `1797489420` (`2026-12-17 06:37:00 UTC`, unique fichier du commit tagué à `1797489497`, `0` octet modifié depuis le tag),
   - [`docs/LEAN4_QUANTUM_COMPUTING_LITERATURE_REVIEW.md`](../docs/LEAN4_QUANTUM_COMPUTING_LITERATURE_REVIEW.md) : `1797489508` (`06:38:28 UTC`, `+11 s` après le tag),
   - [`lean/CatCircuits/SymplecticPauliCatFrame.lean`](../lean/CatCircuits/SymplecticPauliCatFrame.lean) : `1797490192` (`06:49:52 UTC`, `+695 s` après le tag),
   - [`lean/CatCircuits/ProductCodeLDPCCat.lean`](../lean/CatCircuits/ProductCodeLDPCCat.lean) : `1797490353` (`06:52:33 UTC`, `+856 s` après le tag),
   - [`lean/CatCircuits.lean`](../lean/CatCircuits.lean) : `1797490495` (`06:54:55 UTC`, `+998 s` après le tag),
   - [`lean/docs/statement_lock.json`](../lean/docs/statement_lock.json) : `1797490510` (`06:55:10 UTC`, `+1013 s` après le tag).

2. **Immuabilité bit-à-bit des `7` modules Lean 4 préexistants (Règle 1 & critère d'arrêt H3) :**
   ```text
   $ git diff wave10/alice-bob-hackathon-devoxx-anb-examples-and-qc3-shard -- \
       lean/CatCircuits/DelayedMBU.lean \
       lean/CatCircuits/GatedImageCM.lean \
       lean/CatCircuits/QuantumFrustration_Piste3_E8_QEC.lean \
       lean/CatCircuits/AstrolabeQEC_Temporal8_E8.lean \
       lean/CatCircuits/A2TriangleBracket.lean \
       lean/CatCircuits/SteaneSoftCapacity.lean \
       lean/CatCircuits/FrustrationBridgePruning.lean | wc -c
   0
   ```
   Résultat : **`0` octet modifié** dans chacun des 7 modules `CatCircuits` antérieurs.

3. **Préservation intégrale des `172` empreintes amont dans [`lean/docs/statement_lock.json`](../lean/docs/statement_lock.json) :**
   La comparaison JSON directe entre `wave10/alice-bob-hackathon-devoxx-anb-examples-and-qc3-shard:lean/docs/statement_lock.json` (`5` modules verrouillés, `172` déclarations) et l'état courant (`7` modules verrouillés, `318` déclarations) atteste **`0` suppression et `0` mutation** sur les `172` empreintes SHA-256 tronquées préexistantes :
   - `CatCircuits/A2TriangleBracket.lean` : `16 / 16` empreintes identiques,
   - `CatCircuits/AstrolabeQEC_Temporal8_E8.lean` : `73 / 73` empreintes identiques,
   - `CatCircuits/FrustrationBridgePruning.lean` : `30 / 30` empreintes identiques,
   - `CatCircuits/QuantumFrustration_Piste3_E8_QEC.lean` : `42 / 42` empreintes identiques,
   - `CatCircuits/SteaneSoftCapacity.lean` : `11 / 11` empreintes identiques,
   - Ajouts exclusifs de la Vague 11A (`146` nouvelles déclarations verrouillées, portant le total à `172 + 146 = 318`) :
     - `CatCircuits/SymplecticPauliCatFrame.lean` : `76` déclarations verrouillées (`29` types/définitions + `47` théorèmes),
     - `CatCircuits/ProductCodeLDPCCat.lean` : `70` déclarations verrouillées (`38` types/définitions + `32` théorèmes, dont `"G_H8": "944caac053475f33"` bit-identique à la matrice `G_H8` de `QuantumFrustration_Piste3_E8_QEC.lean`).

---

## 2. Point 2 — Rejeu au Noyau Lean `v4.34.1`, Hygiène Syntaxique & Audit `#print axioms` des `249` Théorèmes Publics

1. **Compilation complète Lake et rejeu à froid sans cache sur `leanprover/lean4:v4.34.1` :**
   ```text
   $ PATH="/home/antigravity/.elan/bin:$PATH" lean --version
   Lean (version 4.34.1, x86_64-unknown-linux-gnu, commit 5045d0056413266e57c625dcd7c365b10e377c52, Release)

   $ cd lean && PATH="/home/antigravity/.elan/bin:$PATH" lake build
   Build completed successfully (12 jobs).

   $ /home/antigravity/.elan/bin/lean lean/CatCircuits/SymplecticPauliCatFrame.lean && \
     /home/antigravity/.elan/bin/lean lean/CatCircuits/ProductCodeLDPCCat.lean
   COLD LEAN EXIT: 0
   ```
   *(Note d'infrastructure : le binaire externe `nanoda` n'étant pas installé sur cette VM, l'élaboration et la vérification des termes de preuve ont été rejouées à froid par invocation directe du noyau `/home/antigravity/.elan/bin/lean` hors cache `.olean` en sus de `lake build`, conformément aux audits Lean précédents du dépôt.)*

2. **Scan `sorry_grep.py` et audit de surface méta-syntaxique :**
   ```text
   $ python3 solvers/astrolabe_qec/tools/sorry_grep.py --self-test && \
     python3 solvers/astrolabe_qec/tools/sorry_grep.py lean
   SELF-TEST ok -- comments and strings hidden, real occurrences visible
   G2 clean: no sorry/admit/native_decide in 1 libraries
   ```
   Un scan additionnel hors commentaires sur `SymplecticPauliCatFrame.lean` et `ProductCodeLDPCCat.lean` confirme **`0` occurrence** des mots-clés `axiom`, `constant`, `opaque`, `unsafe`, `partial`, `implemented_by`, `extern`, `macro`, `elab`, `syntax`, `sorry`, `admit` et `native_decide`.

3. **Vérification `statement_lock.py --check` sur les `7` modules verrouillés (`5` anciens + `2` nouveaux) :**
   ```text
   $ LEAN_PROJECT_ROOT=/home/antigravity/xaviercallens/SocrateAI-Scientific-QuantumComputing/lean \
       python3 solvers/astrolabe_qec/tools/statement_lock.py --check \
       lean/CatCircuits/QuantumFrustration_Piste3_E8_QEC.lean \
       lean/CatCircuits/AstrolabeQEC_Temporal8_E8.lean \
       lean/CatCircuits/A2TriangleBracket.lean \
       lean/CatCircuits/SteaneSoftCapacity.lean \
       lean/CatCircuits/FrustrationBridgePruning.lean \
       lean/CatCircuits/SymplecticPauliCatFrame.lean \
       lean/CatCircuits/ProductCodeLDPCCat.lean
   statement lock: OK
   ```

4. **Audit exhaustif `#print axioms` sur toute la bibliothèque `CatCircuits` (`249` théorèmes publics) :**
   ```text
   $ PATH="/home/antigravity/.elan/bin:$PATH" \
     LEAN_PROJECT_ROOT=/home/antigravity/xaviercallens/SocrateAI-Scientific-QuantumComputing/lean \
     python3 solvers/astrolabe_qec/tools/axiom_audit.py CatCircuits
   ...
   249 theorems audited, 0 failing
   ```

| Module `CatCircuits` | Théorèmes publics audités (`axiom_audit.py`) | Théorèmes `private` | Empreinte axiomatique vérifiée | `sorryAx` / `Lean.ofReduceBool` | Statut |
|---|---:|---:|---|---|---|
| `DelayedMBU.lean` *(préexistant)* | `35` | `5` | $\subseteq \{\texttt{propext}, \texttt{Classical.choice}, \texttt{Quot.sound}\}$ | `0 / 0` | **CONFORME** |
| `GatedImageCM.lean` *(préexistant)* | `52` | `0` | $\subseteq \{\texttt{propext}, \texttt{Classical.choice}, \texttt{Quot.sound}\}$ | `0 / 0` | **CONFORME** |
| `QuantumFrustration_Piste3_E8_QEC.lean` *(préexistant)* | `18` | `0` | $\subseteq \{\texttt{propext}, \texttt{Classical.choice}, \texttt{Quot.sound}\}$ | `0 / 0` | **CONFORME** |
| `AstrolabeQEC_Temporal8_E8.lean` *(préexistant)* | `35` | `0` | $\subseteq \{\texttt{propext}, \texttt{Classical.choice}, \texttt{Quot.sound}\}$ | `0 / 0` | **CONFORME** |
| `A2TriangleBracket.lean` *(préexistant)* | `7` | `0` | $\subseteq \{\texttt{propext}, \texttt{Classical.choice}, \texttt{Quot.sound}\}$ | `0 / 0` | **CONFORME** |
| `SteaneSoftCapacity.lean` *(préexistant)* | `7` | `0` | $\subseteq \{\texttt{propext}, \texttt{Quot.sound}\}$ | `0 / 0` | **CONFORME** |
| `FrustrationBridgePruning.lean` *(préexistant)* | `16` | `0` | $\subseteq \{\texttt{propext}, \texttt{Classical.choice}, \texttt{Quot.sound}\}$ | `0 / 0` | **CONFORME** |
| **`SymplecticPauliCatFrame.lean` (`Q2-21`, nouveau)** | **`47`** | **`0`** | **$\subseteq \{\texttt{propext}, \texttt{Quot.sound}\}$ (`0/47` utilise `Classical.choice`, `17/47` à liste vide `[]`)** | **`0 / 0`** | **CONFORME** |
| **`ProductCodeLDPCCat.lean` (`Q4-14`, nouveau)** | **`32`** | **`0`** | **$\subseteq \{\texttt{propext}, \texttt{Classical.choice}, \texttt{Quot.sound}\}$ (`30/32` sans `Classical.choice`, `3/32` à liste vide `[]`)** | **`0 / 0`** | **CONFORME** |
| **Total `CatCircuits`** | **`249`** | **`5`** (`254` au total) | **100 % $\subseteq \{\texttt{propext}, \texttt{Classical.choice}, \texttt{Quot.sound}\}$** | **`0 / 0`** | **PASS (`249/249`)** |

---

## 3. Point 3 — Tests de Mutation Contrefactuels au Noyau Lean `v4.34.1` (Anti-Vacuité)

Trois copies temporaires mutées ont été créées dans `/tmp/`, soumises directement à `/home/antigravity/.elan/bin/lean`, puis supprimées :

1. **Mutation `M1` (`/tmp/w11a_mut1_SymplecticPauliCatFrame.lean` — fausse préservation de `isPureZ` par Hadamard `conjH`) :**
   Injection de `(conjH (0 : Fin 1) (singleZ (0 : Fin 1))).x (0 : Fin 1) = false := by decide`.
   ```text
   === MUTATION 1 (conjH preserves isPureZ) exit=1 ===
   /tmp/w11a_mut1_SymplecticPauliCatFrame.lean:692:2: error: Tactic `decide` proved that the proposition
     (conjH 0 (singleZ 0)).x 0 = false
   is false
   ```
2. **Mutation `M2` (`/tmp/w11a_mut2_ProductCodeLDPCCat.lean` — fausse borne de distance minimale `d ≥ 21` sur `encodeProduct40`) :**
   Injection de `∀ k : Fin 16, k.val ≠ 0 → weight40 (encodeProduct40 (msg4FromFin16 k)) ≥ 21 := by decide`.
   ```text
   === MUTATION 2 (encodeProduct40 min_distance >= 21) exit=1 ===
   /tmp/w11a_mut2_ProductCodeLDPCCat.lean:603:2: error: Tactic `decide` proved that the proposition
     ∀ (k : Fin 16), ↑k ≠ 0 → weight40 (encodeProduct40 (msg4FromFin16 k)) ≥ 21
   is false
   ```
3. **Mutation `M3` (`/tmp/w11a_mut3_ProductCodeLDPCCat.lean` — fausse indépendance extrinsèque de `naiveGlobalMin4`) :**
   Injection de `∀ m0 mNew : Fin 16, naiveGlobalMin4 mNew.val 12 20 16 = naiveGlobalMin4 m0.val 12 20 16 := by decide`.
   ```text
   === MUTATION 3 (naiveGlobalMin4 extrinsic-independent) exit=1 ===
   /tmp/w11a_mut3_ProductCodeLDPCCat.lean:603:2: error: Tactic `decide` proved that the proposition
     ∀ (m0 mNew : Fin 16), naiveGlobalMin4 (↑mNew) 12 20 16 = naiveGlobalMin4 (↑m0) 12 20 16
   is false
   ```

Les trois mutations contrefactuelles sont rejetées de façon déterministe par le noyau Lean `v4.34.1` (`exit code = 1`), confirmant la non-vacuité des définitions `conjH`, `isPureZ`, `encodeProduct40`, `weight40` et `naiveGlobalMin4`.

---

## 4. Point 4 — Recoupement Indépendant par Matrices Complexes Unitaires & Algèbre $\mathbb{F}_2$ sous NumPy (`0` Import Producteur)

Le script autonome `/tmp/verify_w11a_independent.py` (exécuté puis supprimé de `/tmp/`) reconstruit indépendamment les opérateurs quantiques en algèbre linéaire complexe NumPy (`complex128`) et le code produit sur $\mathbb{F}_2$ :

| Test indépendant par second chemin NumPy | Domaine vérifié | Résultat observé | Statut |
|---|---|---|---|
| **Groupe de Pauli phasé `Pauli1` ($2\times 2$ complexe)** | `16` matrices unitaires $i^k \sigma_a$ distinctes ($\|M_p - M_q\|_F > 1{,}4$), table de produit $16 \times 16 = 256$, inverses $M^\dagger$, homomorphisme vers $\mathbb{F}_2^2$ | `256 / 256` produits exacts (`atol = 1e-15`) ; `160` paires commutantes ($\omega = 0$) et `96` paires anticommutantes ($\omega = 1$, $M_p M_q = - M_q M_p$) | **PASS** |
| **Conjugaison de Heisenberg $U P U^\dagger$ ($8\times 8$ sur 3 qubits)** | Conjugaison des `64` opérateurs de Pauli à 3 qubits par `H`, `S` ($3$ fils), `CX` et `CZ` ($6$ paires ordonnées $c \ne t$), soit $64 \times 18 = 1\,152$ conjugaisons matricielles | `1 152 / 1 152` concordances exactes (à phase $\pm 1$ près) avec `conjH`, `conjS`, `conjCX`, `conjCZ` ; identité $(I \otimes H)\,\mathrm{CX}_{0,1}\,(I \otimes H) = \mathrm{CZ}_{0,1}$ vérifiée à `1e-15` | **PASS** |
| **Préservation de biais chat & `NC-LEAN-W11A-01`** | Sous-espace purement diagonal $\{I, Z\}^{\otimes 3}$ (`8` opérateurs) sous `S`, `CX`, `CZ` vs `H` | Norme hors-diagonale `0.0` (`atol = 1e-15`) sous `{S, CX, CZ}` ; $H Z H^\dagger = X$ convertit intégralement l'erreur de phase en bit-flip (`NC-LEAN-W11A-01`) | **PASS** |
| **Téléportation quantique à 3 qubits & `NC-LEAN-W11A-02`** | Vecteur d'état générique $(\cos\frac{\theta}{2}|0\rangle + e^{i\varphi}\sin\frac{\theta}{2}|1\rangle) \otimes |\Phi^+\rangle$ sous `H_0 ∘ CX_{0,1}` sur `4` erreurs d'entrée $\times$ `4` branches `(mz, mx)` | Probabilité `0.25` par branche ; fidélité `1.000000000000000` après $Z^{m_z} X^{m_x}$ (`16/16`) ; sous `mz ↔ mx` inversés, erreur résiduelle exacte $Y$ sur `(1,0)` et `(0,1)` (`NC-LEAN-W11A-02`) | **PASS** |
| **Code produit 2D $H_8 \otimes \mathrm{Rep}_5 = [40, 4, 20]$ sur $\mathbb{F}_2$** | Énumérateur des poids sur les `16` mots de code + élimination de Gauss $\mathbb{F}_2$ sur la matrice complète $52 \times 40$ (`20` checks $H_8$ + `32` checks verticaux) | Distribution des poids **`{0: 1, 20: 14, 40: 1}`** (`(1, 14, 1)`, $d = 20$ atteinte) ; rang $\mathbb{F}_2 = 36$, dimension du noyau $40 - 36 = 4$ (caractérisation exacte des `16` mots sans mot parasite) | **PASS** |
| **Localisation 2D et vote majoritaire vertical `Rep₅`** | Balayage exhaustif de toutes les erreurs de poids 1 (`16 × 40 = 640`), poids 2 même colonne (`16 × 8 × 10 = 1 280`) et poids 3 même colonne (`16 × 8 × 10 = 1 280`) | `640 / 640` erreurs 1-qubit localisées et corrigées ; `1 280 / 1 280` doubles erreurs verticales corrigées par `colMajority5` ; `1 280 / 1 280` triples erreurs inversent `colMajority5` | **PASS** |
| **Min-Sum amorti sans multiplication & `NC-LEAN-W11A-03`** | Témoin de degré 4 `(-4, 12, 20, -16)`, contraste `naiveGlobalMin4`, et `10 000` quadruplets LLR entiers signés aléatoires (`seed = 20261217`) | **`extrinsicMsg4(-4, 12, 20, -16) == (-9, 3, 3, -3)`** ; `naiveGlobalMin4(4,12,20,16) = 3 ≠ 0 = naiveGlobalMin4(0,12,20,16)` ; `40 000 / 40 000` perturbations auto-cibles invariantes | **PASS** |

---

## 5. Point 5 — Audit Sémantique et Fidélité Mathématique des `79` Nouveaux Théorèmes (`Q2-21` & `Q4-14`)

### 5.1 [`lean/CatCircuits/SymplecticPauliCatFrame.lean`](../lean/CatCircuits/SymplecticPauliCatFrame.lean) (`Q2-21` — `47` théorèmes publics)

- **Section 1 (`15` théorèmes, groupe `Pauli1` à 16 éléments) :** bijection `toSymp`/`ofSymp` entre `{I, X, Y, Z}` et `Bool × Bool`, 2-cocycle de phase `axisMul_cocycle_assoc` sur `Fin 4`, associativité complète `pauli1_mul_assoc` sur les $16^3 = 4\,096$ triplets, neutre et inverse bilatères, morphisme de quotient `toSymp_mul1_hom` vers $(\mathbb{F}_2^2, \oplus)$ et caractérisation exacte de la commutation/anticommutation phasée par `sympInnerBit`.
- **Section 2 (`13` théorèmes, trame symplectique `SympVec n` à $n$ qubits arbitraires) :** quantification universelle sur **`{n : Nat}` quelconque** (non bornée à une taille fixe), involution `sympMul_self_cancel`, caractère alterné `sympInner_self_zero`, symétrie en caractéristique 2 `sympInner_symm`, $\mathbb{F}_2$-bilinéarité à gauche et à droite, et clôture des sous-groupes stabilisateurs isotropes `isotropic_mul_closed`.
- **Section 3 (`16` théorèmes, conjugaison de Clifford à préservation de biais & `NC-LEAN-W11A-01`) :**
  - Préservation inductive de `isPureZ` ($x \equiv \mathrm{false}$) à travers tout circuit de profondeur arbitraire composé de `{S, CX, CZ}` (`biasPreservingCircuit_preserves_pureZ`).
  - Garde explicite de non-dégénérescence des fils `c ≠ t` (resp. `a ≠ b`) sur `conjCX_involution`, `conjCZ_involution`, `conjH_conjCX_conjH_eq_conjCZ`, `conjCX_preserves_sympInner` et `conjCZ_preserves_sympInner` (indispensable mathématiquement car un `CX` dégénéré `c = t` annulerait `(x_c, z_c)` et sortirait de $\mathrm{Sp}(2n, \mathbb{F}_2)$ ; l'auteur a posé l'hypothèse exacte `c ≠ t` pour tout $n \in \mathbb{N}$).
  - Contrôle négatif formel `hadamard_breaks_pureZ_bias` (`NC-LEAN-W11A-01`) établi pour tout `{n : Nat}` et tout fil `q : Fin n`.
- **Section 4 (`3` théorèmes, *feed-forward* classique `if_test` de téléportation & `NC-LEAN-W11A-02`) :** annulation exacte du sous-produit de mesure de Bell sur les 4 branches (`teleport_feedforward_cancels_all_branches`), préservation covariante de toute erreur logique amont (`teleport_feedforward_preserves_input_frame`), et échec prouvé du câblage croisé `mz ↔ mx` sur `(true, false)` et `(false, true)` (`swapped_teleport_feedforward_fails`, `NC-LEAN-W11A-02`).

### 5.2 [`lean/CatCircuits/ProductCodeLDPCCat.lean`](../lean/CatCircuits/ProductCodeLDPCCat.lean) (`Q4-14` — `32` théorèmes publics)

- **Section 1 (`21` théorèmes, code produit 2D $H_8 [8, 4, 4] \otimes \mathrm{Rep}_5 [5, 1, 5] = [40, 4, 20]$ sur `Grid5x8`) :**
  - Auto-orthogonalité `h8_row_self_orthogonal`, annulation des `20` syndromes horizontaux $H_8$ et des `32` parités verticales `Rep₅`, caractérisation structurelle universelle `allColParityConsistent_implies_rows_equal` sur l'espace complet des $2^{40}$ grilles `Grid5x8` (sans énumération brute), injectivité `encodeProduct40_injective` ($k = 4$), distance minimale $d \ge 20$ et atteinte exacte $d = 20$, énumérateur complet `(1, 14, 1)` sur `{0, 20, 40}`, et rayon de décodage borné unique $t = 9$.
  - Recouvrement covariant sur tout mot de code `k : Fin 16` d'une erreur 1-qubit quelconque `(r0, c0)` (`single_qubit_error_on_any_codeword_recovered`), correction de toute paire d'erreurs distinctes `r1 ≠ r2` dans une même colonne (`two_errors_same_column_recovered_by_colMajority5`), et théorème de netteté à 3 erreurs `r1 < r2 < r3` inversant le vote majoritaire vertical (`three_errors_same_column_flips_colMajority5`).
- **Section 2 (`11` théorèmes, mise à jour check-vers-variable Min-Sum amortie sans multiplication & `NC-LEAN-W11A-03`) :**
  - Propriétés arithmétiques exactes sur `Nat` de l'amortissement par décalage `dampedShift4 m = m - m / 4` (`0` DSP) : point fixe en `0`, contractivité `dampedShift4 m ≤ m`, monotonie sur tout `a ≤ b`, et préservation de la stricte positivité `1 ≤ dampedShift4 m` dès `2 ≤ m` (évitant l'effondrement prématuré des LLR).
  - Indépendance extrinsèque universelle en magnitude (`Nat`), en signe (`Bool`) et en message LLR entier signé (`Int`) vis-à-vis de l'entrée propre de la variable cible `target : Fin 4` (`extrinsicMsg4_independent_of_self`), décomposition matérielle `(min₁, min₂)` (`extrinsicMag4_two_min_split`), témoin concret `extrinsicMsg4_wave6_witness` (`(-4, 12, 20, -16) ↦ (-9, 3, 3, -3)`), et contrôle négatif `NC-LEAN-W11A-03` (`naiveGlobalMin4_violates_extrinsic_independence` & `naiveGlobalMin4_vs_extrinsicMag4_contrast`).

---

## 6. Point 6 — Audit des Citations Tier L, Hygiène Lexicale (`AGENTS.md` §2) & Synthèse du Verdict

1. **Vérification indépendante des sources de [`docs/LEAN4_QUANTUM_COMPUTING_LITERATURE_REVIEW.md`](../docs/LEAN4_QUANTUM_COMPUTING_LITERATURE_REVIEW.md) (Règles 4 & 7) :**
   - La table de la Section 2 distingue explicitement le statut de revue de chaque entrée : **Peer-reviewed** (*PRX Intelligence* `DOI: 10.1103/vn2w-p188` du 23 nov. 2026 pour He & Zeng, vérifié avec ses `14 116` codes non additifs de distance 2, ses `12` candidats `((7, 2, 3))` dont `10` réalisations exactes et `2` preuves d'impossibilité à `17`/`19` équations de Knill–Laflamme, et son architecture à 3 agents séparant `Verification Agent`), *Preprint* (`arXiv:2611.09822v3`, `arXiv:2611.41529v1`, `arXiv:2510.08672v1`, `arXiv:2607.05492v1`, `arXiv:2605.16523v1` avec codes BB `[[90, 8, 10]]` et `[[70, 6, 9]]`, `arXiv:2607.07857` sur `v4.37.0-rc2`, `arXiv:2607.09632`, `arXiv:2612.23385v1`) et *Bibliothèque ouverte* (`QECLean`, `inQWIRE/LeanQuantum`, `QudeLeap/Lean-QuantumAlg`, `zxLean`, `passive-quantum-memory`, `lean-quantum-circuits`).
   - Le décompte local de la Section 3.1 (`175` théorèmes totaux sur les 7 modules `CatCircuits` préexistants : `40 + 52 + 18 + 35 + 7 + 7 + 16 = 175`, soit `170` théorèmes publics + `5` `private theorem` dans `DelayedMBU.lean`) est exact.
   - *Observation bibliographique mineure (non bloquante)* : sur la prépublication `QuAIR/Lean-QIT` (`arXiv:2607.09632`, juil. 2026), la liste d'auteurs sur arXiv débute par `C. Zhu, Z. Tang, G. Zhen, ...` avec `X. Wang` en auteur senior du groupe QuAIR (la ligne 38 cite `X. Wang, C. Zhu, Z. Tang, L. Zhang et al.`). L'identifiant `arXiv:2607.09632`, le titre, la date et le périmètre technique sont exacts.

2. **Hygiène lexicale stricte (`AGENTS.md` §2) et portes externes (Règle 9) :**
   - Le scan automatisé par expressions régulières insensibles à la casse confirme **`0` occurrence** des locutions interdites par l'encadré *Vocabulaire interdit* de `AGENTS.md` §2 dans [`prereg/QC-LEAN-W11A.json`](../prereg/QC-LEAN-W11A.json), [`docs/LEAN4_QUANTUM_COMPUTING_LITERATURE_REVIEW.md`](../docs/LEAN4_QUANTUM_COMPUTING_LITERATURE_REVIEW.md), [`lean/CatCircuits/SymplecticPauliCatFrame.lean`](../lean/CatCircuits/SymplecticPauliCatFrame.lean), [`lean/CatCircuits/ProductCodeLDPCCat.lean`](../lean/CatCircuits/ProductCodeLDPCCat.lean), ainsi que dans le présent rapport d'audit.
   - La Section 5 de la revue rappelle explicitement que les preuves formelles Lean 4 ne remplacent pas une caractérisation physique sur QPU réel (`Boson 4`, relevant du Tier N / Tier X sous `H-GCP`) et qu'aucune action externe n'est entreprise (`H-EXT`).

3. **Synthèse des tiers proposés et verdict :**

| Livrable Vague 11A (`QC-LEAN-W11A`) | Vérifications `T1-Verifier` réussies | Tier proposé (soumis à `H-TIER`) | Verdict |
|---|---|---|---|
| **[`docs/LEAN4_QUANTUM_COMPUTING_LITERATURE_REVIEW.md`](../docs/LEAN4_QUANTUM_COMPUTING_LITERATURE_REVIEW.md)** | `12` entrées publiques 2025–2026 vérifiées (`arXiv` / `DOI` *PRX Intelligence*), distinction *Peer-reviewed* vs *Preprint*, inventaire SocrateAI exact, `0` locution interdite | `proposed tier L (awaiting H-TIER)` | **PASS** |
| **[`lean/CatCircuits/SymplecticPauliCatFrame.lean`](../lean/CatCircuits/SymplecticPauliCatFrame.lean) (`Q2-21`)** | `47 / 47` théorèmes publics compilés au noyau Lean `v4.34.1`, `0 sorry`, `0 native_decide`, axiomes $\subseteq \{\texttt{propext}, \texttt{Quot.sound}\}$, `76` déclarations verrouillées, mutation `M1` rejetée (`exit=1`), `256` produits `Pauli1` + `1 152` conjugaisons $8\times 8$ + `16/16` branches de téléportation recoupés sous NumPy (`NC-LEAN-W11A-01` & `02`) | `proposed tier A (awaiting H-TIER)` | **PASS** |
| **[`lean/CatCircuits/ProductCodeLDPCCat.lean`](../lean/CatCircuits/ProductCodeLDPCCat.lean) (`Q4-14`)** | `32 / 32` théorèmes publics compilés au noyau Lean `v4.34.1`, `0 sorry`, `0 native_decide`, axiomes $\subseteq \{\texttt{propext}, \texttt{Classical.choice}, \texttt{Quot.sound}\}$, `70` déclarations verrouillées, mutations `M2` & `M3` rejetées (`exit=1`), code `[40, 4, 20]` (rang $\mathbb{F}_2 = 36$, poids `(1, 14, 1)`, `640 + 1 280 + 1 280` tests d'erreurs) et témoin `(-9, 3, 3, -3)` + `10 000` essais Min-Sum recoupés sous NumPy (`NC-LEAN-W11A-03`) | `proposed tier A (awaiting H-TIER)` | **PASS** |
| **Intégrité globale `CatCircuits` & `statement_lock.json`** | `0` octet modifié dans les `7` modules préexistants, `172 / 172` empreintes amont préservées (`318` au total), `249 / 249` théorèmes publics audités sans échec | Conformité Règles 1, 2, 3, 4, 5, 7, 9 | **PASS** |

**Verdict global `T1-Verifier` :** **`PASS (proposed tier A / L — awaiting H-TIER)`**.
