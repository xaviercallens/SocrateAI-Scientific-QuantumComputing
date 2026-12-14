# QC Stream 3 — Boucle fermée d'amélioration de `JEPA-QuantumLM` (Inférence/Oracles CPU ↔ Entraînement GCP VM T4)

**Date :** 2026-12-14  
**Statut :** **Spécification d'architecture, de workflow et d'allocation de ressources (P0 — design uniquement, aucun code modifié, aucun GPU lancé).**  
**Dépôt partenaire amont :** `xaviercallens/HiveMind` (`scripts/quantumlm_oracle_verifier.py`, `scripts/jepa_x_v2_autonomous_improvement_loop.py`, `scripts/t4_training_window.sh`, `docs/E_JEPAX_BIO_QUANTUM_RESCORE_PREREGISTRATION.md`).  
**Portes humaines requises avant exécution :** **`H-GO-1`** (hygiène benchmark & récolte CPU), **`H-GCP`** (allocation VM GCP Spot T4 & plafond de dépense), **`H-TIER`** (promotion de checkpoint / métrique), **`H-PUB`** (publication HF Hub / Zenodo).

---

## 1. Constat de départ honnête (audit 13–14 déc. 2026)

D'après les reçus vérifiés dans `xaviercallens/HiveMind` (`docs/E_JEPAX_BIO_QUANTUM_RESCORE_PREREGISTRATION.md`, `artifacts/experiments/E_JEPAX_BQ_RESCORE_QUANTUM_2026-12-13.json`) :

| Indicateur (`jepa_quantumlm_7b_nf4_p0.pt`, v1) | Valeur mesurée (5 graines) | Limite / Diagnostic vérifié |
|---|---|---|
| Composite publié (8 tâches test) | **51,41 / 100** (`[45,16 ; 57,66]`) | **15 pts proviennent d'un contrôle de présence de fichiers** (`local_ok = 1.0`), aucun test local n'est exécuté. |
| Score dépendant du modèle (`/ 85`) | **36,41 / 85** (`[30,16 ; 42,66]`) | Turn-1 : `2–3/8` ; Turn-2 (réparation) : `2–4/8` ; `Sym R@5 = 84,38 %`. |
| Orthogonalité `ker(V_0)` & oubli | `‖BAV₀ᵀ‖ = 1,57e-7 < 1e-5`, WikiText `+0,00048` nat | **Acquis solide** : la projection `P_0 = I − V_0ᵀV_0` préserve la prose générale. |
| Fuite / quasi-doublons | `parametric_quantum:rx_decomp_*` (`0,81` vs `q_test_rx_from_h_rz_h`) ; `bell_psi_minus` ↔ `phi_minus_state` (`0,958`) | À purger impérativement **avant** tout entraînement GPU. |
| Échec Wave 2 RL (`quantum`) | Chute `51,41 → ~31` | Effondrement d'entropie du GRPO en ligne à petit $N$ + sélection sur le jeu de test. |
| **Leçon Amendement B1 (BioLM, 14 déc. 2026)** | Val `48,06 → 95,66` (3 tâches), `test_ext` **`0/2`**, test hist. `85,48 → 78,30` | **Sur-apprentissage sur un jeu de validation trop petit (3 tâches)** ; `Sym R@5` monte (`0,648 → 0,703`) et l'oubli reste nul, mais la génération de code régresse. |

