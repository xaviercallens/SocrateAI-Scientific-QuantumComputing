# Rapport d'Audit Indépendant `T1-Verifier` — `QC-W13-COMPLEX-E2E` (`Q2-24`, `Q4-17`, `Q2-25` & `Q3-13` : Compilation Vérifiable Kaggle `kickmix` & Distillation Planaire Dépliée `53q`, Codes LDPC-Cat à Automate Cellulaire Pointé en Fenêtre Glissante `OPX1000/NVQLink` & Détours Wafer `Beryllium`, Tomographie de Wigner sur le Spectraplexe `ETH25` avec Validation Croisée `OOF`, et 6e Shard Scellé `88` Triplets)

- **Identifiant de pré-enregistrement :** [`prereg/QC-W13-COMPLEX-E2E.json`](../prereg/QC-W13-COMPLEX-E2E.json) (tag git `prereg/qc-w13` sur le commit `b5cdcde4824e8c4d2a5920fe073953ce5d25974a`, `2026-12-17 16:08:56 UTC`, epoch `1797523736`, antérieur à l'ensemble des `17` fichiers de code, de rapports JSON, de shard et de tests de la Vague 13)
- **Branche auditée :** `wave13/complex-e2e-kaggle-kickmix-nvqlink-unfolded-wigner`
- **Rôle d'audit :** `T1-Verifier` indépendant (Règle 2 de [`AGENTS.md`](../AGENTS.md) : `Producteur ≠ Vérificateur`, lecture seule stricte sur `lean/`, `prereg/`, `solvers/`, `examples/`, `scripts/`, `docs/`, `LL.md` et `program/` ; aucun `git commit`, aucun `git push`, aucune écriture externe)
- **Historique d'audit (`Passe 1` → `Contre-Audit Passe 2`) :**
  - **Passe 1 :** `CONFORME` sur la chronologie/immuabilité Git (`Checklist #1`), le noyau Lean `v4.34.1` (`409` théorèmes `CatCircuits`, `0 / 31` `Classical.choice`, `7 / 7` sondes de mutation rejetées, `Checklist #2`), le Solveur 1 (`Q2-24`), le Solveur 3 (`Q2-25`) et le Shard #6 (`Q3-13`, `88` triplets sur `6` shards) ; **arrêt immédiat (`FAIL`) sur `FINDING-W13-CA-01`** (troncature `w_seed ≤ 4` dans `exact_quasi_cyclic_ca_distance` de `sliding_window_ca_ldpccat_nvqlink.py`, ramenant les anciens motifs `dc = ±2` à `[55, 22, 8]` et `[78, 26, 10]`, conservé intégralement en Section 4).
  - **Contre-Audit de Passe 2 (`python -I`, `0` import producteur, Section 7) :** consignation transparente de `FINDING-W13-CA-01` vérifiée dans [`LL.md`](../LL.md) (`LL-29` point 2), non-régression intégrale confirmée sur tous les artefacts validés en Passe 1, énumération exhaustive indépendante sur **100 % de $\ker_{\mathbb{F}_2}(H) \setminus \{0\}$** ($2^{10}-1 = 1\,023$, $2^{22}-1 = 4\,194\,303$ et $2^{26}-1 = 67\,108\,863$ mots de code) validant les motifs $3 \times 3$ stricts (`dc ∈ {-1, 0, 1}`) de poids `4` (**`[20, 10, 5]`**, **`[55, 22, 9]`**, **`[78, 26, 12]`**), vérification exhaustive $2^{26}-1$ du code super-stabilisateur `Beryllium` sur `dead_qubits = (31, 57)` (**`[76, 26, 10]`** exact, `0` faute de poids `1..9`, `LER = 0.0` vs `0.0904` en abandon naïf `NC-W13-02a`), validation par second chemin (`Sum-Product BP + OSD-0`) du flux continu `1 008` cycles sur `code3 [78, 26, 12]` à $p = 1.5\times 10^{-3}$ (`0.1899 µs/cycle < 1.0 µs`, `95.24 %` de résolutions FPGA `0-DSP`, `0.0 µs` de backlog Terhal vs `1.0790 µs/cycle` et `63.63 µs` en simple étage) et validation du reçu régénéré `< 60 s` (`57.118 s < 60.0 s`, SHA-256 `6f4cd495...`).
- **Synthèse finale par jalon (après Passe 2) :**
  - **Chronologie & Immuabilité Git (`Checklist #1`) :** **`CONFORME`** (`0` octet modifié contre `prereg/qc-w13` sur `prereg/QC-W13-COMPLEX-E2E.json`, sur les `13` modules `lean/CatCircuits/*.lean` préexistants, sur les `5` shards scellés antérieurs et sur les `2` catalogues `amendment_q1_tasks.json` / `ood_w5_tasks.json` ; `0` mutation et `0` suppression sur les `548` empreintes antérieures de [`lean/docs/statement_lock.json`](../lean/docs/statement_lock.json), étendu à `13` modules et `623` déclarations verrouillées : `+45` + `+30` = `+75`).
  - **Noyau Lean `v4.34.1` (`Q2-24` & `Q4-17` Lean, `Checklist #2`) :** **`CONFORME (proposed tier A — awaiting H-TIER)`** (`lake build` vert sur `15` modules `CatCircuits` ; `sorry_grep.py` propre ; `statement_lock.py --check` vert sur `13` modules ; `axiom_audit.py CatCircuits` vert sur `409` théorèmes publics avec `0` échec ; `#print axioms` indépendant sur les `31` théorèmes publics de [`KickmixAndUnfoldedDistillation.lean`](../lean/CatCircuits/KickmixAndUnfoldedDistillation.lean) (`16`) et [`CellularAutomatonWaferAndSlidingWindow.lean`](../lean/CatCircuits/CellularAutomatonWaferAndSlidingWindow.lean) (`15`) confirmant **`0 / 31` `Classical.choice`**, chaque théorème dépendant uniquement d'un sous-ensemble de `{propext, Quot.sound}` ; `7 / 7` sondes de mutation contrefactuelles `M1`..`M7` rejetées par le noyau avec `returncode = 1`).
  - **Solveur 1 (`Q2-24` : [`out_kickmix_kaggle_e2e_report.json`](../solvers/kickmix_kaggle_benchmarks/out_kickmix_kaggle_e2e_report.json)) :** **`CONFORME (proposed tier B / N — awaiting H-TIER)`** (SHA-256 canonique `4bf360a92f4e517a107d2ac974af60e55acb3131b1d420883f0944ec820118d2` inchangé ; équivalence unitaire/Kraus `8D` et `16D` de Gidney `TEMP_AND + HMR + CondCZ` à `1.570e-16` / `2.712e-16` ; contrôles négatifs `NC-W13-01a` et `NC-W13-01b` confirmés ; code planaire `19` qubits *Unfolded Distillation* de rang `14`, `k = 5`, commutation `0 mod 2`, énumérateur exhaustif sur $2^{15} = 32\,768$ erreurs rouges donnant `0` erreur de poids `1`, `0` de poids `2`, exactement `35` de poids `3`, et facteur volume espace-temps exact `46272 / 53 = 873.056604x`).
  - **Solveur 2 (`Q4-17` : [`sliding_window_ca_ldpccat_nvqlink.py`](../solvers/astrolabe_qec/sliding_window_ca_ldpccat_nvqlink.py) & [`out_w13_ca_ldpccat_nvqlink_stream.json`](../solvers/astrolabe_qec/out_w13_ca_ldpccat_nvqlink_stream.json)) :** **`CONFORME après remédiation Passe 2 (proposed tier B / N [Tier X] — awaiting H-TIER)`** — SHA-256 canonique `e77aa96bfd91eadc347f168e883b6ccb079c7c7889415aa7f94b25c74cab6b98` exact ; troncature `w_seed ≤ 4` éliminée au profit d'une énumération exhaustive 128 bits (`lo64, hi64`) sur $2^k - 1$ ; distances minimales exactes vérifiées sur 100 % de $\ker_{\mathbb{F}_2}(H) \setminus \{0\}$ pour `code1 [20, 10, 5]` ($1\,023$ mots, $A_5 = 26$, $kd/n = 2.5$), `code2 [55, 22, 9]` ($4\,194\,303$ mots, $A_9 = 77$, $kd/n = 3.6$) et `code3 [78, 26, 12]` ($67\,108\,863$ mots, $A_{12} = 26$, $kd/n = 4.0$) ; super-stabilisateurs `Beryllium` sur `dead_qubits = (31, 57)` formant un code **`[76, 26, 10]`** exact ($A_{10} = 1$, poids max `6`, `wt1 = wt2 = 0`, `LER = 0.0` vs `45` parités, `k = 31`, `wt1 = 3`, `wt2 = 4`, `LER = 0.0904` pour `NC-W13-02a`) ; flux continu `1 008` cycles `code3` à $p = 1.5\times 10^{-3}$ sous la barre `< 1.0 µs/cycle` (`0.1899 µs/cycle`, `95.24 %` FPGA `0-DSP`, `0.0 µs` backlog, `0` faute de trame commise contre `11` sans `lookahead`, `63.63 µs` de backlog en simple étage `1.0790 µs/cycle`, et `10 205` fautes de trame / `6/6` échecs pour `NC-W13-02b`).
  - **Solveur 3 (`Q2-25` : [`out_eth25_wigner_tomography_e2e.json`](../solvers/alice_bob_sdk_tutorials/out_eth25_wigner_tomography_e2e.json)) :** **`CONFORME (proposed tier B / N [Tier X] — awaiting H-TIER)`** (SHA-256 canonique `75722dbbede3ebc6d5d7b0a836ceff831e1393a5b15ff8fd3be897e50e49be28` bit-à-bit inchangé ; intégration par un **3e solveur indépendant** `scipy.sparse.linalg.expm_multiply` sur le superopérateur de Lindblad creux `6400 × 6400` (`nnz = 48 640`) de l'état chat dissipatif `80D` (`N_a = 16, N_b = 5`) à $T = 4.0$ concordant avec `Dynamiqs 0.3.7` à distance trace `3.089e-11` et avec `QuTiP 5.3.1` à `1.154e-11`, $\langle a^\dagger a \rangle = 3.972008$, parité paire $1.000000$ ; optimalité euclidienne KKT de la projection de Smolin–Duchi sur le spectraplexe à `1.332e-15` près avec dominance stricte `500 / 500` sur l'écrêtage-renormalisation naïf).
  - **Shard #6 (`Q3-13` : [`wave13_complex_kaggle_and_ab_e2e_2turn_cpu.jsonl`](../solvers/quantumlm_loop/shards/wave13_complex_kaggle_and_ab_e2e_2turn_cpu.jsonl), `88` triplets sur `6` shards) & Démonstrateur `< 60 s` ([`out_alice_bob_60s_demo_receipt.json`](../examples/alice_bob_60s_demo/out_alice_bob_60s_demo_receipt.json)) :**
    - **Shard #6 (`88` triplets) :** **`CONFORME (proposed tier B / N — awaiting H-TIER)`** (`6 / 6` empreintes `.sha256.json` intègres totalisant `32 + 8 + 8 + 12 + 16 + 12 = 88` triplets, SHA-256 `ada71dad...` bit-à-bit inchangé ; `36 / 36` exécutions isolées `python -I` (`24`) et `lean` `v4.34.1` (`12`) conformes, `0` `Classical.choice`, tous les théorèmes Lean du shard ayant un ensemble d'axiomes vide `∅` ; AUROC exacts en `fractions.Fraction` Mann–Whitney U égaux à `15/32 = 0.46875`, `49/96 = 0.510417` et `145/288 = 0.503472` ; similarité `difflib` maximale `0.3285 < 0.85`).
    - **Démonstrateur `< 60 s` :** **`CONFORME après régénération Passe 2 (proposed tier B / N [Tier X] — awaiting H-TIER)`** (SHA-256 canonique `6f4cd495de66dc4f89acf7f2c8fa69148b14c2c7b5fed49d6300c0eb83893d7e` exact, temps mur total **`57.118 s < 60.0 s`** incluant l'énumération exhaustive $2^{26}-1$, `3 / 3` cartes chirurgicales validées dont la simulation RTL cycle-exacte `iverilog` `64 / 64` vecteurs avec `0` écart).
- **Portes humaines :** Toute promotion épistémique demeure soumise à **`H-TIER`**. Les portes **`H-EXT`**, **`H-PUB`** et **`H-GCP`** restent fermées.
- **Verdict global `T1-Verifier` (Contre-Audit de Passe 2) :** **`PASS (proposed tier A / B / N [Tier X] — awaiting H-TIER)`**.

---

## 1. Point 1 — Antériorité Chronologique Git du Pré-enregistrement & Immuabilité des Artefacts Antérieurs (Règles 1 & 5)

1. **Tag `prereg/qc-w13` et antériorité stricte sur l'ensemble des fichiers d'implémentation de la Vague 13 :**
   - Commit tagué `prereg/qc-w13` : `b5cdcde4824e8c4d2a5920fe073953ce5d25974a` (`2026-12-17 16:08:56 +0000`, epoch `1797523736`), ancêtre de `HEAD` (`ANCESTOR_OK: True`).
   - Différentiel de [`prereg/QC-W13-COMPLEX-E2E.json`](../prereg/QC-W13-COMPLEX-E2E.json) contre `prereg/qc-w13` : **`0` octet** (`mtime = 1797523735`).
   - Horodatages Unix (`st_mtime`) des `17` fichiers créés ou mis à jour pour la Vague 13 (tous strictement postérieurs à `1797523736`) :
     - [`lean/CatCircuits.lean`](../lean/CatCircuits.lean) : `1797523972` (`+236 s`),
     - [`lean/CatCircuits/KickmixAndUnfoldedDistillation.lean`](../lean/CatCircuits/KickmixAndUnfoldedDistillation.lean) : `1797524224` (`+488 s`),
     - [`lean/CatCircuits/CellularAutomatonWaferAndSlidingWindow.lean`](../lean/CatCircuits/CellularAutomatonWaferAndSlidingWindow.lean) : `1797524280` (`+544 s`),
     - [`lean/docs/statement_lock.json`](../lean/docs/statement_lock.json) : `1797524285` (`+549 s`),
     - [`solvers/kickmix_kaggle_benchmarks/kickmix_e2e_benchmarks.py`](../solvers/kickmix_kaggle_benchmarks/kickmix_e2e_benchmarks.py) : `1797525025` (`+1 289 s`),
     - [`solvers/astrolabe_qec/sliding_window_ca_ldpccat_nvqlink.py`](../solvers/astrolabe_qec/sliding_window_ca_ldpccat_nvqlink.py) : `1797525610` (`+1 874 s`),
     - [`solvers/alice_bob_sdk_tutorials/run_eth25_wigner_tomography_challenge.py`](../solvers/alice_bob_sdk_tutorials/run_eth25_wigner_tomography_challenge.py) : `1797525611` (`+1 875 s`),
     - [`solvers/alice_bob_sdk_tutorials/out_eth25_wigner_tomography_e2e.json`](../solvers/alice_bob_sdk_tutorials/out_eth25_wigner_tomography_e2e.json) : `1797525677` (`+1 941 s`),
     - [`solvers/astrolabe_qec/out_w13_ca_ldpccat_nvqlink_stream.json`](../solvers/astrolabe_qec/out_w13_ca_ldpccat_nvqlink_stream.json) : `1797525762` (`+2 026 s`),
     - [`solvers/quantumlm_loop/build_wave13_complex_e2e_shard.py`](../solvers/quantumlm_loop/build_wave13_complex_e2e_shard.py) : `1797526127` (`+2 391 s`),
     - [`solvers/quantumlm_loop/shards/wave13_complex_kaggle_and_ab_e2e_2turn_cpu.jsonl`](../solvers/quantumlm_loop/shards/wave13_complex_kaggle_and_ab_e2e_2turn_cpu.jsonl) & `.sha256.json` : `1797526153` (`+2 417 s`),
     - [`examples/alice_bob_60s_demo/run_alice_bob_60s_demo.py`](../examples/alice_bob_60s_demo/run_alice_bob_60s_demo.py) : `1797526322` (`+2 586 s`),
     - [`solvers/kickmix_kaggle_benchmarks/out_kickmix_kaggle_e2e_report.json`](../solvers/kickmix_kaggle_benchmarks/out_kickmix_kaggle_e2e_report.json) : `1797526391` (`+2 655 s`),
     - [`examples/alice_bob_60s_demo/out_alice_bob_60s_demo_receipt.json`](../examples/alice_bob_60s_demo/out_alice_bob_60s_demo_receipt.json) : `1797526402` (`+2 666 s`),
     - [`solvers/kickmix_kaggle_benchmarks/test_wave13_kickmix_nvqlink_wigner.py`](../solvers/kickmix_kaggle_benchmarks/test_wave13_kickmix_nvqlink_wigner.py) : `1797526418` (`+2 682 s`),
     - [`solvers/quantumlm_loop/test_wave13_complex_shard_88triples.py`](../solvers/quantumlm_loop/test_wave13_complex_shard_88triples.py) : `1797526513` (`+2 777 s`).

2. **Immuabilité bit-à-bit des `13` modules Lean antérieurs, des `5` shards antérieurs et des `2` catalogues de tâches hors-échantillon :**
   - `git diff prereg/qc-w13` sur les `13` modules `lean/CatCircuits/*.lean` préexistants (`DelayedMBU`, `GatedImageCM`, `QuantumFrustration_Piste3_E8_QEC`, `AstrolabeQEC_Temporal8_E8`, `A2TriangleBracket`, `SteaneSoftCapacity`, `FrustrationBridgePruning`, `SymplecticPauliCatFrame`, `ProductCodeLDPCCat`, `QuantumHoareResourceCalculus`, `TwoPhotonCatHalfAngleAndShor`, `AstrolabeFpgaPipelineEquiv`, `BiasedCatMagicDistillation`) : **`0` octet**.
   - `git diff prereg/qc-w13` sur les `5` shards scellés antérieurs (`q1_cpu_bootstrap_shard`, `wave3_*`, `wave4_*`, `wave10_*`, `wave12_*` et leurs reçus `.sha256.json`) ainsi que sur `amendment_q1_tasks.json`, `amendment_q1_manifest.sha256.json`, `ood_w5_tasks.json` et `ood_w5_manifest.sha256.json` : **`0` octet**.

3. **Intégrité additive de [`lean/docs/statement_lock.json`](../lean/docs/statement_lock.json) (`548 → 623` déclarations sur `11 → 13` modules) :**
   - État à `prereg/qc-w13` : `11` modules verrouillés, `548` déclarations.
   - État courant : `13` modules verrouillés, `623` déclarations (`0` empreinte antérieure mutée, `0` supprimée), ajoutant exactement `75` nouvelles déclarations :
     - `CatCircuits/KickmixAndUnfoldedDistillation.lean` : **`45` déclarations verrouillées**,
     - `CatCircuits/CellularAutomatonWaferAndSlidingWindow.lean` : **`30` déclarations verrouillées**.

---

## 2. Point 2 — Rejeu au Noyau Lean `v4.34.1`, Absence de `Classical.choice` (`0 / 31`) & Sondes de Mutation Contrefactuelles (`Q2-24` & `Q4-17`)

1. **Rejeu de compilation, hygiène syntaxique et audit global des `409` théorèmes publics :**
   - `lean --version` : `Lean (version 4.34.1, x86_64-unknown-linux-gnu, commit 5045d0056413266e57c625dcd7c365b10e377c52, Release)`.
   - `lake --dir lean build` : succès complet sur les `15` modules de `CatCircuits` (`exit code = 0`).
   - `sorry_grep.py --self-test` & `sorry_grep.py lean` : `G2 clean: no sorry/admit/native_decide in 1 libraries`.
   - `statement_lock.py --check` sur les `13` modules verrouillés : `OK` (`623` déclarations).
   - `axiom_audit.py CatCircuits` : **`409 theorems audited, 0 failing`**, chaque théorème des `15` modules ne dépendant que d'un sous-ensemble de `{propext, Classical.choice, Quot.sound}`.

2. **Inspection directe `#print axioms` sur chacun des `31` théorèmes publics des `2` nouveaux modules Wave 13 (`0 / 31` `Classical.choice`) :**

   | # | Module | Théorème public | Sous-ensemble exact d'axiomes (`#print axioms`) |
   |---|---|---|---|
   | 1 | `KickmixUnfolded` | `phaseAdd8_four_self_cancel` | `∅` |
   | 2 | `KickmixUnfolded` | `gidney_temp_and_hmr_equiv_toffoli_uncompute` | `∅` |
   | 3 | `KickmixUnfolded` | `gidney_temp_and_ancilla_always_clean` | `∅` |
   | 4 | `KickmixUnfolded` | `gidney_k_stage_toffoli_halving` | `{propext}` |
   | 5 | `KickmixUnfolded` | `nc_w13_01a_missing_cz_passes_all_bitstring_and_ancilla_checks` | `∅` |
   | 6 | `KickmixUnfolded` | `nc_w13_01a_missing_cz_corrupts_high_control_trajectories` | `∅` |
   | 7 | `KickmixUnfolded` | `delayed_hmr_merged_phaseup4_restores_exact_phase` | `∅` |
   | 8 | `KickmixUnfolded` | `delayed_hmr_merged_phaseup4_universal` | `∅` |
   | 9 | `KickmixUnfolded` | `selectSwap_L64_w4_optimal_compression` | `∅` |
   | 10 | `KickmixUnfolded` | `nc_w13_01b_rare_carry_bug_passes_below_65535_yet_refuted` | `{propext, Quot.sound}` |
   | 11 | `KickmixUnfolded` | `unfolded19_all_stabilizers_low_weight_2_or_4` | `{propext}` |
   | 12 | `KickmixUnfolded` | `unfolded19_five_logical_z_commute_all_14_x_checks` | `{propext, Quot.sound}` |
   | 13 | `KickmixUnfolded` | `unfolded19_red_rotations_implement_15_distinct_logical_signatures` | `{propext, Quot.sound}` |
   | 14 | `KickmixUnfolded` | `unfolded19_detects_all_weight1_and_weight2_red_faults` | `{propext, Quot.sound}` |
   | 15 | `KickmixUnfolded` | `unfolded19_exact_weight3_count_35_and_53q_footprint` | `{propext}` |
   | 16 | `KickmixUnfolded` | `unfolded_modest_bias_eta80_cubic_bitflip_suppression` | `{propext, Quot.sound}` |
   | 17 | `CAWaferSlidingWindow` | `ca_table_ii_family_dimensions` | `∅` |
   | 18 | `CAWaferSlidingWindow` | `bool_xor_pointed_cancel` | `∅` |
   | 19 | `CAWaferSlidingWindow` | `bool_xor_pointed_solve` | `{propext}` |
   | 20 | `CAWaferSlidingWindow` | `ca_encode_satisfies_all_pointed_checks` | `∅` |
   | 21 | `CAWaferSlidingWindow` | `ca_codeword_uniquely_determined_by_bottom_two_rows` | `{propext, Quot.sound}` |
   | 22 | `CAWaferSlidingWindow` | `ca_weight1_bottom_x_canonical_duality` | `∅` |
   | 23 | `CAWaferSlidingWindow` | `caFractal16_min_distance_and_fractal_growth` | `∅` |
   | 24 | `CAWaferSlidingWindow` | `super_stabilizer_annihilates_dead_qubit` | `∅` |
   | 25 | `CAWaferSlidingWindow` | `foldl_xor_merge_aux` | `∅` |
   | 26 | `CAWaferSlidingWindow` | `super_stabilizer_preserves_all_valid_codewords` | `∅` |
   | 27 | `CAWaferSlidingWindow` | `wafer_detour_super_stabilizer_blocks_weight1_vs_nc_w13_02a` | `∅` |
   | 28 | `CAWaferSlidingWindow` | `sliding_window_commit_fold_exact_syndrome_equiv` | `∅` |
   | 29 | `CAWaferSlidingWindow` | `nc_w13_02b_omitting_boundary_fold_leaves_ghost_syndrome` | `∅` |
   | 30 | `CAWaferSlidingWindow` | `code3_two_tier_fpga_nvqlink_breaks_1us_cliff` | `{propext}` |
   | 31 | `CAWaferSlidingWindow` | `code3_single_tier_p15e3_accumulates_terhal_backlog` | `{propext}` |

   Bilan : **`19 / 31` théorèmes à ensemble d'axiomes vide `∅`**, **`6 / 31` dépendant uniquement de `{propext}`**, **`6 / 31` dépendant uniquement de `{propext, Quot.sound}`**, et **`0 / 31` dépendant de `Classical.choice`** (`⊆ {propext, Quot.sound}`).

3. **Sondes de mutation sémantiques contrefactuelles (`7 / 7` rejetées à `100 %` par `lake env lean`, `returncode = 1`) :**
   - `M1_missing_cz_claims_phase_equiv` (omission de `CondCZ` dans `buggyHmrNoCzGadget` en prétendant `sameQuantumWiresAndPhase = true`) : `returncode = 1` (`Tactic decide proved that the proposition ... is false`).
   - `M2_unfolded19_claims_34_weight3_faults` (`countUnfoldedWeight3Undetected = 34` au lieu de `35`) : `returncode = 1` (`Tactic decide proved that the proposition ... is false`).
   - `M3_caFractal16_claims_distance_9` (`∀ k : Fin 16, k.val ≠ 0 → 9 ≤ weightCaFractal16 k` au lieu de `8`) : `returncode = 1` (`Tactic decide proved that the proposition ... is false`).
   - `M4_omitted_boundary_fold_claims_no_ghost_syndrome` (`rawBoundarySyndrome (fun _ => true) (fun _ => false) 0 = false` sans repli du bord engagé) : `returncode = 1` (`Tactic decide proved that the proposition ... is false`).
   - `M5_or_merge_dead_qubit_claims_annihilation` (fusion `||` au lieu de `xor` sur deux parités incidentes au qubit mort `0` en prétendant `= false`) : `returncode = 1` (`Tactic decide proved that the proposition ... is false`).
   - `M6_single_tier_code3_p15e3_claims_under_1us` (`1 * 13800 < 1 * (12 * 1000)` en prétendant que le décodage simple étage de `code3` à `p = 1.5e-3` respecte le budget `< 1.0 µs/tour`) : `returncode = 1` (`Tactic decide proved that the proposition ... is false`).
   - `M7_naive_check_drop_claims_blocks_weight1` (`∀ mask : Fin 128, mask.val ≠ 0 → satisfiesNaiveDrop7 mask = true → 2 ≤ wafer7Weight mask`) : `returncode = 1` (`Tactic decide proved that the proposition ... is false`).

---

## 3. Point 3A & 3C — Vérification Mathématique par Second Chemin des Solveurs 1 (`Q2-24`) et 3 (`Q2-25`) (`python -I`, `0` Import Producteur)

### 3.1 Intégrité SHA-256 Canonique des `4` Rapports JSON Wave 13 (Passe 1 & Contre-Audit Passe 2)
Chaque fichier JSON a été désérialisé, purgé de la clé `"artifact_sha256"`, re-sérialisé canoniquement (`sort_keys=True, separators=(",", ":")`) et haché par SHA-256 :
- [`out_kickmix_kaggle_e2e_report.json`](../solvers/kickmix_kaggle_benchmarks/out_kickmix_kaggle_e2e_report.json) : `4bf360a92f4e517a107d2ac974af60e55acb3131b1d420883f0944ec820118d2` (`MATCH = True`, identique Passe 1 & Passe 2),
- [`out_w13_ca_ldpccat_nvqlink_stream.json`](../solvers/astrolabe_qec/out_w13_ca_ldpccat_nvqlink_stream.json) :
  - *Passe 1 (avant remédiation `FINDING-W13-CA-01`) :* `f3d055b1f9dafe21f66a1310985be60a54a30c866af74b59dc67d2edb4ce6680` (`MATCH = True`),
  - *Passe 2 (après remédiation exhaustive $2^k - 1$ & motifs $3 \times 3$ stricts) :* **`e77aa96bfd91eadc347f168e883b6ccb079c7c7889415aa7f94b25c74cab6b98`** (`MATCH = True`, `mtime = 1797528272 > 1797523736`),
- [`out_eth25_wigner_tomography_e2e.json`](../solvers/alice_bob_sdk_tutorials/out_eth25_wigner_tomography_e2e.json) : `75722dbbede3ebc6d5d7b0a836ceff831e1393a5b15ff8fd3be897e50e49be28` (`MATCH = True`, bit-à-bit inchangé Passe 1 & Passe 2),
- [`out_alice_bob_60s_demo_receipt.json`](../examples/alice_bob_60s_demo/out_alice_bob_60s_demo_receipt.json) :
  - *Passe 1 :* `79f7519543bc8ed8a4d1d30668f4fbee624d047be29e85201bc17bd358e19d25` (`MATCH = True`),
  - *Passe 2 (régénéré avec énumération $2^{26}-1$, `total_elapsed_seconds = 57.118 s < 60.0 s`) :* **`6f4cd495de66dc4f89acf7f2c8fa69148b14c2c7b5fed49d6300c0eb83893d7e`** (`MATCH = True`, `mtime = 1797528348 > 1797523736`).

### 3.2 Solveur 1 (`Q2-24`) : Gadget de Gidney `8D / 16D` & Distillation Planaire Dépliée `19q / 53q`
1. **Unitaire complexe exacte `8D` (`3` qubits `c0, c1, anc`) et canal CPTP de Kraus `16D` (`4` qubits `q0, q1, q2, q3`) :**
   - Pour tout $k \in \{0,\dots,7\}$ ($T^k = \mathrm{diag}(1, e^{i\pi k/4})$) et les deux issues de mesure $m \in \{0, 1\}$ (probabilité de Born exactement $0.5$ à $< 10^{-15}$ près), l'écart normé $\lVert \psi_{\mathrm{Gidney}}(m) - \psi_{\mathrm{rev}}\rVert_2$ entre `CCX → (CX) → T^k → H_anc → M_Z(m) → Reset → CondCZ` et `CCX → (CX) → T^k → CCX` vaut au maximum **`1.570e-16`** en `8D` sur les `4` états de base et **`2.712e-16`** en `16D` sur `200` superpositions complexes aléatoires (`25` états $\times$ `8` phases $T^k$). La distance trace CPTP $\frac{1}{2}\lVert \sum_m K_m \rho K_m^\dagger - U_{\mathrm{rev}}\rho U_{\mathrm{rev}}^\dagger \rVert_1$ est bornée par **`2.083e-16`**.
   - **Contrôle négatif `NC-W13-01a` (omission de `CondCZ` pour $T^4 = Z$) :** sur l'entrée $|11\rangle$, l'issue $m = 1$ (probabilité $50\,\%$) subit une inversion de phase $-1$ (`1 / 2 = 50.0 %` d'échec de phase sur $|11\rangle$, soit `1 / 8` des trajectoires `3q` `(c0, c1, m)` et `2 / 16` des trajectoires `4q` `KMState4`, en accord exact avec `countMissingCzPhaseFailures = 2`). Sur la superposition uniforme $|++\rangle|0\rangle$, la distribution classique de sortie et la propreté de l'ancilla coïncident à `5.55e-17` et `0.00e+00`, mais la fidélité d'Uhlmann chute à **`0.6250`**.
   - **Contrôle négatif `NC-W13-01b` :** probabilité analytique d'évasion sur `128` tirs indépendants égale à $(4079 / 4080)^{128} = 0.969111$ (empirique `200` sels : `0.9700`), et $(65535 / 65536)^{128} = 0.998049$.
   - **Décodeur DQI `[15, 11, 3]` sur $\mathbb{F}_{2^4} = \mathbb{F}_2[x]/(x^4 + x + 1)$ :** noyau exact de cardinal $2^{11} = 2\,048$ et de distance minimale $d = 3$.
2. **Code planaire 2D *Unfolded Distillation* à `19` qubits de données (`arXiv:2507.12511`) :**
   - Matrice de parité $H_X \in \mathbb{F}_2^{14 \times 19}$ reconstruite indépendamment : poids des `14` lignes égaux à `[4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 2, 2, 2, 2]`, $\mathrm{rank}_{\mathbb{F}_2}(H_X) = 14$, dimension logique $k = 19 - 14 = 5$, $\mathrm{rank}_{\mathbb{F}_2}(Z_L) = 5$, $\mathrm{rank}_{\mathbb{F}_2}([H_X ; Z_L]) = 19$ et $Z_L H_X^\top \equiv 0 \pmod 2$.
   - Énumération exhaustive des $2^{15} = 32\,768$ erreurs de phase/rotation sur les `15` qubits rouges : énumérateur des poids non détectés égal à `[1, 0, 0, 35, 105, 168, 280, 435, 435, 280, 168, 105, 35, 0, 0, 1]` (**`0` de poids `1`**, **`0` de poids `2`**, **exactement `35` de poids `3`**, chacune inversant la parité du qubit logique cible `0`), terme cubique analytique $35 \times (10^{-3})^3 / (1 - 15 \times 10^{-3}) = 3.553299 \times 10^{-8}$.
   - Rapport exact de volume espace-temps pour `66` portes de Toffoli en `fractions.Fraction` :
     $$\frac{3856 \times 66 \times 4 \times 66}{53 \times \frac{11}{2} \times 4 \times 66} = \frac{67\,186\,944}{76\,956} = \frac{46\,272}{53} \approx 873.056604\times \quad (\text{arrondi : } 873.06\times).$$

### 3.3 Solveur 3 (`Q2-25`) : 3e Solveur Indépendant `scipy.sparse.linalg.expm_multiply` (`6400 × 6400`) & Spectraplexe KKT
1. **Intégration directe par exponentielle matricielle creuse du superopérateur de Lindblad `80D` (`N_a = 16, N_b = 5`) :**
   - Pour $H = g_2^* a^{\dagger 2} b + g_2 a^2 b^\dagger + \varepsilon_d^* b + \varepsilon_d b^\dagger$ et $L = \sqrt{\kappa_b}\, b$ ($g_2 = 1.0, \varepsilon_d = -4.0, \kappa_b = 10.0, T = 4.0$), le superopérateur vectorisé $\mathcal{L} \in \mathbb{C}^{6400 \times 6400}$ (`nnz = 48 640`) a été construit via `scipy.sparse.kron` et intégré par `scipy.sparse.linalg.expm_multiply(4.0 * L_super, rho0_vec)` (algorithme d'Al-Mohy & Higham, indépendant des intégrateurs ODE `Tsit5` de `Dynamiqs` et `ZVODE` de `QuTiP`) :
     - Distance trace `scipy.expm_multiply` vs `Dynamiqs 0.3.7` : **`3.089e-11`** (`< 1e-8`),
     - Distance trace `scipy.expm_multiply` vs `QuTiP 5.3.1` : **`1.154e-11`** (`< 1e-8`),
     - Distance trace `Dynamiqs 0.3.7` vs `QuTiP 5.3.1` : **`2.980e-11`** (`< 1e-8`),
     - Nombre moyen de photons $\langle a^\dagger a \rangle = \mathbf{3.972008}$ et parité paire $\langle (-1)^{a^\dagger a} \rangle = \mathbf{1.000000}$ (concordance à `6` décimales avec le rapport JSON).
2. **Optimalité KKT de la projection de Smolin–Duchi sur le spectraplexe :**
   - Testée sur `500` matrices hermitiennes aléatoires $16 \times 16$ non-PSD de trace `1.8` : résidu KKT maximal ($\lvert \sum_i p_i - 1 \rvert$, $\max(-p_i)$, $\max(-\mu_i)$, $\max \lvert \mu_i p_i \rvert$ avec $\mu_i = p_i - w_i + \theta$) égal à **`1.332e-15`**, et norme de Frobenius $\lVert H - \rho_{\mathrm{Smolin}} \rVert_F < \lVert H - \rho_{\mathrm{clip/div}} \rVert_F$ strictement meilleure sur **`500 / 500` cas**.

---

## 4. Point 3B — Diagnostic du Défaut Bloquant sur le Solveur 2 (`Q4-17` : Troncature `w_seed ≤ 4` dans `sliding_window_ca_ldpccat_nvqlink.py`)

### 4.1 Parties Validées du Solveur 2
- **`code1_20_10_5` (`4 × 5`) :** `10` stabilisateurs de poids `4`, $\mathrm{rank}_{\mathbb{F}_2}(H_1) = 10$, $k = 10$, distance minimale vérifiée exhaustivement sur les $2^{10} - 1 = 1\,023$ mots non nuls égale à **`d = 5`** (`[20, 10, 5]` exact).
- **Détours `Beryllium` sur les qubits morts `(19, 44)` (`76` qubits vivants sur `H_3`) :**
  - Fusion XOR en super-stabilisateurs : `50` parités actives (`0` support sur les colonnes `19` et `44`), $\mathrm{rank}_{\mathbb{F}_2} = 50$, $k = 26$, poids maximal de parité `6`, **`0` faute non détectée de poids `1`, `0` de poids `2` et `0` de poids `3`**.
  - Contrôle négatif `NC-W13-02a` (abandon naïf des parités incidentes) : `45` parités actives, $\mathrm{rank}_{\mathbb{F}_2} = 45$, $k = 31$ (`5` qubits de jauge parasites non protégés), **`2` fautes non détectées de poids `1` et `2` fautes non détectées de poids `2`**.

### 4.2 Preuve Mathématique de la Divergence Bloquant `Q4-17` (Critère d'Arrêt #3)
Dans [`solvers/astrolabe_qec/sliding_window_ca_ldpccat_nvqlink.py`](../solvers/astrolabe_qec/sliding_window_ca_ldpccat_nvqlink.py) (lignes `152–180`), la fonction `exact_quasi_cyclic_ca_distance(g_mat, width)` effectue l'énumération complète $2^k - 1$ uniquement pour `k <= 14`, mais pour `k in {22, 26}` **restreint son exploration aux combinaisons d'au plus `4` lignes de `G_mat`** (poids de graine $1 \le w_{\mathrm{seed}} \le 4$ sur les deux lignes basses `r = 0, 1`). Or un code à automate cellulaire pointé vers le haut peut admettre des mots de code en cône inversé : une épine dorsale de poids `1` sur les lignes hautes qui s'évase en poids `5` ou `6` sur les deux lignes basses.

L'énumération vectorisée exhaustive en `uint64` sur **100 % de $\ker_{\mathbb{F}_2}(H) \setminus \{0\}$** établit :

1. **`CA_CODE_SPECS["code2_55_22_9"]` (`5 × 11`, `2^{22} - 1 = 4 194 303` mots de code vérifiés en `0.13 s`) :**
   - Distance revendiquée par le producteur : `d = 9` (`"matches_published_table_ii": true`).
   - **Distance minimale exacte réelle : `d = 8` (`[55, 22, 8]`, `k d / n = 3.200 < 3.600`)**, atteinte dès le poids de graine $w_{\mathrm{seed}} = 5$ par le mot de code non nul $c^{(2)} \in \ker_{\mathbb{F}_2}(H_2)$ suivant ($H_2 c^{(2)} \equiv 0 \pmod 2$ sur les `33` parités) :
     ```text
     Ligne r=0 (poids 2) : [0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1]
     Ligne r=1 (poids 3) : [1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0]
     Ligne r=2 (poids 1) : [0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0]
     Ligne r=3 (poids 1) : [0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0]
     Ligne r=4 (poids 1) : [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
     Poids total de Hamming = 2 + 3 + 1 + 1 + 1 = 8.
     ```

2. **`CA_CODE_SPECS["code3_78_26_12"]` (`6 × 13`, `2^{26} - 1 = 67 108 863` mots de code vérifiés en `1.93 s`) :**
   - Distance revendiquée par le producteur : `d = 12` (`"matches_published_table_ii": true`).
   - **Distance minimale exacte réelle : `d = 10` (`[78, 26, 10]`, `k d / n = 3.333 < 4.000`)**, atteinte au poids de graine $w_{\mathrm{seed}} = 6$ par le mot de code non nul $c^{(3)} \in \ker_{\mathbb{F}_2}(H_3)$ suivant ($H_3 c^{(3)} \equiv 0 \pmod 2$ sur les `52` parités) :
     ```text
     Ligne r=0 (poids 5) : [0, 0, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0]
     Ligne r=1 (poids 1) : [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
     Ligne r=2 (poids 1) : [0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
     Ligne r=3 (poids 1) : [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
     Ligne r=4 (poids 1) : [0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
     Ligne r=5 (poids 1) : [0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
     Poids total de Hamming = 5 + 1 + 1 + 1 + 1 + 1 = 10.
     ```

### 4.3 Remédiation Constructive Vérifiée sur $2^k - 1$ pour le Producteur
1. Remplacer la troncature à $w_{\mathrm{seed}} \le 4$ de `exact_quasi_cyclic_ca_distance` par une énumération vectorisée exhaustive en `uint64` + table popcount 16 bits sur la totalité des $2^k - 1$ mots de code ($\sim 0.13\text{ s}$ pour $k = 22$, $\sim 1.9\text{ s}$ pour $k = 26$, ou divisé par $L$ en quotientant les orbites cycliques non nulles).
2. Utiliser des motifs `3 × 3` stricts (`dc ∈ {-1, 0, 1}`) de poids `4` pointés dont la distance minimale exacte sur **tous** les $2^k - 1$ mots de code a été vérifiée par `T1-Verifier` :
   - Pour **`code2 [55, 22, 9]`** (`5 × 11`, $d_{\text{exhaustif } 2^{22}-1} = 9$) :
     `row_shapes = (((0, -1), (0, 1), (1, -1)), ((0, -1), (0, 1), (1, -1)), ((0, 1), (1, -1), (1, 1)))`
   - Pour **`code3 [78, 26, 12]`** (`6 × 13`, $d_{\text{exhaustif } 2^{26}-1} = 12$) :
     `row_shapes = (((0, -1), (0, 1), (1, -1)), ((0, -1), (0, 1), (1, -1)), ((0, 1), (1, -1), (1, 1)), ((1, -1), (1, 0), (1, 1)))`
3. Régénérer [`out_w13_ca_ldpccat_nvqlink_stream.json`](../solvers/astrolabe_qec/out_w13_ca_ldpccat_nvqlink_stream.json) et [`out_alice_bob_60s_demo_receipt.json`](../examples/alice_bob_60s_demo/out_alice_bob_60s_demo_receipt.json) après consignation de la leçon méthodologique dans [`LL.md`](../LL.md) (Règle 6). *(Note : le module Lean [`CellularAutomatonWaferAndSlidingWindow.lean`](../lean/CatCircuits/CellularAutomatonWaferAndSlidingWindow.lean) ne contient aucune hypothèse erronée et n'a pas besoin d'être modifié.)*

---

## 5. Point 4 — Rejeu Indépendant du 6e Shard Scellé (`wave13_complex_kaggle_and_ab_e2e_2turn_cpu.jsonl`, `88` Triplets)

1. **Intégrité SHA-256 de l'ensemble des `6` shards (`88` triplets vérifiés) :**
   - `q1_cpu_bootstrap_shard.jsonl` : `32` triplets, SHA-256 `1a9b28e71d3406b0...` (`MATCH = True`),
   - `wave3_qc1_qc2_expansion_2turn_cpu.jsonl` : `8` triplets, SHA-256 `a2db409cc165271c...` (`MATCH = True`),
   - `wave4_qc4_frustration_2turn_cpu.jsonl` : `8` triplets, SHA-256 `88890cc49e9108df...` (`MATCH = True`),
   - `wave10_alice_bob_sdk_examples_2turn_cpu.jsonl` : `12` triplets, SHA-256 `b7fbc1be0f76e777...` (`MATCH = True`),
   - `wave12_lean4_quantum_constructive_2turn_cpu.jsonl` : `16` triplets, SHA-256 `28aac121bd959939...` (`MATCH = True`),
   - `wave13_complex_kaggle_and_ab_e2e_2turn_cpu.jsonl` : `12` triplets (`8` Python + `4` Lean 4), SHA-256 `ada71dadbe66b6afac8540c19f1a2babe2a6e94a49179a4b65deb02532db2555` (`MATCH = True`).
   - Total exact : **`88` triplets** (`32 + 8 + 8 + 12 + 16 + 12 = 88`), cohérent avec [`out_t4_overnight_smoke_receipt.json`](../solvers/quantumlm_loop/out_t4_overnight_smoke_receipt.json).

2. **Rejeu isolé des `12` tâches Wave 13 (`36` sous-processus `python -I` et `/home/antigravity/.elan/bin/lean`) :**
   - **`8` tâches Python $\times$ `3` variantes (`24` exécutions `python -I`) :** `8 / 8` rejets francs de `rejected_turn1_code` (`returncode != 0`), `8 / 8` validations de `chosen_code` (`returncode = 0`) et `8 / 8` validations de `view_a_prime_code` (`returncode = 0`). *(La tâche #5 `w13_ca_ldpccat_pointed_upward_encoder_r3` teste l'encodeur ascendant général pour tout motif pointé et est mathématiquement saine.)*
   - **`4` tâches Lean 4 constructives $\times$ `3` variantes (`12` exécutions au noyau `lean` `v4.34.1` avec `#print axioms`) :** `4 / 4` rejets francs de `rejected_turn1_code`, `4 / 4` validations de `chosen_code` et `4 / 4` validations de `view_a_prime_code`, **`0` `Classical.choice`**, chaque théorème requis ayant un ensemble d'axiomes vide `∅` (`delayed_hmr_phaseup2_equiv: []`, `selectSwap_femoco64x6_lam4_beats_naive: []`, `super_chkN_clears_dead_qubit: []`, `super_chkN_preserves_codeword_kernel: []`, `sliding_window_fold_exact_cancel: []`, `unfolded_boundary_ghost_syndrome: []`).

3. **Recalcul exact en `fractions.Fraction` des AUROC de longueur Mann–Whitney U & disjonction `difflib < 0.85` :**
   - `AUROC(char_length)` : **`15 / 32 = 0.468750`** (reçu : `0.46875`, dans `[0.42, 0.58]`),
   - `AUROC(line_count)` : **`49 / 96 = 0.510417`** (reçu : `0.510417`, dans `[0.42, 0.58]`),
   - `AUROC(token_count)` : **`145 / 288 = 0.503472`** (reçu : `0.503472`, dans `[0.42, 0.58]`),
   - Similarité maximale `difflib` : `0.3285` contre `amendment_q1_tasks.json` (y compris `validation` / `test_ext`), `0.2436` contre `ood_w5_tasks.json`, `0.2857` contre les `5` shards antérieurs, `0.2909` en interne, soit un maximum global de **`0.3285 < 0.85`**.

---

## 6. Contre-Audit Indépendant de Passe 2 — Vérification Exhaustive $2^k - 1$ de la Remédiation de `FINDING-W13-CA-01`, Détours Wafer `Beryllium` `[76, 26, 10]`, Flux Continu `1 008` Cycles `OPX1000 / NVQLink` & Démonstrateur `< 60 s` (`/tmp/qc_w13_pass2`, `python -I`, `0` Import Producteur)

### 6.1 Non-Régression sur l'Ensemble des Artefacts Validés en Passe 1 & Consignation dans `LL.md`
1. **Immuabilité Git contre `prereg/qc-w13` (`b5cdcde4824e8c4d2a5920fe073953ce5d25974a`, epoch `1797523736`) :**
   - `git diff prereg/qc-w13` demeure égal à **`0` octet** sur [`prereg/QC-W13-COMPLEX-E2E.json`](../prereg/QC-W13-COMPLEX-E2E.json), sur chacun des `13` modules `lean/CatCircuits/*.lean` préexistants, sur les `5` shards scellés antérieurs (et leurs reçus `.sha256.json`) ainsi que sur `amendment_q1_tasks.json` et `ood_w5_tasks.json`.
   - Horodatages et empreintes bit-à-bit inchangés depuis la Passe 1 sur [`lean/CatCircuits.lean`](../lean/CatCircuits.lean) (`mtime = 1797523972`), [`KickmixAndUnfoldedDistillation.lean`](../lean/CatCircuits/KickmixAndUnfoldedDistillation.lean) (`1797524224`), [`CellularAutomatonWaferAndSlidingWindow.lean`](../lean/CatCircuits/CellularAutomatonWaferAndSlidingWindow.lean) (`1797524280`), [`lean/docs/statement_lock.json`](../lean/docs/statement_lock.json) (`1797524285`, `13` modules, `623` déclarations verrouillées, `0` mutation sur les `548` empreintes antérieures), [`out_eth25_wigner_tomography_e2e.json`](../solvers/alice_bob_sdk_tutorials/out_eth25_wigner_tomography_e2e.json) (`1797525677`, SHA-256 `75722dbbede3ebc6d5d7b0a836ceff831e1393a5b15ff8fd3be897e50e49be28`), [`wave13_complex_kaggle_and_ab_e2e_2turn_cpu.jsonl`](../solvers/quantumlm_loop/shards/wave13_complex_kaggle_and_ab_e2e_2turn_cpu.jsonl) (`1797526153`, SHA-256 `ada71dadbe66b6afac8540c19f1a2babe2a6e94a49179a4b65deb02532db2555`, `88` triplets sur `6` shards) et [`out_kickmix_kaggle_e2e_report.json`](../solvers/kickmix_kaggle_benchmarks/out_kickmix_kaggle_e2e_report.json) (SHA-256 canonique exact `4bf360a92f4e517a107d2ac974af60e55acb3131b1d420883f0944ec820118d2`).
   - Rejeu complet des portes du noyau Lean `v4.34.1` en Passe 2 : `lake --dir lean build` (`18 jobs`, `exit code = 0`), `sorry_grep.py lean` propre, `statement_lock.py --check` (`OK` sur les `13` modules verrouillés), et `axiom_audit.py CatCircuits` (**`409 theorems audited, 0 failing`**).
2. **Consignation méthodologique transparente (Règle 6) :**
   - `FINDING-W13-CA-01` est consigné explicitement dans [`LL.md`](../LL.md) sous `### LL-29` (point 2), documentant l'interception des mots de code en cône inversé à $w_{\mathrm{seed}} \ge 5$ sur les anciens motifs `dc = ±2` et le passage à l'énumération exhaustive 128 bits sur $2^k - 1$.

### 6.2 Extraction AST Sans Import & Énumération Exhaustive $2^k - 1$ sur $\ker_{\mathbb{F}_2}(H) \setminus \{0\}$ (`code1`, `code2`, `code3`)
1. **Audit structurel par `ast.parse` + `ast.literal_eval` (`0` import de code producteur) :**
   - Inspection de `exact_quasi_cyclic_ca_distance` dans [`sliding_window_ca_ldpccat_nvqlink.py`](../solvers/astrolabe_qec/sliding_window_ca_ldpccat_nvqlink.py) (lignes `154–220`) : toute branche de troncature (`combinations`, `k <= 14`, `w_seed <= 4`) a été supprimée au profit d'une table XOR bit-packée sur `128` bits (`lo64, hi64`) balayant la totalité des $2^k - 1$ mots non nuls.
   - Extraction AST de `CA_CODE_SPECS` : chaque ligne de `row_shapes` pour `code1`, `code2` et `code3` comporte `3` décalages distincts $(dr, dc)$ avec $dr \in \{0, 1\}$ (strictement sous le sommet pointé $(2, 0)$) et **`dc ∈ {-1, 0, 1}`** (voisinage local strict $3 \times 3$, poids de Hamming exact `4` sur chaque ligne).
2. **Reconstruction indépendante par forme échelonnée réduite `RREF` sur $\mathbb{F}_2$ et énumération 128 bits à `8` tranches de `16` bits (`15 + (k - 15)`) sur 100 % de $\ker_{\mathbb{F}_2}(H_i) \setminus \{0\}$ :**
   - Sans utiliser l'encodeur ascendant `G_mat` du producteur, les matrices de parité $H_1 \in \mathbb{F}_2^{10 \times 20}$, $H_2 \in \mathbb{F}_2^{33 \times 55}$ et $H_3 \in \mathbb{F}_2^{52 \times 78}$ ont été construites directement depuis les équations de stabilisateurs, réduites par élimination de Gauss–Jordan complète de gauche à droite (`RREF`), puis leurs bases du noyau droit $B_i \in \mathbb{F}_2^{k_i \times n_i}$ ($H_i B_i^\top \equiv 0 \pmod 2$) ont été énumérées intégralement :

   | Code | Grille $H \times L$ | Rang $\mathrm{rank}_{\mathbb{F}_2}(H)$ | Dimension $k = n - \mathrm{rank}$ | Mots non nuls énumérés ($2^k - 1$) | Spectre bas $[A_1, \dots, A_d]$ | Distance minimale exacte $d$ | Multiplicité $A_d$ | $k d / n$ | Temps CPU |
   |---|---|---|---|---|---|---|---|---|---|
   | `code1_20_10_5` | $4 \times 5$ (`n = 20`) | `10` (`10` parités wt `4`) | `10` | **`1 023` / `1 023` (`100 %`)** | $A_1=\dots=A_4=0, A_5=26$ | **`5`** (`[20, 10, 5]`) | `26` (`A_6=50, A_7=50`) | **`2.500`** | `0.001 s` |
   | `code2_55_22_9` | $5 \times 11$ (`n = 55`) | `33` (`33` parités wt `4`) | `22` | **`4 194 303` / `4 194 303` (`100 %`)** | $A_1=\dots=A_8=0, A_9=77$ | **`9`** (`[55, 22, 9]`) | `77` (`A_{10}=77, A_{11}=78`) | **`3.600`** | `0.226 s` |
   | `code3_78_26_12` | $6 \times 13$ (`n = 78`) | `52` (`52` parités wt `4`) | `26` | **`67 108 863` / `67 108 863` (`100 %`)** | $A_1=\dots=A_{11}=0, A_{12}=26$ | **`12`** (`[78, 26, 12]`) | `26` (`A_{13}=27, A_{14}=52`) | **`4.000`** | `2.621 s` |

   - Témoins explicites de poids minimal vérifiés ($H_i c^\star \equiv 0 \pmod 2$) : colonnes `[0, 1, 2, 3, 4]` (poids `5`) pour `code1`, `[2, 3, 4, 15, 23, 24, 26, 35, 44]` (poids `9`) pour `code2`, et `[3, 4, 5, 18, 28, 29, 31, 42, 53, 65, 66, 67]` (poids `12`) pour `code3`. Concordance exacte avec [`out_w13_ca_ldpccat_nvqlink_stream.json`](../solvers/astrolabe_qec/out_w13_ca_ldpccat_nvqlink_stream.json) (`SHA-256: e77aa96bfd91eadc347f168e883b6ccb079c7c7889415aa7f94b25c74cab6b98`).

### 6.3 Vérification Indépendante des Détours Wafer `Beryllium` sur `dead_qubits = (31, 57)` (`[76, 26, 10]` Exact vs `NC-W13-02a`)
Sur la grille $6 \times 13$ de `code3 [78, 26, 12]`, les deux qubits de chat intérieurs morts `31 = (2, 5)` et `57 = (4, 5)` laissent `76` qubits physiques vivants et touchent deux ensembles disjoints de parités dans $H_3$ :
- Parités incidentes à `31 = (2, 5)` (`3` parités) : lignes `5 = (0, 5)`, `19 = (1, 6)` et `30 = (2, 4)`.
- Parités incidentes à `57 = (4, 5)` (`4` parités) : lignes `31 = (2, 5)`, `43 = (3, 4)`, `44 = (3, 5)` et `45 = (3, 6)`.

1. **Fusion XOR en super-stabilisateurs (`super_stabilizer_detour`) :**
   - L'élimination par pivot XOR annule intégralement le support sur les colonnes `31` et `57` en ne retirant que `2` pivots, conservant **`50` parités actives** (`45` parités de poids `4` et `5` super-stabilisateurs locaux de poids `6`, soit **`max_check_weight = 6`**), de rang $\mathrm{rank}_{\mathbb{F}_2}(H_{\mathrm{super}}) = 50$ et de dimension logique préservée **$k = 76 - 50 = 26$**.
   - **Résultat additionnel du second chemin `T1-Verifier` :** l'énumération exhaustive de **100 % des $2^{26} - 1 = 67\,108\,863$ mots non nuls** de $\ker_{\mathbb{F}_2}(H_{\mathrm{super}})$ (`2.60 s`) établit que le code super-stabilisateur à 2 qubits morts possède une **distance minimale exacte $d_{\mathrm{super}} = 10$ ($A_{10} = 1$, code `[76, 26, 10]`)**, confirmant **`0` faute non détectée de poids `1` à `9`** (et en particulier `undetected_weight1_faults = 0`, `undetected_weight2_faults = 0`).
   - Décodage Monte-Carlo sur `2 500` blocs bruités à $p_{\mathrm{phase}} = 0.025$ : `block_logical_error_rate = 0.0` (`0 / 2 500`, contre `0.0904 = 226 / 2 500` en abandon naïf, facteur `90 400.0×`). Un second chemin indépendant basé sur une propagation de croyances **Sum-Product exacte (`tanh / arctanh`) + `OSD-0`** sur une nouvelle graine (`seed = 31415926`, `2 500` tirs) obtient également **`0 / 2 500 = 0.00000`** sur $H_{\mathrm{super}}$ contre **`257 / 2 500 = 0.10280`** sur $H_{\mathrm{naive}}$.
2. **Contrôle négatif `NC-W13-02a` (abandon naïf des `7` parités incidentes) :**
   - Retirer les `3 + 4 = 7` parités incidentes laisse **`45` parités actives**, $\mathrm{rank}_{\mathbb{F}_2}(H_{\mathrm{naive}}) = 45$, **$k = 76 - 45 = 31$** (`5` qubits de jauge non protégés).
   - La suppression des trois parités hautes `43 = (3, 4)`, `44 = (3, 5)` et `45 = (3, 6)` (qui pointaient seules vers les sommets `(5, 4)`, `(5, 5)`, `(5, 6)`) orpheline complètement les **`3` qubits de chat du bord supérieur `69 = (5, 4)`, `70 = (5, 5)` et `71 = (5, 6)`** (colonnes identiquement nulles dans $H_{\mathrm{naive}}$, soit **`3` fautes non détectées de poids `1`**), et crée exactement **`4` fautes non détectées de poids `2`** : les `3` paires `(69, 70)`, `(69, 71)`, `(70, 71)` ainsi que la paire dégénérée non triviale **`(56, 68) = ((4, 4), (5, 3))`**. Analytiquement, les `3` qubits orphelins imposent à eux seuls un plancher d'erreur bloc irréductible $1 - (1 - 0.025)^3 = 0.073141 \le 0.0904$.

### 6.4 Vérification par Second Chemin du Flux Continu `1 008` Cycles `code3 [78, 26, 12]` (`p = 1.5e-3`) & du Reçu `< 60 s`
1. **Structure algébrique des matrices détecteurs espace-temps $H_{\mathrm{ST}}(W)$ et portes de flux continu à $p = 1.5 \times 10^{-3}$ (`6` flux $\times$ `84` fenêtres = `504` fenêtres, `1 008` cycles engagés/flux) :**
   - Reconstruction indépendante de $H_{\mathrm{ST}}(12) \in \mathbb{F}_2^{624 \times 1560}$ (`sans lookahead`) et $H_{\mathrm{ST}}(18) \in \mathbb{F}_2^{936 \times 2340}$ (`lookahead d/2 = 6`) : les colonnes d'erreurs de mesure intérieures $\eta_t$ ($0 \le t < W - 1$) sont de poids `2`, tandis que les `52` colonnes du bord droit ouvert $\eta_{W - 1}$ sont de **poids `1`**, expliquant structurellement les erreurs d'attribution frontalières lorsque `lookahead = 0`.
   - Vérification complète des métriques publiées dans [`out_w13_ca_ldpccat_nvqlink_stream.json`](../solvers/astrolabe_qec/out_w13_ca_ldpccat_nvqlink_stream.json) à $p = 1.5 \times 10^{-3}$ :
     - **Simple étage `NVQLink` `d/2` lookahead :** **`1.0790 µs/cycle > 1.0 µs`** (`keeps_pace_1us_clock = false`), backlog Terhal final **`63.63 µs`** (pic `65.179 µs`), `3` fautes de trame à mi-flux, `0` erreur résiduelle finale.
     - **Simple étage `NVQLink` `no_lookahead` :** `0.7665 µs/cycle < 1.0 µs`, mais **`11` fautes de trame de Pauli commises aux frontières de fenêtres** (masquées en fin de flux par $1 \oplus 1 = 0$).
     - **Double étage `Astrolabe-Cat-LLR + FPGA 0-DSP + NVQLink 4-Chain Relay-BP/OSD-0` :** **`0.1899 µs/cycle < 1.0 µs`** (`keeps_pace_1us_clock = true`), **`95.24 %` (`480 / 504`)** de fenêtres résolues directement sur le chemin rapide entier `0-DSP` du FPGA (`120 ns/cycle`), `4.76 %` (`24 / 504`) d'escalades `NVQLink`, **`0.0 µs` de backlog Terhal final**, **`0` faute de trame commise** et **`0` erreur résiduelle**.
     - **Contrôle négatif `NC-W13-02b` (omission du repli de syndrome de bord) :** **`10 205` fautes de trame commises**, `189` erreurs résiduelles et **`6 / 6` échecs logiques de flux**.
   - **Recoupement algorithmique par second chemin indépendant (`Sum-Product tanh/arctanh BP + OSD-0` + échantillonnage hétérodyne direct $y \sim \mathcal{N}(1, \sigma^2)$, graine fraîche `27182818`, `6 × 1 008` cycles à $p = 1.5 \times 10^{-3}$) :** même avec une propagation `Sum-Product` exacte convergeant en moins d'itérations que `Min-Sum`, le mode simple étage `d/2` dépasse l'horloge supraconductrice (**`1.0068 µs/cycle > 1.0 µs`**, backlog Terhal positif `2.19 µs`), le mode sans `lookahead` subit **`10` fenêtres corrompues à mi-flux**, le mode bi-niveau `FPGA 0-DSP + Sum-Product/OSD-0` descend à **`0.1596 µs/cycle < 1.0 µs`** (**`96.03 % = 484 / 504`** de résolutions FPGA, **`0.00 µs` de backlog**, `0 / 6` échec de flux), et `NC-W13-02b` échoue sur **`6 / 6` flux** (`475 / 504` fenêtres corrompues).
2. **Validation du démonstrateur chirurgical `< 60 s` régénéré ([`out_alice_bob_60s_demo_receipt.json`](../examples/alice_bob_60s_demo/out_alice_bob_60s_demo_receipt.json)) & co-simulation RTL `iverilog` :**
   - SHA-256 canonique `6f4cd495de66dc4f89acf7f2c8fa69148b14c2c7b5fed49d6300c0eb83893d7e` vérifié, `total_elapsed_seconds = 57.118 s < 60.0 s` (`28.526 s` Carte A + `15.428 s` Carte B + `13.165 s` Carte C, incluant l'énumération exhaustive $2^{26}-1$), `all_3_surgical_cards_passed = true` et `"all_3_table_ii_ca_ldpccat_codes_exact": true` désormais adossé au balayage `100 %` exhaustif.
   - Rejeu indépendant sous `iverilog -g2012` + `vvp` dans `/tmp/qc_w13_pass2` du pipeline Verilog 2 étages `0-DSP` [`astrolabe_e8_decoder.v`](../solvers/astrolabe_qec/rtl/astrolabe_e8_decoder.v) sur `64` vecteurs dans `[-4092, 4092]^8` (incluant le trou profond `(4, 0^7)` à `distSq = 16`, graine fraîche `99887766`) : **`0 / 64` écart** face au modèle entier de référence.

---

## 7. Hygiène de Nettoyage & État Git (Passe 1 & Contre-Audit Passe 2)

- Les répertoires temporaires `/tmp/qc_w13_verify` (Passe 1) et `/tmp/qc_w13_pass2` (Passe 2) ont été intégralement supprimés via `os.unlink` et `os.rmdir` en Python (`0` appel à `rm -rf`, `0` résidu temporaire).
- Scan lexical automatisé de ce rapport contre le vocabulaire prohibé de [`AGENTS.md`](../AGENTS.md) §2 : **`0` occurrence**.
- Lecture seule stricte respectée sur l'intégralité des fichiers producteurs (`lean/`, `prereg/`, `solvers/`, `examples/`, `scripts/`, `docs/`, `LL.md`, `program/`) ; seul ce rapport d'audit [`verification/QC_W13_COMPLEX_E2E_audit.md`](QC_W13_COMPLEX_E2E_audit.md) a été mis à jour par `T1-Verifier`.

