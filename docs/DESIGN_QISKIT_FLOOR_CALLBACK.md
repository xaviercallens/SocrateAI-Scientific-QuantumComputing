# Design Spec — Callback `check_reported_energy` pour Qiskit 2.x & `qiskit-alice-bob-provider` (QC1-P4.2 + Issue #81)

**Statut (2026-12-14) :** **Implémenté localement dans [`solvers/qiskit_floor_callback/`](../solvers/qiskit_floor_callback/) sous le pré-enregistrement scellé [`prereg/QC1-P4.json`](../prereg/QC1-P4.json) (`tag prereg/qc1-P4`, `proposed tier N / A-cond — awaiting H-TIER`).**  
Toute PR externe vers `Alice-Bob-SW/qiskit-alice-bob-provider` (notamment le patch local vérifié [`patches/qiskit_alice_bob_provider_issue81.patch`](../solvers/qiskit_floor_callback/patches/qiskit_alice_bob_provider_issue81.patch) pour l'Issue #81) demeure strictement verrouillée derrière la porte humaine **`H-EXT`** ([`../AGENTS.md`](../AGENTS.md)).

---

## 1. Objectif et périmètre épistémique

Porter le contrôle unilatéral `check_reported_energy` (issu de `rusty-SUNDIALS` / `qf-yukawa-crystal/src/global_opt.rs`, voir [`DEPENDENCIES.md`](DEPENDENCIES.md) §4) vers un **callback / wrapper léger pour Qiskit 2.x** (`qiskit >= 2.5`, `qiskit-algorithms >= 0.4`, primitives `EstimatorV2`) directement compatible avec les backends `BackendV2` de [`Alice-Bob-SW/qiskit-alice-bob-provider`](https://github.com/Alice-Bob-SW/qiskit-alice-bob-provider) (`LogicalCatProcessor`, `PhysicalCatProcessor`).

### Rappel épistémique strict (anti-surdéclaration)
- **Contrôle unilatéral uniquement :** si une estimation VQE ou mitigée (ZNE/PEC) renvoie $\hat{E} + \delta_{\text{stat}} < E_{\text{floor}}(N, V, \Omega)$, le résultat est **mathématiquement impossible** (violation physique détectée : bruit, biais d'extrapolation de mitigation ou bug d'encodage). Un passage sans violation **ne prouve rien** sur l'exactitude de l'énergie.
- **Domaine d'applicabilité :** uniquement les hamiltoniens en première quantification $H = T + V$ ($T \ge 0$) dont le potentiel de paires $V$ est **complètement monotone en $r^2$** (Riesz $s > 2$ dont $s = 6$ Rydberg et $s = 3$ dipolaire : **Tier A-cond** ; gaussien : **Tier A-cond** ; Yukawa : **Tier C**), **après** ajout des termes de bord / confinement finis-$N$ (QC1-P4.1). Les hamiltoniens de spin génériques ou de chimie moléculaire (FeMoco, Coulomb $s = 1$) ne bénéficient **pas** de ce plancher sans théorème dédié.

---

## 2. Architecture cible (Design API — Qiskit 2.x / `EstimatorV2`)

```mermaid
flowchart LR
    VQE["qiskit-algorithms VQE / ZNE-PEC\n(EstimatorV2 / BackendV2)"] --> CB["EnergyFloorGuard\n(Qiskit 2.x Callback / Estimator Wrapper)"]
    AB["qiskit-alice-bob-provider\n(LogicalCatProcessor / PhysicalCatProcessor)"] --> VQE
    CB --> FLOOR["FloorOracle (Rust PyO3 / Python exact)\n- E_tri_exact(V, rho) + tail_bound (Arb/f64)\n- finite_N_correction(N, trap/box) [P4.1]"]
    FLOOR --> VERDICT["FloorAuditRecord (JSONL)\nstatus: OK | VIOLATION_STAT | VIOLATION_HARD\ne_reported, e_floor, margin, tier, sigma_z"]
```

### 2.1 Interface proposée (`solvers/qiskit_floor/`, non créée en P0)
1. **Spécification du système (`CMFloorSpec`, immutable dataclass)** :
   - `potential_kind`: `"riesz"` ($s > 2$), `"gaussian"`, `"gated_image"` (P1.2/P1.3), `"yukawa"` (explicitement marqué `tier="C"`).
   - `n_particles`: $N$ fini ; `geometry`: boîte périodique (`L_x, L_y`) ou piège harmonique (dépendant de la borne P4.1).
   - `tail_bound_mode`: `"exact_ewald"` ou `"frustopt_dualscale"` (jamais de potentiel *shifted-force* tronqué sans borne de queue explicite).
2. **Callback VQE (`EnergyFloorCallback`)** :
   - Compatible avec la signature callback de `qiskit_algorithms.VQE(estimator, ansatz, optimizer, callback=...)` et enveloppable autour d'un `BaseEstimatorV2` exécuté sur un `ProcessorBackend` d'`qiskit-alice-bob-provider` (`transpile(qc, backend)` → `backend.run(...)`, sans `qiskit.execute` ni `BackendV1` supprimés dans Qiskit 2.x).
   - À chaque itération $k$, compare `(e_reported, std_error)` à `e_floor_lower` (borne inférieure certifiée incluant la borne de queue négative) :
     - `VIOLATION_HARD` si `e_reported + k_sigma * std_error < e_floor_lower` (ex. $k_\sigma = 3$) ;
     - `VIOLATION_STAT` si `e_reported < e_floor_lower <= e_reported + k_sigma * std_error` ;
     - `OK` sinon.
   - Modes de réaction : `mode="audit"` (journal JSONL structuré) ou `mode="penalize"` (pénalité strictement documentée pour tests d'ablation, jamais présentée comme mitigation exacte).
3. **Intégration avec `qiskit-alice-bob-provider`** :
   - Lecture des métadonnées du backend (`distance`, `kappa_1`, `kappa_2`, `average_nb_photons`, `noiseless`) via `backend.target` / `ProcessorDescription` pour corréler les violations de plancher au régime de bruit biaisé (`p_Z` vs `p_X`) et aux résultats de mitigation (ZNE/PEC).
   - Benchmark comparatif obligatoire (P4.3) : comparer le plancher géométrique fermé à un plancher **SDP / 2-RDM** (F12) sur les mêmes petites instances ($N \le 8$) pour mesurer où le plancher géométrique est plus serré ou plus rapide.

---

## 3. Design du correctif `Alice-Bob-SW/qiskit-alice-bob-provider` — Issue #81

### 3.1 Diagnostic vérifié dans le code source upstream (2026-12-14)
Dans `qiskit_alice_bob_provider/local/instruction_durations.py` (lignes 166–173, commit `cc906f04`) :
```python
def update(
    self,
    inst_durations: Optional[InstructionDurationsType],
    dt: float = None,  # type: ignore
):
    """ProcessorInstructionDurations does not support updating its content
    like InstructionDurations. It is not a dict."""
    return NotImplementedError()
```
- **Défaut observé :** `return NotImplementedError()` retourne silencieusement un objet exception au lieu de la lever, ce qui masque l'échec auprès des passes Qiskit qui tentent de mettre à jour les durées d'instruction.
- **Correctif minimal envisagé (1 ligne + 1 test unitaire, après porte `H-EXT`) :**
  - Remplacer `return NotImplementedError()` par `raise NotImplementedError(...)` avec un message explicite reprenant la docstring.
  - Ajouter un test unitaire `pytest.raises(NotImplementedError)` dans `tests/local/test_instruction_durations.py` vérifiant que `durations.update(...)` lève bien l'exception.
  - **Aucune action GitHub avant `H-EXT`** : ce correctif reste au stade de spécification de design dans le présent dépôt.

---

## 4. Critères de validation pré-enregistrés (pour `prereg/QC1-P4.json`)

- **Contrôle négatif obligatoire :** injecter un décalage artificiel négatif (simulant un dépassement ZNE) $-\Delta E < 0$ sous le plancher exact ; le callback doit déclencher `VIOLATION_HARD` dans 100 % des cas où $\Delta E > k_\sigma \sigma_{\text{stat}}$.
- **Contrôle positif :** sur `LogicalCatProcessor.create_noiseless()` avec état fondamental exact connu ($N \le 6$), taux de faux positifs $= 0$.
- **Critère d'arrêt (Kill) :** si la borne géométrique finie-$N$ (P4.1) est systématiquement plus lâche que la borne SDP/RDM (F12) sur toutes les instances de test, le documenter comme résultat négatif dans [`../LL.md`](../LL.md) et ne pas promouvoir l'outil.
