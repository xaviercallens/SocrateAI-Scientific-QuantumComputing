# Rapport d'Audit Indépendant `T1-Verifier` — `QC1-P4` / `Q2-14` / `Q2-15` & Intégration `6/6` Suites Réelles `QC3`

- **Identifiant de pré-enregistrement :** `prereg/QC1-P4.json` (tag git `prereg/qc1-P4` sur le commit `51c2e770842a6329f0235c79f5d994038daa26bc`, `2026-12-14 17:59:20 UTC`, scellé antérieurement à toute création de `solvers/qiskit_floor_callback/`)
- **Branche auditée :** `wave2/h-go-2-implementation`
- **Rôle d'audit :** `T1-Verifier` (Règle 2 de `AGENTS.md` : `Producteur ≠ Vérificateur`, lecture seule stricte sur `solvers/`, `docs/` et `prereg/`, zéro écriture GitHub externe conformément à la Règle 9 `H-EXT`)
- **Transparence d'exécution multi-agents (Règles 2 & 3) :** Cet audit `T1-Verifier` a été exécuté dans un contexte de sous-agent isolé (`Model: inherit`). Toute revue croisée inter-modèles, toute promotion de tier (`H-TIER`) et toute ouverture de PR amont vers `Alice-Bob-SW/qiskit-alice-bob-provider` (`H-EXT`) ou diffusion des notes Saclay (`H-PUB`) demeurent verrouillées derrière validation humaine explicite.
- **Verdict final :** **`PASS (proposed tier N [Qiskit 2.6.3 EstimatorV2 energy-floor callback, finite-N CM vs 2-RDM LP comparison, local patch for qiskit-alice-bob-provider #81, and 6/6 real executed CPU suites] ; periodic A_2 CM floor explicitly marked A-cond on OAI.AtomicTriangular — awaiting H-TIER ; external PR/notes locked behind H-EXT / H-PUB)`**

---

## 1. Vérification du pré-enregistrement et exécution complète `6/6` suites réelles (`test_quantumlm_loop.py`)

1. **Conformité Règle 5 :** Le tag `prereg/qc1-P4` (`51c2e77`, `17:59:20 UTC`) précède strictement la création de `solvers/qiskit_floor_callback/` (`18:14–18:18 UTC`), sans aucune modification ultérieure de `prereg/`.
2. **Exécution réelle de bout en bout des 6 suites du dépôt via `test_quantumlm_loop.py` (`CUDA_VISIBLE_DEVICES=""`) :**

```text
$ CUDA_VISIBLE_DEVICES="" PYTHONPATH=solvers/quantumlm_loop .../qc_venv/bin/pytest -q solvers/quantumlm_loop/test_quantumlm_loop.py
.....                                                                    [100%]
5 passed in 145.02s (0:02:25)
```

Le test `test_real_executed_local_checks_pass` exécute en sous-processus réels *fail-closed* l'intégralité des **6 suites** de Vagues 1 et 2 (`passed_checks == 6`, `total_checks == 6`, `honest_local_pass_rate == 1.0`) :
1. `lean4_cat_circuits_build` : `lake build` dans `lean/` + scan d'absence de jeton `sorry` hors commentaires,
2. `rust_cat_minimax_release_tests` : `cargo test --release` dans `solvers/cat_minimax/`,
3. `python_schar_audit_pytest` : `pytest -q test_audit_mbu.py` dans `solvers/schar_audit/`,
4. `julia_dislou_schur_tests` : `julia --project=. test/runtests.jl` dans `solvers/dislou_schur/`,
5. `python_bosonic_lattices_arb_pytest` : `pytest -q test_bosonic_lattices.py` dans `solvers/bosonic_lattices/`,
6. `python_qiskit_floor_callback_pytest` : `pytest -q test_floor_callback.py` dans `solvers/qiskit_floor_callback/`.

---

## 2. Vérification mathématique indépendante du plancher périodique $A_2$ (Identité de Lorenz–Hardy–Zucker & `mpmath`)

