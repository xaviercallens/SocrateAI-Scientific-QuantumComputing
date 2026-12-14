# Astrolabe-QEC $E_8$ — Niveau 1 (Temporel 8 Tranches sur Qubit Unique · Cible Boson 4 / Alice & Bob)

**Échelon :** `QC4-P1` (`Q4-01`..`Q4-03`, pré-enregistré sous [`prereg/QC4-P1.json`](../../prereg/QC4-P1.json), tag `prereg/qc4-P1`)  
**Statut :** `proposed tier A` (modules Lean `v4.34.1`) & `proposed tier B / N` (`Tier X` Microscope v2 : cœur Rust `#![no_std]` et banc qubit de chat 2-photons — `awaiting H-TIER`).

---

## 1. Architecture des livrables

| Étape | Emplacement | Contenu vérifiable |
|---|---|---|
| **Étape 1 — Audit & Harnais** | [`REUSE_AUDIT.md`](REUSE_AUDIT.md) · [`tools/gate.sh`](tools/gate.sh) | Inventaire épinglé par SHA-1 des dépôts `xaviercallens` (`SocrateAI-Scientific-Agora-LeanMaster` / `DualScaleStream2`, `triangular-universal-optimality-lean`, `SocrateAI-Scientific-QuantumFluids`, `RunuX`) et harnais bloquant en 7 portes (`G0`..`G7`). |
| **Étape 2 — Noyau Lean 4 (`0 sorry`)** | [`lean/CatCircuits/QuantumFrustration_Piste3_E8_QEC.lean`](../../lean/CatCircuits/QuantumFrustration_Piste3_E8_QEC.lean)<br>[`lean/CatCircuits/AstrolabeQEC_Temporal8_E8.lean`](../../lean/CatCircuits/AstrolabeQEC_Temporal8_E8.lean) | Dualité $^4\mathrm{He}$ (`Bras V` vs `Bras 0`), $H_8 [8,4,4]$ auto-dual & `240` racines $E_8$, CSS Steane $[[7,1,3]]$, décodeur Conway–Sloane complet `decodeE8Int` à `0` multiplication (table `{0,1,4,9,16}`), optimalité euclidienne globale `decodeE8Int_optimal`, restauration universelle des parasites 1-tranche `decodeE8Int_restores_single_slice_glitch` et séparabilité des sauts à mi-mesure + contrôle négatif de permutation temporelle. |
| **Étape 3 — Schémas 300 DPI + SVG** | [`figures/`](figures/) · [`generate_figures.py`](generate_figures.py) | `01_niveau1_8_tranches_temporelles.{png,svg}`, `02_pipeline_fpga_tapis_roulant_e8.{png,svg}`, `03_triade_H8_Steane_E8_et_dualite_He4.{png,svg}`. |
| **Étape 4A — Cœur Rust `#![no_std]`** | [`rust_nostd/`](rust_nostd/) | Implémentation `#![no_std]` / `#![forbid(unsafe_code)]` sans flottant ni multiplication (`decode_e8_int`, `decode_e8_temporal8`, `preweight_cat_llr_shifts`), parité bit-à-bit avec Lean 4 sur les 240 racines + 10 000 vecteurs aléatoires et latence mesurée `~105 ns` médiane (`<< 1 000 ns`). |
| **Étape 4B — Banc Qubit de Chat** | [`bench_alice_bob/run_temporal8_cat_benchmark.py`](bench_alice_bob/run_temporal8_cat_benchmark.py) | Calibration physique par équation maîtresse de Lindblad à 2 photons (`QuTiP 5.3`), graine fixée `20261214`, empreinte SHA-256, comparaison moyenne + seuillage dur binaire vs `Astrolabe-QEC` $E_8$ 8 tranches et contrôles négatifs obligatoires (`NC-QC4-02` permutation aléatoire des 8 tranches temporelles, `NC-QC4-03` signal nul $\alpha = 0$). |

---

## 2. Rejeu en une commande

```bash
./solvers/astrolabe_qec/tools/gate.sh
```
