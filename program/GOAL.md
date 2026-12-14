# GOAL — Programme SocrateAI Quantum Computing (QC Stream 1 & QC Stream 2 — Alice & Bob)

**Dernière mise à jour :** 2026-12-14  
**État courant :** **Phase P0 / QC2-P0 terminée (planification & étude). Implémentation bloquée en attente de la porte humaine `H-GO-1`.**

**But global.** Produire des contributions mathématiques, formelles (Lean 4) et numériques certifiées (Rust / Julia / Arb) de niveau recherche, directement vérifiables et utiles à **Alice & Bob** et à l'écosystème **Paris-Saclay / École Polytechnique / Inria**, sans surdéclarer aucun tier épistémique.

**Mesure de progrès.** Nombre d'échelons clos (Tier A sans `sorry`, Tier B certifié Arb, ou Tier N/L reproductible avec contrôle négatif), chacun audité par un **agent vérificateur indépendant** (`Producteur ≠ Vérificateur`) puis validé par le propriétaire.

---

## 1. Échelons — QC Stream 2 (Alice & Bob · Paris-Saclay / École Polytechnique)

| ID | Chantier | Échelon (objectif précis) | Tier visé | Producteur | Vérificateur | Critère de clôture | Budget | État (2026-12-14) |
|---|---|---|---|---|---|---|---|---|
| **`Q2-00`** | Entrée externe | Auditer `sDPrg/deposit/25190802` et l'intégrer dans l'étude QC2 | L | `T0-Architect` | `T1-Verifier` | Source accessible lue, chiffres/équations vérifiés, étude mise à jour | 1 | **bloqué (404 public Zenodo — attente lien/PDF)** |
| **`Q2-01`** | W4 (`schar-code`) | Pré-enregistrer `prereg/QC2-P1.json` et figer les 3 énoncés Lean dans `lean/CatCircuits/DelayedMBU.lean` | A (énoncés) | `T0-Architect` | Humain (`H-TIER`) | Tag `prereg/qc2-P1` + énoncés compilant avec `sorry` validés humain | 1 | **bloqué : porte `H-GO-1`** |
| **`Q2-02`** | W4 (`schar-code`) | Prouver `mx_commutes_diag_ctrl`, `phaseup_merge_xor`, `delayed_mbu_phase_equiv` en Lean 4 **inconditionnel** | **A** | `T1-Lean-Prover` | `T1-Verifier` | `lake build` vert, 0 `sorry`, `#print axioms` ⊆ `{propext, Classical.choice, Quot.sound}` | 4 | bloqué (`Q2-01`) |
| **`Q2-03`** | W4 (`schar-code`) | Auditeur statique DAG Qualtran sur les 4 sous-routines `delayed_mbu` + contrôle négatif (porte $H$ injectée) | B / N | `T1-Lean-Prover` | `T1-Verifier` | 4/4 sous-routines vérifiées (ou bug réel documenté), 100 % contrôles négatifs rejetés | 2 | bloqué (`Q2-01`) |
| **`Q2-04`** | W4 (FeMoco) | Vérifier la portabilité du lemme `delayed_mbu` sur `SelectSwap`/`Phaseup` de `arXiv:2610.37840` | A / L | `T1-Lean-Prover` | `T1-Verifier` | Tableau d'adéquation préconditions vs §V.1–V.2 de `2610.37840` | 2 | bloqué (`Q2-02`) |
| **`Q2-05`** | W1 (`anb-estimator`) | Pré-enregistrer `prereg/QC2-P2.json` ; généraliser `CatQubitParams` $(\kappa_1/\kappa_2, p_X^{\text{sat}}, 1/\kappa_2)$ + traits `LdpcCatCode` & `ElevatorConcatCode` | N / C | `T1-Rust-Estimator` | `T1-Verifier` | `cargo test` vert + reproduction `tests/paper_examples.rs` bit-pour-bit | 3 | **bloqué : porte `H-GO-1`** |
| **`Q2-06`** | W1 (`anb-estimator`) | Calibration croisée RSA-2048 (`2610.37839`) et FeMoco-54/76 (`2610.37840`) | N | `T1-Rust-Estimator` | `T1-Verifier` (Python) | Écart ≤ 5 % sur les 6 points publiés ; double calcul Rust vs Python concordant | 2 | bloqué (`Q2-05`) |
| **`Q2-07`** | W1 (`anb-estimator`) | Moteur **Dual-Scale Minimax Regret** $\Phi_{\text{chip}}(\Lambda)$ (`frustopt`) : architectures robustes Carbon/Oxygen sur $[T_X = 1\text{ h}, 100\text{ ans}]$ | N / B | `T1-Rust-Estimator` | `T1-Verifier` | Frontière de regret reproductible + sensibilité $\gamma_{\text{gate}}$ Elevator (Tier C explicite) | 3 | bloqué (`Q2-06`) |
| **`Q2-08`** | W3 (`DiSLOU`) | Pré-enregistrer `prereg/QC2-P3.json` ; implémenter le dispatch hybride Diagonal / **Schur ordonné** (`ordschur!`) | N | `T1-Julia-DiSLOU` | `T1-Verifier` | Surcoût $< 5\%$ hors EP ; erreur $< 10^{-4}$ au point exceptionnel ($\kappa(V) \ge 10^8$) vs équation maîtresse | 3 | **bloqué : porte `H-GO-2`** |
| **`Q2-09`** | W3 (`DiSLOU`) | Borne d'amplification non-normale par segment (défaut de normalité de Schur) + mode `:certified` (`Arblib.jl` / Krawczyk) sur `first_passage` | **B** | `T1-Julia-DiSLOU` | `T1-Verifier` | 100 % des temps de saut testés certifiés + borne d'amplification non triviale sur le cat 2-modes (§5 `2610.36067`) | 3 | bloqué (`Q2-08`) |
| **`Q2-10`** | W3 (`DiSLOU`) | Note d'architecture + benchmark mémoire Krylov-Schur / Quantics-MPS (`arXiv:2605.27515`) pour $|\alpha|^2 \in \{10, 20, 30\}$ | N / L | `T1-Julia-DiSLOU` | `T0-Architect` | Courbe de passage à l'échelle mémoire/temps reproductible | 2 | bloqué (`Q2-08`) |
| **`Q2-11`** | W2-A (Bosonic GKP) | Pré-enregistrer `prereg/QC2-P4.json` ; preuve & certificat Arb de l'obstruction GKP 3-modes **$\Phi_6^{\mathrm{Sp}} \ge \Phi_6 > 0$** | **B** | `T1-Bosonic-Geometer` | `T1-Verifier` (Arb) | Certificat Arb reproductible de $t_6 > 0$ + coïncidence $\Theta_{\Lambda^\perp} = \Theta_{\Lambda^*}$ vérifiée | 4 | **bloqué : porte `H-GO-2`** |
| **`Q2-12`** | W2-A (Bosonic GKP) | Recherche `frustopt` sur $\mathrm{Sp}(6, \mathbb{R})$ du réseau GKP 3-modes minimax + tableau unifié $m \in \{1,2,3,4\}$ ($A_2, D_4, \text{minimax}_6, E_8$) | N | `T1-Bosonic-Geometer` | `T1-Verifier` | Réseau candidat + évaluation sous $\mathcal{N}_\sigma$, $\sigma \in [0{,}15, 0{,}60]$ | 3 | bloqué (`Q2-11`) |
| **`Q2-13`** | W2-B (Puce 2D $A_2$) | Étude finie-$N$ ($N \in \{64, 256, 758, 2000\}$) du crosstalk $A_2$ vs $\mathbb{Z}^2$ ($1/r^3$ vertical/enveloppe, $e^{-r/\xi}$, $K_0$, **contrôle négatif anisotropie CPW**) | N / L | `T1-Bosonic-Geometer` | `T1-Verifier` | Courbes reproductibles + compatibilité graphe LDPC-cat (`2401.09541`) | 2 | bloqué (`Q2-11`) |
| **`Q2-14`** | Passerelles | Màj corpus/litreview QC1 (`2611.06278`, `2609.17356`), proposition feed `CryptoShield` (`2610.37839`), patch local `qiskit-alice-bob-provider` #81 | L / N | `T2-Grind` / `T1` | `T1-Verifier` | Diffs propres prêts localement, tests locaux verts | 2 | bloqué (`H-GO-1`) |
| **`Q2-15`** | Valorisation Saclay | Rédaction de 2 notes techniques auto-portantes : Note A (W4 pour LMF/QUACS + Alice & Bob) & Note B (W1+W2+W3 pour QUANTIC/IP Paris/Alice & Bob) | L / A / B | `T0-Architect` | Humain | Notes complètes avec tiers explicites, zéro surdéclaration, reproductibilité 1-commande | 3 | bloqué (Vagues 1–2) |
| **`Q2-16`** | Upstream / Outreach | Ouverture des PRs vers `Alice-Bob-SW/*`, prise de contact Saclay / Polytechnique / Alice & Bob, dépôt Zenodo | — | Humain + `T0` | Humain | **Accord explicite `H-EXT` et `H-PUB`** | — | **bloqué : portes `H-EXT` / `H-PUB`** |

