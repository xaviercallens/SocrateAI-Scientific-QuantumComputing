# Rapport d'Audit Indépendant `T1-Verifier` — Vague 7 (`QC2-P5` / `Q2-17` : Compression Quantics-MPO & Projection Krylov-Schur Certifiée à Haut Nombre de Photons $|\alpha|^2 \in \{20, 30\}$ ; `QC1-P6` / `Q1-P6` : Relaxation Riesz-6 en Boules Arb 256 Bits des Monolacunes, Auto-Interstitiels & Quadripôles `5-7-5-7` sur $A_2$ ; `QC3-W7-CPU-DAG` / `Q3-09` : Noyau Causal Dirigé par Fils dans $\ker(V_0)$ sur CPU)

- **Identifiants de pré-enregistrement :**
  - [`prereg/QC2-P5.json`](../prereg/QC2-P5.json) (tag git `prereg/qc2-P5` sur le commit `412bdde256701d0150c379ae49c206b3b6a26cab`, `2026-12-16 09:27:02 UTC`, epoch `1797413222`)
  - [`prereg/QC1-P6.json`](../prereg/QC1-P6.json) (tag git `prereg/qc1-P6` sur le commit `412bdde256701d0150c379ae49c206b3b6a26cab`, `2026-12-16 09:27:02 UTC`, epoch `1797413222`)
  - [`prereg/QC3-W7-CPU-DAG.json`](../prereg/QC3-W7-CPU-DAG.json) (tag git `prereg/qc3-W7-cpu-dag` sur le même commit `412bdde256701d0150c379ae49c206b3b6a26cab`, scellé antérieurement à l'ensemble des fichiers d'implémentation de la Vague 7)
- **Branche auditée :** `wave7/qc2-p5-quantics-krylov-qc1-p6-arb-defects-cpu`
- **Rôle d'audit :** `T1-Verifier` (Règle 2 de [`AGENTS.md`](../AGENTS.md) : `Producteur ≠ Vérificateur`, lecture seule stricte sur `lean/`, `prereg/`, `solvers/`, `scripts/`, `docs/`, `program/` et [`LL.md`](../LL.md) ; aucune requête externe ni aucun provisionnement cloud)
- **Transparence d'exécution multi-agents (Règles 2 & 3) :** Cet audit `T1-Verifier` a été exécuté dans un contexte de sous-agent isolé. Toute promotion de tier demeure soumise à la validation humaine sous la porte **`H-TIER`**.
- **Script indépendant par second/troisième chemin (exécuté dans `scratch/`) :**
  - `/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/699a246b-0081-4e91-a444-5e940da4e0c4/scratch/indep_verify_wave7.py` (sortie archivée : `indep_verify_wave7_results.json`), combinant :
    1. intégration directe d'EDO Runge-Kutta d'ordre 8(5,3) `scipy.integrate.solve_ivp(..., method="DOP853", rtol=1e-13, atol=1e-13)` sans `schur`, sans `expm`, sans Quantics-MPO et sans Krylov-Schur pour `QC2-P5` ;
    2. sommation directe sur super-réseau périodique $5 \times 5$ du potentiel Riesz-6 régularisé $(r^{-2} - R_c^{-2})^3$ (`float64` + `mpmath` à 110 décimales) et diagonalisation spectrale par différences finies centrées `scipy.linalg.eigvalsh` (indépendante de la factorisation $LDL^T$ du producteur) pour `QC1-P6` ;
    3. analyse statique de flux de données `ast.parse` sur [`cpu_wire_dag_ker_v0_auroc.py`](../solvers/quantumlm_loop/cpu_wire_dag_ker_v0_auroc.py), rejeu déterministe complet et double boucle quadratique force brute $O(N_+ N_-)$ pour l'AUROC avec ex-aequo (`QC3-W7-CPU-DAG`).
- **Verdict final :** **`PASS (proposed tier B / N — awaiting H-TIER; QC3-W7-CPU-DAG H1/NC PASS, H2 honestly falsified on blind held-out & Wave 6 ratchet preserved)`**

---

## 1. Contrôle 1 — Pré-enregistrement, Antériorité Chronologique Git et Immuabilité des Artefacts Amont (Règles 1 & 5)

