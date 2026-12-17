# ROADMAP — SocrateAI-Scientific-QuantumComputing

**Dernière mise à jour :** 2026-12-16 (Vague 7 CPU : `QC2-P5`, `QC1-P6`, `QC3-W7-CPU-DAG` & Correctif SSH Sans Passphrase Spot T4 `LL-22`)  
**État global :** **Release GitHub `v1.1.0` publiée sur `worktree-qc-stream1-prep` (`7578e00`) ; Vague 7 CPU (`QC2-P5` / `Q2-17`, `QC1-P6` / `Q1-P6` & `QC3-W7-CPU-DAG` / `Q3-09`) implémentée et auditée par `T1-Verifier` ([`WAVE7_CPU_QUANTICS_ARB_WIREDAG_audit.md`](../verification/WAVE7_CPU_QUANTICS_ARB_WIREDAG_audit.md), `awaiting H-TIER`) avec `100 %` des tranches CPU locales de [`ROADMAP_QUEUE_2H.json`](../program/ROADMAP_QUEUE_2H.json) complétées, **`14/14` vraies suites CPU exécutées**, `83/83` théorèmes Lean `v4.34.1` `QC4`/Bridge (`0 sorry`, `172` déclarations verrouillées), et le lanceur GCP Spot T4 durci contre l'invite de passphrase SSH Cloud Shell (clé `ed25519` éphémère sans passphrase + familles `nvidia-580`, `LL-22`, GPU mis en pause à la demande utilisateur).**

Ce dépôt organise désormais **quatre streams complémentaires** partageant les mêmes règles épistémiques ([`AGENTS.md`](../AGENTS.md)), le même garde-fou d'extinction automatique CPU/GPU ([`scripts/vm_autostop_guard.sh`](../scripts/vm_autostop_guard.sh)) et la même boucle opérationnelle toutes les 2 heures ([`program/GOAL.md`](../program/GOAL.md), [`program/LOOP.md`](../program/LOOP.md), [`program/DAILY_LOOP.md`](../program/DAILY_LOOP.md), [`program/ROADMAP_QUEUE_2H.json`](../program/ROADMAP_QUEUE_2H.json)) :

| Stream | Objet | Statut (2026-12-16) | Document de référence |
|---|---|---|---|
| **QC Stream 1** | Optimalité universelle planaire → matériel quantique (Rydberg Riesz-6, cristaux de Wigner/excitons sous grilles métalliques, plancher VQE, défauts $A_2$) | **`P0`–`P6` (`Q1-P1`..`P6`) ✅ 100 % clos en local (`awaiting H-TIER`)** | [`docs/QC_STREAM1_WORKFLOW.md`](QC_STREAM1_WORKFLOW.md) · [`docs/QC1_P1_AUDIT_AND_GATE_BRIDGE.md`](QC1_P1_AUDIT_AND_GATE_BRIDGE.md) · [`docs/NOTE_C_QC1_LAYOUTS_AND_DEFECTS.md`](NOTE_C_QC1_LAYOUTS_AND_DEFECTS.md) |
| **QC Stream 2** | **Dual-Scale, optimalité universelle & vérification formelle → Alice & Bob (Cat Qubits, LDPC/Elevator, DiSLOU, Shor/FeMoco)** et écosystème **Paris-Saclay / École Polytechnique** | **`QC2-P0`..`P5` (`Q2-01`..`15`, `Q2-17`) + articles PDF FR/EN ✅ 100 % clos en local (`awaiting H-TIER`)** ; `Q2-16` ⛔ (`H-EXT` / `H-PUB`) | [`docs/QC_STREAM2_ALICE_BOB_STUDY.md`](QC_STREAM2_ALICE_BOB_STUDY.md) · [`docs/QC_STREAM2_WORKFLOW.md`](QC_STREAM2_WORKFLOW.md) |
| **QC Stream 3** | **Boucle fermée `JEPA-QuantumLM`, AUROC honnête & boucle PR toutes les 2 heures (`0 */2 * * *`)** (`HiveMind` `ker(V_0)` ~40 Mo) : inférence & oracles réels QC1–QC4 sur **CPU** ↔ entraînement burst sur **VM GCP Spot NVIDIA T4 séparée** (**auto-stop CPU & GPU**) | **`Q3-01`..`03`, `Q3-07`..`09` ✅ CPU (`14/14` suites + cliquet AUROC honnête + runner Spot T4 SSH sans passphrase `LL-22`)** ; `Q3-04` en pause GPU volontaire ; `Q3-06` ⛔ (`H-PUB`) | [`docs/QC_STREAM3_JEPA_QUANTUMLM_LOOP.md`](QC_STREAM3_JEPA_QUANTUMLM_LOOP.md) · [`program/DAILY_LOOP.md`](../program/DAILY_LOOP.md) |
| **QC Stream 4** | **Le Quantum Optimisé par Frustration** : Pont fluides quantiques ($^4\mathrm{He}$ / Pr H. Godfrin) + Document de Pont (`83/83` Lean), Axe 1 Rydberg $A_2$/`QMBS`/`GUDHI`, Axe 2 dissipation Lindblad/Lanczos + encadrement $[E_{\mathrm{bas}}, E_{\mathrm{haut}}]$, **Axe 3 (`Piste 3`) Astrolabe-QEC $E_8$ & 2D LDPC-Cat BP** (`0-DSP` `45,79 ns` $\to$ `Felis 40Q` `LER 2,23 %` / `AUROC 0,9713`) | **`QC4-P0`..`P4` (`Q4-01`..`07`, `Q4-09`..`12`) + `QC-BRIDGE-1` (`QB-01`..`04`) ✅ local (`awaiting H-TIER`)** ; `Q4-08` ⛔ (`H-GCP` / `H-EXT` / `H-PUB`) | [`docs/QC_STREAM4_FRUSTRATION_OPTIMIZED_QUANTUM.md`](QC_STREAM4_FRUSTRATION_OPTIMIZED_QUANTUM.md) · [`docs/QC_BRIDGE_FRUSTRATION_VECTOR_AND_PRUNING.md`](QC_BRIDGE_FRUSTRATION_VECTOR_AND_PRUNING.md) |

---

## 1. Architecture des dépendances inter-streams

```mermaid
flowchart LR
    subgraph Upstream["Actifs SocrateAI, Fluides 4He & Littérature 2026"]
        UO["triangular-universal-optimality-lean\n(D1-D4, Tier A-cond)"]
        FO["FrustratedOptimality & DualScaleStream2\n(Dual-Scale, frustopt, Arb)"]
        QF["QuantumFluids & Pont 4He/Graphite\n(Pr H. Godfrin : Bras V vs Bras 0)"]
        AG["Agora-LeanMaster & RunuX\n(nanoda, gate.sh, Rust no_std)"]
        RS["rusty-SUNDIALS\n(qf-yukawa-crystal, Robertson Arb)"]
        AB["Alice-Bob-SW & SDKs ouverts\n(anb-estimator, DiSLOU, schar-code,\nFelis, Dynamiqs, Boson 4)"]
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
        Q1P1["QC1-P1\nAudit T1 + GatedImageCM.lean"]
        Q1P2["QC1-P2..P5\nRiesz-6 Aquila, Enveloppe grilles,\nCallback VQE & Note C"]
    end

    subgraph QC4["QC Stream 4 — Le Quantum Optimisé par Frustration"]
        Q4P3["Piste 3 : Astrolabe-QEC E8 (Priorité)\nLean 4 H8 / Steane [[7,1,3]] / E8\nLUT {0,1,4,9,16} 0-DSP + Cat-LLR"]
        Q4HW["Circuit Ultra-Rapide\nRust no_std + FPGA Yosys/nextpnr\nLatence < 1 us, 0 FPU, 0 DSP"]
        Q4AX["Axes 1 & 2 + Validation SDKs\nFelis (40 catq) · Dynamiqs · Pulser\nBorne Lean [E_bas, E_haut] · Boson 4"]
    end

    subgraph QC3["QC Stream 3 — Boucle JEPA-QuantumLM (Auto-Stop CPU & GPU)"]
        CPU["Noeud / VM CPU (auto-stop lot)\nInférence Sparse Top-2 + TSV-M\nOracles 8/8 & Récolte 2 tours"]
        T4["VM GCP Spot T4/L4 (auto-stop EXIT)\nEntraînement pur NF4+FP16 ker(V_0)\n<= 2.5 h (Porte H-GCP)"]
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
    QF --> Q4P3
    AG --> Q4P3
    W2 -->|"Réseau E8 (4 modes)"| Q4P3
    Q4P3 --> Q4HW
    Q4HW --> Q4AX
    AB --> Q4AX
    Q1P2 --> Q4AX
    W3 --> Q4AX
    Q4AX -->|"Passerelles ENS & Polytechnique X"| W5
    Q1P2 --> W5
    W4 --> W5
    W1 --> W5
    W3 --> W5
    W2 --> W5
    HM --> CPU
    Q1P2 -->|"Oracles QC1"| CPU
    W4 -->|"Oracles QC2"| CPU
    Q4HW -.->|"Oracles QEC E8"| CPU
    CPU -->|"Shards SHA-256 vérifiés"| T4
    T4 -->|"Adapteur ~40 Mo validé"| CPU
    CPU -.->|"Proposeur T2-Grind (0 GPU)"| QC2
```

