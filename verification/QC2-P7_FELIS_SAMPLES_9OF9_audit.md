# Rapport d'Audit Indépendant `T1-Verifier` — Vague 9 (`QC2-P7` / `Q2-19` : Couverture Complète `9 / 9` de `Alice-Bob-SW/felis/samples` sur CPU — Contraste de Biais `T8`, Caractérisation `Boson 4` à 5 Protocoles `T9` & Factorisation Logique de Shor `N = 15` sous `Qrisp` `T10`)

- **Identifiant de pré-enregistrement :** [`prereg/QC2-P7.json`](../prereg/QC2-P7.json) (tag git `prereg/qc2-P7` sur le commit `8e8d4c4cd51bf1f41b0fbd1c3a92908acc93a3a3`, `2026-12-16 23:00:53 UTC`, epoch `1797462053`)
- **Branche auditée :** `wave9/felis-samples-complete-9of9-boson4-qrisp-shor`
- **Rôle d'audit :** `T1-Verifier` (Règle 2 de [`AGENTS.md`](../AGENTS.md) : `Producteur ≠ Vérificateur`, lecture seule stricte sur `solvers/`, `prereg/`, `lean/`, `docs/` et `scripts/` ; exécution `100 %` CPU avec `CUDA_VISIBLE_DEVICES=""` et `JAX_PLATFORMS="cpu"` ; `0` appel à `AliceBobRemoteProvider` ; `0` écriture externe GitHub)
- **Transparence d'exécution multi-agents (Règles 2 & 3) :** Cet audit indépendant a été exécuté dans une session isolée de sous-agent sans importer ni copier aucune fonction auxiliaire du code producteur [`run_remaining_felis_samples.py`](../solvers/alice_bob_sdk_tutorials/run_remaining_felis_samples.py). Toute promotion de tier demeure soumise à la porte humaine **`H-TIER`**.
- **Script indépendant de vérification (second et troisième chemins, exécuté dans `scratch/`) :**
  - `/home/antigravity/.gemini/jetski/brain/61a322f190787a7ed74b3356ad824354/scratch/verify_wave9_independent.py` (archive JSON : `verify_wave9_independent_results.json`), combinant :
    1. vérification cryptographique canonique `SHA-256` de l'artefact Vague 8 intact (`1fc67040...`), de l'artefact Vague 9 (`ae4be6f3...`) et du circuit OpenQASM 2 `Qrisp` (`0949c941...`), recoupement 1-pour-1 en lecture seule via `gh api` contre l'arbre `main` officiel `Alice-Bob-SW/felis`, analyse `ast.parse` et balayage lexical automatisé ;
    2. interpolation triangulée directe de Delaunay (`scipy.interpolate.LinearNDInterpolator`) sur `qiskit_alice_bob_provider/local/resources/lescanne_2020.json` (`400` points `delay` + matrice de confusion asymétrique `[0.02, 0.06]`) et résolution matricielle de la chaîne de Markov de Pauli à 4 états couplée à l'évolution de Kraus $2 \times 2$ de `H - Idle(2 µs) - H` (`T8`, `NC-AB-TUT-06`) ;
    3. dérivation analytique de premier principe des équations différentielles de Pauli $dp/dt = Qp$ sur $\{I, X, Y, Z\}$ ($\kappa_1 = 2 \cdot 3{,}14 \cdot 2260\text{ Hz}$, $\kappa_2 = 2 \cdot 3{,}14 \cdot 250000\text{ Hz}$), contrôle des `91` points bruts archivés des protocoles `9C` (`51` points) et `9D` (`40` points), et inspection directe des graphes DAG Qiskit sous `optimization_level=0` vs `optimization_level=2` (`T9` protocoles `9A`–`9D`, `NC-AB-TUT-07`) ;
    4. **troisième solveur indépendant** par action d'exponentielle creuse `scipy.sparse.linalg.expm_multiply` sur le superopérateur de Liouville vectorisé $1024 \times 1024$ ($N_a = 32$, `9 728` entrées non nulles, sans appeler ni `Dynamiqs` ni `QuTiP`) pour l'impulsion $Z(\pi)$ non-adiabatique à deux photons du protocole `9E` ;
    5. arithmétique modulaire directe sur $(\mathbb{Z}/15\mathbb{Z})^\times$, décomposition spectrale complète du vecteur d'état conjoint à `13` qubits (`8 192` amplitudes complexes) et trace partielle sur `qrisp_shor_n15_a2.qasm`, audit de la synthèse de Solovay–Kitaev de degré 2 (`OBS-W9-01`), recalcul indépendant des taux d'erreur logiques de Gouzien *et al.* (`arXiv:2302.06639`, Éq. 3) face à $1 - 2^{-1/V}$, et post-traitement par fractions continues via `fractions.Fraction` (`T10`, `NC-AB-TUT-08`).
