# LOOP — Boucle opérationnelle d'itération multi-agents (autoresearch)

Modèle directement aligné sur `SocrateAI-Scientific-FrustratedOptimality/program/LOOP.md` et gouverné par [`AGENTS.md`](../AGENTS.md).

```
 lire l'état          choisir l'échelon      pré-enregistrer        exécuter (producteur)   vérifier par 2e chemin    enregistrer           porte humaine ?
 (git log, LL.md,     ouvert le plus haut    (prereg/<id>.json +    (branche exp/<id>,      (T1-Verifier, autre       (LL.md, GOAL.md,      ──► oui : STOP & attendre
  GOAL.md, AGENTS)    non bloqué par porte   tag prereg/<id>        budget 30 min max,      modèle, oracle indé-      commit E<id>: ...     ──► non : itération
 ──────────────────► ─────────────────────►  AVANT le code) ──────► contrôles négatifs) ──► pendant) ───────────────► — proposed tier X)        suivante
```

---

## 1. Protocole en 7 étapes (par itération)

1. **Lire l'état** : `git status`, `git log -n 10 --oneline`, [`LL.md`](../LL.md), [`program/GOAL.md`](GOAL.md) et le workflow du stream actif ([`docs/QC_STREAM2_WORKFLOW.md`](../docs/QC_STREAM2_WORKFLOW.md) ou [`docs/QC_STREAM1_WORKFLOW.md`](../docs/QC_STREAM1_WORKFLOW.md)).
2. **Sélectionner un seul échelon** : prendre l'échelon ouvert le plus prioritaire de `GOAL.md` dont les dépendances sont closes et qui n'est pas bloqué par une porte humaine (`H-GO-*`, `H-TIER`, `H-EXT`, `H-PUB`).
3. **Pré-enregistrer avant le code** (`T0-Architect`) :
   - Écrire `prereg/<id>.json` (hypothèse, métrique, contrôles négatifs, critère d'arrêt, sources exactes).
   - Commiter le pré-enregistrement seul et poser le tag `prereg/<id>`.
   - Si l'échelon est en Lean 4 : figer les énoncés et obtenir validation humaine avant de lancer la preuve.
4. **Exécuter sur branche dédiée** (`T1-<Producteur>`) :
   - Créer `git checkout -b exp/<id>`.
   - Respecter le budget fixé (30 min d'agent par itération ; au plus 5 itérations sans progrès).
   - Produire des scripts 100 % reproductibles (graines fixées, zéro nombre inventé) et exécuter le contrôle négatif pré-enregistré.
5. **Vérification indépendante obligatoire** (`T1-Verifier`, modèle distinct du producteur) :
   - Rejouer l'artefact depuis zéro **sans copier le raisonnement du producteur** :
     - **W4 / QC1-P1 (Lean 4)** : `lake build`, `sorry_grep`, `#print axioms`, audit de fidélité d'énoncé (`lean-proof-gate`), exécution indépendante de l'auditeur DAG + test négatif.
     - **W1 (`anb-estimator` Rust)** : `cargo test --release` + réimplémentation Python indépendante sur la grille de calibration RSA-2048 & FeMoco-54.
     - **W3 (`DiSLOUTrajectories.jl` Julia)** : comparaison contre l'équation maîtresse exacte au point exceptionnel + ré-encadrement indépendant `Arblib.jl` / `python-flint`.
     - **W2 (Bosonic GKP & Crosstalk 2D)** : re-calcul indépendant Arb de la borne $\Phi_6^{\mathrm{amb,Sp}} \ge \Phi_6 \ge t_6 > 0$ + audit de l'anisotropie CPW.
     - **QC3 (`JEPA-QuantumLM` boucle fermée)** : évaluation aveugle **5 graines sur Machine A (CPU)** par `T1-Verifier` ≠ `T1-JEPA-Trainer` (`val >= 16`, `test_ext >= 16`, vrais tests locaux, `||BAV₀ᵀ|| < 1e-5`, WikiText-2 + LAMBADA NLL `Δ <= +0,005` nat, audit fuite `difflib < 0,85`).
   - En cas de divergence : **arrêt immédiat**, consignation dans [`LL.md`](../LL.md), pas de fusion.
6. **Enregistrer le résultat** :
   - Archiver le rapport du vérificateur dans `verification/<id>_audit.md`.
   - Mettre à jour le tableau dans [`program/GOAL.md`](GOAL.md) et la table des itérations ci-dessous.
   - Commit atomique : `E<id>: <énoncé court> — proposed tier <X> (awaiting H-TIER)`.
7. **Contrôle des portes humaines** :
   - Ne jamais promouvoir un tier seul, ne jamais démarrer de VM GPU GCP sans **`H-GCP`**, ni pousser / ouvrir de PR externe (`Alice-Bob-SW/*`, `hf upload`) sans **`H-EXT` / `H-PUB`**.

---

## 2. Matrice des environnements d'exécution (à préparer après `H-GO-1` / `H-GCP`)

| Chantier | Machine / Ressource | Pile technique | Vérificateur objectif |
|---|---|---|---|
| **W4 / QC1-P1** | Machine A (CPU) | Lean `v4.34.1` + Mathlib `v4.34.1` (`d13f23b7`) ; Python 3.12 + `qualtran` (lecture seule de `Alice-Bob-SW/schar-code`) | Noyau Lean (`lake build` + `#print axioms`) + contrôle négatif DAG |
| **W1** | Machine A (CPU) | Rust (`cargo`, traits `resource_estimator` compatibles `anb-estimator` + noyau `frustopt`) ; Python 3.12 (double calcul) | `cargo test --release` + reproduction des points publiés (`2302.06639`, `2610.37839`, `2610.37840`) |
| **W3** | Machine A (CPU) | Julia 1.11+ (`QuantumToolbox.jl`, `DiSLOUTrajectories.jl`, `Arblib.jl` / `IntervalArithmetic.jl`) | Équation maîtresse exacte + encadrement d'intervalles |
| **W2** | Machine A (CPU) | Rust (`frustopt` sur $\mathbb{H}_3$) + Python `python-flint` (Arb) | Arithmétique de boules Arb avec queues analytiques bornées |
| **QC3 — Inférence, Oracles & Harvest** | **Machine A (CPU · auto-stop en fin de lot cloud via `scripts/vm_autostop_guard.sh --role cpu`, 0 GPU)** | Ollama (`OLLAMA_NUM_GPU=0`, `Q4_K_M`) / HiveMind FastAPI `:8094` (**Sparse Top-2 + `TSV-M`**) + Qiskit `2.6.2`, Stim `1.16.0`, QuTiP `5.3.1`, Qualtran, Lean/Rust/Julia | Oracles déterministes (`Operator.equiv`, `DETECTOR`, CPTP, `8/8` vrais tests) + audit `difflib < 0,85` + éval aveugle 5 graines |
| **QC3 — Entraînement `ker(V_0)`** | **Machine B (VM GCP Spot NVIDIA T4 16 Go, `SM 7.5`, séparée · porte `H-GCP` · auto-stop `vm_autostop_guard.sh --role gpu`)** | `n1-standard-4/8 + 1× T4` (`NF4 + FP16 GradScaler`, jamais `BF16`), `Qwen2.5-Coder-7B` gelé, `mid_top12` (`16..27`), Stage A JEPA+`SIGReg` / Stage B RFT / Stage C DPO (`kl_beta >= 0,25`), `EXIT` trap auto-shutdown (hook `--gpu l4` pré-août 2027) | `||BAV₀ᵀ|| < 1e-5`, WikiText/LAMBADA `Δ <= +0,005` nat, sélection uniquement sur `val >= 16` |
| **QC4 — Astrolabe-QEC $E_8$, FPGA & Axes 1–2** | **Machine A (CPU auto-stop) + Machine B GPU Spot auto-stop uniquement si `Dynamiqs` GPU (`H-GCP`)** | Lean `v4.34.1` + rejeu `nanoda` (`Agora-LeanMaster`), Rust `#![no_std]` (`RunuX`), `Yosys + nextpnr`, `Felis` (`qiskit-alice-bob-provider`), `Dynamiqs`, `Pulser` + `GUDHI` | Noyau Lean + `nanoda`, fuzzer contre-factuel `100 %`, rapport FPGA `0 DSP / 0 FPU`, contrôle négatif $\beta_1(C_6=0)=0$ |

---

## 3. Journal des itérations

| # | Date | Échelon | Agent producteur | Agent vérificateur | Résultat |
|---|---|---|---|---|---|
| 0a | 2026-10-11 | `Q1-P0` | Claude | Claude (re-check) | Préparation QC Stream 1, 73 papiers, Chroma (`qc_literature` 2 574 chunks, `qc_streams` 91 chunks). |
| 0b | 2026-12-14 | `QC2-P0` | Antigravity (`T0-Architect`) | En attente revue humaine (`H-GO-1`) | Scan local + `Alice-Bob-SW` + veille fin 2026 ; étude QC2 Saclay/Polytechnique, roadmap unifiée, gouvernance `AGENTS.md`, `GOAL.md`, `LOOP.md`, `LL.md` (aucune implémentation de code). |
| 0c | 2026-12-14 | `QC3-P0` | Antigravity (`T0-Architect`) | En attente revue humaine (`H-GO-1` / `H-GCP`) | Design de la boucle fermée `JEPA-QuantumLM` (Machine A CPU inférence/oracles réels QC1+QC2 ↔ Machine B VM GCP Spot T4 séparée `NF4+FP16` + plan pré-EoS T4 août 2027), intégrée dans `ROADMAP.md`, `GOAL.md`, `LOOP.md`, `AGENTS.md` (aucun code ni GPU lancé). |
| 1a | 2026-12-14 | `QC2-P1` (`Q2-01`..`Q2-04`) | `T1-Lean-Prover` | `T1-Verifier` (sous-agent isolé) | Tag `prereg/qc2-P1` (`2c5fc9c`) ; preuve Lean 4.34.1 `DelayedMBU.lean` (`0 sorry`, axiomes ⊆ `{propext, Classical.choice, Quot.sound}`) ; auditeur DAG `schar-code` (`4,81×` réduction `Phaseup`, `FINDING-SCHAR-01`, `7/7` pytest) & portabilité FeMoco → **`PASS (proposed tier A + B/N — awaiting H-TIER)`** ([`QC2-P1_audit.md`](../verification/QC2-P1_audit.md)). |
| 1b | 2026-12-14 | `QC2-P2` (`Q2-05`..`Q2-07`) | `T1-Rust-Estimator` | `T1-Verifier` (`verify_cat_minimax_independent.py`) | Tag `prereg/qc2-P2` (`2c5fc9c`) ; crate Rust `solvers/cat_minimax/` (`12/13` ancres 2026 à `0,00 %`, 13e à `0,09 % <= 5 %`, accord Python indépendant `4,25e-10 < 1e-9`) & regret minimax $\Phi_{\text{chip}}(\Lambda)$ → **`PASS (proposed tier N ; gamma_gate Tier C — awaiting H-TIER)`** ([`QC2-P2_audit.md`](../verification/QC2-P2_audit.md)). |
| 1c | 2026-12-14 | `QC3-Q1` (`Q3-01`..`Q3-02`) | `T1-Oracle-Harvester` | `T1-Verifier` (sous-agent isolé, CPU) | Tag `prereg/QC3-Q1` (`2c5fc9c`) ; vrais tests locaux `3/3` ; catalogue Amendement Q1 `64` tâches (`32/16/16`, `64/64` pass, `64/64` rejets, `0` fuite `>= 0,85`, max `0,8024`) ; shard CPU 2 tours scellé SHA-256 + spec T4 verrouillée `H-GCP` (`0,0 h` GPU) → **`PASS (proposed tier N — awaiting H-TIER)`** ([`QC3-Q1_audit.md`](../verification/QC3-Q1_audit.md)). |
| 2a | 2026-12-14 | `QC2-P3` (`Q2-08`..`Q2-10`) | `T1-Julia-DiSLOU` | `T1-Verifier` (`verify_dislou_w3_independent.py`) | Tag `prereg/qc2-P3` (`51c2e77`) ; module Julia 1.11.4 `solvers/dislou_schur/` (`124/124` tests, surcoût `1,20 % < 5 %`, erreur EP chiral `7,15e-16 < 1e-4`, `15/15` intervalles de premier passage vérifiés en boules `acb_mat.exp` 256/512 bits sur $u \in [10^{-15}, 1 - 10^{-15}]$, borne Layer-III `0,0140 <= 0,0696 < 0,25`, benchmark Krylov/Quantics) → **`PASS (proposed tier B + N/L — awaiting H-TIER)`** ([`QC2-P3_audit.md`](../verification/QC2-P3_audit.md)). |
| 2b | 2026-12-14 | `QC2-P4` (`Q2-11`..`Q2-13`) | `T1-Bosonic-Geometer` | `T1-Verifier` (`verify_bosonic_w2_independent.py`) | Tag `prereg/qc2-P4` (`51c2e77`) ; certificat Arb 256 bits + Poor–Yuen 2006 ($\gamma_6' = \sqrt{8/3}$) de $\Phi_6^{\mathrm{amb,Sp}}([1/40, 40]) \ge 0,4846165308977309 > 0$ (concordance `mpmath` 100 dps à `2,90e-17`) ; recherche minimax Siegel $\mathbb{H}_3$ (`2,6395` vs `5,0309` $A_2^{\oplus 3}$ et `6,5695` $\mathbb{Z}^6$, `FINDING-W2-01` noté en `LL-12`) ; crosstalk 2D $N \in \{64, 256, 758, 2000\}$ + contrôle négatif CPW → **`PASS (proposed tier B + N/L — awaiting H-TIER)`** ([`QC2-P4_audit.md`](../verification/QC2-P4_audit.md)). |
| 2c | 2026-12-14 | `QC1-P4` (`P4.2`, `Q2-14`, `Q2-15`, `QC3` `6/6`) | `T1` / `T0-Architect` | `T1-Verifier` (sous-agent isolé, CPU) | Tag `prereg/qc1-P4` (`51c2e77`) ; callback Qiskit 2.6 `solvers/qiskit_floor_callback/` (`0 %` faux positifs, `100 %` détection ZNE, vérif analytique Lorenz–Hardy–Zucker `+2,83e-9` & `+7,53e-9`, `46,8×` plus rapide que 2-RDM LP 36q) ; patch local `qiskit-alice-bob-provider` #81 (`git apply --check` vert sur `d23875d5`, `0` écriture externe) ; notes Saclay [`NOTE_A`](../docs/NOTE_A_SACLAY_LMF_DELAYED_MBU.md) & [`NOTE_B`](../docs/NOTE_B_SACLAY_QUANTIC_CAT_BOSONIC.md) ; boucle `QC3` `6/6` suites réelles vertes → **`PASS (proposed tier N / A-cond — awaiting H-TIER & H-EXT)`** ([`QC1-P4_audit.md`](../verification/QC1-P4_audit.md)). |
| 3a | 2026-12-14 | `QC1-P1` (`P1.1`..`P1.4`) | `T1-Lean-Prover` / `T0` | `T1-Verifier` (sous-agent isolé) | Fusion PRs #3/#2/#1 dans `worktree-qc-stream1-prep` ; tag `prereg/qc1-P1` (`022d934`) ; preuve Lean 4.34.1 `CatCircuits/GatedImageCM.lean` (`0 sorry`, `0` octet modifié dans `DelayedMBU.lean`, axiomes ⊆ `{propext, Classical.choice, Quot.sound}`, positivité des dérivées formelles Riesz-$2m$ et Coulomb demi-entier `P1.2` + différences finies de Bernstein + contrôle négatif Rydberg-dressing `g''(1/2) = -128/81 < 0`) ; audit croisé [`QC1_P1_AUDIT_AND_GATE_BRIDGE.md`](../docs/QC1_P1_AUDIT_AND_GATE_BRIDGE.md) (`triangular-uo` `8d591d72`, `QuantumFluids` `bc28e1e1`, `T1` ouvert → `A-cond`) → **`PASS (proposed tier A / A-cond — awaiting H-TIER)`** ([`QC1-P1_audit.md`](../verification/QC1-P1_audit.md)). |
| 3b | 2026-12-14 | `QC1-P2` (`P2.1`..`P2.4`) | `T1-Rust-Estimator` | `T1-Verifier` (`verify_riesz6_p2_independent.py`) | Tag `prereg/qc1-P2` (`022d934`) ; crate Rust `solvers/riesz6/` ($C_6 = 2\pi \times 862\,690\text{ MHz}\cdot\mu\mathrm{m}^6$, $a_{\mathrm{fine}} = 4{,}5\,\mu\mathrm{m}$, exact `2^K` & BnB, réduction `-3,5416 %` $A_2$ vs brique `2:1` sur $\mathbb{Z}^2$ et `-11,11 %` vs carré $2\times 2$, SA/PT Rønnow `TTT_99`, rampe AHS Strang `N=12000` `P_target = 99,06 % >= 70 %` vs `0,074 %` diabatique, `0` violation de plancher ; `FINDING-QC1-P2-01` résolu en `LL-13`, accord `DOP853` ordre 8 à `2,43e-6 < 1e-5`) → **`PASS (proposed tier N — awaiting H-TIER)`** ([`QC1-P2_audit.md`](../verification/QC1-P2_audit.md)). |
| 3c | 2026-12-14 | `QC1-P3`, `QC1-P5` & `QC3` (`8/8`) | `T1` / `T1-Oracle-Harvester` | `T1-Verifier` (`verify_gated_p3_independent.py`) | Tag `prereg/qc1-P3` (`022d934`) ; certificats Arb 256 bits `solvers/gated_envelope/` avec queues de Voronoï exactes sur $d \in \{0{,}2, 0{,}5, 1{,}0, 2{,}0, 5{,}0\}$ (`30/30` inclusions strictes `mpmath` 80 dps, écart Madelung Bonsall–Maradudin `1,86e-6`, cisaillement $C_{44}$ + queue IBP `LL-14`, garde Lindemann/F11) ; note [`NOTE_C_QC1_LAYOUTS_AND_DEFECTS.md`](../docs/NOTE_C_QC1_LAYOUTS_AND_DEFECTS.md) ; boucle `QC3` portée à **`8/8` vraies suites locales exécutées** + shard additif Vague 3 scellé SHA-256 (`a2db409c...`, `difflib <= 0,4818 < 0,85`, `0,0 h` GPU) → **`PASS (proposed tier B / N / L / A-cond — awaiting H-TIER)`** ([`QC1-P3_audit.md`](../verification/QC1-P3_audit.md)). |
| 4a | 2026-12-14 | `QC4-P0` (`Q4-01`..`Q4-08`) + Auto-Stop VM | Antigravity (`T0-Architect`) | Noyau Lean `v4.34.1` (`--stdin`, `LL-16`) + revue humaine (`H-GO-3`) | Spécification [`docs/QC_STREAM4_FRUSTRATION_OPTIMIZED_QUANTUM.md`](../docs/QC_STREAM4_FRUSTRATION_OPTIMIZED_QUANTUM.md) (*Le Quantum Optimisé par Frustration* : Pont $^4\mathrm{He}$/Pr H. Godfrin, quarantaine épistémique, Axes 1–3, `Astrolabe-QEC` $E_8$ `0-DSP` LUT `{0,1,4,9,16}` + `Astrolabe-Cat-LLR`, passerelles ENS & Polytechnique `X`) ; interception & correction `sorryAx` sur `sum_flipCoord` (`LL-16`, `lean/` non modifié avant `H-GO-3`) ; garde d'extinction automatique CPU & GPU [`scripts/vm_autostop_guard.sh`](../scripts/vm_autostop_guard.sh) + arrêt de tous les sous-agents actifs. |
| 4b | 2026-12-14 | `QC4-P1` (`Q4-01`..`Q4-03`, Niveau 1 Temporel 8 tranches) | `T1-Lean-Prover` + `T1-FPGA-NoStd` | `T1-Verifier` ([`verify_astrolabe_e8_independent.py`](../verification/verify_astrolabe_e8_independent.py)) | Tag `prereg/qc4-P1` (`3db7676`) ; compilation Lean `v4.34.1` de `QuantumFrustration_Piste3_E8_QEC.lean` (`18` thms) et `AstrolabeQEC_Temporal8_E8.lean` (`35` thms : `decodeE8Int` `0` mult, `decodeE8Int_optimal`, `decodeE8Int_restores_single_slice_glitch`, séparabilité des sauts & contrôle négatif de permutation `53/53` audités, `0 sorry`) ; `3/3` figures PNG 300 DPI + SVG ; crate Rust `#![no_std]` (`median = 95,81 ns << 1 000 ns`, `5 000/5 000` accord force brute $E_8$) ; banc Lindblad 2-photons 8 tranches (`SHA-256: f0d55b5f...`, accord SciPy `expm` `4,30e-7`, réduction LER `652×`, F1 saut `0,9977` $\to$ `0,0531` sous permutation `NC-QC4-02`) → **`PASS (proposed tier A + B/N [Tier X] — awaiting H-TIER)`** ([`QC4-P1_audit.md`](../verification/QC4-P1_audit.md)). |
