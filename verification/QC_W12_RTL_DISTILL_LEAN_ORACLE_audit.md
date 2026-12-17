# Rapport d'Audit Indépendant `T1-Verifier` — `QC-W12-RTL-DISTILL-LEAN-ORACLE` (`Q4-16`, `Q2-23` & `Q3-12` : Équivalence Bit-Exacte & Rayon de Couverture de Voronoï en Lean 4 du Pipeline FPGA RTL 2 Étages `Astrolabe-QEC` $E_8$, Distillation Constructive d'États Magiques Reed–Muller Ponctué `[[15, 1, 3]]` pour Chats Biaisés, et Oracle Constructif au Noyau Lean 4 + Shard 16 Tâches & Boucle T4 à 5 Shards / `76` Triplets)

- **Identifiant de pré-enregistrement :** [`prereg/QC-W12-RTL-DISTILL-LEAN-ORACLE.json`](../prereg/QC-W12-RTL-DISTILL-LEAN-ORACLE.json) (tag git `prereg/qc-w12` sur le commit `c7b091b2a15f0af7370d138dc7abebde4714836d`, `2026-12-17 11:24:43 UTC`, epoch `1797506683`, scellé antérieurement à l'ensemble des fichiers d'implémentation, de shard et de test de la Vague 12)
- **Branche auditée :** `wave12/lean4-rtl-pipeline-distillation-and-lean-oracle-t4`
- **Jalons couverts :**
  - `Q4-16` : [`lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean) (`31` théorèmes publics, `4` théorèmes `private`, `57` déclarations verrouillées), couplé au RTL Verilog-2005 [`solvers/astrolabe_qec/rtl/astrolabe_e8_decoder.v`](../solvers/astrolabe_qec/rtl/astrolabe_e8_decoder.v) et au crate Rust `#![no_std]` [`solvers/astrolabe_qec/rust_nostd/src/lib.rs`](../solvers/astrolabe_qec/rust_nostd/src/lib.rs),
  - `Q2-23` : [`lean/CatCircuits/BiasedCatMagicDistillation.lean`](../lean/CatCircuits/BiasedCatMagicDistillation.lean) (`31` théorèmes publics, `3` théorèmes `private`, `59` déclarations verrouillées, `0 / 31` `Classical.choice`, `0 / 31` `Quot.sound`, dépend uniquement de `propext`),
  - `Q3-12` : [`solvers/quantumlm_loop/lean4_quantum_oracle.py`](../solvers/quantumlm_loop/lean4_quantum_oracle.py), [`solvers/quantumlm_loop/shards/wave12_lean4_quantum_constructive_2turn_cpu.jsonl`](../solvers/quantumlm_loop/shards/wave12_lean4_quantum_constructive_2turn_cpu.jsonl) (`16` tâches constructives, SHA-256 `28aac121bd9599397ed34766896dee961a9a87989cabb75a8afd3168e444f69d`), mise à niveau 5 shards (`76` triplets 2-tours) de [`solvers/quantumlm_loop/train_ker_v0_t4_overnight.py`](../solvers/quantumlm_loop/train_ker_v0_t4_overnight.py) et [`solvers/quantumlm_loop/run_agora_t4_quantum_gpu_suite.py`](../solvers/quantumlm_loop/run_agora_t4_quantum_gpu_suite.py), et intégration Suite #19 dans [`solvers/quantumlm_loop/test_wave12_rtl_distill_and_lean4_oracle.py`](../solvers/quantumlm_loop/test_wave12_rtl_distill_and_lean4_oracle.py) et [`solvers/quantumlm_loop/real_local_checks.py`](../solvers/quantumlm_loop/real_local_checks.py) (`13` modules `CatCircuits`, `378` théorèmes publics audités, `11` modules verrouillés totalisant `548` déclarations dans [`lean/docs/statement_lock.json`](../lean/docs/statement_lock.json), `19 / 19` suites locales vertes).
- **Rôle d'audit :** `T1-Verifier` indépendant (Règle 2 de [`AGENTS.md`](../AGENTS.md) : `Producteur ≠ Vérificateur`, lecture seule stricte sur `lean/`, `prereg/`, `docs/`, `solvers/` et `scripts/` ; aucun `git commit`, aucun `git push`, aucune écriture externe GitHub/Zenodo, aucun démarrage de VM GPU/QPU)
- **Vérifications indépendantes par second chemin (exécutées exclusivement dans `/tmp/qc_w12_verify/` en mode Python isolé `-I` avec `0` import du code producteur, puis intégralement nettoyées via `os.unlink` + `os.rmdir`) :**
  - `6` sondes de mutation contrefactuelles (`M1`, `M2a`, `M2b`, `M3a`, `M3b`, `M4`, doublées de sondes directes `by decide`) soumises au noyau `leanprover/lean4:v4.34.1` via `lake env lean`, toutes rejetées de manière déterministe (`exit code = 1`, `100 %` de rejet),
  - Co-simulation matérielle cycle-exacte `iverilog -g2005 -Wall` + `vvp` de [`astrolabe_e8_decoder.v`](../solvers/astrolabe_qec/rtl/astrolabe_e8_decoder.v) sur **`1 000` vecteurs ADC 13 bits signés `[-4092, 4092]⁸`** (trous profonds, égalités multiples `NC-W12-01a`, renversement de coset `LUT4` `NC-W12-01b`, sauts en milieu de mesure avec parasites `|δ| ≤ 2`, coins extrêmes ADC) entrelacés avec **`197` cycles de bulles `in_valid = 0` transportant des données parasites extrêmes** et des rafales continues de `1` à `64` vecteurs (`1 197` cycles d'horloge au total), recoupée bit-à-bit à `t + 2` sur les `14` signaux de sortie contre une réimplémentation Python Conway–Sloane autonome, contre une compilation directe `rustc -O` du crate `#![no_std]` [`rust_nostd/src/lib.rs`](../solvers/astrolabe_qec/rust_nostd/src/lib.rs) (`1 000 / 1 000`), et contre une recherche exhaustive locale sur $2 \times 3^8 = 13\,122$ points de $2 E_8$ (`150 / 150`),
  - Algèbre linéaire exacte sur $\mathbb{F}_2$ et énumération exhaustive des $2^{15} = 32\,768$ vecteurs de $\mathbb{F}_2^{15}$ pour le code Reed–Muller ponctué `[[15, 1, 3]]` ($\mathrm{rank}_{\mathbb{F}_2}(H_X) = 4$, $\mathrm{rank}_{\mathbb{F}_2}(H_Z) = 10$, égalité de sous-espace $\mathrm{rowspace}_{\mathbb{F}_2}(H_Z) = \mathrm{RM}(2, 4)^*$, $H_X H_Z^\top \equiv 0 \pmod 2$, $d_X = 7$, $d_Z = 3$, poids mod `8` des deux cosets, énumérateur complet des poids de $\ker(H_X)$, `35` erreurs $Z$ de poids `3` non détectées sur `455`, et série exacte en `fractions.Fraction` de Bravyi–Kitaev $p_{\mathrm{out}}(10^{-3}) = 3.510538 \times 10^{-8}$),
  - Rejeu direct des `48` candidats Lean 4 du shard scellé (`16` `rejected_turn1_code`, `16` `chosen_code`, `16` `view_a_prime_code`) via `/home/antigravity/.elan/bin/lean`, recalcul exact en `fractions.Fraction` de l'AUROC de longueur Mann–Whitney U (`65/128 = 0.5078125`) et audit `difflib < 0.85` (`max = 0.3654`).
- **Portes humaines :** Toute promotion épistémique demeure soumise à la porte humaine **`H-TIER`**. Les portes **`H-EXT`**, **`H-PUB`** et **`H-GCP`** restent fermées.
- **Verdict final `T1-Verifier` :** **`PASS (proposed tier A / B / N — awaiting H-TIER)`**

---

## 1. Point 1 — Antériorité Chronologique Git du Pré-enregistrement & Absence de Régression sur les `11` Modules Lean et les `4` Shards Préexistants (Règles 1 & 5)

1. **Vérification du tag `prereg/qc-w12` (`c7b091b`) et de son antériorité stricte sur tous les fichiers de code et de données de la Vague 12 :**
   ```text
   $ git tag -l "prereg/qc-w12"
   prereg/qc-w12

   $ git show -s --format="%H %ct %ci" prereg/qc-w12
   c7b091b2a15f0af7370d138dc7abebde4714836d 1797506683 2026-12-17 11:24:43 +0000

   $ git merge-base --is-ancestor prereg/qc-w12 HEAD && echo "ANCESTOR_OK"
   ANCESTOR_OK

   $ git diff prereg/qc-w12 -- prereg/QC-W12-RTL-DISTILL-LEAN-ORACLE.json | wc -c
   0
   ```
   Comparaison des horodatages Unix (`stat -c "%Y %y %n"`) :
   - [`prereg/QC-W12-RTL-DISTILL-LEAN-ORACLE.json`](../prereg/QC-W12-RTL-DISTILL-LEAN-ORACLE.json) : `1797506635` (`2026-12-17 11:23:55 UTC`, tagué à `1797506683`, `0` octet modifié depuis le tag),
   - [`solvers/quantumlm_loop/lean4_quantum_oracle.py`](../solvers/quantumlm_loop/lean4_quantum_oracle.py) : `1797507781` (`11:43:01 UTC`, `+1 098 s` après le tag),
   - [`solvers/quantumlm_loop/shards/wave12_lean4_quantum_constructive_2turn_cpu.jsonl`](../solvers/quantumlm_loop/shards/wave12_lean4_quantum_constructive_2turn_cpu.jsonl) : `1797507961` (`11:46:01 UTC`, `+1 278 s` après le tag),
   - [`lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean) : `1797508055` (`11:47:35 UTC`, `+1 372 s` après le tag),
   - [`solvers/quantumlm_loop/train_ker_v0_t4_overnight.py`](../solvers/quantumlm_loop/train_ker_v0_t4_overnight.py) : `1797508070` (`11:47:50 UTC`, `+1 387 s` après le tag),
   - [`solvers/quantumlm_loop/run_agora_t4_quantum_gpu_suite.py`](../solvers/quantumlm_loop/run_agora_t4_quantum_gpu_suite.py) : `1797508378` (`11:52:58 UTC`, `+1 695 s` après le tag),
   - [`lean/CatCircuits/BiasedCatMagicDistillation.lean`](../lean/CatCircuits/BiasedCatMagicDistillation.lean) : `1797508588` (`11:56:28 UTC`, `+1 905 s` après le tag),
   - [`solvers/quantumlm_loop/build_wave12_lean4_quantum_shard.py`](../solvers/quantumlm_loop/build_wave12_lean4_quantum_shard.py) : `1797508593` (`11:56:33 UTC`, `+1 910 s` après le tag),
   - [`lean/CatCircuits.lean`](../lean/CatCircuits.lean) : `1797508818` (`12:00:18 UTC`, `+2 135 s` après le tag),
   - [`solvers/astrolabe_qec/test_lean4_quantum_formalization.py`](../solvers/astrolabe_qec/test_lean4_quantum_formalization.py) : `1797508841` (`12:00:41 UTC`, `+2 158 s` après le tag),
   - [`solvers/quantumlm_loop/real_local_checks.py`](../solvers/quantumlm_loop/real_local_checks.py) : `1797508849` (`12:00:49 UTC`, `+2 166 s` après le tag),
   - [`scripts/roadmap_2h_pr_loop.sh`](../scripts/roadmap_2h_pr_loop.sh) : `1797508868` (`12:01:08 UTC`, `+2 185 s` après le tag),
   - [`lean/docs/statement_lock.json`](../lean/docs/statement_lock.json) : `1797508927` (`12:02:07 UTC`, `+2 244 s` après le tag),
   - [`solvers/quantumlm_loop/test_wave12_rtl_distill_and_lean4_oracle.py`](../solvers/quantumlm_loop/test_wave12_rtl_distill_and_lean4_oracle.py) : `1797509065` (`12:04:25 UTC`, `+2 382 s` après le tag).

2. **Immuabilité bit-à-bit des `11` modules `lean/CatCircuits/*.lean` préexistants, du RTL Verilog, du crate Rust `#![no_std]`, des `4` shards scellés antérieurs et des `2` catalogues de tâches (Règle 1 & critères d'arrêt) :**
   ```text
   $ git diff prereg/qc-w12 -- \
       lean/CatCircuits/DelayedMBU.lean \
       lean/CatCircuits/GatedImageCM.lean \
       lean/CatCircuits/QuantumFrustration_Piste3_E8_QEC.lean \
       lean/CatCircuits/AstrolabeQEC_Temporal8_E8.lean \
       lean/CatCircuits/A2TriangleBracket.lean \
       lean/CatCircuits/SteaneSoftCapacity.lean \
       lean/CatCircuits/FrustrationBridgePruning.lean \
       lean/CatCircuits/SymplecticPauliCatFrame.lean \
       lean/CatCircuits/ProductCodeLDPCCat.lean \
       lean/CatCircuits/QuantumHoareResourceCalculus.lean \
       lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean | wc -c
   0

   $ git diff prereg/qc-w12 -- \
       solvers/quantumlm_loop/shards/q1_cpu_bootstrap_shard.jsonl \
       solvers/quantumlm_loop/shards/q1_cpu_bootstrap_shard.jsonl.sha256.json \
       solvers/quantumlm_loop/shards/wave3_qc1_qc2_expansion_2turn_cpu.jsonl \
       solvers/quantumlm_loop/shards/wave3_qc1_qc2_expansion_2turn_cpu.jsonl.sha256.json \
       solvers/quantumlm_loop/shards/wave4_qc4_frustration_2turn_cpu.jsonl \
       solvers/quantumlm_loop/shards/wave4_qc4_frustration_2turn_cpu.jsonl.sha256.json \
       solvers/quantumlm_loop/shards/wave10_alice_bob_sdk_examples_2turn_cpu.jsonl \
       solvers/quantumlm_loop/shards/wave10_alice_bob_sdk_examples_2turn_cpu.jsonl.sha256.json \
       solvers/quantumlm_loop/tasks/amendment_q1_tasks.json \
       solvers/quantumlm_loop/tasks/amendment_q1_manifest.sha256.json \
       solvers/quantumlm_loop/tasks/ood_w5_tasks.json \
       solvers/quantumlm_loop/tasks/ood_w5_manifest.sha256.json \
       solvers/astrolabe_qec/rtl/astrolabe_e8_decoder.v \
       solvers/astrolabe_qec/rust_nostd/ | wc -c
   0
   ```
   Résultat : **`0` octet modifié** sur l'ensemble des `11` modules Lean préexistants, sur les `4` shards et `2` catalogues antérieurs, ainsi que sur le RTL Verilog et le crate Rust `#![no_std]` de référence.

3. **Préservation bit-à-bit des `432` empreintes préexistantes dans [`lean/docs/statement_lock.json`](../lean/docs/statement_lock.json) (`432 + 116 = 548` déclarations sur `11` modules verrouillés) :**
   La comparaison JSON exacte entre `prereg/qc-w12:lean/docs/statement_lock.json` (`9` modules verrouillés, `432` déclarations) et l'état courant (`11` modules verrouillés, `548` déclarations) confirme **`0` mutation et `0` suppression** sur les `432` empreintes SHA-256 préexistantes, avec ajout exclusif de `116` nouvelles déclarations verrouillées :
   - `CatCircuits/AstrolabeFpgaPipelineEquiv.lean` : **`57` déclarations verrouillées** (`22` structures/définitions + `35` théorèmes dont `31` publics et `4` `private`),
   - `CatCircuits/BiasedCatMagicDistillation.lean` : **`59` déclarations verrouillées** (`24` définitions/instances + `35` théorèmes/instances dont `31` théorèmes publics, `3` théorèmes `private` et `1` instance `Decidable` `private`).

---

## 2. Point 2 — Rejeu Indépendant au Noyau Lean `v4.34.1`, Fidélité des Énoncés, `sorry_grep`, `statement_lock` & `axiom_audit` (`378` Théorèmes Publics)

1. **Compilation complète `lake build` et rejeu à froid au noyau `leanprover/lean4:v4.34.1` :**
   ```text
   $ PATH="/home/antigravity/.elan/bin:$PATH" lean --version
   Lean (version 4.34.1, x86_64-unknown-linux-gnu, commit 5045d0056413266e57c625dcd7c365b10e377c52, Release)

   $ PATH="/home/antigravity/.elan/bin:$PATH" lake --dir lean build
   Build completed successfully (16 jobs).

   $ PATH="/home/antigravity/.elan/bin:$PATH" lake --dir lean env lean lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean && \
     PATH="/home/antigravity/.elan/bin:$PATH" lean lean/CatCircuits/BiasedCatMagicDistillation.lean
   COLD_REPLAY_BOTH_OK
   ```

2. **Hygiène syntaxique `sorry_grep.py`, scan hors commentaires et `statement_lock.py --check` (`11` modules verrouillés) :**
   ```text
   $ qc_venv/bin/python solvers/astrolabe_qec/tools/sorry_grep.py --self-test && \
     qc_venv/bin/python solvers/astrolabe_qec/tools/sorry_grep.py lean
   SELF-TEST ok -- comments and strings hidden, real occurrences visible
   G2 clean: no sorry/admit/native_decide in 1 libraries

   $ LEAN_PROJECT_ROOT=$PWD/lean qc_venv/bin/python solvers/astrolabe_qec/tools/statement_lock.py --check \
       lean/CatCircuits/QuantumFrustration_Piste3_E8_QEC.lean \
       lean/CatCircuits/AstrolabeQEC_Temporal8_E8.lean \
       lean/CatCircuits/A2TriangleBracket.lean \
       lean/CatCircuits/SteaneSoftCapacity.lean \
       lean/CatCircuits/FrustrationBridgePruning.lean \
       lean/CatCircuits/SymplecticPauliCatFrame.lean \
       lean/CatCircuits/ProductCodeLDPCCat.lean \
       lean/CatCircuits/QuantumHoareResourceCalculus.lean \
       lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean \
       lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean \
       lean/CatCircuits/BiasedCatMagicDistillation.lean
   statement lock: OK
   ```
   Un scan lexical hors commentaires et chaînes sur `AstrolabeFpgaPipelineEquiv.lean` et `BiasedCatMagicDistillation.lean` confirme **`0` occurrence** des jetons `axiom`, `constant`, `opaque`, `unsafe`, `partial`, `implemented_by`, `extern`, `macro`, `elab`, `syntax`, `sorry`, `admit` et `native_decide`.

3. **Audit exhaustif `#print axioms` (`axiom_audit.py CatCircuits`) sur les `378` théorèmes publics des `13` modules :**
   ```text
   $ PATH="/home/antigravity/.elan/bin:$PATH" LEAN_PROJECT_ROOT=$PWD/lean \
       qc_venv/bin/python solvers/astrolabe_qec/tools/axiom_audit.py CatCircuits
   ...
   378 theorems audited, 0 failing
   ```

| Module `CatCircuits` (`13` au total) | Théorèmes publics (`axiom_audit.py`) | Théorèmes `private` | Empreinte axiomatique vérifiée au noyau | `Classical.choice` utilisé ? | `sorryAx` / `ofReduceBool` | Statut |
|---|---:|---:|---|---|---|:-:|
| `DelayedMBU.lean` *(préexistant)* | `35` | `5` | `depends only on standard Lean 4 axioms ⊆ {propext, Classical.choice, Quot.sound}` | Oui | `0 / 0` | **CONFORME** |
| `GatedImageCM.lean` *(préexistant)* | `52` | `0` | `depends only on standard Lean 4 axioms ⊆ {propext, Classical.choice, Quot.sound}` | Oui | `0 / 0` | **CONFORME** |
| `QuantumFrustration_Piste3_E8_QEC.lean` *(préexistant)* | `18` | `0` | `depends only on standard Lean 4 axioms ⊆ {propext, Classical.choice, Quot.sound}` | Oui | `0 / 0` | **CONFORME** |
| `AstrolabeQEC_Temporal8_E8.lean` *(préexistant)* | `35` | `0` | `depends only on standard Lean 4 axioms ⊆ {propext, Classical.choice, Quot.sound}` | Oui | `0 / 0` | **CONFORME** |
| `A2TriangleBracket.lean` *(préexistant)* | `7` | `0` | `depends only on standard Lean 4 axioms ⊆ {propext, Classical.choice, Quot.sound}` | Oui | `0 / 0` | **CONFORME** |
| `SteaneSoftCapacity.lean` *(préexistant)* | `7` | `0` | `depends only on standard Lean 4 axioms ⊆ {propext, Quot.sound}` | Non (`0/7`) | `0 / 0` | **CONFORME** |
| `FrustrationBridgePruning.lean` *(préexistant)* | `16` | `0` | `depends only on standard Lean 4 axioms ⊆ {propext, Classical.choice, Quot.sound}` | Oui (`1/16`) | `0 / 0` | **CONFORME** |
| `SymplecticPauliCatFrame.lean` *(Vague 11A)* | `47` | `0` | `depends only on standard Lean 4 axioms ⊆ {propext, Quot.sound}` | Non (`0/47`) | `0 / 0` | **CONFORME** |
| `ProductCodeLDPCCat.lean` *(Vague 11A)* | `32` | `0` | `depends only on standard Lean 4 axioms ⊆ {propext, Classical.choice, Quot.sound}` | Oui (`2/32`) | `0 / 0` | **CONFORME** |
| `QuantumHoareResourceCalculus.lean` *(Vague 11B)* | `43` | `0` | `depends only on standard Lean 4 axioms ⊆ {propext, Quot.sound}` | Non (`0/43`) | `0 / 0` | **CONFORME** |
| `TwoPhotonCatHalfAngleAndShor.lean` *(Vague 11B)* | `24` | `0` | `depends only on standard Lean 4 axioms ⊆ {propext, Classical.choice, Quot.sound}` | Oui (`14/24`) | `0 / 0` | **CONFORME** |
| **`AstrolabeFpgaPipelineEquiv.lean` (`Q4-16`, nouveau)** | **`31`** | **`4`** | **`depends only on standard Lean 4 axioms ⊆ {propext, Classical.choice, Quot.sound}`** (`2` à `[]`, `3` à `[propext]`, `6` à `[Quot.sound, propext]`, `20` via `Temporal8` / `omega`) | **Oui (`20 / 31`)** | **`0 / 0`** | **CONFORME** |
| **`BiasedCatMagicDistillation.lean` (`Q2-23`, nouveau)** | **`31`** | **`3`** | **`depends only on standard Lean 4 axioms ⊆ {propext}`** (`9` à `[]`, `22` à `[propext]`, `0` `Quot.sound`) | **Non (`0 / 31` `Classical.choice`)** | **`0 / 0`** | **CONFORME** |
| **Total `CatCircuits`** | **`378`** | **`12`** (`390` au total) | **100 % `depends only on standard Lean 4 axioms ⊆ {propext, Classical.choice, Quot.sound}`** | — | **`0 / 0`** | **PASS (`378/378`)** |

4. **Audit sémantique ligne par ligne des `62` nouveaux théorèmes publics (`31 + 31`, `0` conclusion `True`, `0` hypothèse contradictoire ou vide) :**
   - **Dans [`AstrolabeFpgaPipelineEquiv.lean`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean) (`31` théorèmes publics, correspondance exacte avec [`astrolabe_e8_decoder.v`](../solvers/astrolabe_qec/rtl/astrolabe_e8_decoder.v)) :**
     - *Section 1 (`8` théorèmes — arbre de comparateurs équilibré de profondeur 3 vs boucle séquentielle Verilog et contrôle négatif `NC-W12-01a`)* : associativité universelle de [`cmpPair`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean#L47-L48) (`if b.2 > a.2 then b else a`, [`cmpPair_assoc`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean#L114-L123)), préservation du plus petit indice en cas d'égalité ([`cmpPair_preserves_lowest_tie`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean#L126-L130)), équivalence universelle `treeArgmax8 e = argmaxAbsErr e` ([`treeArgmax8_eq_argmaxAbsErr`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean#L134-L152)) et du test de parité LSB `!lsbOdd z = (z % 2 == 0)` correspondant à `sum_q_ev[0] != 1'b0` ([`lsbOdd_neg_eq_mod2_beq_zero`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean#L155-L158)), équivalence complète `decodeE8TreeHw y = decodeE8Int y`, et corruption prouvée sous comparateur non strict `≥` (`NC-W12-01a`, [`nc_w12_01a_buggy_ge_breaks_tie_index`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean#L174-L181) et [`nc_w12_01a_buggy_ge_corrupts_decoded_point`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean#L185-L188)).
     - *Section 2 (`6` théorèmes — confinement post-inversion `|y_k - 2 w_k| ≤ 4`, exactitude sans multiplieur de `LUT5` `{0,1,4,9,16}` et contrôle négatif `NC-W12-01b`)* : démonstration universelle sur $\mathbb{Z}^8$ que chaque résidu coordonné du candidat pair $D_8$, du candidat impair $D_8 + \frac{1}{2}\mathbf{1}$ et du point gagnant `decodeE8Int y` reste confiné dans `[-4, 4]` ([`decodeE8Int_residual_abs_le_4`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean#L274-L281)), assurant `distSqLutHw y (decodeE8Int y) = distSqE8 y (decodeE8Int y)` sans jamais dépasser l'entrée `default: 16'sd16` (`|r| = 4`) de `sq_lut5_fn` (lignes 77–90 de [`astrolabe_e8_decoder.v`](../solvers/astrolabe_qec/rtl/astrolabe_e8_decoder.v)), tandis que la troncature à 4 entrées `{0,1,4,9}` fausse la distance du trou profond (`9 ≠ 16`) et inverse le classement euclidien entre deux vrais points du réseau $0^8, 1^8 \in 2 E_8$ sur `(4,2,2,1,0,0,0,0)` (`21 < 25` en distance exacte contre `18 < 21` sous `LUT4`, [`nc_w12_01b_lut4_reverses_coset_ranking`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean#L305-L313)).
     - *Section 3 (`8` théorèmes — borne globale du rayon de couverture de Voronoï $R_{\mathrm{cov}}(E_8) = 1$ à l'échelle $S = 4$, Conway & Sloane 1982)* : complémentarité par coordonnée `(roundErr4 t)² + (roundErr4 (t - 2))² ≤ 4` ([`sq_roundErr4_plus_sub2_le_4`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean#L334-L356)), lemmes de couverture A (`|err| ≤ 1` partout $\implies \mathrm{distSq} \le 16$) et B ($\exists |err| \ge 2 \implies$ coût de bascule nul, $\mathrm{distSq} = \mathrm{distSqPre}$), théorème universel `distSqE8 y (decodeE8Int y) ≤ 16` pour tout `y : Vec8` ([`decodeE8Int_distSq_le_16`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean#L490-L540)), et optimalité serrée `= 16` atteinte au trou profond `yDeepHole = (4, 0⁷)` ([`decodeE8Int_distSq_deep_hole_eq_16`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean#L550-L557)).
     - *Section 4 (`3` théorèmes — absence de dépassement 16 bits signé `[-32768, 32767]` sur tout le chemin de données sous entrée ADC 13 bits signé `[-4092, 4092]⁸`)* : [`adc13_stage1_wires_in_int16`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean#L618-L670), [`adc13_decoded_e8_in_int16`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean#L727-L732) (`w_k ∈ [-2049, 2049]`) et [`adc13_stage2_observables_in_int16`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean#L736-L770) (`sliceMajorityVote ∈ [-8, 8]`, `temporalHalfDiff ∈ [-16392, 16392]`, `temporalVariation ∈ [0, 28686]`). L'inspection directe des sous-expressions arithmétiques intermédiaires de [`astrolabe_e8_decoder.v`](../solvers/astrolabe_qec/rtl/astrolabe_e8_decoder.v) (`(-ys_in) + 2 ≤ 4096`, sommes partielles à 4 termes `≤ 8196`, différences adjacentes `|w_{k+1} - w_k| ≤ 4098`) confirme également l'absence totale de dépassement intermédiaire en complément à deux 16 bits.
     - *Section 5 (`6` théorèmes — machine à états synchrone 2 étages `Stage1Regs × Stage2Out`, latence exacte `2` cycles et absence d'aléa inter-cycles)* : correspondance registre-pour-registre avec les blocs `always @(posedge clk or negedge rst_n)` des lignes 197–215 et 254–276 de [`astrolabe_e8_decoder.v`](../solvers/astrolabe_qec/rtl/astrolabe_e8_decoder.v) ([`rtlReset_outputs_invalid`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean#L860-L865), [`rtl_one_cycle_latches_stage1`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean#L869-L881), [`rtl_two_cycle_exact_equiv`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean#L887-L925), [`rtl_pipeline_no_hazard`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean#L930-L934), [`rtl_streaming_throughput_back_to_back`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean#L939-L949), [`rtl_two_cycle_end_to_end_int16_and_voronoi`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean#L955-L972)).
   - **Dans [`BiasedCatMagicDistillation.lean`](../lean/CatCircuits/BiasedCatMagicDistillation.lean) (`31` théorèmes publics, `0` `Classical.choice`, `0` `Quot.sound`, correspondance exacte avec Bravyi–Kitaev `arXiv:quant-ph/0403025`, Gouzien *et al.* `arXiv:2302.06639` et Ruiz *et al.* `arXiv:2401.09541`) :**
     - *Section 1 (`20` théorèmes — code CSS Reed–Muller ponctué `[[15, 1, 3]]`, triorthogonalité, porte $T$ transversale et origine combinatoire du coefficient `35`)* : matrice $H_X$ (`4 × 15`, poids `8`, rang `4`, code simplexe `[15, 4, 8]`) et matrice $H_Z$ (`10 × 15`, `6` facettes quadratiques $x_a \wedge x_b$ + `4` facettes complémentaires $x_a \wedge \neg x_{a+1 \bmod 4}$ de poids minimal `4`, rang `10`, engendrant exactement $\mathrm{RM}(2, 4)^* = [15, 10, 4]$), orthogonalité CSS $H_X H_Z^\top = 0 \pmod 2$, intersections triorthogonales deux-à-deux (`4`) et trois-à-trois (`2`), opérateurs logiques $X_L, Z_L$ sur `allOnes15` hors des sous-espaces stabilisateurs ($\mathrm{wt}(1_{15}) = 15 \equiv 7 \pmod 8$), poids modulo `8` sur les deux cosets supportant $|0_L\rangle$ (`0 mod 8`) et $|1_L\rangle$ (`7 mod 8`, poids $\ge 7 \implies d_X = 7$), unicité des syndromes à `1` qubit, détection à `2` qubits, distance $d_Z = 3$ serrée sur `threeErr15 0 1 2` (`1 ⊕ 2 ⊕ 3 = 0`), et dénombrement exact de **`35`** erreurs $Z$ de poids `3` à syndrome $H_X$ nul (toutes anticommutant avec $X_L$) parmi $\binom{15}{3} = 455$ ([`rm15_weight3_undetected_Z_count_eq_35`](../lean/CatCircuits/BiasedCatMagicDistillation.lean#L385-L392)).
     - *Section 2 (`5` théorèmes — suppression cubique entière `15-vers-1` et contrôle négatif au-dessus du seuil `NC-W12-02a`)* : `0 < e → 6 * e ≤ q → 35 * e³ < e * q²` ([`distill15to1_cubic_suppression`](../lean/CatCircuits/BiasedCatMagicDistillation.lean#L401-L418)), ancre à $p = 10^{-3}$ (facteur `> 28 571×`), cascade à 2 tours depuis $p_0 = 10^{-2}$ vers $1.500625 \times 10^{-12} < 2 \times 10^{-12}$, et inversion au-dessus du seuil dès $q \le 5 e$ (`25 < 35` à $p = 1/5$, [`nc_w12_02a_above_threshold_at_p_one_fifth`](../lean/CatCircuits/BiasedCatMagicDistillation.lean#L449-L451) et [`nc_w12_02a_above_threshold_general`](../lean/CatCircuits/BiasedCatMagicDistillation.lean#L455-L472)).
     - *Section 3 (`6` théorèmes — avantage des usines magiques à chats biaisés vs bruit dépolarisant symétrique et contrôle négatif `NC-W12-02b`)* : réduction stricte sous biais `eX < eZ` ([`biased_cat_cubic_effective_strictly_lower`](../lean/CatCircuits/BiasedCatMagicDistillation.lean#L498-L517) et [`biased_cat_phase_only_factory_strictly_lower`](../lean/CatCircuits/BiasedCatMagicDistillation.lean#L521-L529)), suppression nette sans concaténation 2D lorsque `6 * eZ ≤ q` et `15 * eX * q² < eZ³` ([`biased_cat_phase_only_net_suppression`](../lean/CatCircuits/BiasedCatMagicDistillation.lean#L535-L561)), dégradation systématique sous bruit symétrique `eX = eZ > 0` (`eZ * q² < 35 * eZ³ + 15 * eZ * q²` et inflation cubique exacte d'un facteur `8×`, [`nc_w12_02b_symmetric_noise_breaks_phase_only_factory`](../lean/CatCircuits/BiasedCatMagicDistillation.lean#L567-L578) et [`nc_w12_02b_symmetric_depolarizing_8x_cubic_inflation`](../lean/CatCircuits/BiasedCatMagicDistillation.lean#L583-L597)), et réduction stricte du volume espace-temps 1D cat-répétition face au code de surface 2D pour tout $d_Z \ge 2$ (`1 365 < 10 185` à $d_Z = 7$, [`biased_cat_spacetime_volume_strictly_smaller`](../lean/CatCircuits/BiasedCatMagicDistillation.lean#L602-L619)).

---

## 3. Point 3 — Tests de Mutation Contrefactuels dans `/tmp/qc_w12_verify/` (`6 / 6` Rejetés à `100 %` par le Noyau Lean `v4.34.1`)

Six mutations contrefactuelles couvrant l'intégralité des cas requis (`M1`, `M2a`, `M2b`, `M3a`, `M3b`, `M4`, accompagnées de sondes directes `by decide` indépendantes de la structure tactique des preuves existantes) ont été exécutées sur des copies dans `/tmp/qc_w12_verify/`, soumises à `lake env lean`, puis supprimées via `os.unlink` :

| ID Mutation | Module cible | Énoncé falsifié soumis au noyau Lean `v4.34.1` | Code retour `lake env lean` | Diagnostic exact du noyau Lean `v4.34.1` | Verdict |
|---|---|---|---:|---|:-:|
| **`M1`** *(Rayon de couverture de Voronoï `≤ 15`)* | `AstrolabeFpgaPipelineEquiv.lean` | Resserrement de `decodeE8Int_distSq_le_16` de `≤ 16` à `≤ 15` + sonde `distSqE8 yDeepHole (decodeE8Int yDeepHole) ≤ 15 := by decide` | **`exit = 1`** | `omega could not prove the goal: a possible counterexample may satisfy b ≥ 16, a ≤ 16` et rejet `decide` sur `yDeepHole` (`16 ≤ 15` faux) | **TUÉE** |
| **`M2a`** *(Arbre de comparateurs non strict `≥`, `NC-W12-01a`)* | `AstrolabeFpgaPipelineEquiv.lean` | Affirmation `treeArgmax8BuggyGe e = argmaxAbsErr e` + sonde `treeArgmax8BuggyGe (errVec4 yThreeWayTie) = argmaxAbsErr (errVec4 yThreeWayTie) := by decide` | **`exit = 1`** | ``Tactic `rewrite` failed`` sur `treeArgmax8BuggyGe e = argmaxAbsErr e` et rejet `decide` (`2 ≠ 0`) | **TUÉE** |
| **`M2b`** *(Table tronquée `LUT4` `{0,1,4,9}`, `NC-W12-01b`)* | `AstrolabeFpgaPipelineEquiv.lean` | Affirmation `distSqLut4Buggy y (decodeE8Int y) = distSqE8 y (decodeE8Int y)` + sonde `sqLut4Buggy 4 = sqInt 4 := by decide` | **`exit = 1`** | `Type mismatch: distSqLutHw_eq_even y ... expected distSqLut4Buggy y ...` et rejet `decide` (`9 ≠ 16`) | **TUÉE** |
| **`M3a`** *(Comptage de poids 3 Reed–Muller `34` ou `36`)* | `BiasedCatMagicDistillation.lean` | Perturbation de `rm15_weight3_undetected_Z_count_eq_35` de `35` vers `34` et sonde directe `= 36 := by decide` | **`exit = 1`** | ``Tactic `decide` proved that the proposition ... = 34 ... is false`` et ``... = 36 is false`` | **TUÉE** |
| **`M3b`** *(Affaiblissement du seuil `5 * e ≤ q`, `NC-W12-02a`)* | `BiasedCatMagicDistillation.lean` | Affaiblissement de `6 * e ≤ q` en `5 * e ≤ q` dans `distill15to1_cubic_suppression` + sonde `35 * 1³ < 1 * 5² := by decide` | **`exit = 1`** | `Application type mismatch: hsub has type 5 * e ≤ q but is expected to have type 6 * e ≤ q` et rejet `decide` (`35 < 25` faux) | **TUÉE** |
| **`M4`** *(Bruit dépolarisant symétrique vs chat biaisé, `NC-W12-02b`)* | `BiasedCatMagicDistillation.lean` | Inversion `factoryPhaseOnlyNum15 eZ eZ q ≤ factoryPhaseOnlyNum15 eX eZ q` sous `eX < eZ` + sonde `factoryPhaseOnlyNum15 1 1 100 ≤ factoryPhaseOnlyNum15 0 1 100 := by decide` | **`exit = 1`** | `Type mismatch` sur `35*eZ³ + 15*eX*q² < 35*eZ³ + 15*eZ*q²` et ``Tactic `decide` proved that factoryPhaseOnlyNum15 1 1 100 ≤ factoryPhaseOnlyNum15 0 1 100 is false`` | **TUÉE** |

---

## 4. Point 4 — Recoupement Indépendant par Second Chemin : Co-Simulation Matérielle RTL (`iverilog`), Crate `#![no_std]` (`rustc`) & Algèbre Linéaire $\mathbb{F}_2$ Reed–Muller (`0` Import Producteur)

Un script autonome exécuté sous `python -I` (mode isolé vérifié via `sys.modules`, **`0` module Python importé du dépôt**) a validé l'ensemble des résultats matériels et algébriques par trois chemins indépendants :

1. **Co-simulation cycle-exacte `iverilog -g2005` + `vvp` de [`astrolabe_e8_decoder.v`](../solvers/astrolabe_qec/rtl/astrolabe_e8_decoder.v) et recoupement 4-voies avec [`rust_nostd/src/lib.rs`](../solvers/astrolabe_qec/rust_nostd/src/lib.rs) sur `1 000` vecteurs ADC 13 bits signés (`1 197` cycles d'horloge) :**
   - **Échantillon testé (`1 000` vecteurs dans `[-4092, 4092]⁸`) :** `32` trous profonds ($(\pm 4, 0^7)$, trous profonds décalés $(2^7, 6)$ et à pleine échelle $(4088^7, 4092)$), égalités multiples `2` à `8` voies (`NC-W12-01a`), témoins d'inversion de coset `LUT4` $(4, 2, 2, 1, 0^4)$ et permutations (`NC-W12-01b`), `80` trajectoires de saut persistant en milieu de mesure perturbées par un parasite isolé `δ ∈ {-2, -1, 0, 1, 2}` sur chacune des `8` tranches, pic saturant `+18`, permutation alternée, coins extrêmes ADC `±4092`, et vecteurs aléatoires uniformes et sur frontières modulo `4`.
   - **Ordonnancement pipeline dynamique (`1 197` cycles) :** alternance de rafales continues `in_valid = 1` de longueurs `{1, 2, 3, 4, 5, 8, 16, 32, 64}` et de **`197` cycles de bulles `in_valid = 0`** durant lesquels les entrées `y0..y7` reçoivent délibérément des vecteurs extrêmes parasites (`±4092`, `±4`, `±2`).
   - **Résultat :** **`1 000 / 1 000` concordances bit-exactes à la latence exacte `t + 2`** (et `197 / 197` cycles `out_valid = 0` exacts sur les bulles, `0` aléa inter-cycles) sur les `14` ports de sortie (`w0..w7`, `dist_sq_s4`, `is_odd_coset`, `slice_majority_vote`, `temporal_half_diff`, `temporal_variation`, `mid_measurement_jump_detected`) entre :
     1. le RTL Verilog synthétisable simulé sous `iverilog` + `vvp`,
     2. le binaire compilé par `rustc -O` sur [`solvers/astrolabe_qec/rust_nostd/src/lib.rs`](../solvers/astrolabe_qec/rust_nostd/src/lib.rs),
     3. le décodeur Python Conway–Sloane autonome, et
     4. une recherche exhaustive locale sur $2 \times 3^8 = 13\,122$ points voisins de $2 E_8$ sur les `150` premiers vecteurs (`0` sous-optimalité).
   - **Bornes matérielles observées :** `max(dist_sq_s4) = 16` (`∈ [0, 16]` sur `1 000 / 1 000` vecteurs), `max(temporal_variation) = 28 644 ≤ 28 686 < 32 767`, `max(|temporal_half_diff|) = 16 368 ≤ 16 392 < 32 767`, `0` dépassement 16 bits signé. Sur ces `1 000` vecteurs, le comparateur biaisé à droite `≥` (`NC-W12-01a`) diverge sur **`402 / 1 000` vecteurs (`40,2 %`)**.

2. **Énumération exhaustive sur $\mathbb{F}_2^{15}$ ($2^{15} = 32\,768$ vecteurs) et série rationnelle exacte du code Reed–Muller ponctué `[[15, 1, 3]]` :**
   - Élimination de Gauss sur $\mathbb{F}_2$ : $\mathrm{rank}_{\mathbb{F}_2}(H_X) = 4$, $\mathrm{rank}_{\mathbb{F}_2}(H_Z) = 10$, et $\mathrm{rank}_{\mathbb{F}_2}([H_Z ; H_Z^{\mathrm{RM}(2,4)^*}]) = 10$, confirmant que les `10` générateurs de poids `4` de [`BiasedCatMagicDistillation.lean`](../lean/CatCircuits/BiasedCatMagicDistillation.lean#L57-L72) engendrent identiquement l'espace $\mathrm{RM}(2, 4)^* = [15, 10, 4]$ tout en minimisant le poids individuel de chaque stabilisateur $Z$ à `4`.
   - Orthogonalité CSS : $H_X H_Z^\top \equiv 0 \pmod 2$ sur les `40` paires ; $|\ker(H_Z)| = 32$, $|\mathrm{rowspace}(H_Z)| = 1\,024$, $|\ker(H_X)| = 2\,048$ (code de Hamming `[15, 11, 3]`), $k = 15 - 4 - 10 = 1$.
   - Distances asymétriques exactes par parcours exhaustif des `32 768` vecteurs :
     $$d_X = \min_{v \in \ker(H_Z) \setminus \mathrm{rowspace}(H_X)} \mathrm{wt}(v) = 7, \qquad d_Z = \min_{v \in \ker(H_X) \setminus \mathrm{rowspace}(H_Z)} \mathrm{wt}(v) = 3.$$
   - Distribution des poids modulo `8` : `rowspace(H_X)` a pour poids `[0, 8 × 15]` (`16 / 16` congruents à `0 mod 8`) ; `1₁₅ ⊕ rowspace(H_X)` a pour poids `[7 × 15, 15]` (`16 / 16` congruents à `7 mod 8`), confirmant l'action logique uniforme de $(T^\dagger)^{\otimes 15}$.
   - Énumérateur complet des poids de $\ker(H_X)$ : `[1, 0, 0, 35, 105, 168, 280, 435, 435, 280, 168, 105, 35, 0, 0, 1]` (`1 024` stabilisateurs $Z$ de poids pair $\in \{0, 4, 6, 8, 10, 12\}$ et `1 024` opérateurs logiques $Z_L$ de poids impair $\in \{3, 5, 7, 9, 11, 15\}$), attestant exactement **`35` erreurs $Z$ de poids `3` non détectées** sur $\binom{15}{3} = 455$. L'évaluation rationnelle exacte (`fractions.Fraction`) de la probabilité d'erreur post-sélectionnée de Bravyi–Kitaev à $p = 10^{-3}$ donne $p_{\mathrm{out}}(10^{-3}) = 3.510538 \times 10^{-8}$ (terme dominant $35 p^3 = 3.500000 \times 10^{-8}$, $P_{\mathrm{accept}}(10^{-3}) = 0.985105$).

---

## 5. Point 5 — Audit Indépendant de `lean4_quantum_oracle.py`, du Shard Constructif Lean 4 Scellé (`16` Tâches / `48` Candidats) & de la Boucle T4 à 5 Shards (`76` Triplets)

1. **Intégrité cryptographique SHA-256 des `5` shards scellés (`76` triplets 2-tours) et des `2` catalogues :**
   - [`wave12_lean4_quantum_constructive_2turn_cpu.jsonl`](../solvers/quantumlm_loop/shards/wave12_lean4_quantum_constructive_2turn_cpu.jsonl) : SHA-256 recalculé = **`28aac121bd9599397ed34766896dee961a9a87989cabb75a8afd3168e444f69d`** (conforme bit-à-bit à [`wave12_lean4_quantum_constructive_2turn_cpu.jsonl.sha256.json`](../solvers/quantumlm_loop/shards/wave12_lean4_quantum_constructive_2turn_cpu.jsonl.sha256.json)).
   - Décompte vérifié des `5` shards scellés chargés par [`train_ker_v0_t4_overnight.py`](../solvers/quantumlm_loop/train_ker_v0_t4_overnight.py) et [`run_agora_t4_quantum_gpu_suite.py`](../solvers/quantumlm_loop/run_agora_t4_quantum_gpu_suite.py) : `q1_cpu_bootstrap` (`32`) + `wave3` (`8`) + `wave4` (`8`) + `wave10` (`12`) + `wave12` (`16`) = **`76` triplets 2-tours vérifiés**.

2. **Rejeu direct indépendant des `48` candidats Lean 4 via `/home/antigravity/.elan/bin/lean` (sans passer par `lean4_quantum_oracle.py`) :**
   Chaque candidat a été concaténé à son harnais de typage `extra_harness_lean` (`example : ... := @<thm>`) et à `#print axioms <thm>`, puis soumis directement au binaire `/home/antigravity/.elan/bin/lean` :
   - `rejected_turn1_code` (`NC-W12-03`) : **`16 / 16` rejetés** (`15` échecs de compilation au noyau Lean 4 : `7` `omega_or_arith_fail`, `5` `decide_false_proposition`, `2` `type_mismatch_or_syntax`, `1` `unsolved_tactic_goals`, plus `1` fuite `Classical.choice` via `Classical.em` sur `w12_lean4_hadamard_breaks_cat_bias_r3`).
   - `chosen_code` (réparations Turn-2) : **`16 / 16` acceptés** (`exit = 0`, `0` avertissement compilateur, `0` `sorryAx` / `ofReduceBool` / `trustCompiler`, **`0 / 16` `Classical.choice`**, chaque théorème requis ayant une empreinte axiomatique $\subseteq \{\texttt{propext}, \texttt{Quot.sound}\}$).
   - `view_a_prime_code` (jumeaux à identifiants permutés, tous distincts de `chosen_code`) : **`16 / 16` acceptés** avec la même empreinte strictement constructive (`0` `Classical.choice`).

3. **Tests adversariaux `NC-W12-04` sur [`lean4_quantum_oracle.py`](../solvers/quantumlm_loop/lean4_quantum_oracle.py) (`15 / 15` contrôles réussis) :**
   En sus des `8` auto-tests intégrés (`--selftest`), `7` charges adversariales supplémentaires ont été soumises à `verify_lean4_quantum_candidate` : commentaires imbriqués `/- ... /- sorry axiom native_decide -/ ... -/` + chaîne littérale `"sorry"` sur preuve valide (acceptée sans faux positif), `admit`, `opaque`, `@[extern "c_fn"]` et `#eval` (rejetés en `forbidden_cheat_token`), fuite indirecte de `Classical.choice` dissimulée dans un `private theorem` auxiliaire (interceptée au noyau par `#print axioms` en `classical_choice_leak`), et variable inutilisée sous `linter.unusedVariables` (interceptée en `lean_compiler_warning_rejected`).

4. **Décorrélation exacte en longueur (`fractions.Fraction` Mann–Whitney U) et absence de fuite (`difflib < 0.85`) :**
   - AUROC Mann–Whitney U exact (`16` `chosen_code` vs `16` `rejected_turn1_code`) :
     - Longueur en caractères : **`65 / 128 = 0.5078125`** (`∈ [0.40, 0.60]`),
     - Nombre de lignes : **`63 / 128 = 0.4921875`** (`∈ [0.40, 0.60]`),
     - Nombre de jetons (séparés par espaces) : **`263 / 512 = 0.513671875`** (`∈ [0.40, 0.60]`).
   - Similarité maximale `difflib.SequenceMatcher` :
     - `prompt` Wave 12 vs l'ensemble des catalogues (`amendment_q1`, `ood_w5`) et `4` shards antérieurs : **`0.2450 < 0.85`**,
     - `chosen_code` Wave 12 vs l'ensemble des codes de référence antérieurs : **`0.2559 < 0.85`**,
     - Similarité interne deux-à-deux Wave 12 : **`0.3654 < 0.85`** (`prompt`) et **`0.2961 < 0.85`** (`chosen_code`).

5. **Exécution complète des suites `pytest` et des `19 / 19` vérifications locales réelles (`real_local_checks.py`) :**
   ```text
   $ PATH="/home/antigravity/.elan/bin:$PATH" qc_venv/bin/python -m pytest \
       solvers/astrolabe_qec/test_lean4_quantum_formalization.py \
       solvers/quantumlm_loop/test_wave12_rtl_distill_and_lean4_oracle.py \
       solvers/quantumlm_loop/test_quantumlm_loop.py -v
   ...
   ======================== 15 passed in 387.03s (0:06:27) ========================
   ```
   L'exécution de `test_real_executed_local_checks_pass` valide de bout en bout les **`19 / 19` suites locales sur CPU** (`honest_local_pass_rate = 1.0`), incluant `lake build`, les 3 crates Rust `--release`, Julia `dislou_schur`, les suites Arb 256 bits, `Felis` / Artix-7 / GUDHI, les suites SDK Alice & Bob, la Suite #18 (`378` théorèmes `CatCircuits`, `11` modules verrouillés / `548` déclarations) et la Suite #19 (`QC-W12-RTL-DISTILL-LEAN-ORACLE`).

---

## 6. Synthèse des Vérifications & Verdict `T1-Verifier`

| Grille d'audit `T1-Verifier` | Exigence de [`prereg/QC-W12-RTL-DISTILL-LEAN-ORACLE.json`](../prereg/QC-W12-RTL-DISTILL-LEAN-ORACLE.json) & [`AGENTS.md`](../AGENTS.md) | Résultat observé par second chemin indépendant | Statut |
|---|---|---|---|
| **1. Antériorité git & zéro régression** | Tag `prereg/qc-w12` antérieur au code ; `0` octet modifié sur les `11` modules Lean et `4` shards antérieurs ; `432` empreintes `statement_lock` intactes | `c7b091b` (`11:24:43 UTC`) antérieur de `+1 098 s` à `+2 382 s` ; `0` octet modifié ; `432 / 432` empreintes préservées (`432 + 116 = 548` sur `11` modules) | **PASS** |
| **2. Rejeu noyau Lean `v4.34.1` & axiomes** | `lake build` vert, `0` `sorry`/`admit`/`native_decide`, `378` théorèmes publics conformes, `0 / 31` `Classical.choice` dans `BiasedCatMagicDistillation` | `lake build` vert (`16` jobs) + rejeu à froid OK ; `sorry_grep` propre ; `statement_lock: OK` ; `378` théorèmes audités, `0` échec ; `0 / 31` `Classical.choice` (`⊆ {propext}`) | **PASS** |
| **3. Mutations contrefactuelles noyau** | `≥ 4` mutations fausses rejetées à `100 %` par `lake env lean` dans `/tmp/qc_w12_verify/` | `6 / 6` mutations (`M1`, `M2a`, `M2b`, `M3a`, `M3b`, `M4`) rejetées avec `exit = 1` (`100 %`) | **PASS** |
| **4. Second chemin RTL + Rust `#![no_std]` + $\mathbb{F}_2$** | `1 000` vecteurs ADC 13 bits sous `iverilog` + `vvp` avec bulles & rafales ; matrices Reed–Muller `[[15, 1, 3]]` sur $\mathbb{F}_2$ (`0` import producteur) | `1 000 / 1 000` vecteurs cycle-exacts à `t + 2` sur `1 197` cycles (`iverilog` = `rustc #![no_std]` = Python = recherche locale $E_8$) ; $\mathrm{rank}(H_X)=4$, $\mathrm{rank}(H_Z)=10$, $d_X=7$, $d_Z=3$, `35 / 455` erreurs $Z$ de poids `3` | **PASS** |
| **5. Oracle Lean 4, shard 16 tâches & T4 5 shards** | `48` candidats rejoués au noyau Lean ; SHA-256 vérifié ; AUROC longueur $\in [0.40, 0.60]$ ; `difflib < 0.85` ; `76` triplets ; `pytest` vert | `16 / 16` Turn-1 rejetés, `16 / 16` Turn-2 + `16 / 16` View A' constructifs (`0` `Classical.choice`) ; AUROC caractères `65/128 = 0.5078125` ; `max difflib = 0.3654` ; `15 / 15` tests `pytest` (`19 / 19` suites locales) verts | **PASS** |
| **6. Hygiène lexicale & nettoyage `/tmp`** | `0` expression interdite (`AGENTS.md` §2), aucune modification des fichiers producteurs, `/tmp/qc_w12_verify/` nettoyé sans `rm -rf` | `0` occurrence des termes interdits ; `/tmp/qc_w12_verify/` intégralement nettoyé via `os.unlink` + `os.rmdir` | **PASS** |

- **Verdict :** **`PASS (proposed tier A / B / N — awaiting H-TIER)`**
  - `Q4-16` ([`lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean) + co-simulation RTL [`astrolabe_e8_decoder.v`](../solvers/astrolabe_qec/rtl/astrolabe_e8_decoder.v)) : `proposed tier A / B (awaiting H-TIER)`
  - `Q2-23` ([`lean/CatCircuits/BiasedCatMagicDistillation.lean`](../lean/CatCircuits/BiasedCatMagicDistillation.lean)) : `proposed tier A (awaiting H-TIER)`
  - `Q3-12` ([`solvers/quantumlm_loop/lean4_quantum_oracle.py`](../solvers/quantumlm_loop/lean4_quantum_oracle.py) + shard constructif `16` tâches + boucle T4 à `5` shards / `76` triplets + Suite #19) : `proposed tier B / N (awaiting H-TIER)`