- **Verdict final :** **`PASS (proposed tier N [Tier X] / B — awaiting H-TIER)`**

---

## 1. Contrôle 1 — Pré-enregistrement, Hygiène Additive sans Réécriture (`Règle 5`), Intégrité `SHA-256`, Matrice `9 / 9` `Alice-Bob-SW/felis` et Conformité Lexicale

| Sous-contrôle | Vérification indépendante exécutée | Résultat observé | Statut |
|---|---|---|---|
| **Antériorité Git `prereg/qc2-P7` (Règle 5)** | `git show 8e8d4c4 --stat --format="%H %ct %ci"` et `stat -c "%Y %n"` | Le tag `prereg/qc2-P7` pointe sur `8e8d4c4cd51bf1f41b0fbd1c3a92908acc93a3a3` (`2026-12-16 23:00:53 UTC`, epoch **`1797462053`**), qui scelle exclusivement [`prereg/QC2-P7.json`](../prereg/QC2-P7.json) (`36` lignes). Tous les fichiers de code et de sortie Vague 9 portent un horodatage système strictement postérieur (`1797462422` à `1797462779`). | **PASS** |
| **Immuabilité de `lean/`, `prereg/` et des artefacts scellés Vagues 1–8** | `git diff wave8/alice-bob-sdk-classic-tutorials-baselines -- lean/`, `git diff 8e8d4c4 -- prereg/`, `git diff wave8/... -- ':(glob)**/out_*.json'` | **`0` octet** modifié dans `lean/`, **`0` octet** modifié dans `prereg/` après `8e8d4c4`, et **`0` octet** modifié dans tous les rapports JSON scellés des Vagues 1 à 8. | **PASS** |
| **Intégrité canonique `SHA-256` Vague 8 (`Rule 5`)** | Recalcul canonique (`sort_keys=True, separators=(",", ":")` hors `sha256_payload`) sur [`out_alice_bob_sdk_tutorials_baselines.json`](../solvers/alice_bob_sdk_tutorials/out_alice_bob_sdk_tutorials_baselines.json) | Empreinte recalculée : **`1fc67040a9b16d249918887a374f1b0aa8be312463b079cb4855cb645066e998`** (concordance bit-à-bit exacte). | **PASS** |
| **Intégrité canonique `SHA-256` Vague 9 & QASM2** | Recalcul canonique sur [`out_felis_samples_9of9_completion.json`](../solvers/alice_bob_sdk_tutorials/out_felis_samples_9of9_completion.json) et SHA-256 brut sur [`qrisp_shor_n15_a2.qasm`](../solvers/alice_bob_sdk_tutorials/qrisp_shor_n15_a2.qasm) (`39 978` octets, `1 007` lignes) | Rapport Vague 9 : **`ae4be6f36c59938db619390e2852127aa7ee9d39cae38f0cb0c7c4f8da658a12`** (exact). QASM2 `Qrisp` : **`0949c94155f9b8eb3a8ea60990822b6e5e3120d3efad2322173f1de96249a95d`** (exact). | **PASS** |
| **Recoupement 1-pour-1 contre `Alice-Bob-SW/felis` (`gh api` lecture seule)** | `gh api "repos/Alice-Bob-SW/felis/git/trees/main?recursive=1"` filtré sur `samples/**/*.ipynb` | L'arbre officiel `main` contient exactement **`9` notebooks `.ipynb`** sous `samples/` ; la bijection 1-pour-1 avec `official_9_samples_matrix` (`6` dans `QC2-P6:T1..T6` + `3` dans `QC2-P7:T8..T10`) a une différence symétrique vide (`0` manquant, `0` surnuméraire). | **PASS** |
| **Isolation CPU & absence d'appel QPU distant** | Analyse statique `ast.parse` sur `solvers/alice_bob_sdk_tutorials/*.py` | **`0` référence** à `AliceBobRemoteProvider` dans l'arbre syntaxique ; `CUDA_VISIBLE_DEVICES=""` et `JAX_PLATFORMS="cpu"` imposés en tête de module avant tout import JAX/Dynamiqs. | **PASS** |
| **Balayage lexical des tournures proscrites (`AGENTS.md` §2)** | Scan insensible à la casse sur [`prereg/QC2-P7.json`](../prereg/QC2-P7.json), [`docs/ALICE_BOB_SDK_TUTORIALS_BASELINES.md`](../docs/ALICE_BOB_SDK_TUTORIALS_BASELINES.md), les scripts `.py`, les JSON scellés et le présent rapport | **`0` occurrence** détectée sur l'ensemble des fichiers audités et sur le présent rapport d'audit. | **PASS** |

