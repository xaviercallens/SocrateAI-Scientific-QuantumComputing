# Rapport d'Audit Indépendant `T1-Verifier` — `QC1-P3`, `QC1-P5` (`NOTE_C`) & Boucle Fermée `QC3` (`8/8` Suites Réelles Exécutées sur CPU)

- **Identifiant de pré-enregistrement :** `prereg/QC1-P3.json` (tag git `prereg/qc1-P3` sur le commit `022d934f4421e1905f8af2b29666569294bec38b`, `2026-12-14 19:33:18 UTC`, scellé antérieurement à toute création de `solvers/gated_envelope/` et `docs/NOTE_C_QC1_LAYOUTS_AND_DEFECTS.md`)
- **Branche auditée :** `wave3/qc1-stream1-and-qc3-loop`
- **Rôle d'audit :** `T1-Verifier` (Règle 2 de `AGENTS.md` : `Producteur ≠ Vérificateur`, lecture seule stricte sur `solvers/`, `docs/` et `prereg/`)
- **Script indépendant du second chemin :** `verification/verify_gated_p3_independent.py` (zéro import depuis `solvers/gated_envelope/` ; calcul haute précision autonome sous `mpmath` à **`mp.dps = 80` chiffres décimaux**, sommation directe à grand rayon de coupure + correction intégrale continue asymptotique + vérification analytique exacte des constantes de Madelung 2D de Bonsall & Maradudin 1977)
- **Transparence d'exécution multi-agents (Règles 2 & 3) :** Cet audit `T1-Verifier` a été exécuté dans un contexte de sous-agent isolé (`Model: inherit`). Toute revue croisée inter-modèles, toute promotion de tier (`H-TIER`), tout run GPU cloud (`H-GCP`) et toute diffusion externe (`H-EXT` / `H-PUB`) demeurent verrouillés derrière validation humaine explicite.
- **Verdict final :**
  - **`QC1-P3` :** **`PASS (proposed tier B [256-bit python-flint Arb single-plane gated Coulomb & dipolar lattice energy certificates across d in {0.2, 0.5, 1.0, 2.0, 5.0} with Voronoi outer-shell tail bounds: 30/30 strict mpmath 80-dps inclusions and strictly disjoint E_{A_2}(d) < E_{Z^2}(d) < E_{honeycomb}(d)] + proposed tier N [C_44 shear stability audit, r_c = 1.6 shifted-force truncation negative control, and fail-closed Lindemann / F11 operating check] ; infinite-volume planar A_2 optimality explicitly marked proposed tier A-cond on OAI.AtomicTriangular — awaiting H-TIER)`**
  - **`QC1-P5` (`docs/NOTE_C_QC1_LAYOUTS_AND_DEFECTS.md`) :** **`PASS (proposed tier L / A-cond synthesis strictly compliant with F7–F11 & F13: zero unscreened 2D Coulomb overclaim, zero single-electron neon/helium Wigner claim, zero bare crystal vacancy-anyon braiding claim — awaiting H-TIER / H-PUB)`**
  - **`QC3` Wave-3 Expansion & `8/8` Real Local Suites :** **`PASS (proposed tier N [6/6 pytest tests passed on CPU, 8/8 real fail-closed local suites executed with pass rate 1.0, Wave-1 amendment_q1_manifest.sha256.json untouched, Wave-3 additive 2-turn shard SHA-256 verified with difflib < 0.85, 0.0 GPU hours] — awaiting H-TIER ; T4 run locked behind H-GCP)`**

---

## 1. Vérification du pré-enregistrement et conformité épistémique (`F7`–`F11`, `F13`)

