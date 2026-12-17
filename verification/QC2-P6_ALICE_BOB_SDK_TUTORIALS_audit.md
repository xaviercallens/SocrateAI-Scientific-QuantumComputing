# Rapport d'Audit Indépendant `T1-Verifier` — Vague 8 (`QC2-P6` : `Q2-18` & `Q4-13` — Reproduction sur CPU et Recoupement Analytique / Superopérateur des 7 Tutoriels Classiques du SDK Ouvert Alice & Bob : `Felis` 7 Émulateurs Locaux + `PyMatching` + `Qiskit-Algorithms` + `Dynamiqs 0.3.7` CPU + Validateur QIR `Helium 18Q`)

- **Identifiant de pré-enregistrement :** [`prereg/QC2-P6.json`](../prereg/QC2-P6.json) (tag git `prereg/qc2-P6` sur le commit `f6b1a160331df74e686338cd8ca3cbbfdf3c9aae`, `2026-12-16 21:15:01 UTC`, epoch `1797455701`)
- **Branche auditée :** `wave8/alice-bob-sdk-classic-tutorials-baselines`
- **Rôle d'audit :** `T1-Verifier` (Règle 2 de [`AGENTS.md`](../AGENTS.md) : `Producteur ≠ Vérificateur`, lecture seule stricte sur `lean/`, `prereg/`, `solvers/` et `docs/` ; exécution `100 %` CPU avec `CUDA_VISIBLE_DEVICES=""` et `JAX_PLATFORMS="cpu"` ; `0` appel à `AliceBobRemoteProvider`)
- **Transparence d'exécution multi-agents (Règles 2 & 3) :** Cet audit indépendant a été exécuté dans une session de sous-agent isolée sans importer ni copier aucune fonction auxiliaire du code producteur. Toute promotion de tier demeure soumise à la porte humaine **`H-TIER`**.
- **Script indépendant de vérification (second et troisième chemins, exécuté dans `scratch/`) :**
  - `/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/699a246b-0081-4e91-a444-5e940da4e0c4/scratch/verify_wave8_independent.py` (résultats archivés dans `verify_wave8_independent_results.json`), combinant :
    1. interpolation triangulée directe de Delaunay (`scipy.interpolate.LinearNDInterpolator`) sur la table expérimentale brute `qiskit_alice_bob_provider/local/resources/lescanne_2020.json` (`16 × 25 = 400` points) et bootstrap paramétrique binomial (`120` tirages à `4 000` coups) pour `T1` ;
    2. calcul analytique exact des durées $R_Z(\theta) \propto \bar{n}^{-3/2}$ et composition de Fourier-Pauli par valeurs propres de $\langle X \rangle$ sur les `3` points isolés ($\theta = 12\pi$, `12 000` coups) ainsi que les `3 × 37 = 111` points d'oscillations de Ramsey amorties pour `T2` ;
    3. rejeu indépendant à graine fraîche (`seed = 918273645`, `5 000` coups stabilisateurs) du code à répétition multi-cycles sur `EMU:40Q:PHYSICAL_CATS` + `PyMatching 2.4.0` sous le seuil ($\kappa_1/\kappa_2 = 3 \times 10^{-4}$) et au-dessus du seuil ($\kappa_1/\kappa_2 = 5 \times 10^{-3}$, `NC-AB-TUT-01`) pour `T3` ;
    4. évolution matricielle exacte $8 \times 8$ $(D \cdot O_f)^k |+\rangle^{\otimes 3}$ en NumPy pur pour l'instance DIMACS 3-SAT à 5 clauses ($M=3, k=1 \implies 27/32$) et la cible unique $|111\rangle$ ($M=1, k=2 \implies 121/128$) pour `T4` ;
    5. trace partielle tensorielle $8 \times 8$ (`NC-AB-TUT-02`), comptage causal exact des `10 + 2 × 0,5 = 11,0` canaux logiques de Gouzien *et al.* (`arXiv:2302.06639`, Éq. 3) sur les `50` cellules du paysage $5 \times 5$ de téléportation dynamique (`T5`), et minimisation analytique $\bar{n}^\star_{\mathrm{analytic}}(d)$ sur les `389` opérations (`740` canaux logiques planifiés) du test SWAP synthétisé par Solovay-Kitaev (`T6`, `NC-AB-TUT-03`) ;
    6. troisième chemin indépendant par exponentielle matricielle exacte `scipy.linalg.expm(4.0 * L_super)` du superopérateur de Lindblad $576 \times 576$ ($N_a = 24$, sans recourir à `QuTiP` ni à `Dynamiqs` pour la référence) confronté directement à `Dynamiqs 0.3.7` CPU (`complex128`), complété par la vérification topologique et QIR sur `EMU:18Q:HELIUM_NOISELESS` (`T7`, `NC-AB-TUT-04`, `NC-AB-TUT-05`).