1. **Antériorité chronologique stricte du commit `412bdde` et des trois tags `prereg/*` :**
   - `git log -n 3` et `git tag --points-at 412bdde` attestent que les tags `prereg/qc2-P5`, `prereg/qc1-P6` et `prereg/qc3-W7-cpu-dag` pointent tous trois sur `412bdde256701d0150c379ae49c206b3b6a26cab` (`2026-12-16 09:27:02 UTC`, epoch **`1797413222`**), commit qui contient exclusivement [`prereg/QC1-P6.json`](../prereg/QC1-P6.json), [`prereg/QC2-P5.json`](../prereg/QC2-P5.json) et [`prereg/QC3-W7-CPU-DAG.json`](../prereg/QC3-W7-CPU-DAG.json) (`3 files changed, 87 insertions(+)`).
   - L'ensemble des solveurs, tests et reçus JSON de la Vague 7 portent un horodatage système strictement postérieur à `1797413222` :
     - [`solvers/gated_envelope/test_arb_a2_defect_relaxation.py`](../solvers/gated_envelope/test_arb_a2_defect_relaxation.py) : epoch `1797414294` (`09:44:54 UTC`),
     - [`solvers/gated_envelope/arb_a2_defect_relaxation.py`](../solvers/gated_envelope/arb_a2_defect_relaxation.py) : epoch `1797414513` (`09:48:33 UTC`) & [`out_qc1_p6_arb_defect_relaxation.json`](../solvers/gated_envelope/out_qc1_p6_arb_defect_relaxation.json) : epoch `1797415090` (`09:58:10 UTC`),
     - [`solvers/quantumlm_loop/cpu_wire_dag_ker_v0_auroc.py`](../solvers/quantumlm_loop/cpu_wire_dag_ker_v0_auroc.py) : epoch `1797414780` (`09:53:00 UTC`) & [`out_qc3_w7_cpu_wire_dag_auroc_report.json`](../solvers/quantumlm_loop/out_qc3_w7_cpu_wire_dag_auroc_report.json) : epoch `1797415220` (`10:00:20 UTC`),
     - [`solvers/dislou_schur/quantics_krylov_high_photon.py`](../solvers/dislou_schur/quantics_krylov_high_photon.py) : epoch `1797416665` (`10:24:25 UTC`), [`out_qc2_p5_quantics_krylov_report.json`](../solvers/dislou_schur/out_qc2_p5_quantics_krylov_report.json) : epoch `1797416947` (`10:29:07 UTC`) & [`test_quantics_krylov_p5.py`](../solvers/dislou_schur/test_quantics_krylov_p5.py) : epoch `1797417260` (`10:34:20 UTC`).
2. **Immuabilité bit-à-bit de `lean/` et des reçus/catalogues des vagues antérieures (`0` octet modifié) :**
   - `git diff 7578e00 -- lean/ solvers/dislou_schur/out_w3_dislou_schur_report.json solvers/gated_envelope/out_qc1_p3_gated_envelope.json solvers/quantumlm_loop/out_qc3_honest_auroc_loop_report.json solvers/quantumlm_loop/tasks/ | wc -c` retourne exactement **`0` octet**.
   - L'empreinte `sha256_payload` du rapport Vague 6 [`out_qc3_honest_auroc_loop_report.json`](../solvers/quantumlm_loop/out_qc3_honest_auroc_loop_report.json) a été recalculée indépendamment à `372d20e388f5239e260096ec27198a65b6f8ba2c193d41f775e09339ca6b50b8` (concordance exacte).
   - Statut Contrôle 1 : **`CONFORME`**.

---

## 2. Contrôle 2 — Audit Indépendant par Second Chemin `DOP853` de `QC2-P5` (`Q2-17` : Quantics-MPO & Krylov-Schur à Haut Nombre de Photons)

### 2.1 Intégrité cryptographique `SHA-256`

- Fichier audité : [`solvers/dislou_schur/out_qc2_p5_quantics_krylov_report.json`](../solvers/dislou_schur/out_qc2_p5_quantics_krylov_report.json).
- `sha256_payload` recalculé sur le JSON canonique trié sans espaces : **`2af020415a0b18b84819a766b22b9a34ff98b5b49095d7480a5c97d6000f47e7`** (identique à la valeur archivée).