**Conclusion de conception :** une boucle d'amélioration crédible de `JEPA-QuantumLM` vers un score honnête **`>= 80 / 100` (tests réels exécutés, zéro fuite)** exige **trois ruptures architecturales** :
1. **Découpler physiquement l'exécution/inférence (machine CPU dédiée) et les mises à jour de gradients (autre machine GCP VM T4 éphémère)** : fini le gaspillage d'heures GPU à attendre des rollouts lents, des oracles Python/Lean/Rust ou une contention Ollama.
2. **Alimenter la boucle par les vrais environnements d'ingénierie QC Stream 1 et QC Stream 2** (Qiskit 2.6 + `qiskit-alice-bob-provider`, Stim 1.16, QuTiP 5.3, Qualtran DAG, Lean 4, Rust `anb-estimator`/`frustopt`, Julia `DiSLOU`/Arb), produisant des triplets vérifiés `(PASS, hard-negative rejeté par oracle, trace de réparation Turn-1 → Turn-2)`.
3. **Remplacer le GRPO en ligne à petit $N$ par un cycle hors-ligne anti-effondrement** (`Stage A` JEPA + `SIGReg` → `Stage B` RFT filtré par oracle → `Stage C` DPO par paires d'exécution / DAPO `Clip-Higher` ancré par KL `β ≥ 0,25`), avec sélection **exclusivement sur un jeu de validation disjoint d'au moins 16 tâches** (et jamais sur le jeu de test historique).

---

## 2. Architecture découplée à deux machines (Boucle fermée environnement réel)

```mermaid
flowchart LR
    subgraph CPU["Machine A — Noeud CPU permanent (0 MiB VRAM)"]
        INF["Inférence JEPA-QuantumLM\nOllama Q4_K_M / FastAPI :8094\nSparse Top-2 + TSV-M (~40 Mo brick)"]
        ENV["Environnements réels QC1 + QC2\nQiskit 2.6 · Stim 1.16 · QuTiP 5.3\nQualtran · Lean 4 · Rust · Julia/Arb"]
        OR["Oracles déterministes +\nBoucle réparation 2 tours\n(Turn-1 -> stderr -> Turn-2)"]
        MINE["Hygiène & Harvest JSONL\nDedupe difflib < 0.85 · Split SHA-256\n(train / val >= 16 / test_ext >= 16)"]
        VER["Vérificateur aveugle 5 graines\n(T1-Verifier != Trainer)\nTests réels + ker(V_0) + NLL prose"]
    end

    subgraph STORE["Datalake / GCS (Artefacts immuables SHA-256)"]
        SHARD["Shards trajectoires vérifiées\n(PASS, hard-negatives, repair traces)"]
        CKPT["Adapteurs LoRA ker(V_0) (~40 Mo)\n+ Reçus JSON + Manifeste"]
    end

    subgraph GPU["Machine B — VM GCP Spot NVIDIA T4 (16 Go, SM 7.5, éphémère)"]
        TRAIN["Entraînement pur (NF4 + FP16 GradScaler)\nQwen2.5-Coder-7B gelé · mid_top12 (16..27)\nStage A: JEPA + SIGReg\nStage B: RFT oracle-filtré\nStage C: DPO/DAPO (kl_beta >= 0.25)\nAuto-shutdown EXIT trap (<= 2.5 h/cycle)"]
    end

    INF -->|"Candidats Turn-1 / Turn-2"| OR
    ENV -->|"Tâches réelles QC1/QC2 + suites tests"| OR
    OR -->|"Diagnostics exacts"| INF
    OR -->|"Traces PASS / FAIL vérifiées"| MINE
    MINE -->|"Upload shard scellé"| SHARD
    SHARD -->|"Download au boot"| TRAIN
    TRAIN -->|"Upload adapteur ~40 Mo + reçu\n(val >= 16 OK, ||BAV_0^T|| < 1e-5)"| CKPT
    CKPT -->|"Évaluation 5 graines CPU"| VER
    VER -->|"Cliquet monotone PASS +\nPorte humaine H-TIER"| INF
```

### Rôle strict de chaque machine

| Composant | Machine A — **CPU permanent** | Machine B — **GCP VM T4 séparée (burst training)** |
|---|---|---|
| **Inférence live & rollouts** | **100 % ici** (`OLLAMA_NUM_GPU=0` ou `CUDA_VISIBLE_DEVICES=""` sur `:8094`, **Sparse Top-2 + `TSV-M`**, jamais de fusion uniforme 6-voies qui dilue la syntaxe Stim/Qiskit). | **Jamais** (zéro serveur Ollama, zéro contention VRAM). |
| **Exécution des oracles réels** | **100 % ici** : Qiskit 2.6 (`Operator.equiv`/`Statevector.equiv`), Stim 1.16 (`DETECTOR`/`OBSERVABLE_INCLUDE`), QuTiP 5.3 (CPTP/Kraus), Qualtran, `lake build`, `cargo test`, `julia`, `python-flint` Arb. | **Aucun oracle lourd** pendant le run GPU (seule l'évaluation légère de validation ou pré-filtrage rapide est autorisée si nécessaire ; idéalement les rollouts de validation tournent sur Machine A ou par batch compact). |
| **Récolte & déduplication** | **100 % ici** : génération Turn-1 → diagnostic oracle → Turn-2, calcul des récompenses denses, purge `difflib >= 0.85`, scellement SHA-256. | Consomme un **shard immuable déjà vérifié** depuis GCS / datalake. |
| **Rétropropagation `ker(V_0)`** | **Jamais** (trop lent sur CPU). | **100 % ici** : 100 % des minutes GPU payées sont consacrées aux passes avant/arrière `NF4 + FP16`. |
| **Vérification indépendante (`T1-Verifier`)** | **100 % ici** : évaluation aveugle 5 graines, vrais tests locaux, audit `||BAV₀ᵀ|| < 1e-5`, export GGUF `Q4_K_M` après cliquet monotone. | Ne peut **jamais** promouvoir son propre checkpoint (Règle 2 `Producteur ≠ Vérificateur`). |

---

## 3. Spécification matérielle & allocation des ressources (GCP T4 vs CPU + migration pré-2027)

### 3.1 Contraintes techniques critiques de la NVIDIA Tesla T4 (`SM 7.5`, 16 Go GDDR6)

La T4 repose sur l'architecture **Turing (`compute capability 7.5`)** et non Ada Lovelace (L4) : tout script hérité supposé tourner en `BF16` échoue ou se dégrade sur T4. La configuration imposée sur Machine B est donc verrouillée ainsi :

1. **Précision obligatoire (`NF4 + FP16 GradScaler`) :**
   - Base `Qwen2.5-Coder-7B-Instruct` chargée en **4-bit `NF4`** (double quantification `bitsandbytes`, `bnb_4bit_compute_dtype=torch.float16`).
   - Autocast **`FP16` + `torch.cuda.amp.GradScaler`** (interdiction de `bf16=True` sur T4).
2. **Budget VRAM strict (`<= 13,5 Go` pic / `16,0 Go` disponibles, marge de sécurité `>= 2,5 Go`) :**
   - Poids gelés 7B NF4 : `~4,6–5,0 Go`.
   - Adapteur `ker(V_0)` mince (`mid_top12`, couches `16..27`, rang `r = 16`, `~40 Mo`) + projecteurs $P_0 = I - V_0^\top V_0$ (gramien `V_0` calibré sur CPU via `calibrate_thin_v0_on_wikitext_cpu_gram`) : `~0,6–1,0 Go`.
   - Optimiseur `PagedAdamW8bit` + gradients + *gradient checkpointing* (micro-batch `1–2`, accumulation `8–16`, `GradCache` pour Stage A `B = 16`, longueur max `1536–2048` tokens) : `~4,5–6,0 Go`.
   - **Logprobs de référence pour KL / DPO :** précalculés en une passe initiale *avant* activation de l'adapteur (puis stockés en RAM / disque), économisant `~5 Go` par rapport à deux modèles en VRAM.
   - **Élimination du GRPO en ligne multi-rollout sur T4 :** les rollouts de groupe ($G \ge 4$) sont déplacés sur la Machine A (CPU) ; la T4 n'exécute que des mises à jour **hors-ligne** (Stage A JEPA + Stage B RFT + Stage C DPO/DAPO ancré par KL), éliminant à la fois les OOM T4 et l'effondrement d'entropie de la Wave 2.
3. **Tolérance à la préemption Spot (préavis 30 s) & garde-fou budgétaire :**
   - Sauvegarde incrémentale de l'adapteur (`~40 Mo`, upload `< 5 s`) et de l'état d'optimisation vers GCS / datalake toutes les `25` étapes.
   - Gestion par fenêtre planifiée GCE (compatible `HiveMind/scripts/t4_training_window.sh`, ex. `22:00–02:00` Europe/Paris sur `n1-standard-4` / `n1-standard-8` + `1× nvidia-tesla-t4` Spot) **ET** garde-fou `EXIT` trap (`sudo shutdown -h now` ou auto-destruction de VM éphémère à l'issue du run ou au plafond `--max-hours 2.5`).
4. **Alerte cycle de vie GCP (vérifiée sur la documentation officielle Google Cloud, 10 déc. 2026) :**
   - Google Cloud annonce la **fin de support des GPU NVIDIA T4 et P4 le 1er août 2027** (`docs.cloud.google.com/compute/docs/regions-zones/gpu-regions-zones`).
   - En conséquence, la boucle utilise la **T4 Spot aujourd'hui** pour minimiser le coût, tout en imposant dès la conception un commutateur `--gpu {t4,l4}` dans le lanceur d'entraînement afin de basculer sans friction sur **`g2-standard-4` + NVIDIA L4 (24 Go, `BF16` natif)** avant le T2 2027.

### 3.2 Matrice d'allocation des ressources et budget estimé

*Sources tarifaires vérifiées le 2026-12-14 sur `cloud.google.com/products/compute/pricing/accelerator-optimized` (tarifs variables selon région et marché Spot, donnés à titre de cadrage budgétaire — **Tier N/L**, à revérifier avant déclenchement `H-GCP`).*

| Ressource | Profil matériel | Rôle dans la boucle fermée | Ordre de grandeur coût | Plafond par cycle / mois |
|---|---|---|---|---|
| **Machine A (CPU — auto-stop en fin de lot)** | Hôte local ou VM CPU éphémère (`>= 8 vCPU`, `>= 32 Go RAM`, `0 GPU`) lancée sous [`scripts/vm_autostop_guard.sh --role cpu`](../scripts/vm_autostop_guard.sh) | Inférence Ollama/FastAPI `:8094` (`Q4_K_M`, Sparse Top-2 + `TSV-M`), oracles Qiskit/Stim/QuTiP/Qualtran/Lean/Rust/Julia/FPGA, récolte 2 tours, vérification 5 graines | Marginal nul (hôte local) ou facturation strictement bornée à la fenêtre du lot (zéro VM CPU laissée allumée après fin de tâche) | **`<= 2,0 h CPU` / lot + extinction automatique `EXIT` trap dès la fin du run** |
| **Machine B (GCP T4 Spot — auto-stop en fin de run)** | `n1-standard-4` ou `n1-standard-8` + `1× NVIDIA T4` (16 Go, Spot) lancée sous [`scripts/vm_autostop_guard.sh --role gpu`](../scripts/vm_autostop_guard.sh) | Entraînement `ker(V_0)` pur : Stage A JEPA+`SIGReg`, Stage B RFT, Stage C DPO/DAPO (`NF4 + FP16`) ou solveur GPU `Dynamiqs` (`QC4`) | GPU T4 : `$0,35/h` on-demand, dès `~$0,11/h` Spot ; nœud complet Spot `~$0,16–$0,22/h` | **`<= 2,5 h GPU` / cycle** (`~$0,45–$0,55` / cycle) + **extinction automatique `EXIT` trap** ; **`<= $15 / mois`** |
| **Machine B (Secours / Migration pré-août 2027)** | `g2-standard-4` + `1× NVIDIA L4` (24 Go, Spot, `BF16` natif, auto-stop `EXIT` trap) | Bascule si pénurie Spot T4, besoin `BF16` natif, ou migration pré-EoS T4 (1er août 2027) | `~$0,70/h` on-demand / `~$0,28/h` Spot | **`<= 2,0 h GPU` / cycle** (`~$0,55` / cycle Spot) + **extinction automatique** |
| **Stockage & Artefacts** | Bucket GCS / SocrateAI Datalake | Shards JSONL scellés (`< 100 Mo`), adapteurs `.pt` (`~40 Mo` chacun), reçus JSON 5 graines | `< $1 / mois` | Rétention immuable des 5 derniers checkpoints + tous les reçus |

---

## 4. Intégration en environnement réel : alimenter le jeu d'entraînement depuis QC1 & QC2

La boucle fermée transforme **chaque échelon vérifié de QC Stream 1 et QC Stream 2** en données d'entraînement haute pureté (zéro exemple inventé, 100 % validé par un oracle déterministe) :

| Source réelle (environnement) | Oracle déterministe (Machine A CPU) | Type d'exemples récoltés (View A ↔ View B + Hard Negatives) | Cible d'amélioration `JEPA-QuantumLM` |
|---|---|---|---|
| **QC1-P4** (`DESIGN_QISKIT_FLOOR_CALLBACK.md`) + `Qiskit/qiskit_humaneval` (151 tâches) | `Qiskit 2.6.2` (`Operator.equiv` / `Statevector.equiv` `< 1e-6`, `qiskit-alice-bob-provider`) | Circuits Qiskit 2.x modernes (sans API obsolètes 0.x), callbacks VQE plancher, transpilation & durées (`#81`) | Comble la dérive d'API Qiskit 2.x et la décomposition multi-portes |
| **QC2-W1 / W2** (LDPC-cat `2401.09541`, Elevator `2601.10786`, tutoriels QEC) | `Stim 1.16.0` (parité stabilisateurs, coordonnées `DETECTOR` / `OBSERVABLE_INCLUDE`, décodage syndrome) | Circuits QEC répétition/surface/LDPC/Elevator + paires d'erreurs Stim réelles (coordonnées manquantes, bruit mal typé) | Comble la faiblesse critique actuelle sur la syntaxe Stim QEC |
| **QC2-W3** (`DiSLOUTrajectories.jl` / validation Python croisée) + docs QuTiP 5 | `QuTiP 5.3.1` (CPTP $\sum K_i^\dagger K_i = I$, trace $= 1$, positivité, diagonalisation $H$, Lindblad cat 2-photons) | Canaux de Kraus, matrices densité, équations maîtresses de cat qubits dissipatifs | Fiabilise la physique des systèmes ouverts en QuTiP 5.x |
| **QC2-W4** (`schar-code` Qualtran DAG) + **QC1-P1** (`triangular-universal-optimality-lean`) | Auditeur DAG Qualtran + noyau `Lean 4 v4.34.1` (`lake build` + `#print axioms`) | Contrôles de commutation de phase (`delayed_mbu`), requêtes d'invariants de circuits, scripts de test négatifs | Remplace les 15 pts factices de `local_checks` par de vrais tests exécutés |
| **QC2-W1 / W2** (`frustopt`, `anb-estimator`, `python-flint` Arb, `rusty-SUNDIALS` `qf-pgpe`) | `cargo test --release` + `python-flint` (intervalles Arb) | Scripts de calibration croisée Python/Arb, bornes de réseaux $A_2/D_4/E_6$, enveloppes d'erreur | Ancre les tâches numériques quantiques sur des oracles certifiés (Tier B/N) |

### Schéma d'une trajectoire récoltée (format JSONL immuable)

Chaque exécution réelle sur Machine A écrit un enregistrement auditable (aucune donnée privée, aucun token) :
- `task_id`, `source_repo`, `source_commit_sha`, `split` (`train` / `validation` / `test_ext`, fixé par `int(sha256(task_id), 16) % 4`) ;
- `prompt` (View A) + `sym_prompt` (View A' par renommage déterministe des qubits et identifiants de circuit) ;
- `turn1_candidates` (code généré par `JEPA-QuantumLM` sur CPU + verdict oracle + `oracle_stderr` + score dense `∈ [0, 1]`) ;
- `turn2_repairs` (prompt enrichi du diagnostic oracle → code réparé → verdict oracle final) ;
- `preference_pairs` (`chosen = passed_code`, `rejected = hard_negative_from_same_task`, pondéré par écart de récompense dense) ;
- `dedup_max_sim_to_heldout` (doit être strictement `< 0,85` contre les 8 tâches historiques ET `test_ext`, vérifié avant scellement).

---

## 5. Protocole opérationnel de la boucle fermée (6 phases : `Q3-01` → `Q3-06` / Amendement Q1)

### Phase `Q3-01` — Hygiène benchmark, purge des fuites et splits figés (CPU uniquement, porte `H-GO-1`)
- Remplacer les `15` points de présence de fichiers (`local_ok = 1.0`) par des tests réellement exécutés (`pytest` / `cargo test` / `lake build` selon l'avancement QC1/QC2).
- Supprimer les paires `parametric_quantum:rx_decomp_*` (`0,81`) du corpus miné et isoler le doublon `bell_psi_minus` ↔ `phi_minus_state` (`0,958`).
- Construire le catalogue **Amendement Q1** (minimum **`64` tâches réelles vérifiées par oracle**, donnant par `sha256 % 4` : **`>= 32` train**, **`>= 16` validation**, **`>= 16` `test_ext` gelé**), couvrant équilibrément Qiskit 2.6, Stim 1.16, QuTiP 5.3 et contrôles QC1/QC2.
- Commiter et taguer `prereg/QC3-Q1` (incluant le manifeste SHA-256 des tâches et la règle de lecture) **avant tout lancement GPU**.

### Phase `Q3-02` — Moteur de récolte & réparation 2 tours sur CPU (`T1-Oracle-Harvester`)
- Servir le checkpoint courant (`v1` au cycle 0) sur Machine A (`OLLAMA_NUM_GPU=0` ou `:8094`, **Sparse Top-2 + `TSV-M`**).
- Exécuter les tâches `train` avec boucle 2 tours obligatoire (`Turn-1 → Oracle déterministe → Turn-2 Repair` avec diagnostics structurés : désaccord de phase globale, norme non unitaire, `DETECTOR` manquant, $\mathrm{Tr}(\rho) \ne 1$, dépréciation Qiskit 0.x).
- Filtrer et sceller le shard d'entraînement (`passed` + `hard-negatives` + `repair traces` + vues symétriques View A') ; uploader vers GCS / datalake.

### Phase `Q3-03` — Préparation & dry-run du runner GCP VM T4 (`T1-JEPA-Trainer`, porte **`H-GCP`**)
- Valider sur un run court (`<= 15 min`, Spot T4) :
  - `NF4 + FP16 GradScaler` sans `BF16` et pic VRAM `<= 13,5 Go` ;
  - précalcul des logprobs de référence hors VRAM ;
  - sauvegarde checkpoint `~40 Mo` vers GCS + reprise après simulation d'interruption Spot ;
  - arrêt automatique imposé par `EXIT` trap (`shutdown -h now`) et plafond `--max-hours`.

### Phase `Q3-04` — Cycle d'entraînement Amendement Q1 sur T4 + Vérification aveugle CPU (`T1-JEPA-Trainer` → `T1-Verifier`)
1. **Sur GCP VM T4 (`<= 2,5 h GPU`) :**
   - **Stage A (Alignement latent JEPA) :** InfoNCE multi-vues symétriques (`GradCache B=16`) + **`SIGReg` pré-normalisation** dans `mid_top12` (`16..27`) visant `RankMe >= 95` et maintien/hausse de `Sym R@5`.
   - **Stage B (RFT filtré par oracle) :** SFT doux (`sft_w = 0,10`) exclusivement sur les continuations `PASS` (Turn-1 et Turn-2 réparé) issues de l'environnement réel.
   - **Stage C (DPO par paires d'exécution / DAPO hors-ligne) :** optimisation sur `(passed > oracle_rejected_hard_negative)` avec ancre KL renforcée (`kl_beta >= 0,25`) et `Clip-Higher`, sans génération GRPO en ligne.
   - **Projection stricte `ker(V_0)`** après chaque mise à jour (`||BAV₀ᵀ|| < 1e-5`), sélection du meilleur point sur la **validation disjointe (`>= 16` tâches)** uniquement, upload de l'adapteur `~40 Mo` + reçu JSON, puis **extinction immédiate de la VM T4**.
2. **Sur Machine A CPU (`T1-Verifier`, agent indépendant du producteur) :**
   - Rejouer l'évaluation **5 graines** (`seeds 1..5`) une seule fois sur :
     - la validation disjointe (`>= 16` tâches) ;
     - le test étendu gelé `test_ext` (`>= 16` tâches, report-only) ;
     - les 8 tâches historiques (avec les 3 métriques côte à côte : composite publié, composite corrigé avec vrais tests locaux, et score dépendant du modèle `/ 85`) ;
     - la porte zéro-oubli (`||BAV₀ᵀ|| < 1e-5`, WikiText-2 et LAMBADA NLL `Δ <= +0,005` nat).

### Phase `Q3-05` — Cliquet monotone, redéploiement CPU & rétroaction sur QC1/QC2
- **Condition de promotion interne (avant porte `H-TIER`) :**
  1. Amélioration stricte sur la **validation disjointe (`>= 16` tâches)** ET absence de régression sur `test_ext` (intervalle 5 graines) ;
  2. Porte zéro-oubli verte (`||BAV₀ᵀ|| < 1e-5`, prose `Δ <= +0,005` nat) ;
  3. Validation par `T1-Verifier` indépendant consignée dans `verification/QC3-Q1_audit.md`.
- **Déploiement CPU :** empaquetage de la brique `quantum_p0` (`~40 Mo`) en routage **Sparse Top-2 + `TSV-M`** (et export GGUF `Q4_K_M` pour Ollama CPU) ; activation comme proposeur **`T2-Grind`** assisté par oracle dans les workflows QC1/QC2, alimentant à son tour le cycle `k + 1` avec les nouvelles tâches résolues/échouées en environnement réel !

### Phase `Q3-06` — Publication contrôlée (portes `H-TIER` + `H-PUB`)
- Aucun `hf upload` (`callensxavier/jepa-quantumlm-v2`) ni dépôt Zenodo n'est exécuté automatiquement par la boucle ; toute publication passe par validation humaine explicite (`H-PUB`) avec rapport complet des 5 graines, du score `/ 85` et des contrôles de fuite.

---

## 6. Critères d'arrêt (*kill criteria*) et gouvernance épistémique

1. **Zéro sur-apprentissage silencieux (Leçon B1) :** arrêt immédiat si `val` monte de `> 15 pts` alors que `test_ext` stagne ou baisse sur la moyenne 5 graines → diagnostic dans `LL.md`, révision des données avant tout nouveau run T4.
2. **Zéro oubli non négociable :** tout checkpoint avec `||BAV₀ᵀ|| >= 1e-5` ou dérive NLL WikiText-2 / LAMBADA `> +0,005` nat est **rejeté automatiquement**.
3. **Zéro fuite :** tout shard contenant une tâche à similarité `difflib >= 0,85` avec le jeu historique ou `test_ext` fait échouer le scellement en amont (fail-closed sur Machine A avant même de démarrer la VM T4).
4. **Gel budgétaire & anti-stagnation :** 2 cycles T4 consécutifs sans gain significatif sur la validation disjointe (`>= 16` tâches) → gel de la boucle QC3 et arbitrage `T0-Architect` / humain (ne jamais re-tirer des graines pour passer un seuil).
5. **Statut épistémique :** tous les scores `JEPA-QuantumLM` relèvent du **Tier N** (évaluations empiriques reproductibles à graines fixées, jamais présentées comme preuves formelles) ; seule la vérification finale par un oracle symbolique (noyau Lean 4 → **Tier A**, certificat Arb → **Tier B**) confère une certification mathématique aux artefacts QC1/QC2 proposés par le modèle.
