# GOAL — Programme SocrateAI Quantum Computing (QC Streams 1–3 : Hardware, Alice & Bob, `JEPA-QuantumLM`)

**Dernière mise à jour :** 2026-12-14  
**État courant :** **Portes locales `H-GO-1` et `H-GO-2` exécutées par le propriétaire (2026-12-14). Vague 1 (`Q2-01`..`Q2-07`, `Q3-01`..`Q3-02` CPU) et Vague 2 + passerelles locales (`Q2-08`..`Q2-15`, `Q1-P4.2`) implémentées et auditées avec succès par `T1-Verifier` (`awaiting H-TIER`). Les runs GPU cloud T4 (`H-GCP`), promotions de tier (`H-TIER`) et actions externes (`H-EXT`/`H-PUB`) demeurent strictement verrouillés.**

**But global.** Produire des contributions mathématiques, formelles (Lean 4) et numériques certifiées (Rust / Julia / Arb) de niveau recherche, directement vérifiables et utiles à **Alice & Bob** et à l'écosystème **Paris-Saclay / École Polytechnique / Inria**, sans surdéclarer aucun tier épistémique.

**Mesure de progrès.** Nombre d'échelons clos (Tier A sans `sorry`, Tier B certifié Arb, ou Tier N/L reproductible avec contrôle négatif), chacun audité par un **agent vérificateur indépendant** (`Producteur ≠ Vérificateur`) puis validé par le propriétaire.

---

## 1. Échelons — QC Stream 2 (Alice & Bob · Paris-Saclay / École Polytechnique)