---

## 2. Contrôle 2 — Vérification par Second Chemin Indépendant de `T8` (`samples/An introduction to cat qubits.ipynb` & `NC-AB-TUT-06`)

### 2.1 Interpolation de Delaunay directe sur `lescanne_2020.json` (`30 µs` bit-flip vs `0,1 µs` phase-flip)

Notre script charge directement le fichier brut `qiskit_alice_bob_provider/local/resources/lescanne_2020.json` sans instancier `AliceBobLocalProvider`, extrait les `400` points `(nbar, gate_duration_s)` de l'instruction `delay` ainsi que les erreurs de lecture asymétriques `mz = mx = [P(1|0) = 0.02, P(0|1) = 0.06]` (soit $P_{\mathrm{obs}}(1) = 0{,}02 + 0{,}92\, q$), et évalue par triangulation standardisée `LinearNDInterpolator` les probabilités théoriques exactes face aux tirages scellés à `10 000` coups :

| $\bar{n}$ | $q_{\mathrm{bf}}^{\mathrm{pré}}$ (`30 µs`) | $P_{\mathrm{exact}}(|1\rangle)$ post-lecture | $P_{\mathrm{emp}}(|1\rangle)$ (`10k` coups) | Score $z$ (`30 µs` BF) | $q_{\mathrm{pf}}^{\mathrm{pré}}$ (`0,1 µs`) | $P_{\mathrm{exact}}(|-\rangle)$ post-lecture | $P_{\mathrm{emp}}(|-\rangle)$ (`10k` coups) | Score $z$ (`0,1 µs` PF) |
|---|---|---|---|---|---|---|---|---|
| `1` | `0.285909` | **`0.283036`** | `0.285100` | `+0.458` | `0.017436` | **`0.036041`** | `0.037100` | `+0.568` |
| `2` | `0.101374` | **`0.113264`** | `0.110000` | `-1.030` | `0.031137` | **`0.048646`** | `0.044100` | `-2.113` |
| `3` | `0.038534` | **`0.055451`** | `0.052900` | `-1.115` | `0.046410` | **`0.062697`** | `0.060700` | `-0.824` |
| `4` | `0.020906` | **`0.039233`** | `0.042200` | `+1.528` | `0.056450` | **`0.071934`** | `0.067400` | `-1.755` |

- **Suppression du bit-flip et croissance du phase-flip :** la décroissance stricte $P_1(1) > P_1(2) > P_1(3) > P_1(4)$ donne un facteur de suppression exact **`7.2142 >= 5.0`** (empirique scellé **`6.7559 >= 5.0`**), tandis que le phase-flip à `0,1 µs` croît strictement de `3,71 %` à `6,74 %` ; l'ensemble des `8` points vérifie **`max |z| = 2.1133 <= 3.5`**.
- **Cycle QEC `d = 3, r = 1` (`EMU:6Q:PHYSICAL_CATS`) et Bell logique (`EMU:15Q:LOGICAL_EARLY`) :** la probabilité d'absence d'erreur syndromique et données sur `5` chats physiques ($\bar{n}=16, \kappa_1/\kappa_2 = 10^{-4}$) vaut `0.92325` (`4 000` coups), et la paire de Bell logique sur `EMU:15Q:LOGICAL_EARLY` atteint **`P(00) + P(11) = 0.9997 >= 0.98`** avec $|P(00) - P(11)| = |0{,}5047 - 0{,}4950| = 0{,}0097 \le 0{,}03$ ($z = 0{,}97\sigma$).

### 2.2 Dérivation analytique et matricielle de `NC-AB-TUT-06` (`H - Idle(2 µs, nbar=4, k1=14192.8 Hz) - H`)