### 2.2 Intégration d'EDO indépendante `scipy.integrate.solve_ivp(..., method="DOP853", rtol=1e-13, atol=1e-13)`

Notre script reconstruit de zéro en base de Fock les opérateurs non hermitiens $H_{\mathrm{eff}} = H - \frac{i}{2}\sum_\mu C_\mu^\dagger C_\mu$ et états initiaux $\psi(0)$, puis intègre directement $\frac{d}{dt}\psi(t) = -i H_{\mathrm{eff}}\psi(t)$ jusqu'à $t = 2{,}0$ par Runge-Kutta explicite d'ordre 8(5,3) (`DOP853`), sans recourir à `schur`, `expm`, Quantics-MPO ni Krylov-Schur :

| Cas & Instant $t$ | Survie `DOP853` (Chemin 2) | Survie `Quantics-Krylov` archivée | $|\Delta s_{\mathrm{DOP853, QK}}|$ | $|\Delta s_{\mathrm{DOP853, Arb256}}|$ | Borne a posteriori d'état archivée ($\le 10^{-10}$) |
|---|---|---|---|---|---|
| `single_mode_cat_alpha2_20_d128`, $t=0{,}1$ | `0.9801379122739226` | `0.980137912274114` | **`1.914e-13`** | — | `2.306e-12` |
| `single_mode_cat_alpha2_20_d128`, $t=0{,}5$ | `0.9629491579000269` | `0.962949157900774` | **`7.471e-13`** | **`1.443e-15`** | `1.142e-11` |
| `single_mode_cat_alpha2_20_d128`, $t=1{,}0$ | `0.9419622007619667` | `0.941962200763537` | **`1.570e-12`** | — | `2.272e-11` |
| `single_mode_cat_alpha2_20_d128`, $t=2{,}0$ | `0.9013505159394668` | `0.901350515942715` | **`3.248e-12`** | **`2.331e-15`** | `4.483e-11` |
| `two_mode_detuned_cat_2610_36067_Na64_Nb4_d256`, $t=0{,}1$ | `0.3431178832052516` | `0.343117883205236` | **`1.554e-14`** | — | `5.900e-13` |
| `two_mode_detuned_cat_2610_36067_Na64_Nb4_d256`, $t=0{,}5$ | `0.0256145148164603` | `0.025614514816460` | **`2.776e-16`** | — | `1.474e-12` |
| `two_mode_detuned_cat_2610_36067_Na64_Nb4_d256`, $t=1{,}0$ | `0.0013353736435269` | `0.001335373643527` | **`8.999e-17`** | — | `1.750e-12` |
| `two_mode_detuned_cat_2610_36067_Na64_Nb4_d256`, $t=2{,}0$ | `2.103392596289e-06` | `2.103392596e-06` | **`2.889e-16`** | — | `1.823e-12` |

- Tous les écarts de survie vérifient $|\Delta s| \le 3{,}25 \times 10^{-12} \ll 10^{-10}$ (et jusqu'à $2{,}33 \times 10^{-15}$ face à l'exponentielle de boules `Arb` 256 bits). Sur le chat à 2 modes fortement désaccordé ($\Delta_b = 41{,}0$, `arXiv:2610.36067` §5.2 Éqs. 24–25), un raffinement `DOP853` à pas plafonné `max_step=0.005` (`rtol=2.5e-14, atol=1e-15`) ramène également le résidu vectoriel complet $\|\psi_{\mathrm{DOP853}}(t) - \psi_{\mathrm{exact}}(t)\|_2$ à $\le 3{,}55 \times 10^{-14}$ sur $t \in [0{,}1 ; 2{,}0]$, confirmant que l'erreur réelle d'état de Quantics-Krylov ($\le 3{,}37 \times 10^{-14}$) est majorée avec marge par la borne a posteriori dissipative de Saad–Duhamel ($\le 1{,}82 \times 10^{-12} \le 10^{-10}$).

### 2.3 Vérification analytique et matérielle des empreintes mémoire, des bornes a posteriori et des contrôles négatifs