---

## 2. Exécution par vagues

L'ordonnancement privilégie les résultats **inconditionnels** et **directement vérifiables** qui répondent à des limites explicitement documentées par Alice & Bob, tout en bouclant progressivement l'amélioration de `JEPA-QuantumLM` sur ces environnements réels.

### Vague 0 — Préparation & Gouvernance ✅ (2026-12-14)
- [x] Scan local + GitHub (`xaviercallens`, `Alice-Bob-SW`) + veille math/QC sept.–déc. 2026 (`2610.37839`, `2610.37840`, `2610.36067`, `2601.10786`, `2611.06278`, `2609.17356`, `2609.37615`).
- [x] Étude scientifique et stratégie Paris-Saclay / École Polytechnique ([`docs/QC_STREAM2_ALICE_BOB_STUDY.md`](QC_STREAM2_ALICE_BOB_STUDY.md)).
- [x] Workflow détaillé QC2 ([`docs/QC_STREAM2_WORKFLOW.md`](QC_STREAM2_WORKFLOW.md)) + design callback Qiskit 2.x ([`docs/DESIGN_QISKIT_FLOOR_CALLBACK.md`](DESIGN_QISKIT_FLOOR_CALLBACK.md)).
- [x] Architecture & allocation de ressources QC3 boucle fermée `JEPA-QuantumLM` CPU ↔ GCP VM T4 ([`docs/QC_STREAM3_JEPA_QUANTUMLM_LOOP.md`](QC_STREAM3_JEPA_QUANTUMLM_LOOP.md)).
- [x] Gouvernance multi-agents ([`AGENTS.md`](../AGENTS.md), [`GEMINI.md`](../GEMINI.md), [`.agent/rules/qc-programme.md`](../.agent/rules/qc-programme.md)), tableau d'objectifs ([`program/GOAL.md`](../program/GOAL.md)), boucle autoresearch ([`program/LOOP.md`](../program/LOOP.md)) et journal d'erreurs ([`LL.md`](../LL.md)).
- [ ] **Jalon conditionnel `Q2-00`** : intégrer `sDPrg/deposit/25190802` dès réception du lien publié / PDF (actuellement 404 public Zenodo).

### Vague 1 — Crédibilité formelle, ingénierie immédiate & hygiène benchmark QC3 ✅ (`H-GO-1`, PR #2)
> *Pré-enregistrements scellés au commit `2c5fc9c` (`prereg/qc2-P1`, `prereg/qc2-P2`, `prereg/QC3-Q1`) ; implémentation et audits `T1-Verifier` au commit `3a88fb7` (`awaiting H-TIER`).*

1. **QC2-P1 (W4 — Lean 4 inconditionnel sur `schar-code`)** ✅ :
   - `lean/CatCircuits/DelayedMBU.lean` compilé sous Lean `v4.34.1` (`0 sorry`, axiomes restreints à `[propext, Quot.sound]`).
   - Auditeur statique DAG Python/Qualtran (`solvers/schar_audit/`, `FINDING-SCHAR-01` isolé, `7/7` pytest) + portabilité FeMoco (`2610.37840`).
2. **QC2-P2 (W1 — Dual-Scale Minimax pour `anb-estimator`)** ✅ :
   - Crate Rust `solvers/cat_minimax/` (`LdpcCatCode`, `ElevatorConcatCode`, regret minimax $\Phi_{\text{chip}}(\Lambda)$), `13/13` ancres publiées reproduites à `<= 0,09 %` et concordantes à `4,25e-10` avec le vérificateur Python indépendant.
3. **QC3-P1 (`Q3-01` & `Q3-02` — Hygiène benchmark & récolte CPU, zéro GPU)** ✅ :
   - Vrais tests locaux exécutés, purge `< 0,85`, catalogue scellé SHA-256 de `64` tâches (`32/16/16`) et shard 2 tours CPU (`32` traces vérifiées, `0,0 h` GPU) + spec T4 verrouillée `H-GCP`.

### Vague 2 — Certification numérique, géométrie bosonique & premier cycle T4 `JEPA-QuantumLM` ✅ local (`H-GO-2`) / ⛔ GPU (`H-GCP`)
> *Pré-enregistrements scellés au commit `51c2e77` (`prereg/qc2-P3`, `prereg/qc2-P4`, `prereg/qc1-P4`). Les runs GPU GCP T4 (`Q3-03`/`Q3-04`) demeurent verrouillés derrière **`H-GCP`**.*

4. **QC2-P3 (W3 — Certification de `DiSLOUTrajectories.jl`)** ✅ local (`awaiting H-TIER`) :
   - Module Julia 1.11.4 [`solvers/dislou_schur/`](../solvers/dislou_schur/) : dispatch hybride Diagonal / **Schur complexe ordonné** (`ordschur!`, $G = I$ à $< 10^{-14}$, surcoût $< 5\,\%$ hors EP, erreur $< 10^{-13}$ sur EP de Jordan défectif $\kappa_1(V) = \infty$).
   - Borne dissipative de Duhamel–Schur sur le modèle chat 2-modes désaccordés (§5.2 de `2610.36067`) + solveur `:certified` en arithmétique de boules MPFR 400 bits à arrondi dirigé sur $u \in [10^{-15}, 1 - 10^{-15}]$.
   - Note d'architecture & benchmark Krylov-Schur / Quantics-MPO (`2605.27515`) pour $|\alpha|^2 \in \{10, 20, 30\}$.
