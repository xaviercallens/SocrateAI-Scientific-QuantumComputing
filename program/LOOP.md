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
     - **W2 (Bosonic GKP & Crosstalk 2D)** : re-calcul indépendant Arb de la borne $\Phi_6^{\mathrm{Sp}} \ge t_6 > 0$ + audit de l'anisotropie CPW.
   - En cas de divergence : **arrêt immédiat**, consignation dans [`LL.md`](../LL.md), pas de fusion.
6. **Enregistrer le résultat** :
   - Archiver le rapport du vérificateur dans `verification/<id>_audit.md`.
   - Mettre à jour le tableau dans [`program/GOAL.md`](GOAL.md) et la table des itérations ci-dessous.
   - Commit atomique : `E<id>: <énoncé court> — proposed tier <X> (awaiting H-TIER)`.
7. **Contrôle des portes humaines** :
   - Ne jamais promouvoir un tier seul, ne jamais pousser ou ouvrir une PR externe (`Alice-Bob-SW/*`) sans **`H-EXT`**.

---

## 2. Matrice des environnements d'exécution (à préparer après `H-GO-1`)

| Chantier | Pile technique | Vérificateur objectif |
|---|---|---|
| **W4 / QC1-P1** | Lean `v4.34.1` + Mathlib `v4.34.1` (`d13f23b7`) ; Python 3.12 + `qualtran` (lecture seule de `Alice-Bob-SW/schar-code`) | Noyau Lean (`lake build` + `#print axioms`) + contrôle négatif DAG |
| **W1** | Rust (`cargo`, traits `resource_estimator` compatibles `anb-estimator` + noyau `frustopt`) ; Python 3.12 (double calcul) | `cargo test --release` + reproduction des points publiés (`2302.06639`, `2610.37839`, `2610.37840`) |
| **W3** | Julia 1.11+ (`QuantumToolbox.jl`, `DiSLOUTrajectories.jl`, `Arblib.jl` / `IntervalArithmetic.jl`) | Équation maîtresse exacte + encadrement d'intervalles |
| **W2** | Rust (`frustopt`) + Python `python-flint` (Arb) | Arithmétique de boules Arb avec queues analytiques bornées |

---

## 3. Journal des itérations

| # | Date | Échelon | Agent producteur | Agent vérificateur | Résultat |
|---|---|---|---|---|---|
| 0a | 2026-10-11 | `Q1-P0` | Claude | Claude (re-check) | Préparation QC Stream 1, 73 papiers, Chroma (`qc_literature` 2 574 chunks, `qc_streams` 91 chunks). |
| 0b | 2026-12-14 | `QC2-P0` | Antigravity (`T0-Architect`) | En attente revue humaine (`H-GO-1`) | Scan local + `Alice-Bob-SW` + veille fin 2026 ; étude QC2 Saclay/Polytechnique, roadmap unifiée, gouvernance `AGENTS.md`, `GOAL.md`, `LOOP.md`, `LL.md` (aucune implémentation de code). |