- **Verdict final :** **`PASS (proposed tier N [Tier X] / B — awaiting H-TIER)`**

---

## 1. Contrôle 1 — Pré-enregistrement, Immuabilité Amont, Intégrité `SHA-256`, Suite `pytest` et Conformité Lexicale (Règles 1, 2, 5 & 9)

| Sous-contrôle | Vérification exécutée | Résultat observé | Statut |
|---|---|---|---|
| **Antériorité Git `prereg/qc2-P6`** | `git show f6b1a16 --stat`, `git show-ref --tags`, `stat -c "%Y"` | Le tag `prereg/qc2-P6` pointe sur `f6b1a160331df74e686338cd8ca3cbbfdf3c9aae` (`2026-12-16 21:15:01 UTC`, epoch **`1797455701`**), qui scelle uniquement [`prereg/QC2-P6.json`](../prereg/QC2-P6.json) (`43` lignes). Tous les fichiers de [`solvers/alice_bob_sdk_tutorials/`](../solvers/alice_bob_sdk_tutorials/) et [`docs/ALICE_BOB_SDK_TUTORIALS_BASELINES.md`](../docs/ALICE_BOB_SDK_TUTORIALS_BASELINES.md) portent un horodatage strictement postérieur (`1797455925` à `1797458656`). | **PASS** |
| **Immuabilité de `lean/` et des rapports scellés antérieurs** | `git diff 098d617 -- lean/` et `git diff 098d617 -- ':(glob)**/out_*.json' ':(glob)**/felis_40cat_gudhi_results.json'` | **`0` octet** modifié dans `lean/` et **`0` octet** modifié dans l'ensemble des rapports JSON scellés des Vagues 1 à 7. | **PASS** |
| **Intégrité cryptographique `SHA-256`** | Recalcul canonique (`sort_keys=True, separators=(",", ":")` hors `sha256_payload`) sur [`out_alice_bob_sdk_tutorials_baselines.json`](../solvers/alice_bob_sdk_tutorials/out_alice_bob_sdk_tutorials_baselines.json) | Empreinte recalculée : **`1fc67040a9b16d249918887a374f1b0aa8be312463b079cb4855cb645066e998`** (concordance exacte bit-à-bit). | **PASS** |
| **Isolation CPU & absence d'appel QPU distant** | Analyse statique `ast.parse` sur `solvers/alice_bob_sdk_tutorials/*.py` + inspection des variables d'environnement | **`0` référence** à `AliceBobRemoteProvider` dans l'arbre syntaxique ; `CUDA_VISIBLE_DEVICES=""` et `JAX_PLATFORMS="cpu"` imposés avant tout import JAX/Dynamiqs. | **PASS** |
| **Balayage lexical des tournures proscrites (`AGENTS.md` §2)** | Scan automatisé insensible à la casse sur [`prereg/QC2-P6.json`](../prereg/QC2-P6.json), [`docs/ALICE_BOB_SDK_TUTORIALS_BASELINES.md`](../docs/ALICE_BOB_SDK_TUTORIALS_BASELINES.md) et les 3 fichiers de [`solvers/alice_bob_sdk_tutorials/`](../solvers/alice_bob_sdk_tutorials/) (`5` fichiers) | **`0` occurrence** détectée sur l'ensemble des `5` fichiers audités (ainsi que `0` occurrence sur le présent rapport d'audit). | **PASS** |
| **Rejeu indépendant `pytest`** | `CUDA_VISIBLE_DEVICES="" JAX_PLATFORMS="cpu" .../qc_venv/bin/python -m pytest -q solvers/alice_bob_sdk_tutorials/test_alice_bob_sdk_tutorials.py` | **`2 passed in 21.88s`** (`exit code 0`). | **PASS** |

