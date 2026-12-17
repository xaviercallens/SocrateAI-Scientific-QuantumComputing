# Rapport d'Audit Indépendant `T1-Verifier` — Vague 10 (`QC2-P8` / `Q2-20` & `Q3-10` : ETH Quantum Hackathon 2026 Impulsion $\pi$ sous Dérive & Chat 2-Modes Mémoire-Buffer `75D`, Paysage Logique à 4 Coins Devoxx France 2026, Recoupement Dual-Scale `anb-estimator` `secp256k1` & Shard CPU 2 Tours à 12 Tâches)

- **Identifiant de pré-enregistrement :** [`prereg/QC2-P8.json`](../prereg/QC2-P8.json) (tag git `prereg/qc2-P8` sur le commit `c46b5dd5342edc6c8f99d589cc8444653b8036e6`, `2026-12-17 05:44:30 UTC`, epoch `1797486270`)
- **Branche auditée :** `wave10/alice-bob-hackathon-devoxx-anb-examples-and-qc3-shard`
- **Rôle d'audit :** `T1-Verifier` (Règle 2 de [`AGENTS.md`](../AGENTS.md) : `Producteur ≠ Vérificateur`, lecture seule stricte sur `solvers/`, `prereg/`, `lean/`, `docs/` et `scripts/` ; exécution `100 %` CPU avec `CUDA_VISIBLE_DEVICES=""` et `JAX_PLATFORMS="cpu"` ; `0` appel à `AliceBobRemoteProvider` ; `0` écriture externe GitHub)
- **Transparence d'exécution multi-agents (Règles 2 & 3) :** Cet audit indépendant a été conduit dans une session isolée de sous-agent sans importer ni copier aucune fonction auxiliaire des scripts producteurs [`run_hackathon_devoxx_anb_examples.py`](../solvers/alice_bob_sdk_tutorials/run_hackathon_devoxx_anb_examples.py) et [`harvest_wave10_sdk_examples_cpu.py`](../solvers/quantumlm_loop/harvest_wave10_sdk_examples_cpu.py). Toute promotion de tier demeure soumise à la porte humaine **`H-TIER`**.
- **Script indépendant de vérification (second et troisième chemins, exécuté hors dépôt dans `scratch/`) :**
  - `/home/antigravity/.gemini/jetski/brain/6960aa2f7f8070c150b8509d4ab64036/scratch/verify_wave10_independent.py` (résultats archivés dans `verify_wave10_independent_results.json`), combinant :
    1. vérification cryptographique canonique `SHA-256` des artefacts Vague 8 (`1fc67040...`, intact), Vague 9 (`ae4be6f3...`, intact), Vague 10 (`d3731753...`) et du shard JSONL Vague 10 (`b7fbc1be...`, avec contrôle de corruption d'un octet `NC-QC3-W10`), vérification d'antériorité Git de `prereg/qc2-P8`, recoupement en lecture seule via `gh api` des trois notebooks amont `Alice-Bob-SW/*`, analyse syntaxique `ast.parse` et balayage lexical ;
    2. dérivation analytique fermée exacte sur $\mathrm{SU}(2)$ de la formule de transition de Rabi désaccordée $P_e(t_\pi)$ sur les `80` époques (`0` appel à `Dynamiqs` ni `JAX`) pour la trajectoire suivie et la trajectoire figée `(0, 0)` (`NC-AB-TUT-09`), complétée par une intégration `scipy.integrate.solve_ivp(..., method="DOP853", rtol=1e-11, atol=1e-13)` de l'équation de Schrödinger dépendante du temps en référentiel laboratoire sur les `8` jalons modulés (`T11`) ;
    3. **troisième solveur indépendant** construisant en `scipy.sparse` pur le superopérateur de Liouville couplé mémoire-buffer $\mathcal{L} \in \mathbb{C}^{5625 \times 5625}$ ($N_a = 15, N_b = 5, \dim = 75$, `42 600` entrées non nulles à $\kappa_a = 0$, `0` appel à `Dynamiqs` ni `QuTiP`) et propageant `scipy.sparse.linalg.expm_multiply` sur la stabilisation du chat pair $|\mathcal{C}_2^+\rangle$, la loi quadratique de demi-angle $\alpha^2 = \epsilon_d / g_2^*$ (`NC-AB-TUT-10`) et les courbes complètes de durée de vie $T_Z, T_X, \eta$ à $\kappa_a = 1\text{ MHz}$ sous dérive à `4` paramètres complexes (`T12`) ;
    4. recalcul indépendant des `100` cellules (`5 × 4 × 5`) du paysage d'échec à `100` cycles et des `4` coins physiques de Devoxx France 2026 à partir de l'Éq. (3) de Gouzien *et al.* (`arXiv:2302.06639`), ainsi que des comptages logiques et de l'optimisation minimax Dual-Scale sur `secp256k1` ($n = 256, w = 18$) (`T13`) ;
    5. rejeu en sous-processus CPU isolés (`36 / 36` exécutions sur harnais d'oracle rédigés indépendamment), audit complet de disjonction `difflib < 0,85` et calcul rationnel exact `fractions.Fraction` en force brute $O(N_+ N_-)$ de l'AUROC de Mann–Whitney sur la longueur du code (`Q3-10`).
- **Verdict final :** **`PASS (proposed tier N [Tier X] / B — awaiting H-TIER)`**

---

## 1. Contrôle 1 — Pré-enregistrement, Hygiène Additive sans Réécriture (`Règle 5`), Intégrité `SHA-256`, Fidélité Amont `Alice-Bob-SW` et Conformité Lexicale

| Sous-contrôle | Vérification indépendante exécutée | Résultat observé | Statut |
|---|---|---|---|
| **Antériorité Git `prereg/qc2-P8` (Règle 5)** | `git show c46b5dd --stat --format="%H %ct %ci"` et `stat -c "%Y %n"` | Le tag `prereg/qc2-P8` pointe sur `c46b5dd5342edc6c8f99d589cc8444653b8036e6` (`2026-12-17 05:44:30 UTC`, epoch **`1797486270`**), qui scelle exclusivement [`prereg/QC2-P8.json`](../prereg/QC2-P8.json) (`38` lignes). Tous les fichiers de code, tests, figures, rapport JSON et shard Vague 10 portent un horodatage strictement postérieur (`1797487061` à `1797487277`, marge **`+791 s` à `+1 007 s`**). | **PASS** |
| **Immuabilité de `lean/`, `prereg/` et des artefacts Vagues 1–9** | `git diff wave9/felis-samples-complete-9of9-boson4-qrisp-shor -- lean/`, `git diff c46b5dd -- prereg/`, `git diff wave9/... -- ':(glob)**/out_*.json' ':(glob)solvers/quantumlm_loop/shards/*' ':(glob)solvers/quantumlm_loop/tasks/*'` | **`0` octet** modifié dans `lean/`, **`0` octet** modifié dans `prereg/` après `c46b5dd`, et **`0` octet** modifié dans tous les rapports JSON, shards et catalogues de tâches scellés des Vagues 1 à 9. | **PASS** |
| **Intégrité canonique `SHA-256` Vagues 8 & 9 (`Règle 5`)** | Recalcul canonique (`sort_keys=True, separators=(",", ":")` hors `sha256_payload`) sur [`out_alice_bob_sdk_tutorials_baselines.json`](../solvers/alice_bob_sdk_tutorials/out_alice_bob_sdk_tutorials_baselines.json) et [`out_felis_samples_9of9_completion.json`](../solvers/alice_bob_sdk_tutorials/out_felis_samples_9of9_completion.json) | Vague 8 : **`1fc67040a9b16d249918887a374f1b0aa8be312463b079cb4855cb645066e998`** (intact). Vague 9 : **`ae4be6f36c59938db619390e2852127aa7ee9d39cae38f0cb0c7c4f8da658a12`** (intact). | **PASS** |
| **Intégrité canonique `SHA-256` Vague 10 & Shard `Q3-10` (`NC-QC3-W10`)** | Recalcul canonique sur [`out_hackathon_devoxx_anb_examples.json`](../solvers/alice_bob_sdk_tutorials/out_hackathon_devoxx_anb_examples.json) et SHA-256 brut sur [`wave10_alice_bob_sdk_examples_2turn_cpu.jsonl`](../solvers/quantumlm_loop/shards/wave10_alice_bob_sdk_examples_2turn_cpu.jsonl) (`40 275` octets) + mutation XOR d'un octet en mémoire | Rapport Vague 10 : **`d37317535398768d4e87de73bda80ecca2e03772cb9727cb8717ece86d76fde5`** (exact). Shard Vague 10 : **`b7fbc1be0f76e77739a47e562de3dc233579a83d302d3cc0399407e96566d0c4`** (exact ; l'inversion d'un bit est détectée à `100 %` par `NC-QC3-W10`). | **PASS** |
| **Recoupement amont en lecture seule (`gh api`)** | Inspection GET de `alice-bob-eth-quantum-hackathon-2026/challenge/1-challenge.ipynb` (`46` cellules), `devoxx-france-2026/devoxx_demo.ipynb` (`76` cellules) et `anb-estimator/examples/getting_started.ipynb` (`24` cellules) | Concordance exacte des hamiltoniens, dimensions ($N_a=15, N_b=5$), paramètres ($\kappa_b=10, g_2=1, \epsilon_d=4, \kappa_a \in \{0, 1\}\text{ MHz}$, $g_d/2\pi = 0{,}01\text{ GHz}, t_\pi = 50\text{ ns}$), des `4` régimes de `Cell 73` (`devoxx_demo.ipynb`) et des formules `Cell 7` & `Cell 22` (`getting_started.ipynb`). | **PASS** |
| **Isolation CPU & absence d'appel QPU distant** | Analyse statique `ast.parse` sur `solvers/alice_bob_sdk_tutorials/*.py` et `harvest_wave10_sdk_examples_cpu.py` | **`0` référence** à `AliceBobRemoteProvider` dans les arbres syntaxiques ; `CUDA_VISIBLE_DEVICES=""` et `JAX_PLATFORMS="cpu"` appliqués avant tout chargement JAX/Dynamiqs. | **PASS** |
| **Balayage lexical des tournures interdites (`AGENTS.md` §2)** | Scan par expressions régulières insensibles à la casse sur [`prereg/QC2-P8.json`](../prereg/QC2-P8.json), [`docs/ALICE_BOB_SDK_TUTORIALS_BASELINES.md`](../docs/ALICE_BOB_SDK_TUTORIALS_BASELINES.md), les scripts `.py`, les JSON/JSONL scellés et le présent rapport | **`0` occurrence** détectée sur l'ensemble des fichiers audités et sur le présent rapport. | **PASS** |

---

## 2. Contrôle 2 — Recoupement Analytique Fermé de Rabi ($\mathrm{SU}(2)$) et Intégration `DOP853` en Référentiel Laboratoire de `T11` (`NC-AB-TUT-09`)

### 2.1 Dérivation exacte de la formule de Rabi désaccordée sur les 80 époques

Dans le référentiel co-rotatif du qubit, le hamiltonien de l'impulsion $\pi$ ($g_d = 2\pi \times 0{,}01\text{ rad/ns}$, durée $t_\pi = 50{,}0\text{ ns}$ telle que $\frac{1}{2} g_d t_\pi = \frac{\pi}{2}$) à l'époque $e \in \{0, \dots, 79\}$ s'écrit :
$$H_{\mathrm{rot}}(e) = -\frac{\Delta(e)}{2}\sigma_z + \Omega_R(e)\sigma_x,$$
avec $\Omega_R(e) = \frac{1}{2}\bigl(1 + \delta A(e) - \delta A_{\mathrm{drift}}(e)\bigr) g_d$, $\Delta(e) = 2\pi\bigl(\delta f(e) - \delta f_{\mathrm{drift}}(e)\bigr)\times 10^{-3}\text{ rad/ns}$, $\delta A_{\mathrm{drift}}(e) = 0{,}65 \sin(2\pi \cdot 0{,}02 e)$ et $\delta f_{\mathrm{drift}}(e) = 2{,}0 \cos(2\pi \cdot 0{,}02 e)\text{ MHz}$. Comme $H_{\mathrm{rot}}^2 = \bigl(\Omega_R^2 + (\Delta/2)^2\bigr) I_2$, le propagateur exact $\exp(-i t_\pi H_{\mathrm{rot}})$ sur $|0\rangle$ donne la probabilité analytique fermée de transition vers $|1\rangle$ :
$$P_e(t_\pi) = \frac{\Omega_R^2}{\Omega_R^2 + (\Delta/2)^2}\sin^2\!\left(t_\pi \sqrt{\Omega_R^2 + (\Delta/2)^2}\right), \qquad 1 - F_\pi = 1 - P_e(t_\pi).$$

Notre script évalue cette formule fermée (sans appeler ni `Dynamiqs` ni `JAX`) sur les `80` époques pour la commande figée `(0, 0)` ainsi qu'en rejouant la boucle CMA-ES diagonale scellée (`optimizer_seed = 2026121711`), puis recoupe les `8` jalons en référentiel laboratoire (`fq = 0,5 GHz`) par intégration adaptive d'ordre 8 `DOP853` (`rtol = 1e-11, atol = 1e-13`) :

| Métrique `T11` / `NC-AB-TUT-09` | Formule analytique Rabi / `DOP853` (`T1-Verifier`) | Valeur scellée `Dynamiqs 0.3.7` (`T11`) | Écart absolu observé | Seuil d'audit | Statut |
|---|---|---|---|---|---|
| Écart max époque par époque sur `frozen_infidelities` (`80` époques) | Formule fermée $1 - P_e(t_\pi)$ en $(0, 0)$ | Tableau `frozen_infidelities` (arrondi $10^{-8}$) | **`5.074 × 10⁻⁹`** | `<= 1e-6` | **PASS** |
| Infidélité moyenne figée `NC-AB-TUT-09` (`(0, 0)`) | **`0.397429229410`** | `0.397429229478` | **`6.766 × 10⁻¹¹`** | `> 0.15` & `|\Delta| <= 1e-6` | **PASS** |
| Concordance de la trace `amp_knob_trace` (`80` époques, `480` micro-générations) | Rejeu analytique pur de `OPT_SEED` (`0` appel ODE) | Tableau `amp_knob_trace` (arrondi $10^{-6}$) | **`4.963 × 10⁻⁷`** | `<= 1e-6` (classements élites `100 %` identiques) | **PASS** |
| Écart max époque par époque sur `tracked_infidelities` (`80` époques) | Formule fermée $1 - P_e(t_\pi)$ suivie | Tableau `tracked_infidelities` (arrondi $10^{-8}$) | **`5.113 × 10⁻⁹`** | `<= 1e-6` | **PASS** |
| Infidélité médiane suivie (CMA-ES en ligne) | **`1.1288861 × 10⁻⁵`** | `1.1288977 × 10⁻⁵` | **`1.163 × 10⁻¹⁰`** | `<= 2e-3` & `|\Delta| <= 1e-6` | **PASS** |
| Infidélité moyenne suivie (CMA-ES en ligne) | **`1.7310711 × 10⁻⁵`** | `1.7310827 × 10⁻⁵` | **`1.163 × 10⁻¹⁰`** | `|\Delta| <= 1e-6` | **PASS** |
| Facteur de suppression de dérive (`frozen / tracked`) | **`22 958.57×`** | **`22 958.42×`** | `0.15` (`6.7 × 10⁻⁶` rel.) | `>= 25.0×` | **PASS** |
| Recoupement référentiel labo `dq.modulated` vs `SciPy DOP853` (`8` jalons) | `solve_ivp(DOP853, rtol=1e-11, atol=1e-13)` | `lab_frame_dq_modulated_checkpoints` (`0, 10, …, 70`) | **`9.583 × 10⁻⁸`** (suivi) / **`1.012 × 10⁻⁷`** (figé) | `<= 1e-6` (décalage de Bloch–Siegert $\sim 10^{-5}$ vérifié) | **PASS** |

---

## 3. Contrôle 3 — Vérification par Troisième Solveur Superopérateur Creux $5625 \times 5625$ (`scipy.sparse.linalg.expm_multiply`, `0` Appel à `Dynamiqs` ni `QuTiP`) de `T12` & `NC-AB-TUT-10`

Sur l'espace de Hilbert couplé mémoire-buffer $\mathcal{H}_a \otimes \mathcal{H}_b$ ($N_a = 15, N_b = 5, d = 75$), notre script construit directement en `scipy.sparse` (`csr_matrix`, `complex128`) les opérateurs $a = a_{15} \otimes I_5$, $b = I_{15} \otimes b_5$, l'opérateur de parité $(-1)^{a^\dagger a} \otimes I_5$, les états cohérents déplacés unitaires $D(\alpha)|0\rangle = \exp(\alpha a_{15}^\dagger - \alpha^* a_{15})|0\rangle$ et le superopérateur de Liouville vectorisé ligne-majeur ($\mathrm{vec}_R(A\rho B) = (A \otimes B^\top)\mathrm{vec}_R(\rho)$) :
$$\mathcal{L} = -i(H \otimes I_{75} - I_{75} \otimes H^\top) + \sum_{m \in \{b, a\}} \left(L_m \otimes L_m^* - \frac{1}{2}(L_m^\dagger L_m) \otimes I_{75} - \frac{1}{2} I_{75} \otimes (L_m^\dagger L_m)^\top\right) \in \mathbb{C}^{5625 \times 5625}$$
(`42 600` entrées non nulles à $\kappa_a = 0$ ; conservation de la trace vérifiée à **`2.998 × 10⁻¹⁵`**, hermiticité à **`3.461 × 10⁻¹⁶`**) :

| Protocole `T12` / `NC-AB-TUT-10` | Troisième solveur `expm_multiply` $5625 \times 5625$ (`T1-Verifier`) | Valeur scellée `Dynamiqs 0.3.7` (`T12`) | Écart / Distance de trace | Seuil d'audit | Statut |
|---|---|---|---|---|---|
| **Stabilisation sans perte ($\kappa_a = 0, t = 9{,}0\text{ µs}$)** : fidélité avec $|\mathcal{C}_2^+\rangle$ depuis $|0, 0\rangle$ | **`0.9998945083`** | `0.99989451` | **`1.725 × 10⁻⁹`** | `>= 0.96` | **PASS** |
| **Distance de trace quantique `75 × 75`** $\frac{1}{2}\|\rho_{ab}^{\mathrm{expm}}(9) - \rho_{ab}^{\mathrm{Dynamiqs}}(9)\|_1$ | Comparaison matricielle complète $75 \times 75$ | (`Dynamiqs` vs `QuTiP` archivé : `3.927 × 10⁻⁹`) | **`2.316 × 10⁻⁹`** | `<= 1e-7` (`<= 1e-5` prereg) | **PASS** |
| **`NC-AB-TUT-10` demi-angle ($\epsilon_d = +4i, t = 8{,}0\text{ µs}$)** : lobe à $45^\circ$ ($\alpha = \pm 2 e^{i\pi/4}$) $\|\mathrm{Re}\langle a\rangle / 2\|$ | **`0.67489376`** ($\|\mathrm{Im}\langle a\rangle / 2\| = 0.67488176$) | `0.674894` | **`2.351 × 10⁻⁷`** | $\approx \cos(\pi/4)$ amorti | **PASS** |
| **`NC-AB-TUT-10` bascule imaginaire ($\epsilon_d = -4, t = 8{,}0\text{ µs}$)** : lobe à $90^\circ$ ($\alpha = \pm 2i$) $\|\mathrm{Re}\langle a\rangle / 2\|$ | **`4.9920 × 10⁻⁵`** (population sur $\|\pm 2i\rangle$ : **`99,98 %`**) | `5.0 × 10⁻⁵` (`0.00005`) | **`7.952 × 10⁻⁸`** | `< 0.25` | **PASS** |
| **Durées de vie nominales ($\kappa_a = 1\text{ MHz}, \alpha_{\mathrm{est}} = \sqrt{2{,}75} = 1{,}658312$)** | $T_Z = \mathbf{57.458208\text{ µs}}$, $T_X = \mathbf{0.255066\text{ µs}}$, $\eta = \mathbf{225.267617}$ | $T_Z = 57.458208\text{ µs}$, $T_X = 0.255066\text{ µs}$, $\eta = 225.267622$ | Courbes `41`+`36` pts : `<= 4.96 × 10⁻⁷` ; $\Delta\eta/\eta = \mathbf{2.29 \times 10^{-8}}$ | $\eta \ge 15.0$ | **PASS** |
| **Dérive complexe non compensée** ($g_2^{\mathrm{eff}} = 0{,}72 e^{0{,}42 i}$, $\epsilon_d^{\mathrm{eff}} = 2{,}65 + 1{,}15 i$) | $T_Z = \mathbf{15.5228\text{ µs}}$, $T_X = \mathbf{1.4768\text{ µs}}$, $\eta = \mathbf{10.5111}$ | $T_Z = 15.5228\text{ µs}$, $T_X = 1.4768\text{ µs}$, $\eta = 10.5111$ | `< 5 × 10⁻⁵` | Dégradation de référence | **PASS** |
| **Compensation en ligne à `4` boutons complexes** (`[1.305091, -0.516063, 5.39696, -1.333455]`) | $\alpha_{\mathrm{eff}}^2 = 4{,}0092 - 0{,}0074 i$, $T_Z = \mathbf{60.5819\text{ µs}}$, $T_X = \mathbf{0.2480\text{ µs}}$, $\eta = \mathbf{244.3200}$ | $T_Z = 60.5819\text{ µs}$, $T_X = 0.2480\text{ µs}$, $\eta = 244.3201$ | Écart relatif vs nominal **`8,458 %`** ; gain **`23,244×`** vs non compensé | `<= 12 %` & `>= 5.0×` | **PASS** |

- **Observation documentaire mineure non bloquante (`OBS-W10-02`) :** dans le tableau récapitulatif de [`docs/ALICE_BOB_SDK_TUTORIALS_BASELINES.md`](../docs/ALICE_BOB_SDK_TUTORIALS_BASELINES.md) (ligne 111), le résumé en prose mentionne `|<Z>| = 0,0002 < 0,25` pour l'inversion $\epsilon_d = -4$, alors que l'artefact JSON scellé (`5e-05`) et notre troisième solveur `expm_multiply` (`4,992 × 10⁻⁵`) atteignent une valeur quatre fois plus basse (`0,00005 ≪ 0,25`), avec `99,98 %` de la population mémoire effectivement transférée sur la paire de lobes imaginaires $|\pm 2i\rangle$.

---

## 4. Contrôle 4 — Vérification Indépendante de `T13` (`100` Cellules & `4` Coins Physiques Devoxx France 2026 + Recoupement Dual-Scale `anb-estimator` `secp256k1` App. C.10–C.11)

### 4.1 Recalcul des `100` cellules (`5 × 4 × 5`) et des `4` régimes physiques de `devoxx_demo.ipynb` (`Cell 73`)

À partir de l'Éq. (3) de Gouzien *et al.* (`arXiv:2302.06639`, p. 25), $\epsilon_{L,\mathrm{bf}}(d, \bar{n}) = d(d-1)e^{-2\bar{n}}$, $\epsilon_{L,\mathrm{pf}}(d, \bar{n}, r) = 0{,}056\, d \left(\frac{\bar{n}^{0{,}86} r}{0{,}013}\right)^{(d+1)/2}$ et $P_{\mathrm{fail}}^{(100)} = 1 - \bigl(1 - \min(1, \epsilon_{L,\mathrm{bf}} + \epsilon_{L,\mathrm{pf}})\bigr)^{100}$ sur $\bar{n} \in \{4, 8, 12, 16, 20\}$, $d \in \{3, 7, 11, 15\}$ et $r = \kappa_1/\kappa_2 \in \{10^{-5}, 10^{-4}, 5\cdot 10^{-4}, 10^{-3}, 5\cdot 10^{-3}\}$ :
- **Concordance de la grille `100 / 100` :** écart absolu maximal à `8` décimales égal à **`0.0`** sur les `100` cellules de `failure_grid_by_nbar`.
- **Vérification des `4` coins physiques Devoxx à $\kappa_1/\kappa_2 = 5 \times 10^{-4}$ (référence optimale $(\bar{n}=12, d=15) \implies P_{\mathrm{fail}} = \mathbf{0.01064128}$) :**
  1. *Coin 1 — Trop peu de photons ($\bar{n} = 4, d = 3$)* : $P_{\mathrm{fail}} = \mathbf{0.37631239} \gg 0.01064128$ (plancher de bit-flips non supprimés).
  2. *Coin 2 — Distance trop faible ($\bar{n} = 12, d = 3$)* : $P_{\mathrm{fail}} = \mathbf{0.83482872} \gg 0.01064128$ (phase-flips non corrigés).
  3. *Coin 3 — Distance trop élevée à bas $\bar{n}$ ($\bar{n} = 4, d \in \{3, 7, 11, 15\}$)* : croissance strictement monotone **`0.376312 → 0.760502 → 0.976720 → 0.999328`** induite par la multiplicité combinatoire $d(d-1)e^{-2\bar{n}}$.
  4. *Coin 4 — Trop de photons à distance modérée ($d = 7, \bar{n} \in \{12, 16, 20\}$)* : croissance strictement monotone **`0.358112 → 0.697958 → 0.925544`** par surcharge linéaire des phase-flips $\propto \bar{n}^{0{,}86(d+1)/2}$.

### 4.2 Comptages `anb-estimator` `secp256k1` ($n = 256, w = 18$) et comparaison Mono-Régime vs Minimax Dual-Scale

| Paramètre `anb-estimator` (`getting_started.ipynb` Cell 7 & Cell 22) | Recalcul indépendant (`T1-Verifier`) | Valeur scellée (`T13`) | Statut |
|---|---|---|---|
| Qubits logiques `9n + w + 4` ($n=256, w=18$, App. C.11) | **`2 326`** | `2 326` | **PASS** |
| Portes `CX` `ceil(448 n^3 / w)` et `CCX` `ceil(348 n^3 / w)` (App. C.10) | **`417 566 265`** `CX`, **`324 359 510`** `CCX` (`1 715 004 305` ops équiv.) | `417 566 265` `CX`, `324 359 510` `CCX` | **PASS** |
| Budget d'erreur cible par opération `(0.333 × 0.5) / (CX + 4 CCX)` | **`9.70843044 × 10⁻¹¹`** | `9.70843044 × 10⁻¹¹` | **PASS** |
| Optimum fragile mono-régime ($\kappa_1/\kappa_2 = 10^{-5}$, $p_X^{\mathrm{sat}} = 0$) | **`d = 9, nbar = 14`** (`39 542` chats données/ancilles) $\to$ échec à $10^{-4}$ : **`100,0 %` (`1.0`)** | `d = 9, nbar = 14` (`39 542` chats), échec `1.0` | **PASS** |
| Optimum robuste **Dual-Scale Minimax** ($\Lambda = [10^{-5}, 10^{-4}]$, $p_X^{\mathrm{sat}} = 10^{-14}$) | **`d = 19, nbar = 15`** (`86 062` chats données/ancilles) $\to$ pire cas : **`7,7976 % <= 16,65 %`** | `d = 19, nbar = 15` (`86 062` chats), pire cas `0.077976` | **PASS** |
| Exemple Qualtran `ModExp(base=7, mod=15, exp_bitsize=4, x_bitsize=8)` | Borne inférieure `4 + 2 × 8 = 20` qubits logiques | `20` | **PASS** |

- **Observation de traçabilité non bloquante (`OBS-W10-01`) :** l'énoncé textuel de `H3` dans [`prereg/QC2-P8.json`](../prereg/QC2-P8.json) cite les totaux polynomiaux complets `(2 326, 417 567 787, 324 369 067)` de l'Annexe C.10 de `arXiv:2302.06639` (incluant les termes sous-dominants en $O(n^2)$), tandis que `Cell 7` du notebook officiel `Alice-Bob-SW/anb-estimator/examples/getting_started.ipynb` implémente les formules asymptotiques `ceil(448 * bit_size**3 / window_size) = 417 566 265` et `ceil(348 * bit_size**3 / window_size) = 324 359 510` (écart relatif de `0,00036 %` sur `CX` et `0,00295 %` sur `CCX`, sans aucun changement sur les optima `(d=9, nbar=14)` et `(d=19, nbar=15)`). Le code, le rapport JSON scellé, la documentation §7 et la tâche `w10_anb_estimator_secp256k1_counts` reproduisent fidèlement la formule exacte de `getting_started.ipynb` `Cell 7`.

---

## 5. Contrôles 5 & 6 — Audit Indépendant du Shard `Q3-10` (`12` Tâches CPU 2 Tours), AUROC Rationnel Exact de Déconfusion en Longueur et Rejeu `pytest`

### 5.1 Partitionnement déterministe `sha256 % 4`, rejeu de `36` sous-processus d'oracle et disjonction `difflib < 0,85`

1. **Routage `train` déterministe :** les `12` identifiants de [`wave10_alice_bob_sdk_examples_2turn_cpu.jsonl`](../solvers/quantumlm_loop/shards/wave10_alice_bob_sdk_examples_2turn_cpu.jsonl) tombent intégralement dans `int(sha256(task_id), 16) % 4 ∈ {2, 3}` (`6` tâches en compartiment `2`, `6` tâches en compartiment `3`, `0` collision avec `validation = 0` ou `test_ext = 1`).
2. **Rejeu indépendant des oracles (`36 / 36` sous-processus CPU isolés) :** sur `12` harnais d'assertion rédigés indépendamment à partir des spécifications mathématiques/SDK :
   - **`12 / 12` (`100 %`)** candidats négatifs réalistes Turn-1 (`rejected_turn1_code`) échouent de manière déterministe ;
   - **`12 / 12` (`100 %`)** réparations Turn-2 (`chosen_code`) réussissent ;
   - **`12 / 12` (`100 %`)** vues symétriques renommées (`symmetry_view_a_prime`, incluant la vérification `0` nœud `ast.Mult` sur `minsum_check_extrinsic_0mult`) réussissent.
3. **Audit indépendant de non-fuite `difflib.SequenceMatcher` (commentaires purgés & espaces normalisés) :**
   - Similarité max contre [`amendment_q1_tasks.json`](../solvers/quantumlm_loop/tasks/amendment_q1_tasks.json) (`64` tâches totales et `32` tâches retenues `validation + test_ext`) : **`0.5179 < 0.85`** (concordance exacte avec le reçu).
   - Similarité max contre [`ood_w5_tasks.json`](../solvers/quantumlm_loop/tasks/ood_w5_tasks.json) (`16` tâches OOD) : **`0.4081 < 0.85`** (exact).
   - Similarité max contre les shards Vagues 3 et 4 (`16` tâches) : **`0.3557 < 0.85`** (exact).
   - Similarité max contre les `8` ancres historiques retenues `HiveMind` : **`0.5144 < 0.85`** (exact).
   - Similarité interne max sur les `66` paires distinctes de la Vague 10 : **`0.4035 < 0.85`** (exact).

### 5.2 Déconfusion en longueur par noyau de Mann–Whitney rationnel exact $O(N_+ N_-)$ (`fractions.Fraction`)

Sur les $N_+ \times N_- = 12 \times 12 = 144$ paires `(chosen_code, rejected_turn1_code)`, notre calcul rationnel direct sans flottant donne :
- **`AUROC(len(code))` (brut et rogné) :** **`53 / 96 = 0.552083`** ($|0{,}552083 - 0{,}50| = \mathbf{0.052083 \le 0.08}$, concordance exacte à $10^{-6}$ avec `0.552083` dans le reçu scellé).
- **`AUROC(line_count)` :** **`25 / 48 = 0.520833`** sur lignes non vides (`19 / 36 = 0.527778` sur `splitlines()` complet, écart $\le 0{,}0278 \le 0{,}08$).
- **`AUROC(token_count)` :** **`19 / 36 = 0.527778`** ($|0{,}527778 - 0{,}50| = \mathbf{0.027778 \le 0.08}$).

### 5.3 Exécution `pytest` sous contraintes CPU strictes et synthèse du verdict

```text
CUDA_VISIBLE_DEVICES="" JAX_PLATFORMS="cpu" .../qc_venv/bin/python -m pytest -q \
  solvers/alice_bob_sdk_tutorials/test_hackathon_devoxx_anb_examples.py
..                                                                       [100%]
2 passed in 6.63s

CUDA_VISIBLE_DEVICES="" JAX_PLATFORMS="cpu" .../qc_venv/bin/python -m pytest -q \
  solvers/alice_bob_sdk_tutorials/test_alice_bob_sdk_tutorials.py \
  solvers/alice_bob_sdk_tutorials/test_remaining_felis_samples.py \
  solvers/alice_bob_sdk_tutorials/test_hackathon_devoxx_anb_examples.py
......                                                                   [100%]
6 passed in 27.70s

CUDA_VISIBLE_DEVICES="" JAX_PLATFORMS="cpu" .../qc_venv/bin/python -m pytest -q \
  solvers/quantumlm_loop/test_quantumlm_loop.py -k "test_wave10_sdk_examples_additive_shard_and_zero_leakage"
.                                                                        [100%]
1 passed, 9 deselected in 19.77s
```

| Contrôle d'audit | Périmètre vérifié | Métrique clé / Écart maximal observé | Statut |
|---|---|---|---|
| **1. Pré-enregistrement, `SHA-256` & Hygiène `Règle 5`** | Tag `prereg/qc2-P8` (`c46b5dd`, `+791 s` avant code), Vague 8 `1fc67040...` & Vague 9 `ae4be6f3...` intacts, Vague 10 `d3731753...`, shard `b7fbc1be...`, `lean/` intact (`0` octet), `0` terme proscrit | `4 / 4` empreintes `SHA-256` exactes, corruption 1 octet `NC-QC3-W10` détectée | **PASS** |
| **2. `T11` Impulsion $\pi$ sous Dérive & `NC-AB-TUT-09`** | Formule fermée $\mathrm{SU}(2)$ de Rabi sur `80` époques (`0` appel `Dynamiqs`) + `SciPy DOP853` labo sur `8` jalons | Moyenne figée `0.397429` (`6.77e-11`), médiane suivie `1.13e-5 <= 2e-3` (`1.16e-10`), gain **`22 958× >= 25×`**, `DOP853` `<= 1.01e-7` | **PASS** |
| **3. `T12` Chat 2-Modes `75D` & `NC-AB-TUT-10` (3e solveur SciPy pur)** | Superopérateur creux $5625 \times 5625$ via `scipy.sparse.linalg.expm_multiply` (`0` appel `Dynamiqs` / `QuTiP`) | Fidélité $|\mathcal{C}_2^+\rangle$ `0.999895 >= 0.96` (`1.73e-9`), TD `75D` **`2.32e-9 <= 1e-7`**, `NC-10` `0.6749` ($45^\circ$) vs `4.99e-5 < 0.25` ($90^\circ$), $\eta$ `225.27` $\to$ **`244.32`** (`8.46 % <= 12 %`, **`23.24× >= 5×`**) *(avec `OBS-W10-02`)* | **PASS** |
| **4. `T13` Devoxx `100` Cellules & `anb-estimator` `secp256k1`** | Recalcul Gouzien Éq. (3) sur `5 × 4 × 5` cellules + `secp256k1` ($n=256, w=18$) mono-régime vs minimax Dual-Scale | `100 / 100` cellules à `0.0` d'écart (`8` déc.), `4 / 4` coins vérifiés, `(2326, 417566265, 324359510)`, minimax **`7.80 % <= 16.65 %`** vs `100 %` mono-régime *(avec `OBS-W10-01`)* | **PASS** |
| **5 & 6. Shard `Q3-10` (`12` tâches) & Suites `pytest`** | `36 / 36` sous-processus d'oracle indépendants, `difflib < 0.85`, Mann–Whitney rationnel `Fraction`, `pytest` CPU | `12/12` rejets Turn-1, `12/12` Turn-2 & Vue A', `difflib <= 0.5179 < 0.85`, `AUROC(len) = 53/96 = 0.552083`, `pytest` **`2/2`**, **`6/6`** & **`1/1`** | **PASS** |

**Verdict global de l'auditeur indépendant `T1-Verifier` :** **`PASS (proposed tier N [Tier X] / B — awaiting H-TIER)`**
