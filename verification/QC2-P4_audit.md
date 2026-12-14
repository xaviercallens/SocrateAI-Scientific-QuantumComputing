# Rapport d'Audit Indépendant `T1-Verifier` — `QC2-P4` (Workstream W2 : `solvers/bosonic_lattices/` & Vérification Indépendante `mpmath` 100 Chiffres)

- **Identifiant de pré-enregistrement :** `prereg/QC2-P4.json` (tag git `prereg/qc2-P4` sur le commit `51c2e770842a6329f0235c79f5d994038daa26bc`, `2026-12-14 17:59:20 UTC`, scellé antérieurement à toute création de `solvers/bosonic_lattices/`)
- **Branche auditée :** `wave2/h-go-2-implementation`
- **Rôle d'audit :** `T1-Verifier` (Règle 2 de `AGENTS.md` : `Producteur ≠ Vérificateur`, lecture seule stricte sur `solvers/bosonic_lattices/` et `prereg/`)
- **Script indépendant du second chemin :** `verification/verify_bosonic_w2_independent.py` (calcul haute précision autonome sous `mpmath 1.3.0` à **`mp.dps = 100` chiffres significatifs**, indépendant de `python-flint` Arb, avec double construction géométrique dans $\mathbb{R}^8$ et algébrique entière de $E_6$ / $E_6^*$)
- **Transparence d'exécution multi-agents (Règles 2 & 3) :** Cet audit `T1-Verifier` a été exécuté dans un contexte de sous-agent isolé (`Model: inherit`). Toute revue croisée inter-modèles ainsi que la validation humaine demeurent suivies explicitement sous la porte **`H-TIER`**.
- **Verdict final :** **`PASS (proposed tier B [Q2-11 certified 6D ambient symplectic GKP obstruction Phi_6^{amb,Sp}([1/40,40]) >= 0.4846165308977309 > 0] + proposed tier N/L [Q2-12 Siegel H_3 symplectic minimax & Q2-13 finite-N 2D resonator crosstalk with CPW anisotropy domain restriction] — awaiting H-TIER)`**

---

## 1. Vérification du pré-enregistrement et conformité épistémique (`LL-03`, `LL-04`, `LL-05`)

1. **Conformité Règle 5 :** Le commit `51c2e77` (`17:59:20 UTC`) et le tag `prereg/qc2-P4` précèdent strictement l'écriture de `solvers/bosonic_lattices/` (`18:10–18:32 UTC`), et `git status --porcelain prereg/` est vide.
2. **Garde-fous épistémiques (`LL-03`, `LL-04`, `LL-05`) :**
   - `LL-03` : distinction stricte entre un cat qubit rotationnel 1D et un réseau GKP multimode dans $\mathbb{R}^{2m}$ de dimension paire $d = 2m$ ($d = 6$ pour $m = 3$ modes bosoniques).
   - `LL-04` : inclusion explicite du contrôle négatif dipolaire coplanaire CPW $(1 - 3\cos^2(\theta - \phi))/r^3$ non complètement monotone, restreignant l'avantage $A_2$ aux régimes verticaux flip-chip $1/r^3$, évanescents $e^{-r/\xi}$ et Bessel $K_0(r/\xi)$.
   - `LL-05` : séparation explicite entre l'obstruction symplectique **ambiante** certifiée $\Phi_6^{\mathrm{amb,Sp}}([1/40, 40]) \ge t_6 > 0.484$ (`proposed tier B`, appuyée sur la constante de Bergé–Martinet $\gamma_6' = \sqrt{8/3}$ publiée par **Poor & Yuen 2006, *Bull. London Math. Soc.* 38(6):913–924, Theorem 2.4**) et l'exploration numérique **intrinsèque** sur le demi-espace supérieur de Siegel $\mathbb{H}_3$ (`proposed tier N`).

---

## 2. Vérification indépendante par second chemin `mpmath` 100 chiffres (`verify_bosonic_w2_independent.py`)

