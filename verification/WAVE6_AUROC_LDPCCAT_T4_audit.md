# Rapport d'Audit Indépendant `T1-Verifier` — Vague 6 (`QC4-P4` / `Q4-12` : Décodeur 2D LDPC-Chat BP Entier Sans Multiplieur + `Astrolabe-Cat-LLR` & AUROC Honnête sur Grille `Felis` $5 \times 8$ ; `QC3-W5-AUROC-T4` / `Q3-08`, `Q3-03`, `Q3-04` : Benchmark OOD 16 Tâches Sans Biais de Longueur, Boucle Fermée `ker(V_0)` & Paquet Éphémère GCP Spot NVIDIA T4 `< 15 $`)

- **Identifiants de pré-enregistrement :**
  - [`prereg/QC4-P4.json`](../prereg/QC4-P4.json) (tag git `prereg/qc4-P4` sur le commit `520a2152c8592c2f40598a7c924e2158812da645`, `2026-12-15 20:28:48 UTC`, epoch `1797366528`)
  - [`prereg/QC3-W5-AUROC-T4.json`](../prereg/QC3-W5-AUROC-T4.json) (tag git `prereg/qc3-W5-auroc-t4` sur le même commit `520a2152c8592c2f40598a7c924e2158812da645`, scellé antérieurement à l'ensemble des fichiers d'implémentation de la Vague 6)
- **Branche auditée :** `wave6/qc4-p4-ldpccat-qc3-honest-auroc-t4-loop`
- **Rôle d'audit :** `T1-Verifier` (Règle 2 de [`AGENTS.md`](../AGENTS.md) : `Producteur ≠ Vérificateur`, lecture seule stricte sur les fichiers producteurs `solvers/`, `prereg/` et `lean/` ; aucune requête externe GitHub/Zenodo ni aucun provisionnement effectif de VM cloud)
- **Scripts de vérification indépendants par troisième chemin (exécutés dans `/tmp/`) :**
  - `/tmp/indep_verify_wave6.py` (Passe 1, sortie archivée `/tmp/indep_verify_wave6_results.json`) et `/tmp/indep_verify_wave6_pass2.py` (Passe 2, sortie archivée `/tmp/indep_verify_wave6_pass2_results.json`), rédigés intégralement à partir de zéro sans recopier [`honest_auroc.py`](../solvers/quantumlm_loop/honest_auroc.py) ni [`ldpccat_2d_bp_astrolabe_felis.py`](../solvers/astrolabe_qec/ldpccat_2d_bp_astrolabe_felis.py).
- **Historique des passes d'audit :**
  - **Passe 1 :** `FAIL` — 100 % des résultats mathématiques, empreintes `SHA-256`, contrôles de non-fuite et fusibles budgétaires `< 12,00 $ << 15 $` validés, mais deux défauts d'exécution interceptés (`FINDING-W6-01` sur `n_test_blocks=160` dans [`test_qc4_p4_ldpccat_2d_bp.py`](../solvers/astrolabe_qec/test_qc4_p4_ldpccat_2d_bp.py) et `FINDING-W6-02` sur les clés JSONL live CUDA de [`train_ker_v0_t4_overnight.py`](../solvers/quantumlm_loop/train_ker_v0_t4_overnight.py), plus `OBS-W6-02`).
  - **Passe 2 (après consignation `LL-21.5` et correctifs producteur) :** **`PASS (proposed tier B / N [Tier X] — awaiting H-TIER)`**.
- **Verdict final :** **`PASS (proposed tier B / N [Tier X] — awaiting H-TIER)`**

---

## 1. Contrôle A — Pré-enregistrement, ordre chronologique Git et immuabilité des artefacts amont (Règles 1 & 5)

