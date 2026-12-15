# DAILY_LOOP & 2H_PR_LOOP — Boucles Automatisées (Toutes les 2 Heures avec PR + Balayage Quotidien)

Ce document décrit les deux boucles automatisées complémentaires gouvernées par [`AGENTS.md`](../AGENTS.md) et [`program/LOOP.md`](LOOP.md) :
1. **Boucle de progression Roadmap toutes les 2 heures (`0 */2 * * *`) avec Pull Request** : [`scripts/roadmap_2h_pr_loop.sh`](../scripts/roadmap_2h_pr_loop.sh), file d'attente [`program/ROADMAP_QUEUE_2H.json`](ROADMAP_QUEUE_2H.json) et workflow GitHub Actions [`.github/workflows/roadmap_2h_pr_loop.yml`](../.github/workflows/roadmap_2h_pr_loop.yml).
2. **Balayage quotidien de non-régression (`0 6 * * *`)** : [`scripts/daily_roadmap_loop.sh`](../scripts/daily_roadmap_loop.sh) et [`.github/workflows/daily_verification_loop.yml`](../.github/workflows/daily_verification_loop.yml).

---

## 1. Garde-fous non négociables

1. **Zéro franchissement autonome de porte humaine (`AGENTS.md` Règles 3 et 9)** :
   - `H-TIER` : aucune promotion autonome de tier ni modification d'énoncé Lean verrouillé (`142` déclarations verrouillées sur `4` modules `QC4` dans [`statement_lock.json`](../lean/docs/statement_lock.json)).
   - `H-GCP` : `0,0 h` de dépense cloud GPU (`CUDA_VISIBLE_DEVICES=""`) et `0` exécution QPU payante (`Boson 4` / `Aquila`).
   - `H-EXT` : `0` écriture externe vers `Alice-Bob-SW/*` ou *The Cat Tree* (les Pull Requests automatisées ciblent exclusivement `xaviercallens/SocrateAI-Scientific-QuantumComputing`).
   - `H-PUB` : le bundle bilingue FR/EN Zenodo demeure vérifié en mode **`--stage-only` 100 % hors-ligne** (`published_to_zenodo == false`).
2. **Extinction automatique obligatoire des VMs CPU et GPU (`AGENTS.md` Règle 10)** :
   - Les deux scripts [`roadmap_2h_pr_loop.sh`](../scripts/roadmap_2h_pr_loop.sh) et [`daily_roadmap_loop.sh`](../scripts/daily_roadmap_loop.sh) s'encapsulent automatiquement sous [`scripts/vm_autostop_guard.sh`](../scripts/vm_autostop_guard.sh) (`--role cpu`).
   - Le planificateur GitHub Actions `0 */2 * * *` assure la continuité toutes les 2 heures **sans laisser aucune VM cloud allumée entre deux cycles**.

---

## 2. Les `10/10` suites locales réellement exécutées sur CPU

1. `lean4_cat_circuits_build` (`DelayedMBU`, `GatedImageCM`, `QuantumFrustration_Piste3_E8_QEC`, `AstrolabeQEC_Temporal8_E8`, `A2TriangleBracket`, `SteaneSoftCapacity`),
2. `rust_cat_minimax_release_tests` (`anb-estimator` Dual-Scale Minimax),
3. `rust_riesz6_release_tests` (Rydberg Riesz-6),
4. `rust_astrolabe_qec_nostd_release_tests` (`#![no_std]` `Astrolabe-QEC` $E_8$, `0` flottant, `0` multiplieur),
5. `python_schar_audit_pytest` (DAG Qualtran `delayed_mbu`),
6. `julia_dislou_schur_tests` (Schur ordonné hybride & boules certifiées),
7. `python_bosonic_lattices_arb_pytest` (obstruction symplectique $\mathbb{H}_3$ Arb 256 bits & crosstalk $A_2$),
8. `python_qiskit_floor_callback_pytest` (Qiskit 2.6 `EstimatorV2` & patch #81),
9. `python_gated_envelope_arb_pytest` (enveloppe sous grille métallique Arb 256 bits),
10. `python_qc4_p3_felis_xilinx_gudhi_pytest` (Xilinx Artix-7 `0 DSP48E1` + UltraScale+ `0 DSP48E2` simulation niveau portes, `Felis` `EMU:40Q:PHYSICAL_CATS` `40` qubits de chat physiques, `GUDHI 3.13` $\beta_1(C_6=0)=0$ et capacité souple Steane/$H_8$).

---

## 3. Commandes d'exploitation (Boucle toutes les 2 heures)

```bash
# 1. Exécuter un cycle complet de 2 heures (10/10 suites + dispatch ROADMAP_QUEUE_2H.json) :
./scripts/roadmap_2h_pr_loop.sh --run-once

# 2. Exécuter un cycle de 2 heures et ouvrir automatiquement une PR si la branche active est prête :
./scripts/roadmap_2h_pr_loop.sh --run-once --open-pr

# 3. Installer la planification cron toutes les 2 heures (0 */2 * * *) sur un hôte Linux persistant :
./scripts/roadmap_2h_pr_loop.sh --install-cron

# 4. Exécuter sur une VM cloud CPU éphémère avec extinction automatique immédiate en fin de cycle :
SOCRATE_VM_AUTOSTOP_ARMED=1 ./scripts/roadmap_2h_pr_loop.sh --run-once --open-pr
```
