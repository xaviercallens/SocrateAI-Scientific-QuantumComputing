# ROADMAP — SocrateAI-Scientific-QuantumComputing

**Dernière mise à jour :** 2026-12-14  
**État global :** **Planifié et pré-enregistrable, non implémenté.** Aucun code de production (Lean, Rust, Julia, Python QPU) n'a encore été écrit dans ce dépôt.

Ce dépôt organise désormais **deux streams complémentaires** partageant les mêmes règles épistémiques ([`AGENTS.md`](../AGENTS.md)) et la même boucle opérationnelle ([`program/GOAL.md`](../program/GOAL.md), [`program/LOOP.md`](../program/LOOP.md)) :

| Stream | Objet | Statut (2026-12-14) | Document de référence |
|---|---|---|---|
| **QC Stream 1** | Optimalité universelle planaire → matériel quantique (Rydberg Riesz-6, cristaux de Wigner/excitons sous grilles métalliques, plancher VQE) | P0 ✅ (11 oct. 2026) ; P1–P5 ⛔ non démarrés | [`docs/QC_STREAM1_WORKFLOW.md`](QC_STREAM1_WORKFLOW.md) |
| **QC Stream 2** | **Dual-Scale, optimalité universelle & vérification formelle → Alice & Bob (Cat Qubits, LDPC/Elevator, DiSLOU, Shor/FeMoco)** et écosystème **Paris-Saclay / École Polytechnique** | **QC2-P0 ✅ (14 déc. 2026)** ; QC2-P1–P5 ⛔ planifiés, non implémentés | [`docs/QC_STREAM2_ALICE_BOB_STUDY.md`](QC_STREAM2_ALICE_BOB_STUDY.md) · [`docs/QC_STREAM2_WORKFLOW.md`](QC_STREAM2_WORKFLOW.md) |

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
    end

    subgraph QC2["QC Stream 2 — Alice & Bob / Saclay-IP Paris"]
        W4["QC2-P1 (W4)\nLean 4 inconditionnel (Tier A)\ndelayed_mbu ≡ immediate_mbu\n+ Audit DAG schar-code"]
        W1["QC2-P2 (W1)\nDual-Scale Minimax anb-estimator\n(LDPC-cat + Elevator + p_X^sat)"]
        W3["QC2-P3 (W3)\nDiSLOUTrajectories.jl\nSchur ordonné + Enveloppes Arb"]
        W2["QC2-P4 (W2)\nGKP symplectique (Φ₆^Sp > 0)\n+ Crosstalk 2D A2 flip-chip"]
        W5["QC2-P5\nPackaging, PRs upstream & Outreach\n(Porte humaine H-EXT)"]
    end

    subgraph QC1["QC Stream 1 — Matériel analogique & VQE"]
        Q1P1["QC1-P1\nAudit T1 + lemme image-charge"]
        Q1P2["QC1-P2..P4\nRiesz-6 Aquila, Enveloppe grilles,\nCallback plancher VQE"]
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
```

---

## 2. Planification par vagues (sans implémentation à ce stade)

L'ordonnancement privilégie les résultats **inconditionnels** et **directement vérifiables** qui répondent à des limites explicitement documentées par Alice & Bob.

### Vague 0 — Préparation & Gouvernance ✅ (2026-12-14)
- [x] Scan local + GitHub (`xaviercallens`, `Alice-Bob-SW`) + veille math/QC sept.–déc. 2026 (`2610.37839`, `2610.37840`, `2610.36067`, `2601.10786`, `2611.06278`, `2609.17356`).
- [x] Étude scientifique et stratégie Paris-Saclay / École Polytechnique ([`docs/QC_STREAM2_ALICE_BOB_STUDY.md`](QC_STREAM2_ALICE_BOB_STUDY.md)).
- [x] Workflow détaillé avec pré-enregistrements & kill criteria ([`docs/QC_STREAM2_WORKFLOW.md`](QC_STREAM2_WORKFLOW.md)).
- [x] Gouvernance multi-agents ([`AGENTS.md`](../AGENTS.md), [`GEMINI.md`](../GEMINI.md), [`.agent/rules/qc-programme.md`](../.agent/rules/qc-programme.md)), tableau d'objectifs ([`program/GOAL.md`](../program/GOAL.md)), boucle autoresearch ([`program/LOOP.md`](../program/LOOP.md)) et journal d'erreurs ([`LL.md`](../LL.md)).
- [ ] **Jalon conditionnel `Q2-00`** : intégrer `sDPrg/deposit/25190802` dès réception du lien publié / PDF (actuellement 404 public Zenodo).

### Vague 1 — Crédibilité formelle & ingénierie immédiate (Parallélisable : W4 + W1) ⛔
> *Déclenchement : feu vert humain **H-GO-1** + commit des fichiers `prereg/QC2-P1.json` et `prereg/QC2-P2.json`.*

1. **QC2-P1 (W4 — Lean 4 inconditionnel sur `schar-code`)** — *Priorité 1* :
   - Zéro dépendance à `openai/math` ; cible **Tier A pur** (`propext`, `Classical.choice`, `Quot.sound`).
   - Produit : théorème `delayed_mbu_equiv_immediate_mbu` + auditeur DAG Python/Qualtran sur les 4 sous-routines de `Alice-Bob-SW/schar-code` + check de portabilité sur `SelectSwap`/`Phaseup` de FeMoco (`2610.37840`).
   - Passerelle académique directe : **LMF / QUACS (Univ. Paris-Saclay / ENS Paris-Saclay / Inria Saclay)**.
2. **QC2-P2 (W1 — Dual-Scale Minimax pour `anb-estimator`)** — *Priorité 1* :
   - Paramétrage continu $(\kappa_1/\kappa_2, p_X^{\text{sat}}, 1/\kappa_2)$, traits `LdpcCatCode` (`2401.09541`, ferme l'issue #1) et `ElevatorConcatCode` (`2601.10786`, coût portes logiques étiqueté Tier C).
   - Moteur de regret minimax à deux étages $\Phi_{\text{chip}}(\Lambda)$ calibré sur RSA-2048, ECDLP-256 et FeMoco-54/76.
   - Vérification indépendante : reproduction des points publiés de `2302.06639`, `2610.37839`, `2610.37840` avant tout calcul minimax.

### Vague 2 — Certification numérique & Géométrie bosonique (Parallélisable : W3 + W2) ⛔
> *Déclenchement : feu vert humain **H-GO-2** + pré-enregistrements `prereg/QC2-P3.json` et `prereg/QC2-P4.json`.*

3. **QC2-P3 (W3 — Certification de `DiSLOUTrajectories.jl`)** — *Priorité 2* :
   - Dispatch hybride Diagonal / **Schur ordonné** (`ordschur!`, $G = I$ exact) pour les régimes mal conditionnés / proches de points exceptionnels (§3.2.1 de `2610.36067`).
   - Borne a posteriori de trajectoire via défaut de normalité de Schur (§3.3.3) + mode `:certified` (`Arblib.jl` / Krawczyk) pour `first_passage.jl`.
   - Étude d'interface Krylov-Schur / Quantics-MPS (`2605.27515`) pour $|\alpha|^2 \ge 20$.
4. **QC2-P4 (W2 — Obstruction Dual-Scale symplectique & Crosstalk 2D $A_2$)** — *Priorité 2* :
   - Preuve + certificat Arb (**Tier B**) de **$\Phi_6^{\mathrm{Sp}} \ge \Phi_6 > 0$** (obstruction à 3 modes GKP : $E_6$ vs $E_6^*$) et recherche `frustopt` du réseau symplectiquement isodual minimax en $\mathbb{R}^6$.
   - Étude quantitative finie-$N$ du crosstalk sur puce 2D LDPC-cat ($A_2$ vs $\mathbb{Z}^2$ : dipolaire $1/r^3$ hors-plan / enveloppe isotrope + évanescent $e^{-r/\xi}$ bénéficiant du gain $+7{,}46\%$ de distance minimale).

### Vague 3 — Harmonisation QC Stream 1 & Passerelles transverses ⛔
> *Déclenchement : après validation humaine des premiers échelons QC2 ou en parallèle sur agent dédié.*

5. **QC1-P1 → P4** : ré-audit `lean-proof-gate` + ajout d'`arXiv:2611.06278` (unicité $A_2$) et `arXiv:2609.17356` (3D FCC/BCC) dans le corpus ; lemme image-charge (P1.2) ; callback VQE `check_reported_energy` (P4.2) compatible Qiskit 2.x + `qiskit-alice-bob-provider`.
6. **Passerelles dépôts frères** :
   - Mise à jour du feed signé `SocrateAI-Scientific-CryptoShield` avec `arXiv:2610.37839` / `ePrint 2026/2665` (avec réserves bit-flip explicites).
   - PR rapide `qiskit-alice-bob-provider` #81 (si validée via `H-EXT`).

### Vague 4 — Packaging, Relecture humaine & Valorisation Saclay / IP Paris / Alice & Bob ⛔
> *Déclenchement : **Porte humaine `H-EXT`** obligatoire.*

7. **QC2-P5** :
   - Constitution de 2 notes techniques auto-portantes (W4 pour LMF/QUACS + Alice & Bob ; W1+W2+W3 pour QUANTIC / Leverrier / Quantum-Saclay / Alice & Bob).
   - Ouverture contrôlée des PRs upstream (`anb-estimator`, `DiSLOUTrajectories.jl`, `schar-code`, `qiskit-alice-bob-provider`) après relecture indépendante complète et accord explicite du propriétaire.
   - Décision humaine de dépôt Zenodo / soumission arXiv (Porte `H-PUB`).

---

## 3. Portes humaines non négociables

| Porte | Ce qu'elle verrouille | Décideur |
|---|---|---|
| **`H-GO-1` / `H-GO-2`** | Passage de la planification (P0) à l'implémentation de code (Vagues 1 et 2). | Propriétaire (Xavier) |
| **`H-TIER`** | Toute promotion de tier épistémique (`C → N/B`, `B → A`, ou validation d'un énoncé Lean figé). | Propriétaire + vérificateur humain |
| **`H-EXT`** | Toute action publique vers un tiers : fork/PR/issue sur `Alice-Bob-SW/*`, e-mail ou partage vers Alice & Bob, LMF, Inria QUANTIC, École Polytechnique. | Propriétaire |
| **`H-PUB`** | Création d'une release GitHub, d'un DOI Zenodo ou d'un préprint arXiv. | Propriétaire |
