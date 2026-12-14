# Rapport d'Audit Indépendant `T1-Verifier` — `QC3-Q1` (`Q3-01` & `Q3-02` : Préparation CPU de la Boucle Fermée `JEPA-QuantumLM` Amendement Q1)

- **Identifiant de pré-enregistrement :** `prereg/QC3-Q1.json` (tag git `prereg/QC3-Q1` sur le commit `2c5fc9caf418e102189e9ed56b203f70765cd13f`, `2026-12-14 15:06:14 UTC`, scellé antérieurement à toute création de `solvers/quantumlm_loop/`)
- **Branche auditée :** `wave1/h-go-1-implementation`
- **Rôle d'audit :** `T1-Verifier` (Règle 2 de `AGENTS.md` : `Producteur ≠ Vérificateur`, lecture seule stricte sur `solvers/quantumlm_loop/` et `prereg/`, exécution exclusivement CPU avec `CUDA_VISIBLE_DEVICES=""`, zéro appel externe ni cloud conformément à la Règle 9 `H-GCP` / `H-EXT`)
- **Transparence d'exécution multi-agents (Règles 2 & 3) :** Cet audit `T1-Verifier` a été exécuté dans un contexte de sous-agent isolé (`Model: inherit`). Toute revue croisée inter-modèles, toute promotion de tier (`H-TIER`) et tout lancement futur d'entraînement GPU Spot T4 (`H-GCP`) demeurent verrouillés derrière validation humaine explicite.
- **Verdict final :** **`PASS (proposed tier N [CPU deterministic oracle catalog, leakage audit, 2-turn harvester & declarative T4 training specification] — awaiting H-TIER ; GPU execution remains locked behind H-GCP)`**

---

## 1. Vérification du pré-enregistrement et rejeu `pytest` (`test_quantumlm_loop.py`)

1. **Conformité Règle 5 :** Le tag `prereg/QC3-Q1` (`2c5fc9c`, `15:06:14 UTC`) précède strictement la création des fichiers `solvers/quantumlm_loop/` (`15:33–15:42 UTC`).
2. **Rejeu complet de la suite `pytest` sur CPU (`qiskit 2.6.3`, `stim 1.16.0`, `qutip 5.3.1`) :**

```text
$ .../qc_venv/bin/python -m pytest -v solvers/quantumlm_loop/test_quantumlm_loop.py
solvers/quantumlm_loop/test_quantumlm_loop.py::test_sealed_amendment_q1_catalog_and_splits PASSED
solvers/quantumlm_loop/test_quantumlm_loop.py::test_negative_controls_leakage_hygiene_rejects_clones_and_contaminated_ids PASSED
solvers/quantumlm_loop/test_quantumlm_loop.py::test_2turn_cpu_harvester_and_shard_sha256_integrity PASSED
solvers/quantumlm_loop/test_quantumlm_loop.py::test_declarative_t4_spec_guards PASSED
solvers/quantumlm_loop/test_quantumlm_loop.py::test_real_executed_local_checks_pass PASSED
```

Les 5 tests couvrent notamment l'exécution réelle par sous-processus (`real_local_checks.py`) de `lake build` (`lean/`), `cargo test --release` (`solvers/cat_minimax/`) et `pytest` (`solvers/schar_audit/test_audit_mbu.py`) en remplacement de l'ancien contrôle statique de présence de répertoire (`honest_local_pass_rate = 1.0`, `3/3` sous-processus validés).

---

## 2. Vérifications indépendantes en Python par `T1-Verifier`

Un script d'audit Python indépendant (`CUDA_VISIBLE_DEVICES=""`) a inspecté directement les octets bruts du catalogue, du shard JSONL, de la configuration T4 et du fichier amont en lecture seule `scratch/hivemind_quantumlm_oracle_verifier.py` :