Sur le groupe de Klein $\{I, X, Y, Z\}$ muni des taux instantanés $r_X = r_Y = \frac{1}{2}\cdot 1{,}1 \times 10^{-3} \bar{n} \kappa_1 e^{-2\bar{n}}$ et $r_Z = \bar{n} \kappa_1$ à $\bar{n} = 4{,}0$, $\kappa_1 = 14\,192{,}8\text{ Hz}$ et $t = 2{,}0\,\mu\text{s}$, l'intégration directe $p(t) = \exp(t Q) e_I$ donne :
$$[p_I, p_X, p_Y, p_Z] = [0.89842657,\; 2.0949077\times 10^{-8},\; 2.0949077\times 10^{-8},\; 0.10157339].$$
Par conjugaison de Clifford $H X H = Z$, $H Z H = X$ et $H Y H = -Y$, le canal conjugué $\mathcal{E}_H(\rho) = H\,\mathcal{E}_{\mathrm{idle}}(H\rho H)\,H$ permute $p_X \leftrightarrow p_Z$ tout en laissant $p_Y$ invariant. La probabilité exacte de bit-flip $|0\rangle \to |1\rangle$ après `H - Idle(2 µs) - H` vaut donc identiquement :
$$P_{\mathrm{bf}}(H\text{-Idle-}H) = p_Z(t) + p_Y(t) = \frac{1}{2}\left(1 - e^{-2(r_Z + r_Y)t}\right) = \mathbf{0.1015734136},$$
valeur confirmée à `1.39e-17` près par évolution explicite de Kraus $2 \times 2$ sur $|0\rangle\langle 0|$ :
- **Concordance statistique (`20 000` coups) :** valeur empirique scellée **`0.101000`** contre **`0.1015734`** ($\sigma_{\mathrm{shot}} = 0{,}002136$, score **$z = -0.268\sigma$**).
- **Contraste face au chat préservant le biais :** sans SPAM, $P_{\mathrm{bf}}^{\mathrm{idle}}(2\,\mu\text{s}) = p_X + p_Y = 4{,}18981533 \times 10^{-8}$ (`0.0` coup observé sur `20 000` tirs) ; en incluant le SPAM complet en base $Z$ ($p_{\mathrm{prep0}} \oplus p_{\mathrm{idle,bf}} \oplus p_{M_z} = 0{,}00609683$, empirique `0.006400` à $z = +0{,}551\sigma$), le ratio de fuite phase $\to$ bit-flip atteint **`15.7812× >= 10.0`** (`16.6600×` analytique), et `transpile(..., b_phys)` rejette bien la porte `h` par `QiskitError` (`TranspilerError`).

---

## 3. Contrôle 3 — Vérification Analytique de Premier Principe de `T9` (`2 - Boson 4 tutorial.ipynb` Protocoles `9A`–`9D` & `NC-AB-TUT-07`)

Toutes les formules fermées ci-dessous sont dérivées directement des valeurs propres de la matrice génératrice de Pauli $Q$ ($\lambda_Z = -2(r_X + r_Y)$, $\lambda_X = -2(r_Z + r_Y)$) et de la composition XOR de canaux binaires indépendants ($\kappa_1 = 14\,192{,}8\text{ Hz}$, $\kappa_2 = 1\,570\,000{,}0\text{ Hz}$) :

