# Bases de Résultats Reproduites sur le SDK Ouvert Alice & Bob (`Felis` + `PyMatching` + `Qiskit-Algorithms` + `Dynamiqs` CPU)

**Échelon :** Vague 8 — `QC2-P6` (`Q2-18` & `Q4-13`)  
**Pré-enregistrement scellé :** [`prereg/QC2-P6.json`](../prereg/QC2-P6.json) (`tag: prereg/qc2-P6`, commit `f6b1a16`)  
**Implémentation & tests :** [`solvers/alice_bob_sdk_tutorials/run_classic_tutorials_baselines.py`](../solvers/alice_bob_sdk_tutorials/run_classic_tutorials_baselines.py), [`solvers/alice_bob_sdk_tutorials/test_alice_bob_sdk_tutorials.py`](../solvers/alice_bob_sdk_tutorials/test_alice_bob_sdk_tutorials.py)  
**Artefact scellé SHA-256 :** [`solvers/alice_bob_sdk_tutorials/out_alice_bob_sdk_tutorials_baselines.json`](../solvers/alice_bob_sdk_tutorials/out_alice_bob_sdk_tutorials_baselines.json) (`1fc67040a9b16d249918887a374f1b0aa8be312463b079cb4855cb645066e998`)  
**Figures (PNG 300 DPI + SVG) :** [`solvers/alice_bob_sdk_tutorials/figures/alice_bob_sdk_classic_tutorials_baselines.png`](../solvers/alice_bob_sdk_tutorials/figures/alice_bob_sdk_classic_tutorials_baselines.png), [`.svg`](../solvers/alice_bob_sdk_tutorials/figures/alice_bob_sdk_classic_tutorials_baselines.svg)  
**Statut épistémique :** `proposed tier N [Tier X] / B (awaiting H-TIER)` — strictement `100 %` CPU (`CUDA_VISIBLE_DEVICES=""`, `JAX_PLATFORMS="cpu"`, `0,0 h` GPU, `0` appel distant `AliceBobRemoteProvider` / `Boson 4`).

---

## 1. Périmètre & Couverture Complète des 7 Émulateurs Locaux `Felis`

