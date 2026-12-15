# Rapport d'Audit Indépendant `T1-Verifier` — `QC4-P1` (`Astrolabe-QEC` $E_8$ Niveau 1 : 8 Tranches Temporelles sur Qubit Unique, Preuves Lean 4, Cœur `#![no_std]` Rust & Banc Qubit de Chat 2-Photons)

- **Identifiant de pré-enregistrement :** [`prereg/QC4-P1.json`](../prereg/QC4-P1.json) (tag git `prereg/qc4-P1` sur le commit `3db7676620c49bd13cf8c9a79561ab46052c1c37`, `2026-12-14 21:15:45 UTC`, epoch `1797282945`, scellé antérieurement à toute écriture des modules d'implémentation)
- **Branche auditée :** `exp/qc4-p1-temporal8-e8` + espace de travail autonome miroir `/home/antigravity/quantum-frustration-piste3`
- **Rôle d'audit :** `T1-Verifier` (Règle 2 de [`AGENTS.md`](../AGENTS.md) : `Producteur ≠ Vérificateur`, lecture seule stricte sur `lean/`, `solvers/astrolabe_qec/`, `prereg/` et `/home/antigravity/quantum-frustration-piste3`)
- **Script de vérification indépendant par second chemin :** [`verification/verify_astrolabe_e8_independent.py`](verify_astrolabe_e8_independent.py)
- **Transparence d'exécution multi-agents (Règles 2 & 3) :** Cet audit `T1-Verifier` a été conduit dans une session de sous-agent isolée sans partage de code avec l'implémentation producteur. Toute promotion épistémique définitive ainsi que le rejeu externe `nanoda` en intégration continue demeurent soumis à la porte humaine **`H-TIER`**.
- **Verdict final :** **`PASS (proposed tier A + B/N [Tier X] — awaiting H-TIER)`**

---

## 1. Vérification du pré-enregistrement et de l'intégrité des énoncés verrouillés (Règles 1 & 5)

1. **Conformité Règle 1 (modules Lean verrouillés des Vagues 1 à 3) :**
   - `git diff prereg/qc4-P1 -- lean/CatCircuits/DelayedMBU.lean lean/CatCircuits/GatedImageCM.lean | wc -c` retourne exactement **`0` octet** modifié.
   - Seul [`lean/CatCircuits.lean`](../lean/CatCircuits.lean) ajoute les deux lignes d'import `import CatCircuits.QuantumFrustration_Piste3_E8_QEC` et `import CatCircuits.AstrolabeQEC_Temporal8_E8`.
2. **Conformité Règle 5 (antériorité chronologique et immuabilité du pré-enregistrement) :**
   - `git diff prereg/qc4-P1 -- prereg/QC4-P1.json | wc -c` retourne **`0` octet** modifié.
   - Le tag `prereg/qc4-P1` (`1797282945`, `21:15:45 UTC`) précède strictement tous les artefacts d'implémentation :
     - [`lean/CatCircuits/QuantumFrustration_Piste3_E8_QEC.lean`](../lean/CatCircuits/QuantumFrustration_Piste3_E8_QEC.lean) : epoch `1797283228` (`21:20:28 UTC`),
     - [`solvers/astrolabe_qec/rust_nostd/src/lib.rs`](../solvers/astrolabe_qec/rust_nostd/src/lib.rs) : epoch `1797283633` (`21:27:13 UTC`),
     - [`lean/CatCircuits/AstrolabeQEC_Temporal8_E8.lean`](../lean/CatCircuits/AstrolabeQEC_Temporal8_E8.lean) : epoch `1797284186` (`21:36:26 UTC`),
     - [`solvers/astrolabe_qec/bench_alice_bob/run_temporal8_cat_benchmark.py`](../solvers/astrolabe_qec/bench_alice_bob/run_temporal8_cat_benchmark.py) : epoch `1797284289` (`21:38:09 UTC`).

---

## 2. Audit indépendant du noyau Lean `v4.34.1` et de la fidélité mathématique (Tier A)

### 2.1 Recompilation noyau, portes `sorry_grep` / `axiom_audit` et sondes contrefactuelles (`NC-QC4-04`)

1. **Compilation noyau Lean `v4.34.1` :**
   ```text
   $ /home/antigravity/.elan/bin/lake build CatCircuits
   Build completed successfully (7 jobs).
   ```
2. **Scan syntaxique hors commentaires et chaînes (`sorry_grep.py`) :**
   - `python3 solvers/astrolabe_qec/tools/sorry_grep.py --self-test` : `SELF-TEST ok -- comments and strings hidden, real occurrences visible` (code retour `0`).
   - `python3 solvers/astrolabe_qec/tools/sorry_grep.py lean/CatCircuits` : `G2 clean: no sorry/admit/native_decide in 1 libraries` (`0` occurrence sur l'ensemble de `lean/CatCircuits/`).
3. **Sondes négatives contrefactuelles indépendantes dans `/tmp` (`NC-QC4-04`) :**
   - Injection d'un `theorem bad_thm : 1 + 1 = 3 := by sorry` dans `/tmp/qc4_p1_neg_probe/InjectedSorry.lean` (accompagné d'un docstring mentionnant `sorry`) : `sorry_grep.py` rejette le fichier avec **`exit_code = 1`** en pointant exactement la ligne 4 tout en ignorant le docstring.
   - Injection d'un axiome ad hoc `axiom fake_oracle : False` et d'un théorème dérivé `bad_from_axiom` dans un projet isolé `/tmp/qc4_p1_axiom_probe/ProbeAxiom.lean` : `axiom_audit.py` rejette le module avec **`exit_code = 1`** (`FAIL ProbeAxiom.bad_from_axiom ['ProbeAxiom.fake_oracle']`).
4. **Audit exhaustif `#print axioms` (`53` théorèmes sur les deux modules) :**
   - Exécution directe de `LEAN_PROJECT_ROOT=.../lean python3 solvers/astrolabe_qec/tools/axiom_audit.py CatCircuits/QuantumFrustration_Piste3_E8_QEC.lean CatCircuits/AstrolabeQEC_Temporal8_E8.lean` : **`53 theorems audited, 0 failing`** (`18` dans `QuantumFrustration_Piste3_E8_QEC.lean` + `35` dans `AstrolabeQEC_Temporal8_E8.lean`).
   - Chaque théorème dépend uniquement d'un sous-ensemble de `{propext, Classical.choice, Quot.sound}` (`0` occurrence de `sorryAx` ni de `Lean.ofReduceBool`). Huit théorèmes décidables sur types finis (dont `dual_rule_brasV_forced`, `dual_rule_bras0_negative_control` et les 5 certificats d'appartenance `cat*_in_E8`) affichent `[]` (aucun axiome requis par le noyau).
   - *Note d'outillage externe :* le binaire tiers `nanoda` n'étant pas préinstallé sur cette VM bac-à-sable, la double vérification noyau a été effectuée via recompilation complète dans les deux projets Lake distincts (`lean/` et `~/quantum-frustration-piste3/`) ; le rejeu `nanoda` reste inscrit sous la revue `H-TIER`.