| Protocole `T9` & Paramètre | Valeur analytique exacte (`T1-Verifier`) | Valeur ajustée / empirique (`T9`) | Écart relatif / Score $z$ | Critère d'audit | Statut |
|---|---|---|---|---|---|
| **`9A`** $T_Z(\bar{n}=4{,}0)$ (`s`) | `23.867399` | `23.743963 ± 0.240277` | **`0,517 %`** ($z = -0{,}514\sigma$) | `<= 1 %` (`<= 10 %` prereg) | **PASS** |
| **`9A`** $T_Z(\bar{n}=7{,}0)$ (`s`) | `5502.169218` | `5512.696412 ± 54.133853` | **`0,191 %`** ($z = +0{,}194\sigma$) | `<= 1 %` (`<= 10 %` prereg) | **PASS** |
| **`9A`** $T_Z(\bar{n}=10{,}0)$ (`s`) | `1553813.4426` | `1556322.5183 ± 15258.444` | **`0,161 %`** ($z = +0{,}164\sigma$) | `<= 1 %` (`<= 10 %` prereg) | **PASS** |
| **`9A`** Pente $\gamma_Z = \frac{1}{6}\ln\frac{T_Z(10)}{T_Z(4)} = 2 - \frac{\ln 2{,}5}{6}$ | **`1.847285`** | `1.848825` | **`0,083 %`** | $\gamma_Z \in [1{,}80 ; 2{,}15]$ | **PASS** |
| **`9B`** $\epsilon_Z^{\mathrm{SPAM}}(\bar{n}=4{,}0)$ (`320k` coups) | `0.00609679` | `0.00610000` | **$z = +0.023\sigma$** | $|z| \le 3{,}5\sigma$ | **PASS** |
| **`9B`** $\epsilon_Z^{\mathrm{SPAM}}(\bar{n}=5{,}5)$ (`320k` coups) | `0.00158052` | `0.00166875` | **$z = +1.256\sigma$** | $|z| \le 3{,}5\sigma$ | **PASS** |
| **`9B`** $\epsilon_Z^{\mathrm{SPAM}}(\bar{n}=7{,}0)$ (`320k` coups) | `0.00040973` | `0.00041250` | **$z = +0.077\sigma$** | $|z| \le 3{,}5\sigma$ | **PASS** |
| **`9B`** Pente $\gamma_{\mathrm{SPAM}}$ (`4.0..7.0`) | `0.900002` | `0.897936` | `0,230 %` | $\gamma_{\mathrm{SPAM}} \in [0{,}80 ; 1{,}05]$ | **PASS** |
| **`9C`** $T_X(\bar{n}) = \frac{1}{2\kappa_1 \bar{n}}$ (`4 / 7 / 10`, `µs`) | `8.8073 / 5.0327 / 3.5229` | `8.8555 / 4.9855 / 3.5663` | $|z| \in \{0{,}30 ; 0{,}46 ; 0{,}49\}\sigma$ | $|z| \le 3{,}5\sigma$ (`51` pts : $\max|z|=1{,}82$) | **PASS** |
| **`9C`** Résonateur $T_1 = 1/\kappa_1$ (`µs`) | **`70.458261`** | **`70.6073 ± 0.8454`** | **`0,212 %`** ($z = +0{,}176\sigma$) | `<= 1 %` (`<= 5 %` prereg) | **PASS** |
| **`9C`** $\epsilon_X^{\mathrm{SPAM}}(\bar{n}) = 2p(1-p)$ (`4 / 7 / 10`) | `0.069705 / 0.118551 / 0.164456` | `0.072383 / 0.116991 / 0.163676` | $|z| \in \{0{,}85 ; 0{,}53 ; 0{,}26\}\sigma$ | $|z| \le 3{,}5\sigma$ | **PASS** |
| **`9D`** $\epsilon_X(Z(\pi))$ ($\bar{n}=4{,}0$, `40k` coups/pt) | `0.069366` | `0.069084 ± 0.000360` | **$z = -0.783\sigma$** | $|z| \le 3{,}5\sigma$ (`16` pts : $\max|z|=1{,}85$) | **PASS** |
| **`9D`** $\epsilon_X(Z(\pi))$ ($\bar{n}=7{,}0$, `40k` coups/pt) | `0.053379` | `0.052800 ± 0.000398` | **$z = -1.455\sigma$** | $|z| \le 3{,}5\sigma$ (`12` pts : $\max|z|=2{,}26$) | **PASS** |
| **`9D`** $\epsilon_X(Z(\pi))$ ($\bar{n}=10{,}0$, `40k` coups/pt) | `0.045067` | `0.045127 ± 0.000435` | **$z = +0.139\sigma$** | $|z| \le 3{,}5\sigma$ (`12` pts : $\max|z|=2{,}36$) | **PASS** |

- **Vérification structurelle et analytique de `NC-AB-TUT-07` (`optimization_level=2` sur `P+ | Z^n | Mx`, $n \in \{0..11\}$) :** l'inspection directe de `transpile(qc, b4).count_ops().get("z", 0)` montre que `optimization_level=0` conserve exactement `[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]` portes natives `z`, tandis que `optimization_level=2` replie algébriquement la séquence en **`[0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1]`** ($Z^{2k} \to I$, $Z^{2k+1} \to Z$). En conséquence, $\langle X \rangle_n$ oscille sans amortissement entre $+(1 - 2\epsilon_X^{\mathrm{SPAM}}(4)) = +0{,}860590$ ($n$ pair) et $-(1 - 2\epsilon_X^{\mathrm{SPAM}}(4))(1 - 2\epsilon_X(Z(\pi))) = -0{,}741199$ ($n$ impair) : les `12` valeurs empiriques scellées coïncident avec ce modèle analytique replié à **`max |z| = 1.037 <= 3.5`**, expliquant la chute artificielle de l'erreur ajustée par porte de `0.069084` à `0.000116 < 0.01`.

---

## 4. Contrôle 4 — Vérification par Troisième Solveur Superopérateur (`scipy.sparse.linalg.expm_multiply`, `1024 × 1024`) du Protocole `9E`