---

## 2. Rappel des échelons — QC Stream 1 (Planar Universal Optimality → Hardware)

Détails dans [`docs/QC_STREAM1_WORKFLOW.md`](../docs/QC_STREAM1_WORKFLOW.md).

| ID | Phase QC1 | Échelon résumé | Tier visé | État (2026-12-14) |
|---|---|---|---|---|
| `Q1-P0` | P0 | Préparation, 73 papiers, Chroma `qc_literature` & `qc_streams` | L | ✅ fait (2026-10-11) |
| `Q1-P1` | P1 | Re-run `lean-proof-gate`, lemme image-charge simple plan (P1.2), pont `QuantumFluids` (P1.3), hypothèse Rydberg $C_6/r^6$ (P1.4) | A-cond / A | ⛔ bloqué (`H-GO-1`) |
| `Q1-P2` | P2 | Benchmark de vérification Riesz-6 sur grille triangulaire (baselines Rust + émulation `braket_ahs` / `bloqade-analog`) | N | ⛔ non démarré |
| `Q1-P3` | P3 | Enveloppe d'exploitation sous grilles métalliques (cristaux Wigner/excitons + Lindemann) | A-cond / N | ⛔ non démarré |
| `Q1-P4` | P4 | Borne finie-$N$ + callback `check_reported_energy` Qiskit 2.x (compatible `qiskit-alice-bob-provider`) vs SDP/RDM | A / N | ⛔ non démarré |
| `Q1-P5` | P5 | Notes courtes géométrie/color-codes et défauts D3 (sans surdéclarer anyons) | L / A-cond | ⛔ basse priorité |