`verification/verify_bosonic_w2_independent.py` reconstruit de zéro :
1. **Construction géométrique directe de $E_6$ dans $\mathbb{R}^8$ :** énumération exhaustive du sous-espace $V_6 = \{x \in E_8 : x_6 = x_7 = x_8\}$ (Conway & Sloane, *SPLAG*, Ch. 4 §8.3), retrouvant exactement **`72`** racines de norme carrée `2` (`40` vecteurs entiers + `32` vecteurs demi-entiers), `270` vecteurs de norme `4` et `720` vecteurs de norme `6`, puis extraction d'une $\mathbb{Z}$-base explicite de racines simples dans $V_6$ donnant $\det G_{E_6} = 3$ et son dual entier $3 G_{E_6}^{-1}$ ($\det = 243$) comptant exactement **`54`** vecteurs minimaux à norme entière `4` (les poids minuscules $\mathbf{27} \oplus \overline{\mathbf{27}}$ de norme $4/3$ dans $E_6^*$).
2. **Recalcul `mpmath` (`mp.dps = 100`) de l'obstruction symplectique à $\alpha_0 = 40$ :**
   - $\Theta_{E_6^{(1)}}(40) - 1 = 9.3298243958336573925489349348533464\dots \times 10^{-90}$ (avec borne analytique supérieure de queue sphérique 6D au-delà de $2k = 24$ majorée par $1.92 \times 10^{-615}$),
   - Borne inférieure universelle sur tout $L_0 \in \mathcal{L}_6^{\mathrm{Sp}}$ (via $L_0^* = -J L_0 \implies \mu(L_0) \le \gamma_6' = \sqrt{8/3}$, Poor & Yuen 2006) :
     $$2 \exp\!\left(-40 \pi \sqrt{\tfrac{8}{3}}\right) = 1.5147457924677951539668404810090007\dots \times 10^{-89},$$
   - Logarithme du rapport à 50 décimales :
     $$t_6^{\mathrm{mp}} = \ln\!\left(\frac{2 e^{-40\pi\sqrt{8/3}}}{\Theta_{E_6^{(1)}}(40) - 1}\right) = 0.48461653089773092900047203377534592523115543751982\dots > 0.484.$$
   - L'encadrement Arb rapporté dans `out_w2_bosonic_report.json` (`[0.4846165308977309, 0.4846165308977310]`) contient strictement $t_6^{\mathrm{mp}}$, avec un écart absolu de **`2.90 × 10⁻¹⁷ < 10⁻¹⁵`**.

Sortie complète de `verify_bosonic_w2_independent.py` :

```json
{
  "prereg_id": "QC2-P4",
  "q2_11_mpmath_100dps_verification": {
    "mpmath_dps": 100,
    "e6_kissing_number_geometric_and_cartan": 72,
    "e6_dual_kissing_number": 54,
    "e6_first_three_shells": {"2": 72, "4": 270, "6": 720},
    "poisson_duality_alpha2_residual_mp100": 2.1536868597842505e-35,
    "theta_excess_e6_at_40_mp35": "9.3298243958336573925489349348533464e-90",
    "tail_upper_e6_at_40_mp15": "1.92033982450601e-615",
    "symplectic_lower_at_40_mp35": "1.5147457924677951539668404810090007e-89",
    "t6_mpmath_50digits": "0.48461653089773092900047203377534592523115543751982",
    "reported_certified_lower_bound_t6": 0.4846165308977309,
    "reported_certified_upper_enclosure_t6": 0.484616530897731,
    "abs_diff_mpmath_vs_arb_t6": 2.9000472033775345e-17,
    "log_excess_e6dual_over_e6_at_alpha4": 0.518093888925671,
    "log_excess_e6_over_e6dual_at_alpha0p25": 4.047469076054291e-08
  },
  "q2_12_siegel_h3_verification": {
    "det_B_error": 7.16283913027402e-16,
    "symplectic_defect_inf": 1.2874203893297901e-15,
    "minimal_sq_norm_Siegel_star": 1.2603958894803458,
    "minimal_sq_norm_A2_cubed_canonical_exact": 1.1547005383792517,
    "minimal_sq_norm_A2_cubed_report_param": 1.0825317547305482,
    "berge_martinet_cap": 1.632993161855452,
    "regret_Z6": 6.569498179602965,
    "regret_A2_cubed_report_param": 5.275466290911423,
    "regret_A2_cubed_canonical_exact": 5.0309245462663945,
    "regret_Siegel_H3_star": 2.639484292033176,
    "siegel_star_beats_canonical_exact_A2_cubed": true,
    "max_regret_diff_vs_report": 3.552713678800501e-15,
    "gaussian_displacement_strict_ordering_vs_canonical_A2_cubed_all_sigmas": true
  },
  "q2_13_crosstalk_n758_verification": {
    "N": 758,
    "thue_ratio_exact": 1.074569931823542,
    "rmin_ratio_measured": 1.0745699318235413,
    "vertical_1_over_r3_nn_reduction": 0.19407255113234234,
    "vertical_1_over_r3_bulk_reduction": 0.016413687855004966,
    "evanescent_axi4_nn_reduction": 0.2579062731585965,
    "bessel_k0_axi4_nn_reduction": 0.2828426677854716,
    "evanescent_axi4_bulk_sum_reduction": 0.0379208825355416,
    "evanescent_axi10_bulk_sum_reduction": 0.2992796564103881,
    "cpw_sign_inversion_confirmed": true,
    "cpw_abs_sum_reversal_at_30deg_confirmed": true,
    "a2_max_degree": 6,
    "a2_bulk_degree": 6
  }
}
```

---

## 3. Synthèse d'audit des trois sous-chantiers (`Q2-11`, `Q2-12`, `Q2-13`)

### 3.1 Certificat d'obstruction symplectique 6D (`Q2-11`, `proposed tier B`)

| Quantité certifiée | Solveur Arb 256 bits (`out_w2_bosonic_report.json`) | Second Chemin `mpmath` (`mp.dps = 100`) | Écart / Condition |
|---|---:|---:|---|
| Nombre de contact $\tau(E_6^{(1)})$ vs $\tau((E_6^{(1)})^*)$ | `72` vs `54` | `72` (géométrique $\mathbb{R}^8$ & Cartan) vs `54` | Exact (`72 != 54 => E_6 not in L_6^{Sp}`) |
| $\Theta_{E_6^{(1)}}(40) - 1$ | `9.3298243958336573925...e-90` | `9.3298243958336573925...e-90` | Concordance sur 35+ chiffres |
| $2 \exp(-40\pi\sqrt{8/3})$ (Poor & Yuen 2006) | `1.5147457924677951539...e-89` | `1.5147457924677951539...e-89` | Concordance sur 35+ chiffres |
| Borne inférieure $t_6$ sur $\Phi_6^{\mathrm{amb,Sp}}([1/40, 40])$ | `0.4846165308977309` | `0.48461653089773092900...` | **`2.90e-17 < 1e-15`** (`> 0.484 > 0`) |
| Croisement $(E_6^{(1)}, (E_6^{(1)})^*)$ à $\alpha = 4$ / $\alpha = 1/4$ | `+0.518093888926` / `+4.047469e-8` | `+0.518093888926` / `+4.047469e-8` | Croisement strict confirmé |

### 3.2 Audit algébrique de `siegel_star_basis_B` sur $\mathbb{H}_3$ (`Q2-12`, `proposed tier N`)

- **Unimodularité et symplecticité :** $|\det B - 1| = 7.16 \times 10^{-16} < 10^{-12}$ et $\|B^\top J B - J\|_\infty = 1.29 \times 10^{-15} < 10^{-12}$, avec norme carrée minimale $\mu(B \mathbb{Z}^6) = 1.2603958894803458 \le \gamma_6' = \sqrt{8/3} \approx 1.632993161855452$.
- **Observation algébrique d'audit (`FINDING-W2-01`, non bloquante) :** Dans `arb_symplectic_gkp.py:438,531-539`, la paramétrisation symplectique choisie est triangulaire inférieure $B_{\mathrm{lower}}(X', Y') = \begin{pmatrix} (Y')^{1/2} & 0 \\ X' (Y')^{1/2} & (Y')^{-1/2} \end{pmatrix}$ (exactement symplectique : $B_{\mathrm{lower}}^\top J B_{\mathrm{lower}} = J$). Dans cette convention où $G_{12} = X'$ (au lieu de $Y^{-1} X$ en forme triangulaire supérieure), la baseline `p_a2_3` initialisée avec $X' = \frac{1}{2} I_3, Y' = \frac{\sqrt{3}}{2} I_3$ réalise un réseau symplectique bloc-diagonal de norme minimale $\frac{5\sqrt{3}}{8} \approx 1.082532$ et de regret `5.275466`, tandis que le réseau hexagonal unimodulaire canonique $A_2^{\oplus 3}$ correspond à $X' = \frac{1}{\sqrt{3}} I_3, Y' = \frac{\sqrt{3}}{2} I_3$ ($\mu(A_2^{\oplus 3}) = \frac{2}{\sqrt{3}} \approx 1.154701$). Notre script indépendant évalue **les deux** et confirme que le réseau couplé $\Lambda_{\mathrm{Sp},6}^\star$ (`siegel_star_basis_B`) bat **strictement et largement** le vrai $A_2^{\oplus 3}$ canonique exact tant sur le regret dual-scale $[0.25, 4.0]$ (**`2.639484 < 5.030925 < 5.275466 < 6.569498`**) que sur la norme minimale (`1.260396 > 1.154701 > 1.0`) et sur **chacun** des 5 niveaux de bruit de déplacement gaussien $\sigma \in \{0.15, 0.25, 0.35, 0.45, 0.60\}$.

### 3.3 Diaphonie 2D finie-$N$ ($N = 758$, `arXiv:2401.09541`) et contrôle négatif CPW (`Q2-13`, `proposed tier N`)

| Métrique physique ($N = 758$, densité surfacique $\rho = 1$) | Valeur rapportée | Second Chemin Indépendant | Statut |
|---|---:|---:|---|
| Ratio de distance minimale de cœur $r_{\min}(A_2) / r_{\min}(\mathbb{Z}^2)$ | `1.0745699318235413` | `1.0745699318235413` (Thue $(4/3)^{1/4}$) | **OK** (`< 10⁻¹⁴`) |
| Dipôle vertical flip-chip $1/r^3$ — baisse pic voisin / somme de cœur | `19.4073 %` / `1.6414 %` | `19.4073 %` / `1.6414 %` | **OK** |
| Évanescent $e^{-r/\xi}$ ($a/\xi = 4$) — baisse pic voisin / somme de cœur | **`25.7906 %`** / `3.7921 %` | **`25.7906 %`** (`>= 25 %`) / `3.7921 %` | **OK** |
| Bessel 2D $K_0(r/\xi)$ ($a/\xi = 4$) — baisse pic voisin | **`28.2843 %`** | **`28.2843 %`** (`>= 25 %`) | **OK** |
| Évanescent $e^{-r/\xi}$ ($a/\xi = 10$) — baisse somme totale de cœur | **`29.9280 %`** | **`29.9280 %`** (`>= 25 %`) | **OK** |
| Contrôle négatif CPW $(1 - 3\cos^2(\theta-\phi))/r^3$ (`LL-04`) | Inversion de signe détectée | Inversion de signe + inversion de $\sum \|V_{\mathrm{CPW}}\|$ à $\phi = 30^\circ$ confirmées | **OK** |
| Degré physique maximal / coordinence de cœur sur $A_2$ ($N = 758$) | `6` / `6` | `6` / `6` (`<= 6`, compatible LDPC-cat cellulaire) | **OK** |

---

## 4. Conclusion et décision de porte

Tous les critères de succès et contrôles positifs/négatifs de `prereg/QC2-P4.json` sont satisfaits, avec concordance à `2.90 × 10⁻¹⁷` entre Arb 256 bits et `mpmath` 100 chiffres sur la borne $t_6 > 0.484$.

- **Verdict :** **`PASS (proposed tier B [Q2-11 certified 6D ambient symplectic GKP obstruction] + proposed tier N/L [Q2-12 Siegel H_3 minimax & Q2-13 finite-N 2D crosstalk with CPW control] — awaiting H-TIER)`**
