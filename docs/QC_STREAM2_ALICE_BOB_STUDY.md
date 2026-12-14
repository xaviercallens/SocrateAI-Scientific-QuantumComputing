# QC Stream 2 — Étude des améliorations et contributions vers Alice & Bob (ancrage Paris-Saclay / École Polytechnique)

**Statut (2026-12-14) :** étude et planification **préparées, non implémentées**. Aucun code Lean, Rust, Julia ou Python n'est écrit à ce stade (Phase QC2-P0).

> **Contrat épistémique** (voir [`AGENTS.md`](../AGENTS.md)) :
> **A** = vérifié par le noyau Lean 4 (inconditionnel, axiomes standards `{propext, Classical.choice, Quot.sound}`),
> **A-cond** = vérifié par le noyau Lean 4 mais conditionnel à un théorème importé non relu par des pairs (ex. `OAI.AtomicTriangular.universal_energy_minimum`),
> **B** = calcul exact ou certifié par arithmétique de boules (Arb / intervalles rigoureux),
> **L** = littérature publiée / prépublication lue (arXiv/DOI explicite),
> **N** = résultat numérique flottant (non certifié),
> **C** = conjecture, modèle paramétrique ou hypothèse de recherche.

---

## 1. Positionnement chercheur : Paris-Saclay, École Polytechnique et Alice & Bob

### 1.1 Cartographie vérifiée de l'écosystème autour d'Alice & Bob (déc. 2026)

Alice & Bob (Paris 15e + laboratoire intégré / fab en Seine-Saint-Denis lancé mi-2026) est intimement liée à l'écosystème académique francilien **Paris-Saclay / IP Paris / PSL / Inria** :