| ID | Chantier | Échelon (objectif précis) | Tier visé | Producteur | Vérificateur | Critère de clôture | Budget | État (2026-12-14) |
|---|---|---|---|---|---|---|---|---|
| **`Q2-00`** | Entrée externe | Auditer `sDPrg/deposit/25190802` et l'intégrer dans l'étude QC2 | L | `T0-Architect` | `T1-Verifier` | Source accessible lue, chiffres/équations vérifiés, étude mise à jour | 1 | **bloqué (404 public Zenodo — attente lien/PDF)** |
| **`Q2-01`** | W4 (`schar-code`) | Pré-enregistrer `prereg/QC2-P1.json` et figer les énoncés Lean dans `lean/CatCircuits/DelayedMBU.lean` | A (énoncés) | `T0-Architect` | `T1-Verifier` + Humain (`H-TIER`) | Tag `prereg/qc2-P1` (`2c5fc9c`) + énoncés proposés pour verrouillage `H-TIER` | 1 | ✅ **clos — `proposed tier A (awaiting H-TIER)`** ([`QC2-P1_audit.md`](../verification/QC2-P1_audit.md)) |
| **`Q2-02`** | W4 (`schar-code`) | Prouver `mx_commutes_diag_ctrl`, `phaseup_merge_xor`, `delayed_mbu_phase_equiv` (+ `underflow_xor_phasefix_equiv`) en Lean 4 **inconditionnel** | **A** | `T1-Lean-Prover` | `T1-Verifier` | `lake build` vert (Lean 4.34.1), 0 `sorry`, `#print axioms` ⊆ `{propext, Classical.choice, Quot.sound}` | 4 | ✅ **clos — `proposed tier A (awaiting H-TIER)`** ([`QC2-P1_audit.md`](../verification/QC2-P1_audit.md)) |
| **`Q2-03`** | W4 (`schar-code`) | Auditeur statique DAG Qualtran sur les 4 sous-routines `delayed_mbu` + contrôles négatifs | B / N | `T1-Lean-Prover` | `T1-Verifier` | 4/4 sous-routines vérifiées (`4,81×` réduction `Phaseup`, `FINDING-SCHAR-01` isolé), 100 % contrôles négatifs rejetés (`7/7` pytest) | 2 | ✅ **clos — `proposed tier B/N (awaiting H-TIER)`** ([`QC2-P1_audit.md`](../verification/QC2-P1_audit.md)) |
| **`Q2-04`** | W4 (FeMoco) | Vérifier la portabilité du lemme `delayed_mbu` sur `SelectSwap`/`Phaseup` de `arXiv:2610.37840` | A / L | `T1-Lean-Prover` | `T1-Verifier` | Tableau d'adéquation préconditions vs §V.1–V.2 de `2610.37840` (`4` couvertes, `2` frontières adjointes non fusionnées) | 2 | ✅ **clos — `proposed tier A/L (awaiting H-TIER)`** ([`QC2-P1_audit.md`](../verification/QC2-P1_audit.md)) |
| **`Q2-05`** | W1 (`anb-estimator`) | Pré-enregistrer `prereg/QC2-P2.json` ; généraliser `CatQubitParams` $(\kappa_1/\kappa_2, p_X^{\text{sat}}, 1/\kappa_2)$ + traits `LdpcCatCode` & `ElevatorConcatCode` | N / C | `T1-Rust-Estimator` | `T1-Verifier` | Tag `prereg/qc2-P2` (`2c5fc9c`) + `cargo test --release` vert + reproduction `tests/paper_examples.rs` (`126 260` & `13 427` qubits) | 3 | ✅ **clos — `proposed tier N/C (awaiting H-TIER)`** ([`QC2-P2_audit.md`](../verification/QC2-P2_audit.md)) |
| **`Q2-06`** | W1 (`anb-estimator`) | Calibration croisée RSA-2048 (`2610.37839`), ECDLP-256 et FeMoco-54/76 (`2610.37840`) | N | `T1-Rust-Estimator` | `T1-Verifier` (Python) | Écart ≤ 0,09 % (≤ 5 %) sur les 13 points publiés ; double calcul Rust vs Python concordant à `4,25e-10 < 1e-9` | 2 | ✅ **clos — `proposed tier N (awaiting H-TIER)`** ([`QC2-P2_audit.md`](../verification/QC2-P2_audit.md)) |
| **`Q2-07`** | W1 (`anb-estimator`) | Moteur **Dual-Scale Minimax Regret** $\Phi_{\text{chip}}(\Lambda)$ (`frustopt`) : architectures robustes Carbon/Oxygen sur $[T_X = 1{,}2\text{ h}, 200\text{ ans}]$ | N / C | `T1-Rust-Estimator` | `T1-Verifier` | Frontière de regret reproductible (`out_wave1_minimax_report.json`) + sensibilité $\gamma_{\text{gate}} \in [1, 3]$ Elevator (Tier C explicite) | 3 | ✅ **clos — `proposed tier N (gamma_gate Tier C — awaiting H-TIER)`** ([`QC2-P2_audit.md`](../verification/QC2-P2_audit.md)) |
| **`Q2-08`** | W3 (`DiSLOU`) | Pré-enregistrer `prereg/QC2-P3.json` ; implémenter le dispatch hybride Diagonal / **Schur ordonné** (`ordschur!`) en Julia 1.11.4 | N | `T1-Julia-DiSLOU` | `T1-Verifier` (`acb_mat.exp` / `qutip`) | Tag `prereg/qc2-P3` (`51c2e77`) ; surcoût `1,20 % < 5 %` hors EP ; erreur `7,15e-16 < 1e-4` sur EP chiral ($\kappa_1(V) \ge 2\cdot 10^9$ & $\infty$) | 3 | ✅ **clos — `proposed tier N (awaiting H-TIER)`** ([`QC2-P3_audit.md`](../verification/QC2-P3_audit.md)) |
| **`Q2-09`** | W3 (`DiSLOU`) | Borne dissipative Layer-III de Duhamel–Schur + mode `:certified` (boules MPFR 400 bits / vérif `acb_mat.exp` 256–512 bits) sur `first_passage` | **B** | `T1-Julia-DiSLOU` | `T1-Verifier` (`python-flint`) | `15/15` (100 %) intervalles `[t_lo, t_hi]` ($u \in [10^{-15}, 1 - 10^{-15}]$) inclus strictement dans Arb ; borne Layer-III `0,0140 <= 0,0696 < 0,25` sur chat 2-modes §5.2 (`3,55e-15` accord Schur) | 3 | ✅ **clos — `proposed tier B (awaiting H-TIER)`** ([`QC2-P3_audit.md`](../verification/QC2-P3_audit.md)) |
| **`Q2-10`** | W3 (`DiSLOU`) | Note d'architecture + benchmark mémoire Krylov-Schur / Quantics-MPS (`arXiv:2605.27515`) pour $|\alpha|^2 \in \{10, 20, 30\}$ | N / L | `T1-Julia-DiSLOU` | `T1-Verifier` | Courbes mémoire/temps reproductibles (`< 25 %` mémoire Quantics-MPO dès $d = 256$) + [`solvers/dislou_schur/README.md`](../solvers/dislou_schur/README.md) | 2 | ✅ **clos — `proposed tier N/L (awaiting H-TIER)`** ([`QC2-P3_audit.md`](../verification/QC2-P3_audit.md)) |
| **`Q2-11`** | W2-A (Bosonic GKP) | Pré-enregistrer `prereg/QC2-P4.json` ; preuve & certificat Arb 256 bits de l'obstruction GKP 3-modes **$\Phi_6^{\mathrm{amb,Sp}}([1/40, 40]) \ge t_6 > 0$** | **B** | `T1-Bosonic-Geometer` | `T1-Verifier` (`mpmath` 100 dps) | Tag `prereg/qc2-P4` (`51c2e77`) ; $t_6 = 0,4846165308977309 > 0$ via Poor–Yuen 2006 ($\gamma_6' = \sqrt{8/3}$) + queues analytiques Arb (accord `2,90e-17` avec `mpmath` 100 dps) | 4 | ✅ **clos — `proposed tier B (awaiting H-TIER)`** ([`QC2-P4_audit.md`](../verification/QC2-P4_audit.md)) |
| **`Q2-12`** | W2-A (Bosonic GKP) | Recherche minimax sur l'espace de Siegel $\mathbb{H}_3$ ($\mathrm{Sp}(6, \mathbb{R})$, 12 paramètres) + tableau unifié $m \in \{1,2,3,4\}$ ($A_2, D_4, \Lambda_{\mathrm{Sp},6}^\star, E_8$) | N / L | `T1-Bosonic-Geometer` | `T1-Verifier` | $\|B^\top J B - J\|_\infty = 1,29\cdot 10^{-15}$, regret `2,6395` battant $A_2^{\oplus 3}$ (`5,0309`, `-47,5 %`) et $\mathbb{Z}^6$ (`6,5695`, `-59,8 %`) + sweep $\sigma \in [0{,}15, 0{,}60]$ | 3 | ✅ **clos — `proposed tier N/L (awaiting H-TIER)`** ([`QC2-P4_audit.md`](../verification/QC2-P4_audit.md)) |
| **`Q2-13`** | W2-B (Puce 2D $A_2$) | Étude finie-$N$ ($N \in \{64, 256, 758, 2000\}$) du crosstalk $A_2$ vs $\mathbb{Z}^2$ ($1/r^3$ vertical, $e^{-r/\xi}$, Bessel $K_0$, **contrôle négatif anisotropie CPW**) | N / L | `T1-Bosonic-Geometer` | `T1-Verifier` | À $N = 758$ : `-25,79 %` pic voisin ($a/\xi = 4$), `-29,93 %` somme cœur ($a/\xi = 10$), degré max `6` (`2401.09541`), inversion CPW détectée (`LL-04`) | 2 | ✅ **clos — `proposed tier N/L (awaiting H-TIER)`** ([`QC2-P4_audit.md`](../verification/QC2-P4_audit.md)) |
| **`Q2-14`** | Passerelles | Màj litreview QC1 (`2611.06278`, `2609.17356`), PRs design `CryptoShield#8` & `FrustratedOptimality#1`, patch local `qiskit-alice-bob-provider` #81 | L / N | `T2-Grind` / `T1` | `T1-Verifier` | Patch local [`qiskit_alice_bob_provider_issue81.patch`](../solvers/qiskit_floor_callback/patches/qiskit_alice_bob_provider_issue81.patch) validé par `git apply --check` sur `d23875d5` (`0` écriture externe GitHub, `H-EXT` intacte) | 2 | ✅ **clos en local — `proposed tier N (awaiting H-TIER & H-EXT)`** ([`QC1-P4_audit.md`](../verification/QC1-P4_audit.md)) |
| **`Q2-15`** | Valorisation Saclay | Rédaction de 2 notes techniques auto-portantes : [`NOTE_A`](../docs/NOTE_A_SACLAY_LMF_DELAYED_MBU.md) (W4 pour LMF/QUACS + Alice & Bob) & [`NOTE_B`](../docs/NOTE_B_SACLAY_QUANTIC_CAT_BOSONIC.md) (W1+W2+W3 pour QUANTIC/IP Paris/Alice & Bob) | L / A / B | `T0-Architect` | `T1-Verifier` + Humain | 2 notes complètes avec tiers explicites, `0` vocabulaire interdit, reproductibilité 1-commande | 3 | ✅ **clos en local — `awaiting H-TIER / H-EXT`** ([`QC1-P4_audit.md`](../verification/QC1-P4_audit.md)) |
| **`Q2-16`** | Upstream / Outreach | Ouverture des PRs vers `Alice-Bob-SW/*`, prise de contact Saclay / Polytechnique / Alice & Bob, dépôt Zenodo | — | Humain + `T0` | Humain | **Accord explicite `H-EXT` et `H-PUB`** | — | **bloqué : portes `H-EXT` / `H-PUB`** |

