# Rapport d'Audit Indépendant `T1-Verifier` — `QC2-P2` (Workstream W1 : `solvers/cat_minimax/` & Vérification Python par Second Chemin)

- **Identifiant de pré-enregistrement :** `prereg/QC2-P2.json` (tag git `prereg/qc2-P2` sur le commit `2c5fc9caf418e102189e9ed56b203f70765cd13f`, `2026-12-14 15:06:14 UTC`, scellé antérieurement à toute création de `solvers/cat_minimax/`)
- **Branche auditée :** `wave1/h-go-1-implementation`
- **Rôle d'audit :** `T1-Verifier` (Règle 2 de `AGENTS.md` : `Producteur ≠ Vérificateur`, lecture seule stricte sur `solvers/cat_minimax/` et `prereg/`)
- **Script indépendant du second chemin :** `verification/verify_cat_minimax_independent.py` (ré-implémentation autonome en Python / `scipy 1.18.1` directement depuis les équations publiées primaires, sans appeler le binaire Rust)
- **Transparence d'exécution multi-agents (Règles 2 & 3) :** Cet audit `T1-Verifier` a été exécuté dans un contexte de sous-agent isolé (`Model: inherit`). Toute revue croisée inter-modèles ainsi que la validation humaine demeurent suivies explicitement sous la porte **`H-TIER`**.
- **Verdict final :** **`PASS (proposed tier N [calibrated Rust estimator & multi-regime minimax regret] ; Elevator gamma_gate sensitivity explicitly marked Tier C — awaiting H-TIER)`**

---

## 1. Vérification du pré-enregistrement et rejeu Rust (`cargo test --release`)

1. **Conformité Règle 5 :** Le tag `prereg/qc2-P2` (`2c5fc9c`, `15:06:14 UTC`) précède strictement l'écriture du crate `solvers/cat_minimax/` (`15:25–15:30 UTC`).
2. **Exécution `cargo test --release` dans `solvers/cat_minimax/` :**

