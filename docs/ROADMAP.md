# ROADMAP — SocrateAI-Scientific-QuantumComputing

**Dernière mise à jour :** 2026-12-14  
**État global :** **Planifié et pré-enregistrable, non implémenté.** Aucun code de production (Lean, Rust, Julia, Python QPU) n'a encore été écrit dans ce dépôt.

Ce dépôt organise désormais **trois streams complémentaires** partageant les mêmes règles épistémiques ([`AGENTS.md`](../AGENTS.md)) et la même boucle opérationnelle ([`program/GOAL.md`](../program/GOAL.md), [`program/LOOP.md`](../program/LOOP.md)) :

| Stream | Objet | Statut (2026-12-14) | Document de référence |
|---|---|---|---|
| **QC Stream 1** | Optimalité universelle planaire → matériel quantique (Rydberg Riesz-6, cristaux de Wigner/excitons sous grilles métalliques, plancher VQE) | P0 ✅ (11 oct. 2026) ; P1–P5 ⛔ non démarrés | [`docs/QC_STREAM1_WORKFLOW.md`](QC_STREAM1_WORKFLOW.md) |
| **QC Stream 2** | **Dual-Scale, optimalité universelle & vérification formelle → Alice & Bob (Cat Qubits, LDPC/Elevator, DiSLOU, Shor/FeMoco)** et écosystème **Paris-Saclay / École Polytechnique** | **QC2-P0 ✅ (14 déc. 2026)** ; QC2-P1–P5 ⛔ planifiés, non implémentés | [`docs/QC_STREAM2_ALICE_BOB_STUDY.md`](QC_STREAM2_ALICE_BOB_STUDY.md) · [`docs/QC_STREAM2_WORKFLOW.md`](QC_STREAM2_WORKFLOW.md) |
| **QC Stream 3** | **Boucle fermée `JEPA-QuantumLM`** (`HiveMind` `ker(V_0)` ~40 Mo) : inférence & oracles réels QC1/QC2 sur **CPU** ↔ entraînement burst sur **VM GCP Spot NVIDIA T4 séparée** | **QC3-P0 ✅ (14 déc. 2026)** ; `Q3-01`–`Q3-06` ⛔ planifiés (`H-GO-1` / `H-GCP`) | [`docs/QC_STREAM3_JEPA_QUANTUMLM_LOOP.md`](QC_STREAM3_JEPA_QUANTUMLM_LOOP.md) |

---

## 1. Architecture des dépendances inter-streams

```mermaid
flowchart LR
    subgraph Upstream["Actifs SocrateAI & Littérature 2026"]
        UO["triangular-universal-optimality-lean\n(D1-D4, Tier A-cond)"]
        FO["FrustratedOptimality\n(Dual-Scale, frustopt, Arb)"]
        QF["QuantumFluids\n(52 thms dual-gate, Tier A)"]
        RS["rusty-SUNDIALS\n(qf-yukawa-crystal, Robertson Arb)"]
        AB["Alice-Bob-SW & ArXiv 2026\n(anb-estimator, DiSLOU, schar-code,\n2610.37839, 2610.37840, 2610.36067)"]
        HM["HiveMind JEPA-QuantumLM v1\n(ker(V_0) ~40 Mo, 36.41/85 mod.)"]
    end

    subgraph QC2["QC Stream 2 — Alice & Bob / Saclay-IP Paris"]
        W4["QC2-P1 (W4)\nLean 4 inconditionnel (Tier A)\ndelayed_mbu ≡ immediate_mbu\n+ Audit DAG schar-code"]
        W1["QC2-P2 (W1)\nDual-Scale Minimax anb-estimator\n(LDPC-cat + Elevator + p_X^sat)"]
        W3["QC2-P3 (W3)\nDiSLOUTrajectories.jl\nSchur ordonné + Enveloppes Arb"]
        W2["QC2-P4 (W2)\nGKP symplectique (Φ₆^amb,Sp > 0)\n+ Crosstalk 2D A2 flip-chip"]
        W5["QC2-P5\nPackaging, PRs upstream & Outreach\n(Porte humaine H-EXT)"]
    end

    subgraph QC1["QC Stream 1 — Matériel analogique & VQE"]
        Q1P1["QC1-P1\nAudit T1 + lemme image-charge"]
        Q1P2["QC1-P2..P4\nRiesz-6 Aquila, Enveloppe grilles,\nCallback plancher VQE"]
    end

    subgraph QC3["QC Stream 3 — Boucle fermée JEPA-QuantumLM"]
        CPU["Noeud CPU permanent\nInférence Sparse Top-2 + TSV-M\nOracles réels & Récolte 2 tours\nÉval aveugle 5 graines"]
        T4["VM GCP Spot T4 séparée\nEntraînement pur NF4+FP16 ker(V_0)\nJEPA+SIGReg · RFT · DPO (kl>=0.25)\nAuto-shutdown <= 2.5 h (H-GCP)"]
    end

    AB --> W4
    AB --> W1
    FO --> W1
    AB --> W3
    RS --> W3
    FO --> W2
    UO --> W2
    UO --> Q1P1
    QF --> Q1P1
    Q1P1 --> Q1P2
    Q1P2 --> W5
    W4 --> W5
    W1 --> W5
    W3 --> W5
    W2 --> W5
    HM --> CPU
    Q1P2 -->|"Tâches & oracles réels"| CPU
    W4 -->|"Oracles Qualtran/Lean"| CPU
    W1 -->|"Tests Stim/Rust"| CPU
    W3 -->|"Tests QuTiP/Julia"| CPU
    CPU -->|"Shards SHA-256 vérifiés"| T4
    T4 -->|"Adapteur ~40 Mo validé"| CPU
    CPU -.->|"Proposeur T2-Grind (0 GPU)"| QC2
```