---

## 2. Contrôle 2 — Vérification Analytique par Second Chemin Indépendant des Tutoriels Physiques et Logiques `Felis` (`T1`–`T6` & `NC-01`..`NC-03`)

### 2.1 Tutoriel `T1` (`EMU:1Q:LESCANNE_2020`, `arXiv:1907.11729`) — Lecture directe de `lescanne_2020.json`

Notre script parse directement `qiskit_alice_bob_provider/local/resources/lescanne_2020.json` (`400` points d'interpolation `delay` sur `16` valeurs de $\bar{n} \in [0{,}8 ; 7{,}1]$ et `25` durées $t \in [7{,}94\text{ ns} ; 1{,}259\text{ s}]$, erreurs de lecture asymétriques `mz = mx = [0.02, 0.06]`), reconstruit la triangulation standardisée de Delaunay à $\alpha = \sqrt{\bar{n}}$ et ajuste par moindres carrés non linéaires (`scipy.optimize.least_squares`) les probabilités exactes sans bruit d'échantillonnage sur les grilles de `10` délais, complétées par l'écart-type bootstrap $\sigma_{\mathrm{MC}}$ à `4 000` coups :

| $\bar{n}$ | $T_{\mathrm{bf}}^{\mathrm{GT}}$ exact (`µs`) | $T_{\mathrm{bf}}^{\mathrm{scellé}}$ `4k` coups (`µs`) | Écart rel. $T_{\mathrm{bf}}$ | Score $z$ ($T_{\mathrm{bf}}$) | $T_{\mathrm{pf}}^{\mathrm{GT}}$ exact (`µs`) | $T_{\mathrm{pf}}^{\mathrm{scellé}}$ `4k` coups (`µs`) | Score $z$ ($T_{\mathrm{pf}}$) | $\Gamma_{\mathrm{pf}}^{\mathrm{GT}} = 0{,}5/T_{\mathrm{pf}}$ (`MHz`) | $\Gamma_{\mathrm{pf}}^{\mathrm{scellé}}$ (`MHz`) |
|---|---|---|---|---|---|---|---|---|---|
| `1` | `35.1980` | `35.3574` | `0,45 %` | `+0.073` | `2.79857` | `2.86691` | `+0.604` | `0.17866` | `0.17440` |
| `2` | `140.2772` | `136.0868` | `2,99 %` | `-0.713` | `1.54553` | `1.54768` | `+0.036` | `0.32351` | `0.32306` |
| `3` | `429.3471` | `444.1821` | `3,46 %` | `+0.820` | `1.08257` | `1.06991` | `-0.323` | `0.46186` | `0.46733` |
| `4` | `749.3404` | `743.2478` | `0,81 %` | `-0.183` | `0.82326` | `0.79074` | `-0.971` | `0.60734` | `0.63232` |
| `5` | `959.0853` | `1011.4695` | `5,46 %` | `+1.230` | `0.66881` | `0.65089` | `-0.676` | `0.74760` | `0.76817` |
| `6` | `1071.3821` | `1110.1897` | `3,62 %` | `+0.867` | `0.56599` | `0.53286` | `-1.612` | `0.88341` | `0.93833` |
| `7` | `1159.7916` | `1184.4765` | `2,13 %` | `+0.516` | `0.48757` | `0.52530` | `+2.136` | `1.02549` | `0.95184` |

- **Métriques globales vérifiées :**
  - Ratio pré-saturation $T_{\mathrm{bf}}(3)/T_{\mathrm{bf}}(1)$ : vérité terrain **`12.1981 >= 10.0`** vs scellé **`12.5627`** (écart relatif `2,99 % <= 5 %`).
  - Plateau de saturation expérimental $\bar{n} \in \{5, 6, 7\}$ : vérité terrain **`1063.42 µs`** (`[959.1, 1071.4, 1159.8] µs`) vs scellé **`1102.045 µs`** (écart relatif `3,63 % <= 5 %`, intégralement dans `[600, 1500] µs`).
  - Taux linéaire de phase-flip $0{,}5/T_{\mathrm{pf}}$ : pente vérité terrain **`0.14093 MHz/photon`** ($R^2 = 0{,}999936$) vs pente scellée **`0.13799 MHz/photon`** ($R^2 = 0{,}982622 \ge 0{,}98$, écart relatif sur la pente **`2,085 % <= 5 %`**), et tous les `14` ajustements individuels à `4 000` coups vérifient $|z| \le 2{,}136\sigma \le 3{,}5\sigma$.

### 2.2 Tutoriel `T2` (`PhysicalCatProcessor`) — Loi d'échelle exacte $\bar{n}^{-3/2}$ et composition de Fourier-Pauli

D'après `qiskit_alice_bob_provider/processor/physical_cat.py` (lignes 235–254), $t_{R_Z}(\theta, \bar{n}) = \frac{|\theta|}{4 \bar{n}^{3/2}\sqrt{\kappa_1 \kappa_2}}$ et le multiplicateur spectral de Fourier-Pauli sur $\langle X \rangle$ pour `initialize('+') -> rz(theta) -> measure_x` vaut $\lambda_X(\theta) = \left(1 - 2\bar{n}\frac{\kappa_1}{\kappa_2}\right)^2 \exp\!\left(-\frac{|\theta|}{\sqrt{\bar{n}}}\sqrt{\frac{\kappa_1}{\kappa_2}}\right) \cos\theta$ :

| $\bar{n}$ | Durée analytique $R_Z(12\pi)$ à $\kappa_1/\kappa_2=10^{-2}$ (`µs`) | Durée planifiée `dt=1 ns` (`µs`) | $P(|-\rangle)$ Fourier-Pauli exact ($12\pi$, $10^{-4}$) | $P(|-\rangle)$ empirique scellé (`12 000` coups) | Score $z$ ($12\pi$) | $\max_{\theta \in [0,12\pi]} |z(\theta)|$ (`37` angles, $10^{-2}$) |
|---|---|---|---|---|---|---|
| `9` | `349.06585039886585` | `349.066` | `0.06063032` | `0.058667` | **`-0.9012`** | `2.3788 <= 3.5` |
| `16` | `147.26215563702155` | `147.262` | `0.04787890` | `0.046417` | **`-0.7501`** | `2.0157 <= 3.5` |
| `25` | `75.39822368615503` | `75.398` | `0.04093822` | `0.040417` | **`-0.2882`** | `2.0714 <= 3.5` |

- Ratio exact des durées $t(9)/t(25)$ : **`4.62962962962963 = 125/27 = (25/9)^{3/2}`** (écart `< 1e-14` sur le modèle continu ; ratio après quantification matérielle à `1 ns` : `4.629645`, écart relatif `0,00033 % << 1 %`).

### 2.3 Tutoriel `T3` & Contrôle Négatif `NC-AB-TUT-01` — Rejeu indépendant à graine fraîche (`seed = 918273645`)

Un constructeur de circuit stabilisateur et un décodeur `PyMatching 2.4.0` écrits de zéro ont été exécutés sur `EMU:40Q:PHYSICAL_CATS` ($\bar{n} = 16, \kappa_1 = 100\text{ Hz}$, `5 000` coups, `seed = 918273645`) pour $d = 3$ (`5` chats physiques, `3` cycles) contre $d = 7$ (`13` chats physiques, `7` cycles) :

| Régime physique ($\bar{n} = 16$) | $\kappa_1 / \kappa_2$ | `LER(d=3)` graine fraîche (`918273645`) | `LER(d=7)` graine fraîche (`918273645`) | Valeurs scellées (`d=3` / `d=7` / `d=9`) | Verdict |
|---|---|---|---|---|---|
| **Sous le seuil (`H3`)** | `3.0e-4` | **`0.023400`** | **`0.002000`** (`11,7×` plus bas) | `0.023667` / `0.002167` / `0.000000` | **`LER(7) < LER(3)` (PASS)** |
| **Au-dessus du seuil (`NC-AB-TUT-01`)** | `5.0e-3` | **`0.432800`** | **`0.491200`** (inversion) | `0.440000` / `0.500167` / `0.496667` | **`LER(7) > LER(3)` (PASS)** |

### 2.4 Tutoriel `T4` (`Grover` & `3-SAT`) — Évolution matricielle $8 \times 8$ exacte

L'évaluation exhaustive de la formule CNF DIMACS à 5 clauses `(-x1 v -x2 v -x3) ^ (x1 v -x2 v x3) ^ (x1 v x2 v -x3) ^ (x1 v -x2 v -x3) ^ (-x1 v x2 v x3)` identifie exactement les $M = 3$ états satisfaisants `{"000", "011", "101"}`. L'application directe en NumPy de l'opérateur $8 \times 8$ $(D \cdot O_f)^k |+\rangle^{\otimes 3}$ confirme :

| Instance Grover | Probabilité matricielle exacte | `LOGICAL_NOISELESS` (`8k` coups) | `LOGICAL_TARGET` (`d=15, n=19`) | `LOGICAL_EARLY` (`d=13, n=7`) | `DEGRADED` (`d=5, n=4`) | Hiérarchie & Écart |
|---|---|---|---|---|---|---|
| **DIMACS 5-clauses 3-SAT** ($M=3, k=1$) | **`27/32 = 0.84375`** | `0.84613` ($+0{,}59\sigma$) | `0.83762` | `0.80388` | `0.64787` | `NOISELESS > TARGET > EARLY > DEGRADED` |
| **Cible unique `|111>`** ($M=1, k=2$) | **`121/128 = 0.9453125`** | `0.94312` ($-0{,}86\sigma$) | `0.94625` ($+0{,}37\sigma$) | `0.90725` | `0.69275` | `|NOISELESS - 121/128| = 0.00219 <= 0.02` ; `TARGET >= 0.90` |

- *Note statistique mineure non bloquante (`OBS-W8-01`) :* À `d = 15, nbar = 19, kappa_1/kappa_2 = 1e-5` (`EMU:40Q:LOGICAL_TARGET`), l'erreur logique analytique par cycle de `LogicalCatProcessor` vaut $\approx 1{,}1 \times 10^{-14}$, rendant `LOGICAL_TARGET` physiquement indiscernable de `LOGICAL_NOISELESS` à `8 000` coups ($\sigma = 0{,}00254$). Sur `|111>`, la fluctuation binomiale normale place `LOGICAL_TARGET` à `0.94625` ($+0{,}37\sigma$) contre `0.94312` ($-0{,}86\sigma$) pour `LOGICAL_NOISELESS` (écart relatif de tirage `0,87 sigma_Delta`), tandis que la décroissance stricte `TARGET > EARLY > DEGRADED` est vérifiée à plus de `15 sigma` sur les deux instances.

### 2.5 Tutoriels `T5` & `T6` (`LogicalCatProcessor` `arXiv:2302.06639`, Paysages 2D `(d, nbar)`, `NC-02` & `NC-03`)

1. **Téléportation dynamique (`T5`) et `NC-AB-TUT-02` :**
   - **Preuve matricielle de `NC-AB-TUT-02` :** la trace partielle exacte $\rho_{q_2} = \mathrm{Tr}_{q_0, q_1}(U_{\mathrm{ent}} (|\psi\rangle\langle\psi| \otimes |+\rangle\langle +| \otimes |0\rangle\langle 0|) U_{\mathrm{ent}}^\dagger)$ vaut exactement $\frac{1}{2} I_2$, soit une fidélité théorique **`0.500000000000`** sur chacun des 4 états cardinaux `{|0>, |1>, |+>, |->}` (valeurs scellées `{0.500, 0.494, 0.488, 0.500}`, toutes à $|z| \le 1{,}52\sigma$).
   - **Propagation causale exacte sur les `50` cellules du paysage $5 \times 5$ ($\kappa_1/\kappa_2 = 10^{-3}$, `5 000` coups/cellule) :** l'inspection de `LocalNoisePass` et `_AddMeasureMarkerPass` montre que l'erreur bit-flip sur $|0\rangle$ et l'erreur phase-flip sur $|+\rangle$ traversent exactement **`10` canaux logiques déterministes + `2` branches conditionnelles `if_else` exécutées avec probabilité $1/2$** (`11,0` canaux effectifs par dualité $X/Z$), donnant $P_{\mathrm{err}} = \frac{1}{2}\left[1 - (1 - p)^2 (1 - 2p)^{10}\right]$. Sur l'intégralité des **`50` cellules** (`25` bit-flip + `25` phase-flip), l'écart maximal observé est **`max |z| = 2.0082 <= 3.5`** :

| Distance $d$ ($\bar{n} = 4, \kappa_1/\kappa_2 = 10^{-3}$) | Bit-Flip Analytique (`11,0` canaux) | Bit-Flip Empirique Scellé | Score $z$ (BF) | Phase-Flip Analytique (`11,0` canaux) | Phase-Flip Empirique Scellé | Score $z$ (PF) |
|---|---|---|---|---|---|---|
| `3` | `0.02166` | `0.02460` | `+1.430` | `0.10560` | `0.10680` | `+0.277` |
| `5` | `0.06859` | `0.06320` | `-1.509` | `0.04768` | `0.05180` | `+1.366` |
| `7` | `0.13319` | `0.13160` | `-0.331` | `0.01747` | `0.01680` | `-0.361` |
| `9` | `0.20593` | `0.20280` | `-0.547` | `0.00576` | `0.00460` | `-1.084` |
| `11` | `0.27767` | `0.28400` | `+0.999` | `0.00179` | `0.00120` | `-0.989` |

2. **Test SWAP synthétisé par Solovay-Kitaev (`T6`), vallée Dual-Scale $\bar{n}^\star(d)$ et `NC-AB-TUT-03` :**
   - L'évaluation exacte par vecteur d'état (`Statevector`) du circuit SWAP synthétisé à **`389` opérations** (`170 h, 66 t, 66 tdg, 40 s, 40 sdg, 4 cx, 2 ccx, 1 measure`, soit **`397` canaux logiques de portes** et **`740` canaux logiques planifiés** en incluant les `5` préparations `p0` et les `338` cycles `delay` inter-fils) donne **`P(0) = 1.0000000000`** pour états égaux (scellé `1.0`) et **`P(0) = 0.5000000000`** pour états orthogonaux (`NC-AB-TUT-03`, scellé `0.5075` à `4 000` coups, $z = +0{,}95\sigma$).
   - Le minimiseur analytique exact $\bar{n}^\star_{\mathrm{analytic}}(d) = \arg\min_{\bar{n} \in \{4..16\}} P_{\mathrm{err},1}(d, \bar{n})$ à $\kappa_1/\kappa_2 = 10^{-4}$ reproduit la translation monotone de la vallée Dual-Scale en U :

| Distance $d$ | $\bar{n}^\star_{\mathrm{analytic}}(d)$ | Probabilité analytique de faute circuit $1 - P_I^{740}$ à $\bar{n}^\star$ | Estimateur dépolarisé $\frac{1}{2}(1 - P_I^{740})$ à $\bar{n}^\star$ | $\bar{n}^\star_{\mathrm{empirique}}(d)$ scellé (`2 000` coups) | Erreur empirique minimale scellée |
|---|---|---|---|---|---|
| `3` | **`6`** | `0.171066` | `0.085533` | **`6`** | `0.0615` |
| `5` | **`8`** | `0.021591` | `0.010795` | **`8`** | `0.0080` |
| `7` | **`10`** | `0.002857` | `0.001429` | **`10`** | `0.0005` |
| `9` | **`10`** | `0.000310` | `0.000155` | **`10`** | `0.0000` |
| `11` | **`12`** | `0.000038` | `0.000019` | **`10`** *(plancher `0/2000` atteint dès $\bar{n}=10$)* | `0.0000` |
| `13` | **`14`** | `0.000007` | `0.000003` | **`10`** *(plancher `0/2000` sur $\bar{n} \in \{10..16\}$)* | `0.0000` |

- La croissance $\bar{n}^\star(13) > \bar{n}^\star(3)$ est confirmée à la fois analytiquement (`14 > 6`) et empiriquement (`10 > 6`). Pour $d \ge 9$ et $\bar{n} \ge 10$, la probabilité analytique de faute sur l'ensemble des `740` canaux tombe sous `3,1e-4` (`< 0,62` événement attendu sur `2 000` tirs), ce qui explique exactement l'apparition d'ex-aequo à `0/2000 = 0.0` à partir de $\bar{n} = 10$.

---

## 3. Contrôle 3 — Vérification par Troisième Chemin Superopérateur `scipy.linalg.expm` (`576 × 576`) de `T7` (`Dynamiqs 0.3.7` CPU & Validateur QIR `Helium 18Q`)

### 3.1 Exponentielle matricielle directe $\exp(t \mathcal{L})$ sans `QuTiP` ni `Dynamiqs`

Sur l'espace de Fock tronqué à $N_a = 24$ ($\alpha = 2{,}0, \kappa_2 = 1{,}0, \kappa_1 = 0{,}02$), notre script construit de zéro en NumPy pur le superopérateur de Lindblad vectorisé colonne-majeur $\mathcal{L} \in \mathbb{C}^{576 \times 576}$ (résidu d'action de Frobenius face au dissipateur matriciel direct : **`9.562e-15`**), évalue `scipy.linalg.expm(4.0 * L_super)` et compare directement les états finaux à `Dynamiqs 0.3.7` CPU (`complex128`, `Tsit5(rtol=1e-8, atol=1e-9)`) par distance de trace aux valeurs singulières (`0.5 * sum(svd)`) :