1. **Conformité Règle 5 :** Le commit `022d934f4421e1905f8af2b29666569294bec38b` (`19:33:18 UTC`, tag `prereg/qc1-P3`) précède strictement la création de `docs/NOTE_C_QC1_LAYOUTS_AND_DEFECTS.md` (`19:54:11 UTC`) et de `solvers/gated_envelope/gated_envelope_arb.py` (`19:58:55 UTC`), avec `git status --porcelain prereg/` vide.
2. **Audit des garde-fous physiques `F7`–`F11` & `F13` (`QC1-P3` & `QC1-P5`) :**
   - **`F7` / `F12` (Coulomb 2D non écranté exclu sans Jellium) :** `NOTE_C` §1.1 distingue explicitement $1/r$ non écranté ($s = 1 \le 2$, non intégrable en 2D sans renormalisation Jellium) du potentiel écranté par électrode plane $1/r - (r^2 + 4 d^2)^{-1/2} \sim 2 d^2 / r^3$ ($s_{\mathrm{eff}} = 3 > 2$, intégrable en 2D).
   - **`F8` / `F9` / `F13` (défauts cristallins, `D3` vs `arXiv:2611.06278`, dualité fracton–élasticité) :** `NOTE_C` §2 réconcilie exactement l'invariance de la densité d'énergie $\liminf$ sous $O(1)$ défauts ponctuels (`D3`) avec l'unicité périodique de $A_2$ (`arXiv:2611.06278`, Tier L preprint conditionnel), cite la préférence énergétique des interstitiels centrés sur les lacunes en QMC Wigner 2D (`cond-mat/0002366`, `arXiv:2206.07191`), et exclut toute revendication de tressage anyonique ou de dégénérescence topologique pour des lacunes cristallines nues (mobilité restreinte fracton/lineon de Pretko & Radzihovsky, `arXiv:1711.11044`, par opposition aux *twist defects* de code stabilisateur de Bombin, `arXiv:1004.1838`).
   - **`F10` / `F11` (fusion quantique de Lindemann & rejet *fail-closed* des pièges mono-électron néon/hélium) :** `evaluate_gated_operating_envelope` rejette explicitement par `ValueError` les architectures `single_electron_neon_trap`, `single_electron_helium_trap` et `gate_defined_single_electron_dot` (`arXiv:2210.12337`), et applique la bande de fusion quantique $r_{s,\mathrm{eff}} \in [31, 37]$ (Drummond & Needs 2009 `arXiv:0901.2342` ; Tanatar & Ceperley 1989) ainsi que le seuil excitonique $d / a_M \ge 49$ (`Zenodo 23297479`).

---

## 2. Vérification indépendante par second chemin `mpmath` 80 chiffres (`verify_gated_p3_independent.py`)

`verification/verify_gated_p3_independent.py` évalue indépendamment en arithmétique décimale à **80 chiffres significatifs** (`mp.dps = 80`) les énergies par particule à densité surfacique unité $\rho = 1$ pour $A_2$, $\mathbb{Z}^2$ et le réseau nid d'abeille $H_2$ (2 sous-réseaux hexagonaux d'aire de maille `2`) avec correction asymptotique continue au-delà d'un grand rayon de coupure ($R \in [240, 600]$ pour Coulomb écranté, $R = 200$ pour dipolaire écranté) :
$$I_{\mathrm{Coul}}(R; d) = \pi \rho \left(\sqrt{R^2 + 4 d^2} - R\right), \qquad I_{\mathrm{dip}}(R; d) = \pi \rho \left(\frac{1}{R} - \frac{1}{\sqrt{R^2 + 4 d^2}}\right).$$

### 2.1 Inclusion stricte `30 / 30` dans les intervalles Arb 256 bits et ordre disjoint $E_{A_2}(d) < E_{\mathbb{Z}^2}(d) < E_{H_2}(d)$

| Noyau image | $d$ ($\rho=1$) | $E_{A_2}^{\mathrm{mp80}}$ $\in [\mathrm{lo}, \mathrm{hi}]_{\mathrm{Arb}}$ | $E_{\mathbb{Z}^2}^{\mathrm{mp80}}$ $\in [\mathrm{lo}, \mathrm{hi}]_{\mathrm{Arb}}$ | $E_{H_2}^{\mathrm{mp80}}$ $\in [\mathrm{lo}, \mathrm{hi}]_{\mathrm{Arb}}$ | Écart max `|mp80 - mid_Arb|` | Inclusion & Disjonction |
|---|---:|---:|---:|---:|---:|---|
| **Coulomb** | `0.2` | `0.3351999635` $\in [0.335153, 0.335249]$ | `0.3394128941` $\in [0.339359, 0.339469]$ | `0.3607162855` $\in [0.360651, 0.360787]$ | `2.31e-6` (`< rad 6.81e-5`) | **OK (`3/3`)** |
| **Coulomb** | `0.5` | `1.6777979894` $\in [1.677502, 1.678104]$ | `1.6875240351` $\in [1.687188, 1.687873]$ | `1.7389210859` $\in [1.738510, 1.739361]$ | `1.44e-5` (`< rad 4.26e-4`) | **OK (`3/3`)** |
| **Coulomb** | `1.0` | `4.5726647828` $\in [4.571483, 4.573889]$ | `4.5830430417` $\in [4.581698, 4.584440]$ | `4.6394005731` $\in [4.637756, 4.641160]$ | `5.78e-5` (`< rad 1.70e-3`) | **OK (`3/3`)** |
| **Coulomb** | `2.0` | `10.7308511429` $\in [10.728536, 10.733147]$ | `10.7412269413` $\in [10.738616, 10.743871]$ | `10.7976523594` $\in [10.794459, 10.800981]$ | `6.74e-5` (`< rad 3.26e-3`) | **OK (`3/3`)** |
| **Coulomb** | `5.0` | `29.5054056186` $\in [29.503121, 29.507731]$ | `29.5157870905` $\in [29.513159, 29.518414]$ | `29.5722169026` $\in [29.568959, 29.575480]$ | `2.02e-5` (`< rad 3.26e-3`) | **OK (`3/3`)** |
| **Dipolaire** | `0.2` | `0.488761937414` $\in [\dots 9219, \dots 9540]$ | `0.520643177578` $\in [\dots 1599, \dots 1965]$ | `0.676666388956` $\in [\dots 3675, \dots 4129]$ | `1.23e-9` (`< rad 2.27e-8`) | **OK (`3/3`)** |
| **Dipolaire** | `0.5` | `1.782563640370` $\in [\dots 5432, \dots 7439]$ | `1.849948630757` $\in [\dots 5202, \dots 7489]$ | `2.183669468832` $\in [\dots 3345, \dots 6185]$ | `7.67e-9` (`< rad 1.42e-7`) | **OK (`3/3`)** |
| **Dipolaire** | `1.0` | `2.938063345900` $\in [\dots 2957, \dots 3760]$ | `3.008492482472` $\in [\dots 2040, \dots 2955]$ | `3.361804033885` $\in [\dots 3497, \dots 4632]$ | `3.07e-8` (`< rad 5.68e-7`) | **OK (`3/3`)** |
| **Dipolaire** | `2.0` | `3.668786885716` $\in [\dots 5334, \dots 8538]$ | `3.739225176811` $\in [\dots 3412, \dots 7064]$ | `4.092683359227` $\in [\dots 1214, \dots 5749]$ | `1.22e-7` (`< rad 2.27e-6`) | **OK (`3/3`)** |
| **Dipolaire** | `5.0` | `4.132713278132` $\in [\dots 0369, \dots 2349]$ | `4.203151568065` $\in [\dots 4066, \dots 6323]$ | `4.556609764671` $\in [\dots 9651, \dots 2453]$ | `7.54e-7` (`< rad 1.40e-5`) | **OK (`3/3`)** |

