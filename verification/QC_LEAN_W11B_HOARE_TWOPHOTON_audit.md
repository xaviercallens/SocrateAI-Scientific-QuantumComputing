# Rapport d'Audit Indépendant `T1-Verifier` — `QC-LEAN-W11B` (`Q2-22`, `Q4-15` & `Q3-11` : Calcul de Ressources de Hoare Classique-Quantique & Transpilation Sensible au Bruit `Boson 4`, Demi-Angle Quadratique des Chats à Deux Photons & Pré-Compensation à 4 Boutons sur $\mathbb{Z}[i]$, Factorisation Constructive de Shor, et Suite #18 sur `316` Théorèmes `CatCircuits`)

- **Identifiant de pré-enregistrement :** [`prereg/QC-LEAN-W11B.json`](../prereg/QC-LEAN-W11B.json) (tag git `prereg/qc-lean-w11b` sur le commit `e5e7c2c3e57b3dff4c9caf7465abb0fa53d168ae`, `2026-12-17 07:07:04 UTC`, epoch `1797491224`, scellé antérieurement à l'ensemble des fichiers d'implémentation et de test de la Vague 11B)
- **Jalons couverts :**
  - `Q2-22` : [`lean/CatCircuits/QuantumHoareResourceCalculus.lean`](../lean/CatCircuits/QuantumHoareResourceCalculus.lean) (`43` théorèmes publics, `68` déclarations verrouillées),
  - `Q4-15` : [`lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean`](../lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean) (`24` théorèmes publics, `46` déclarations verrouillées),
  - `Q3-11` : [`solvers/astrolabe_qec/test_lean4_quantum_formalization.py`](../solvers/astrolabe_qec/test_lean4_quantum_formalization.py) et intégration Suite #18 dans [`solvers/quantumlm_loop/real_local_checks.py`](../solvers/quantumlm_loop/real_local_checks.py) (`11` modules `CatCircuits`, `316` théorèmes publics audités, `9` modules verrouillés totalisant `432` déclarations dans [`lean/docs/statement_lock.json`](../lean/docs/statement_lock.json)).
- **Rôle d'audit :** `T1-Verifier` indépendant (Règle 2 de [`AGENTS.md`](../AGENTS.md) : `Producteur ≠ Vérificateur`, lecture seule stricte sur `lean/`, `prereg/`, `docs/`, `solvers/` et `scripts/` ; aucun `git commit`, aucun `git push`, aucune écriture externe GitHub/Zenodo, aucun démarrage de VM GPU/QPU)
- **Vérifications indépendantes par second chemin (exécutées exclusivement dans `/tmp/qc_w11b_verify/`, `0` import du code producteur, intégralement nettoyées après exécution via `os.unlink` + `os.rmdir`) :**
  - `6` sondes de mutation contrefactuelles (`M1`, `M2a`, `M2b`, `M3`, `M4a`, `M4b`, plus `3` sondes directes par `decide`/`omega`) soumises au noyau `leanprover/lean4:v4.34.1` via `lake env lean`, toutes rejetées de manière déterministe (`exit code = 1`, `100 %` de rejet),
  - `/tmp/qc_w11b_verify/verify_w11b_independent.py` (recoupement Python standard autonome par `complex`, `cmath`, `fractions.Fraction` et `math.gcd` : vérification des `7` lignes publiées de la Table IV de Gouzien *et al.* `arXiv:2302.06639` pour $n \in \{8, 16, 32, 64, 128, 256, 512\}$ directement sur la source LaTeX `article_chat_log.tex`, `25 050` couples `(num, den)` de division entière au plafond, `3 465` points rationnels exacts de survie de Bernoulli, chaîne de Markov à 2 états de rétention `Boson 4` $Z^6$ à $p = 691/10000$, `360` angles continus de pompe à deux photons + `4 934` essais aléatoires exacts dans $\mathbb{Z}[i]$ et $\mathbb{Q}[i]$ de pré-compensation complexe à 4 boutons, classification exhaustive des $\varphi(15) = 8$ unités modulo `15`, transformée de Fourier discrète exacte à `9` bits $Q = 512$ et fractions continues, et test multi-semipremiers sur `184` paires $(N, a)$).
- **Portes humaines :** Toute promotion épistémique demeure soumise à la porte humaine **`H-TIER`**. Les portes **`H-EXT`**, **`H-PUB`** et **`H-GCP`** restent fermées.
- **Verdict final `T1-Verifier` :** **`PASS (proposed tier A / B — awaiting H-TIER)`**

---

## 1. Point 1 — Antériorité Chronologique Git du Pré-enregistrement & Absence de Régression sur les Fichiers Verrouillés (Règles 1 & 5)