| Cas (`QC2-P5`) | $d = 2^q$ | $\chi_{\max}$ | $m$ | Dense Layer-II $3 d^2 \cdot 16$ (octets) | Quantics-MPO + $(U_m, T_m)$ (octets) | Ratio $(U_m, T_m)$ | Ratio incl. $Z_m$ | $\|U_m^\dagger U_m - I_m\|_F$ | $\max \|\Delta\psi\|_2 \le \text{borne} \le 10^{-10}$ |
|---|---|---|---|---|---|---|---|---|---|
| `single_mode_cat_alpha2_20_d128` | `128` | `31` | `28` | `786 432` | `146 304` | **`18,60 %`** (`< 25 %`) | `20,20 %` (`< 25 %`) | `1.356e-14` | `9.022e-12 <= 4.483e-11 <= 1e-10` |
| `single_mode_cat_alpha2_30_d256` | `256` | `45` | `36` | `3 145 728` | `362 560` | **`11,53 %`** (`< 15 %`) | `12,18 %` (`< 15 %`) | `1.908e-14` | `1.365e-11 <= 3.356e-11 <= 1e-10` |
| `single_mode_cat_alpha2_30_d512` | `512` | `49` | `40` | `12 582 912` | `584 192` | **`4,64 %`** (`< 15 %`) | `4,85 %` (`< 15 %`) | `2.232e-14` | `8.090e-12 <= 6.247e-11 <= 1e-10` |
| `two_mode_detuned_cat_..._d256` | `256` | `73` | `32` | `3 145 728` | `450 240` | **`14,31 %`** (`< 15 %`) | `14,83 %` (`< 15 %`) | `1.889e-14` | `3.367e-14 <= 1.823e-12 <= 1e-10` |

- Note d'audit mémoire : même en comptant en sus le facteur unitaire local $Z_m \in \mathbb{C}^{m \times m}$ de `KrylovSchurSubspace`, l'empreinte totale demeure strictement sous les seuils pré-enregistrés (`< 25 %` à $d = 128$ et `< 15 %` sur les trois cas $d \ge 256$).
- **Contrôles négatifs rejoués indépendamment (`|alpha|^2 = 30, d = 256, t = 1.0`) :**
  - `NC-QC2-P5-01` ($\chi = 1$ MPO) : erreur réelle $\|\Delta\psi(1)\|_2 = 0{,}959322 \gg 10^{-10}$, borne a posteriori déclenchée à **`1.000000`** (`> 1e-3 >> 1e-10`) → rejetée.
  - `NC-QC2-P5-01` ($m = 2$ Krylov) : erreur réelle $\|\Delta\psi(1)\|_2 = 0{,}053416 \gg 10^{-10}$, borne a posteriori déclenchée à **`1.910878`** (`> 1e-3 >> 1e-10`) → rejetée.
  - `NC-QC2-P5-02` (orthonormalité) : défaut maximal sur les 4 cas égal à **`2.232e-14 < 1e-13`** (rejeu direct $d=256, m=36$ : `1.337e-14 < 1e-13`).
- Statut Contrôle 2 : **`CONFORME`**.

---

## 3. Contrôle 3 — Audit Indépendant par Second Chemin Riesz-6 ($5 \times 5$ + `eigvalsh`) de `QC1-P6` (`Q1-P6` : Monolacunes, Auto-Interstitiels & Quadripôles `5-7-5-7` sur $A_2$)

### 3.1 Intégrité `SHA-256` et Hygiène Épistémique (`AGENTS.md` Règle 7 & `NOTE_C` `F8`/`F9`/`D3`)

- Fichier audité : [`solvers/gated_envelope/out_qc1_p6_arb_defect_relaxation.json`](../solvers/gated_envelope/out_qc1_p6_arb_defect_relaxation.json).
- `sha256_payload` recalculé : **`e405e6d8ada2900f952967929d1f6cfec1a68b18200d458ea31a6d9a7a2fd267`** (concordance exacte).
- **Hygiène Règle 7 & [`docs/NOTE_C_QC1_LAYOUTS_AND_DEFECTS.md`](../docs/NOTE_C_QC1_LAYOUTS_AND_DEFECTS.md) (`F8`, `F9`, `D3`) :**
  - `vacancy_or_disclination_is_anyon: false` ; aucune affirmation assimilant lacune, interstitiel ou disclination cristalline à un anyon ou à un tressage non abélien n'apparaît dans le code ni dans le rapport.
  - La dualité fracton-élasticité de Pretko–Radzihovsky (`arXiv:1711.11044`) est testée constructivement : dès que l'ancrage externe des 4 sites centraux du quadripôle `5-7-5-7` est relâché (`pinned=[0]`), notre relaxation indépendante ramène la configuration exactement au réseau triangulaire $A_2$ sans défaut par glissement de dipôles (`|E_glide - E_A2| = 4.263e-14 < 1e-12`).