```text
$ /opt/cargo/bin/cargo test --release
running 3 tests
test c2_cross_calibration_all_published_2026_anchors_within_5_percent ... ok
test c1_upstream_anb_estimator_ler_and_paper_examples_exact ... ok
test c3_dual_scale_minimax_regret_and_negative_controls ... ok

test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

---

## 2. Vérification indépendante par second chemin Python (`verify_cat_minimax_independent.py`)

Conformément à la Règle 2, `verification/verify_cat_minimax_independent.py` ré-implémente de zéro :
- **`arXiv:2302.06639` (`Alice-Bob-SW/anb-estimator` @ `6700dc406d`) :** Éqs. (3), (4), (D8), (E1), les 15 usines Toffoli de la Table III, la formule de routage vertical et de frontière (p. 27), ainsi que l'optimisation continue de $|\alpha|^2$ via `scipy.optimize.minimize_scalar` recoupée par résolution de racine `scipy.optimize.brentq` sur la dérivée analytique $\partial \mathrm{LER}/\partial |\alpha|^2 = 0$.
- **`arXiv:2610.37839v2` :** Éqs. (106), (122), (129), (147), (153), (154), (173), Table 20 et Table 32. *(Remarque documentaire mineure : dans `codes.rs:236`, le champ `p_left` de `LdpcCatFamily::D22` vaut `4` au lieu de `5` dans la Table 20, mais `p_left` n'intervient dans aucune équation de layout (129)/(173)/(41), tandis que `p_right = 4`, `H = 8` et `Delta_LDPC = 29` sont exacts.)*
- **`arXiv:2610.37840v2` :** Éqs. (37), (41), (42), Table 6, Table 8, Table 12 et Section V.4.
- **Fonctionnelle Dual-Scale Minimax Regret :** $\Phi_{\text{chip}}(\Lambda) = \min_{\theta \in \Theta} \max_{\lambda \in \Lambda} (\ln C_\lambda(\theta) - \ln m_\lambda)$ sur les 13 architectures candidates et les 5 régimes physiques Carbon/Oxygen.

Sortie d'exécution de `verify_cat_minimax_independent.py` :

```json
{
  "verdict": "PASS (proposed tier N; Elevator gamma_gate sensitivity explicitly Tier C — awaiting H-TIER)",
  "max_python_vs_rust_rel_diff": 4.2494041072989807e-10,
  "max_2026_anchor_rel_error_vs_paper": 0.0009127873205543108,
  "exact_zero_error_2026_anchors": "12/13 (13th anchor 12,062 vs 12,051 = 0.0913%)",
  "adder_128_continuous_alpha2_scipy": 15.50099549031958,
  "adder_128_continuous_total_error_scipy": 0.0001235260478208052,
  "rsa2048_phi_chip_nat": 0.973107244307565,
  "ecdlp256_phi_chip_nat": 0.9051848351455822,
  "femoco54_phi_chip_nat": 0.7975836580038145
}
```

L'écart relatif maximal entre Python indépendant et Rust (`out_wave1_minimax_report.json`) sur l'ensemble des métriques est **`4,25 × 10⁻¹⁰ < 10⁻⁹`** (provenant uniquement de la résolution en abscisse $|\alpha|^2$ entre la section dorée à 50 pas en Rust `15.500995483733` et `brentq` sur la dérivée exacte en Python `15.500995490320`, tandis que l'erreur totale optimale `0.000123526048` coïncide sur les 12 décimales publiées).

---

## 3. Tableaux comparatifs Rust vs Python Indépendant vs Littérature

### 3.1 Régression `anb-estimator` (`arXiv:2302.06639`) et optimisation continue de $|\alpha|^2$

| Benchmark / Métrique | Rust (`out_wave1_minimax_report.json`) | Python Indépendant (`scipy` / IEEE-754) | Réf. `anb-estimator` | Écart rel. Py vs Rust |
|---|---:|---:|---:|---:|
| ECDLP-256 fixe — Qubits physiques | `126 260` | `126 260` | `126 260` | `0.0` |
| ECDLP-256 fixe — Durée (heures) | `7.573722061389` | `7.573722061388889` | `7.573722061388889` | `0.0` (à `1e-12`) |
| ECDLP-256 fixe — Erreur totale | `0.159004101638` | `0.1590041016375056` | `0.1590041016375056` | `0.0` (à `1e-12`) |
| Adder 128-bit (grille entière) — Qubits | `13 427` | `13 427` | `13 427` | `0.0` |
| Adder 128-bit (grille entière) — Durée (s) | `0.013297500000` | `0.0132975000000000` | `0.0132975` | `0.0` |
| Adder 128-bit (grille entière) — Erreur | `0.000193407374` | `0.0001934073741408` | `0.0001934073741408` | `0.0` (à `1e-12`) |
| Adder 128-bit (`|\alpha|²` continu, `d=9`) | `15.500995483733` | `15.50099549031958` | — (extension W1.1) | **`4.25e-10`** |
| Adder 128-bit (erreur à `|\alpha|²` continu) | `0.000123526048` | `0.0001235260478208` | — (extension W1.1) | `0.0` (à `1e-12`) |

### 3.2 Calibration croisée sur les 13 ancres publiées fin 2026 (`arXiv:2610.37839v2` & `arXiv:2610.37840v2`)

| ID Ancre | Charge | Rust (qubits) | Python Indép. (qubits) | Papier publié (qubits) | Écart Py vs Rust | Écart vs Papier (seuil `<= 5 %`) |
|---|---|---:|---:|---:|---:|---:|
| `RSA2048_RepCat_pZ_5e-4_d15` | RSA-2048 | `49 649` | `49 649` | `49 649` | `0` | `0.0000 %` |
| `RSA2048_RepCat_pZ_1e-3_d17` | RSA-2048 | `55 497` | `55 497` | `55 497` | `0` | `0.0000 %` |
| `RSA2048_LdpcCat_pZ_5e-4_13_16` | RSA-2048 | `22 593` | `22 593` | `22 593` | `0` | `0.0000 %` |
| `RSA2048_LdpcCat_pZ_1e-3_17_22` | RSA-2048 | `25 673` | `25 673` | `25 673` | `0` | `0.0000 %` |
| `RSA2048_RepElevator_pZ_5e-4_dZ17` | RSA-2048 | `98 560` | `98 560` | `98 560` | `0` | `0.0000 %` |
| `RSA2048_LdpcElevator_pZ_5e-4_dZ17` | RSA-2048 | `44 850` | `44 850` | `44 850` | `0` | `0.0000 %` |
| `ECDLP256_LdpcCat_pZ_5e-4_13_16` | ECDLP-256 | `29 588` | `29 588` | `29 588` | `0` | `0.0000 %` |
| `FeMoco54_RepCat_pZ_5e-4_d15` | FeMoco-54 | `11 192` | `11 192` | `11 192` | `0` | `0.0000 %` |
| `FeMoco54_RepCat_pZ_1e-3_d17` | FeMoco-54 | `12 072` | `12 072` | `12 072` | `0` | `0.0000 %` |
| `FeMoco54_LdpcCat_pZ_5e-4_15_16` | FeMoco-54 | `6 808` | `6 808` | `6 808` | `0` | `0.0000 %` |
| `FeMoco54_LdpcCat_pZ_1e-3_17_22` | FeMoco-54 | `7 280` | `7 280` | `7 280` | `0` | `0.0000 %` |
| `FeMoco54_RepElevator_pZ_5e-4_dZ17` | FeMoco-54 | `19 830` | `19 830` | `19 830` | `0` | `0.0000 %` |
| `FeMoco54_LdpcElevator_pZ_5e-4_dZ17` | FeMoco-54 | `12 062` | `12 062` | `12 051` | `0` | **`0.0913 %`** |

*(Note : sur la 13ᵉ ancre, `arXiv:2610.37840v2` §V.4 arrondit le facteur proportionnel `19830 / 11192 = 1.7718` à `+77 %` dans le texte pour obtenir `6808 × 1.77 ≈ 12 051`, tandis que le ratio non arrondi donne `12 062`, soit `0,0913 % <= 5 %`.)*

### 3.3 Regret Minimax Dual-Scale $\Phi_{\text{chip}}(\Lambda)$ et balayage Tier C `gamma_gate`

| Charge / Configuration | Architecture gagnante Minimax | Qubits | $\Phi_{\text{chip}}(\Lambda)$ Rust (nat) | $\Phi_{\text{chip}}(\Lambda)$ Python (nat) | Ratio de coût $\exp(\Phi_{\text{chip}})$ | Optimum asymptotique fragile |
|---|---|---:|---:|---:|---:|---|
| RSA-2048 (`gamma_C = 1.00`) | `LdpcElevator(base=(15,16), d_Z=19)` | `50 527` | `0.973107244308` | `0.973107244308` | `2.646153945093` | `LdpcCat(13,16)` (`22 593` q, `INF` à `p_X=1e-11`) |
| RSA-2048 (sans LDPC-Elev. extrapolé) | `RepElevator(d_Z=17, gamma_C=1.00)` | `98 560` | `1.474540358788` | `1.474540358788` | `4.369028922666` | `LdpcCat(13,16)` (`INF`) |
| ECDLP-256 (`gamma_C = 1.00`) | `LdpcElevator(base=(13,16), d_Z=17)` | `66 714` | `0.905184835146` | `0.905184835146` | `2.472388865183` | `LdpcCat(13,16)` (`29 588` q, `INF` à `p_X=1e-11`) |
| FeMoco-54 (`gamma_C = 1.00`) | `LdpcElevator(base=(13,16), d_Z=17)` | `11 871` | `0.797583658004` | `0.797583658004` | `2.220169752395` | `LdpcCat(13,16)` (`6 700` q, `INF` à `p_X=1e-11`) |
| RSA-2048 Sweep Tier C `gamma_C = 1.25` | `LdpcElevator(base=(15,16), d_Z=19)` | `50 527` | `1.230273621352` | `1.230273621352` | `3.422165785824` | — |
| RSA-2048 Sweep Tier C `gamma_C = 1.50` | `LdpcElevator(base=(15,16), d_Z=19)` | `50 527` | `1.449070680767` | `1.449070680767` | `4.259154561173` | — |
| RSA-2048 Sweep Tier C `gamma_C = 2.00` | `LdpcElevator(base=(15,16), d_Z=19)` | `50 527` | `1.809703758461` | `1.809703758461` | `6.108637531976` | — |
| RSA-2048 Sweep Tier C `gamma_C = 3.00` | `LdpcElevator(base=(17,22), d_Z=21)` | `55 602` | `2.313464146449` | `2.313464146449` | `10.109384455383` | — |

Contrôles positifs et négatifs vérifiés indépendamment en Python :
- Régime singleton $|\Lambda| = 1$ : $\Phi_{\text{chip}}(\{\lambda_0\}) = 0.0$ à `< 10⁻¹⁵` près.
- Bruit au-dessus du seuil (`p_Z = 0.05`) : rejet explicite par erreur (`Err` en Rust / `ValueError` en Python), sans `NaN` silencieux.
- Code pur-Z non protégé (`22 593` qubits `LdpcCat(13,16)`) évalué au plancher de bit-flip d'une heure (`p_X = 10⁻¹¹`) : `shot_error_x > 0.99`, marqué explicitement infaisable (`feasible = false`, regret `INF`).
- Hygiène anti-numérologie (Règle 7) : aucune involution $\alpha \leftrightarrow 1/\alpha$ postulée ; multiplicateur de portes logiques Elevator `gamma_gate` isolé et étiqueté **Tier C**.

---

## 4. Conclusion et décision de porte

Tous les critères de succès de `prereg/QC2-P2.json` sont satisfaits (`max_rel_error_vs_papers = 0.0913 % <= 5 %`, `max_python_vs_rust_rel_diff = 4.25e-10 < 1e-9`, $\Phi_{\text{chip}}(\Lambda) \in [0.798, 0.973]\text{ nat} \gg 0.01\text{ nat}$).

- **Verdict :** **`PASS (proposed tier N ; Elevator gamma_gate sensitivity explicitly marked Tier C — awaiting H-TIER)`**