1. **Invariance adiabatique dans `PhysicalCatProcessor` (`P0/P1 | Z^n | Mz` pour $n \in \{0, 40, 80\}$ à $\bar{n}=4{,}0$) :** `PhysicalCatProcessor` modélisant `z` avec $r_X = r_Y = 0$, la valeur théorique exacte vaut $|\langle Z \rangle| = 1 - 2\epsilon_Z^{\mathrm{SPAM}}(4{,}0) = 0{,}9878064$ indépendamment de $n$, en accord avec les trois mesures scellées `[0.98815, 0.98810, 0.98775]` (`40 000` coups cumulés par point, $|z| \le 0{,}44\sigma$).
2. **Intégration indépendante par superopérateur creux $1024 \times 1024$ (sans `Dynamiqs` ni `QuTiP`) :** sur l'espace de Fock tronqué $N_a = 32$ ($\kappa_2 = 1{,}0$, $\epsilon_{\mathrm{drive}} = 0{,}35$, $t_{\mathrm{gate}} = \frac{\pi}{4\alpha \epsilon_{\mathrm{drive}}}$, $t_{\mathrm{relax}} = 4{,}0$), notre script construit en `scipy.sparse` pur les superopérateurs colonne-majeurs $\mathcal{L}_{\mathrm{drive}}, \mathcal{L}_{\mathrm{relax}} \in \mathbb{C}^{1024 \times 1024}$ (`9 728` coefficients non nuls chacun, erreur de trace finale $\le 5{,}91 \times 10^{-14}$, erreur d'hermiticité $\le 2{,}13 \times 10^{-15}$) et propage `expm_multiply(t_relax * L_relax, expm_multiply(t_gate * L_drive, vec(rho_0)))` :

| $\bar{n}$ | $\epsilon_Z^{\mathrm{expm\_multiply}}(Z(\pi))$ (Solveur 3 SciPy pur) | $\epsilon_Z^{\mathrm{scellé}}(Z(\pi))$ (`Dynamiqs 0.3.7` CPU) | Écart absolu / TVD $|\Delta \epsilon_Z|$ ($\le 10^{-8}$) | Distance de trace quantique $32 \times 32$ `expm_multiply` vs `Dynamiqs` ($\le 10^{-8}$) | Distance de trace scellée `Dynamiqs` vs `QuTiP 5.3.1` | Fidélité $X$ $|\mathcal{C}_\alpha^+\rangle \to |\mathcal{C}_\alpha^-\rangle$ (`expm_multiply` / scellée) |
|---|---|---|---|---|---|---|
| `4.0` | **`2.22840227906e-05`** | `2.22840228283e-05` | **`3.764e-14`** | **`6.812e-11`** | `2.204e-11` | `0.9688707` / `0.968871` |
| `5.5` | **`6.87492050844e-07`** | `6.87492058393e-07` | **`7.550e-15`** | **`2.419e-11`** | `4.116e-11` | `0.9803539` / `0.980354` |
| `7.0` | **`2.88448356311e-08`** | `2.88448896990e-08` | **`5.407e-14`** | **`1.892e-11`** | `1.338e-10` | `0.9861718` / `0.986172` |

- La pente exponentielle de suppression non-adiabatique issue de `expm_multiply` vaut **`-2.21656475`** contre **`-2.216564`** dans le rapport scellé (`< -1.0`), et les distances de trace tant classiques (`<= 5.41e-14`) que quantiques $32 \times 32$ (`<= 6.81e-11`) sont inférieures de plus de deux ordres de grandeur au seuil strict **`1e-8`**.

---

## 5. Contrôle 5 — Vérification par Second Chemin Indépendant de `T10` (`Shor N = 15, a = 2` sous `Qrisp` & `NC-AB-TUT-08`)

### 5.1 Arithmétique modulaire sur $(\mathbb{Z}/15\mathbb{Z})^\times$ et structure d'intrication exacte à 13 qubits de `qrisp_shor_n15_a2.qasm`