| Entité / Programme | Lien factuel avec Alice & Bob | Points d'accroche pour SocrateAI |
|---|---|---|
| **Alice & Bob** (`Alice-Bob-SW`) | Qubits de chat dissipatifs (Helium → Beryllium → Carbon → Oxygen 40k qubits en 2032). Retenue en **Phase 2 de PROQCIMA** (déc. 2026). Préprints majeurs fin 2026 : Shor RSA-2048 (`arXiv:2610.37839`), FeMoco-54 (`arXiv:2610.37840`, 14 déc. 2026), DiSLOU (`arXiv:2610.36067`), Elevator Codes (`arXiv:2601.10786`), Quantics-MPS (`arXiv:2605.27515`). | PRs ciblées sur `anb-estimator` (issue #1), `DiSLOUTrajectories.jl` (limites §3.2.1 & §3.3.3), `schar-code` (preuve phase `delayed_mbu`), `qiskit-alice-bob-provider` (issue #81). |
| **Inria QUANTIC** (ENS-PSL / Mines Paris / Inria Paris) | Équipe fondatrice des cat qubits (Mazyar Mirrahimi, Zaki Leghtas, Alain Sarlette, Philippe Campagne-Ibarcq). Co-auteurs de `LDPC-cat` (`arXiv:2401.09541`, *Nature Comms.* 2025) et travaux sur la stabilisation dissipative GKP (Sarlette). | Pont **Dual-Scale / Obstruction symplectique** ($\Phi_{2m}^{\mathrm{Sp}}$) pour codes bosoniques multimodes (GKP $A_2 / D_4 / E_6 / E_8$) et certification des trajectoires métastables. |
| **Inria Paris (COSMIQ / QEC)** | Anthony Leverrier (co-auteur `LDPC-cat`, spécialiste qLDPC et codes GKP / réseaux symplectiques). | **Obstruction Dual-Scale à 3 modes ($\Phi_6^{\mathrm{Sp}} > 0$)** et comparaison des réseaux symplectiques $A_2, D_4, E_6, E_8$ sous bruit gaussien multi-échelles. |
| **Inria Rennes (CAPSULE)** | André Schrottenloher (co-auteur `arXiv:2610.37839`, crypto quantique et circuits Shor à faible nombre de qubits). | Vérification formelle Lean 4 de l'équivalence de phase `delayed_mbu ≡ immediate_mbu` dans `schar-code`. |
| **Univ. Paris-Saclay — LMF (équipe QUACS)** (ENS Paris-Saclay / CentraleSupélec / CNRS / Inria Saclay) | Vérification formelle, sémantique et compilation de circuits quantiques (PEPR **EPiQ**, **PQ-TLS**). | Partenaire académique naturel pour **W4** : preuve mécanisée Lean 4 des transformations de circuits quantiques avec mesures différées (`delayed_mbu`) et fusion de `Phaseup`. |
| **Univ. Paris-Saclay — SPEC Quantronics, IPhT, LPS, C2N** | Projets PEPR **NISQ2LSQ** (codes bosoniques & LDPC avec Alice & Bob) et **RobustSuperQ** (qubits supraconducteurs protégés avec Alice & Bob). | Couplages parasites micro-ondes sur puces 2D/flip-chip (**W2**) et simulation certifiée de systèmes ouverts bosoniques (**W3**). |
| **École Polytechnique (IP Paris — LIX / CMAP / CPHT) & Quantum-Saclay** | Alumni co-fondateurs d'Alice & Bob ; tutelle **Ministère des Armées / DGA–AID** qui pilote **PROQCIMA** ; équipe **QURIOSITY** (Inria / Télécom Paris – IP Paris) ; équipe **PHIQUS** (Inria Saclay). | Ancrage séminaires / workshops **Quantum-Saclay** et **IP Paris**, et convergence avec le réseau doctoral européen **QuBriC** (*Code construction & logic for biased-noise qubits*, annoncé août 2026). |

### 1.2 Proposition de valeur différenciante de SocrateAI

Les équipes d'Alice & Bob, de QUANTIC et de Saclay excellent en physique expérimentale des circuits supraconducteurs, théorie des codes correcteurs et compilation de circuits. Elles **documentent elles-mêmes** dans leurs publications 2026 quatre angles morts précis sur lesquels l'outillage déjà éprouvé par SocrateAI (**Lean 4 + `lean-proof-gate`**, **solveur minimax Rust `frustopt`**, **enveloppes ODE certifiées `rusty-SUNDIALS` / Arb**) apporte une valeur immédiatement vérifiable :

1. **Robustesse d'architecture face à l'incertitude matérielle** (W1) : entre les temps de bit-flip mesurés aujourd'hui (44 min contrôlé ; 189–252 min *idle* sur Helium 2) et les cibles asymptotiques (100 ans / $p_X \sim 10^{-11}$), les estimations sautent du simple au double (22 593 → ~45 000 qubits pour RSA-2048 ; 6 808 → ~12 100 pour FeMoco-54), tandis que `anb-estimator` reste figé sur le code de répétition 1D à $\kappa_1/\kappa_2 = 10^{-5}$.
2. **Géométrie exacte des réseaux en espace de phase bosonique & sur puce 2D** (W2) : le théorème d'obstruction Dual-Scale de `SocrateAI-Scientific-FrustratedOptimality` et les corollaires Lean `D1/D1b` donnent des bornes rigoureuses sur les codes GKP multimodes (avec une obstruction structurelle nouvelle à **3 modes, $d=6$**) et sur le crosstalk isotrope/évanescent des puces 2D.
3. **Fiabilité numérique des simulations de taux rares** (W3) : les auteurs de `DiSLOUTrajectories.jl` (`arXiv:2610.36067`) signalent explicitement (§3.2.1 et §3.3.3) la fragilité de la diagonalisation non-normale (suggérant eux-mêmes une **décomposition de Schur**) et l'absence de borne d'erreur sur trajectoire complète.
4. **Preuve formelle de correction de phase dans `schar-code`** (W4) : le `README.md` de `Alice-Bob-SW/schar-code` admet explicitement que la simulation classique ne vérifie **pas** la correction de phase de la version `delayed_mbu` (celle qui produit tous les tableaux de l'Annexe B de `arXiv:2610.37839`). Une preuve **Lean 4 inconditionnelle (Tier A)** lève ce doute pour Shor et FeMoco.

---

## 2. Note de transparence sur `sDPrg/deposit/25190802`

- Vérification effectuée le **2026-12-14** :
  - `https://zenodo.org/api/records/25190802` renvoie `404: The persistent identifier is not registered` (alors que les enregistrements voisins `25190800`, `25190808`, `25190829` datent bien du 14 déc. 2026 entre 12h09 et 12h19 UTC — il s'agit donc très probablement d'un brouillon Zenodo `/deposit/25190802` non publié ou d'un dépôt sous embargo/privé).
  - Aucune correspondance publique sur GitHub, arXiv ou IACR ePrint.
- **Action prévue dans le workflow** : jalon réservé **`Q2-00`** (audit et intégration immédiate dans cette étude dès que le PDF, le DOI publié ou l'URL accessible est fourni). Aucune hypothèse n'est formulée sur son contenu.

---

## 3. Audit technique et plan d'amélioration des 4 chantiers

### Chantier W1 — Optimisation « Dual-Scale Minimax Regret » (`frustopt`) pour `anb-estimator`

- **Cible upstream** : [`Alice-Bob-SW/anb-estimator`](https://github.com/Alice-Bob-SW/anb-estimator) (Rust + PyO3/Python + Qualtran, issu de `arXiv:2302.06639`, issue ouverte #1 : *« Estimate of time for LDPC addition? »*).
- **Diagnostic exact du code actuel (audité le 2026-12-14)** :
  - `src/qubit.rs` : `k1_k2: 1e-5` codé en dur ; aucun paramètre de saturation bit-flip $p_X^{\text{sat}}$ (alors que le bruit réel sature bien avant $e^{-2|\alpha|^2}$ à grand $|\alpha|^2$).
  - `src/code.rs` : uniquement `RepetitionCode` 1D (`p_threshold = 0.013`, $1/\kappa_2 = 100\text{ ns}$ figé), balayage entier naïf `distance ∈ {1,3,...,49}` × `alpha_sq ∈ {1,...,30}`, `pcx = 0.5 * exp(-2.0 * alpha_sq)`.
  - `src/factories.rs` : table précalculée (Table III de `arXiv:2302.06639`) couplée à $\kappa_1/\kappa_2 = 10^{-5}$.
  - Absent du code : **LDPC-cat** (`arXiv:2401.09541`, *Nature Comms.* 2025 ; `arXiv:2610.37839` App. C.8 ; `arXiv:2610.37840` §V.2) et **Elevator Codes** (`arXiv:2601.10786`, v2 sept. 2026).

- **Formulation mathématique rigoureuse (hygiène épistémique — voir `LL.md` LL-02)** :
  - *Piège évité* : contrairement au modèle jouet U5 de `frustopt` ($E_\alpha(R) = R/\sqrt{\alpha} + \sqrt{\alpha}/R$), le compromis physique d'un cat qubit entre phase-flips ($p_Z \propto (\kappa_1/\kappa_2)\,|\alpha|^{2\times 0{,}86}$) et bit-flips ($p_X \propto e^{-2|\alpha|^2} + p_X^{\text{sat}}$) **ne possède pas d'involution algébrique exacte $\alpha \leftrightarrow 1/\alpha$**. On ne revendique donc pas d'involution exacte ici.
  - *Transfert mathématique exact* : c'est la **fonctionnelle de regret minimax à deux étages** de `frustopt` qui s'applique exactement au problème industriel d'Alice & Bob (une puce Carbon/Oxygen est gravée des années avant la stabilisation finale des taux physiques, alors que $|\alpha|^2$ reste ajustable dynamiquement par micro-ondes) :
    $$\Phi_{\text{chip}}(\Lambda) := \inf_{\theta_{\text{fab}} \in \mathcal{A}_{\text{fab}}} \sup_{\lambda \in \Lambda} \left[ \log C_{\lambda}^{\star}(\theta_{\text{fab}}) - \log m_\lambda \right],$$
    où :
    - $\lambda = (\kappa_1/\kappa_2,\; p_X^{\text{sat}},\; \tau_{\text{cyc}}) \in \Lambda$ parcourt l'enveloppe d'incertitude matérielle (du régime mesuré Helium 2 $T_X \sim 44\text{ min}\text{–}4\text{ h}$ au régime asymptotique $p_X^{\text{sat}} \in [0, 10^{-11}]$) ;
    - $\theta_{\text{fab}} = (\text{famille QEC} \in \{\text{Rep}, \text{LDPC-cat}, \text{Elevator-Rep}, \text{Elevator-LDPC}\},\; d_{\text{in}},\; d_{\text{out}},\; N_{\text{fact}})$ est le design matériel figé à la fabrication ;
    - $C_{\lambda}^{\star}(\theta_{\text{fab}}) = \inf_{|\alpha|^2 \in [4, 30]} C_\lambda(\theta_{\text{fab}}, |\alpha|^2)$ est le coût (volume espace-temps ou qubits physiques sous contrainte de budget d'erreur) après réglage optimal en ligne de $|\alpha|^2$ ;
    - $m_\lambda = \inf_{\theta_{\text{fab}}, |\alpha|^2} C_\lambda(\theta_{\text{fab}}, |\alpha|^2)$ est l'optimum oracle au régime $\lambda$.
  - **Réserve obligatoire sur les Elevator Codes** : comme le rappellent Pappalardo et al. (`2610.37839`) et Shanahan–Ruiz (`2601.10786`), aucun jeu de portes logiques complet n'est encore conçu pour les Elevator Codes (seule la mémoire est simulée, et le facteur $+99\%$ / $12\,100$ qubits est une extrapolation). Dans notre modèle, la mémoire Elevator est **Tier L**, tandis que le facteur de surcoût des portes logiques est un paramètre explicite **Tier C** soumis à analyse de sensibilité.

- **Améliorations concrètes planifiées** :
  1. Généralisation continue de `CatQubit` : $(\kappa_1/\kappa_2, p_X^{\text{sat}}, 1/\kappa_2)$ + modèle paramétrique d'usines Toffoli / $|C_X C_X X\rangle$ calibré sur `2302.06639`, `2610.37839` et `2610.37840`.
  2. Nouveaux traits `ErrorCorrection` dans un prototype Rust compatible `anb-estimator` : `LdpcCatCode` (famille `[165+8ℓ, 34+2ℓ, 22]` de `2401.09541` et paramètres App. C.8 de `2610.37839`) et `ElevatorConcatCode` (`2601.10786`).
  3. Moteur de **frontière minimax robuste** (`frustopt` intégré) calculant $\Phi_{\text{chip}}(\Lambda)$ et identifiant les architectures de compromis (analogues à `m.c.c.` en 3D) sur trois benchmarks de référence : **RSA-2048** (`2610.37839`), **ECDLP-256** (`2610.37839`), et **FeMoco-54 / FeMoco-76** (`2610.37840`).
  4. **Validation croisée** : reproduction exacte des points publiés (22 593 / 49 649 / ~45 000 qubits pour RSA-2048 ; 6 808 / 11 192 / ~12 100 pour FeMoco-54) à tolérance pré-enregistrée avant tout calcul de compromis minimax.

---

### Chantier W2 — Optimalité universelle ($A_2, D_4, E_8$) & Obstruction Dual-Scale ($\Phi_6^{\mathrm{Sp}} > 0$) → Codes bosoniques multimodes & géométrie 2D des puces

- **Distinction physique fondamentale (voir `LL.md` LL-03)** :
  - Un **qubit de chat à 2 composantes** (cœur industriel actuel d'Alice & Bob) vit sur une constellation discrète 1D $\{|+\alpha\rangle, |-\alpha\rangle\}$ ; ce n'est **pas** un code de réseau GKP.
  - En revanche, les progrès 2026 sur l'optimalité universelle et la frustration Dual-Scale s'appliquent directement sur **deux axes complémentaires** pertinents pour Alice & Bob + Inria QUANTIC / Leverrier / SPEC-Saclay :

#### Axe W2-A : Codes bosoniques de réseau symplectique (GKP multimodes, $\mathbb{R}^{2m}$)
- Pour un code GKP à $m$ modes encodant un qudit de dimension $D$, le réseau stabilisateur $\Lambda \subset \mathbb{R}^{2m}$ est symplectiquement intégral ($\det \Lambda = D$, $\Lambda \subseteq \Lambda^\perp = \Omega \Lambda^*$).
- Comme la matrice symplectique canonique $\Omega$ est orthogonale ($\Omega \in O(2m) \cap \mathrm{Sp}(2m)$), $\|\Omega v\|_2 = \|v\|_2$ et donc $\Theta_{\Lambda^\perp}(\alpha) = \Theta_{\Lambda^*}(\alpha)$. La **formule de Poisson symplectique** coïncide exactement avec l'involution Dual-Scale de `FrustratedOptimality` :
  $$\Theta_{\Lambda}(\alpha) = \frac{1}{\det(\Lambda)\,\alpha^{m}}\,\Theta_{\Lambda^\perp}\!\left(\frac{1}{\alpha}\right).$$
  Sous canal de déplacement gaussien isotrope $\mathcal{N}_\sigma$, $\Theta_{\Lambda^\perp}$ contrôle la borne d'erreur logique / le recouvrement des pics dans l'espace de phase à toutes les échelles de bruit $\sigma > 0$.

- **Bilan exact par nombre de modes $m$ ($d = 2m$ pair !)** :
  | Modes $m$ | Dim. $d=2m$ | Réseau candidat | Autodual symplectique ? | Frustration $\Phi_{2m}^{\mathrm{Sp}}$ | Statut épistémique exact |
  |---|---|---|---|---|---|
  | **1** | 2 | $A_2$ (hexagonal GKP) | Oui (à similitude près) | $\Phi_2^{\mathrm{Sp}} = 0$ | **Tier L** parmi les réseaux (Montgomery 1988) ; **Tier A-cond / L-preprint** globalement (`openai/math` + unicité périodique Faulhuber–Petersen `arXiv:2611.06278`). |
  | **2** | 4 | $D_4$ (GKP 2-modes) | Oui (à similitude près) | $\Phi_4^{\mathrm{Sp}} \approx 0$ ($8{,}5\times 10^{-15}$ dans `frustopt` U3) | **Tier N / C** (optimalité universelle non démontrée dans la littérature, même parmi les réseaux). Pertinent pour les architectures à 2 modes couplés (`arXiv:2608.31154`). |
  | **3** | **6** | $E_6$ vs $E_6^*$ | **Non** ($\min|x|^2 = 1{,}6654$ vs $1{,}6012$ ; contact $72$ vs $54$) | **$\Phi_6^{\mathrm{Sp}} \ge \Phi_6 > 0$ (STRICTEMENT POSITIF !)** | **Nouveau résultat visé (Tier B certifié Arb + preuve Tier C/A)** : par le théorème d'obstruction Dual-Scale (`F7`), **aucun code GKP à 3 modes ne peut être optimal simultanément à petit et à grand bruit gaussien !** Recherche du réseau **symplectiquement isodual minimax** en $d=6$ via `frustopt` contraint à $\mathrm{Sp}(6, \mathbb{R})$. |
  | **4** | 8 | $E_8$ (GKP 4-modes) | Oui | $\Phi_8^{\mathrm{Sp}} = 0$ | **Tier L inconditionnel** (CKMRV, *Annals of Math.* 2022) — zéro dépendance aux preuves IA non relues. |

  *(Note : les dimensions impaires $d \in \{3, 5, 7\}$, dont le compromis `m.c.c.` en $d=3$ et Sarnak–Strömbergsson `arXiv:2609.17356`, ne correspondent pas à un espace de phase bosonique $\mathbb{R}^{2m}$, mais à la géométrie spatiale 3D de cavités / routage flip-chip 3D.)*

#### Axe W2-B : Géométrie physique 2D des puces cat-qubits (LDPC-cat / Carbon–Oxygen)
- À densité surfacique $\rho$ fixée de résonateurs supraconducteurs sur une puce 2D :
  1. **Crosstalk dipolaire $1/r^3$ (Riesz $s=3 > 2$)** : couvert par les corollaires Lean `D1/D1b` (`TriangularRiesz.triangular_riesz_optimal`, `latticeEnergy_riesz_lt_top`, **Tier A-cond**, et **Tier L** parmi les réseaux par Montgomery 1988). Valeur exacte (`frustopt` `out_epstein.txt`, $Z_L(s) = \sum |x|^{-2s}$ à $s = 3/2$) : $Z_{A_2}(1{,}5) = 8{,}892745$ vs $Z_{\mathbb{Z}^2}(1{,}5) = 9{,}033622$ (**−1,56 %** en volume ; **−11,1 %** pour $r^{-6}$ à $s=3$).
     - *Réserve physique obligatoire (`LL.md` LL-04)* : le couplage dipolaire entre résonateurs CPW *dans le plan* est anisotrope $(1 - 3\cos^2\theta)/r^3$ (non complètement monotone). La borne isotrope s'applique exactement aux **modes dipolaires verticaux hors-plan** (cavités coaxiales / stubs 3D / couplages verticaux flip-chip) et comme **majorant d'enveloppe isotrope** $\sum |J_{ij}| \le C_3 \sum r_{ij}^{-3}$.
  2. **Crosstalk micro-onde évanescent $e^{-r/\xi}$ (guide sous coupure / substrat blindé)** : à densité $\rho$ fixée, le réseau triangulaire $A_2$ maximise la distance minimale entre plus proches voisins d'un facteur exact $(2/\sqrt{3})^{1/2} \approx \mathbf{1{,}07457}$ (**+7,46 %**, théorème de Thue, **Tier L inconditionnel**). Dans un régime exponentiel $e^{-r/\xi}$ (avec $r/\xi \sim 5\text{–}10$), ce gain géométrique réduit le crosstalk au premier voisin de **30 % à 53 %** à surface de puce identique — tout en fournissant nativement une coordinence 6 compatible avec les codes LDPC-cat planaires (`2401.09541`).
  3. **Tâche vérifiable** : évaluer quantitativement (en taille finie $N$ avec bords ouverts, et sur les patchs réels de `2610.37839` App. C) le gain $A_2$ vs $\mathbb{Z}^2$ pour $1/r^3$, $K_0(r/\xi)$ (Yukawa 2D) et $e^{-r/\xi}$.

---

### Chantier W3 — Certification numérique (Schur ordonné + Enveloppes + Arb) pour `DiSLOUTrajectories.jl`

- **Cible upstream** : [`Alice-Bob-SW/DiSLOUTrajectories.jl`](https://github.com/Alice-Bob-SW/DiSLOUTrajectories.jl) (`arXiv:2610.36067v1`, Pacchioni, Mercurio, Winkel [Alice & Bob], Minganti, 26 oct. 2026).
- **Faiblesses explicitement reconnues dans le papier et confirmées par audit du code** :
  1. **Fragilité non-normale (§3.2.1 de `2610.36067`, `src/layer2.jl` & `src/layer3.jl`)** : la propagation diagonale repose sur $H_{\text{eff}}^{(g)} V = V \Lambda$ avec $G = V^\dagger V \neq I$. Même en Layer III où un QR fin $V_m = Q_m R_m$ orthonormalise la métrique des observables, la propagation $q(t) = R_m D_m(t) R_m^{-1} q(0)$ reste sujette à une perte de $\log_{10} \kappa(V_m)$ chiffres significatifs et échoue au voisinage d'un point exceptionnel (les auteurs écrivent littéralement : *« models with strongly ill-conditioned $V$ would require a different treatment (e.g., a Schur decomposition rather than a diagonalization) »*).
  2. **Absence de borne d'erreur globale de trajectoire (§3.3.3 de `2610.36067`)** : le critère de repli $r_m^{(g)}(\psi) = \|(I - P_m^{(g)})\psi\| \le r_{\text{tol}}$ ne borne que la distance trace d'une projection isolée, sans borner l'amplification cumulée par renormalisation, sélection de saut et dynamique non-normale.
  3. **Résolution de premier passage en queue rare (`src/first_passage.jl`)** : `_checked_quadratic` utilise un seuil heuristique `(16N+8)*eps(Float64)` + `_clamp01`, sans encadrement certifié lorsque $s(t)$ frôle la précision machine dans l'estimation de taux de bit-flip très rares ($p_X \sim 10^{-11}\text{–}10^{-15}$).
  4. **Mur $O(N^3)$ à grand nombre de photons** : pour $|\alpha|^2 \ge 20$ sur 2 modes ($N = N_a N_b \ge 1000$), la diagonalisation dense devient limitante par rapport au formalisme Quantics-MPS d'Alice & Bob (`arXiv:2605.27515`).

- **Améliorations concrètes planifiées** :
  1. **W3.1 — Dispatch hybride Diagonal / Schur ordonné** :
     - Décomposition de Schur complexe $H_{\text{eff}}^{(g)} = U^{(g)} T^{(g)} U^{(g)\dagger}$ ordonnée par taux de décroissance croissant $\gamma_j = -2\operatorname{Im}(T_{jj})$ (`ordschur!`).
     - Les $m$ premières colonnes $U_m^{(g)}$ engendrent un **sous-espace invariant exactement orthonormal** ($G = I$, $\kappa(U_m) = 1$, valable même *exactement* sur un point exceptionnel / bloc de Jordan).
     - Propagation dans Layer III : $q(t) = \exp(-i T_m^{(g)} t)\, q(0)$ sur la petite matrice triangulaire supérieure $m \times m$ (coût $O(m^3)$ ou $O(m^2)$ par récurrence de Parlett par blocs).
     - Politique hybride : chemin rapide diagonal si $\kappa(V_m) < \kappa_{\text{th}}$, bascule automatique vers **Schur ordonné** dès que $\kappa(V_m) \ge \kappa_{\text{th}}$ (zéro régression de vitesse dans les régimes bien conditionnés !).
  2. **W3.2 — Certificat a posteriori de trajectoire & premier passage par arithmétique de boules** :
     - Enveloppe d'amplification sur un segment sans saut $[0, \tau]$ à partir du défaut de normalité $\|T_m - \operatorname{diag}(T_m)\|_F$ (borne de Van Loan / norme logarithmique $\mu(-i H_{\text{eff}})$), inspirée des enveloppes validées `rusty-SUNDIALS` (Zenodo `24539567`).
     - Mode optionnel `:certified` dans `first_passage` (via `Arblib.jl` / `IntervalArithmetic.jl` + Krawczyk) produisant un encadrement rigoureux par intervalles du temps de saut $\tau$ sur les benchmarks critiques (résonateur de Kerr proche d'un point exceptionnel + cat dissipatif 2-modes de §5 de `2610.36067`).
  3. **W3.3 — Étude de faisabilité Krylov-Schur / Quantics-MPS (`arXiv:2605.27515`)** :
     - Calcul direct du sous-espace de Schur lent de dimension $m$ par Krylov-Schur sans former $H_{\text{eff}}^{(g)}$ dense $N\times N$, et spécification d'interface vers le format tensoriel Quantics-MPS.

---

### Chantier W4 — Vérification formelle Lean 4 **inconditionnelle (Tier A)** de `schar-code` (`delayed_mbu ≡ immediate_mbu`)

- **Cible upstream** : [`Alice-Bob-SW/schar-code`](https://github.com/Alice-Bob-SW/schar-code) (`arXiv:2610.37839` Shor RSA-2048 = 22 593 qubits, et primitive `Lookup`/`Phaseup` partagée avec `arXiv:2610.37840` FeMoco-54 = 6 808 qubits).
- **Angle mort reconnu dans `schar-code/README.md`** :
  > *« In the delayed version, the Lookup targets are freed dirty instead of being measured, and the merged Phaseups only carry their cost... The operation counts include these Phaseups, **but the classical simulation does not check the phase correctness of the delayed version.** »*
- **Atout stratégique majeur** :
  - Contrairement à QC Stream 1 (où chaque théorème Lean est **conditionnel** à `openai/math`), W4 vise un **théorème Lean 4 100 % inconditionnel (Tier A pur)** ne dépendant que de `{propext, Classical.choice, Quot.sound}` !
  - C'est une passerelle idéale vers l'**équipe QUACS du LMF (Univ. Paris-Saclay / ENS Paris-Saclay / Inria Saclay)** et l'équipe Algorithmes d'Alice & Bob (Pappalardo, Kroell, Gouzien, Londe).

- **Architecture de la preuve planifiée** :
  1. **W4.1 — Formalisation algébrique en Lean 4 (noyau pur)** :
     - Modèle d'états de base de calcul avec phase signée $|\psi\rangle = \sum_{a,y,t} c_{a,y}\, (-1)^{\phi(a,y)}\, |a, y, t\rangle$.
     - Définition des opérateurs élémentaires :
       - `Lookup(T)` : $|a, t\rangle \mapsto |a, t \oplus T(a)\rangle$ ;
       - Unitaire diagonal-en-cible $U_{\text{ctrl}}$ : $|a, y, t\rangle \mapsto |a, F(a, y, t), t\rangle$ (englobant `QQAdder`, `QCAdder`, `HalfCompare`, `CtrlXorK`, `MultiTargetCNOT` lorsque la cible $t$ n'est utilisée qu'en contrôle dans la base $Z$) ;
       - Mesure en base $X$ ($M_X$) sur $t$ de résultat $m \in \{0,1\}^n$ projetant et injectant la phase $(-1)^{\langle m, t\rangle}$ ;
       - `Phaseup(f)` : $|a\rangle \mapsto (-1)^{f(a)} |a\rangle$.
     - **Théorème cible `delayed_mbu_equiv_immediate_mbu`** :
       1. *Lemme de commutation $M_X$ / contrôles diagonaux* : retarder $M_X(t)$ après toute séquence de portes n'agissant sur $t$ que comme contrôle en base $Z$ préserve exactement les amplitudes et les phases relatives pour tout tirage de mesure $m$.
       2. *Lemme de fusion des `Phaseup`* : la composition de $k$ corrections `Phaseup` dépendant d'un même registre d'adresse $a$ (ou d'adresses dérivées de manière réversible sans modifier $a$) équivaut exactement à un unique `Phaseup` sur la parité XOR $a \mapsto \bigoplus_{j=1}^k \langle m_j, T_j(a)\rangle$.
       3. *Corollaire structurel* : équivalence exacte de phase entre `immediate_mbu` et `delayed_mbu` pour les 4 sous-routines de `schar-code` (`ComputeExponent`, `ComputeResidue`, `UnderflowPhasefix`, `AccumulateResidue`) sous les conditions de commutation vérifiables statiquement sur le graphe d'appels.
  2. **W4.2 — Auditeur statique Python / Qualtran (préconditions sur `schar-code`)** :
     - Script d'inspection des DAGs Qualtran dans `scharcode/bloqs/factoring/{delayed_mbu,immediate_mbu}/` vérifiant automatiquement que chaque registre `Lookup` libéré *dirty* respecte strictement les hypothèses du théorème Lean (aucune porte non-diagonale sur la cible avant sa libération ; conservation des registres d'adresse jusqu'au `Phaseup` fusionné ; comptage exact des $M_X$ et facteurs $1/2$ de `UnderflowPhasefix`).
     - *Kill criterion fructueux* : si l'auditeur découvre une sous-routine qui viole la précondition de commutation, soit on détecte un **vrai bug de phase dans `schar-code`** (contribution critique immédiate !), soit on raffine l'hypothèse algébrique.
  3. **W4.3 — Extension vers FeMoco (`arXiv:2610.37840`)** :
     - Vérifier si le même lemme couvre l'uncomputation par `Phaseup` des `SelectSwap` / `skew-tree QROM` avec ancilles *dirty* de `arXiv:2610.37840` (§V.1.2 & §V.2.2).

---

## 4. Correctifs rapides et passerelles inter-projets SocrateAI

En plus des 4 chantiers principaux, trois passerelles à faible coût amplifient immédiatement l'impact :

1. **`qiskit-alice-bob-provider` (quick win + pont QC Stream 1 P4)** :
   - Bug trivial ouvert (#81) : `ProcessorInstructionDurations.update()` *retourne* `NotImplementedError()` au lieu de le lever (`raise`).
   - Passerelle **QC1-P4** : brancher `check_reported_energy` (plancher énergétique Lean/Rust) comme callback Qiskit 2.x compatible avec `LogicalCatProcessor` et `PhysicalCatProcessor`.
   - Étude exploratoire (Tier C) sur `plugins/sk_synthesis.py` : évaluer la perte de biais causée par Solovay–Kitaev générique vs synthèse biais-préservante.
2. **`SocrateAI-Scientific-CryptoShield`** :
   - Ajouter dans le flux signé ECDSA-P384 (`feeds/cryptoshield_threat_feed_v1.json`) les jalons vérifiés Alice & Bob d'oct.–déc. 2026 (`arXiv:2610.37839` / `ePrint 2026/2665` : RSA-2048 en 22 593 qubits / 3,14 j sous $T_X \sim 100\text{ ans}$, ~45 000 qubits sous $T_X \sim 1{,}3\text{ h}$ + Elevator ; `secp256k1` en 29 588 qubits / 61,8 min), en conservant les réserves matérielles explicites (`VERIFIED_MATH` / `PREPRINT_UNREFEREED`).
3. **`SocrateAI-Scientific-FrustratedOptimality`** :
   - Réutiliser directement `rust/frustopt` (F7) et l'infrastructure Arb (Axe A2) pour prouver **$\Phi_6^{\mathrm{Sp}} \ge \Phi_6 > 0$** (W2-A) et extraire la bibliothèque générique de regret minimax pour `anb-estimator` (W1).

---

## 5. Stratégie de collaboration académique & open-source (Paris-Saclay / École Polytechnique / Alice & Bob)

Toute interaction externe est strictement gouvernée par la **Porte humaine `H-EXT`** (`program/GOAL.md`) : aucun PR, aucune issue publique, aucun e-mail ou préprint n'est envoyé par un agent seul.

### Approche en 3 paliers (crédibilité scientifique d'abord)

1. **Palier 1 — Preuves autonomes et reproductibles (avant tout contact)** :
   - Produire en interne deux livrables courts, autonomes, vérifiés par producteur ≠ vérificateur :
     - **(A)** Preuve Lean 4 inconditionnelle (`delayed_mbu ≡ immediate_mbu`) + rapport d'audit DAG sur `schar-code` (**W4**).
     - **(B)** Extension prototype Rust `anb-estimator` (LDPC-cat + Elevator + regret minimax $\Phi_{\text{chip}}$ reproduisant RSA-2048 & FeMoco-54) (**W1**).
   - *Pourquoi commencer par W4 + W1 ?* Ce sont des contributions qui résolvent des limites **explicitement documentées par Alice & Bob** (README `schar-code` ; issue #1 `anb-estimator`) sans imposer aucun coût d'adoption ni dépendance à des conjectures ouvertes.
2. **Palier 2 — Échanges scientifiques de proximité (Plateau de Saclay / IP Paris / Paris 15e)** :
   - **LMF / QUACS (Univ. Paris-Saclay / ENS Paris-Saclay / Inria Saclay)** : présenter **W4** (vérification Lean 4 des circuits Qualtran à uncomputation différée) pour relecture humaine et éventuelle co-publication.
   - **Inria Paris / QUANTIC (Mirrahimi, Leverrier, Sarlette) & Alice & Bob** : présenter **W2-A** ($\Phi_6^{\mathrm{Sp}} > 0$ pour codes GKP 3-modes et géométrie $A_2/D_4/E_8$) + **W3** (Schur ordonné et bornes de trajectoire pour `DiSLOUTrajectories.jl`) lors d'un séminaire Quantum-Saclay / IP Paris ou d'un échange technique direct.
   - **École Polytechnique (LIX / CMAP / Quantum-Saclay)** : ancrage méthodologique (arithmétique certifiée + vérification formelle + QEC), avec lien naturel vers les axes **PROQCIMA** et **QuBriC**.
3. **Palier 3 — Contributions upstream & valorisation ouverte** :
   - PRs propres et atomiques vers `Alice-Bob-SW/{anb-estimator, DiSLOUTrajectories.jl, schar-code, qiskit-alice-bob-provider}` (chacune approuvée via `H-EXT`).
   - Dépôt Zenodo + préprint conjoint (ou note technique SocrateAI avec comité de relecture humain) distinguant strictement les tiers **A**, **B**, **L**, **N**, **C**.

---

## 6. Références vérifiées (lues ou métadonnées vérifiées le 2026-12-14)

| Référence | Auteurs / Affiliation | Rôle dans QC Stream 2 |
|---|---|---|
| `arXiv:2302.06639` (*PRL* 131, 040602) | É. Gouzien et al. (Alice & Bob) | Base actuelle de `anb-estimator` (répétition + usines Toffoli). |
| `arXiv:2401.09541` (*Nat. Comms.* 16, 1040, 2025) | D. Ruiz, J. Guillaud, A. Leverrier, M. Mirrahimi, C. Vuillot | **LDPC-cat** en 2D (W1, W2-B). |
| `arXiv:2601.10786` (v2 sept. 2026) | P. Shanahan, D. Ruiz (Alice & Bob) | **Elevator Codes** par concaténation de deux codes classiques (W1). |
| `arXiv:2605.27515` (mai 2026) | Alice & Bob + CEA Grenoble / Pheliqs | Compression **Quantics-MPS** pour Lindblad bosonique (W3.3). |
| `arXiv:2607.20143` (juil. 2026) | Revue qubits à bruit biaisé | Synthèse codes cat / GKP / concaténation (W1, W2). |
| `arXiv:2608.31154` (v2 sept. 2026) | Alice & Bob / collaborateurs | Dissipation multi-photons via SQUID biaisé DC (swaps 4-vers-1, W2). |
| `arXiv:2609.17356` (sept. 2026) | *On Sarnak–Strömbergsson conjecture* | Séparation FCC/BCC 3D pour fonctions thêta (W2, pont `frustopt`). |
| `arXiv:2610.36067` (26 oct. 2026) | P. Pacchioni, A. Mercurio, P. Winkel (Alice & Bob), F. Minganti | **DiSLOU** (`DiSLOUTrajectories.jl`), limites §3.2.1 & §3.3.3 (W3). |
| `arXiv:2610.37839` / `ePrint 2026/2665` (v2 19 nov. 2026) | A. Pappalardo, D. Goudarzi, ..., A. Schrottenloher, É. Gouzien, V. Londe | **Shor RSA-2048** en 22 593 cat qubits / 3,14 j ; `schar-code` (W1, W4). |
| `arXiv:2610.37840` (v2 18 nov. / annonce 14 déc. 2026) | L. Kroell, H. Jacinto, ..., É. Gouzien, C. Vuillot, V. Londe | **FeMoco-54** en 6 808 cat qubits / 23,6 h (W1, W4). |
| `arXiv:2611.06278` (5 nov. 2026) | M. Faulhuber, P. Petersen (Univ. Vienne) | Unicité périodique de l'optimalité universelle de $A_2$ (W2-A, QC1). |
| `arXiv:1902.05438` (*Annals of Math.* 2022) | H. Cohn, A. Kumar, S. Miller, D. Radchenko, M. Viazovska | Optimalité universelle inconditionnelle de $E_8$ et $\Lambda_{24}$ (W2-A). |
| `github.com/xaviercallens/SocrateAI-Scientific-FrustratedOptimality` | X. Callens / SocrateAI Lab (màj 14 déc. 2026) | Cadre Dual-Scale, `rust/frustopt`, théorème d'obstruction $\Phi_d > 0$ (W1, W2). |