| Expérience `T7` ($N_a = 24, \alpha = 2{,}0, t = 4/\kappa_2$) | Valeur `expm(4 * L_super)` (Chemin 3) | Valeur `Dynamiqs 0.3.7` CPU / Scellée | Distance de trace `expm` vs `Dynamiqs` ($\le 10^{-5}$) | Distance de trace scellée `Dynamiqs` vs `QuTiP` |
|---|---|---|---|---|
| **Pompage pair** $|0\rangle\langle 0| \to |\mathcal{C}_\alpha^+\rangle\langle\mathcal{C}_\alpha^+|$ ($\kappa_1 = 0$) | Fidélité **`0.9999998722`**, Parité **`+1.0`** | Fidélité **`0.99999987`**, Parité **`+1.0`** | **`2.708e-10`** | `7.263e-10` |
| **Pompage impair `NC-AB-TUT-04a`** $|1\rangle\langle 1| \to |\mathcal{C}_\alpha^-\rangle\langle\mathcal{C}_\alpha^-|$ | Fidélité **`0.9999999997`**, Parité **`-1.0`**, Recouvrement pair **`0.0`** | Fidélité **`1.0`**, Recouvrement pair **`0.0`** | **`2.171e-08`** | — |
| **Stabilisation avec perte 1-photon `NC-AB-TUT-04b`** ($\kappa_1/\kappa_2 = 0{,}02$) | Pop. variété chat **`0.99999144`**, Parité finale **`0.528506`** | Pop. variété chat **`0.999991`**, Parité finale **`0.528506`** | **`9.465e-09`** | `1.067e-08` |