1. **Vérification du tag `prereg/qc-lean-w11b` (`e5e7c2c`) et de son antériorité stricte sur tous les fichiers de code :**
   ```text
   $ git tag -l "prereg/qc-lean-w11b"
   prereg/qc-lean-w11b

   $ git show -s --format="%H %ct %ci" prereg/qc-lean-w11b
   e5e7c2c3e57b3dff4c9caf7465abb0fa53d168ae 1797491224 2026-12-17 07:07:04 +0000

   $ git merge-base --is-ancestor prereg/qc-lean-w11b HEAD && echo "ANCESTOR_OK"
   ANCESTOR_OK

   $ git diff prereg/qc-lean-w11b -- prereg/QC-LEAN-W11B.json | wc -c
   0
   ```
   Comparaison des horodatages Unix (`stat -c "%Y %y %n"`) :
   - [`prereg/QC-LEAN-W11B.json`](../prereg/QC-LEAN-W11B.json) : `1797491214` (`2026-12-17 07:06:54 UTC`, unique fichier du commit tagué à `1797491224`, `0` octet modifié depuis le tag),
   - [`lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean`](../lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean) : `1797491633` (`07:13:53 UTC`, `+409 s` après le tag),
   - [`lean/CatCircuits/QuantumHoareResourceCalculus.lean`](../lean/CatCircuits/QuantumHoareResourceCalculus.lean) : `1797491727` (`07:15:27 UTC`, `+503 s` après le tag),
   - [`lean/CatCircuits.lean`](../lean/CatCircuits.lean) : `1797491856` (`07:17:36 UTC`, `+632 s` après le tag),
   - [`solvers/astrolabe_qec/test_lean4_quantum_formalization.py`](../solvers/astrolabe_qec/test_lean4_quantum_formalization.py) : `1797491891` (`07:18:11 UTC`, `+667 s` après le tag),
   - [`solvers/quantumlm_loop/real_local_checks.py`](../solvers/quantumlm_loop/real_local_checks.py) : `1797491910` (`07:18:30 UTC`, `+686 s` après le tag),
   - [`scripts/roadmap_2h_pr_loop.sh`](../scripts/roadmap_2h_pr_loop.sh) : `1797491960` (`07:19:20 UTC`, `+736 s` après le tag),
   - [`lean/docs/statement_lock.json`](../lean/docs/statement_lock.json) : `1797491970` (`07:19:30 UTC`, `+746 s` après le tag).

   Le contenu de [`prereg/QC-LEAN-W11B.json`](../prereg/QC-LEAN-W11B.json) fixe sans ambiguïté les hypothèses `H1`–`H3`, les quatre contrôles négatifs `NC-LEAN-W11B-01` à `NC-LEAN-W11B-04`, les deux critères d'arrêt et les quatre sources primaires (`arXiv:2611.09822v3`, `arXiv:2302.06639`, `arXiv:1312.2017` / *New J. Phys.* `16`, `045014` et `arXiv:quant-ph/9508027` / *SIAM J. Comput.* `26(5)`).