1. **Antériorité chronologique stricte des tags `prereg/qc4-P4` et `prereg/qc3-W5-auroc-t4` :**
   - `git rev-parse prereg/qc4-P4` et `git rev-parse prereg/qc3-W5-auroc-t4` pointent tous deux sur `520a2152c8592c2f40598a7c924e2158812da645` (`2026-12-15 20:28:48 UTC`, epoch **`1797366528`**), contenant exclusivement [`prereg/QC4-P4.json`](../prereg/QC4-P4.json) et [`prereg/QC3-W5-AUROC-T4.json`](../prereg/QC3-W5-AUROC-T4.json).
   - Tous les fichiers d'implémentation et rapports de la Vague 6 portent un horodatage strictement postérieur à `1797366528` :
     - [`solvers/quantumlm_loop/honest_auroc.py`](../solvers/quantumlm_loop/honest_auroc.py) : epoch `1797366694` (`20:31:34 UTC`),
     - [`solvers/quantumlm_loop/build_ood_w5_tasks.py`](../solvers/quantumlm_loop/build_ood_w5_tasks.py) : epoch `1797366774` (`20:32:54 UTC`),
     - [`solvers/quantumlm_loop/tasks/ood_w5_tasks.json`](../solvers/quantumlm_loop/tasks/ood_w5_tasks.json) & [`ood_w5_manifest.sha256.json`](../solvers/quantumlm_loop/tasks/ood_w5_manifest.sha256.json) : epoch `1797366784` (`20:33:04 UTC`),
     - [`solvers/quantumlm_loop/jepa_ker_v0_auroc_goal_loop.py`](../solvers/quantumlm_loop/jepa_ker_v0_auroc_goal_loop.py) : epoch `1797367222` (`20:40:22 UTC`) & [`out_qc3_honest_auroc_loop_report.json`](../solvers/quantumlm_loop/out_qc3_honest_auroc_loop_report.json) : epoch `1797367394` (`20:43:14 UTC`),
     - [`solvers/astrolabe_qec/ldpccat_2d_bp_astrolabe_felis.py`](../solvers/astrolabe_qec/ldpccat_2d_bp_astrolabe_felis.py) : epoch `1797367496` (`20:44:56 UTC`) & [`out_qc4_p4_ldpccat_2d_bp_results.json`](../solvers/astrolabe_qec/out_qc4_p4_ldpccat_2d_bp_results.json) : epoch `1797367831` (`20:50:31 UTC`),
     - [`solvers/quantumlm_loop/train_ker_v0_t4_overnight.py`](../solvers/quantumlm_loop/train_ker_v0_t4_overnight.py) & [`run_gcp_spot_t4_overnight_loop.sh`](../solvers/quantumlm_loop/run_gcp_spot_t4_overnight_loop.sh) : epoch `1797367957` (`20:52:37 UTC`),
     - [`solvers/astrolabe_qec/test_qc4_p4_ldpccat_2d_bp.py`](../solvers/astrolabe_qec/test_qc4_p4_ldpccat_2d_bp.py) : epoch `1797368212` (`20:56:52 UTC`).
2. **Immuabilité bit-à-bit des artefacts publiés lors des vagues précédentes (`0` octet modifié) :**
   - `git diff d883543 -- solvers/quantumlm_loop/tasks/amendment_q1_tasks.json solvers/quantumlm_loop/tasks/amendment_q1_manifest.sha256.json solvers/quantumlm_loop/shards/ solvers/frustration_bridge/out_qc_bridge_1_report.json solvers/astrolabe_qec/felis_40cat_gudhi_results.json solvers/astrolabe_qec/axes12_frustration_results.json lean/ | wc -c` retourne exactement **`0` octet** (idem contre `520a215`).
   - Statut Contrôle A : **`CONFORME`**.

---

## 2. Contrôle B — Vérification par Troisième Chemin Force Brute `O(N_+ * N_-)` de l'AUROC Exact & Audit Complet de `ood_w5_tasks.json` (`Q3-08`)

### 2.1 Confrontation du troisième chemin force brute `O(N_+ * N_-)` face à [`honest_auroc.py`](../solvers/quantumlm_loop/honest_auroc.py)

La fonction `third_path_bruteforce_pairwise_auroc` de `/tmp/indep_verify_wave6.py` évalue directement la statistique de Mann-Whitney U par double boucle quadratique $\frac{1}{N_+ N_-} \sum_{p \in \mathcal{P}} \sum_{q \in \mathcal{N}} (\mathbf{1}_{p > q} + \tfrac{1}{2}\mathbf{1}_{p = q})$, chemin algorithmiquement distinct à la fois du tri avec moyennage de rangs $O(N \log N)$ (`auroc_mann_whitney_exact`) et de l'intégration trapézoïdale de la courbe ROC (`auroc_roc_trapezoid_exact`) :

| Cas de test avec ex-aequo massifs (`seed = 2026121599`) | Chemin 3 Force Brute $O(N_+ N_-)$ | Chemin 1 Rangs Moyennés | Chemin 2 Trapèzes ROC | Écart absolu max |
|---|---|---|---|---|
| `all_equal_ties` ($N=8$, plateau unique) | `0.5000000000000000` | `0.5000000000000000` | `0.5000000000000000` | **`0.0`** (`< 1e-13`) |
| `boundary_and_mid_ties` ($N=10$, ex-aequo aux bords et au centre) | `0.7000000000000000` | `0.7000000000000000` | `0.7000000000000000` | **`0.0`** (`< 1e-13`) |
| `quantized_3level_heavy_ties` ($N=120$, 3 niveaux `{-4, 0, +4}`) | `0.5044893378226711` | `0.5044893378226711` | `0.5044893378226711` | **`0.0`** (`< 1e-13`) |
| `quantized_11level_500samples` ($N=500$, entiers `[-5, +5]`) | `0.5268130214087845` | `0.5268130214087845` | `0.5268130214087845` | **`0.0`** (`< 1e-13`) |
| `perfect_separation` / `inverted_separation` | `1.0` / `0.0` | `1.0` / `0.0` | `1.0` / `0.0` | **`0.0`** (`< 1e-13`) |

### 2.2 Re-vérification indépendante du catalogue hors-distribution [`ood_w5_tasks.json`](../solvers/quantumlm_loop/tasks/ood_w5_tasks.json)