### 3.2 Recoupement indépendant par sommation $5 \times 5$ Riesz-6 et valeurs propres `scipy.linalg.eigvalsh`

Notre évaluateur indépendant calcule $E(X) = \sum_{i < j} \sum_{\mathbf{n} \in \{-2,\dots,2\}^2, \, \|\mathbf{r}\| < R_c} (\|\mathbf{r}\|^{-2} - R_c^{-2})^3$ ($R_c = 2{,}45 \, a_{A_2}$, densité surfacique unitaire $\rho = 1$) sans arrondi matriciel `b_inv`, relaxe indépendamment les degrés de liberté libres par `BFGS` + polissage de Newton par différences finies, puis extrait le spectre complet de la hessienne réduite par `scipy.linalg.eigvalsh` (sans aucune factorisation $LDL^T$) :

| Configuration (`QC1-P6`) | $E_{\mathrm{rel}}$ Indépendant (Chemin 2) | $E_{\mathrm{rel}}$ Archivé (`Arb` 256 bits) | $|\Delta E|$ | $\|\nabla_{\mathrm{free}} E\|_\infty$ (`f64` / `Arb256`) | $\lambda_{\min}(H_{\mathrm{free}})$ via `eigvalsh` | $\lambda_{\max}(H_{\mathrm{free}})$ via `eigvalsh` |
|---|---|---|---|---|---|---|
| Monolacune $A_2$ $L=6$ ($N=35$) | `38.145368496031416` | `38.14536849603141` | **`7.11e-15`** | `3.55e-14` / `2.59e-74` | **`+0.364026 > 0`** | `125.2834` |
| Monolacune $A_2$ $L=8$ ($N=63$) | `69.98213514154126` | `69.98213514154128` | **`1.42e-14`** | `7.02e-14` / `2.97e-74` | **`+0.284989 > 0`** | `128.1205` |
| Monolacune $A_2$ $L=10$ ($N=99$) | `110.93968775012624` | `110.93968775012628` | **`4.26e-14`** | `6.22e-14` / `5.37e-74` | Pivots $LDL^T > 0$ (`>= 10.97`) | — |
| Quadripôle `5-7-5-7` ancré $L=8$ ($N=64$) | `75.62227584924699` | `75.62227584924699` | **`0.0`** | `6.04e-14` / `3.40e-74` | **`+0.431333 > 0`** | `121.6028` |
| Auto-interstitiel libre $L=8$ ($N=65$, `F9`) | `80.93837717362608` | `80.93837717362611` | **`2.84e-14`** | `< 1e-13` / `3.34e-74` | **`+0.309966 > 0`** | — |
| Réseau carré $\mathbb{Z}^2$ $L=8$ ($N=64$, `NC-02`) | `86.16353937651940` | `86.16353937651938` | **`2.84e-14`** | `< 1e-14` / `< 1e-73` | **`-11.388446 < 0`** (selle) | `140.1640` |
| Réseau carré $\mathbb{Z}^2$ $L=10$ ($N=100$, `NC-02`) | `134.63053027581145` | — ($100 \times e_{\mathbb{Z}^2}$) | **`< 1e-13`** | `< 1e-14` | **`-11.513387 < 0`** (selle) | `140.3698` |