---

## 2. Échelons — QC Stream 3 (`JEPA-QuantumLM` boucle fermée : CPU Inference/Oracles ↔ GCP VM T4 Trainer)

Détails & budget matériel dans [`docs/QC_STREAM3_JEPA_QUANTUMLM_LOOP.md`](../docs/QC_STREAM3_JEPA_QUANTUMLM_LOOP.md). Baseline vérifiée (`2026-12-13`, 5 graines) : `51,41 / 100` publié dont `15` pts présence fichiers, **`36,41 / 85` dépendant du modèle**.

| ID | Phase | Échelon (objectif précis) | Machine | Tier visé | Producteur | Vérificateur | Critère de clôture | Budget | État (2026-12-14) |
|---|---|---|---|---|---|---|---|---|---|
| **`Q3-01`** | Hygiène & Prereg | Remplacer les 15 pts `local_checks` par **`6/6` vraies suites exécutées** (Lean 4, Rust, Qualtran, Julia 1.11, Arb, Qiskit 2.6) ; purger `rx_decomp_*` (`< 0,85`) ; figer Amendement Q1 (`32/16/16`) | **CPU** | N / L | `T1-Oracle-Harvester` / `T0` | `T1-Verifier` | Tag `prereg/QC3-Q1` (`2c5fc9c`) + `6/6` suites locales vertes (`145s`) + manifeste SHA-256 (`5f18c3cf...`) + `64/64` oracles vérifiés + 0 fuite `>= 0,85` | 2 | ✅ **clos — `proposed tier N (awaiting H-TIER)`** ([`QC3-Q1_audit.md`](../verification/QC3-Q1_audit.md), [`QC1-P4_audit.md`](../verification/QC1-P4_audit.md)) |
| **`Q3-02`** | Récolte CPU | Pipeline inférence CPU (`OLLAMA_NUM_GPU=0` / `:8094`, **Sparse Top-2 + `TSV-M`**) + boucle 2 tours (`Turn-1 → Oracle Qiskit/Stim/QuTiP/Qualtran/QC1–QC2 → Turn-2`) + spec T4 déclarative | **CPU** | N | `T1-Oracle-Harvester` | `T1-Verifier` | Shard SHA-256 vérifié (`1a9b28e7...`, `32/32` réparations 2 tours + View A' vérifiées, `0,0 h` GPU) + config T4 verrouillée `H-GCP` | 2 | ✅ **clos — `proposed tier N (awaiting H-TIER)`** ([`QC3-Q1_audit.md`](../verification/QC3-Q1_audit.md)) |
| **`Q3-03`** | Runner T4 | Préparer & tester à sec (15 min) le runner GCP Spot T4 séparé (`NF4 + FP16 GradScaler`, logprobs réf. précalculés, `ker(V_0)` `mid_top12`, checkpoint GCS / 25 steps, `EXIT` trap auto-shutdown, flag `--gpu l4`) | **GCP T4** | N | `T1-JEPA-Trainer` | `T1-Verifier` | Pic VRAM `<= 13,5 Go`, reprise Spot testée, arrêt auto vérifié | 1 (`<= 15 min` GPU) | **bloqué : porte `H-GCP`** |
| **`Q3-04`** | Cycle Q1 | Entraîner Amendement Q1 sur GCP Spot T4 (Stage A JEPA+`SIGReg`, Stage B RFT, Stage C DPO/DAPO `kl_beta >= 0,25`, zéro GRPO en ligne) + éval aveugle **5 graines** sur CPU | **GCP T4 → CPU** | **N** | `T1-JEPA-Trainer` | `T1-Verifier` (CPU) | `||BAV₀ᵀ|| < 1e-5`, prose `Δ <= +0,005` nat, gain strict sur `val >= 16` & non-régression `test_ext >= 16`, rapport complet `/85` + vrais tests | `<= 2,5 h` GPU (`~$0,50` Spot) | bloqué (`Q3-03`, `H-GCP`) |
| **`Q3-05`** | Boucle fermée | Cliquet monotone → déploiement CPU `quantum_p0` (`Sparse Top-2 + TSV-M` + GGUF `Q4_K_M`) comme proposeur `T2-Grind` dans QC1/QC2 + récolte continue des nouveaux échelons clos (cible long terme `>= 80 / 100` honnête) | **CPU ↔ GCP T4** | N | `T1-Oracle-Harvester` + `T1-JEPA-Trainer` | `T1-Verifier` | Rétroaction vérifiée sur `>= 1` jalon QC1/QC2 réel, coût `<= $15/mois` | Continu (`<= $15/mois`) | bloqué (`Q3-04`, `H-TIER`) |
| **`Q3-06`** | Publication | Carte de modèle, export HF (`callensxavier/jepa-quantumlm-v2`) et archive Zenodo | — | N / L | `T0-Architect` | Humain | **Accord explicite `H-TIER` et `H-PUB`** | — | **bloqué : portes `H-TIER` / `H-PUB`** |

---

## 3. Rappel des échelons — QC Stream 1 (Planar Universal Optimality → Hardware)

Détails dans [`docs/QC_STREAM1_WORKFLOW.md`](../docs/QC_STREAM1_WORKFLOW.md).

| ID | Phase QC1 | Échelon résumé | Tier visé | État (2026-12-14) |
|---|---|---|---|---|
| `Q1-P0` | P0 | Préparation, 73 papiers, Chroma `qc_literature` & `qc_streams` | L | ✅ fait (2026-10-11) |
| `Q1-P1` | P1 | Re-run `lean-proof-gate`, lemme image-charge simple plan (P1.2), pont `QuantumFluids` (P1.3), hypothèse Rydberg $C_6/r^6$ (P1.4) | A-cond / A | ⏳ planifié (prochain lot Lean QC1) |
| `Q1-P2` | P2 | Benchmark de vérification Riesz-6 sur grille triangulaire (baselines Rust + émulation `braket_ahs` / `bloqade-analog`) | N | ⛔ non démarré |
| `Q1-P3` | P3 | Enveloppe d'exploitation sous grilles métalliques (cristaux Wigner/excitons + Lindemann) | A-cond / N | ⛔ non démarré |
| `Q1-P4` | P4 | Borne tore $A_2$-commensurable Arb + callback `check_reported_energy` Qiskit 2.6 (`EstimatorV2`) vs 2-RDM LP ($N \in \{4, 6, 9\}$) | A-cond / N | ✅ **P4.2 clos en local — `proposed tier N / A-cond (awaiting H-TIER)`** ([`QC1-P4_audit.md`](../verification/QC1-P4_audit.md)) |
| `Q1-P5` | P5 | Notes courtes géométrie/color-codes et défauts D3 (sans surdéclarer anyons) | L / A-cond | ⛔ basse priorité |

---

## 4. Portes humaines (jamais franchies par un agent seul)

| Porte | Périmètre verrouillé |
|---|---|
| **`H-GO-1`** | Autorisation de démarrer l'implémentation de la **Vague 1** (`Q2-01`..`Q2-07`, `Q2-14`, `Q1-P1`, `Q3-01`..`Q3-02` CPU). |
| **`H-GO-2`** | Autorisation de démarrer l'implémentation de la **Vague 2** (`Q2-08`..`Q2-13`). |
| **`H-GCP`** | Autorisation de lancer/provisionner la **VM GCP Spot NVIDIA T4** (ou migration L4) pour `Q3-03`..`Q3-05`, dans le plafond `<= 2,5 h/cycle` et `<= $15/mois`. |
| **`H-TIER`** | Toute promotion de tier (`C → N/B`, `B → A`), tout changement de sens d'un énoncé Lean figé, ou toute promotion de checkpoint `JEPA-QuantumLM`. |
| **`H-EXT`** | Toute interaction externe : fork/PR/issue sur `Alice-Bob-SW/*`, e-mail ou présentation à Alice & Bob, LMF, Inria QUANTIC, École Polytechnique / Quantum-Saclay. |
| **`H-PUB`** | Release GitHub, DOI Zenodo, dépôt arXiv, `hf upload` (`callensxavier/*`), choix d'auteurs et de licence. |
| **`H-DEL`** | Suppression de fichiers ou de caches (`rm -rf` interdit). |

---

## 5. Critères d'arrêt automatiques

1. **5 itérations sans échelon clos** sur un chantier QC1/QC2 → gel de la branche et escalade à `T0-Architect` / propriétaire.
2. **2 cycles GCP T4 consécutifs sans gain sur validation disjointe (`>= 16` tâches)**, ou divergence `val` vs `test_ext` (`> 15 pts`, leçon B1), ou violation `||BAV₀ᵀ|| >= 1e-5` / dérive prose `> +0,005` nat → arrêt immédiat de la boucle QC3 et diagnostic dans [`LL.md`](../LL.md).
3. **Écart non résolu entre deux chemins indépendants** (Rust vs Python, f64 vs Arb, Qualtran vs Lean, ou erreur $> 5\%$ sur un point publié d'Alice & Bob) → arrêt immédiat + diagnostic consigné dans [`LL.md`](../LL.md).
4. **Découverte d'une contradiction ou d'un bug potentiel dans un dépôt `Alice-Bob-SW`** (ex. violation de commutation phase dans `schar-code`) → arrêt immédiat, double vérification indépendante locale, et escalade au propriétaire avant toute communication (`H-EXT`).
