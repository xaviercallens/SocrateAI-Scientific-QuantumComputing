# REUSE_AUDIT — Astrolabe-QEC $E_8$ · Niveau 1 (8 Tranches Temporelles, Lean 4, `#![no_std]` Rust & Banc Alice & Bob)

**Date d'audit :** 2026-12-14  
**Périmètre :** Inventaire des dépôts locaux (`/home/antigravity/xaviercallens/*`) et des dépôts GitHub du compte `xaviercallens` pour le prototype **`Astrolabe-QEC` $E_8$ — Niveau 1 (`QC4-P1`, tag [`prereg/qc4-P1`](../../prereg/QC4-P1.json))**.

---

## 1. Inventaire des dépôts audités (Locaux & GitHub `xaviercallens`)

| Dépôt / Emplacement | Commit épinglé | Statut & Correspondance | Briques réutilisées dans `Astrolabe-QEC` Niveau 1 |
|---|---|---|---|
| **`SocrateAI-Scientific-QuantumComputing`** *(local + GitHub, alias `socrates-lab-scientific-quantum`)* | `ff8e740` (`exp/qc4-p1-temporal8-e8`) | Dépôt hôte actif (`Lean v4.34.1`, `Rust 1.100`, `Python 3.12`) | Projet Lake [`lean/`](../../lean/lakefile.toml) (`CatCircuits` sans dépendance lourde), [`docs/QC_STREAM4_FRUSTRATION_OPTIMIZED_QUANTUM.md`](../../docs/QC_STREAM4_FRUSTRATION_OPTIMIZED_QUANTUM.md), garde d'extinction VM [`scripts/vm_autostop_guard.sh`](../../scripts/vm_autostop_guard.sh), modèles physiques de qubits de chat (`solvers/cat_minimax/`, `solvers/dislou_schur/`). |
| **`SocrateAI-Scientific-Agora-LeanMaster`** *(incluant la bibliothèque **`DualScaleStream2`**)* | `79758248fbd710272dd4f0d05906dcee1c99c0c1` | Accessible via `gh api` (`main`) | **`tools/sorry_grep.py`** (suppression des commentaires/chaînes + auto-test négatif), **`tools/axiom_audit.py`** (porte G3 : vérification `#print axioms` $\subseteq \{\texttt{propext}, \texttt{Classical.choice}, \texttt{Quot.sound}\}$, rejet de `sorryAx` et `Lean.ofReduceBool`), **`tools/statement_lock.py`** (porte G4), protocole `.claude/skills/lean-proof-gate/SKILL.md`, et `DualScaleStream2/Lattice/E8.lean` + `E8PosDef.lean`. |
| **`triangular-universal-optimality-lean`** | `8d591d7201c356fabdfb3f76e1251cc181e5cdfb` | Accessible via `gh api` (`main`) | Géométrie planaire $A_2$ (pavage triangulaire dual du code CSS de Steane $[[7,1,3]]$ et substrat de la 2e couche d'$^4\mathrm{He}$ sur graphite), méthodologie de contrôles négatifs (`lean/Triangular/Controls.lean`, `RED_TEAM_LOG.md`). |
| **`SocrateAI-Scientific-QuantumFluids`** | `bc28e1e151fff7101839fd81a2eeb26d3fdefe30` | Accessible via `gh api` (`master`) | Pont fluides quantiques 2D ($^4\mathrm{He}$ sur graphite / note au Pr Henri Godfrin : distinction `Bras V` condensat de bosons $\leftrightarrow$ condensat de vortex vs `Bras 0` KT thermique) et workflow `.github/workflows/axiom-rule.yml`. |
| **`SocrateAI-DualScaleTopologicalUniverseModel-LeanProposal`** | `829a4a53de30352a9df79c0d81a52b5f548cb140` | Accessible via `gh api` (`main`) | Plancher algébrique auto-dual (`dual_scale_u_floor`) et hook `.claude/hooks/lean_guard.sh`. |
| **`rust-linux-mini-kernel` (`RunuX`)** | `f0ba6a2759003ac87674c3a55ed02a734b07cc54` | Accessible via `gh api` (`HEAD`) | Conventions Rust `#![no_std]` déterministes sans allocation dynamique ni virgule flottante, directement transposables en RTL synchrone (Verilog / `Yosys + nextpnr`). |
| **`SocrateAI-Scientific-FrustratedOptimality`** *(local)* | `main` / PR #1 | Clone local `/home/antigravity/xaviercallens/SocrateAI-Scientific-FrustratedOptimality` | Formalisme Dual-Scale, dualité de Poisson sur les réseaux ($A_2, D_4, E_8$) et hygiène de pré-enregistrement `prereg/`. |

---

## 2. Harnais `tools/gate.sh` assemblé pour la Piste 3

Conformément à `.claude/skills/lean-proof-gate/SKILL.md` de `SocrateAI-Scientific-Agora-LeanMaster` (`79758248fbd7`), le script [`tools/gate.sh`](tools/gate.sh) exécute séquentiellement **sans masquage de code retour par pipe** :

1. **Porte G0 (Auto-contrôles négatifs du harnais)** : `python3 tools/sorry_grep.py --self-test` + sonde synthétique vérifiant qu'un `sorry` injecté est bloqué.
2. **Porte G1 (Compilation noyau Lean `v4.34.1`)** : compilation complète de `CatCircuits` (`QuantumFrustration_Piste3_E8_QEC.lean` et `AstrolabeQEC_Temporal8_E8.lean`) via `lake build CatCircuits`.
3. **Porte G2 (Scan `0 sorry / 0 admit / 0 native_decide`)** : `python3 tools/sorry_grep.py`.
4. **Porte G3 (Audit exhaustif `#print axioms`)** : `python3 tools/axiom_audit.py` sur chaque `theorem`/`lemma` des deux modules (rejet strict de tout axiome hors `{propext, Classical.choice, Quot.sound}`).
5. **Porte G4 (Verrouillage des énoncés)** : `python3 tools/statement_lock.py --check`.
6. **Porte G5 (Parité bit-exacte Rust `#![no_std]` $\leftrightarrow$ Lean 4 & latence `< 1 µs`)** : `cargo test --release` sur [`rust_nostd/`](rust_nostd/).
7. **Porte G6 (Banc falsifiable Alice & Bob / Lindblad 2-photons + contrôles négatifs)** : exécution à graines scellées de [`bench_alice_bob/run_temporal8_cat_benchmark.py`](bench_alice_bob/run_temporal8_cat_benchmark.py) incluant la permutation aléatoire de l'ordre des 8 tranches temporelles (`NC-QC4-02`).

---

## 3. Source et extraction de `QuantumFrustration_Piste3_E8_QEC.lean`

- Le document de référence *« Le Quantum Optimisé par Frustration — Vision en Trois Axes, Pont avec les Fluides Quantiques ($^4\mathrm{He}$ / Pr Henri Godfrin) & Formalisation Lean 4 Prioritaire (Piste 3 : Astrolabe-QEC $E_8$) »* (Xavier Callens, 14 décembre 2026), incluant en §4.2 le code intégral de `QuantumFrustration_Piste3_E8_QEC.lean`, a été transmis intégralement dans la présente session et archivé dans [`docs/QC_STREAM4_FRUSTRATION_OPTIMIZED_QUANTUM.md`](../../docs/QC_STREAM4_FRUSTRATION_OPTIMIZED_QUANTUM.md) (aucun appel CLI Drive non connecté requis).
- **Note de conformité Lean `v4.34.1` ([`LL-16`](../../LL.md#L90-L95)) :** l'extraction dans [`lean/CatCircuits/QuantumFrustration_Piste3_E8_QEC.lean`](../../lean/CatCircuits/QuantumFrustration_Piste3_E8_QEC.lean) (et `~/quantum-frustration-piste3/formal_lean4/QuantumFrustration_Piste3_E8_QEC.lean`) conserve tous les énoncés et définitions d'origine bit-pour-bit et applique à la tactique interne de `sum_flipCoord` la réduction `dsimp only [flipCoord, Vec8.sum]; omega` + `| k + 8, hn => omega` éliminant le `sorryAx` implicite sous Lean `v4.34.1`.