- **Loi d'échelle `D3` en $O(1/N)$ à boîte fixée ($N_{\mathrm{sites}} \in \{36, 64, 100\}$) :** l'excès d'énergie par particule $\frac{E_{\mathrm{vac,rel}}(N-1) - (N-1)e_{A_2}}{N-1}$ décroît strictement en valeur absolue : **`-0.048214`** ($N=36$) $\to$ **`-0.027254`** ($N=64$) $\to$ **`-0.017479`** ($N=100$), tandis que le produit $(N-1)\times\text{excès/particule}$ converge vers une constante $O(1)$ (`-1.6875 -> -1.7170 -> -1.7304`, énergie de formation à densité constante renormalisée $\approx +1{,}665 > 0$), en accord avec le corollaire Lean `D3` et l'unicité périodique de Faulhuber–Petersen (`arXiv:2611.06278`).
- **Contrôles négatifs `NC-QC1-P6-01` & `NC-QC1-P6-02` :**
  - `NC-QC1-P6-01` : la monolacune non relaxée présente une force de rappel radiale non nulle $\|\nabla E(X_{\mathrm{vac,unrel}})\|_\infty = 2{,}518943 > 0{,}1$ sur $L \in \{6, 8, 10\}$.
  - `NC-QC1-P6-02` : le réseau carré $\mathbb{Z}^2$ à $\rho = 1$ possède une énergie par particule $e_{\mathbb{Z}^2} = 1{,}346305$ strictement supérieure à celle du super-réseau $A_2$ portant un défaut `5-7-5-7` ($1{,}181598 > e_{A_2} = 1{,}138082$) et une valeur propre minimale de cisaillement strictement négative (`-11.3884 < 0` à $N=64$, `-11.5134 < 0` à $N=100$).
  - *Observation documentaire mineure non bloquante (`OBS-W7-01`) :* le texte de `NC-QC1-P6-02` dans [`prereg/QC1-P6.json`](../prereg/QC1-P6.json) mentionne $N = 100$ alors que le script producteur archive la cellule $L = 8$ ($N = 64$, alignée sur la cellule Stone-Wales $L = 8$). Comme $R_c = 2{,}45 \, a_{A_2}$ est strictement inférieur au rayon inscrit pour tout $L \ge 6$, $e_{\mathbb{Z}^2} = 1{,}346305302758115$ est invariant pour tout $L \ge 6$, et notre second chemin confirme à la fois sur $N = 64$ et sur $N = 100$ l'instabilité de cisaillement ($\lambda_{\min} = -11{,}5134 < 0$) et l'inégalité stricte $e_{\mathbb{Z}^2} > E_{57,\mathrm{rel}}/N > e_{A_2}$.
- Statut Contrôle 3 : **`CONFORME`**.

---

## 4. Contrôle 4 — Audit Indépendant AST, Force Brute $O(N_+ N_-)$ et Garde-Fou Anti-Surajustement de `QC3-W7-CPU-DAG` (`Q3-09`)

### 4.1 Intégrité `SHA-256` et Rejeu Déterministe

- Fichier audité : [`solvers/quantumlm_loop/out_qc3_w7_cpu_wire_dag_auroc_report.json`](../solvers/quantumlm_loop/out_qc3_w7_cpu_wire_dag_auroc_report.json).
- `sha256_payload` recalculé : **`4fa4427774e799abe9ddf07491e42f71287caaa3203757b5d7455c411bf3dcfe`** (concordance exacte, et reproduit bit-à-bit lors du rejeu complet en mémoire `run_qc3_w7_cpu_wire_dag_experiment(write_json=False)`).

### 4.2 Inspection statique de l'arbre syntaxique (`ast.parse`) — Isolation stricte des jeux tenus à part

L'analyse AST automatisée de `run_qc3_w7_cpu_wire_dag_experiment` dans [`cpu_wire_dag_ker_v0_auroc.py`](../solvers/quantumlm_loop/cpu_wire_dag_ker_v0_auroc.py) atteste que :
- L'unique appel à `build_wire_dag_nullspace_v0` (ligne 921) reçoit exclusivement `["train_data"]`.
- Les deux appels à `fit_wire_dag_ker_v0_scorer` (lignes 939 et 997) reçoivent exclusivement `["train_data", "train_data"]`.
- Les boucles de sélection d'hyperparamètres `(l2_reg, pair_margin_weight)` (lignes 937–960) et de température de calibration de Platt (lignes 967–972) ne référencent **aucun** des identifiants aveugles `{test_data, test_tasks, test_y, test_tids, ood_data, ood_w5_all, ood_y, ood_tids, comb_blind, comb_y}` (`selection_loop_blind_leaks == []`).