**Taux d'inclusion stricte :** **`30 / 30` (`100.0 %`)** des valeurs indépendantes `mpmath` 80 chiffres résident à l'intérieur strict des boules certifiées Arb 256 bits.

### 2.2 Recoupement analytique grand-$d$ ($d = 5.0$) contre Bonsall & Maradudin (1977)
Par prolongement analytique exact à 80 chiffres des fonctions zêta d'Epstein 2D en $s = 1$ (factorisation de Lorenz–Hardy–Zucker, Bonsall & Maradudin, *Phys. Rev. B* 15, 1959, 1977) :
- $E_{\mathrm{Jellium}}(A_2, \rho=1) = \frac{1}{2}(2/\sqrt{3})^{-1/2}\cdot 6\,\zeta(1/2)L(1/2, \chi_{-3}) = -1.9605157893 = -1.1061025867\sqrt{\pi}$,
- $E_{\mathrm{Jellium}}(\mathbb{Z}^2, \rho=1) = 2\,\zeta(1/2)\beta(1/2) = -1.9501324600 = -1.1002444205\sqrt{\pi}$,
- Écart de Madelung exact ($d \to \infty$) : $E_{\mathrm{Jellium}}(\mathbb{Z}^2) - E_{\mathrm{Jellium}}(A_2) = +0.0103833293$, concordant avec $E_{\mathbb{Z}^2}(5.0) - E_{A_2}(5.0) = +0.0103814719$ (`mpmath` 80 dps) à **`1.86 × 10⁻⁶`** près.
- Modules de cisaillement simple $C_{44}$ à $d = 5.0$ ($\rho = 1$) :
  - $C_{44}(A_2, 5.0) = +0.245056 > 0$ (référence Bonsall & Maradudin $d \to \infty$ : $0.138274\sqrt{\pi} \approx +0.245084$, écart `2.84 × 10⁻⁵`),
  - $C_{44}(\mathbb{Z}^2, 5.0) = -0.146132 < 0$ (mode selle instable confirmant le Contrôle Négatif 1).
- Contrôle Négatif 2 (`r_c = 1.6` *shifted-force* sans borne de queue, leçon `Zenodo 23293429`) : à $d \in \{1.0, 2.0, 5.0\}$, la troncature naïve inverse même le signe de $E_{\mathbb{Z}^2}^{\mathrm{SF}} - E_{A_2}^{\mathrm{SF}} < 0$ (`-3.42e-4` à `-8.91e-4`), illustrant la nécessité des bornes de queue analytiques de Voronoï.

---

## 3. Audit de la boucle fermée `QC3` (`6/6` tests `pytest`, `8/8` suites réelles locales & scellement SHA-256)

Exécution dédiée sur CPU (`CUDA_VISIBLE_DEVICES=""`) de la suite complète `solvers/quantumlm_loop/test_quantumlm_loop.py` :