5. **QC2-P4 (W2 — Obstruction Dual-Scale symplectique & Crosstalk 2D $A_2$)** ✅ local (`awaiting H-TIER`) :
   - Module Python/Arb [`solvers/bosonic_lattices/`](../solvers/bosonic_lattices/) : certificat `python-flint` Arb 256 bits + constante de Bergé–Martinet $\gamma_6' = \sqrt{8/3}$ (Poor & Yuen 2006) de **$\Phi_6^{\mathrm{amb,Sp}}([1/40, 40]) \ge t_6 > 0,484 > 0$**, et recherche minimax symplectique sur l'espace de Siegel $\mathbb{H}_3$ ($12$ paramètres).
   - Étude quantitative finie-$N \in \{64, 256, 758, 2000\}$ du crosstalk 2D ($A_2$ vs $\mathbb{Z}^2$ : dipolaire vertical $1/r^3$, évanescent $e^{-r/\xi}$, Bessel $K_0$, contrôle négatif obligatoire d'anisotropie CPW `LL-04` et compatibilité degré $\le 6$ LDPC-cat `2401.09541`).
6. **QC3-P2 (`Q3-03` & `Q3-04` — Cycle Amendement Q1 sur GCP Spot T4 + Vérification aveugle CPU)** ⛔ (*verrouillé derrière **`H-GCP`***) :
   - Suite locale CPU étendue à `6/6` vrais tests exécutés (`real_local_checks.py`).
   - Entraînement pur (`<= 2,5 h GPU`, `~$0,45–$0,55` Spot) sur VM GCP Spot NVIDIA T4 dédiée (`NF4 + FP16 GradScaler`, `ker(V_0)` `mid_top12`, Stage A JEPA+`SIGReg`, Stage B RFT, Stage C DPO/DAPO `kl_beta >= 0,25`, auto-shutdown `EXIT` trap ; hook `--gpu l4` prêt avant l'EoS T4 d'août 2027) — uniquement après ouverture de `H-GCP`.

### Vague 3 — Harmonisation complète de QC Stream 1 (`P1`–`P5`), boucle CPU `8/8` QC3 & passerelles transverses ✅ local (`awaiting H-TIER`)
> *Pré-enregistrements scellés au commit `022d934` (`prereg/qc1-P1`, `prereg/qc1-P2`, `prereg/qc1-P3`) après fusion des PRs #1–#3 dans `worktree-qc-stream1-prep` ; actions externes verrouillées sous `H-EXT` et GPU sous `H-GCP`.*

7. **QC Stream 1 complet (`QC1-P1`..`QC1-P5`)** ✅ local (`awaiting H-TIER`) :
   - **`QC1-P1`** : [`lean/CatCircuits/GatedImageCM.lean`](../lean/CatCircuits/GatedImageCM.lean) (Lean `v4.34.1`, `0 sorry`, positivité des dérivées formelles d'ordre arbitraire pour Riesz-$2m$ et Coulomb demi-entier écrantés par plan image + contrôle négatif Rydberg-dressing $g''(1/2) = -128/81 < 0$) et [`docs/QC1_P1_AUDIT_AND_GATE_BRIDGE.md`](QC1_P1_AUDIT_AND_GATE_BRIDGE.md) (`triangular-uo` @ `8d591d72`, `QuantumFluids` @ `bc28e1e1`).
   - **`QC1-P2`** : [`solvers/riesz6/`](../solvers/riesz6/) (benchmark de vérification Riesz-6 conforme à Aquila $a_{\mathrm{fine}} = 4{,}5\,\mu\mathrm{m}$, exact `2^K` & BnB, contrôle négatif $\mathbb{Z}^2$, SA/PT Rønnow `TTT_99`, rampe adiabatique AHS Strang `N=12000` $P_{\mathrm{target}} = 99{,}06\,\%$ vérifiée à `2,43e-6` contre `DOP853` d'ordre 8).
   - **`QC1-P3` & `QC1-P5`** : [`solvers/gated_envelope/`](../solvers/gated_envelope/) (certificats Arb 256 bits avec queues de Voronoï exactes sur $d \in [0{,}2, 5{,}0]$, `30/30` inclusions `mpmath` 80 dps, module de cisaillement $C_{44}$ avec queue IBP analytique, garde Lindemann/F11) et [`docs/NOTE_C_QC1_LAYOUTS_AND_DEFECTS.md`](NOTE_C_QC1_LAYOUTS_AND_DEFECTS.md).
   - **`QC1-P4.2`** : [`solvers/qiskit_floor_callback/`](../solvers/qiskit_floor_callback/) (`CMFloorSpec`, `EnergyFloorCallback` Qiskit 2.6 `EstimatorV2`, comparaison 2-RDM LP sur $N \in \{4, 6, 9\}$ et détection 100 % des dépassements ZNE).
8. **QC3-P3 (Extension CPU `8/8` & shard additif Vague 3 ✅ · Cliquet T4 `Q3-05` ⛔ `H-GCP`)** : [`real_local_checks.py`](../solvers/quantumlm_loop/real_local_checks.py) exécute désormais `8/8` vraies suites de vérification locales sur CPU, complétées par le shard 2 tours additif scellé SHA-256 [`wave3_qc1_qc2_expansion_2turn_cpu.jsonl`](../solvers/quantumlm_loop/shards/wave3_qc1_qc2_expansion_2turn_cpu.jsonl) (`0,0 h` GPU).
9. **Passerelles dépôts frères** :
   - PR design `SocrateAI-Scientific-CryptoShield` (#8) et `SocrateAI-Scientific-FrustratedOptimality` (#1) ouvertes.
   - Patch local unifié vérifié par `git apply --check` pour `Alice-Bob-SW/qiskit-alice-bob-provider` #81 ([`qiskit_alice_bob_provider_issue81.patch`](../solvers/qiskit_floor_callback/patches/qiskit_alice_bob_provider_issue81.patch), soumission externe verrouillée sous `H-EXT`).

### Vague 4 — Packaging, Relecture humaine & Valorisation Saclay / IP Paris / Alice & Bob (`Q2-15` & `NOTE_C` ✅ local · `Q2-16`/`Q3-06` ⛔ `H-EXT`/`H-PUB`)
> *Déclenchement externe : **Portes humaines `H-TIER`, `H-EXT` et `H-PUB`** obligatoires.*

10. **QC2-P5 & QC3-P4 (`Q2-15` ✅, `Q2-16` & `Q3-06` ⛔)** :
    - [x] **3 notes techniques auto-portantes + articles scientifiques bilingues FR/EN compilés en PDF** : [`docs/NOTE_A_SACLAY_LMF_DELAYED_MBU.md`](NOTE_A_SACLAY_LMF_DELAYED_MBU.md) (W4), [`docs/NOTE_B_SACLAY_QUANTIC_CAT_BOSONIC.md`](NOTE_B_SACLAY_QUANTIC_CAT_BOSONIC.md) (W1+W2+W3), [`docs/NOTE_C_QC1_LAYOUTS_AND_DEFECTS.md`](NOTE_C_QC1_LAYOUTS_AND_DEFECTS.md) (QC1), [`paper/fr/astrolabe_frustration_quantum_fr.pdf`](../paper/fr/astrolabe_frustration_quantum_fr.pdf) (`8` pages) et [`paper/en/astrolabe_frustration_quantum_en.pdf`](../paper/en/astrolabe_frustration_quantum_en.pdf) (`8` pages), avec bundle Zenodo hors-ligne ([`paper/zenodo_stage_and_deposit.py`](../paper/zenodo_stage_and_deposit.py), `published_to_zenodo = false`).
    - [ ] Ouverture contrôlée des PRs upstream (`anb-estimator`, `DiSLOUTrajectories.jl`, `schar-code`, `qiskit-alice-bob-provider`) après accord explicite du propriétaire (**`H-EXT`**).
    - [ ] Décision humaine de dépôt effectif Zenodo (`ZENODO_TOKEN` via variable d'environnement locale) / arXiv / Hugging Face (`callensxavier/jepa-quantumlm-v2`, Porte **`H-PUB`**).

### Vague 5 — Le Quantum Optimisé par Frustration (`QC Stream 4` : Pont $^4\mathrm{He}$, Astrolabe-QEC $E_8$ Lean 4 $\to$ `#![no_std]`/FPGA $\to$ `Felis`/`Dynamiqs`/`Boson 4`) & Boucle Quotidienne `06:00 UTC` (**`QC4-P0`, `QC4-P1` & `QC4-P2` (`Q4-01`..`Q4-07`) ✅ local `awaiting H-TIER`** · `Q4-08` ⛔ `H-GCP`/`H-EXT`/`H-PUB`)
> *Pré-enregistrements scellés aux commits `3db7676` (`tag: prereg/qc4-P1`) et `8927b23` (`tag: prereg/qc4-P2`). Toute exécution quotidienne ([`scripts/daily_roadmap_loop.sh`](../scripts/daily_roadmap_loop.sh)) ou machine batch CPU/GPU s'encapsule sous [`scripts/vm_autostop_guard.sh`](../scripts/vm_autostop_guard.sh).*

11. **Étape 1 (`Q4-01`, `Q4-02` & `Q4-06` Lean — L'Horloger Logiciel, Tier A/B)** ✅ local (`awaiting H-TIER`, [`QC4-P1_audit.md`](../verification/QC4-P1_audit.md), [`QC4-P2_audit.md`](../verification/QC4-P2_audit.md)) :
    - `60/60` théorèmes Lean `v4.34.1` audités (`0 sorry`, `0 native_decide`, `131` déclarations verrouillées dans `statement_lock.json`) à travers [`QuantumFrustration_Piste3_E8_QEC.lean`](../lean/CatCircuits/QuantumFrustration_Piste3_E8_QEC.lean) (`18` thms), [`AstrolabeQEC_Temporal8_E8.lean`](../lean/CatCircuits/AstrolabeQEC_Temporal8_E8.lean) (`35` thms) et [`A2TriangleBracket.lean`](../lean/CatCircuits/A2TriangleBracket.lean) (`7` thms), complétés par `3/3` schémas 300 DPI PNG + SVG ([`solvers/astrolabe_qec/figures/`](../solvers/astrolabe_qec/figures/)).
12. **Étape 2 (`Q4-03` & `Q4-04` — `#![no_std]` Rust, Banc Lindblad 8 tranches & Synthèse RTL FPGA Lattice ECP5)** ✅ local (`awaiting H-TIER`, [`QC4-P2_audit.md`](../verification/QC4-P2_audit.md)) :
    - **`Q4-03`** ✅ : crate Rust `#![no_std]` [`solvers/astrolabe_qec/rust_nostd/`](../solvers/astrolabe_qec/rust_nostd/) (`0` flottant, `0` multiplieur `*`, latence médiane **`99,43 ns`** / `95,81 ns` audit P1 `<< 1 000 ns`) et banc qubit de chat 2-photons 8 tranches (`652×` réduction LER sous parasites 1-tranche, F1 saut `0,9977` $\to$ `0,0531` sous permutation `NC-QC4-02`).
    - **`Q4-04`** ✅ : pipeline RTL Verilog-2005 [`astrolabe_e8_decoder.v`](../solvers/astrolabe_qec/rtl/astrolabe_e8_decoder.v) (`2 247/2 247` vecteurs exacts `iverilog`, `NC-QC4-05` tué), synthétisé par `Yosys 0.33 + nextpnr-ecp5 0.6` sur **Lattice ECP5 (`LFE5U-25F-8BG381C`)** avec **`0` bloc DSP (`MULT18X18D = 0`)**, **`0` FPU**, `4 775` `LUT4` et une latence déterministe routée de **`45,79 ns`** à `43,68 MHz` (`21,84×` sous `1 µs`).
13. **Étape 3, Axes 1–2 & Boucle Quotidienne (`Q4-05`..`Q4-07` ✅ local · `Q4-08` ⛔ `H-GCP`/`H-EXT`/`H-PUB`)** :
    - **`Q4-05`** ✅ : décodage souple multi-qubits `Astrolabe-Cat-LLR` sans multiplieur sur $H_8 [8,4,4]$ (**`12,11×`** réduction LER face au syndrome dur 1-bit, `0,9125 %` vs `11,05 %`) et constellation bosonique 4-modes `240` racines $E_8$ (**`2,452×`** réduction SER face à $\mathbb{Z}^8$).
    - **`Q4-06`** ✅ local : encadrement dual exact $E_{\mathrm{bas}} = -7{,}0 = E_{\mathrm{gs}} \le E_{\mathrm{haut}} = -5{,}3164$ sur losange $A_2$ frustré (`NC-QC4-07` `+2,9787`) + sonde de Lanczos-Kahan 10 pas (`-7,0000` ; extension GPU `Dynamiqs` sous `H-GCP`).
    - **`Q4-07`** ✅ local : anneau Rydberg $A_2$ vs $\mathbb{Z}^2$ (rapport Riesz-6 $1/27$ vs $1/8$, retour QMBS `0,7615` vs `0,7485`) et contrôle négatif topologique obligatoire **$\beta_1(C_6 = 0) = 0$** vérifié à `100 %` (`NC-QC4-08`).
    - **Boucle quotidienne `06:00 UTC` & Boucle PR toutes les 2 heures (`0 */2 * * *`)** ✅ : [`scripts/daily_roadmap_loop.sh`](../scripts/daily_roadmap_loop.sh), [`scripts/roadmap_2h_pr_loop.sh`](../scripts/roadmap_2h_pr_loop.sh), [`scripts/ensure_xdev_folder.sh`](../scripts/ensure_xdev_folder.sh) (lien permanent `~/xdev/SocrateAI-Scientific-QuantumComputing` inter-sessions) et **`11/11` suites CPU réelles** dans [`real_local_checks.py`](../solvers/quantumlm_loop/real_local_checks.py).
    - **`QC4-P3` (`Q4-09`..`Q4-11`, `Q3-07`)** ✅ local (`awaiting H-TIER`, [`QC4-P3_audit.md`](../verification/QC4-P3_audit.md)) : [`SteaneSoftCapacity.lean`](../lean/CatCircuits/SteaneSoftCapacity.lean) (`7` thms), synthèse Xilinx Artix-7 (`0 DSP48E1`) & UltraScale+ (`0 DSP48E2`) + simulation portes `747/747` (`NC-QC4-09`), émulation réelle `Felis` `EMU:40Q:PHYSICAL_CATS` (`40/40` chats physiques) + `GUDHI 3.13.0` (`NC-QC4-11`) & shard SHA-256 Vague 4.
    - **`QC-BRIDGE-1` (`QB-01`..`QB-04` — Document de Pont Frustration & Élagage Certifié)** ✅ local (`awaiting H-TIER`, [`QC_BRIDGE_FRUSTRATION_VECTOR_AND_PRUNING.md`](QC_BRIDGE_FRUSTRATION_VECTOR_AND_PRUNING.md), [`QC-BRIDGE-1_audit.md`](../verification/QC-BRIDGE-1_audit.md)) : [`FrustrationBridgePruning.lean`](../lean/CatCircuits/FrustrationBridgePruning.lean) (`16` thms, portant `QC4`/Bridge à **`83/83` théorèmes Lean `v4.34.1` audités** et **`172` déclarations verrouillées**), re-certification Arb 256 bits / `mpmath` 100 dps de $\sigma^\star = 13{,}41106970566101866546705$ (`|\Delta| = 4{,}16\cdot 10^{-54}`), zéros Krawczyk/Rouché sur $\Lambda_{24}, 24A_1, 12A_2$ (LLL 12 premiers) + plafond $\varphi \in (0, 0{,}045)$ sur les 21 Niemeier sur-seuil, défauts exacts `Fraction` d'Euler et de Möbius $\mu_L$ (`LL-20`), élagage quantique certifié à 2 étages sans faux rejet (`78,23 %` élagué, `0` faux rejet) et regroupement de trajectoires CPTP/Lipschitz par cellules `Astrolabe-QEC` $s \cdot E_8$.
    - **`Q4-08`** ⛔ : Validation sur traces réelles **`Boson 4`** (Google Cloud, `H-GCP`) puis dialogue structuré via *The Cat Tree*, **École Polytechnique (`X` / Saclay)** et **Normale Sup (`ENS` / Pr Henri Godfrin)** (`H-EXT` / `H-PUB`).

### Vague 6 — Décodeur 2D LDPC-Chat BP Sans Multiplieur (`QC4-P4`), Boucle Fermée AUROC Honnête (`QC3-W5`) & Paquet Éphémère GCP Spot T4 `< 15 € / $15` (**`Q4-12`, `Q3-08` & `Q3-03` ✅ audités Passe 2 `awaiting H-TIER`** · `Q3-04` prêt dès `gcloud` connecté sous `H-GCP`)
> *Pré-enregistrements scellés au commit `520a215` (`tag: prereg/qc4-P4` et `tag: prereg/qc3-W5-auroc-t4`). Rapport d'audit indépendant Passe 2 : [`verification/WAVE6_AUROC_LDPCCAT_T4_audit.md`](../verification/WAVE6_AUROC_LDPCCAT_T4_audit.md).*

14. **`QC4-P4` (`Q4-12` — 2D LDPC-Cat Min-Sum BP Entier `0` Multiplieur + `Astrolabe-Cat-LLR` & AUROC QEC Honnête sur Grille `Felis` $5\times 8$)** ✅ local (`awaiting H-TIER`) :
    - Décodeur entier sans multiplication ni flottant (`0` `ast.Mult` strict, amortissement `m - (m >> 2)`, pré-pondération par décalages dyadiques) sur le code produit $H_8 [8,4,4] \otimes \mathrm{Rep}_5 [5,1,5]$ (`40` qubits physiques calibrés sur `Felis` `EMU:40Q:PHYSICAL_CATS`) : **`LER = 2,23 %`** contre `8,23 %` en BP dur 1-bit (**`3,69×`**) et `14,53 %` en majorité ligne-colonne (**`6,51×`**, contrôle graphe permuté `NC-QC4-12` `84,03 %`).
    - AUROC honnête double-chemin : localisation d'erreur physique de phase **`0,9981`** (vs `0,9867` dur) et détection post-décodage d'échec logique résiduel **`0,9713`** (`IC 95 % [0,9617 ; 0,9798]`, contrôle permuté `0,5002`).
15. **`QC3-W5-AUROC-T4` (`Q3-08` & `Q3-03` — Benchmark OOD `16` Tâches Sans Biais de Longueur, Boucle `ker(V_0)` & Runner Éphémère GCP Spot T4 `< 15 € / $15`)** ✅ CPU (`awaiting H-TIER` ; `H-GCP` ouverte pour T4) :
    - Évaluateur exact [`honest_auroc.py`](../solvers/quantumlm_loop/honest_auroc.py) (Mann–Whitney $U$ == trapèzes ROC à `< 10^{-13}`, vérifié par 3e chemin force brute $O(N_+ N_-)$) exposant le biais de longueur brut (`AUROC(len) = 0,9961`, `LL-21.1`) et validant le catalogue OOD [`ood_w5_tasks.json`](../solvers/quantumlm_loop/tasks/ood_w5_tasks.json) (`16/16` PASS, `16/16` rejets, `AUROC(len) = 0,5020`, `difflib <= 0,5436 < 0,85`).
    - Boucle fermée CPU `ker(V_0)` [`jepa_ker_v0_auroc_goal_loop.py`](../solvers/quantumlm_loop/jepa_ker_v0_auroc_goal_loop.py) (`||W V_0^T||_2 = 1,42\cdot 10^{-19} < 10^{-5}`) progressant de `0,5020` à `0,6401` sur `validation` et atteignant en aveugle **`0,7422`** sur `OOD_W5` (`0,6113` sur `test_ext`, `0,6517` combiné).
    - Paquet éphémère GCP Spot NVIDIA T4 [`run_gcp_spot_t4_overnight_loop.sh`](../solvers/quantumlm_loop/run_gcp_spot_t4_overnight_loop.sh) + [`train_ker_v0_t4_overnight.py`](../solvers/quantumlm_loop/train_ker_v0_t4_overnight.py) (`~$0,56` pire cas pour `2,5 h` `<< 15 € / $15`, refus pré-vol `>= $12,00`, `48/48` triplets parsés, `--provisioning-model=SPOT --instance-termination-action=DELETE --boot-disk-auto-delete` + minuteur noyau `shutdown -P` + `trap EXIT INT TERM`).

### Vague 7 — Clôture 100 % CPU des Tranches Locales (`QC2-P5` Quantics-Krylov, `QC1-P6` Défauts $A_2$ Arb 256 bits, `QC3-W7-CPU-DAG`) & Correctif SSH Sans Passphrase Spot T4 (`LL-22`) (**`Q2-17`, `Q1-P6` & `Q3-09` ✅ audités `awaiting H-TIER`** · T4 en pause volontaire)
> *Pré-enregistrements scellés au commit `412bdde` (`tags: prereg/qc2-P5`, `prereg/qc1-P6`, `prereg/qc3-W7-cpu-dag`). Rapport d'audit indépendant `T1-Verifier` : [`verification/WAVE7_CPU_QUANTICS_ARB_WIREDAG_audit.md`](../verification/WAVE7_CPU_QUANTICS_ARB_WIREDAG_audit.md).*

16. **`QC2-P5` (`Q2-17` — Compression `Quantics-MPO` par Coquilles Dyadiques & Krylov-Schur Certifié à $|\alpha|^2 \in \{20, 30\}`)** ✅ CPU (`awaiting H-TIER`) :
    - Compression réelle en tenseurs binaires Quantics (`arXiv:2605.27515`) à frontières dyadiques `[0, 64), [64, 128), [128, d)` et projection Krylov-Schur orthonormée ($G = I$, $\|U_m^\dagger U_m - I_m\|_F \le 2{,}23\cdot 10^{-14}$) dans [`quantics_krylov_high_photon.py`](../solvers/dislou_schur/quantics_krylov_high_photon.py) : empreinte mémoire combinée **`18,60 %`** ($d=128$, `< 25 %`), **`11,53 %`** ($d=256$), **`4,64 %`** ($d=512$, `< 15 %`) et **`14,31 %`** (chat 2-modes désaccordés `2610.36067` $N_a=64, N_b=4, d=256$), avec `actual_err <= apost_bound <= 6,25e-11 <= 1e-10` et concordance `<= 3,25e-12` contre `DOP853` indépendant et `2,33e-15` contre Arb 256 bits.
17. **`QC1-P6` (`Q1-P6` — Certificats Arb 256 Bits de Relaxation Riesz-6 de Monolacunes & Cœurs `5-7` sur $A_2$)** ✅ CPU (`awaiting H-TIER`) :
    - Certificats en arithmétique de boules `python-flint` Arb 256 bits ($LDL^\top > 0$ + concordance `mpmath` 100 dps à `<= 3,99e-73`) dans [`arb_a2_defect_relaxation.py`](../solvers/gated_envelope/arb_a2_defect_relaxation.py) : monolacunes libres $N \in \{36, 64, 100\}$ (excès par particule décroissant en $O(1/N)$ conforme au Corollaire `D3`), auto-interstitiel libre $N=65$ (`{5: 3, 6: 59, 7: 3}`), quadrupôle Stone–Wales `5-7-5-7` épinglé (`{5: 2, 6: 60, 7: 2}`), vérification directe de l'annihilation par glissement lineonique de Pretko–Radzihovsky (`NOTE_C` F8, `4,26e-14`) et contrôle négatif d'instabilité de cisaillement sur $\mathbb{Z}^2$ (`-11,39 < 0`).
18. **`QC3-W7-CPU-DAG` (`Q3-09`) & Durcissement Cloud Shell Spot T4 (`LL-22` / `LL-23`)** ✅ CPU (`awaiting H-TIER`) :
    - Noyau orienté de causalité de fils canonique [`cpu_wire_dag_ker_v0_auroc.py`](../solvers/quantumlm_loop/cpu_wire_dag_ker_v0_auroc.py) (`||W V_0^T||_2 = 2,82\cdot 10^{-17}`, dérive de permutation de fils **`0,0`** `H1` PASS, `validation = 0,7308`, `+13,00` pts au-dessus du contrôle d'effacement `NC-W7-DAG-01`), avec évaluation aveugle honnête sans p-hacking (`0,6240 < 0,72`, `H2` falsifiée $\to$ cliquet monotone conservant le checkpoint de Vague 6 `0,6517`) et **`14/14` vraies suites CPU** dans [`real_local_checks.py`](../solvers/quantumlm_loop/real_local_checks.py).
    - Correctif complet en [`run_gcp_spot_t4_overnight_loop.sh`](../solvers/quantumlm_loop/run_gcp_spot_t4_overnight_loop.sh) (`7578e00`, `LL-22`) du blocage interactif sur la passphrase de `~/.ssh/google_compute_engine` observé en Cloud Shell : injection d'une clé éphémère `ed25519` dédiée sans passphrase (`ssh-keygen -N ""`), `-o BatchMode=yes`, `enable-oslogin=FALSE` et protection `trap '' TSTP INT TERM` lors de la suppression automatique de la VM Spot.

### Vague 8 — Reproduction Complète des 7 Tutoriels Classiques du SDK Alice & Bob (`QC2-P6` : `Q2-18` & `Q4-13`) & Contrat GPU T4 en Coexistence avec `AgoraSwarmHermes#4` (**`Q2-18` & `Q4-13` ✅ audités `awaiting H-TIER`** · **`15/15` suites CPU** · Runner GPU T4 prêt sur Disque 2)
> *Pré-enregistrement scellé au commit `f6b1a16` (`tag: prereg/qc2-P6`). Rapport d'audit indépendant `T1-Verifier` : [`verification/QC2-P6_ALICE_BOB_SDK_TUTORIALS_audit.md`](../verification/QC2-P6_ALICE_BOB_SDK_TUTORIALS_audit.md) ; documentation de référence : [`docs/ALICE_BOB_SDK_TUTORIALS_BASELINES.md`](ALICE_BOB_SDK_TUTORIALS_BASELINES.md).*

19. **`QC2-P6` (`Q2-18` & `Q4-13` — 7 Émulateurs Locaux `Felis` + `PyMatching 2.4.0` + `Qiskit-Algorithms` + `Dynamiqs 0.3.7` CPU + QIR `Helium 18Q`)** ✅ CPU (`awaiting H-TIER`) :
    - Reproduction scellée (`SHA-256: 1fc67040...`, figure 6 panneaux 300 DPI + SVG) des 7 tutoriels officiels et 5 contrôles négatifs (`NC-AB-TUT-01..05`) dans [`run_classic_tutorials_baselines.py`](../solvers/alice_bob_sdk_tutorials/run_classic_tutorials_baselines.py) : `T1` jumeau numérique Lescanne 2020 (`T_bf(3)/T_bf(1) = 12,56×`, saturation `~1 102 µs`, $R^2 = 0{,}9826$), `T2` oscillations $R_Z(\theta)$ amorties & ratio exact `(25/9)^{3/2} = 125/27`, `T3` code à répétition multi-cycles sur `EMU:40Q:PHYSICAL_CATS` + `PyMatching`, `T4` Grover 3-SAT à 5 clauses (`0,8376` sur `LOGICAL_TARGET`) & `|111>` (`0,9463`), `T5` téléportation dynamique Qiskit `2.6` `if_test` (`1,0000` vs `~0,50` sans feed-forward, `50/50` cellules à $|z| \le 2{,}01\sigma$), `T6` vallée Dual-Scale SWAP-test Solovay–Kitaev ($\bar{n}^\star(d) : 6 \to 8 \to 10$), et `T7` pompage à deux photons `Dynamiqs 0.3.7` CPU (`complex128`, distance de trace **`7,26e-10`** contre QuTiP `5.3.1` et **`2,71e-10`** contre `scipy.linalg.expm` $576\times 576$) + validation QIR `Helium 18Q`.
    - Suite locale portée à **`15/15` vraies suites CPU exécutées** dans [`real_local_checks.py`](../solvers/quantumlm_loop/real_local_checks.py) (`LL-24`).
20. **Contrat GPU Tesla T4 en Coexistence avec `AgoraSwarmHermes` ([`AgoraSwarmHermes#4`](https://github.com/xaviercallens/AgoraSwarmHermes/pull/4) & [`scripts/run_agora_t4_quantum_pr.sh`](../scripts/run_agora_t4_quantum_pr.sh))** ✅ prêt :
    - Adapte l'exécution GPU quantique au Tesla T4 partagé (`10 071 MiB / 15 360 MiB` libres) en plafonnant strictement l'allocation CUDA (`<= 4 800 MiB` pour préserver `>= 4 300 MiB` de réserve libre à tout instant), épinglé sur les cœurs CPU `2-7` (`taskset -c 2-7`, hors cœur `0`), caches et reçus SHA-256 sur Disque 2 (`/mnt/disks/disk-socrateai-local-1/agora_control/quantum_pr11_t4/`) et sous verrou exclusif `gpu_lease.py`.

### Vague 9 — Couverture Intégrale `9 / 9` des Notebooks Officiels `Alice-Bob-SW/felis/samples` (`QC2-P7` : `Q2-19` — Intro Contraste de Biais `T8`, `Boson 4` à 5 Protocoles `T9` & `Shor N=15` sous `Qrisp 0.9.10` `T10`) (**`Q2-19` ✅ audité `awaiting H-TIER`** · **`16/16` suites CPU**)
> *Pré-enregistrement scellé au commit `8e8d4c4` (`tag: prereg/qc2-P7`). Rapport d'audit indépendant `T1-Verifier` (3e solveur superopérateur creux `expm_multiply` $1024\times 1024$) : [`verification/QC2-P7_FELIS_SAMPLES_9OF9_audit.md`](../verification/QC2-P7_FELIS_SAMPLES_9OF9_audit.md).*

21. **`QC2-P7` (`Q2-19` — `9 / 9` `Alice-Bob-SW/felis/samples` sur CPU, `0` Appel QPU Distant)** ✅ CPU (`awaiting H-TIER`) :
    - Reproduction additive scellée (`SHA-256: ae4be6f3...`, artefact Vague 8 `1fc67040...` préservé intact selon la Règle 5, figure 4 panneaux 300 DPI + SVG) des 3 notebooks restants de `Alice-Bob-SW/felis/samples` dans [`run_remaining_felis_samples.py`](../solvers/alice_bob_sdk_tutorials/run_remaining_felis_samples.py) :
      - **`T8` (`An introduction to cat qubits.ipynb`)** : suppression du bit-flip à `30 µs` (`28,51 % -> 4,22 %`, `6,76×`) vs croissance du phase-flip à `0,1 µs` (`3,71 % -> 6,74 %`), cycle QEC `d=3, r=1` sur 5 chats physiques, Bell logique `LOGICAL_EARLY` (`P(00)+P(11) = 0,9997`) et contrôle négatif `NC-AB-TUT-06` de rejet et fuite phase $\to$ bit-flip d'un circuit transmon `H-idle-H` (`10,10 %` vs `0,64 %`, **`15,78×`**).
      - **`T9` (`1_hardware_experiments/2 - Boson 4 tutorial.ipynb` à 5 protocoles)** : sur le jumeau local `create_theory_cat_backend` (`EMU:6Q:PHYSICAL_CATS`, $\kappa_1/2\pi = 2{,}26\text{ kHz}$, $\kappa_2/2\pi = 250\text{ kHz}$), durées de vie $T_Z \in \{23{,}74\text{ s}, 5\,512{,}7\text{ s}, 1{,}556\cdot 10^6\text{ s}\}$ (`<= 0,52 %` de Les Houches), SPAM $Z$ ($\gamma = 0{,}898$), extraction de **$T_1 = 70{,}61 \pm 0{,}85\text{ µs}$** (`0,21 %` vs `70,46 µs`), décroissance alternée $(-1)^n$ de $P_+|Z^n|M_X$ sous `optimization_level=0` (`6,91 % -> 5,28 % -> 4,51 %` vs artefact `0,012 %` sous `optimization_level=2`, `NC-AB-TUT-07`), et jumeau Lindblad à deux photons $Z(\pi)$ non-adiabatique ($\gamma = -2{,}22$, distance de trace **`<= 1,34e-10`** vs QuTiP `5.3.1` et **`<= 6,81e-11`** vs `expm_multiply` $1024\times 1024$).
      - **`T10` (`2_algorithms/2 - Shor's algorithm ... Qrisp.ipynb`)** : circuit `Qrisp 0.9.10` `QuantumModulus(15)` à `13` qubits ([`qrisp_shor_n15_a2.qasm`](../solvers/alice_bob_sdk_tutorials/qrisp_shor_n15_a2.qasm), `4` pics QPE exacts `0,25` à `8,83e-15`, pureté modulaire `0,25`), factorisation de bout en bout **`15 = (3, 5)`** ($r=4$) sur `LOGICAL_NOISELESS` et `LOGICAL_TARGET`, table de faisabilité corrigée (`Cell 40` amont inversée : `LOGICAL_TARGET` `LER/ERUB = 1,72e-9` vs `LOGICAL_EARLY` **`400,1× ERUB`**, `NC-AB-TUT-08`), portant [`real_local_checks.py`](../solvers/quantumlm_loop/real_local_checks.py) à **`16/16` vraies suites CPU** (`LL-25`).

### Vague 10 — Exemples Étendus de l'Écosystème `Alice-Bob-SW` (`QC2-P8` : `Q2-20` & `Q3-10` — ETH Quantum Hackathon 2026 `75D`, Devoxx France 2026, `anb-estimator` `secp256k1` & Shard CPU 12 Tâches) et Passerelles [`AgoraSwarmHermes#7`](https://github.com/xaviercallens/AgoraSwarmHermes/pull/7) / [`#8`](https://github.com/xaviercallens/AgoraSwarmHermes/pull/8) (**`Q2-20` & `Q3-10` ✅ audités `awaiting H-TIER`** · **`17/17` suites CPU**)
> *Pré-enregistrement scellé au commit `c46b5dd` (`tag: prereg/qc2-P8`). Rapport d'audit indépendant `T1-Verifier` (formule analytique de Rabi $\mathrm{SU}(2)$ + `DOP853` + 3e solveur superopérateur creux `expm_multiply` $5625\times 5625$) : [`verification/QC2-P8_HACKATHON_DEVOXX_ANB_EXAMPLES_audit.md`](../verification/QC2-P8_HACKATHON_DEVOXX_ANB_EXAMPLES_audit.md).*

22. **`QC2-P8` (`Q2-20` & `Q3-10` — 3 Dépôts d'Exemples Officiels `Alice-Bob-SW` Supplémentaires & Shard 2 Tours à 12 Tâches sur CPU)** ✅ CPU (`awaiting H-TIER`) :
    - **`T11` (`alice-bob-eth-quantum-hackathon-2026`, Partie 1)** : calibration en ligne CMA-ES d'impulsion $\pi$ sous dérive sinusoïdale d'amplitude (`±65 %`) et de fréquence (`±2 MHz`) sur `80` époques via `Dynamiqs 0.3.7` (`dq.sesolve` + `dq.modulated`), ramenant l'infidélité médiane à **`1,13 × 10⁻⁵`** contre `0,3974` sans suivi (**`22 958×`**, `NC-AB-TUT-09`, accord `1,16 × 10⁻¹⁰` avec la formule analytique fermée de Rabi).
    - **`T12` (`alice-bob-eth-quantum-hackathon-2026`, Partie 2 & Core Challenge)** : équation maîtresse couplée mémoire-buffer à 2 modes **`75D`** ($N_a=15, N_b=5$, fidélité $|\mathcal{C}_2^+\rangle = 0{,}999895$, distance de trace **`3,93 × 10⁻⁹`** vs `QuTiP 5.3.1` et **`2,32 × 10⁻⁹`** vs `expm_multiply` $5625\times 5625$), restauration du biais $\eta = T_Z / T_X$ à $\kappa_a = 1\text{ MHz}$ sous dérive complexe à 4 boutons (**`244,32`** contre `10,51` non compensé, **`23,24×`**), et loi quadratique de demi-angle $\alpha^2 = \epsilon_d / g_2^*$ (`NC-AB-TUT-10` : `4,99 × 10⁻⁵ < 0,25` à $\Delta\phi_p = \pi$).
    - **`T13` (`devoxx-france-2026` & `anb-estimator` `secp256k1`)** : vérification exacte des `100` cellules et des `4` coins physiques de `devoxx_demo.ipynb`, et comparaison sur `secp256k1` (`2 326` qubits logiques, `417 566 265` CX, `324 359 510` CCX) entre l'optimum mono-régime fragile (`d=9, n=14`, `100 %` d'échec à $10^{-4}$) et le minimax Dual-Scale (`d=19, n=15`, $p_X^{\mathrm{sat}} = 10^{-14}$, pire cas **`7,80 % < 16,65 %`**).
    - **`Q3-10` & Passerelles `AgoraSwarmHermes`** : shard additif déconfondu en longueur [`wave10_alice_bob_sdk_examples_2turn_cpu.jsonl`](../solvers/quantumlm_loop/shards/wave10_alice_bob_sdk_examples_2turn_cpu.jsonl) (`SHA-256: b7fbc1be...`, `AUROC(len) = 53/96 = 0,5521`, `difflib <= 0,5179 < 0,85`), portant [`real_local_checks.py`](../solvers/quantumlm_loop/real_local_checks.py) à **`17/17` vraies suites CPU** (`LL-26`) et couplé aux PRs [`AgoraSwarmHermes#7`](https://github.com/xaviercallens/AgoraSwarmHermes/pull/7) (orchestrateur `ROADMAP_QUEUE_2H.json` + Second Brain Wiki) et [`AgoraSwarmHermes#8`](https://github.com/xaviercallens/AgoraSwarmHermes/pull/8) (catalogue de `15` paires d'exemples quantiques déconfondus + récolte Lesson-I4 des `75` paires quantiques vérifiées).

### Vague 11 — Campagne Multi-Agents de Formalisation Lean 4 des Ordinateurs Quantiques (`QC-LEAN-W11A` & `QC-LEAN-W11B` : `Q2-21`, `Q2-22`, `Q4-14`, `Q4-15`, `Q3-11` — `316` Théorèmes Publics `CatCircuits` + PRs Coordonnées [`AgoraSwarmHermes#10`](https://github.com/xaviercallens/AgoraSwarmHermes/pull/10) & [`CryptoShield#16`](https://github.com/xaviercallens/SocrateAI-Scientific-CryptoShield/pull/16)) (**`Q2-21..22`, `Q4-14..15`, `Q3-11` ✅ audités `awaiting H-TIER`** · **`18/18` suites CPU**)
> *Pré-enregistrements scellés aux commits `b0b2c38` (`tag: prereg/qc-lean-w11a`) et `e5e7c2c` (`tag: prereg/qc-lean-w11b`). Rapports d'audits indépendants `T1-Verifier` : [`verification/QC_LEAN_W11A_PAULI_LDPCCAT_audit.md`](../verification/QC_LEAN_W11A_PAULI_LDPCCAT_audit.md) et [`verification/QC_LEAN_W11B_HOARE_TWOPHOTON_audit.md`](../verification/QC_LEAN_W11B_HOARE_TWOPHOTON_audit.md).*

23. **`QC-LEAN-W11A` (`Q2-21` & `Q4-14` — Revue de Littérature Lean 4 Quantum Computing 2025–2026, Trame Symplectique de Pauli Préservant le Biais & Code Produit 2D LDPC-Chat, [`PR #15`](https://github.com/xaviercallens/SocrateAI-Scientific-QuantumComputing/pull/15))** ✅ Lean `v4.34.1` (`awaiting H-TIER`) :
    - **Revue de littérature vérifiée ([`docs/LEAN4_QUANTUM_COMPUTING_LITERATURE_REVIEW.md`](LEAN4_QUANTUM_COMPUTING_LITERATURE_REVIEW.md))** : synthèse comparative de `12` dépôts et publications Lean 4 Quantum Computing 2025–2026 (`google-deepmind/formal-quantum-computation`, `Timeroot/Lean-QuantumInfo` / `Physlib`, `QECLean`, `VerifiedQC/Lean-QEC`, `Hayata-Yamasaki-Group/lean-quantum`, `inQWIRE/LeanQuantum`, `QudeLeap/Lean-QuantumAlg`, `LionSR/QICLean`, `QuAIR/Lean-QIT`, `lean-haar`, He & Zeng *PRX Intelligence*, `zxLean`) et capitalisation des dépôts `xaviercallens/*`.
    - **[`CatCircuits/SymplecticPauliCatFrame.lean`](../lean/CatCircuits/SymplecticPauliCatFrame.lean) (`47` théorèmes publics, `0 sorry`, `0 Classical.choice`)** : algèbre symplectique de Pauli à $n$ qubits, conjugaison de Clifford et théorème structurel établissant que l'ensemble de portes préservant le biais des qubits de chat (`I`, `Z`, `CX`, `CZ`, `CCX`-phase) maintient invariant le sous-groupe d'erreur purement déphasant $\{I, Z\}^n$, tandis qu'une porte d'Hadamard transmon (`NC-LEAN-W11A-01`) convertit $Z \mapsto X$ et qu'un `SWAP` (`NC-LEAN-W11A-02`) échange les erreurs bit-flip entre fils.
    - **[`CatCircuits/ProductCodeLDPCCat.lean`](../lean/CatCircuits/ProductCodeLDPCCat.lean) (`32` théorèmes publics, `0 sorry`)** : code produit 2D LDPC-chat $H_8 [8,4,4] \otimes \mathrm{Rep}_5 [5,1,5]$ (`40` qubits de chat physiques sur grille $5\times 8$, dimension `4`, distance minimale $d_Z = 20$), détection de toutes les erreurs de poids `<= 19`, correction exacte de l'effacement complet d'une ligne de `8` chats et relèvement CSS orthogonal (`NC-LEAN-W11A-03`, `NC-LEAN-W11A-04`).
24. **`QC-LEAN-W11B` (`Q2-22`, `Q4-15` & `Q3-11` — Calcul de Hoare & Ressources / Non-Repliement `Boson 4`, Anneau $\mathbb{Z}[i]$ du Chat 2-Modes & Shor $N=15$, `316` Théorèmes `CatCircuits`) + PRs [`AgoraSwarmHermes#10`](https://github.com/xaviercallens/AgoraSwarmHermes/pull/10) & [`CryptoShield#16`](https://github.com/xaviercallens/SocrateAI-Scientific-CryptoShield/pull/16)** ✅ Lean `v4.34.1` (`awaiting H-TIER`) :
    - **[`CatCircuits/QuantumHoareResourceCalculus.lean`](../lean/CatCircuits/QuantumHoareResourceCalculus.lean) (`43` théorèmes publics, `0 sorry`, `0 Classical.choice`)** : langage classico-quantique `CQProg`, monoïde de coût de portes & profondeur parallèle `Nat.max` (Frame Lemma sur fils disjoints), validité des triplets de Hoare `wpDet`/`ValidResourceTriple`, borne entière de survie de Bernoulli/ERUB, Table IV de Gouzien *et al.* (`arXiv:2302.06639`, `secp256k1` `2 326` LQ, `417 566 265` `CX`, `324 359 510` `CCX`), et séparation formelle `NC-LEAN-W11B-01` entre identité unitaire $Z^{2k} = I$ et décroissance Markovienne stricte $(q - 2e)^{2k} < q^{2k}$ sur `Boson 4` (`8618^6 < 10^{24}$).
    - **[`CatCircuits/TwoPhotonCatHalfAngleAndShor.lean`](../lean/CatCircuits/TwoPhotonCatHalfAngleAndShor.lean) (`24` théorèmes publics, `0 sorry`)** : arithmétique de Gauss $\mathbb{Z}[i]$, lieu stationnaire du chat à deux modes $\alpha^2 g_2^* = \epsilon_d$, loi quadratique de demi-angle (`(1+i)^2 = 2i`, `(2i)^2 = -4`, absence universelle de lobe réel sous pompe inversée `NC-LEAN-W11B-02`), équivalence `↔` de pré-compensation à 4 boutons (`NC-LEAN-W11B-03`), et arithmétique de Shor d'ordre pair + classification complète des `8` bases inversibles modulo `15` & des `4` pics QPE à 9 bits (`NC-LEAN-W11B-04`).
    - **Synchronisation multi-dépôts (`486` théorèmes Lean 4 sur la machine, `18/18` suites CPU)** : Suite #18 [`test_lean4_quantum_formalization.py`](../solvers/astrolabe_qec/test_lean4_quantum_formalization.py) (`432` déclarations verrouillées sur `9` modules, `316 / 316` théorèmes `CatCircuits` audités), couplée à [`AgoraSwarmHermes#10`](https://github.com/xaviercallens/AgoraSwarmHermes/pull/10) (`QuantumVerificationGate.lean`, portant `AgoraSpec` à `56` théorèmes) et [`SocrateAI-Scientific-CryptoShield#16`](https://github.com/xaviercallens/SocrateAI-Scientific-CryptoShield/pull/16) (`CatQubitCryptanalysisThresholds.lean`, `24` théorèmes constructifs sans `Classical.choice`, `LL-27`).

### Vague 12 — Équivalence Pipeline RTL FPGA `Astrolabe-QEC` & Rayon de Voronoï $R_{\mathrm{cov}}(E_8)=1$, Distillation Reed–Muller $[[15,1,3]]$ Biaisée, Oracle Noyau Lean 4 à `5` Shards (`76` Triplets) & Campagne GPU Tesla T4 [`AgoraSwarmHermes#12`](https://github.com/xaviercallens/AgoraSwarmHermes/pull/12) (**`Q4-16`, `Q2-23`, `Q3-12` ✅ audités `awaiting H-TIER`** · **`378` théorèmes `CatCircuits`** · **`19/19` suites CPU**)
> *Pré-enregistrement scellé au commit `c7b091b` (`tag: prereg/qc-w12`). Rapport d'audit indépendant `T1-Verifier` (`1 000` vecteurs streaming `iverilog` + `197` bulles vs `rustc -O` `#![no_std]` + audit exhaustif $2^{15}$ $\mathbb{F}_2^{15}$) : [`verification/QC_W12_RTL_DISTILL_LEAN_ORACLE_audit.md`](../verification/QC_W12_RTL_DISTILL_LEAN_ORACLE_audit.md).*

25. **`QC-W12` (`Q4-16`, `Q2-23` & `Q3-12` — Pont Formel RTL FPGA / FTQC Biaisé & Boucle Fermée Lean 4 ↔ GPU Tesla T4)** ✅ Lean `v4.34.1` + RTL + CPU (`awaiting H-TIER`) :
    - **[`CatCircuits/AstrolabeFpgaPipelineEquiv.lean`](../lean/CatCircuits/AstrolabeFpgaPipelineEquiv.lean) (`31` théorèmes publics, `0 sorry`)** : équivalence entre l'arbre binaire matériel de comparateurs à 3 niveaux `treeArgmax8` et `argmaxAbsErr` (`NC-W12-01a` rejetant `>=`), exactitude sans saturation de la table `LUT5 {0,1,4,9,16}` grâce au confinement post-bascule $|y_k - 2 w_k| \le 4$ (`NC-W12-01b` rejetant `LUT4`), théorème global du rayon de recouvrement de Voronoï **$\mathrm{distSq}(y, \mathrm{decodeE8Int}(y)) \le 16$** sur tout $\mathbb{Z}^8$ ($R_{\mathrm{cov}}(E_8) = 1$, optimal en $(4,0^7)$), absence de débordement signé `16` bits sur la plage CAN signée `13` bits `[-4092, 4092]^8`, et équivalence cycle-exacte `t + 2` sans aléa du pipeline synchrone 2 étages de [`astrolabe_e8_decoder.v`](../solvers/astrolabe_qec/rtl/astrolabe_e8_decoder.v) (recoupée sur `1 000 / 1 000` vecteurs streaming `iverilog` contre `rustc -O` `#![no_std]`).
    - **[`CatCircuits/BiasedCatMagicDistillation.lean`](../lean/CatCircuits/BiasedCatMagicDistillation.lean) (`31` théorèmes publics, `0 sorry`, `0 Classical.choice` & `0 Quot.sound`, `⊆ {propext}`)** : matrices CSS constructives $H_X$ ($4\times 15$, poids `8`) et $H_Z$ ($10\times 15$, poids `8` et `4`) du code de Reed–Muller poinçonné $[[15, 1, 3]]$ (`arXiv:quant-ph/0403025`), triorthogonalité modulo `8` de la porte transversale $\bar{T}^\dagger$ ($d_X = 7, d_Z = 3$), décompte exact de **`35`** erreurs $Z$ de poids `3` indétectées sur `455`, suppression cubique $35 e^3 < e q^2$ pour $6 e \le q$ (`> 28 571×` à $10^{-3}$, `NC-W12-02a` à $p=1/5$) et réduction stricte du volume espace-temps sous bruit biaisé de chats (`1 365 < 10 185` qubits-cycles à $d_Z = 7$, `NC-W12-02b`).
    - **`Q3-12` & Délégation GPU Tesla T4 ([`AgoraSwarmHermes#12`](https://github.com/xaviercallens/AgoraSwarmHermes/pull/12))** : oracle déterministe au noyau Lean 4 [`lean4_quantum_oracle.py`](../solvers/quantumlm_loop/lean4_quantum_oracle.py) (`15/15` sondes `NC-W12-04` bloquées) + 5e shard scellé [`wave12_lean4_quantum_constructive_2turn_cpu.jsonl`](../solvers/quantumlm_loop/shards/wave12_lean4_quantum_constructive_2turn_cpu.jsonl) (`SHA-256: 28aac121...`, `16` preuves constructives Lean 4, `AUROC(len) = 65/128 = 0,5078`, `difflib <= 0,3654 < 0,85`), portant [`train_ker_v0_t4_overnight.py`](../solvers/quantumlm_loop/train_ker_v0_t4_overnight.py) à **`76` triplets vérifiés sur `5` shards**, [`real_local_checks.py`](../solvers/quantumlm_loop/real_local_checks.py) à **`19/19` suites CPU** (`378` théorèmes `CatCircuits`, `548` déclarations verrouillées) et livrant la campagne GPU Tesla T4 prête en 1 commande sur [`AgoraSwarmHermes#12`](https://github.com/xaviercallens/AgoraSwarmHermes/pull/12) (`LL-28`).

---

## 3. Portes humaines & garde-fous d'extinction non négociables

| Porte / Garde | Ce qu'elle verrouille | Décideur |
|---|---|---|
| **`H-GO-1` / `H-GO-2`** | Passage de la planification (P0) à l'implémentation des Vagues 1, 2 et 3 (ouvertes le `2026-12-14`). | Propriétaire (Xavier) |
| **`H-GO-3`** | Passage du cadrage `QC4-P0` à l'implémentation de code de **QC Stream 4** (`Q4-01`..`Q4-07`, en commençant par `prereg/QC4-P1.json` & `AstrolabeE8QEC.lean`). | Propriétaire (Xavier) |
| **`H-GCP` + Auto-Stop CPU/GPU** | Allocation de toute VM cloud GPU (Spot T4/L4 QC3 ou `Dynamiqs` `Q4-06`), VM batch CPU cloud dédiée ou crédit QPU (`Boson 4`), avec extinction automatique obligatoire en fin de tâche via [`scripts/vm_autostop_guard.sh`](../scripts/vm_autostop_guard.sh). | Propriétaire (Xavier) |
| **`H-TIER`** | Toute promotion de tier épistémique (`C → N/B`, `B → A`), validation d'un énoncé Lean figé ou promotion d'un checkpoint `JEPA-QuantumLM`. | Propriétaire + vérificateur humain |
| **`H-EXT`** | Toute action publique vers un tiers : fork/PR/issue sur `Alice-Bob-SW/*`, partage sur *The Cat Tree* ou contact vers Alice & Bob, ENS, Institut Néel (Pr H. Godfrin), LMF, Inria QUANTIC, École Polytechnique. | Propriétaire |
| **`H-PUB`** | Création d'une release GitHub, d'un DOI Zenodo, d'un dépôt arXiv ou d'un `hf upload` (`callensxavier/*`). | Propriétaire |