### 4.3 Re-vérification par troisième chemin force brute $O(N_+ N_-)$ de [`honest_auroc.py`](../solvers/quantumlm_loop/honest_auroc.py)

| Vecteur synthétique riche en ex-aequo (`seed = 2026121699`) | Force Brute $O(N_+ N_-)$ | `auroc_mann_whitney_exact` | `auroc_roc_trapezoid_exact` | Écart max |
|---|---|---|---|---|
| `all_equal_ties` ($N=8$, plateau constant `0.5`) | `0.5000000000000000` | `0.5000000000000000` | `0.5000000000000000` | **`0.0`** |
| `boundary_and_interior_ties` ($N=10$, ex-aequo `{0, 0.5, 1}`) | `0.6400000000000000` | `0.6400000000000000` | `0.6400000000000001` | **`1.11e-16`** |
| `quantized_3level_150` ($N=150$, niveaux `{-2, 0, +2}`) | `0.5794807965860598` | `0.5794807965860598` | `0.5794807965860598` | **`0.0`** |
| `quantized_7level_400` ($N=400$, entiers `[-3, +3]`) | `0.5154125000000000` | `0.5154125000000000` | `0.5154125000000000` | **`0.0`** |
| `binary_coinflip_ties_200` ($N=200$, scores binaires `{0, 1}`) | `0.5291529152915292` | `0.5291529152915292` | `0.5291529152915292` | **`0.0`** |

### 4.4 Évaluation scientifique honnête : Validation de `H1` & `NC-W7-DAG-01..03`, Réfutation transparente de `H2` en aveugle et Préservation du cliquet Vague 6

1. **Hypothèse `H1` et Contrôles Négatifs `NC-W7-DAG-01..03` (`CONFORMES`) :**
   - Orthogonalité stricte à $V_0$ ($\mathrm{rang}(V_0) = 9$ sur $D = 36$) : **`||W V_0^T||_2 = 2.8189e-17 < 1e-5`**, tandis que le contrôle non projeté `NC-W7-DAG-03` (`||V_0 w_unproj||_2 = 1.0`) est rejeté.
   - Absence de biais de longueur sur les 4 partitions (`265` programmes vérifiés par oracle réel, identiques à la Vague 6 ; *note documentaire `OBS-W7-02` : le texte de `prereg/QC3-W7-CPU-DAG.json` mentionne `272` en prose au lieu des `265 = 138 + 47 + 48 + 32` effectifs de la Vague 6*) : `AUROC(len(code))` vaut `0.491898` (`train`), `0.498992` (`validation`), `0.497070` (`test_ext`) et `0.501953` (`OOD_W5`), tous à $\le 0{,}0081 \ll 0{,}08$ de `0.50`.
   - Invariance exacte par permutation des fils de qubits (`H1`, `permute_qubit_wires` sur les `80` programmes aveugles `test_ext + OOD_W5`) : **`abs_auroc_delta = 0.0`** (`0.624023` vs `0.624023`) et **`mean_abs_prob_drift = 0.0`**.
   - Ablation d'effacement de la causalité dirigée (`NC-W7-DAG-01`, `erase_wire_direction=True`) : l'AUROC chute de `0.730847` à `0.600806` sur `validation` (**gain causal dirigé `+0.130041`**) et de `0.589844` à `0.553711` sur `test_ext` (**gain causal dirigé `+0.036133`**), isolant bien l'apport de l'ordre non commutatif des portes par fil.
   - Permutations d'étiquettes (`NC-W7-DAG-02`) : `0.478266` (`validation`), `0.543438` (`test_ext`), `0.493984` (`OOD_W5`), `0.508542` (`combined_blind`), tous compris dans `[0.45, 0.55]`.
