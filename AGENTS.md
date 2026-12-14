# AGENTS.md — Règles communes et architecture multi-agents (SocrateAI-Scientific-QuantumComputing)

Ce fichier est la **source unique des règles** pour tous les agents opérant sur ce dépôt.
`CLAUDE.md` (Claude Code), `GEMINI.md` (Gemini CLI / Antigravity) et `.agent/rules/qc-programme.md` renvoient ici. En cas de conflit, `AGENTS.md` prévaut.

---

## 1. Mission du programme

Transformer les résultats mathématiques de SocrateAI (optimalité universelle planaire, cadre Dual-Scale / `frustopt`, certification Arb et preuves Lean 4) en **outils de vérification formelle, d'optimisation robuste et de certification numérique** pour le calcul quantique :
- **QC Stream 1** : optimalité universelle planaire → matériel analogique (Rydberg Riesz-6, grilles métalliques, plancher VQE) — [`docs/QC_STREAM1_WORKFLOW.md`](docs/QC_STREAM1_WORKFLOW.md).
- **QC Stream 2** : Dual-Scale, géométrie symplectique & vérification formelle → **Alice & Bob** (Cat Qubits, `anb-estimator`, `DiSLOUTrajectories.jl`, `schar-code`) et écosystème **Paris-Saclay / École Polytechnique** — [`docs/QC_STREAM2_WORKFLOW.md`](docs/QC_STREAM2_WORKFLOW.md).

---

## 2. Tiers épistémiques (obligatoires sur chaque affirmation)

| Tier | Signification | Preuve / vérification exigée |
|---|---|---|
| **A** | Vérifié par le noyau Lean 4 (**inconditionnel**) | `lake build` vert, zéro `sorry`, `#print axioms` ⊆ `{propext, Classical.choice, Quot.sound}` ; `lean-proof-gate` passé. *(Ex. cible W4 `delayed_mbu_phase_equiv`.)* |
| **A-cond** | Vérifié par le noyau Lean 4, **conditionnel** à un théorème importé non relu par des pairs | Idem Tier A, mais l'hypothèse importée (ex. `OAI.AtomicTriangular.universal_energy_minimum`, commit `fd4aeeb2`) est nommée explicitement dans l'énoncé Lean et dans le titre du résultat. |
| **B** | Calcul exact ou certifié par arithmétique de boules / intervalles | Script reproductible, arithmétique exacte ou Arb (`python-flint` / `Arblib.jl`) avec queues analytiquement bornées, sortie archivée et rejouée par un second chemin. |
| **L** | Littérature publiée ou prépublication lue | Identifiant arXiv / DOI / section exacte vérifié (jamais cité de mémoire). Distinguer *peer-reviewed* vs *preprint*. |
| **N** | Résultat numérique en virgule flottante (`f64`) | Script reproductible + graine fixée + contrôle négatif ; jamais présenté comme une preuve. |
| **C** | Conjecture, heuristique ou modèle paramétrique | Marqué explicitement comme Tier C, accompagné d'un test de réfutation (*kill criterion*). |

> **Vocabulaire interdit** : ne jamais écrire « zéro axiome », « entièrement vérifié », « prouve l'avantage quantique » ou « garantit ». Écrire : « dépend uniquement de `propext`, `Classical.choice`, `Quot.sound` » (et préciser la dépendance amont pour **A-cond**).

---

## 3. Règles dures (non négociables)

1. **Énoncés Lean figés.** Les énoncés validés par le propriétaire dans `lean/` sont verrouillés. Un agent peut modifier une *preuve*, jamais le *sens d'un énoncé* sans validation humaine consignée dans `LL.md`.
2. **Producteur ≠ vérificateur.** L'agent qui produit une preuve Lean, un solveur Rust/Julia ou un certificat Arb **ne le valide jamais**. Un agent vérificateur indépendant (modèle distinct si possible) relit, recompile et rejoue par un second chemin sans copier le raisonnement du producteur.
3. **Aucune promotion de tier par une IA seule.** Toute promotion `C → N/B`, `N → B` ou `B → A` passe par une **Porte humaine (`H-TIER`)** et est consignée dans [`LL.md`](LL.md). Un agent propose : `proposed tier X (awaiting review)`.
4. **Aucun nombre inventé.** Toute constante physique ou numérique (taux d'erreur, nombre de qubits, durée, constante de réseau) porte sa source exacte (arXiv + équation/table ou script reproductible).
5. **Pré-enregistrement avant le code.** Avant toute implémentation d'un échelon : écrire `prereg/<id>.json` (hypothèse, métrique, contrôle négatif, critère d'arrêt), commiter et taguer `prereg/<id>`. Aucune réécriture d'un artefact publié ; les corrections s'ajoutent à côté.
6. **Journal des leçons (`LL.md`).** Toute erreur, piège mathématique, divergence entre deux implémentations ou rétraction va immédiatement dans [`LL.md`](LL.md).
7. **Anti-numérologie et hygiène d'analogie.** Ne jamais forcer une analogie mathématique (ex. ne pas prétendre que le compromis $|\alpha|^2$ d'un cat qubit possède une involution exacte $\alpha \leftrightarrow 1/\alpha$, ni confondre un cat qubit 1D avec un code GKP 2D).
8. **Sécurité locale.** `rm -rf` est interdit ; déplacer les fichiers obsolètes à part. Ne pas mélanger les collections Chroma `qc_literature` (littérature) et `qc_streams` (écrits SocrateAI non relus).
9. **Porte humaine externe (`H-EXT`).** **Aucune action publique vers un tiers** (fork, PR, issue, commentaire sur `Alice-Bob-SW/*`, e-mail, soumission Zenodo/arXiv) n'est autorisée sans accord explicite du propriétaire.

