# Note Technique A — Vérification formelle Lean 4 & audit statique Qualtran de la compilation `delayed_mbu` (`Alice-Bob-SW/schar-code`)

**Destinataires scientifiques visés (diffusion soumise à la porte humaine `H-EXT` / `H-PUB`) :**
- **LMF / Équipe QUACS** (Université Paris-Saclay / CNRS / CentraleSupélec / ENS Paris-Saclay — Benoît Valiron, Vladimir Zamdzhiev, Pablo Arrighi)
- **Équipe Compilation & Architecture Tolérante aux Fautes d'Alice & Bob** (`Alice-Bob-SW/schar-code`, `arXiv:2610.37839`, `arXiv:2610.37840`)

**Statut épistémique global :**
- Preuves noyau Lean 4.34.1 ([`lean/CatCircuits/DelayedMBU.lean`](../lean/CatCircuits/DelayedMBU.lean)) : **`proposed tier A (awaiting H-TIER)`** — `lake build` vert, zéro `sorry`, axiomes restreints à `[propext, Quot.sound]`.
- Auditeur statique DAG Qualtran & portabilité FeMoco ([`solvers/schar_audit/`](../solvers/schar_audit/)) : **`proposed tier B/N (awaiting H-TIER)`** — arithmétique exacte sur $\mathbb{F}_2^n$ + vérification exhaustive par vecteur d'état sur petites largeurs $n \in \{2, 3, 4\}$.

---

## 1. Contexte et angle mort identifié dans `schar-code`

Les estimations de ressources 2026 d'Alice & Bob pour la factorisation RSA-2048 et le logarithme discret elliptique `secp256k1` (`arXiv:2610.37839`, *The Cost of Breaking Elliptic Curves with Cat Qubits*, dépôt [`Alice-Bob-SW/schar-code`](https://github.com/Alice-Bob-SW/schar-code) au commit `a1098359`) reposent sur le mode de compilation **`delayed_mbu`** (*Delayed Measurement-Based Uncomputation*).

Dans ce mode, les désallocations conditionnelles d'ancillas (sous-blocs `ComputeExponent`, `ComputeResidue` et `AccumulateResidue`) ne corrigent pas immédiatement les déphasages $Z$ induits par les mesures en base $X$ ($M_X$) ; les parités binaires issues des mesures $M_X$ sont accumulées classiquement et fusionnées dans une unique table de consultation `Phaseup` ultérieure :
- Le `README.md` de `schar-code` indique explicitement que les portes `Phaseup` fusionnées en mode `delayed_mbu` sont modélisées comme des *placeholders* de coût dans Qualtran et que l'équivalence de phase exacte entre `delayed_mbu` et `immediate_mbu` n'est pas couverte par les tests de simulation classiques du dépôt.

---

## 2. Résultats formels en Lean 4.34.1 (`lean/CatCircuits/DelayedMBU.lean`)

Nous modélisons l'état quantique d'un registre de données $x \in \mathbb{F}_2^d$ couplé à $k$ ancillas préparées par $f : \mathbb{F}_2^d \to \mathbb{F}_2^k$ après mesure projective en base de Hadamard d'issue $m \in \mathbb{F}_2^k$, ainsi que l'algèbre de groupe abélien des corrections diagonales de phase $(-1)^{\phi(x)}$ (isomorphe à $(\mathbb{F}_2^{2^d}, \oplus)$).

| Théorème Lean 4 ([`DelayedMBU.lean`](../lean/CatCircuits/DelayedMBU.lean)) | Contenu mathématique | Axiomes (`#print axioms`) | Tier |
|---|---|---|---|
| `mx_post_measurement_phase` | Après préparation $\|x\rangle\|f(x)\rangle$ et mesure $M_X$ d'issue $m \in \mathbb{F}_2^k$, l'amplitude résiduelle sur $\|x\rangle$ porte le facteur de signe $(-1)^{\langle m, f(x)\rangle_{\mathbb{F}_2}}$. | `[propext, Quot.sound]` | `proposed tier A` |
| `phaseup_fusion_homomorphism` | Homomorphisme exact de groupe : deux corrections diagonales `Phaseup` de tables $\phi_1, \phi_2$ appliquées séquentiellement coïncident point par point avec une unique table `Phaseup` de parité $\phi_1 \oplus \phi_2$. | `[propext, Quot.sound]` | `proposed tier A` |
| `diagonal_commutes_with_phasefix` | Commutation de toute porte diagonale en base de calcul (addition modulaire classique, comparateur, `Lookup`, `CtrlScaleModAdd` diagonal sur le registre de contrôle) avec les phases $Z$ différées. | `[propext, Quot.sound]` | `proposed tier A` |
| `delayed_mbu_phase_equiv` | Équivalence d'état exacte (phase globale incluse) entre `immediate_mbu` ($k$ corrections immédiates entrelacées avec des opérations diagonales) et `delayed_mbu` (une seule correction `Phaseup` fusionnée en fin de fenêtre). | `[propext, Quot.sound]` | `proposed tier A` |
| `underflow_xor_phasefix_equiv` | **Pont non-diagonal (`ModSub`)** : lorsqu'une porte $X$ de complément à deux inverse un registre $x \mapsto \bar{x} = x \oplus \mathbf{1}$ conditionnellement à un bit de retenue `underflow`, la conjugaison $X^{\otimes n} (-1)^{\langle m, x\rangle} X^{\otimes n} = (-1)^{\langle m, \mathbf{1}\rangle} (-1)^{\langle m, x\rangle}$ préserve l'état après mise à jour scalaire de la parité par `underflow && parity(m)`. | `[propext, Quot.sound]` | `proposed tier A` |

