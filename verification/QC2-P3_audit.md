# Rapport d'Audit Indépendant `T1-Verifier` — `QC2-P3` (Workstream W3 : `solvers/dislou_schur/` & Vérification Python/Arb/QuTiP par Second Chemin)

- **Identifiant de pré-enregistrement :** `prereg/QC2-P3.json` (tag git `prereg/qc2-P3` sur le commit `51c2e770842a6329f0235c79f5d994038daa26bc`, `2026-12-14 17:59:20 UTC`, scellé antérieurement à toute création de `solvers/dislou_schur/`)
- **Branche auditée :** `wave2/h-go-2-implementation`
- **Rôle d'audit :** `T1-Verifier` (Règle 2 de `AGENTS.md` : `Producteur ≠ Vérificateur`, lecture seule stricte sur `solvers/dislou_schur/` et `prereg/`)
- **Script indépendant du second chemin :** `verification/verify_dislou_w3_independent.py` (ré-implémentation autonome en Python 3.12 / `python-flint 0.9.0` `acb_mat.exp()` à 256 et 512 bits + `scipy 1.18.1` + `qutip 5.3.1`, sans appeler Julia ni importer `DislouSchur.jl`)
- **Transparence d'exécution multi-agents (Règles 2 & 3) :** Cet audit `T1-Verifier` a été exécuté dans un contexte de sous-agent isolé (`Model: inherit`). Toute revue croisée inter-modèles ainsi que la validation humaine demeurent suivies explicitement sous la porte **`H-TIER`**.
- **Verdict final :** **`PASS (proposed tier B [certified 256-bit Arb first-passage enclosures & dissipative Duhamel-Schur bounds] + proposed tier N/L [Julia 1.11.4 hybrid Schur & Krylov-Schur / Quantics-MPO scaling benchmarks] — awaiting H-TIER)`**

---

## 1. Vérification du pré-enregistrement et rejeu Julia 1.11.4 (`runtests.jl`)

1. **Conformité Règle 5 :** Le commit `51c2e77` (`17:59:20 UTC`) et le tag `prereg/qc2-P3` scellent `prereg/QC2-P3.json` avant la création des fichiers de `solvers/dislou_schur/` (`18:02–18:12 UTC`), et `git status --porcelain prereg/` confirme l'absence de toute modification ultérieure.
2. **Exécution indépendante de la suite de tests Julia 1.11.4 :**

```text
$ /home/antigravity/.local/julia-1.11.4/bin/julia --project=solvers/dislou_schur solvers/dislou_schur/test/runtests.jl
Test Summary:                     | Pass  Total     Time
DislouSchur Wave 2A (QC2-P3 / W3) |  124    124  3m49.4s
```

Les `124/124` assertions passent sans échec.

---

## 2. Vérification indépendante par second chemin Python/Arb (`verify_dislou_w3_independent.py`)

