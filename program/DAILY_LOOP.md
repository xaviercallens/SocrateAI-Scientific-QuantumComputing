# DAILY_LOOP — Boucle Quotidienne Automatisée de Vérification & Continuation de Roadmap

Ce document décrit le fonctionnement quotidien (`every day`, `06:00 UTC`) de la boucle automatisée [`scripts/daily_roadmap_loop.sh`](../scripts/daily_roadmap_loop.sh) et du workflow GitHub Actions [`.github/workflows/daily_verification_loop.yml`](../.github/workflows/daily_verification_loop.yml), en conformité stricte avec [`AGENTS.md`](../AGENTS.md) et [`program/LOOP.md`](LOOP.md).

---

## 1. Principes de sécurité non négociables

1. **Zéro franchissement autonome de porte humaine (`AGENTS.md` Règles 3 et 9)** :
   - `H-TIER` : aucune promotion de tier ni modification d'énoncé Lean verrouillé (`statement_lock.json`).
   - `H-GCP` : `0,0 h` de dépense cloud GPU (`CUDA_VISIBLE_DEVICES=""`) et `0` appel QPU payant (`Boson 4` / `Aquila`).
   - `H-EXT` : `0` écriture externe vers `Alice-Bob-SW/*` ou *The Cat Tree*.
   - `H-PUB` : le bundle bilingue FR/EN Zenodo est re-vérifié en mode **`--stage-only` 100 % hors-ligne** (`published_to_zenodo == false`).
2. **Extinction automatique obligatoire des VMs CPU et GPU (`AGENTS.md` Règle 10)** :
   - Toute exécution de [`scripts/daily_roadmap_loop.sh`](../scripts/daily_roadmap_loop.sh) s'encapsule automatiquement sous [`scripts/vm_autostop_guard.sh`](../scripts/vm_autostop_guard.sh) (`--role cpu`).
   - Sur une VM cloud dédiée où `SOCRATE_VM_AUTOSTOP_ARMED=1`, la machine s'éteint dès l'écriture du reçu SHA-256 quotidien (`EXIT / INT / TERM`).

---

## 2. Les 5 étapes exécutées chaque jour (`06:00 UTC`)

1. **Porte Lean 4 & verrouillage des énoncés** : scan `sorry_grep.py` (`0 sorry`, `0 admit`, `0 native_decide`) sur `lean/` et vérification `statement_lock.py --check` (`131` déclarations verrouillées sur `QC4`).
2. **Porte lexicale épistémique bilingue (FR + EN)** : contrôle d'absence des formulations interdites dans `docs/`, `paper/`, `program/` et `verification/`.
3. **`9/9` suites locales réellement exécutées sur CPU** ([`real_local_checks.py`](../solvers/quantumlm_loop/real_local_checks.py)) :
   - `lean4_cat_circuits_build` (`DelayedMBU`, `GatedImageCM`, `QuantumFrustration_Piste3_E8_QEC`, `AstrolabeQEC_Temporal8_E8`, `A2TriangleBracket`),
   - `rust_cat_minimax_release_tests` (`anb-estimator` Dual-Scale Minimax),
   - `rust_riesz6_release_tests` (Rydberg Riesz-6),
   - `rust_astrolabe_qec_nostd_release_tests` (`#![no_std]` `Astrolabe-QEC` $E_8$, `0` flottant, `0` multiplieur),
   - `python_schar_audit_pytest` (DAG Qualtran `delayed_mbu`),
   - `julia_dislou_schur_tests` (Schur ordonné hybride & boules certifiées),
   - `python_bosonic_lattices_arb_pytest` (obstruction symplectique $\mathbb{H}_3$ Arb 256 bits & crosstalk $A_2$),
   - `python_qiskit_floor_callback_pytest` (Qiskit 2.6 `EstimatorV2` & patch #81),
   - `python_gated_envelope_arb_pytest` (enveloppe sous grille métallique Arb 256 bits).
4. **Intégrité des shards `QC3`, synthèse FPGA `0 DSP` & staging hors-ligne Zenodo** :
   - Vérification `difflib < 0.85` et empreintes SHA-256 des shards `JEPA-QuantumLM`,
   - Vérification du rapport `Yosys + nextpnr-ecp5` (`MULT18X18D == 0`, latence déterministe `< 1 µs`) et des contrôles négatifs `QC4` (`NC-QC4-01`..`08`),
   - Régénération et contrôle SHA-256 du bundle bilingue FR/EN `paper/dist/zenodo_staged_bundle_v1/` sans aucun appel réseau.
5. **Évaluation de [`program/GOAL.md`](GOAL.md) & reçu quotidien scellé** :
   - Écriture de `verification/daily/YYYY-MM-DD_daily_loop_receipt.json` (et `latest_daily_loop_receipt.json`), sélectionnant automatiquement le prochain échelon local ouvert ou signalant `ALL_LOCAL_MILESTONES_CLOSED_AWAITING_HUMAN_GATES`.

---

## 3. Commandes d'exploitation

```bash
# 1. Exécuter immédiatement un cycle quotidien complet en local :
./scripts/daily_roadmap_loop.sh --run-once

# 2. Installer la tâche cron quotidienne (06:00) sur un hôte Linux persistant :
./scripts/daily_roadmap_loop.sh --install-cron

# 3. Exécuter sur une VM cloud CPU éphémère avec extinction automatique dès la fin du cycle :
SOCRATE_VM_AUTOSTOP_ARMED=1 ./scripts/daily_roadmap_loop.sh --run-once
```