---

## 3. Audit statique du DAG Qualtran et constat d'audit `FINDING-SCHAR-01`

L'auditeur Python/Qualtran ([`solvers/schar_audit/audit_mbu.py`](../solvers/schar_audit/audit_mbu.py)) inspecte le graphe orienté acyclique (DAG) des *bloqs* `ComputeExponent`, `ComputeResidue` et `AccumulateResidue` du code source `schar-code` (`a1098359`) :

1. **Vérification des invariants de commutation :**
   - `ComputeResidue` et `AccumulateResidue` respectent intégralement l'invariant diagonal sur toute la fenêtre séparant les mesures $M_X$ différées de la porte `Phaseup` fusionnée.
   - Dans `ComputeExponent` (`src/scharcode/bloqs/factoring/mod_exp.py` / `mod_sub.py`), l'auditeur détecte automatiquement la porte non-diagonale conditionnelle de complément à deux (`X`-mask contrôlé par `underflow` dans `ModSub`).
2. **Constat constructif `FINDING-SCHAR-01` :**
   - En vertu du théorème Lean `underflow_xor_phasefix_equiv`, la traversée du masque $X^{\otimes n}$ par une phase différée $(-1)^{\langle m, x\rangle}$ introduit un facteur de phase conditionnel $(-1)^{\texttt{underflow} \cdot (\bigoplus_j m_j)}$ sur le qubit `underflow` (c'est-à-dire une porte $Z$ sur `underflow` lorsque le poids de Hamming des issues $M_X$ différées est impair).
   - Ce suivi classique à 1 bit (`underflow_z_parity ^= popcount(m) & 1`, coût matériel nul : mise à jour Pauli en logiciel) n'est pas explicité dans le commentaire placeholder de `schar-code`, alors qu'il est indispensable dès que l'on instancie la table `Phaseup` réelle sur matériel ou simulateur Clifford+T.
   - **Contrôle négatif vérifié :** une porte Hadamard $H$ injectée artificiellement sur un fil porteur d'une parité $Z$ différée est rejetée à 100 % par l'auditeur (`FAIL_NON_DIAGONAL_GATE`), et l'omission de la correction `Z(underflow)` produit une divergence mesurable sur vecteur d'état exact ($n \in \{2, 3, 4\}$).

---

## 4. Portabilité vers la simulation chimique FeMoco (`arXiv:2610.37840`)

L'évaluation de portabilité ([`solvers/schar_audit/femoco_portability.py`](../solvers/schar_audit/femoco_portability.py)) montre que les primitives QROM / `SelectSwapQROM` et de chargement d'amplitudes THC (*Tensor Hypercontraction*) utilisées dans `arXiv:2610.37840` (*Fault-Tolerant Quantum Simulation of FeMoco with Cat Qubits*) reposent exactement sur le même motif algébrique : désallocation par $M_X$ d'un registre de sortie QROM suivie d'une table `Phaseup` sur le registre d'indexation. Les théorèmes `phaseup_fusion_homomorphism` et `delayed_mbu_phase_equiv` s'y appliquent sans modification d'énoncé (`100 %` des primitives de *measurement-based QROM uncomputation* couvertes par l'invariant diagonal).

---

## 5. Reproduction en une commande

```bash
# 1. Compilation et vérification par le noyau Lean 4.34.1 :
cd lean && ~/.elan/bin/lake build

# 2. Audit DAG Qualtran, contrôle négatif Hadamard, vecteur d'état exact et portabilité FeMoco :
pytest -q solvers/schar_audit/test_audit_mbu.py
```