---

## 2. Planification par vagues (sans implémentation à ce stade)

L'ordonnancement privilégie les résultats **inconditionnels** et **directement vérifiables** qui répondent à des limites explicitement documentées par Alice & Bob, tout en bouclant progressivement l'amélioration de `JEPA-QuantumLM` sur ces environnements réels.

### Vague 0 — Préparation & Gouvernance ✅ (2026-12-14)
- [x] Scan local + GitHub (`xaviercallens`, `Alice-Bob-SW`) + veille math/QC sept.–déc. 2026 (`2610.37839`, `2610.37840`, `2610.36067`, `2601.10786`, `2611.06278`, `2609.17356`, `2609.37615`).
- [x] Étude scientifique et stratégie Paris-Saclay / École Polytechnique ([`docs/QC_STREAM2_ALICE_BOB_STUDY.md`](QC_STREAM2_ALICE_BOB_STUDY.md)).
- [x] Workflow détaillé QC2 ([`docs/QC_STREAM2_WORKFLOW.md`](QC_STREAM2_WORKFLOW.md)) + design callback Qiskit 2.x ([`docs/DESIGN_QISKIT_FLOOR_CALLBACK.md`](DESIGN_QISKIT_FLOOR_CALLBACK.md)).
- [x] Architecture & allocation de ressources QC3 boucle fermée `JEPA-QuantumLM` CPU ↔ GCP VM T4 ([`docs/QC_STREAM3_JEPA_QUANTUMLM_LOOP.md`](QC_STREAM3_JEPA_QUANTUMLM_LOOP.md)).
- [x] Gouvernance multi-agents ([`AGENTS.md`](../AGENTS.md), [`GEMINI.md`](../GEMINI.md), [`.agent/rules/qc-programme.md`](../.agent/rules/qc-programme.md)), tableau d'objectifs ([`program/GOAL.md`](../program/GOAL.md)), boucle autoresearch ([`program/LOOP.md`](../program/LOOP.md)) et journal d'erreurs ([`LL.md`](../LL.md)).
- [ ] **Jalon conditionnel `Q2-00`** : intégrer `sDPrg/deposit/25190802` dès réception du lien publié / PDF (actuellement 404 public Zenodo).

### Vague 1 — Crédibilité formelle, ingénierie immédiate & hygiène benchmark QC3 (Parallélisable : W4 + W1 + Q3-01/02) ⛔
> *Déclenchement : feu vert humain **H-GO-1** + commit des fichiers `prereg/QC2-P1.json`, `prereg/QC2-P2.json` et `prereg/QC3-Q1.json`.*