---

## 3. Portes humaines (jamais franchies par un agent seul)

| Porte | Périmètre verrouillé |
|---|---|
| **`H-GO-1`** | Autorisation de démarrer l'implémentation de la **Vague 1** (`Q2-01`..`Q2-07`, `Q2-14`, `Q1-P1`). |
| **`H-GO-2`** | Autorisation de démarrer l'implémentation de la **Vague 2** (`Q2-08`..`Q2-13`). |
| **`H-TIER`** | Toute promotion de tier (`C → N/B`, `B → A`), et tout changement de sens d'un énoncé Lean figé. |
| **`H-EXT`** | Toute interaction externe : fork/PR/issue sur `Alice-Bob-SW/*`, e-mail ou présentation à Alice & Bob, LMF, Inria QUANTIC, École Polytechnique / Quantum-Saclay. |
| **`H-PUB`** | Release GitHub, DOI Zenodo, dépôt arXiv, choix d'auteurs et de licence. |
| **`H-DEL`** | Suppression de fichiers ou de caches (`rm -rf` interdit). |

---

## 4. Critères d'arrêt automatiques

1. **5 itérations sans échelon clos** sur un chantier → gel de la branche et escalade à `T0-Architect` / propriétaire.
2. **Écart non résolu entre deux chemins indépendants** (Rust vs Python, f64 vs Arb, Qualtran vs Lean, ou erreur $> 5\%$ sur un point publié d'Alice & Bob) → arrêt immédiat + diagnostic consigné dans [`LL.md`](../LL.md).
3. **Découverte d'une contradiction ou d'un bug potentiel dans un dépôt `Alice-Bob-SW`** (ex. violation de commutation phase dans `schar-code`) → arrêt immédiat, double vérification indépendante locale, et escalade au propriétaire avant toute communication (`H-EXT`).