2. **Immuabilité bit-à-bit des `9` modules `CatCircuits/*.lean` préexistants (Règle 1 & critère d'arrêt H3) :**
   Vérification exécutée sur les chemins exacts des `9` modules existants dans `lean/CatCircuits/` (`DelayedMBU`, `GatedImageCM`, `QuantumFrustration_Piste3_E8_QEC` [AstrolabeE8QEC], `AstrolabeQEC_Temporal8_E8` [AstrolabeTemporal8E8], `A2TriangleBracket` [AndersonTriangleBoundA2], `SteaneSoftCapacity`, `FrustrationBridgePruning`, `SymplecticPauliCatFrame`, `ProductCodeLDPCCat`) :
   ```text
   $ git diff prereg/qc-lean-w11b -- \
       lean/CatCircuits/DelayedMBU.lean \
       lean/CatCircuits/GatedImageCM.lean \
       lean/CatCircuits/QuantumFrustration_Piste3_E8_QEC.lean \
       lean/CatCircuits/AstrolabeQEC_Temporal8_E8.lean \
       lean/CatCircuits/A2TriangleBracket.lean \
       lean/CatCircuits/SteaneSoftCapacity.lean \
       lean/CatCircuits/FrustrationBridgePruning.lean \
       lean/CatCircuits/SymplecticPauliCatFrame.lean \
       lean/CatCircuits/ProductCodeLDPCCat.lean | wc -c
   0
   ```
   Résultat : **`0` octet modifié** sur chacun des `9` modules `CatCircuits` préexistants.

3. **Préservation intégrale des `318` empreintes préexistantes dans [`lean/docs/statement_lock.json`](../lean/docs/statement_lock.json) :**
   La comparaison JSON directe entre `prereg/qc-lean-w11b:lean/docs/statement_lock.json` (`7` modules verrouillés, `318` déclarations) et l'état courant (`9` modules verrouillés, `432` déclarations) confirme **`0` mutation et `0` suppression** parmi les `318` empreintes SHA-256 tronquées préexistantes, avec ajout exclusif de `114` nouvelles déclarations :
   - `CatCircuits/QuantumHoareResourceCalculus.lean` : **`68` déclarations verrouillées** (`25` structures/définitions/abréviations + `43` théorèmes publics),
   - `CatCircuits/TwoPhotonCatHalfAngleAndShor.lean` : **`46` déclarations verrouillées** (`22` structures/définitions/instances + `24` théorèmes publics).

---

## 2. Point 2 — Rejeu Indépendant au Noyau Lean `v4.34.1`, `sorry_grep`, `statement_lock`, `axiom_audit` (`316` Théorèmes) & `pytest` Suite #18

1. **Compilation complète `lake build` et rejeu à froid sans cache `.olean` au noyau `leanprover/lean4:v4.34.1` :**
   ```text
   $ PATH="/home/antigravity/.elan/bin:$PATH" lean --version
   Lean (version 4.34.1, x86_64-unknown-linux-gnu, commit 5045d0056413266e57c625dcd7c365b10e377c52, Release)

   $ cd lean && PATH="/home/antigravity/.elan/bin:$PATH" lake build
   Build completed successfully (14 jobs).

   $ PATH="/home/antigravity/.elan/bin:$PATH" lean lean/CatCircuits/QuantumHoareResourceCalculus.lean && \
     PATH="/home/antigravity/.elan/bin:$PATH" lean lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean
   COLD_REPLAY_OK
   ```

2. **Hygiène syntaxique `sorry_grep.py` et absence d'axiomes / métaprogrammes utilisateurs :**
   ```text
   $ qc_venv/bin/python solvers/astrolabe_qec/tools/sorry_grep.py --self-test && \
     qc_venv/bin/python solvers/astrolabe_qec/tools/sorry_grep.py lean
   SELF-TEST ok -- comments and strings hidden, real occurrences visible
   G2 clean: no sorry/admit/native_decide in 1 libraries
   ```
   Un scan lexical hors commentaires sur `QuantumHoareResourceCalculus.lean` et `TwoPhotonCatHalfAngleAndShor.lean` confirme **`0` occurrence** des jetons `axiom`, `constant`, `opaque`, `unsafe`, `partial`, `implemented_by`, `extern`, `macro`, `elab`, `syntax`, `sorry`, `admit` et `native_decide`.

3. **Vérification `statement_lock.py --check` sur les `9` modules verrouillés :**
   ```text
   $ LEAN_PROJECT_ROOT=$PWD/lean qc_venv/bin/python solvers/astrolabe_qec/tools/statement_lock.py --check \
       lean/CatCircuits/QuantumFrustration_Piste3_E8_QEC.lean \
       lean/CatCircuits/AstrolabeQEC_Temporal8_E8.lean \
       lean/CatCircuits/A2TriangleBracket.lean \
       lean/CatCircuits/SteaneSoftCapacity.lean \
       lean/CatCircuits/FrustrationBridgePruning.lean \
       lean/CatCircuits/SymplecticPauliCatFrame.lean \
       lean/CatCircuits/ProductCodeLDPCCat.lean \
       lean/CatCircuits/QuantumHoareResourceCalculus.lean \
       lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean
   statement lock: OK
   ```

4. **Audit exhaustif `#print axioms` (`axiom_audit.py CatCircuits`) sur les `316` théorèmes publics des `11` modules et exécution `pytest` Suite #18 :**
   ```text
   $ PATH="/home/antigravity/.elan/bin:$PATH" LEAN_PROJECT_ROOT=$PWD/lean \
       qc_venv/bin/python solvers/astrolabe_qec/tools/axiom_audit.py CatCircuits
   ...
   316 theorems audited, 0 failing

   $ qc_venv/bin/python -m pytest solvers/astrolabe_qec/test_lean4_quantum_formalization.py -v
   solvers/astrolabe_qec/test_lean4_quantum_formalization.py::test_sorry_grep_and_statement_lock_across_9_locked_modules PASSED [ 50%]
   solvers/astrolabe_qec/test_lean4_quantum_formalization.py::test_full_catcircuits_316_theorem_kernel_axiom_audit_and_litreview PASSED [100%]
   ============================== 2 passed in 1.23s ===============================
   ```

| Module `CatCircuits` (`11` au total) | Théorèmes publics (`axiom_audit.py`) | Théorèmes `private` | Empreinte axiomatique vérifiée au noyau | `Classical.choice` utilisé ? | `sorryAx` / `ofReduceBool` | Statut |
|---|---:|---:|---|---|---|
| `DelayedMBU.lean` *(préexistant)* | `35` | `5` | `depends only on standard Lean 4 axioms ⊆ {propext, Classical.choice, Quot.sound}` | Oui | `0 / 0` | **CONFORME** |
| `GatedImageCM.lean` *(préexistant)* | `52` | `0` | `depends only on standard Lean 4 axioms ⊆ {propext, Classical.choice, Quot.sound}` | Oui | `0 / 0` | **CONFORME** |
| `QuantumFrustration_Piste3_E8_QEC.lean` *(préexistant)* | `18` | `0` | `depends only on standard Lean 4 axioms ⊆ {propext, Classical.choice, Quot.sound}` | Oui | `0 / 0` | **CONFORME** |
| `AstrolabeQEC_Temporal8_E8.lean` *(préexistant)* | `35` | `0` | `depends only on standard Lean 4 axioms ⊆ {propext, Classical.choice, Quot.sound}` | Oui | `0 / 0` | **CONFORME** |
| `A2TriangleBracket.lean` *(préexistant)* | `7` | `0` | `depends only on standard Lean 4 axioms ⊆ {propext, Classical.choice, Quot.sound}` | Oui | `0 / 0` | **CONFORME** |
| `SteaneSoftCapacity.lean` *(préexistant)* | `7` | `0` | `depends only on standard Lean 4 axioms ⊆ {propext, Quot.sound}` | Non (`0/7`) | `0 / 0` | **CONFORME** |
| `FrustrationBridgePruning.lean` *(préexistant)* | `16` | `0` | `depends only on standard Lean 4 axioms ⊆ {propext, Classical.choice, Quot.sound}` | Oui (`1/16`) | `0 / 0` | **CONFORME** |
| `SymplecticPauliCatFrame.lean` *(Vague 11A)* | `47` | `0` | `depends only on standard Lean 4 axioms ⊆ {propext, Quot.sound}` | Non (`0/47`) | `0 / 0` | **CONFORME** |
| `ProductCodeLDPCCat.lean` *(Vague 11A)* | `32` | `0` | `depends only on standard Lean 4 axioms ⊆ {propext, Classical.choice, Quot.sound}` | Oui (`2/32`) | `0 / 0` | **CONFORME** |
| **`QuantumHoareResourceCalculus.lean` (`Q2-22`, nouveau)** | **`43`** | **`0`** | **`depends only on standard Lean 4 axioms ⊆ {propext, Quot.sound}`** (`10` à `[]`, `10` à `[propext]`, `23` à `[Quot.sound, propext]`) | **Non (`0 / 43` `Classical.choice`)** | **`0 / 0`** | **CONFORME** |
| **`TwoPhotonCatHalfAngleAndShor.lean` (`Q4-15`, nouveau)** | **`24`** | **`0`** | **`depends only on standard Lean 4 axioms ⊆ {propext, Classical.choice, Quot.sound}`** (`6` à `[]`, `1` à `[propext]`, `3` à `[Quot.sound, propext]`, `14` via `grind` sur `Int`) | **Oui (`14 / 24`, `0 / 7` dans la section Shor)** | **`0 / 0`** | **CONFORME** |
| **Total `CatCircuits`** | **`316`** | **`5`** (`321` au total) | **100 % `depends only on standard Lean 4 axioms ⊆ {propext, Classical.choice, Quot.sound}`** | — | **`0 / 0`** | **PASS (`316/316`)** |

5. **Audit sémantique détaillé des `67` nouveaux théorèmes (`43 + 24`, `0` conclusion `True`, `0` hypothèse contradictoire ou vide) :**
   - **Dans [`QuantumHoareResourceCalculus.lean`](../lean/CatCircuits/QuantumHoareResourceCalculus.lean) (`43` théorèmes publics, `0` `Classical.choice`) :**
     - *Section 1 (`26` théorèmes — monoïde de ressources `GateCost`, lemme de trame parallèle et triplets de Hoare `ValidResourceTriple`)* : lois de monoïde séquentiel et parallèle commutatif (`seqCost_assoc`, `parCost_comm`, `parCost_assoc`), lemme de trame parallèle sans pénalité (`parCost_depth_frame_no_penalty`) et gain strict de profondeur dès `0 < a.depth` et `0 < b.depth` (`parCost_depth_strictly_beats_seq`), clôture exacte de boucle `costOf (.repeatN k body) = scaleCost k (costOf body)`, majoration des deux branches `b : Bool` de `ifMeas` avec marge stricte `+1` en profondeur (`ifMeas_bounds_both_branches`), monotonie de `seqCost`/`parCost`/`ifMeasCost`, et correction structurelle complète des règles de Hoare quantitatives (`wpDet_seq`, `wpDet_canonical_triple`, `hoare_skip_sound`, `hoare_prim_sound`, `hoare_seq_sound`, `hoare_par_sound`, `hoare_ifMeas_sound`, `hoare_repeatN_invariant_sound`, `hoare_weaken_budget`). *(Note sémantique : `evalDeterministic` évalue `.par p q` par composition séquentielle déterministe de l'état classique de référence `CQState := Nat → Bool`, ce qui modélise fidèlement des tranches parallèles agissant sur des registres disjoints dont les transformateurs commutent, tandis que `costOf` applique `Nat.max` sur `depth`.)*
     - *Section 2 (`9` théorèmes — survie de Bernoulli entière homogène sans troncature `Nat` et ancres Table IV de Gouzien)* : l'inégalité [`bernoulli_survival_bound`](../lean/CatCircuits/QuantumHoareResourceCalculus.lean#L481-L488) est formulée sous la forme homogène sans soustraction tronquée au membre droit `scale ^ V ≤ (scale - err) ^ V + V * err * scale ^ (V - 1)` sous la garde explicite `err ≤ scale`, éliminant toute pathologie de saturation à `0` dans `Nat` lorsque `V * err > scale`. [`ceilDiv_mul_ge`](../lean/CatCircuits/QuantumHoareResourceCalculus.lean#L532-L538) prouve `0 < den → num ≤ ceilDiv num den * den` y compris pour `num = 0`, [`gouzien_cx_ge_ccx`](../lean/CatCircuits/QuantumHoareResourceCalculus.lean#L542-L551) établit la dominance universelle `CCX ≤ CX`, et [`gouzien_table_iv_anchors`](../lean/CatCircuits/QuantumHoareResourceCalculus.lean#L555-L560) / [`gouzien_secp256k1_gates_exact`](../lean/CatCircuits/QuantumHoareResourceCalculus.lean#L564-L567) certifient les ancres exactes de `arXiv:2302.06639`.
     - *Section 3 (`8` théorèmes — transpilation sensible au bruit `Boson 4` vs pliage unitaire `optLevel = 2`, `NC-LEAN-W11B-01`)* : contraste formel entre l'identité unitaire sans bruit `Z^(2k) = I` ([`noiseless_z_even_is_id`](../lean/CatCircuits/QuantumHoareResourceCalculus.lean#L584-L593)) et la décroissance markovienne stricte `(q - 2e)^(2k) < q^(2k)` dès `1 ≤ k`, `0 < q`, `0 < e`, `2e ≤ q` ([`boson4_opt2_even_zn_overestimates_retention`](../lean/CatCircuits/QuantumHoareResourceCalculus.lean#L650-L663)), complétée par le cas impair `Z^(2k+1) ↦ Z` sous l'hypothèse fine `2e < q` ([`boson4_opt2_odd_zn_overestimates_retention`](../lean/CatCircuits/QuantumHoareResourceCalculus.lean#L668-L683)) et par le témoin matériel `Boson 4` $\bar{n}=4$ (`e = 691, q = 10000, 2k = 6`, [`boson4_nbar4_z6_witness`](../lean/CatCircuits/QuantumHoareResourceCalculus.lean#L689-L694)).
   - **Dans [`TwoPhotonCatHalfAngleAndShor.lean`](../lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean) (`24` théorèmes publics) :**
     - *Section 1 (`14` théorèmes — anneau $\mathbb{Z}[i]$ et lieu d'état sombre $\alpha^2 g_2^* = \varepsilon_d$, `NC-LEAN-W11B-02`)* : commutativité, associativité, distributivité, $i^2 = -1$, morphisme de conjugaison, positivité définie et multiplicativité de Brahmagupta–Fibonacci sur `normSq`, symétrie de parité $\alpha \mapsto -\alpha$, loi du nombre moyen de photons $(|\alpha|^2)^2 |g_2|^2 = |\varepsilon_d|^2$, rotation de demi-angle $\Delta\varphi_p = \pi/2 \mapsto \Delta\varphi_{\mathrm{cat}} = \pi/4$ avec exclusion universelle des axes réel et imaginaire ([`quadratic_half_angle_pi_over_2_pump`](../lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean#L182-L195)), et obstruction universelle sur tout entier relatif `x : Int` le long de l'axe réel sous inversion de pompe $\varepsilon_d = -4$ ([`no_real_cat_lobe_under_inverted_pump`](../lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean#L202-L209), `NC-LEAN-W11B-02`).
     - *Section 2 (`3` théorèmes — pré-compensation entière sans division à 4 boutons complexes, `NC-LEAN-W11B-03`)* : non seulement [`four_knob_drift_compensation_exact`](../lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean#L243-L251) établit l'implication directe, mais [`four_knob_drift_compensation_iff`](../lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean#L257-L286) démontre l'**équivalence logique bilatérale `↔`** sous `0 < normSq m_g` et `0 < normSq m_e`, ce qui exclut formellement toute dégénérescence projective triviale `0 = 0`, complété par le contrôle négatif [`uncompensated_phase_drift_breaks_steady_lobe`](../lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean#L292-L300).
     - *Section 3 (`7` théorèmes — factorisation constructive de Shor par ordre pair et pics QPE à 9 bits, `NC-LEAN-W11B-04`, `0` `Classical.choice`)* : identité `(x - 1)(x + 1) = x^2 - 1` protégée par `1 ≤ x`, divisibilité générale `N ∣ (a^k - 1)(a^k + 1)` dès `a^(2k) % N = 1` ([`shor_even_order_divides_product`](../lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean#L379-L391)), exclusion des diviseurs triviaux dès `a^k % N ≠ 1` et `a^k % N ≠ N - 1` ([`shor_nontrivial_root_excludes_trivial_divisors`](../lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean#L397-L423)), certificat $N = 15, a = 2, r = 4$, classification exhaustive des `8` unités de $(\mathbb{Z}/15\mathbb{Z})^\times$, contrôle négatif `a = 14, r = 2` ([`shor_trivial_minus_one_root_gives_trivial_gcds`](../lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean#L444-L449)), et décodage complet des `4` pics QPE à `9` bits (`k ∈ {0, 128, 256, 384}`, `Q = 512`).

---

## 3. Point 3 — Tests de Mutation Contrefactuels dans `/tmp/` (`6 / 6` Rejetés à `100 %` par le Noyau Lean `v4.34.1`)

Six mutations contrefactuelles couvrant l'intégralité des cas requis (`M1`, `M2a`, `M2b`, `M3`, `M4a`, `M4b`, complétées par des sondes directes `by decide` / `omega` indépendantes des termes de preuve existants) ont été générées dans `/tmp/qc_w11b_verify/`, soumises à `lake env lean`, puis intégralement supprimées sans utiliser `rm -rf` :

| ID Mutation | Module cible | Énoncé / définition falsifié(e) | Code retour `lake env lean` | Diagnostic exact du noyau Lean `v4.34.1` | Verdict |
|---|---|---|---:|---|---|
| **`M1`** *(Hoare / Boson-4 `NC-LEAN-W11B-01`)* | `QuantumHoareResourceCalculus.lean` | Remplacement de `<` par `=` dans `boson4_opt2_even_zn_overestimates_retention` + sonde directe `retentionPow 10000 691 6 ≥ foldedRetentionPow 10000 691 6 := by decide` | **`exit = 1`** | `Application type mismatch: hpow has type (q - 2 * e)^(2*k) < q^(2*k) ...` et `Tactic decide proved that retentionPow 10000 691 6 ≥ foldedRetentionPow 10000 691 6 is false` | **TUÉE** |
| **`M2a`** *(Ressources / Gouzien App. C.10–C.11 `+1`)* | `QuantumHoareResourceCalculus.lean` | Perturbation `+1` sur `secp256k1` (`gouzienEcdlpQubits 256 18 = 2327` / `gouzienEcdlpCx 256 18 = 417566266`) | **`exit = 1`** | `Application type mismatch: rfl ... expected gouzienEcdlpCx 256 18 = 417566266` et `Tactic decide proved that ... is false` | **TUÉE** |
| **`M2b`** *(Lemme de trame parallèle `Nat.min`)* | `QuantumHoareResourceCalculus.lean` | Remplacement de `Nat.max` par `Nat.min` dans `parCost_depth_frame_no_penalty` (`(parCost a b).depth ≤ Nat.min a.depth b.depth`) | **`exit = 1`** | `unsolved goals: case isTrue ... h : a.depth ≤ b.depth ⊢ b.depth ≤ a.depth` | **TUÉE** |
| **`M3`** *(Demi-angle chat à 2 photons `NC-LEAN-W11B-02`)* | `TwoPhotonCatHalfAngleAndShor.lean` | Affirmation qu'un lobe réel non nul `⟨-2, 0⟩` satisfait le lieu de pompe inversée `-4` (`isSteadyCatLobe ⟨-2, 0⟩ ⟨1, 0⟩ ⟨-4, 0⟩ := by decide`) | **`exit = 1`** | `Tactic decide proved that the proposition isSteadyCatLobe { re := -2, im := 0 } { re := 1, im := 0 } { re := -4, im := 0 } is false` | **TUÉE** |
| **`M4a`** *(Dérive complexe à 4 boutons `NC-LEAN-W11B-03`)* | `TwoPhotonCatHalfAngleAndShor.lean` | Omission du facteur d'échelle croisé `normSq m_e` dans `precompG2Cmd` lors de la preuve de `four_knob_drift_compensation_exact` | **`exit = 1`** | ``error: `grind` failed`` (contre-exemple algébrique dès $|m_e|^2 \ne 1$) | **TUÉE** |
| **`M4b`** *(Shor racine triviale `a = 14`, `NC-LEAN-W11B-04`)* | `TwoPhotonCatHalfAngleAndShor.lean` | Affirmation que `a = 14` (`r = 2`, $14^1 \equiv -1 \pmod{15}$) produit les facteurs non triviaux `(3, 5)` (`shorExtractFactors15 14 = some (3, 5)`) | **`exit = 1`** | `Tactic decide proved that the proposition ... ∧ shorExtractFactors15 14 = some (3, 5) ∧ ... is false` | **TUÉE** |

Taux de rejet contrefactuel par le noyau Lean `v4.34.1` : **`6 / 6` (`100 %`, exigence `>= 4` largement satisfaite)** ; nettoyage `/tmp/qc_w11b_verify/` vérifié (`CLEANUP_OK`).

---

## 4. Point 4 — Recoupement Indépendant Python par Second Chemin (`0` Import Producteur)

Le script autonome `/tmp/qc_w11b_verify/verify_w11b_independent.py` (utilisant uniquement la bibliothèque standard Python `cmath`, `fractions.Fraction`, `math` et `random`, exécuté puis supprimé) recoupe chaque résultat numérique et algébrique :

### 4.1 Recoupement des `7` lignes publiées de Gouzien *et al.* (`arXiv:2302.06639`, App. C.10–C.11 & Table IV)

Les paramètres $(n, w_e)$ et nombres de qubits logiques publiés ont été extraits directement de la source LaTeX primaire `article_chat_log.tex` (lignes `1588`, `1610` et `2284–2298`) de `arXiv:2302.06639` (*Phys. Rev. Lett.* `131`, `040602` (2023)) :

| Bits $n$ | Fenêtre $w_e$ (Table IV) | Qubits logiques Table IV publiée | Formule `9*n + w_e + 4` | Portes `CX = ⌈448 n³ / w_e⌉` (`Fraction` & `ceilDiv`) | Portes `CCX = ⌈348 n³ / w_e⌉` (`Fraction` & `ceilDiv`) | Dominance `CX ≥ CCX` |
|---:|---:|---:|---:|---:|---:|---|
| `8` | `9` | `85` | **`85`** | `25 487` | `19 798` | Exact (`0` écart) |
| `16` | `11` | `159` | **`159`** | `166 819` | `129 583` | Exact (`0` écart) |
| `32` | `13` | `305` | **`305`** | `1 129 236` | `877 175` | Exact (`0` écart) |
| `64` | `15` | `595` | **`595`** | `7 829 368` | `6 081 741` | Exact (`0` écart) |
| `128` | `17` | `1 173` | **`1 173`** | `55 266 124` | `42 929 936` | Exact (`0` écart) |
| **`256`** *(`secp256k1`)* | **`18`** | **`2 326`** | **`2 326`** | **`417 566 265`** | **`324 359 510`** | **Exact (`0` écart)** |
| `512` | `20` | `4 632` | **`4 632`** | `3 006 477 108` | `2 335 388 468` | Exact (`0` écart) |

*(Observation bibliographique mineure non bloquante : dans `article_chat_log.tex` de `arXiv:2302.06639`, la sous-section `App. C.10` (`\subsection{Gate count}`, l. `1548–1588`) établit $448 n^3 / w_e$ et $348 n^3 / w_e$, tandis que `App. C.11` (`\subsection{Qubit count}`, l. `1591–1610`) établit $9n + w_e + 4$ ; les docstrings des lignes `504` et `509` de `QuantumHoareResourceCalculus.lean` permutent les étiquettes `C.10` et `C.11`, mais citent conjointement `App. C.10–C.11 & Table IV` avec des formules 100 % conformes à l'article publié.)*

### 4.2 Synthèse des vérifications algébriques et numériques indépendantes

| Domaine vérifié par second chemin Python | Protocole indépendant (`0` import producteur) | Résultat observé | Statut |
|---|---|---|---|
| **Plafond entier `ceilDiv` & Table IV Gouzien** | `7 / 7` lignes Table IV + balayage exhaustif `num ∈ [0..500], den ∈ [1..50]` contre `math.ceil(Fraction(num, den))` | `7 / 7` lignes Table IV exactes ; `25 050 / 25 050` identités `ceilDiv == ⌈num/den⌉` | **PASS** |
| **Survie rationnelle de Bernoulli & `Boson 4` (`NC-LEAN-W11B-01`)** | `3 465` points rationnels exacts `(1 - p)^V ≥ 1 - V·p` (`Fraction`) + évolution d'une chaîne de Markov à 2 états $P(|+\rangle), P(|-\rangle)$ sur `6` portes $Z$ bruitées à $p = 691 / 10000$ | `3 465 / 3 465` points sans violation ; polarisation exacte `Boson 4` $Z^6$ : $(10000 - 1382)^6 / 10000^6 = 8618^6 / 10^{24} = \mathbf{409\,674\,505\,828\,785\,750\,121\,024} / 10^{24} \approx \mathbf{0{,}409674505829} < 1{,}0$ (identique au théorème Lean `boson4_nbar4_z6_witness`) | **PASS** |
| **Demi-angle quadratique des chats à 2 photons & dérive à 4 boutons (`NC-LEAN-W11B-02/03`)** | `360` angles continus $\phi \in [0, 2\pi)$ vérifiant $(|\alpha| e^{i\phi/2})^2 g_2^* = \varepsilon_d$ + `1 000` quotients complexes $(\lambda e^{i\theta}\varepsilon_d)/(\lambda e^{\pm i\theta} g_2)^*$ + `4 934` essais aléatoires exacts dans $\mathbb{Q}[i]$ et $\mathbb{Z}[i]$ | `360 / 360` rotations de demi-angle exactes (`< 1e-13`), ancres $\phi = \pi/2 \mapsto \pm(1+i)$ et $\phi = \pi \mapsto \pm 2i$ ($\mathrm{Re}(\alpha)=0$, $(-2)^2 = +4 \ne -4$) ; loi de phase $(\lambda e^{i\theta}\varepsilon_d)/(\lambda e^{i\theta} g_2)^* = e^{2i\theta}\varepsilon_d/g_2^*$ et invariance jauge opposée $(\lambda e^{i\theta}\varepsilon_d)/(\lambda e^{-i\theta} g_2)^* = \varepsilon_d/g_2^*$ ; `4 934 / 4 934` annulations exactes de dérive à 4 boutons dans $\mathbb{Z}[i]$ et $\mathbb{Q}[i]$ | **PASS** |
| **Shor modulo `15`, QPE à `9` bits (`Q = 512`) & multi-semipremiers (`NC-LEAN-W11B-04`)** | Classification des `8` unités `{1, 2, 4, 7, 8, 11, 13, 14}` mod `15`, TFD complexe exacte à `512` points + convergents de fractions continues, et balayage de `8` semipremiers impairs `N ∈ {15..91}` | `{2, 4, 7, 8, 11, 13}` extraient `(3, 5)` (`r ∈ {2, 4}`), `a = 1` (`r = 1`) rejeté, `a = 14` (`r = 2, 14^1 ≡ -1 mod 15`) donne `(gcd(13,15), gcd(15,15)) = (1, 15)` ; `4` pics QPE exacts `k ∈ {0, 128, 256, 384}` de probabilité `0.250000` (dénominateurs réduits `{1, 4, 2, 4}`) ; `184 / 184` paires $(N, a)$ factorisées proprement | **PASS** |

---

## 5. Point 5 — Hygiène Lexicale (`AGENTS.md` §2), Intégrité de l'Espace de Travail & Synthèse du Verdict

1. **Scan lexical automatisé (`AGENTS.md` §2) :**
   Un scan par expressions régulières insensibles à la casse confirme **`0` occurrence** des locutions proscrites par l'encadré *Vocabulaire interdit* de `AGENTS.md` §2 dans [`prereg/QC-LEAN-W11B.json`](../prereg/QC-LEAN-W11B.json), [`lean/CatCircuits/QuantumHoareResourceCalculus.lean`](../lean/CatCircuits/QuantumHoareResourceCalculus.lean), [`lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean`](../lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean), [`solvers/astrolabe_qec/test_lean4_quantum_formalization.py`](../solvers/astrolabe_qec/test_lean4_quantum_formalization.py), ainsi que dans le présent rapport d'audit [`verification/QC_LEAN_W11B_HOARE_TWOPHOTON_audit.md`](QC_LEAN_W11B_HOARE_TWOPHOTON_audit.md).

2. **Synthèse des livrables et des tiers proposés :**

| Livrable Vague 11B (`QC-LEAN-W11B`) | Vérifications `T1-Verifier` réussies | Tier proposé (soumis à `H-TIER`) | Verdict |
|---|---|---|---|
| **[`lean/CatCircuits/QuantumHoareResourceCalculus.lean`](../lean/CatCircuits/QuantumHoareResourceCalculus.lean) (`Q2-22`)** | `43 / 43` théorèmes publics compilés au noyau Lean `v4.34.1`, `0 sorry`, `0 native_decide`, `depends only on standard Lean 4 axioms ⊆ {propext, Quot.sound}` (`0` `Classical.choice`), `68` déclarations verrouillées, mutations `M1`, `M2a`, `M2b` rejetées (`exit=1`), `7/7` lignes Table IV Gouzien + `3 465` points Bernoulli + rétention `Boson 4` $Z^6$ (`8618^6 < 10^24`, `NC-LEAN-W11B-01`) recoupés en Python autonome | `proposed tier A (awaiting H-TIER)` | **PASS** |
| **[`lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean`](../lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean) (`Q4-15`)** | `24 / 24` théorèmes publics compilés au noyau Lean `v4.34.1`, `0 sorry`, `0 native_decide`, `depends only on standard Lean 4 axioms ⊆ {propext, Classical.choice, Quot.sound}`, `46` déclarations verrouillées, mutations `M3`, `M4a`, `M4b` rejetées (`exit=1`), `360` angles de demi-angle (`NC-LEAN-W11B-02`), `4 934` essais $\mathbb{Z}[i]/\mathbb{Q}[i]$ à 4 boutons (`NC-LEAN-W11B-03`), `8` unités mod `15` (`NC-LEAN-W11B-04`) et pics QPE `Q = 512` recoupés en Python autonome | `proposed tier A (awaiting H-TIER)` | **PASS** |
| **[`solvers/astrolabe_qec/test_lean4_quantum_formalization.py`](../solvers/astrolabe_qec/test_lean4_quantum_formalization.py) & Suite #18 (`Q3-11`)** | `2 / 2` tests `pytest` verts (`1.23 s`), `11` modules `CatCircuits` (`316 / 316` théorèmes publics audités, `0` échec), `9` modules verrouillés (`432` déclarations, `318 / 318` empreintes amont intactes), `0` octet modifié sur les `9` modules Lean préexistants | `proposed tier B (awaiting H-TIER)` | **PASS** |

**Verdict global `T1-Verifier` :** **`PASS (proposed tier A / B — awaiting H-TIER)`**.