Cette campagne reproduit sur CPU moderne (`Qiskit 2.6.3`, `qiskit-aer 0.18.4`, `qiskit-alice-bob-provider` patché en local pour l'issue `#81`, `PyMatching 2.4.0`, `qiskit-algorithms 0.4.0`, `Dynamiqs 0.3.7` en double précision `complex128` et `QuTiP 5.3.1`) les **7 tutoriels classiques officiels** publiés par Alice & Bob dans `Alice-Bob-SW/felis` (`samples/1_hardware_experiments/` et `samples/2_algorithms/`) et `Alice-Bob-SW/alice-bob-eth-quantum-hackathon-2026` (`challenge/resources/`).

L'intégralité des **7 backends locaux** fournis par `AliceBobLocalProvider` est exercée et vérifiée :
1. `EMU:1Q:LESCANNE_2020` (jumeau numérique interpolé sur les données expérimentales de Lescanne *et al.*, *Nature Physics* 2020, `arXiv:1907.11729`) ;
2. `EMU:6Q:PHYSICAL_CATS` (anneau `circular_map(6)` de `6` qubits de chat physiques préservant le biais) ;
3. `EMU:40Q:PHYSICAL_CATS` (grille rectangulaire `5 × 8` de `40` qubits de chat physiques) ;
4. `EMU:15Q:LOGICAL_EARLY` (`15` qubits logiques par code à répétition, défaut `d = 13`, $\bar{n} = 7$, $\kappa_1/\kappa_2 = 10^{-3}$) ;
5. `EMU:40Q:LOGICAL_TARGET` (`40` qubits logiques cibles, défaut `d = 15`, $\bar{n} = 19$, $\kappa_1/\kappa_2 = 10^{-5}$, `arXiv:2302.06639`) ;
6. `EMU:40Q:LOGICAL_NOISELESS` (référence logique idéale avec synthèse de Solovay–Kitaev `SKSynthesisPlugin`) ;
7. `EMU:18Q:HELIUM_NOISELESS` (compilateur/validateur QIR matériel `Helium` 18 qubits avec détection des portes brisant le biais).

---

## 2. Synthèse Quantitative des 7 Bases de Résultats Reproduites (`T1`–`T7`)

| ID | Tutoriel officiel Alice & Bob | Backend(s) & Solveurs | Métriques de référence reproduites (`graines 2026121608 / 2026121609`) | Recoupement analytique / second chemin |
|---|---|---|---|---|
| **`T1`** | *1 - Exponential suppression of bit-flips and linear increase of phase-flips* (`arXiv:1907.11729`) | `EMU:1Q:LESCANNE_2020` ($\bar{n} \in \{1..7\}$, `4 000` tirs/pt) | $T_{\mathrm{bf}}(1) = 35{,}36\,\mu\mathrm{s} \to T_{\mathrm{bf}}(3) = 444{,}18\,\mu\mathrm{s}$ (ratio pré-saturation **`12,56×`**, soit `3,54×/photon`) ; plateau expérimental de saturation sur $\bar{n} \in \{5,6,7\}$ : **`1 102,05 µs` (`~1,10 ms`)** ; taux de phase-flip $0{,}5/T_{\mathrm{pf}}$ linéaire de `0,1744 MHz` à `0,9518 MHz` (pente `0,1380 MHz/photon`, **$R^2 = 0{,}982622 \ge 0{,}98$**). | Interpolation directe sur `lescanne_2020.json` ; ancre physique directe du plancher $p_X^{\mathrm{sat}}$ de `QC2-P2`. |
| **`T2`** | *3 - Decreasing the error rate and duration of $R_Z$ by increasing the photon number* | `EMU:6Q:PHYSICAL_CATS` ($\bar{n} \in \{9,16,25\}$, $\theta \in [0, 12\pi]$) | Oscillations de Ramsey amorties à $\kappa_1/\kappa_2 = 10^{-2}$ ; durées d'impulsion $R_Z(12\pi)$ : `349,07 µs` ($\bar{n}=9$), `147,26 µs` ($\bar{n}=16$), `75,40 µs` ($\bar{n}=25$), ratio **`4,629630 = 125/27 = (25/9)^{3/2}`** ; erreur de phase isolée en $\theta = 12\pi$ ($\kappa_1/\kappa_2 = 10^{-4}$, `12 000` tirs) : **`0,05867`** ($\bar{n}=9$), **`0,04642`** ($\bar{n}=16$), **`0,04042`** ($\bar{n}=25$). | Formule analytique exacte de composition de Pauli (`0,06063`, `0,04788`, `0,04094`, écarts $|z| \le 0{,}90\sigma \ll 3{,}5\sigma$). |
| **`T3`** | *4 - Implementing a repetition code on a cat processor* | `EMU:6Q` (`d=3, r=1`) & `EMU:40Q:PHYSICAL_CATS` (`d \in \{3,5,7,9\}`, `r=d`, jusqu'à `17` chats physiques) + `PyMatching 2.4.0` | Sur `EMU:6Q` (`d=3, r=1, 10^{-4}`) : `LER = 0,001625`. Sur `EMU:40Q` (`6 000` tirs stabilisateurs/pt, $\bar{n}=16$) à $\kappa_1/\kappa_2 = 3\cdot 10^{-4}$ (sous le seuil) : **`d=3 : 0,02367 > d=5 : 0,00600 > d=7 : 0,00217 > d=9 : 0,00000`** ; à $10^{-3}$ : `0,11017 > 0,07583 > 0,05617 > 0,04683` ; au-dessus du seuil ($5\cdot 10^{-3}$) : inversion **`LER(9) = 0,49667 > LER(3) = 0,44000`**. | Décodage MWPM indépendant sur graphe détecteur spatio-temporel ; seuil cohérent avec Chamberland *et al.* `arXiv:2012.04108`. |
| **`T4`** | *1 - Solving 3-SAT with Grover's algorithm on logical cat qubits* | `LOGICAL_NOISELESS`, `LOGICAL_TARGET` (`d=15, n=19`), `LOGICAL_EARLY` (`d=13, n=7`) & dégradé (`d=5, n=4`) + `qiskit_algorithms.Grover` | Instance officielle DIMACS 3-SAT à 5 clauses (`{'000','011','101'}`, 1 pas, idéal `27/32 = 0,84375`) : **`0,84613`** (sans bruit), **`0,83762`** (`TARGET`), **`0,80388`** (`EARLY`), **`0,64787`** (`d=5, n=4`). Cible unique `|111>` (2 pas, `4` Toffoli `ccx` natifs, idéal `121/128 = 0,94531`) : **`0,94312`** (sans bruit), **`0,94625`** (`TARGET`), **`0,90725`** (`EARLY`), **`0,69275`** (`d=5, n=4`). | Probabilité exacte $\sin^2((2k+1)\arcsin\sqrt{M/8})$ + composition analytique des erreurs logiques `LogicalCatProcessor`. |
| **`T5`** | *3 - Quantum state teleportation* (circuits dynamiques & paysage 2D) | `EMU:40Q:LOGICAL_TARGET` (`n_qubits=3`, `if_test` Qiskit 2.6, balayage $5\times 5$ à $\kappa_1/\kappa_2 = 10^{-3}$) | Tomographie sur `{|0>, |1>, |+>, |->}` avec feed-forward classique : fidélités **`1,0000` sur les 4 états cardinaux** (`>= 0,995`) contre **`0,488–0,500`** sans feed-forward. Paysage 2D : bit-flip à `d=11` chute de **`0,2840`** ($\bar{n}=4$) à **`0,0000`** ($\bar{n} \ge 12$) ; phase-flip à $\bar{n}=4$ chute de **`0,1068`** (`d=3`) à **`0,0012`** (`d=11`). | Modèle analytique de cycles logiques Gouzien *et al.* `arXiv:2302.06639` Éq. (3). |
| **`T6`** | *4 - Benchmarking the logical processor with the swap test* | `LOGICAL_NOISELESS` & `LOGICAL_TARGET` (`n_qubits=5`, `SKSynthesisPlugin` degré 2 : `170 h, 132 T/T†, 80 S/S†, 4 cx, 2 ccx`) | Sans bruit : **`P(0) = 1,0000`** (états égaux) vs **`0,5075`** (états orthogonaux). Balayage $6 \times 7$ $(d \in \{3..13\}, \bar{n} \in \{4..16\})$ à $\kappa_1/\kappa_2 = 10^{-4}$ : vallée Dual-Scale en U avec nombre optimal de photons croissant **`n*(3) = 6` (`err = 0,0615`), `n*(5) = 8` (`0,0080`), `n*(7..13) = 10` (`<= 0,0005`)**. | Compromis Dual-Scale exact entre suppression exponentielle de $p_X(\bar{n})$ et pénalité linéaire de $p_Z(\bar{n})$ corrigée par $d$. |
| **`T7`** | *Introduction to Cats & Open Quantum Systems* (`Dynamiqs`) + Validation QIR `Helium` | `Dynamiqs 0.3.7` CPU (`complex128`, `Tsit5(1e-8, 1e-9)`) vs `QuTiP 5.3.1` + `EMU:18Q:HELIUM_NOISELESS` | Rotation cohérente $\pi$ : fidélité `0,99999999`. Pompage à deux photons $|0\rangle \to |\mathcal{C}_\alpha^+\rangle$ ($\alpha = 2, N_a = 24, t = 4/\kappa_2$) : fidélité **`0,99999987`**, parité **`1,0`**, distance de trace vs QuTiP **`7,26 × 10⁻¹⁰`**. Avec perte à 1 photon ($\kappa_1/\kappa_2 = 0{,}02$) : déclin de parité `1,0 -> 0,5285` tout en restant confiné à **`99,9991 %`** dans la variété de chat (`TD vs QuTiP = 1,07 × 10⁻⁸`). `Helium 18Q` Bell préservant le biais : **`P(00)+P(11) = 1,0`**, `0` alerte Q-gate. | Intégration indépendante de Liouvillien `SciPy expm` + `QuTiP 5.3.1` + compilateur QIR local `Helium`. |

---

## 3. Contrôles Négatifs Anti-Vacuité (`5 / 5` Validés)

Conformément à la Règle 5 de [`AGENTS.md`](../AGENTS.md), chaque expérience est accompagnée d'un contrôle négatif falsifiable :

- **`NC-AB-TUT-01` (Inversion au-dessus du seuil du code à répétition, `T3`)** : porter $\kappa_1/\kappa_2$ à $5 \times 10^{-3}$ ($\bar{n}=16$, au-dessus du seuil du code 1D) inverse la hiérarchie en distance (`LER(d=9) = 0,4967 > LER(d=3) = 0,4400`).
- **`NC-AB-TUT-02` (Suppression du feed-forward classique en téléportation, `T5`)** : retirer les deux blocs `if_test` de correction conditionnelle $X/Z$ fait chuter la fidélité des 4 états cardinaux de `1,0000` à `{0: 0,500, 1: 0,494, +: 0,488, -: 0,500}` (tirage aléatoire uniforme).
- **`NC-AB-TUT-03` (États orthogonaux dans le SWAP test, `T6`)** : remplacer $|\psi\rangle = |\phi\rangle$ par $\langle\psi|\phi\rangle = 0$ fait tomber $P(\mathrm{ctrl}=0)$ de `1,0000` à `0,5075` (valeur théorique exacte `1/2`).
- **`NC-AB-TUT-04` (Pompage impair $|1\rangle \to |\mathcal{C}_\alpha^-\rangle$ & déclin de parité sous perte à 1 photon, `T7`)** : initialiser la dissipation à deux photons dans l'état de Fock impair $|1\rangle$ converge vers le chat impair $|\mathcal{C}_\alpha^-\rangle$ (fidélité `1,0`, recouvrement avec $|\mathcal{C}_\alpha^+\rangle$ égal à `0,0 <= 10^{-6}`), tandis que l'ajout de $L_1 = \sqrt{\kappa_1} a$ dégrade exponentiellement la parité $\langle (-1)^{a^\dagger a}\rangle$.
- **`NC-AB-TUT-05` (Alerte de brisure de biais & refus QIR strict sur `Helium 18Q`, `T7`)** : insérer une porte `sx` déclenche explicitement le `UserWarning` `breaks the noise bias` de Felis, et soumettre une instruction non native non transpilée (`swap`) lève strictement `ProgramRefusedError` (`__quantum__qis__swap__body is not allowed on this target`).

---

## 4. Pont Scientifique avec les Chantiers `QC2` et `QC4` de SocrateAI

1. **Ancrage expérimental direct du plancher `p_X^sat` et du compromis Dual-Scale (`QC2-P2` / `W1`)** :
   - Le tutoriel `T1` (`EMU:1Q:LESCANNE_2020`) matérialise directement la saturation expérimentale $T_{\mathrm{bf}} \approx 1{,}10\text{ ms}$ à $\bar{n} \ge 5$, qui justifie l'introduction du paramètre continu $p_X^{\mathrm{sat}}$ dans notre extension Dual-Scale Minimax [`solvers/cat_minimax/`](../solvers/cat_minimax/).
   - La vallée en U observée dans `T5` et `T6` ($\bar{n}^\star(d) : 6 \to 8 \to 10$) constitue la manifestation au niveau circuit logique de la frustration d'échelle gouvernant les architectures à qubits de chat.
2. **Validation croisée de la dynamique dissipative à deux photons (`QC2-P3`/`P5` & `QC4` Axe 2)** :
   - La concordance à `7,26 × 10⁻¹⁰` (sans perte 1-photon) et `1,07 × 10⁻⁸` (avec perte 1-photon) entre `Dynamiqs 0.3.7` CPU et `QuTiP 5.3.1` dans `T7` valide sur CPU le socle physique d'états sombres dissipatifs $L_2 |\mathcal{C}_\alpha^\pm\rangle = 0$ exploité à grand nombre de photons dans [`quantics_krylov_high_photon.py`](../solvers/dislou_schur/quantics_krylov_high_photon.py) (`QC2-P5`) et en lecture temporelle 8 tranches dans [`solvers/astrolabe_qec/`](../solvers/astrolabe_qec/) (`QC4`).
3. **Complémentarité `PyMatching` 1D (`T3`) vs `Astrolabe-Cat-LLR` 2D LDPC-Chat (`QC4-P4`)** :
   - `T3` établit la base de référence 1D MWPM (`PyMatching`) sur la chaîne serpent `5 × 8` de `EMU:40Q:PHYSICAL_CATS`, complétant directement le banc 2D produit $H_8 [8,4,4] \otimes \mathrm{Rep}_5 [5,1,5]$ sans multiplication de [`ldpccat_2d_bp_astrolabe_felis.py`](../solvers/astrolabe_qec/ldpccat_2d_bp_astrolabe_felis.py) (`QC4-P4`).

---

## 5. Guide de Migration Qiskit `2.6.3`, QuTiP `5.3.1` & `Dynamiqs 0.3.7` (7 Constats Techniques)

La reproduction de bout en bout des notebooks officiels (rédigés initialement pour Qiskit `0.45`–`1.x`) sur la pile moderne fin 2026 a mis en évidence sept points techniques documentés ici pour faciliter la maintenance des bancs et d'éventuelles contributions amont (verrouillées sous `H-EXT`) :

1. **Signature scalaire de `qc.measure_x(qubit, clbit)`** : à la différence de `qc.measure(qubits, clbits)` en Qiskit, l'instruction personnalisée `measure_x` de `qiskit-alice-bob-provider` est enregistrée comme opération 1-qubit / 1-bit et lève `DAGCircuitError: bit mapping invalid` si on lui passe des listes ; elle doit être appelée qubit par qubit.
2. **Annulation silencieuse de $R_Z(2\pi m)$ par `optimization_level=2` en Qiskit `2.6`** : le niveau d'optimisation par défaut de `transpile(qc, backend)` réduit algébriquement `rz(12 * pi)` modulo $2\pi$ vers l'identité (`0` porte, `0` bruit de rotation, ne laissant que l'erreur SPAM `~0,0023` au lieu de l'erreur physique `0,06063`). Pour simuler fidèlement une impulsion physique $R_Z(\theta)$ planifiée en durée (`T2`), il faut passer `optimization_level=0`.
3. **Préservation de `initialize('+')` face à `.decompose()` (`T3`)** : appeler `.decompose()` sans filtre sur un circuit contenant des sous-routines personnalisées déplie également `initialize('+')` en `reset + h`, ce que `PhysicalCatProcessor` rejette légitimement (`TranspilerError: Unable to translate ("h", 1)`). Il faut soit construire directement les cycles syndromiques avec les primitives natives préservant le biais, soit filtrer explicitement `gates_to_decompose=[...]`.
4. **`Grover` (`qiskit-algorithms 0.4`) et `BackendSamplerV2` (`T4`)** : `BackendSamplerV2` n'exécute pas de passe de transpilation avant `backend.run`, ce qui provoque `AerError: 'unknown instruction: Q'` sur `GroverOperator`. Utiliser `grover.construct_circuit(problem, power=k, measurement=True)` suivi de `transpile(circ, backend)` compile proprement l'oracle vers les portes Toffoli `ccx` natives des backends logiques.
5. **Dimensionnement `n_qubits` et évitement du remplissage à 40 qubits non-Clifford (`T4`–`T6`)** : transpiler un circuit à 3 ou 5 qubits vers `EMU:40Q:LOGICAL_TARGET` sans préciser `n_qubits` étend le circuit à `40` qubits et insère des canaux `delay` bruités sur les 35 qubits inactifs, déclenchant une simulation non-Clifford exponentielle en mémoire. Passer `n_qubits=3` ou `n_qubits=5` à `provider.get_backend(...)` (et `unitary_synthesis_plugin_config={'recursion_degree': 2}` pour Solovay–Kitaev) maintient l'empreinte RAM sous `600 Mo` sans altérer la physique des qubits actifs.
6. **Précision simple par défaut (`complex64`) et mot-clé `progress_meter` dans `Dynamiqs 0.3.7` (`T7`)** : `Dynamiqs` s'exécute par défaut en simple précision JAX (`complex64`, `Tsit5(rtol=1e-5, atol=1e-5)`), laissant une dérive résiduelle `~2 × 10⁻⁵` en distance de trace face à une référence double précision, et accepte `progress_meter=False` directement en argument mot-clé de `dq.sesolve`/`dq.mesolve`. Activer `dq.set_precision("double")` avec `dq.method.Tsit5(rtol=1e-8, atol=1e-9)` abaisse l'écart face à `QuTiP 5.3.1` sous **`1,1 × 10⁻⁸`**.
7. **Signature mot-clé `c_ops=` de `qt.mesolve` en `QuTiP 5.3.1` (`T7`)** : `qt.mesolve` n'accepte plus de 5e argument positionnel `e_ops=[]` comme en QuTiP 4.x (`TypeError: mesolve() takes from 3 to 4 positional arguments but 5 were given`) ; passer `c_ops=[...]` et `options={...}` par mot-clé assure la compatibilité QuTiP 5.

---

## 6. Ce Que Ce Document Ne Revendique Pas

- Toutes les métriques ci-dessus sont produites sur émulateurs locaux CPU (`Felis` / `AerSimulator` / `Dynamiqs` CPU / `QuTiP`) à graines scellées (`proposed tier N [Tier X] / B — awaiting H-TIER`) ; aucune exécution n'a été lancée sur le QPU matériel distant `Boson 4` (`AliceBobRemoteProvider`, verrouillé derrière `H-GCP`).
- Aucune communication, issue ou pull request n'a été ouverte sur les dépôts externes `Alice-Bob-SW/*` (verrouillés derrière la porte humaine `H-EXT`).