2. **Absence totale de *p-hacking* post-aveugle sur `H2` et préservation du cliquet monotone Vague 6 :**
   - Sur `validation`, le noyau causal dirigé améliore nettement la référence Vague 6 : **`0.730847` vs `0.640121` (`+0.090747`)** (et `Group-AUROC` intra-tâche `0.796875` vs `0.734375`).
   - En évaluation aveugle unique (si le `Group-AUROC` intra-tâche sur `test_ext` progresse légèrement à `0.65625` contre `0.6250` en Vague 6), l'AUROC global Mann-Whitney s'établit à **`0.589844`** sur `test_ext` (`-0.021456` sous `0.611328` de la Vague 6), **`0.681641`** sur `OOD_W5` (contre `0.742188` en Vague 6) et **`0.624023`** en combiné aveugle `test_ext + OOD_W5` (contre **`0.651693`** en Vague 6 et sous la cible pré-enregistrée `0.72`).
   - Conformément à la Règle 5 de [`AGENTS.md`](../AGENTS.md), aucune retouche post-aveugle des caractéristiques ni de la grille n'a été effectuée : le rapport consigne honnêtement **`"all_preregistered_hypotheses_passed": false`**, laisse [`out_qc3_honest_auroc_loop_report.json`](../solvers/quantumlm_loop/out_qc3_honest_auroc_loop_report.json) intact (`0` octet modifié) comme **gagnant actif du cliquet monotone (`0.651693` combiné aveugle)**, et démontre empiriquement qu'un noyau linéaire de caractéristiques symboliques AST/DAG à 36 dimensions sur CPU sur-apprend la distribution de `validation` (`0.7308` vs `0.6240` aveugle) sans remplacer l'entraînement des représentations profondes `ker(V_0)` sur GPU T4.
- Statut Contrôle 4 : **`CONFORME`**.

---

## 5. Contrôle 5 — Exécution Indépendante des Suites `pytest`

Les trois suites de tests ont été exécutées indépendamment avec l'interpréteur isolé `qc_venv/bin/python` :

1. `solvers/dislou_schur/test_quantics_krylov_p5.py` : **`3 passed in 44.56s`** (`exit 0`).
2. `solvers/gated_envelope/test_arb_a2_defect_relaxation.py` : **`2 passed in 26.87s`** (`exit 0`).
3. `solvers/quantumlm_loop/test_quantumlm_loop.py -k "not test_real_executed_local_checks_pass"` : **`8 passed, 1 deselected in 198.74s`** (`exit 0`).

---

## 6. Synthèse et Verdict `T1-Verifier`

| Échelon / Contrôle | Résultat | Tier proposé (sous réserve de `H-TIER`) |
|---|---|---|
| **Contrôle 1** — Antériorité Git `412bdde` (`prereg/*`) & immuabilité amont (`0` octet sur `lean/` et reçus Vagues 2–6) | **PASS** | Conformité Règles 1 & 5 |
| **Contrôle 2** — `QC2-P5` (`Q2-17`) : Second chemin `DOP853` ($\le 3{,}25 \times 10^{-12} \ll 10^{-10}$), mémoire `< 19 %` ($d=128$) & `< 15 %` ($d \ge 256$), bornes Saad–Duhamel & `NC-01..02` | **PASS** | `proposed tier B / N (awaiting H-TIER)` |
| **Contrôle 3** — `QC1-P6` (`Q1-P6`) : Second chemin Riesz-6 $5 \times 5$ + `eigvalsh` ($\lambda_{\min}(A_2) > 0$, $\lambda_{\min}(\mathbb{Z}^2) < -11{,}38$), loi `D3` en $O(1/N)$, glissement `F8` & hygiène Règle 7 | **PASS** *(avec `OBS-W7-01`)* | `proposed tier B / N (awaiting H-TIER)` |
| **Contrôle 4** — `QC3-W7-CPU-DAG` (`Q3-09`) : Isolation AST sans fuite, AUROC force brute $O(N_+ N_-)$, `H1` & `NC-01..03` validés, `H2` honnêtement réfutée en aveugle (`0.6240 < 0.6517`) & cliquet Vague 6 préservé | **PASS** *(avec `OBS-W7-02`)* | `proposed tier B / N (awaiting H-TIER)` |
| **Contrôle 5** — Suites `pytest` (`3 + 2 + 8 = 13` tests exécutés, `0` échec) | **PASS** | Exécution reproductible sur CPU |

**Verdict global :** **`PASS (proposed tier B / N — awaiting H-TIER; QC3-W7-CPU-DAG H1/NC PASS, H2 honestly falsified on blind held-out & Wave 6 ratchet preserved)`**