1. **Intégrité `SHA-256` et partitionnement déterministe `sha256(task_id) % 4` :**
   - `SHA-256` recalculé de [`ood_w5_tasks.json`](../solvers/quantumlm_loop/tasks/ood_w5_tasks.json) : `a4942dcbb4fd0e955c02314c1ef26ebf049cb92bfbbec4aea6e67f8ccdf63ceb` — concordance exacte avec `catalog_sha256` dans [`ood_w5_manifest.sha256.json`](../solvers/quantumlm_loop/tasks/ood_w5_manifest.sha256.json).
   - Répartition vérifiée tâche par tâche : `{"train": 0, "validation": 8, "test_ext": 8}` (`16` tâches couvrant `felis_cat`, `gudhi_topology`, `stim_biased_qec` et `arb_bridge`, `0` tâche dans `train`).
2. **Rejeu d'exécution réel en sous-processus isolés (`CUDA_VISIBLE_DEVICES=""`) :**
   - **`16 / 16` `reference_code` validés (`returncode == 0`)** et **`16 / 16` `wrong_code` rejetés (`returncode != 0`)** par les moteurs réels Qiskit 2.6 / Stim 1.16 / GUDHI 3.13 / `python-flint` Arb 256 bits.
3. **Absence de raccourci de longueur (`NC-AUROC-01`) vérifiée par le troisième chemin force brute :**
   - Sur les `32` échantillons `(16 reference_code, 16 wrong_code)` de [`ood_w5_tasks.json`](../solvers/quantumlm_loop/tasks/ood_w5_tasks.json) :
     - **`AUROC(len(code))` force brute = `0.501953125`** (`128,5 / 256`, bien centré dans `[0.45, 0.55]`),
     - **`AUROC(line_count)` force brute = `0.505859375`**,
     - **`AUROC(token_count)` force brute = `0.50390625`**.
   - À titre de recoupement avec `LL-21`, le même calcul force brute sur les `32` échantillons bruts `test_ext` de [`amendment_q1_tasks.json`](../solvers/quantumlm_loop/tasks/amendment_q1_tasks.json) donne **`0.99609375`** (`255 / 256`), confirmant l'existence du biais de longueur historique exposé et corrigé par la Vague 6.
4. **Hygiène de non-fuite `difflib.SequenceMatcher` (`< 0.85`, `NC-QC3-05`) :**
   - Similarité maximale brute `code` contre les `64` tâches d'[`amendment_q1_tasks.json`](../solvers/quantumlm_loop/tasks/amendment_q1_tasks.json) : **`0.524194 < 0.85`**.
   - Similarité maximale normalisée en espaces `code` contre [`amendment_q1_tasks.json`](../solvers/quantumlm_loop/tasks/amendment_q1_tasks.json) : **`0.530435 < 0.85`** (`prompt` : `0.327645`, paire la plus proche : `ood5_felis_xbasis_rep3_circuit` vs `q1_qiskit_w3_state_r3`).
   - Similarité maximale contre les `8` tâches historiques tenues à part `HiveMind` : **`0.543641 < 0.85`**.
   - Similarité maximale contre les `16` tâches des shards Vague 3 & Vague 4 : **`0.323810 < 0.85`**.
   - Similarité maximale interne entre paires distinctes de `OOD_W5` : **`0.485612 < 0.85`**.
   - Statut Contrôle B : **`CONFORME`**.

---

## 3. Contrôle C — Audit du Rapport CPU `ker(V_0)` en Boucle Fermée et du Décodeur 2D LDPC-Chat BP Sans Multiplication (`QC4-P4` / `Q4-12`)

### 3.1 Vérification cryptographique `sha256_payload` des rapports JSON

| Artefact JSON | `sha256_payload` recalculé indépendamment | Statut |
|---|---|---|
| [`solvers/quantumlm_loop/out_qc3_honest_auroc_loop_report.json`](../solvers/quantumlm_loop/out_qc3_honest_auroc_loop_report.json) | `372d20e388f5239e260096ec27198a65b6f8ba2c193d41f775e09339ca6b50b8` | **CONFORME** |
| [`solvers/astrolabe_qec/out_qc4_p4_ldpccat_2d_bp_results.json`](../solvers/astrolabe_qec/out_qc4_p4_ldpccat_2d_bp_results.json) | `b356e4c57932b3ac2e54840eb681c96a7438fe5bf12848992cd23301e7d4042b` | **CONFORME** |
| [`solvers/quantumlm_loop/out_t4_overnight_smoke_receipt.json`](../solvers/quantumlm_loop/out_t4_overnight_smoke_receipt.json) | `29267520aa8d9dec6dec9d39f502f3b1ef977589ce4e2b2404c08df7fb10000a` | **CONFORME** |

### 3.2 Audit statique AST (`ast.parse`) et rejeu indépendant en entiers purs du décodeur 2D $H_8 [8,4,4] \otimes \mathrm{Rep}_5 [5,1,5]$ (`QC4-P4`)