1. **Groupe multiplicatif :** $(\mathbb{Z}/15\mathbb{Z})^\times = \{1, 2, 4, 7, 8, 11, 13, 14\}$ ($\varphi(15) = 8$) ; l'orbite cyclique engendrée par $a = 2$ est $\langle 2 \rangle = \{1, 2, 4, 8\}$ d'ordre exact **$r = 4$**, donnant $\gcd(2^2 - 1, 15) = 3$ et $\gcd(2^2 + 1, 15) = 5$.
2. **Spectre conjoint exact sur les $2^{13} = 8\,192$ états de base de [`qrisp_shor_n15_a2.qasm`](../solvers/alice_bob_sdk_tutorials/qrisp_shor_n15_a2.qasm) (`width = 13, depth = 393`) :**
   - Norme au carré du vecteur d'état : `0.9999999999999653`.
   - Comme $2^9 = 512 = 4 \times 128$ est divisible par $r = 4$, la QFT inverse à `9` qubits ne présente aucune fuite spectrale : l'état final à `13` qubits est supporté **exclusivement sur les `16` états produits** $\{y_{\mathrm{mod}} \in \{1, 2, 4, 8\}\}_{q_0..q_3} \times \{s_{\mathrm{qpe}} \in \{\texttt{000000000}, \texttt{010000000}, \texttt{100000000}, \texttt{110000000}\}\}_{q_4..q_{12}}$ correspondant aux phases $\{0, \frac{1}{4}, \frac{1}{2}, \frac{3}{4}\}$, chacun avec une probabilité uniforme **`0.062499999999998 = 1/16`** (poids résiduel total hors de ces `16` états : **`3.475e-14`**).
   - La matrice densité réduite du registre modulaire $\rho_{\mathrm{mod}} = \mathrm{Tr}_{q_4..q_{12}}(|\Psi\rangle\langle\Psi|)$ a pour diagonale exacte `0.25` sur $\{1, 2, 4, 8\}$ (`0.0` sur les `12` autres états) et une pureté **`Tr(rho_mod^2) = 0.2499999999999826 = 1/4`** (`2` ebits d'intrication registre-phase), tandis que les `4` pics marginaux QPE valent chacun `0.25` à **`8.826e-15 <= 1e-10`** près.
3. **Observation technique non bloquante (`OBS-W9-01` — Dispersion de Solovay–Kitaev à `recursion_degree=2` dans le notebook amont) :** lorsque `qrisp_shor_n15_a2.qasm` (qui comporte des rotations de phase QFT fines jusqu'à $\pi/256 \approx 0{,}0123\text{ rad}$ et $\pi/512 \approx 0{,}00614\text{ rad}$) est compilé vers l'ensemble discret Clifford+T des backends logiques `Felis` avec le réglage officiel du notebook `unitary_synthesis_plugin_config={"recursion_degree": 2}` (`depth = 13 767`–`13 775`), l'erreur d'approximation de degré 2 accumulée sur des centaines de petites rotations élargit fortement la distribution QPE à 9 bits (expliquant les chaînes dispersées observées sur les `8` tirs de `LOGICAL_NOISELESS` et `LOGICAL_TARGET`). Le post-traitement officiel (`Code Cell 12`, vérifié indépendamment via `fractions.Fraction.limit_denominator`) extrait néanmoins `(3, 5, r=4)` sur les deux exécutions car les réduites en fractions continues des `8` tirs engendrent le candidat dénominateur `4`, que le filtre algébrique classique $2^r \equiv 1 \pmod{15}$ sélectionne exactement.

### 5.2 Recalcul indépendant des ressources logiques (`arXiv:2302.06639` Éq. 3), `Cell 40` amont et `NC-AB-TUT-08`

| Backend logique (`width = 13`, `depth = 13 775`, $V = 179\,075$) | $\epsilon_{L,\mathrm{bf}} = d(d-1)e^{-2\bar{n}}$ | $\epsilon_{L,\mathrm{pf}}$ (Gouzien Éq. 3) | `LER` total recalculé | Borne `ERUB` $1 - 2^{-1/V}$ (`50 %`) | Ratio `LER / ERUB` | Critère `H3` / `NC-08` | Statut |
|---|---|---|---|---|---|---|---|
| **`EMU:40Q:LOGICAL_TARGET`** ($d=15, \bar{n}=19, \frac{\kappa_1}{\kappa_2}=10^{-5}$) | `6.592179e-15` | `6.464832e-17` | **`6.656827e-15`** | `3.870701e-06` | **`1.7198e-09`** | `<= 1e-8` (`feasible = true`) | **PASS** |
| **`EMU:15Q:LOGICAL_EARLY`** ($d=13, \bar{n}=7, \frac{\kappa_1}{\kappa_2}=10^{-3}$) | `1.297185e-04` | `1.419117e-03` | **`1.548835e-03`** | `3.870701e-06` | **`400.1433×`** | `>= 50` (`feasible = false`) | **PASS** |

- **Confirmation directe de l'inversion d'index de `Code Cell 40` dans le dépôt amont :** l'inspection en lecture seule du fichier JSON du notebook officiel via `gh api` confirme que `Code Cell 40` place `[qc_qiskit_transpiled_EARLY..., qc_qiskit_transpiled_TARGET...]` dans `data` tout en passant `index=["EMU:40Q:LOGICAL_TARGET", "EMU:15Q:LOGICAL_EARLY"]`. La correction d'étiquetage documentée dans `resource_estimation_table_corrected_labels` est exacte.
- **Contrôle négatif `NC-AB-TUT-08` :** notre post-processeur indépendant (`fractions.Fraction`) confirme que $a = 4 \bmod 21$ engendre l'orbite $\{1, 4, 16\}$ de période impaire $r = 3$ (rejetée avec exception explicite), que $a = 14 \bmod 15$ a période $r = 2$ avec $14^1 + 1 = 15 \equiv 0 \pmod{15}$ (facteur trivial rejeté), et que `EMU:15Q:LOGICAL_EARLY` viole la borne `ERUB` d'un facteur **`400,14×`** (`400,38×` sur le volume `178 971` issu du QASM archivé).

---

## 6. Contrôles 6 & 7 — Rejeu des Suites `pytest` (Vagues 8 & 9), Immuabilité de `lean/` et Verdict Final

- **Exécution `pytest` complète sous contraintes CPU strictes :**
  ```text
  CUDA_VISIBLE_DEVICES="" JAX_PLATFORMS="cpu" .../qc_venv/bin/python -m pytest -q \
    solvers/alice_bob_sdk_tutorials/test_alice_bob_sdk_tutorials.py \
    solvers/alice_bob_sdk_tutorials/test_remaining_felis_samples.py
  ....                                                                     [100%]
  4 passed in 23.18s
  ```
- **Intégrité de `lean/` :** `git diff wave8/alice-bob-sdk-classic-tutorials-baselines -- lean/` est vide (`0` ligne modifiée).

| Contrôle d'audit | Périmètre vérifié | Métrique clé / Écart maximal observé | Statut |
|---|---|---|---|
| **1. Pré-enregistrement & `SHA-256` & `9/9` Matrix** | Tag `prereg/qc2-P7` (`8e8d4c4`) antérieur au code, Vague 8 `1fc67040...` intact, Vague 9 `ae4be6f3...`, QASM `0949c941...`, bijection `9/9` `gh api`, `0` terme proscrit | `3 / 3` empreintes `SHA-256` exactes, `9 / 9` notebooks officiels couverts | **PASS** |
| **2. `T8` & `NC-AB-TUT-06`** | Delaunay direct sur `lescanne_2020.json` (`30 µs` BF & `0,1 µs` PF) + dérivation Pauli/Kraus de `H - Idle(2 µs) - H` (`p_Z + p_Y`) | Suppression BF `6.76× >= 5.0`, `max |z| = 2.11 <= 3.5`, `H-Idle-H` : `0.10157` exact vs `0.1010` ($z = -0{,}27\sigma$), fuite `15.78× >= 10×` | **PASS** |
| **3. `T9` Protocoles `9A`–`9D` & `NC-AB-TUT-07`** | Équations différentielles de Pauli ($T_Z, \gamma_Z, \epsilon_Z^{\mathrm{SPAM}}, T_X, T_1, \epsilon_X^{\mathrm{SPAM}}, \epsilon_X(Z(\pi))$), `91` points bruts & repliement DAG `opt_level=2` | $T_Z$ à `<= 0,52 %`, $T_1$ à **`0,21 %`** (`<= 1 %`), tous scores $|z| \le 2{,}36 \le 3{,}5$, DAG `opt=2` `[0,1,0,1...]` | **PASS** |
| **4. `T9` Protocole `9E` (3e solveur SciPy pur)** | `scipy.sparse.linalg.expm_multiply` sur Liouvillien creux $1024 \times 1024$ ($N_a=32$, sans `Dynamiqs` ni `QuTiP`) | $|\Delta \epsilon_Z| \le 5{,}41 \times 10^{-14} \ll 10^{-8}$ ; distance de trace quantique $32 \times 32 \le 6{,}81 \times 10^{-11} \ll 10^{-8}$ | **PASS** |
| **5. `T10` Shor `Qrisp` $N=15$ & `NC-AB-TUT-08`** | Orbite $\langle 2 \rangle = \{1,2,4,8\}$ ($r=4$), support exclusif sur `16` états à `13` qubits (pureté modulaire `1/4`), Gouzien Éq. 3 & fractions continues *(avec `OBS-W9-01`)* | Fuite hors des `16` états `3.47e-14`, pics QPE à `8.83e-15`, `TARGET` `1.72e-9 <= 1e-8`, `EARLY` `400.14× >= 50` | **PASS** |
| **6 & 7. Suites `pytest`, `lean/` & Hygiène CPU** | Rejeu `pytest -q` Vagues 8 + 9, `git diff -- lean/`, `0` appel `AliceBobRemoteProvider` | **`4 passed in 23.18s`**, `0` octet modifié dans `lean/`, `0` terme interdit | **PASS** |

**Verdict global de l'auditeur indépendant `T1-Verifier` :** **`PASS (proposed tier N [Tier X] / B — awaiting H-TIER)`**