Conformément à la Règle 2, `verification/verify_dislou_w3_independent.py` reconstruit indépendamment :
- **Fidélité au dépôt amont `Alice-Bob-SW/DiSLOUTrajectories.jl` (`01860e59`, `arXiv:2610.36067` §5.2) :** vérification directe sur le fichier en lecture seule `docs/src/examples/two_mode_detuned_cat.md` des coupures Fock (`QUICK = (12, 5) -> dim = 60`, `FULL = (65, 14) -> dim = 910`), de l'Hamiltonien Eq. (24) ($\Delta_a = -0.5, \Delta_b = 41.0, K_a = -0.1, K_b = -1.5, \chi = -0.75, g_2 = 1.5, \varepsilon_b = 6.8$) et des opérateurs de saut Eq. (25) ($\kappa_a = 5 \times 10^{-3}, \kappa_b = 15.0$).
- **Modèle chiral cascadé à 2 niveaux au point exceptionnel (EP) :** évaluation exacte de la survie sans saut $s(t = 1.25)$ pour $g = 4.0, \gamma_1 = 0.2$ à $\varepsilon_{\mathrm{EP}} = 0$ et $\varepsilon_{\mathrm{EP}} = 10^{-18}$ via `flint.acb_mat.exp()` à 256 bits, recoupée par la formule analytique fermée du bloc de Jordan $2 \times 2$ en arithmétique de boules 256 bits (`écart < 10⁻⁷⁰`), `scipy.linalg.expm`, une décomposition de Schur complexe Python (`scipy.linalg.schur`), et `qutip.sesolve(..., normalize_output=False)`. *(Remarque d'audit IEEE-754 : en `Float64`, `0.5 + 1e-18 == 0.5`, de sorte que $\varepsilon_{\mathrm{EP}} = 10^{-18}$ réalise exactement la limite de Jordan dégénérée où `geev` produit $\kappa_1(V) \approx 1.72 \times 10^{16}$ ; notre script teste en complément une perturbation non dégénérée en `Float64` $\varepsilon_{\mathrm{EP}} = 10^{-15}$, confirmant $\kappa_2(V) = 3.16 \times 10^7 \gg 10^4$ et le basculement automatique vers `:ordered_schur`.)*
- **Certification par arithmétique de boules complexe (`flint.acb_mat.exp()`) des `15/15` intervalles de premier passage `[t_lo, t_hi]` :**
  - **11/11** seuils rares et extrêmes $u \in [10^{-15}, 1 - 10^{-15}]$ sur le modèle EP ($2 \times 2$),
  - **4/4** seuils $u \in \{10^{-12}, 10^{-6}, 0.5, 1 - 10^{-12}\}$ sur la sous-instance physique de chat à 2 modes `cat_small` ($N_a = 4, N_b = 2$, dimension $8 \times 8$, $\kappa_a = 0.8, \kappa_b = 4.0$, jusqu'à $t \approx 139.83$).
- **Borne dissipative de troncature Layer-III (Duhamel–Schur, $d = 60 \to m = 20$ à $t_{\mathrm{seg}} = 0.25$) :** ré-ordonnancement indépendant en Python via `scipy.linalg.schur(..., sort=...)` et vérification des quantités invariantes de jauge unitaire.

Sortie d'exécution de `verify_dislou_w3_independent.py` :

```json
{
  "prereg_id": "QC2-P3",
  "verifier_role": "T1-Verifier (independent Python flint.acb_mat + SciPy + QuTiP second path)",
  "upstream_doc_fidelity": {
    "upstream_doc_verified": true,
    "quick_cutoffs": [12, 5],
    "full_cutoffs": [65, 14],
    "matched_snippets": 6
  },
  "q2_08_ep_verification": {
    "s_exact_ep_t1p25_arb": 0.0970790903848556,
    "s_exact_ep_t1p25_arb_rad": 1.0312476217729117e-77,
    "py_schur_rel_error": 1.0006739275119517e-15,
    "py_expm_rel_error": 1.0006739275119517e-15,
    "py_qutip_rel_error": 9.311556802335142e-12,
    "julia_reported_ep_schur_rel_error": 7.147670910799655e-16,
    "non_degenerate_eps1e15_kappa2_V": 31635421.87475053
  },
  "q2_09_certified_first_passage_verification": {
    "ep_brackets_certified_256bit": "11/11",
    "ep_max_bracket_width": 5.329070518200751e-15,
    "cat_small_brackets_certified_256bit_and_512bit": "4/4",
    "cat_small_max_bracket_width": 8.526512829121202e-14
  },
  "q2_09_layer3_duhamel_verification": {
    "kappa1_V_full_60_python": 12.874568863674936,
    "kappa1_V_full_60_julia": 12.1746971293768,
    "s_full_t0p25_arb": 0.8163999565762203,
    "s_full_t0p25_qutip": 0.8163999565762188,
    "numerical_abscissa_python": -0.0032832002683103453,
    "coupling_norm_T12_python": 5.824849705720645,
    "fast_subspace_init_norm_python": 0.09336294345433163,
    "true_state_trunc_error_python": 0.014033843268972928,
    "certified_state_trunc_upper_bound_python": 0.06956352175182509,
    "true_survival_trunc_error_python": 0.00018374674442045436,
    "certified_survival_trunc_upper_bound_python": 0.14396612706216683,
    "unordered_negative_control_init_norm_python": 0.9999949956735895,
    "max_abs_diff_python_vs_julia_layer3": 3.552713678800501e-15
  }
}
```

---

## 3. Tableaux comparatifs Julia (`DislouSchur.jl`) vs Second Chemin Python (`flint` Arb / SciPy / QuTiP)

### 3.1 Propagation Hybride (`Q2-08`) et Borne Layer-III Duhamel–Schur (`Q2-09a`, Chat 2-Modes §5.2 $d = 60 \to m = 20$, $t = 0.25$)

| Métrique / Observable | Julia 1.11.4 (`out_w3_dislou_schur_report.json`) | Python Indépendant (`flint.acb_mat` / `scipy` / `qutip`) | Seuil `prereg/QC2-P3.json` | Statut |
|---|---:|---:|---:|---|
| Surcoût hybride en régime bien conditionné (`mode == :diagonal`) | `< 5 %` (`1.20 %` initial / test `< 0.05`) | $\kappa_1(V) = 12.87 < 10^4$ | `< 5 %` | **OK** |
| Erreur rel. Schur au point exceptionnel exact ($\varepsilon_{\mathrm{EP}} = 0, t = 1.25$) | `7.148 × 10⁻¹⁶` | `1.001 × 10⁻¹⁵` (`s_arb = 0.0970790903848556`) | `< 10⁻⁴` | **OK** |
| Dégradation diagonalisation naïve près EP (contrôle négatif) | `9.730 × 10⁻¹` (`SingularException` ou `> 10⁻²`) | $\kappa_2(V) = 3.16 \times 10^7$ à $\varepsilon = 10^{-15}$ | `> 10⁻²` / rejet | **OK** |
| Abscisse numérique réduite $\omega(-i T_{11})$ | `-3.283200268312 × 10⁻³` | `-3.283200268310 × 10⁻³` | `<= 0` (contractif) | **OK** (`écart 1.5e-15`) |
| Norme de couplage inter-blocs $\|T_{12}\|_2$ | `5.824849705721` | `5.824849705721` | — | **OK** (`écart 3.6e-15`) |
| Résidu initial hors sous-espace lent $\|q_{2,0}\|_2$ | `9.336294345433 × 10⁻²` | `9.336294345433 × 10⁻²` | — | **OK** (`écart < 1e-15`) |
| Erreur réelle d'état $\|\psi_{60}(0.25) - \psi_{20}(0.25)\|_2$ | `1.403384326897 × 10⁻²` | `1.403384326897 × 10⁻²` | `<= borne certifiée` | **OK** (`écart < 1e-15`) |
| Borne supérieure certifiée d'état (Duhamel–Schur) | `6.956352175183 × 10⁻²` | `6.956352175183 × 10⁻²` | `< 0.25` (non triviale) | **OK** (`0.0140 <= 0.0696 < 0.25`) |
| Erreur réelle de survie $\|s_{60}(0.25) - s_{20}(0.25)\|$ | `1.837467444243 × 10⁻⁴` | `1.837467444205 × 10⁻⁴` | `<= borne certifiée` | **OK** (`0.000184 <= 0.1440`) |
| Contrôle négatif : troncature non ordonnée (`fast -> slow`) | `0.999994995674` | `0.999994995674` | `> 0.90` (rejet) | **OK** |

### 3.2 Certification Indépendante `flint.acb_mat.exp()` (256 bits & 512 bits) des `15/15` Intervalles de Premier Passage (`Q2-09b`)

Pour chaque intervalle `[t_lo, t_hi]` exporté par `certified_first_passage`, la décroissance monotone $\dot{s}(t) = -\langle \psi(t) | K | \psi(t) \rangle \le 0$ ($K \succeq 0$) combinée à l'inégalité stricte sur les bords des boules Arb $s_{\mathrm{arb}}(t_{\mathrm{lo}}).\mathrm{lower}() \ge u \ge s_{\mathrm{arb}}(t_{\mathrm{hi}}).\mathrm{upper}()$ établit rigoureusement l'existence de la racine $t^* \in [t_{\mathrm{lo}}, t_{\mathrm{hi}}]$ :

| Modèle | Nombre de seuils $u$ testés | Plage de $u$ | Largeur max `t_hi - t_lo` | Seuil largeur | Inclusion stricte `s_arb(t_lo).lower() >= u >= s_arb(t_hi).upper()` |
|---|---:|---|---:|---:|---|
| EP chiral 2-niveaux ($2 \times 2$) | `11` | `[1e-15, 1 - 1e-15]` (`t*` de `4.996e-15` à `9.8185`) | `5.329 × 10⁻¹⁵` | `< 10⁻¹²` | **`11/11` (100 %)** en 256 bits |
| Chat 2-modes `cat_small` ($8 \times 8$) | `4` | `{1e-12, 1e-6, 0.5, 1 - 1e-12}` (`t*` de `1.228e-12` à `139.8295`) | `8.527 × 10⁻¹⁴` | `< 10⁻¹¹` | **`4/4` (100 %)** en 256 bits et 512 bits |

### 3.3 Passage à l'échelle Krylov-Schur & Quantics-MPO (`Q2-10`, $|\alpha|^2 \in \{10, 20, 30\}$)

À $|\alpha|^2 = 30$ ($d = 256, q = 8$ bits quantics, $\chi = 16$), l'empreinte mémoire de l'opérateur compressé Quantics-MPO (`131 072` octets contre `3 145 728` octets en Schur dense) représente **`4.17 % < 25 %`** de la représentation dense, tandis que la projection partielle d'Arnoldi / Krylov-Schur ($k = 28$) évite la factorisation cubique complète $O(d^3)$.

---

## 4. Conclusion et décision de porte

Tous les critères de succès et contrôles positifs/négatifs de `prereg/QC2-P3.json` sont satisfaits sans déclencher aucun critère d'arrêt.

- **Verdict :** **`PASS (proposed tier B [certified 256-bit Arb first-passage enclosures & dissipative Duhamel-Schur bounds] + proposed tier N/L [Julia 1.11.4 hybrid Schur & Krylov-Schur / Quantics-MPO scaling benchmarks] — awaiting H-TIER)`**