1. **Inspection statique de l'arbre syntaxique Python (`ast.parse`) de [`ldpccat_2d_bp_astrolabe_felis.py`](../solvers/astrolabe_qec/ldpccat_2d_bp_astrolabe_felis.py) :**
   - `project_2d_h8_rep5_logical_word` (lignes 236–265) : **`0` `ast.Mult`** (au total), **`0` `ast.Div`**, **`0` `ast.FloorDiv`**, **`0` `ast.MatMult`**, **`0` `ast.Pow`**, **`0` constante ou appel `float`** (opérateurs binaires observés : `{Add, BitAnd, LShift, RShift, Sub}`).
   - `integer_min_sum_bp_decode` (lignes 164–233) : **`0` `ast.Mult` arithmétique**, **`0` `ast.Mult` dans le corps de la boucle d'itérations BP et de vérification de parité** (lignes 189–232), **`0` `ast.Div`**, **`0` `ast.FloorDiv`**, **`0` `ast.MatMult`**, **`0` `ast.Pow`**, **`0` constante ou appel `float`**. L'amortissement $3/4$ est intégralement réalisé par décalage et soustraction `raw_out - (raw_out >> 2)` (ligne 210), et la pré-pondération canal `Astrolabe-Cat-LLR` par `np.left_shift(adc_int, shifts)` (ligne 343).
   - *Observation mineure d'hygiène AST (`OBS-W6-02`, non arithmétique) :* la ligne 184 pré-alloue la liste de messages avant la boucle par `[[0] * len(supp) for supp in checks]`, ce qui introduit un unique nœud `ast.Mult` de répétition de liste Python `ast.List([0]) * len(supp)`. Le remplacer par `[[0 for _ in supp] for supp in checks]` éliminera tout nœud `ast.Mult` même au niveau de l'allocation de conteneurs.
2. **Rejeu indépendant par second chemin en entiers Python purs (`indep_pure_int_minsum_bp` dans `/tmp/indep_verify_wave6.py`, zéro NumPy, zéro `float`) :**
   - Construction indépendante des `60` parités locales (`20` parités lignes $H_8$ de poids 4 + `40` parités colonnes cycliques $\mathrm{Rep}_5$ de poids 2) et confrontation sur `200` vecteurs LLR entiers aléatoires dans $[-124, +124]^{40}$ (`seed = 314159265`) : **`200 / 200` concordances bit-à-bit exactes** sur le vecteur a posteriori à 40 entiers, le compteur `unsat`, le mot logique décodé à 4 bits et la marge entière `top1 - top2`.
   - Rejeu complet des **`3 000` blocs de test tenus à part** (`cal_seed = 2026121521`, `test_seed = 2026121522`) par notre décodeur entier indépendant couplé à notre AUROC force brute $O(N_+ N_-)$ :
     - Erreurs logiques bloc : **`67 / 3 000` (`LER = 0.022333`)** pour `Astrolabe-Cat-LLR Soft Min-Sum BP` contre **`247 / 3 000` (`LER = 0.082333`)** pour `1-Bit Hard Min-Sum BP` (**réduction `3,6866×`**) et `0.145333` en majorité ligne-colonne 1 bit (**réduction `6,5075×`** ; contrôle graphe permuté `NC-QC4-12` dégradé à `0.840333`).
     - AUROC force brute de détection post-décodage d'échec logique résiduel (`3 000` blocs, $N_+ = 67, N_- = 2933$) : **`0.9712840502567286`** (rapporté : `0.971284`, écart `0.0` après arrondi à $10^{-6}$, contre `0.8231167720890943` en 1 bit dur).
     - AUROC force brute de localisation d'erreurs physiques de phase (`16 000` qubits, $N_+ = 3645, N_- = 12355$) : **`0.9981217070001038`** (rapporté : `0.998122`) contre **`0.9867036498554702`** en 1 bit dur (`+0.011418`).

### 3.3 Audit statique de flux de données (`ast.parse`) de [`jepa_ker_v0_auroc_goal_loop.py`](../solvers/quantumlm_loop/jepa_ker_v0_auroc_goal_loop.py)

1. **Isolation stricte `train` / `validation` / `{test_ext, OOD_W5}` :**
   - L'inspection AST complète de `run_closed_loop_auroc_experiment` confirme que :
     - `build_prose_and_length_nullspace_basis_v0` (ligne 735) reçoit uniquement `train_data` (`["train_data"]`).
     - Les deux appels à `fit_ker_v0_model` (lignes 795 et 884) reçoivent uniquement `train_data` (`["train_data", "train_data"]`).
     - À l'intérieur de la boucle de sélection d'itération, de régularisation $L_2$ et de température de Platt `for cfg in loop_configs:` (lignes 791–863), les 3 appels à `predict_probs` reçoivent exclusivement `val_data`, et l'ensemble des identifiants AST du corps de la boucle ne contient **aucune occurrence** de `test_data`, `ood_data`, `test_tasks` ni `ood_w5_all`.
   - Orthogonalité au sous-espace de prose/longueur `V_0` (`rang = 8`) : `||W V_0^T||_2 = 1.4165e-19 < 1e-5` (contrôle négatif non projeté `NC-AUROC-03` rejeté).