| Module / Bloc | Théorèmes principaux audités | Axiomes rapportés par Lean `v4.34.1` | Conformité `AGENTS.md` §2 |
|---|---|---|---|
| `Piste3` — Dualité $^4\mathrm{He}$ (`NC-QC4-01`) | `dual_rule_brasV_forced`, `dual_rule_bras0_negative_control`, `dual_rule_same_phase_trivial`, `dual_scale_u_floor` | `[]` / `[Quot.sound, propext]` | Conforme (sous-ensemble de `{propext, Classical.choice, Quot.sound}`) |
| `Piste3` — Hamming étendu $H_8 [8,4,4]$ & Construction A | `h8_self_orthogonal`, `h8_codeword_zero_syndrome`, `h8_doubly_even`, `h8_min_distance_4`, `h8_weight4_count_14`, `e8_constructionA_kissing_240`, `h8_single_error_syndromes_distinct` | `[propext]` / `[Quot.sound, propext]` | Conforme (`2 * 8 + 14 * 16 = 240` racines minimales) |
| `Piste3` — Code CSS de Steane $[[7,1,3]]$ | `steane_css_commutation`, `steane_stabilizer_weight_4`, `steane_single_qubit_error_identifiable` | `[propext]` / `[Quot.sound, propext]` | Conforme ($H_X H_Z^T = 0 \pmod 2$, 7 syndromes distincts non nuls) |
| `Piste3` — Sous-réseau pair $D_8$ | `sum_flipCoord`, `decodeD8_always_even_parity`, `decodeD8_preserves_valid_point` | `[Classical.choice, Quot.sound, propext]` | Conforme |
| `Temporal8` — Géométrie $2 E_8$ & Optimalité Conway–Sloane | `inE8Half_iff_cosets`, `decodeE8Int_in_E8`, `distSqLutHw_eq_even`, `distSqLutHw_eq_odd`, `decodeD8Int_optimal`, `decodeE8Int_optimal` | `[Quot.sound, propext]` / `[Classical.choice, Quot.sound, propext]` | Conforme |
| `Temporal8` — Robustesse temporelle & `NC-QC4-02` | `glitch_strictly_closer_to_true_point`, `decodeE8Int_restores_single_slice_glitch`, `temporal_glitch_vs_persistent_jump_separable`, `severe_spike_mean_fails_while_e8_majority_holds`, `temporal_permutation_destroys_jump_signature` | `[propext]` à `[Classical.choice, Quot.sound, propext]` | Conforme |

