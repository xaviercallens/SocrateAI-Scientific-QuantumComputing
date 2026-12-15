# Rapport d'Audit Indépendant `T1-Verifier` — `QC1-P2` (Benchmark Riesz-6 Rydberg `solvers/riesz6/`, Énumération Exacte $2^K$ & Intégration Schrödinger `DOP853`)

- **Identifiant de pré-enregistrement :** `prereg/QC1-P2.json` (tag git `prereg/qc1-P2` sur le commit `022d934f4421e1905f8af2b29666569294bec38b`, `2026-12-14 19:33:18 UTC`, scellé antérieurement à toute création de `solvers/riesz6/`)
- **Branche auditée :** `wave3/qc1-stream1-and-qc3-loop`
- **Rôle d'audit :** `T1-Verifier` (Règle 2 de `AGENTS.md` : `Producteur ≠ Vérificateur`, lecture seule stricte sur `solvers/riesz6/` et `prereg/`)
- **Script indépendant du second chemin :** `verification/verify_riesz6_p2_independent.py` (zéro import depuis `solvers/riesz6` ; construction géométrique autonome des supercellules périodiques $K = 12$ et $K = 16$, énumération vectorisée exhaustive de $2^{12} = 4\,096$ et $2^{16} = 65\,536$ états, intégration adaptative d'ordre 8 de Dormand–Prince `scipy.integrate.solve_ivp(..., method="DOP853", rtol=1e-10, atol=1e-12)`, et échelle de convergence Strang Walsh–Hadamard indépendante)
- **Transparence d'exécution multi-agents & traçabilité d'itération (Règles 2, 3, 5 & 6) :**
  - *Passe 1 d'audit :* `T1-Verifier` a détecté à `strang_steps = 4800` ($\Delta t = 7.5 \times 10^{-4}\,\mu\mathrm{s}$) un résidu de troncature de Trotter–Strang d'ordre 2 égal à `1.547133 × 10⁻⁵ > 1.0 × 10⁻⁵` (`FINDING-QC1-P2-01`) ainsi qu'une précision de docstring sur le sous-réseau brickwork `2:1` vs carré `2 x 2` (`FINDING-QC1-P2-02`), tous deux transmis pour consignation dans `LL.md`.
  - *Passe 2 de contre-vérification :* Après raffinement par le producteur à `strang_steps = 12_000` ($\Delta t = 3.0 \times 10^{-4}\,\mu\mathrm{s}$, et `1_200` pour le contrôle diabatique) et mise à jour de `lib.rs:286-289`, la ré-exécution complète confirme un écart **`2.4282 × 10⁻⁶ < 1.0 × 10⁻⁵`** par rapport à `DOP853`.
- **Verdict final :** **`PASS (proposed tier N [reproducible Rust release crate solvers/riesz6/ exact 2^K & Branch-and-Bound certificates, A_2 vs Z^2 Riesz-6 interaction benchmark, SA/PT Ronnow TTT_99 baselines, and K=12 full-Hilbert-space AHS adiabatic ramp agreeing with independent 8th-order DOP853 to 2.43e-6 < 1e-5; framed strictly as a hardware/emulator verification benchmark per F4] — awaiting H-TIER)`**

---

## 1. Vérification du pré-enregistrement et rejeu `cargo test --release`

1. **Conformité Règle 5 :** Le commit `022d934f4421e1905f8af2b29666569294bec38b` (`19:33:18 UTC`, tag `prereg/qc1-P2`) précède strictement la création de `solvers/riesz6/` (`19:46:18 UTC`), et `git status --porcelain prereg/` est vide. Aucune tâche cloud payante QPU n'a été soumise (`paid_qpu_tasks_submitted == 0`, porte `H-GCP` respectée).
2. **Rejeu des tests Rust en profil `release` (après passage à `strang_steps = 12_000`) :**

```text
$ /opt/cargo/bin/cargo test --release
running 3 tests
test tests::test_aquila_geometry_and_exact_bnb_vs_bruteforce ... ok
test tests::test_negative_control_square_z2_strictly_higher_energy_than_a2 ... ok
test tests::test_ahs_adiabatic_concentration_diabatic_control_and_report_export ... ok

test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 3.31s
```

---

## 2. Vérification indépendante par second chemin (`verify_riesz6_p2_independent.py`)

Sortie JSON complète de `verification/verify_riesz6_p2_independent.py` contre le rapport régénéré (`strang_steps = 12000` / `1200`) :

```json
{
  "prereg_id": "QC1-P2",
  "k12_hex_verification": {
    "min_site_dist_um": 4.5,
    "cell_area_um2": 210.44417311961857,
    "commensurate_plateau_rad_per_us": [62.616187767129915, 209.53817214758135],
    "ground_energy_py": -182.07571834930513,
    "ground_energy_rust": -182.0757183493051,
    "ground_energy_abs_diff": 2.842170943040401e-14,
    "classical_gap_py": 29.3838122328701,
    "classical_gap_abs_diff": 2.842170943040401e-14,
    "ground_masks": [324, 552, 1041, 2178]
  },
  "k16_a2_vs_z2_verification": {
    "tri_min_dist_um": 4.499999999999999,
    "sq_min_dist_um": 4.187721865959448,
    "matched_cell_area_um2": 280.5922308261581,
    "area_abs_diff": 0.0,
    "commensurate_plateau_rad_per_us": [64.0116113480739, 1077.1632336723696],
    "tri_sector4_interaction_min_py": 128.0232226961478,
    "sq_sector4_interaction_min_py": 132.72378799034865,
    "tri_sector4_abs_diff": 0.0,
    "sq_sector4_abs_diff": 0.0,
    "a2_vs_z2_reduction_pct_py": 3.541614781626538,
    "a2_vs_z2_reduction_pct_rust": 3.5416147816265386,
    "reduction_pct_abs_diff": 4.440892098500626e-16,
    "infinite_epstein_riesz6_reduction_pct": 11.11111111111111,
    "grand_canonical_ground_energy_py": -239.9767773038522,
    "grand_canonical_ground_abs_diff": 2.842170943040401e-14,
    "grand_canonical_gap_abs_diff": 0.0,
    "ronnow_ttt99_sa_verified": 360,
    "ronnow_ttt99_pt_verified": 320
  },
  "k12_ahs_dop853_vs_rust_strang": {
    "adiabatic_3p6us": {
      "dop853_nfev": 179078,
      "dop853_norm_drift": 2.55351295663786e-15,
      "rust_strang_steps": 12000,
      "p_target_dop853": 0.9906028235356612,
      "p_target_rust_strang": 0.9906003953390141,
      "p_target_abs_diff_vs_rust": 2.428196647086267e-06,
      "prereg_1e5_threshold_satisfied": true,
      "strang_convergence_diagnostic": {
        "p_strang_4800_py": 0.990587352207793,
        "p_strang_9600_py": 0.9905990217231222,
        "p_strang_12000_py": 0.9906003953391345,
        "abs_diff_py_strang_12000_vs_rust_12000": 1.2034817586936697e-13,
        "p_strang_19200_py": 0.9906018771119902,
        "p_richardson_extrapolated": 0.9906028289082796,
        "abs_diff_richardson_vs_dop853": 5.372618350207858e-09
      },
      "expected_energy_dop853": -181.79632984421272,
      "expected_energy_rust_strang": -181.7962554249459,
      "expected_energy_abs_diff": 7.441926680940014e-05,
      "floor_violations": 0
    },
    "diabatic_control_0p08us": {
      "dop853_nfev": 3626,
      "dop853_norm_drift": 6.317169010117141e-14,
      "rust_strang_steps": 1200,
      "p_target_dop853": 0.0007438404872280768,
      "p_target_rust_strang": 0.0007438400877966475,
      "p_target_abs_diff": 3.9943142933832054e-10,
      "expected_energy_dop853": -47.550780462233035,
      "expected_energy_rust_strang": -47.5508206639569,
      "expected_energy_abs_diff": 4.020172386276499e-05,
      "floor_violations": 0
    },
    "synthetic_negative_floor_control_rejected": true
  },
  "all_checks_passed": true,
  "prereg_kill_criterion_2_triggered": false
}
```

---

## 3. Synthèse quantitative et leçons résolues (`LL.md`)

| Métrique | Solveur Rust (`out_qc1_p2_riesz6_report.json`) | Second Chemin Python (`verify_riesz6_p2_independent.py`) | Écart absolu | Statut |
|---|---:|---:|---:|---|
| $K = 12$ énergie fondamentale ($\Delta = 92\text{ rad}/\mu\mathrm{s}$) | `-182.0757183493051` | `-182.07571834930513` | **`2.84 × 10⁻¹⁴`** (`< 10⁻⁹`) | **OK** |
| $K = 12$ gap spectral classique | `29.38381223287007` | `29.38381223287010` | **`2.84 × 10⁻¹⁴`** (`< 10⁻⁹`) | **OK** |
| $K = 12$ bitmasks des 4 sous-réseaux $A_2$ | `[324, 552, 1041, 2178]` | `[324, 552, 1041, 2178]` (plateau $\Delta \in [62.62, 209.54]$) | Exact | **OK** |
| $K = 16$ interaction minimale $A_2$ ($N_R = 4$) | `128.0232226961478` | `128.0232226961478` | **`0.0`** | **OK** |
| $K = 16$ interaction minimale sur grille $\mathbb{Z}^2$ ($N_R = 4$) | `132.72378799034865` | `132.72378799034865` | **`0.0`** | **OK** |
| Réduction d'interaction $A_2$ vs grille $\mathbb{Z}^2$ ($N_R = 4$) | `3.5416147816265386 %` | `3.541614781626538 %` | **`4.44 × 10⁻¹⁶`** | **OK** |
| $K = 16$ énergie fondamentale grand-canonique | `-239.97677730385223` | `-239.9767773038522` (bitmasks `[1285, 2570, 20560, 41120]`) | **`2.84 × 10⁻¹⁴`** (`< 10⁻⁹`) | **OK** |
| Rampe adiabatique AHS ($T = 3.6\,\mu\mathrm{s}$, $N = 12\,000$) $P_{\mathrm{target}}$ | `0.990600395339` (`>= 0.70`) | `0.990602823536` (`DOP853`, dérive norme `2.55e-15`) | **`2.43 × 10⁻⁶`** (`< 10⁻⁵`) | **OK** |
| Reproduction Strang $N = 12\,000$ (Rust vs Python FWHT) | `0.9906003953390141` | `0.9906003953391345` | **`1.20 × 10⁻¹³`** | **OK** |
| Contrôle diabatique AHS ($T = 0.08\,\mu\mathrm{s}$, $N = 1\,200$) $P_{\mathrm{target}}$ | `0.000743840088` (`< 0.25`) | `0.000743840487` (`DOP853`, dérive norme `6.32e-14`) | **`3.99 × 10⁻¹⁰`** (`< 10⁻⁵`) | **OK** |
| Violations du plancher fini-$N$ ($4\,096$ états + espérance) | `0` | `0` (+ rejet du contrôle corrompu vérifié) | Exact | **OK** |

### Traçabilité des constats résolus en Passe 2 (pour consignation `LL.md`)
1. **`FINDING-QC1-P2-01` (Résolu) :** À `strang_steps = 4800` ($\Delta t = 7.5 \times 10^{-4}\,\mu\mathrm{s}$), la raideur haute énergie de Riesz-6 ($V_{\mathrm{nn}}(4.5\,\mu\mathrm{m}) \approx 652.8\text{ rad}/\mu\mathrm{s}$, $E_{|1\dots 1\rangle} \sim 2.35 \times 10^4\text{ rad}/\mu\mathrm{s}$) laissait une erreur de troncature $O(\Delta t^2)$ de `1.5471 × 10⁻⁵ > 1.0 × 10⁻⁵`. Le passage à `strang_steps = 12_000` ($\Delta t = 3.0 \times 10^{-4}\,\mu\mathrm{s}$, réduction théorique $(2.5)^2 = 6.25\times$) réduit l'écart face à `DOP853` d'un facteur `6.37` à **`2.4282 × 10⁻⁶ < 1.0 × 10⁻⁵`**.
2. **`FINDING-QC1-P2-02` (Résolu) :** La docstring de `build_matched_density_square_k16` (`solvers/riesz6/src/lib.rs:286-289`) distingue désormais explicitement le pur sous-réseau carré `2 x 2` (`144.0239 rad/us`, pénalité `11.11 %` correspondant au rapport analytique d'Epstein $1 - 8/9$) du minimum global $N_R = 4$ sur $\mathbb{Z}^2$ `4 x 4` atteint par le sous-réseau rectangulaire centré décalé brickwork `2:1` (`132.7238 rad/us`, réduction `3.5416 %` en faveur de $A_2$).

---

## 4. Conclusion et décision de porte

Tous les critères de succès et contrôles positifs/négatifs de `prereg/QC1-P2.json` sont intégralement satisfaits sur CPU local.

- **Verdict :** **`PASS (proposed tier N — awaiting H-TIER)`**