```text
$ CUDA_VISIBLE_DEVICES="" .../qc_venv/bin/pytest -q solvers/quantumlm_loop/test_quantumlm_loop.py
......                                                                   [100%]
6 passed in 167.38s (0:02:47)
```

1. **Exécution réelle *fail-closed* des `8/8` suites du dépôt (`real_local_checks.py`) :**
   - `lean4_cat_circuits_build` (`lake build` dans `lean/` : `0.23s`, `returncode = 0`),
   - `rust_cat_minimax_release_tests` (`cargo test --release` dans `solvers/cat_minimax/` : `0.11s`, `3 passed`),
   - `rust_riesz6_release_tests` (`cargo test --release` dans `solvers/riesz6/` : `1.77s`, `3 passed`),
   - `python_schar_audit_pytest` (`pytest -q test_audit_mbu.py` : `8.55s`, `7 passed`),
   - `julia_dislou_schur_tests` (`julia --project=. test/runtests.jl` : `47.24s`, `124/124 passed`),
   - `python_bosonic_lattices_arb_pytest` (`pytest -q test_bosonic_lattices.py` : `18.76s`, `4 passed`),
   - `python_qiskit_floor_callback_pytest` (`pytest -q test_floor_callback.py` : `4.44s`, `4 passed`),
   - `python_gated_envelope_arb_pytest` (`pytest -q test_gated_envelope.py` : `3.23s`, `4 passed`).
   - Score local honnête : **`passed_checks = 8`, `total_checks = 8`, `honest_local_pass_rate = 1.0`**.
2. **Intégrité cryptographique SHA-256 et hygiène zéro-fuite (`difflib < 0.85`) :**
   - Catalogue Vague 1 `solvers/quantumlm_loop/tasks/amendment_q1_tasks.json` et `amendment_q1_manifest.sha256.json` : **`0` octet modifié** (`git diff prereg/qc1-P1 -- solvers/quantumlm_loop/tasks/ | wc -c == 0`), SHA-256 intact `5f18c3cf730bb3d240ed0c2f27594563db4fdaea14ef723f550f95b863ab64d0` (`64` tâches, splits `32 / 16 / 16`).
   - Shard additif Vague 3 `solvers/quantumlm_loop/shards/wave3_qc1_qc2_expansion_2turn_cpu.jsonl` : SHA-256 vérifié `a2db409cc165271c9924d99fd555e214ae274314f8db473316c9ef517751e532` (`8` traces de réparation 2 tours couvrant `QC2-P3`, `QC2-P4`, `QC1-P4`, `QC1-P2`, `QC1-P3`, `QC1-P1` et `QC1-P5`, similarité maximale `0.3699 < 0.85` contre l'historique HiveMind et `0.4818 < 0.85` contre `val`/`test_ext` de Q1, `gpu_hours_used = 0.0`).
3. **Traçabilité du durcissement `real_local_checks.py` (`FINDING-QC3-W3-01` & `FINDING-QC3-W3-02`, résolues et vérifiées en Passe 2) :**
   - `FINDING-QC3-W3-01` (*Résolu*) : `real_local_checks.py` intègre désormais `_strip_lean_comments` (retrait récursif des blocs imbriqués `/- ... -/` et des lignes `--` avant `\b(sorry|admit)\b`), testé positivement et négativement sur commentaires imbriqués.
   - `FINDING-QC3-W3-02` (*Résolu*) : `_run_check` nettoie désormais `env.pop("PYTHONPATH", None)` pour isoler chaque sous-processus de tout `PYTHONPATH` relatif hérité, et porte `timeout_s = 240.0` sur `julia_dislou_schur_tests`. La contre-vérification avec `PYTHONPATH=solvers/quantumlm_loop` exporté passe à `100 %` (`86.77s`, incluant `solvers/riesz6/` à `strang_steps = 12000`).

---

## 4. Scan lexical de conformité (`AGENTS.md` §2) et verdicts

Le scan automatique de vocabulaire interdit sur l'ensemble des scripts et rapports de `verification/` retourne **`0` occurrence**.

- **Verdict `QC1-P3` :** **`PASS (proposed tier B [256-bit Arb single-plane gated Coulomb & dipolar certificates across d in {0.2..5.0}] + proposed tier N [C_44 shear audit, r_c=1.6 shifted-force negative control & fail-closed F11 operating check] ; infinite-volume A_2 optimality marked proposed tier A-cond on OAI.AtomicTriangular — awaiting H-TIER)`**
- **Verdict `QC1-P5` (`NOTE_C`) :** **`PASS (proposed tier L / A-cond synthesis strictly compliant with F7–F11 & F13 — awaiting H-TIER / H-PUB)`**
- **Verdict `QC3` (`8/8` suites & shard Vague 3) :** **`PASS (proposed tier N — awaiting H-TIER ; T4 run locked behind H-GCP)`**