### 2.2 Audit de fidélité mathématique et de non-vacuité des définitions et énoncés

1. **Représentation demi-entière exacte de $E_8$ (`InE8Half` & `inE8Half_iff_cosets`) :**
   - Un point $x_{\mathrm{réel}} \in E_8 = D_8 \cup (D_8 + \tfrac{1}{2}\mathbf{1}_8)$ est représenté sans perte par le vecteur entier $w = 2 x_{\mathrm{réel}} \in 2 E_8 \subset \mathbb{Z}^8$.
   - `InE8Half w` disjoint `InD8EvenHalf w` (8 coordonnées paires et $\sum w_i \equiv 0 \pmod 4$) et `InD8OddHalf w` (8 coordonnées impaires et $\sum w_i \equiv 0 \pmod 4$).
   - L'équivalence bilatérale [`inE8Half_iff_cosets`](../lean/CatCircuits/AstrolabeQEC_Temporal8_E8.lean#L78-L106) établit formellement l'identité entre `InE8Half w` et l'existence de $u \in \mathbb{Z}^8$ de somme paire (`u.isEvenParity`) tel que $w = 2u$ (`scale2 u`) ou $w = 2u + \mathbf{1}_8$ (`shift1 (scale2 u)`). Cela écarte tout biais lié à l'opérateur `%` sur entiers négatifs.