- Sur les `9` instants archivés $t \in \{0{,}0 ; 0{,}5 ; \dots ; 4{,}0\}$ de la courbe de déclin de parité $\langle (-1)^{a^\dagger a}\rangle(t)$, l'écart uniforme maximal entre $\exp(t \mathcal{L}_{\mathrm{loss}})$ et les valeurs scellées vaut **`4.602e-07`** (coïncidence exacte sur les 6 décimales publiées `[1.0, 0.923314, 0.852563, 0.787239, 0.726924, 0.671235, 0.619816, 0.572341, 0.528506]`).

### 3.2 Validation QIR indépendante sur `EMU:18Q:HELIUM_NOISELESS` (`NC-AB-TUT-05`)

L'inspection de `qiskit_alice_bob_provider/validation/targets/helium.json` montre que la cible matérielle `Helium` 18 qubits forme un anneau biparti orienté où seuls les qubits pairs `{0, 2, ..., 16}` peuvent contrôler une porte `cnot` vers leurs voisins impairs (`[0, 1]`, `[0, 17]`, `[2, 1]`, `[2, 3]`, etc.) :
- **Préparation préservant le biais (`Bell-2Q` sur `[0 -> 1]` et `GHZ-3` en éventail sur `[0 -> 1, 0 -> 17]`) :** compilation QIR valide avec **`0` alerte Q-gate**, corrélations exactes `P(00) + P(11) = 1.0` et `P(000) + P(111) = 1.0`. (Notons qu'enchaîner `cx(0, 1); cx(1, 2)` à contre-sens de l'orientation bipartie force le transpileur à insérer des portes brisant le biais et déclenche légitimement l'alerte de Felis, confirmant que le détecteur opère réellement sur le circuit transpilé.)
- **`NC-AB-TUT-05a` (Alerte de brisure de biais sur `sx`) :** l'insertion de `qc.sx(0)` émet explicitement le `UserWarning` : `"The transpiled circuit holds 1 Q gate (sx). A Q gate breaks the noise bias of a cat qubit."`
- **`NC-AB-TUT-05b` (Refus QIR strict sur instruction non transpilée `swap`) :** l'appel direct `helium.run(qc_swap)` lève `ProgramRefusedError` (`"The operation __quantum__qis__swap__body is not allowed on this target."`).

---

## 4. Synthèse et Verdict `T1-Verifier`

| Contrôle d'audit | Périmètre vérifié | Écart maximal / Métrique clé | Statut |
|---|---|---|---|
| **Contrôle 1** | Antériorité Git `f6b1a16` (`tag: prereg/qc2-P6`), `0` octet modifié sur `lean/` et reçus Vagues 1–7, `SHA-256`, `0` appel `AliceBobRemoteProvider`, `0` terme proscrit (`5` fichiers), `pytest` (`2/2`) | `SHA-256` exact (`1fc67040...6e998`), `0` occurrence interdite | **PASS** |
| **Contrôle 2 (`T1`–`T6`, `NC-01..03`)** | Interpolation directe `lescanne_2020.json` (`T1`), Fourier-Pauli & ratio `125/27` (`T2`), rejeu graine fraîche `918273645` `PyMatching` (`T3`, `NC-01`), matrices Grover $8\times 8$ (`T4`), `50` cellules analytiques téléportation (`T5`, `NC-02`) & vallée Dual-Scale `389` ops Solovay-Kitaev (`T6`, `NC-03`) | Pente $\Gamma_{\mathrm{pf}}$ à `2,09 %` (`<= 5 %`), ratio durée `< 1e-14`, tous scores $|z| \le 2{,}38 \le 3{,}5$ *(avec `OBS-W8-01`)* | **PASS** |
| **Contrôle 3 (`T7`, `NC-04..05`)** | Superopérateur exact $576 \times 576$ `scipy.linalg.expm(4 * L)` vs `Dynamiqs 0.3.7` CPU (`complex128`) + topologie bipartie & refus QIR `EMU:18Q:HELIUM_NOISELESS` | Distance de trace `2.71e-10` à `2.17e-08` (`<< 1e-5`), parité `4.60e-7`, QIR `NC-05` conforme | **PASS** |

**Verdict global de l'auditeur indépendant `T1-Verifier` :** **`PASS (proposed tier N [Tier X] / B — awaiting H-TIER)`**