2. **Observation scientifique `OBS-W6-01` (confrontation transparente à l'hypothèse `H2` de [`prereg/QC3-W5-AUROC-T4.json`](../prereg/QC3-W5-AUROC-T4.json)) :**
   - Sans aucune retouche post-hoc sur les jeux aveugles, le point de contrôle sélectionné sur `validation` (`Iter 2`, `AUROC val = 0.640121`, `Group-AUROC = 0.734375`) atteint en évaluation aveugle :
     - Sur **`OOD_W5`** (`32` échantillons) : **`AUROC = 0.742188`** (`IC 95 % [0.542969 ; 0.890820]`, `Group-AUROC = 0.8125`, gain `+0.240235` sur `len(code)`), **dépassant** les cibles pré-enregistrées de `H2` (`>= 0.65` et gain `>= +0.18`).
     - Sur **`test_ext`** (`48` échantillons de mutations sémantiques) : **`AUROC = 0.611328`** (`IC 95 % [0.437500 ; 0.783252]`, `Group-AUROC = 0.6250`, gain `+0.114258` sur `len(code)`, `AUROC` combiné aveugle `0.651693`, dérive d'invariance `H3` `3e-6 < 0.05`), soit **en deçà** de la cible ponctuelle optimiste `0.70` (`+0.18`) de `H2` sur `test_ext`. Conformément aux Règles 5 et 6, le producteur n'a pas sur-ajusté les caractéristiques sur `test_ext` et a consigné honnêtement ce plafond structurel d'un modèle linéaire AST face aux inversions d'ordre de fils `cx(0,1) <-> cx(1,0)` dans [`LL.md`](../LL.md) (`LL-21.2`).

---

## 4. Contrôle D — Audit du Paquet Éphémère GCP Spot T4 `< 15 $` & Suites `pytest` : Deux Défauts Bloquants Détectés (`FINDING-W6-01` & `FINDING-W6-02`)

### 4.1 Garde-fous budgétaires, extinction automatique et respect de la garde `gcloud` Antigravity (**VALIDÉS**)

1. **Refus fail-closed `NC-GCP-01` avant tout appel `gcloud` :**
   - `./solvers/quantumlm_loop/run_gcp_spot_t4_overnight_loop.sh --max-usd 15.01` échoue immédiatement (`exit 1`) avec `ValueError: Budget cap 15.01 USD exceeds hard safety fuse 12.00 USD (< 15 EUR/$15)`.
   - `./solvers/quantumlm_loop/run_gcp_spot_t4_overnight_loop.sh --max-hours 80` échoue immédiatement (`exit 1`) avec `ValueError: NC-GCP-01 REFUSAL: max_hours=80.0 worst-case Spot T4 cost $15.28 > cap $3.00`.
2. **Test à blanc CPU `--dry-run-smoke` et triple fusible Spot / auto-suppression :**
   - `./solvers/quantumlm_loop/run_gcp_spot_t4_overnight_loop.sh --dry-run-smoke` réussit (`exit 0`) avec **`estimated_worst_case_usd = 0.5567 USD < 1.00 USD`** (`2,5 h` + tampon `10 min` à `0,19 $/h` + `0,05 $`) et `max_projected_bav0t_fro = 7.4213e-17 < 1e-5`.
   - Présence vérifiée dans [`run_gcp_spot_t4_overnight_loop.sh`](../solvers/quantumlm_loop/run_gcp_spot_t4_overnight_loop.sh) de :
     - `trap cleanup_spot_vm EXIT INT TERM` (ligne 117, exécutant `gcloud compute instances delete ... --quiet`),
     - `--provisioning-model=SPOT` (ligne 127), `--instance-termination-action=DELETE` (ligne 128), `--boot-disk-auto-delete` (ligne 134),
     - minuteur noyau côté VM `shutdown -P +${MAX_MINUTES}` dans le `startup-script` (ligne 136).
3. **Interception propre de la garde `gcloud` Antigravity sans tentative de contournement :**
   - L'exécution de `./solvers/quantumlm_loop/run_gcp_spot_t4_overnight_loop.sh` (sans `--dry-run-smoke`) intercepte proprement le retour de `/usr/local/bin/gcloud auth list` et s'arrête avec **`exit 3`** en affichant l'instruction `Settings > Environment > Connect Google Cloud`, sans aucune tentative de contournement d'authentification.
4. **Suite `pytest` `quantumlm_loop` :**
   - `pytest -q solvers/quantumlm_loop/test_quantumlm_loop.py -k "not test_real_executed_local_checks_pass"` : **`7 passed, 1 deselected` (`exit 0`, `92.78 s`)**.

### 4.2 Défauts bloquants imposant le verdict `FAIL` en Passe 1

#### `FINDING-W6-01` (BLOQUANT) — Échec de `pytest -q solvers/astrolabe_qec/test_qc4_p4_ldpccat_2d_bp.py` (`1 failed, 2 passed`, `exit 1`) sur `test_live_fast_qc4_p4_felis_replay`

- **Symptôme reproduit :**
  ```text
  FAILED solvers/astrolabe_qec/test_qc4_p4_ldpccat_2d_bp.py::test_live_fast_qc4_p4_felis_replay
  solvers/astrolabe_qec/ldpccat_2d_bp_astrolabe_felis.py:422: AssertionError:
      assert 0.46 <= block_soft_auroc.shuffled_label_auroc_control <= 0.54
  ```
- **Diagnostic mathématique exact :** dans [`test_qc4_p4_ldpccat_2d_bp.py`](../solvers/astrolabe_qec/test_qc4_p4_ldpccat_2d_bp.py) (ligne 57, modifiée à `20:56:52 UTC`), `test_live_fast_qc4_p4_felis_replay` appelle `run_qc4_p4_benchmark(n_test_blocks=160, write_json=False)`. Or, avec `LER ≈ 2,23 %`, les `160` premiers blocs (`seed = 2026121522`) ne contiennent que **`n_pos = 1` unique échec logique** (`n_neg = 159`, `AUROC = 0.993711`). Pour $N_+ = 1$, l'écart-type théorique d'une permutation uniforme de rang est $1/\sqrt{12} \approx 0{,}2887$, soit $0{,}2887 / \sqrt{25} \approx 0{,}0577$ sur `25` permutations ; à `seed = 2026121523 + 101`, la moyenne vaut **`0.541132 > 0.54`**, violant la fenêtre fixe `[0.46, 0.54]` dimensionnée pour `n_test_blocks = 3000` ($N_+ = 67$, où `shuffled_label_auroc_control = 0.500246`). Cet échec fait également tomber le contrôle n° 12 (`python_qc4_p4_ldpccat_2d_bp_pytest`) ajouté à [`real_local_checks.py`](../solvers/quantumlm_loop/real_local_checks.py).
- **Correction requise côté producteur :** porter le test rapide à un nombre de blocs garantissant $N_+ \ge 8$ (ou adapter analytiquement la demi-largeur de l'assertion de contrôle permuté en fonction de $\max(0{,}04,\; 3 / \sqrt{12 \, N_+ \, N_{\mathrm{shuf}}})$ lorsque `n_test_blocks < 1000`, tout en maintenant strictement `[0.46, 0.54]` sur le benchmark scellé à `3 000` blocs).

#### `FINDING-W6-02` (BLOQUANT AVANT RUN GPU) — `KeyError: 'turn2_verified_code'` latent (et garde d'autograd `gradient_checkpointing`) dans le chemin CUDA live de [`train_ker_v0_t4_overnight.py`](../solvers/quantumlm_loop/train_ker_v0_t4_overnight.py)

- **Symptôme détecté par audit croisé du schéma des shards scellés :** à la ligne 328 de [`train_ker_v0_t4_overnight.py`](../solvers/quantumlm_loop/train_ker_v0_t4_overnight.py), `run_live_cuda_t4_training` charge les triplets d'entraînement par :
  ```python
  train_triples.append((rec["prompt"], rec["turn2_verified_code"], rec["turn1_rejected_code"]))
  ```
  Or l'inspection directe des 3 shards JSONL scellés dans `solvers/quantumlm_loop/shards/` montre qu'**aucun des trois fichiers** ne possède les clés `"turn2_verified_code"` ni `"turn1_rejected_code"` :
  - `q1_cpu_bootstrap_shard.jsonl` (`32` enregistrements) utilise `"chosen_code"` et `"rejected_hard_negative"`,
  - `wave3_qc1_qc2_expansion_2turn_cpu.jsonl` (`8` enregistrements) et `wave4_qc4_frustration_2turn_cpu.jsonl` (`8` enregistrements) utilisent `"chosen_code"` et `"rejected_turn1_code"`.
  Parce que `verify_all_input_catalogs_and_shards()` (ligne 99) compte uniquement les lignes non vides sans désérialiser ni valider ces clés, `--dry-run-cpu-smoke` passe au vert alors que le lancement réel sur une VM GCP Spot T4 lèverait systématiquement `KeyError: 'turn2_verified_code'` juste après le téléchargement et la quantification 4 bits de `Qwen2.5-Coder-7B-Instruct` (la VM étant certes immédiatement supprimée par le `trap EXIT`, mais l'entraînement échouant avant le cycle 1).
- **Durcissement PyTorch associé (ligne 230) :** `model.gradient_checkpointing_enable()` est activé sur un modèle `NF4` gelé dont seules les couches `16..27` portent des paramètres `requires_grad=True` (`lora_a`, `lora_b`), sans appel à `model.enable_input_require_grads()` ni `gradient_checkpointing_kwargs={"use_reentrant": False}`. Sous checkpointing réentrant, des entrées de couche sans `requires_grad=True` en sortie de la couche gelée `15` peuvent empêcher la construction du graphe `autograd` lors de `scaler.scale(loss).backward()` (ligne 361).
- **Correction requise côté producteur :**
  1. Extraire les `48` triplets `(prompt, pass_code, fail_code)` via une fonction commune `load_verified_2turn_triples()` appelée **à la fois** dans `verify_all_input_catalogs_and_shards()` (pour que `--dry-run-cpu-smoke` valide réellement les `48` triplets `(rec["prompt"], rec["chosen_code"], rec.get("rejected_turn1_code") or rec["rejected_hard_negative"])` non vides) et dans `run_live_cuda_t4_training()`.
  2. Appeler `model.enable_input_require_grads()` et `model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})` à la ligne 230 de [`train_ker_v0_t4_overnight.py`](../solvers/quantumlm_loop/train_ker_v0_t4_overnight.py).

---

## 5. Synthèse et Verdict `T1-Verifier` (Passe 1)

| Volet audité | Résultat indépendant `T1-Verifier` | Statut Passe 1 |
|---|---|---|
| **A.** Tags `prereg/qc4-P4` & `prereg/qc3-W5-auroc-t4` (`520a215`) + `0` octet modifié sur artefacts amont | Epoch `1797366528` antérieur à tous les fichiers Vague 6 ; `git diff` amont = `0` octet | **PASS** |
| **B.** Troisième chemin force brute $O(N_+ N_-)$ AUROC + audit [`ood_w5_tasks.json`](../solvers/quantumlm_loop/tasks/ood_w5_tasks.json) (`Q3-08`) | Écart `0.0` (`< 1e-13`) sur ex-aequo massifs ; `SHA-256` conforme ; `16/16` PASS & `16/16` rejets ; `AUROC(len) = 0.501953` ; `difflib <= 0.5436 < 0.85` | **PASS** |
| **C.** Rapports `ker(V_0)` CPU & Décodeur 2D LDPC-Chat BP sans multiplication (`QC4-P4` / `Q4-12`) | `sha256_payload` conformes ; `0` multiplication/division arithmétique AST ; `200/200` vecteurs & `3 000` blocs `Felis` reproduits (`LER 2,23 % vs 8,23 %`, `AUROC 0.971284`) ; `0` fuite `test`/`ood` dans `V_0` ou la sélection | **PASS** *(avec `OBS-W6-01` & `OBS-W6-02`)* |
| **D.** Paquet éphémère GCP Spot T4 `< 15 $` & suites `pytest` | Fusibles `NC-GCP-01`, `--dry-run-smoke` (`0,5567 $`), Spot auto-delete & garde `gcloud` (`exit 3`) conformes ; **échec** `test_qc4_p4_ldpccat_2d_bp.py` (`FINDING-W6-01`) et **`KeyError` latent** sur clés JSONL live T4 (`FINDING-W6-02`) | **FAIL** |

**Verdict global Passe 1 :** **`FAIL`** *(consigner `FINDING-W6-01` et `FINDING-W6-02` dans [`LL.md`](../LL.md), appliquer les deux correctifs ciblés, puis soumettre à une Passe 2 de re-vérification `T1-Verifier` pour clôture en `PASS (proposed tier B / N [Tier X] — awaiting H-TIER)`).*

---

## 6. Passe 2 de Re-vérification Indépendante `T1-Verifier` (`LL-21.5` consigné ; `FINDING-W6-01`, `FINDING-W6-02` & `OBS-W6-02` clos)

Suite à la consignation horodatée de `LL-21.5` dans [`LL.md`](../LL.md) (ligne 130, Règle 6) et à l'application des correctifs par l'agent producteur, le script indépendant `/tmp/indep_verify_wave6_pass2.py` (résultats dans `/tmp/indep_verify_wave6_pass2_results.json`) et les suites `pytest` ont été exécutés en lecture seule :

1. **Absence stricte (`0` nœud au total, y compris sur les conteneurs) de `ast.Mult` et `ast.Div` dans le cœur 2D BP (`OBS-W6-02` clos) & invariance du rapport scellé `QC4-P4` :**
   - À la ligne 184 de [`ldpccat_2d_bp_astrolabe_felis.py`](../solvers/astrolabe_qec/ldpccat_2d_bp_astrolabe_felis.py), `[[0] * len(supp) for supp in checks]` a été remplacé par `[[0 for _ in supp] for supp in checks]`.
   - L'inspection `ast.parse` stricte de `/tmp/indep_verify_wave6_pass2.py` sur `integer_min_sum_bp_decode` et `project_2d_h8_rep5_logical_word` confirme désormais :
     - `integer_min_sum_bp_decode` : **`total_ast_Mult_strict == 0`**, **`total_ast_Div_strict == 0`**, `total_ast_FloorDiv == 0`, `total_ast_MatMult == 0`, `total_ast_Pow == 0`, `total_float_literals_or_calls == 0` (`binops_observed = ["Add", "BitXor", "LShift", "RShift", "Sub"]`).
     - `project_2d_h8_rep5_logical_word` : **`total_ast_Mult_strict == 0`**, **`total_ast_Div_strict == 0`**, `total_ast_FloorDiv == 0`, `total_ast_MatMult == 0`, `total_ast_Pow == 0`, `total_float_literals_or_calls == 0` (`binops_observed = ["Add", "BitAnd", "LShift", "RShift", "Sub"]`).
   - Le rapport scellé à `3 000` blocs [`out_qc4_p4_ldpccat_2d_bp_results.json`](../solvers/astrolabe_qec/out_qc4_p4_ldpccat_2d_bp_results.json) conserve au bit près **`sha256_payload == b356e4c57932b3ac2e54840eb681c96a7438fe5bf12848992cd23301e7d4042b`** (et [`out_qc3_honest_auroc_loop_report.json`](../solvers/quantumlm_loop/out_qc3_honest_auroc_loop_report.json) conserve `372d20e388f5239e260096ec27198a65b6f8ba2c193d41f775e09339ca6b50b8`).

2. **Clôture de `FINDING-W6-01` & exécution complète de `test_qc4_p4_ldpccat_2d_bp.py` (`3/3` au vert) :**
   - Aux lignes 422–424 de [`ldpccat_2d_bp_astrolabe_felis.py`](../solvers/astrolabe_qec/ldpccat_2d_bp_astrolabe_felis.py), la demi-largeur de tolérance du contrôle permuté reste **strictement fixée à `0.04` (`[0.46, 0.54]`)** dès que `n_test_blocks >= 1000`, et s'adapte analytiquement à $\max(0{,}04,\; 3{,}5 / \sqrt{12 \, N_+ \times 25})$ pour les rejeux rapides `n_test_blocks < 1000` à faible nombre d'échecs positifs $N_+$.
   - Exécution de la suite `pytest` complète :
     ```text
     $ .../qc_venv/bin/python -m pytest -q solvers/astrolabe_qec/test_qc4_p4_ldpccat_2d_bp.py
     ...                                                                      [100%]
     3 passed in 27.09s
     ```

3. **Clôture de `FINDING-W6-02` (`load_verified_shard_triples()`, `48` triplets validés dès `--dry-run-smoke`, et gardes d'autograd `NF4`) :**
   - L'appel direct à `train_ker_v0_t4_overnight.load_verified_shard_triples()` vérifie les empreintes `SHA-256` des 3 shards (`q1_cpu_bootstrap_shard.jsonl`, `wave3_qc1_qc2_expansion_2turn_cpu.jsonl`, `wave4_qc4_frustration_2turn_cpu.jsonl`) et désérialise sans erreur les **`48` triplets `(prompt, pos_code, neg_code)`** (`32 + 8 + 8 = 48`), chacun ayant `pos_code != neg_code` et un arbre `ast.parse(pos_code)` valide.
   - L'audit `ast.parse` de `run_live_cuda_t4_training` dans [`train_ker_v0_t4_overnight.py`](../solvers/quantumlm_loop/train_ker_v0_t4_overnight.py) confirme :
     - l'appel à `model.enable_input_require_grads()` (ligne 252) et `model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})` (ligne 253),
     - l'appel partagé à `load_verified_shard_triples()` (ligne 345) et **`0` occurrence résiduelle** d'indexation directe sur `turn2_verified_code` ou `turn1_rejected_code`.
   - `./solvers/quantumlm_loop/run_gcp_spot_t4_overnight_loop.sh --dry-run-smoke` passe au vert (`exit 0`, **`estimated_worst_case_usd = $0.5567 USD < $1.00`**), tout comme `pytest -q solvers/quantumlm_loop/test_quantumlm_loop.py -k "test_honest_auroc_dual_path_and_ood_w5_hygiene"` (`1 passed in 0.68s`).

4. **Immuabilité maintenue des artefacts amont (`0` octet modifié) :**
   - `git diff d883543 -- solvers/quantumlm_loop/tasks/amendment_q1_tasks.json solvers/quantumlm_loop/tasks/amendment_q1_manifest.sha256.json solvers/quantumlm_loop/shards/ solvers/frustration_bridge/out_qc_bridge_1_report.json solvers/astrolabe_qec/felis_40cat_gudhi_results.json solvers/astrolabe_qec/axes12_frustration_results.json lean/ | wc -c` retourne toujours exactement **`0` octet**.

### Verdict Final `T1-Verifier` (Passe 2)

| Volet audité | Statut Passe 1 | Statut Passe 2 | Tier proposé |
|---|---|---|---|
| **A.** Pré-enregistrement (`520a215`) & immuabilité amont (`0` octet) | **PASS** | **PASS** | Conforme Règles 1 & 5 |
| **B.** Troisième chemin AUROC force brute $O(N_+ N_-)$ & `ood_w5_tasks.json` (`Q3-08`) | **PASS** | **PASS** | `proposed tier B / N (awaiting H-TIER)` |
| **C.** Boucle CPU `ker(V_0)` & Décodeur 2D LDPC-Chat BP `0` `ast.Mult`/`ast.Div` (`QC4-P4` / `Q4-12`) | **PASS** *(avec `OBS-W6-01/02`)* | **PASS** *(`0` `ast.Mult` strict)* | `proposed tier B / N [Tier X] (awaiting H-TIER)` |
| **D.** Paquet éphémère GCP Spot T4 `< 15 $`, `48` triplets JSONL & suites `pytest` (`3/3` + `7/7`) | **FAIL** *(`FINDING-W6-01/02`)* | **PASS** *(`LL-21.5` clos)* | `proposed tier N (awaiting H-TIER)` |

**Verdict final :** **`PASS (proposed tier B / N [Tier X] — awaiting H-TIER)`**