2. **Séparation stricte entre l'algorithme sans multiplication (`decodeE8Int`) et la forme quadratique mathématique (`distSqE8`) :**
   - L'inspection intégrale de l'arbre d'appels de [`decodeE8Int`](../lean/CatCircuits/AstrolabeQEC_Temporal8_E8.lean#L194-L197) (`doubleInt`, `quadInt`, `scale2`, `shift1`, `sub2All`, `roundDiv4`, `absInt`, `roundErr4`, `flipStep`, `argmaxAbsErr`, `coordAt`, `flipCoord`, `roundVec4`, `errVec4`, `decodeD8Int`, `sqLut5Hw`, `distSqLutHw`) confirme **`0` type ou opération en virgule flottante** et **`0` opérateur de multiplication `*`** dans tout le chemin de décodage : seuls des additions, soustractions, comparaisons, divisions entières par constante puissance de deux (`/ 4` sur entiers positifs dans `roundDiv4`), tests de parité `% 2` et la table à 5 entrées `sqLut5Hw` (`{0, 1, 4, 9, 16}`) sont utilisés.
   - À l'inverse, la métrique d'optimalité [`distSqE8`](../lean/CatCircuits/AstrolabeQEC_Temporal8_E8.lean#L109-L115) utilise la véritable forme quadratique euclidienne non bornée `sqInt (y_i - 2 * w_i)` où `sqInt z := z * z`.
   - Les lemmes `unflipped_err_abs_le_4`, `flipped_err_abs_le_4`, `distSqLutHw_eq_even` et `distSqLutHw_eq_odd` démontrent que sur les deux candidats Conway–Sloane `wEven` et `wOdd`, chaque résidu $|y_i - 2 w_i|$ demeure borné par `4`, de sorte que la table bornée `distSqLutHw` coïncide exactement avec `distSqE8`, permettant à [`decodeE8Int_optimal`](../lean/CatCircuits/AstrolabeQEC_Temporal8_E8.lean#L504-L517) d'établir $\forall y, \forall w \in 2 E_8,\; \mathrm{distSqE8}(y, \mathrm{decodeE8Int}(y)) \le \mathrm{distSqE8}(y, w)$ sans approximation.
3. **Non-vacuité géométrique des théorèmes temporels 8-tranches :**
   - À l'échelle entière $S = 4$ ($y \approx 4 x_{\mathrm{réel}} = 2 w$), la distance euclidienne carrée minimale entre deux points distincts de $2 E_8$ vaut $\min_{w' \ne w} \|2 w' - 2 w\|_2^2 = 4 \times 8 = 32$ (rayon d'empilement de Voronoï $\tfrac{1}{2}\sqrt{32} = \sqrt{8} \approx 2,828$). Tout parasite transitoire affectant une unique tranche $k \in \mathrm{Fin}\;8$ d'amplitude entière $|\delta| \le 2$ vérifie $\|\delta e_k\|_2 = |\delta| \le 2 < \sqrt{8}$ : [`decodeE8Int_restores_single_slice_glitch`](../lean/CatCircuits/AstrolabeQEC_Temporal8_E8.lean#L814-L823) est universellement quantifié sur tout $w \in 2 E_8$, tout $k \in \mathrm{Fin}\;8$ et tout $\delta \in [-2, 2]$.
   - [`temporal_glitch_vs_persistent_jump_separable`](../lean/CatCircuits/AstrolabeQEC_Temporal8_E8.lean#L873-L891) instancie explicitement quatre points certifiés dans $2 E_8$ (`catEigenstateMinus_in_E8`, `catEigenstatePlus_in_E8`, `catMidJumpMinusToPlus_in_E8`, `catMidJumpPlusToMinus_in_E8`) et démontre la séparation exacte de `isPersistentMidJumpSignature` (`false` vs `true`) pour tout $(k, \delta) \in \mathrm{Fin}\;8 \times [-2, 2]$.
   - [`severe_spike_mean_fails_while_e8_majority_holds`](../lean/CatCircuits/AstrolabeQEC_Temporal8_E8.lean#L896-L899) exhibe le témoin saturant `ySpike = (16, -2, -2, -2, -2, -2, -2, -2)` où la somme brute bascule à $+2 > 0$ tandis que le point $E_8$ décodé `(7, -1, -1, -1, -1, -1, -1, -1)` conserve un vote majoritaire par tranche de `-6 < 0`.
   - [`temporal_permutation_destroys_jump_signature`](../lean/CatCircuits/AstrolabeQEC_Temporal8_E8.lean#L904-L908) formalise `NC-QC4-02` : la permutation temporelle alternée `(-1, 1, -1, 1, -1, 1, -1, 1)` préserve `sum = 0` mais fait passer la variation totale de `2` (une unique paroi de domaine) à `14` (7 inversions), annulant `isPersistentMidJumpSignature`.

---

## 3. Vérification indépendante par second chemin du cœur Rust `#![no_std]` et du banc Qubit de Chat (Tier B / Tier N [Tier X])

### 3.1 Audit statique et latence mesurée de `solvers/astrolabe_qec/rust_nostd/`

1. **Audit statique de [`src/lib.rs`](../solvers/astrolabe_qec/rust_nostd/src/lib.rs) (hors commentaires) :**
   - Attributs en tête de crate : `#![no_std]` et `#![forbid(unsafe_code)]` présents et actifs.
   - Occurrences de types flottants (`f32`, `f64`) : **`0`**.
   - Occurrences de l'opérateur de multiplication `*` hors commentaires : **`0`**.
   - Occurrences de l'opérateur de division `/` hors commentaires : **`0`** (toutes les divisions par 4 et multiplications par 2 ou 4 sont réalisées par décalages arithmétiques `>> 2`, `<< 1`, `<< 2` et masques binaires `& 1`, `& 3`).
2. **Exécution `cargo test --release -- --nocapture` :**
   - `3 / 3` suites de tests réussies (`test_lean4_temporal_robustness_theorems_bit_exact`, `test_kissing_240_and_global_optimality_10k_vectors`, `test_submicrosecond_latency_benchmark_and_write_receipt`).
   - Latence mesurée par appel à `decode_e8_temporal8` sur `200 000` itérations (`200` lots de `1 000` décodages avec barrière `std::hint::black_box`) :
     - **Moyenne :** **`102,28 ns`** (`102,277 ns`)
     - **Médiane :** **`95,81 ns`** (`95,807 ns`)
     - **Centile `p99` :** **`205,04 ns`** (`205,045 ns`)
     - Marge sous le budget pré-enregistré (`< 1 000 ns`) : facteur **`~9,8x` à `~10,4x`**.

### 3.2 Second chemin indépendant par force brute / flottants sur $2 E_8$ ([`verify_astrolabe_e8_independent.py`](verify_astrolabe_e8_independent.py))

Sans réutiliser `SQ_LUT5`, `round_div4`, `round_err4` ni `argmaxAbsErr`, le solveur indépendant énumère pour chaque vecteur $y \in \mathbb{Z}^8$ le cube entier complet $\{-1, 0, 1\}^8$ ($3^8 = 6\,561$ décalages) autour des centres flottants $\lfloor y / 4,0 \rfloor$ (coset pair $w = 2u$) et $\lfloor (y - 2,0) / 4,0 \rfloor$ (coset impair $w = 2u + \mathbf{1}_8$), filtre les candidats par la définition algébrique directe de $D_8$ ($\sum u_i \equiv 0 \pmod 2$), et minimise la distance euclidienne quadratique exacte $\sum_{i=0}^7 (y_i - 2 w_i)^2$ :

*(Preuve de complétude de la boîte $\lfloor c \rfloor + \{-1, 0, 1\}^8$ : pour toute coordonnée réelle $c_i$ et tout entier $u_i \notin \{\lfloor c_i \rfloor - 1, \lfloor c_i \rfloor, \lfloor c_i \rfloor + 1\}$, l'unique élément $\tilde{u}_i \in \{\lfloor c_i \rfloor, \lfloor c_i \rfloor + 1\}$ de même parité que $u_i$ vérifie strictement $(c_i - \tilde{u}_i)^2 < (c_i - u_i)^2$ ; tout minimiseur global sur $D_8$ appartient donc nécessairement au cube énuméré.)*

| Métrique du second chemin indépendant (`seed = 14122026`, graine vérificateur distincte) | Résultat mesuré | Statut |
|---|---|---|
| Vecteurs aléatoires testés dans $[-12, 12]^8$ | `5 000` | — |
| Appartenance exacte de la sortie `decode_e8_temporal8(y)["w"]` à $2 E_8$ | **`5 000 / 5 000` (`100 %`)** | **CONFORME** |
| Égalité exacte entre distance `SQ_LUT5` et vraie forme quadratique $\sum (y_i - 2 w_i)^2$ | **`5 000 / 5 000` (`100 %`)** | **CONFORME** |
| **Accord sur la distance euclidienne minimale globale (force brute vs `decode_e8_temporal8`)** | **`5 000 / 5 000` (`100 %`, `0` écart)** | **CONFORME** |
| Cas d'équidistance sur frontières de cellules de Voronoï observés (même minimum exact) | `1 173 / 5 000` | Attendu sur $\mathbb{Z}^8$ |
| Restauration exacte des `240` racines minimales de $2 E_8$ sous les `40` parasites 1-tranche ($|\delta| \le 2$) | **`9 600 / 9 600` (`100 %`)** | **CONFORME** |

### 3.3 Second chemin physique Liouvillien (`scipy.linalg.expm`, zéro appel QuTiP), rejeu SHA-256 et généralisation multi-graines

1. **Vérification indépendante de l'équation maîtresse de Lindblad à 2 photons ($\alpha = 2,0$, $\kappa_2 / 2\pi = 1,0\;\mathrm{MHz}$, $\kappa_1 / 2\pi = 1,0\;\mathrm{kHz}$, $T = 0,80\;\mu\mathrm{s}$) :**
   - Construction matricielle directe en NumPy/SciPy de l'opérateur d'annihilation $a$, des opérateurs de saut $L_2 = \sqrt{\kappa_2}(a^2 - \alpha^2 I)$ et $L_1 = \sqrt{\kappa_1} a$, et du superopérateur Liouvillien $N^2 \times N^2$ propagé par exponentielle matricielle exacte `scipy.linalg.expm` aux troncatures de Fock $N = 24$ ($576 \times 576$) et $N = 36$ ($1\,296 \times 1\,296$) :
     - Résidu d'état sombre à 2 photons $\mathrm{Tr}(L_2^\dagger L_2 |+\alpha\rangle\langle+\alpha|)$ à $N = 36$ : **`-1,24 × 10⁻¹⁵`** (précision machine).
     - Nombre moyen de photons final $\bar{n}(0,80\;\mu\mathrm{s})$ : **`3,999464`** à $N = 24$ et **`3,999464`** à $N = 36$ (identique aux 6 décimales rapportées par `QuTiP 5.3.1 mesolve`).
     - Espérance homodyne $\langle X(0) \rangle = +2,000000 \to \langle X(0,80\;\mu\mathrm{s}) \rangle = +1,999866$, antisymétrie $|\langle X_+(t) \rangle + \langle X_-(t) \rangle|_{\max} = 0,0$.
     - Écart maximal sur les 8 moyennes calibrées à l'échelle $S = 4$ entre `scipy.linalg.expm` ($N = 24$) et `QuTiP mesolve` : **`4,30 × 10⁻⁷`**.
     - Convergence de troncature de Fock entre $N = 24$ et $N = 36$ : **`1,23 × 10⁻⁸`**.
2. **Rejeu déterministe de `run_temporal8_cat_benchmark.py` (`seed = 20261214`, `6 000` tirs/bras) et contrôles négatifs :**
   - Empreinte SHA-256 rejouée en mémoire :
     `f0d55b5f33afda72f8f35139784460891ff5cf7d5a59c401dcfc6d1ea1bcba20`
     — **strictement identique bit-à-bit** au fichier scellé du dépôt ainsi qu'au fichier miroir de `/home/antigravity/quantum-frustration-piste3/bench_alice_bob/`.
   - **Immunité aux parasites micro-ondes 1-tranche (Expérience A) :**
     - AWGN propre (`0 %` glitch) : LER moyenne+seuil `0,000000` vs LER `Astrolabe-QEC` $E_8$ `0,000000`.
     - Régime mixte (`25 %` glitch) : LER moyenne+seuil `0,079167` vs LER `Astrolabe-QEC` $E_8$ **`0,000000`**.
     - Stress-test (`100 %` glitch) : LER moyenne+seuil `0,326000` vs LER `Astrolabe-QEC` $E_8$ **`0,000500`** (facteur de réduction d'erreur **`652x`**).
   - **Détection des sauts quantiques en milieu de mesure et contrôle négatif `NC-QC4-02` (Expérience B) :**
     - Tranches temporelles ordonnées (`Astrolabe-QEC` $E_8$, `soft_jump_flag` `variation <= 4`) : précision `1,000000`, rappel `0,995344`, **`F1 = 0,997667`** (seuil pré-enregistré `>= 0,80`).
     - *Vérification complémentaire `T1-Verifier` avec le prédicat strict Lean/Rust (`strict_jump_flag`, `variation == 2`)* : précision `1,000000`, rappel `0,995012`, **`F1 = 0,997500`** sur tranches ordonnées contre **`F1 = 0,053074`** après permutation — confirmant que la performance ne repose sur aucun relâchement ad hoc du prédicat formel.
     - **Contrôle négatif `NC-QC4-02` (permutation aléatoire des 8 tranches)** : `0` divergence du seuillage sur la moyenne (invariance stricte), tandis que le score F1 de détection de saut par `Astrolabe-QEC` $E_8$ s'effondre de `0,997667` à **`0,053074`** ($\Delta\mathrm{F1} = 0,944593 \ge 0,60$).
   - **Contrôle négatif `NC-QC4-03` (signal nul $\alpha = 0$, bruit pur) :** précision logique `Astrolabe-QEC` $E_8$ **`0,491667`** (et moyenne+seuil `0,494000`), toutes deux comprises dans la bande binomiale $0,5 \pm 3\sigma = 0,5 \pm 0,019365$.
3. **Test de généralisation hors-échantillon sur 5 graines inédites du vérificateur (`101, 202, 303, 404, 505`, `2 000` tirs/bras) :**
   - Sur `5 / 5` graines inédites : LER sous `100 %` de parasites compris entre **`0,0000` et `0,0005`** (contre `0,3165` à `0,3530` pour moyenne+seuil), F1 de détection de saut ordonné entre **`0,996967` et `0,999519`**, effondrement `NC-QC4-02` après permutation entre **`0,043233` et `0,064947`**, et précision à signal nul `NC-QC4-03` entre **`0,4850` et `0,5060`** (aucun sur-ajustement à la graine `20261214`).

---

## 4. Audit de l'espace autonome `~/quantum-frustration-piste3`, des figures 300 DPI / SVG et de l'hygiène lexicale

1. **Rejeu intégral de `/home/antigravity/quantum-frustration-piste3/tools/gate.sh` :**
   - Exécution complète de bout en bout des portes `G0` à `G7` avec **`exit_code = 0`** (`ALL 7 STANDALONE GATES PASSED (G0..G7)`), incluant compilation autonome `lake build` (`QuantumFrustration_Piste3_E8_QEC` + `AstrolabeQEC_Temporal8_E8`), `0` `sorry`/`admit`/`native_decide`, audit `#print axioms` des `18 + 35 = 53` théorèmes, `statement_lock.py --check` (`115` déclarations verrouillées), `cargo test --release`, rejeu du banc Lindblad 2-photons (SHA-256 `f0d55b5f...a1bcba20`) et contrôle des figures.
   - `diff -u` entre le dépôt principal et `~/quantum-frustration-piste3` sur les 4 fichiers sources (`QuantumFrustration_Piste3_E8_QEC.lean`, `AstrolabeQEC_Temporal8_E8.lean`, `rust_nostd/src/lib.rs`, `run_temporal8_cat_benchmark.py`) : **`0` octet d'écart**.
2. **Intégrité et métadonnées des 3 figures pédagogiques (`PNG` ~300 DPI + `SVG` XML valide) dans [`solvers/astrolabe_qec/figures/`](../solvers/astrolabe_qec/figures/) et `~/quantum-frustration-piste3/figures/` :**

| Figure | Dimensions & Mode PNG | Résolution DPI PNG | Taille PNG | Éléments XML SVG | Taille SVG |
|---|---|---|---|---|---|
| `01_niveau1_8_tranches_temporelles` | `3754 × 1601 px` (`RGBA`) | `300,00 × 300,00 DPI` | `339 247 o` | `1 304` nœuds XML valides | `134 074 o` |
| `02_pipeline_fpga_tapis_roulant_e8` | `4050 × 1830 px` (`RGBA`) | `300,00 × 300,00 DPI` | `402 840 o` | `1 223` nœuds XML valides | `140 588 o` |
| `03_triade_H8_Steane_E8_et_dualite_He4` | `4097 × 1920 px` (`RGBA`) | `300,00 × 300,00 DPI` | `515 831 o` | `1 388` nœuds XML valides | `161 537 o` |

3. **Contrôle lexical des expressions proscrites par [`AGENTS.md`](../AGENTS.md) §2 :**
   - Scan insensible à la casse exécuté sur `lean/`, `solvers/astrolabe_qec/`, `verification/verify_astrolabe_e8_independent.py`, `verification/QC4-P1_audit.md` et `/home/antigravity/quantum-frustration-piste3/` : **`0` occurrence** détectée.

---

## 5. Conclusion et décision de porte

L'ensemble des hypothèses (`H-QC4-P1-A`, `H-QC4-P1-B`, `H-QC4-P1-C`), métriques d'acceptation et contrôles négatifs obligatoires (`NC-QC4-01`, `NC-QC4-02`, `NC-QC4-03`, `NC-QC4-04`) pré-enregistrés dans [`prereg/QC4-P1.json`](../prereg/QC4-P1.json) est validé par second chemin indépendant sans déclenchement d'aucun critère d'arrêt.

- **Verdict :** **`PASS (proposed tier A + B/N [Tier X] — awaiting H-TIER)`**