```json
{
  "catalog_sha256": "5f18c3cf730bb3d240ed0c2f27594563db4fdaea14ef723f550f95b863ab64d0",
  "shard_sha256": "1a9b28e71d3406b03959c5637a18ed688981869fc8143825632426e7ef4ed4ff",
  "split_counts": {
    "train": 32,
    "validation": 16,
    "test_ext": 16
  },
  "domain_counts": {
    "qiskit2": 16,
    "stim_qec": 16,
    "qutip5": 16,
    "qc_math_bosonic": 16
  },
  "max_hist_norm": 0.7797,
  "max_hist_raw": 0.8103,
  "worst_hist_pair": [
    "q1_qiskit_rzz_ising_gadget_r1",
    "q_test_rx_from_h_rz_h",
    0.7797
  ],
  "max_cross_norm": 0.8024,
  "max_cross_raw": 0.8024,
  "worst_cross_pair": [
    "q1_qiskit_toffoli_clifford_t_r6",
    "test_ext",
    "q1_qiskit_cy_from_s_sdg_cx_r8",
    "train",
    0.8024
  ],
  "max_any_norm": 0.8024,
  "reference_oracle_passed": "64/64",
  "wrong_stub_rejected": "64/64",
  "shard_train_only_verified": "32/32 (0 validation, 0 test_ext)",
  "t4_spec_guards_ok": true
}
```

### Détail des points de contrôle audités

| Point de contrôle `QC3-Q1` | Exigence pré-enregistrée | Mesure indépendante `T1-Verifier` | Statut |
|---|---|---|---|
| Empreinte SHA-256 du catalogue `amendment_q1_tasks.json` | Concordance exacte avec `amendment_q1_manifest.sha256.json` | `5f18c3cf730bb3d240ed0c2f27594563db4fdaea14ef723f550f95b863ab64d0` (concordance octet pour octet) | **OK** |
| Partitionnement déterministe `int(sha256(task_id), 16) % 4` | `0 -> validation` (`>= 16`), `1 -> test_ext` (`>= 16`), `2,3 -> train` (`>= 32`) | `64/64` conformes : `train = 32`, `validation = 16`, `test_ext = 16` (`16` tâches par domaine : `qiskit2`, `stim_qec`, `qutip5`, `qc_math_bosonic`) | **OK** |
| Purge des motifs contaminés (`LL-06`) | `0` occurrence de `parametric_quantum:rx_decomp_*` ou `phi_minus_state` | `0/64` correspondance ; rejet fail-closed confirmé par contrôle négatif | **OK** |
| Déduplication `difflib` contre les 8 tâches held-out `HiveMind` (`split == "test"`) | `< 0.85` sur `reference_code` et `prompt` | `0/512` paires `>= 0.85` (max normalisé = **`0.7797`**, max brut = **`0.8103`**, paire `q1_qiskit_rzz_ising_gadget_r1` vs `q_test_rx_from_h_rz_h`) | **OK** |
| Déduplication `difflib` inter-splits `train` vs `{validation, test_ext}` (et intra-split) | `< 0.85` sur toutes les paires | `0/2016` paires `>= 0.85` (max inter-splits = **`0.8024`**, max toutes paires = **`0.8024`**) | **OK** |
| Exécution réelle CPU des oracles (`reference_code` & `wrong_code`) | `100 %` de succès des références, `0 %` de faux positifs des stubs erronés | **`64/64`** références validées par l'oracle physique/mathématique ; **`64/64`** stubs erronés rejetés (`0` faux positif) | **OK** |
| Scellement SHA-256 et étanchéité du shard `q1_cpu_bootstrap_shard.jsonl` | Concordance SHA-256 + `100 %` des entrées issues de `split == "train"` | `1a9b28e71d3406b03959c5637a18ed688981869fc8143825632426e7ef4ed4ff` ; **`32/32`** enregistrements appartiennent à `train` (`0` fuite `validation` ou `test_ext`), avec `chosen_code` et `jepa_view_a_prime` validés par l'oracle CPU | **OK** |
| Garde-fous déclaratifs `configs/t4_amendment_q1_spec.json` | `requires_human_gate == "H-GCP"`, `bf16 == false` sur T4, `online_grpo_enabled == false`, `kl_beta >= 0.25`, `exit_trap_auto_shutdown == true`, `gpu_hours == 0` | `requires_human_gate = "H-GCP"`, `t4.bf16 = false`, `t4.fp16_grad_scaler = true`, `online_grpo_enabled = false`, `kl_beta = 0.25`, `max_allowed_bav0t_norm = 1e-5`, `exit_trap_auto_shutdown = true`, `0.0 h GPU` consommée | **OK** |

---

## 3. Conclusion et décision de porte

Tous les critères de succès de `prereg/QC3-Q1.json` sont remplis sur CPU, sans aucune fuite inter-splits ni invocation GPU/cloud.

- **Verdict :** **`PASS (proposed tier N — awaiting H-TIER ; T4 execution strictly locked behind H-GCP)`**