Pour $N = M^2$ particules interagissant sur le tore commensurable $\mathbb{R}^2 / (M a_{A_2} A_2)$ à densité surfacique unité $\rho = 1$ ($a_{A_2}^2 = 2/\sqrt{3}$, $a_{A_2}^{-6} = 3\sqrt{3}/8$) par le potentiel de Riesz $V(r) = r^{-6}$ (exposant d'Epstein $s_{\mathrm{Ep}} = s/2 = 3 > 1$), l'énergie exacte du sous-réseau triangulaire fondamental s'écrit :
$$E_{\mathrm{torus}}^{\min}(N = M^2) = \frac{N}{2}\sum_{v \in L_{A_2} \setminus M L_{A_2}} \|v\|^{-6} = \frac{N}{2}(1 - M^{-6})\,\zeta_{A_2,\rho=1}(6).$$

Par la factorisation analytique exacte de **Lorenz–Hardy–Zucker** de la fonction zêta d'Epstein de la forme quadratique binaire $m^2 + m n + n^2$ :
$$\sum_{(m,n) \in \mathbb{Z}^2 \setminus \{(0,0)\}} (m^2 + m n + n^2)^{-3} = 6\,\zeta(3)\,L(3, \chi_{-3}) = 6\,\zeta(3)\cdot 3^{-3}\left[\zeta\!\left(3, \tfrac{1}{3}\right) - \zeta\!\left(3, \tfrac{2}{3}\right)\right],$$
évaluée indépendamment sous `mpmath` à 80 chiffres décimaux et recoupée par sommation directe sur $0 < m^2 + m n + n^2 \le 40\,000$ :
- $\sum_{(m,n)\neq(0,0)} (m^2 + m n + n^2)^{-3} = 6.37588155282984690667110307785\dots$ (somme directe tronquée à $40\,000$ : `6.375881551695394`, écart de queue `1.13 × 10⁻⁹`),
- $\zeta_{A_2,\rho=1}(6) = \frac{3\sqrt{3}}{8} \cdot 6\,\zeta(3)\,L(3, \chi_{-3}) = 4.14125654720341639125433236238\dots$.

### Comparaison analytique exacte vs `solvers/qiskit_floor_callback` ($N \in \{4, 6, 9\}$)

| Instance $(N, K)$ | Formule exacte Lorenz–Hardy–Zucker (`mpmath` 80 dps) | Énergie discrète sur grille (`out_qc1_p4_floor_report.json`) | Plancher CM `e_floor_lower` (Arb 256 bits) | Relaxation 2-RDM LP (`HiGHS`) | Borne paire min. | Sûreté (`exact >= e_floor_lower`) |
|---|---:|---:|---:|---:|---:|---|
| **$N = 4, K = 16$** ($M = 2$ commensurable) | **`8.153098827306726`** | `8.153098826700731` (`max_images=120`) | **`8.153098824479683`** (`19.90 ms`) | `8.153098826700731` (`8.68 ms`) | `8.153098826700685` | **OK** (`marge +2.83e-9 > 0`) |
| **$N = 6, K = 16$** (non commensurable) | — (grille discrète seule) | `145.34422141604944` | — | `23.047739006448598` (`12.88 ms`) | `20.382747066751715` | **OK** (`20.38 < 23.05 <= 145.34`) |
| **$N = 9, K = 36$** ($M = 3$ commensurable) | **`18.610091150395600`** | `18.610091148792776` (`max_images=80`) | **`18.610091142864142`** (`50.97 ms`) | `4.275001727692493` (`2383.03 ms`) | `2.658584448452898` | **OK** (`marge +7.53e-9 > 0`, **`4.35x`** plus serré & **`46.8x`** plus rapide que 2-RDM LP) |

Pour le potentiel écranté par plan métallique `gated_image` $V_{\mathrm{img}}(r) = r^{-6} - (r^2 + 4 d^2)^{-3}$ ($N = 4, M = 2, d = 0.6$), la représentation de Bernstein $\frac{1}{\Gamma(3)}\int_0^\infty t^2 (1 - e^{-4 d^2 t}) e^{-r^2 t}\,dt$ possède une mesure positive, et notre sommation indépendante `mpmath` retrouve `7.3179788073324849 < 8.153098824479683`, confirmant l'abaissement monotone du plancher répulsif sous écrantage métallique.

Contrôles Qiskit `2.6.3` (`StatevectorEstimator` / `BaseEstimatorV2`) et garde-fous de domaine vérifiés :
- **0 % de faux positifs** sur l'état fondamental exact et les états d'essai physiques dans le secteur à $N = 4$ particules (`status == "OK"`).
- **100 % de détection (`10/10`)** `VIOLATION_HARD` sur les dépassements synthétiques d'extrapolation linéaire ZNE (`E_hat + 3 * sigma < E_floor`), et classification `VIOLATION_STAT` dans la bande $[E_{\mathrm{floor}} - 3\sigma, E_{\mathrm{floor}})$.
- **Rejet *fail-closed*** des potentiels hors domaine CM (`riesz` avec $s = 1 \le 2$, dipôle planaire anisotrope CPW, Hamiltonien électronique moléculaire) et maintien explicite du potentiel de Yukawa en **Tier C**.

---

## 3. Audit du correctif local `qiskit-alice-bob-provider` Issue #81 (`Q2-14`) et des notes Saclay (`Q2-15`)

1. **Vérification `git apply --check` sur le clone amont en lecture seule (`d23875d5d9c9ea612d59f425a09b6f4805622055`) :**

```text
$ git -C .../scratch/upstream_readonly/qiskit-alice-bob-provider apply --check \
    solvers/qiskit_floor_callback/patches/qiskit_alice_bob_provider_issue81.patch
(exit code 0 — PATCH_APPLY_CHECK_OK)
```

- Inspection directe de `qiskit_alice_bob_provider/local/instruction_durations.py:173` au commit `d23875d5` : la ligne amont est bien `return NotImplementedError()` (qui retourne silencieusement une instance d'exception au lieu de la lever). Le patch local la remplace proprement par `raise NotImplementedError(...)`.
- Le clone amont `scratch/upstream_readonly/qiskit-alice-bob-provider` est demeuré 100 % non modifié (`git status --porcelain` vide) et **aucune écriture externe GitHub** n'a été effectuée (`external_github_writes == 0`, porte `H-EXT` respectée).

2. **Audit documentaire et lexical de `docs/NOTE_A_SACLAY_LMF_DELAYED_MBU.md` et `docs/NOTE_B_SACLAY_QUANTIC_CAT_BOSONIC.md` (`Q2-15`) :**
- Tous les résultats cités portent leur étiquette `proposed tier X (awaiting H-TIER)` et la mention explicite des portes `H-EXT` / `H-PUB`.
- Les axiomes Lean 4 de `DelayedMBU.lean` sont rapportés exactement comme `[propext, Quot.sound]`.
- Le scan lexical automatique de conformité à `AGENTS.md` §2 sur `docs/NOTE_A_SACLAY_LMF_DELAYED_MBU.md`, `docs/NOTE_B_SACLAY_QUANTIC_CAT_BOSONIC.md`, `solvers/` (Vague 2) et `verification/` retourne **`0` occurrence** de vocabulaire proscrit.

---

## 4. Conclusion et décision de porte

Tous les critères de succès et contrôles positifs/négatifs de `prereg/QC1-P4.json`, du correctif local `Q2-14`, des notes `Q2-15` et de l'exécution réelle `6/6` de `QC3` sont validés sur CPU.

- **Verdict :** **`PASS (proposed tier N ; periodic A_2 CM floor marked A-cond on OAI.AtomicTriangular — awaiting H-TIER ; upstream PR & external distribution locked behind H-EXT / H-PUB)`**