1. **QC2-P1 (W4 — Lean 4 inconditionnel sur `schar-code`)** — *Priorité 1* :
   - Zéro dépendance à `openai/math` ; cible **Tier A pur** (`propext`, `Classical.choice`, `Quot.sound`).
   - Produit : théorème `delayed_mbu_equiv_immediate_mbu` + auditeur DAG Python/Qualtran sur les 4 sous-routines de `Alice-Bob-SW/schar-code` + check de portabilité sur `SelectSwap`/`Phaseup` de FeMoco (`2610.37840`).
   - Passerelle académique directe : **LMF / QUACS (Univ. Paris-Saclay / ENS Paris-Saclay / Inria Saclay)**.
2. **QC2-P2 (W1 — Dual-Scale Minimax pour `anb-estimator`)** — *Priorité 1* :
   - Paramétrage continu $(\kappa_1/\kappa_2, p_X^{\text{sat}}, 1/\kappa_2)$, traits `LdpcCatCode` (`2401.09541`, ferme l'issue #1) et `ElevatorConcatCode` (`2601.10786`, coût portes logiques étiqueté Tier C).
   - Moteur de regret minimax à deux étages $\Phi_{\text{chip}}(\Lambda)$ calibré sur RSA-2048, ECDLP-256 et FeMoco-54/76.
   - Vérification indépendante : reproduction des points publiés de `2302.06639`, `2610.37839`, `2610.37840` avant tout calcul minimax.
3. **QC3-P1 (`Q3-01` & `Q3-02` — Hygiène benchmark & récolte CPU, zéro GPU)** — *Parallèle CPU* :
   - Remplacement des 15 pts factices de `local_checks` par de vrais tests exécutés (`pytest`, `cargo test`, `lake build`).
   - Purge `parametric_quantum:rx_decomp_*` (`0,81`) et séparation `bell_psi_minus` ↔ `phi_minus_state` (`0,958`) ; figeage de splits disjoints **`val >= 16`** et **`test_ext >= 16`** (`sha256 % 4`, leçon Amendement B1).
   - Lancement du moteur de récolte 2 tours sur Machine A (CPU, `Sparse Top-2 + TSV-M`) produisant le premier shard SHA-256 de `(PASS, hard-negative, repair trace)` sur Qiskit 2.6, Stim 1.16, QuTiP 5.3 et les premiers oracles QC1/QC2.

### Vague 2 — Certification numérique, géométrie bosonique & premier cycle T4 `JEPA-QuantumLM` (Parallélisable : W3 + W2 + Q3-03/04) ⛔
> *Déclenchement : feu vert humain **H-GO-2** (+ **`H-GCP`** pour l'allocation VM GCP Spot T4) + pré-enregistrements `prereg/QC2-P3.json` et `prereg/QC2-P4.json`.*

4. **QC2-P3 (W3 — Certification de `DiSLOUTrajectories.jl`)** — *Priorité 2* :
   - Dispatch hybride Diagonal / **Schur ordonné** (`ordschur!`, $G = I$ exact) pour les régimes mal conditionnés / proches de points exceptionnels (§3.2.1 de `2610.36067`).
   - Borne a posteriori de trajectoire via défaut de normalité de Schur (§3.3.3) + mode `:certified` (`Arblib.jl` / Krawczyk) pour `first_passage.jl`.
   - Étude d'interface Krylov-Schur / Quantics-MPS (`2605.27515`) pour $|\alpha|^2 \ge 20$.
5. **QC2-P4 (W2 — Obstruction Dual-Scale symplectique & Crosstalk 2D $A_2$)** — *Priorité 2* :
   - Preuve + certificat Arb (**Tier B**) de **$\Phi_6^{\mathrm{amb,Sp}} \ge \Phi_6 > 0$** (obstruction ambiante GKP 3-modes : $E_6 \notin \mathcal{L}_6^{\mathrm{Sp}}$) et exploration `frustopt` sur $\mathbb{H}_3$ ($12$ paramètres) pour tester $\Phi_6^{\mathrm{Sp}}$.
   - Étude quantitative finie-$N$ du crosstalk sur puce 2D LDPC-cat ($A_2$ vs $\mathbb{Z}^2$ : dipolaire $1/r^3$ hors-plan / enveloppe isotrope + évanescent $e^{-r/\xi}$ bénéficiant du gain $+7{,}46\%$ de distance minimale).
6. **QC3-P2 (`Q3-03` & `Q3-04` — Cycle Amendement Q1 sur GCP Spot T4 + Vérification aveugle CPU)** — *Après **`H-GCP`** :*
   - Entraînement pur (`<= 2,5 h GPU`, `~$0,45–$0,55` Spot) sur VM GCP Spot NVIDIA T4 dédiée (`NF4 + FP16 GradScaler`, `ker(V_0)` `mid_top12`, Stage A JEPA+`SIGReg`, Stage B RFT, Stage C DPO/DAPO `kl_beta >= 0,25`, auto-shutdown `EXIT` trap ; hook `--gpu l4` prêt avant l'EoS T4 d'août 2027).
   - Évaluation aveugle 5 graines par `T1-Verifier` sur Machine A (CPU) : validation disjointe `>= 16`, `test_ext >= 16`, test historique (`/85` + vrais tests), zéro-oubli (`||BAV₀ᵀ|| < 1e-5`, prose `Δ <= +0,005` nat).

### Vague 3 — Harmonisation QC Stream 1, boucle continue QC3 & passerelles transverses ⛔
> *Déclenchement : après validation humaine des premiers échelons QC2/QC3.*

7. **QC1-P1 → P4** : ré-audit `lean-proof-gate` + ajout d'`arXiv:2611.06278` (unicité $A_2$) et `arXiv:2609.17356` (3D FCC/BCC) dans le corpus ; lemme image-charge (P1.2) ; callback VQE `check_reported_energy` (P4.2) compatible Qiskit 2.x + `qiskit-alice-bob-provider`.
8. **QC3-P3 (`Q3-05` — Cliquet monotone & rétroaction QC1/QC2)** : déploiement CPU (`Sparse Top-2 + TSV-M`, GGUF `Q4_K_M`) de `JEPA-QuantumLM v2.x` comme proposeur `T2-Grind` vérifié par oracle sur les nouveaux tickets QC1/QC2, avec cycles T4 périodiques plafonnés (`<= $15/mois`).
9. **Passerelles dépôts frères** :
   - Signature hors-ligne et promotion du feed `SocrateAI-Scientific-CryptoShield` (PR #8) avec `arXiv:2610.37839` / `ePrint 2026/2665`.
   - Liaison Axe A2-Sp dans `SocrateAI-Scientific-FrustratedOptimality` (PR #1).
   - PR rapide `qiskit-alice-bob-provider` #81 (si validée via `H-EXT`).

### Vague 4 — Packaging, Relecture humaine & Valorisation Saclay / IP Paris / Alice & Bob ⛔
> *Déclenchement : **Porte humaine `H-EXT` / `H-PUB`** obligatoire.*

10. **QC2-P5 & QC3-P4 (`Q3-06`)** :
    - Constitution de 2 notes techniques auto-portantes (W4 pour LMF/QUACS + Alice & Bob ; W1+W2+W3 pour QUANTIC / Leverrier / Quantum-Saclay / Alice & Bob).
    - Ouverture contrôlée des PRs upstream (`anb-estimator`, `DiSLOUTrajectories.jl`, `schar-code`, `qiskit-alice-bob-provider`) après relecture indépendante complète et accord explicite du propriétaire (`H-EXT`).
    - Décision humaine de dépôt Zenodo / arXiv / Hugging Face (`callensxavier/jepa-quantumlm-v2`, Porte `H-PUB`).

---

## 3. Portes humaines non négociables

| Porte | Ce qu'elle verrouille | Décideur |
|---|---|---|
| **`H-GO-1` / `H-GO-2`** | Passage de la planification (P0) à l'implémentation de code (Vagues 1 et 2). | Propriétaire (Xavier) |
| **`H-GCP`** | Allocation de la VM GCP Spot NVIDIA T4 (ou L4), fenêtre d'exécution et plafond budgétaire cloud (`<= 2,5 h/cycle`, `<= $15/mois` QC3). | Propriétaire (Xavier) |
| **`H-TIER`** | Toute promotion de tier épistémique (`C → N/B`, `B → A`), validation d'un énoncé Lean figé ou promotion d'un checkpoint `JEPA-QuantumLM`. | Propriétaire + vérificateur humain |
| **`H-EXT`** | Toute action publique vers un tiers : fork/PR/issue sur `Alice-Bob-SW/*`, e-mail ou partage vers Alice & Bob, LMF, Inria QUANTIC, École Polytechnique. | Propriétaire |
| **`H-PUB`** | Création d'une release GitHub, d'un DOI Zenodo, d'un dépôt arXiv ou d'un `hf upload` (`callensxavier/*`). | Propriétaire |