---

## 4. Architecture multi-agents & routage des rôles

Chaque échelon de [`program/GOAL.md`](program/GOAL.md) est affecté à un **agent producteur** et un **agent vérificateur indépendant** selon le tableau suivant :

| Rôle agent | Niveau | Domaine / Responsabilité | Périmètre d'écriture autorisé | Critère de passage de relais |
|---|---|---|---|---|
| **`T0-Architect`** | T0 (Opus / Deep Think) | Cadrage scientifique, énoncés Lean figés, pré-enregistrements `prereg/`, arbitrages d'architecture, relecture critique des notes Saclay/Alice & Bob. | `docs/`, `prereg/`, `program/`, `AGENTS.md`, `LL.md` (énoncés Lean uniquement après accord humain). | Pré-enregistrement commité + tagué ; périmètre & kill criterion sans ambiguïté. |
| **`T1-Lean-Prover`** | T1 (Sonnet / Pro) | Preuves Lean 4 pour **W4** (`delayed_mbu_phase_equiv`) et **QC1-P1** (image-charge, pont `QuantumFluids`), auditeur DAG Qualtran (`solvers/schar_audit/`). | `lean/`, `solvers/schar_audit/` (sur branche `exp/qc2-w4-*` ou `exp/qc1-p1-*`). | `lake build` vert + `#print axioms` collé + auditeur DAG passe contrôle négatif → envoi à `T1-Verifier`. |
| **`T1-Rust-Estimator`** | T1 (Sonnet / Pro) | Extension Dual-Scale Minimax **W1** compatible `anb-estimator` (LDPC-cat, Elevator, `frustopt` minimax $\Phi_{\text{chip}}$) et baselines Rust **QC1-P2/P4**. | `solvers/cat_minimax/`, `solvers/riesz6/` (sur branche `exp/qc2-w1-*`). | `cargo test --release` vert + reproduction des points publiés ≤ 5 % → envoi à `T1-Verifier`. |
| **`T1-Julia-DiSLOU`** | T1 (Sonnet / Pro) | Prototype Schur ordonné hybride **W3**, bornes d'amplification non-normale, mode `:certified` (`Arblib.jl` / Krawczyk) et note Krylov-Schur / Quantics-MPS. | `solvers/dislou_schur/` (sur branche `exp/qc2-w3-*`). | Benchmarks point exceptionnel + cat 2-modes reproductibles → envoi à `T1-Verifier`. |
| **`T1-Bosonic-Geometer`** | T1 (Sonnet / Pro) | Obstruction symplectique **W2-A** ($\Phi_6^{\mathrm{Sp}} > 0$ via Arb + `frustopt` sur $\mathrm{Sp}(6,\mathbb{R})$) et étude crosstalk 2D $A_2$ vs $\mathbb{Z}^2$ **W2-B** (avec contrôle anisotropie CPW). | `solvers/bosonic_lattices/` (sur branche `exp/qc2-w2-*`). | Certificats Arb + résultats finis-$N$ archivés → envoi à `T1-Verifier`. |
| **`T1-Verifier`** | T1/T0 (**modèle distinct du producteur**) | **Vérificateur indépendant obligatoire** (Règle 2) : rejoue `lake build` + `lean-proof-gate`, réimplémente les vérifications numériques (Python/Arb contre Rust/Julia), teste les contrôles négatifs, vérifie les citations et la fidélité des énoncés. | Rapports d'audit dans `verification/` et mises à jour `LL.md` / `program/GOAL.md` (jamais le code produit qu'il audite). | Verdict `PASS (proposed tier X — awaiting H-TIER)` ou `FAIL (logged in LL.md)`. |
| **`T2-Grind`** | T2 (Haiku / Flash) | Tactiques Lean répétitives, balayages de grilles reproductibles, mise à jour de métadonnées `corpus/`, vérifications mécaniques **uniquement là où un vérificateur objectif tranche** (noyau Lean, Arb, suite de tests). | Sur branche dédiée sous contrôle d'un agent T1. | 100 % validé par l'oracle objectif (noyau / tests) avant fusion dans la branche T1. |

### Protocole de passation entre agents

```
T0-Architect (prereg + énoncé figé)
      │
      ▼
T1-<Producteur> (branche exp/<id>, budget 30 min/itération)
      │  [artefact reproductible + log d'exécution + contrôle négatif]
      ▼
T1-Verifier (modèle différent, rejoue sans lire la dérivation interne)
      │
      ├── ÉCART / ÉCHEC ──► Arrêt immédiat + entrée LL.md + retour T1/T0
      │
      └── CONFORME ───────► Commit `E<id>: ... — proposed tier X (awaiting review)`
                                  │
                                  ▼
                            Porte humaine (H-TIER / H-EXT / H-PUB)
```

---

## 5. Budgets et critères d'arrêt globaux

- **Budget d'itération** : 30 minutes d'agent (ou 1 unité de budget par expérience dans `program/GOAL.md`).
- **Gel de branche** : 5 itérations consécutives sans clôture d'échelon → gel automatique de la branche et escalade à `T0-Architect` / humain.
- **Divergence entre deux chemins indépendants** (ex. Rust vs Python, f64 vs Arb, Qualtran vs Lean) : **arrêt immédiat** et diagnostic obligatoire dans [`LL.md`](LL.md) avant de poursuivre.
- **Règle d'état actuel (QC2-P0)** : tant que la porte **`H-GO-1`** n'est pas levée par le propriétaire, les agents restent strictement en mode planification / veille / pré-enregistrement (aucune implémentation de code).
