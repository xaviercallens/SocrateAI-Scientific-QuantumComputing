# QC Stream 2 — Workflow : Dual-Scale, optimalité universelle & vérification formelle pour Alice & Bob

**Statut (2026-12-14) :** **préparé, non implémenté.**
- Phase **QC2-P0** (étude, roadmap, gouvernance multi-agents, goals, pré-enregistrements stubs) : ✅.
- Phases **QC2-P1 à QC2-P5** : ⛔ **non démarrées** (aucun code Lean, Rust, Julia ou Python écrit à dessein).

Documents d'entrée :
- [`QC_STREAM2_ALICE_BOB_STUDY.md`](QC_STREAM2_ALICE_BOB_STUDY.md) : étude scientifique, audit des dépôts `Alice-Bob-SW`, positionnement Paris-Saclay / École Polytechnique ;
- [`ROADMAP.md`](ROADMAP.md) : planification globale par vagues (QC1 + QC2) ;
- [`../AGENTS.md`](../AGENTS.md) : règles dures, tiers épistémiques, matrice des agents ;
- [`../program/GOAL.md`](../program/GOAL.md) et [`../program/LOOP.md`](../program/LOOP.md) : échelons, vérificateurs indépendants, boucle autoresearch.

> **Règle absolue** : chaque phase s'ouvre par un fichier de pré-enregistrement `prereg/QC2-Pn.json` commité **et tagué `prereg/qc2-Pn`** *avant* la première ligne de code. Tout échec de contrôle négatif ou de critère d'arrêt (*kill criterion*) est consigné dans [`../LL.md`](../LL.md).

---

## QC2-P0 — Préparation et cadrage ✅ (présent jalon)

- Audit en lecture seule de `Alice-Bob-SW/{anb-estimator, DiSLOUTrajectories.jl, schar-code, qiskit-alice-bob-provider}` et des publications 2026 (`2610.37839`, `2610.37840`, `2610.36067`, `2601.10786`, `2605.27515`, `2611.06278`, `2609.17356`).
- Audit de l'identifiant `sDPrg/deposit/25190802` (404 public Zenodo au 2026-12-14 ; jalon `Q2-00` ouvert en attente du lien publié).
- Rédaction de l'étude, de la roadmap, de la gouvernance multi-agents (`AGENTS.md`, `GEMINI.md`, `.agent/rules/`), des objectifs (`program/GOAL.md`) et de la boucle (`program/LOOP.md`).
- **Hors périmètre de QC2-P0 (volontairement non fait)** : fichiers `.lean`, crates Rust, code Julia, scripts Python d'audit, forks/PRs sur `Alice-Bob-SW`, dépôt Zenodo, prise de contact externe.

---

## QC2-P1 — Chantier W4 : Vérification formelle Lean 4 de `schar-code` (`delayed_mbu ≡ immediate_mbu`) ⛔

**Tier visé :** **A inconditionnel** (zéro dépendance à `openai/math` ; axiomes ⊆ `{propext, Classical.choice, Quot.sound}`).  
**Agent producteur :** `T1-Lean-Prover` · **Agent vérificateur :** `T1-Verifier` (modèle distinct).

### Tâches
- **W4.1 — Modèle algébrique Lean 4 figé** (`lean/CatCircuits/DelayedMBU.lean`, énoncés verrouillés avant preuve) :
  - Représentation formelle des registres $(a, y, t)$ sur $\mathbb{F}_2$-vecteurs avec phase signée $(-1)^{\phi(a,y)}$.
  - Définition de `Lookup`, des unitaires diagonaux-en-cible (`DiagCtrlOp`), de la mesure $M_X$ avec kickback $(-1)^{\langle m, t\rangle}$, et de `Phaseup`.
  - Énoncé et preuve des trois théorèmes :
    1. `mx_commutes_diag_ctrl` (commutation exacte d'une mesure $M_X$ différée avec tout contrôle en base $Z$) ;
    2. `phaseup_merge_xor` (fusion de $k$ corrections `Phaseup` en une unique parité XOR sur le registre d'adresse) ;
    3. `delayed_mbu_phase_equiv` (équivalence d'amplitude et de phase entre `immediate_mbu` et `delayed_mbu` sous précondition de commutation).
- **W4.2 — Auditeur statique DAG Python/Qualtran** (`solvers/schar_audit/audit_mbu.py`) :
  - Parcours des graphes d'appels de `scharcode.bloqs.factoring.{delayed_mbu,immediate_mbu}` (`ComputeExponent`, `ComputeResidue`, `UnderflowPhasefix`, `AccumulateResidue`).
  - Vérification automatisée de 3 invariants : (i) aucune porte non-diagonale sur un registre cible de `Lookup` avant libération *dirty*, (ii) conservation du registre d'adresse jusqu'au `Phaseup` fusionné, (iii) concordance exacte entre `paper_op_counts` (`costs.py`) et les $M_X$ / facteurs $1/2$ attendus.
  - **Contrôle négatif obligatoire** : injecter une porte $H$ synthétique sur une cible *dirty* avant `Phaseup` et vérifier que l'auditeur échoue en mode *fail-closed* (détection 100 %).
- **W4.3 — Étude de portabilité FeMoco (`arXiv:2610.37840`)** :
  - Vérifier si les `SelectSwap` à ancilles *dirty* (§V.1.2, §V.2.2 de `2610.37840`) satisfont les mêmes préconditions de `delayed_mbu_phase_equiv`.

### Stub de pré-enregistrement (`prereg/QC2-P1.json`)
- **Hypothèse (H)** : les 3 théorèmes compilent sans `sorry` sous Lean 4.34.1 (`#print axioms` ⊆ `{propext, Classical.choice, Quot.sound}`), et l'auditeur DAG valide les 4 sous-routines de `schar-code` tout en rejetant 100 % des contrôles négatifs injectés.
- **Critère d'arrêt (Kill)** : une sous-routine réelle de `schar-code` viole la précondition de commutation sans contre-mesure de phase (auquel cas : arrêt immédiat, vérification manuelle d'un éventuel bug réel dans `schar-code`, entrée dans `LL.md`), **ou** impossibilité de typer l'équivalence sans axiome non standard.

---

## QC2-P2 — Chantier W1 : Dual-Scale Minimax Regret (`frustopt`) pour `anb-estimator` ⛔

**Tier visé :** **N / B** (reproduction exacte des points publiés + enveloppe minimax reproductible en Rust ; sensibilité Elevator en **Tier C**).  
**Agent producteur :** `T1-Rust-Estimator` · **Agent vérificateur :** `T1-Verifier` (réimplémentation indépendante Python/Arb sur grille de contrôle).

### Tâches
- **W1.1 — Modèle physique paramétrique continu** (`solvers/cat_minimax/`, crate Rust compatible traits `resource_estimator` de `anb-estimator`) :
  - Remplacer $\kappa_1/\kappa_2 = 10^{-5}$ et $1/\kappa_2 = 100\text{ ns}$ figés par `CatQubitParams { k1_k2, px_sat, inv_kappa2_ns }` + modèle continu $|\alpha|^2 \in [4, 30]$.
  - Modèle paramétrique d'usines Toffoli / $|C_X C_X X\rangle$ vérifié sur Table III de `2302.06639` et Table I de `2610.37840`.
- **W1.2 — Codes `LdpcCatCode` & `ElevatorConcatCode`** :
  - `LdpcCatCode` : familles 2D de `arXiv:2401.09541` (`[165+8ℓ, 34+2ℓ, 22]`) et loi d'échelle de `arXiv:2610.37839` App. C.8 / `arXiv:2610.37840` §V.2.
  - `ElevatorConcatCode` : loi mémoire de `arXiv:2601.10786` (**Tier L**) + paramètre explicite $\gamma_{\text{gate}} \ge 1$ de surcoût de portes logiques (**Tier C**, car aucun jeu de portes logiques Elevator n'est publié).
- **W1.3 — Calibration & contrôles de reproduction** :
  - Contrôle C1 : reproduction bit-pour-bit de la suite `tests/paper_examples.rs` de `anb-estimator` dans le cas limite `RepetitionCode` + $p_X^{\text{sat}} = 0$.
  - Contrôle C2 : reproduction dans une marge pré-enregistrée ($\le 5\%$ sur le nombre de qubits physiques) des points publiés : RSA-2048 (49 649 rep-cat ; 22 593 LDPC-cat ; ~45 000 Elevator-1h) et FeMoco-54 (11 192 rep-cat ; 6 808–7 164 LDPC-cat ; ~12 100 Elevator $p_X=10^{-11}$).
- **W1.4 — Optimisation Dual-Scale Minimax Regret $\Phi_{\text{chip}}(\Lambda)$** :
  - Port de la logique minimax de `rust/frustopt` : recherche du design matériel $\theta_{\text{fab}}^\star$ minimisant le pire regret relatif $\sup_{\lambda \in \Lambda} [\log C_\lambda^\star(\theta_{\text{fab}}) - \log m_\lambda]$ sur l'intervalle $\Lambda$ (du mesuré Helium 2 $T_X \sim 1\text{ h}$ à l'asymptotique $T_X \sim 100\text{ ans}$).
  - Sortie : courbe de Pareto robuste vs optimum ponctuel fragile pour RSA-2048, ECDLP-256 et FeMoco-54/76.

### Stub de pré-enregistrement (`prereg/QC2-P2.json`)
- **Hypothèse (H)** : le modèle paramétrique reproduit les 6 points publiés à $\le 5\%$ et l'architecture minimax $\theta_{\text{fab}}^\star$ réduit le pire regret en volume espace-temps sur $\Lambda$ d'au moins $20\%$ par rapport à l'architecture optimisée au seul point asymptotique $p_X^{\text{sat}} = 0$.
- **Critère d'arrêt (Kill)** : écart $> 5\%$ sur la reproduction des points publiés de `2610.37839` ou `2610.37840` (signifiant une erreur de modèle d'architecture), **ou** $\Phi_{\text{chip}}$ trivial ($\le 1\%$ de différence entre designs — rendant l'approche minimax sans intérêt pratique).

---

## QC2-P3 — Chantier W3 : Certification numérique pour `DiSLOUTrajectories.jl` ⛔

**Tier visé :** **B** (encadrements certifiés de premier passage & bornes d'erreur de trajectoire) + **N** (benchmarks de performance Julia).  
**Agent producteur :** `T1-Julia-DiSLOU` · **Agent vérificateur :** `T1-Verifier` (vérification indépendante contre solution exacte équation maîtresse / `Arblib.jl`).

### Tâches
- **W3.1 — Prototype Schur ordonné hybride (`solvers/dislou_schur/`)** :
  - Décomposition de Schur complexe ordonnée $H_{\text{eff}}^{(g)} = U^{(g)} T^{(g)} U^{(g)\dagger}$ (`ordschur!` par $\gamma_j = -2\operatorname{Im} T_{jj}$ croissant).
  - Propagation Layer III par $\exp(-i T_m^{(g)} t) q(0)$ avec $G = I$ exact ; bascule automatique Diagonal ↔ Schur sur seuil de conditionnement $\kappa(V_m) \ge \kappa_{\text{th}}$.
  - **Test critique (point exceptionnel)** : construire un modèle dissipatif à 2 modes / Kerr réglé au voisinage d'un point exceptionnel où $\kappa(V) > 10^9$ (où la Layer II actuelle avertit ou avorte) et mesurer la précision vs équation maîtresse exacte.
- **W3.2 — Borne a posteriori de trajectoire & premier passage certifié** :
  - Dériver et implémenter la borne d'amplification d'erreur sur segment sans saut via le défaut de normalité $\|T_m - \operatorname{diag}(T_m)\|_F$ (comblant §3.3.3 de `2610.36067`).
  - Implémenter un solveur `:certified` de premier passage $s(t) = u$ par arithmétique de boules (`Arblib.jl` / `IntervalArithmetic.jl` + Krawczyk) vérifiant qu'aucun faux saut ni troncature silencieuse ne biaise le taux de bit-flip rare du cat dissipatif 2-modes (§5 de `2610.36067`).
- **W3.3 — Spécification Krylov-Schur / Quantics-MPS (`arXiv:2605.27515`)** :
  - Note d'architecture + benchmark de complexité mémoire/temps pour $|\alpha|^2 \in \{10, 20, 30\}$ comparant diagonalisation dense $O(N^3)$, Schur partiel par Krylov-Schur (opérateur creux) et projection sur MPO Quantics.

### Stub de pré-enregistrement (`prereg/QC2-P3.json`)
- **Hypothèse (H)** : (i) en régime bien conditionné ($\kappa(V) < 10^4$), le dispatch hybride n'introduit aucun surcoût ($< 5\%$ vs DiSLOU de base) ; (ii) près d'un point exceptionnel ($\kappa(V) \ge 10^8$), Schur ordonné conserve une erreur relative sur $\langle n(t) \rangle$ et le taux de commutation $< 10^{-4}$ là où la diagonalisation échoue ou dérive $> 10^{-2}$ ; (iii) le mode `:certified` encadre 100 % des temps de saut testés avec borne d'amplification non triviale.
- **Critère d'arrêt (Kill)** : surcoût du chemin Schur $> 10\times$ même pour $m \le 20$ **sans** gain de précision mesurable sur les systèmes cat-qubits 2-modes réalistes, **ou** borne d'amplification systématiquement $> 1$ (vacante) sur tous les segments sans saut.

---

## QC2-P4 — Chantier W2 : Obstruction Dual-Scale symplectique ($\Phi_6^{\mathrm{Sp}} > 0$) & Crosstalk 2D $A_2$ ⛔

**Tier visé :** **B** (certificat Arb de $\Phi_6^{\mathrm{Sp}} \ge \Phi_6 > 0$) + **A-cond / L** (crosstalk $1/r^3$ & Thue $+7{,}46\%$) + **N** (simulations finies-$N$).  
**Agent producteur :** `T1-Bosonic-Geometer` · **Agent vérificateur :** `T1-Verifier` (double calcul indépendant Arb + audit physique de l'anisotropie CPW).

### Tâches
- **W2.1 — Preuve & certification Arb de l'obstruction GKP à 3 modes ($\Phi_6^{\mathrm{Sp}} > 0$)** :
  - Formaliser la coïncidence exacte $\Theta_{\Lambda^\perp} = \Theta_{\Lambda^*}$ pour tout réseau symplectique $\Lambda \subset \mathbb{R}^{2m}$.
  - Établir la chaîne d'inégalités $\Phi_6^{\mathrm{Sp}} \ge \Phi_6 > 0$ (s'appuyant sur l'unicité de $E_6$ comme réseau le plus dense en $d=6$ — Tier L Blichfeldt/Conway–Sloane — et la séparation stricte entre $\min |x|^2(E_6)$ et $\min |y|^2(E_6^*)$) avec **borne inférieure strictement positive certifiée par Arb** (en réutilisant l'infrastructure de l'Axe A2 de `FrustratedOptimality`).
  - Lancer `frustopt` contraint aux réseaux symplectiquement intégraux de $\mathbb{R}^6$ ($\mathrm{Sp}(6, \mathbb{R})$) pour identifier le **réseau GKP 3-modes minimax** (candidat symplectiquement isodual) et le comparer à $A_2^3$ et $E_6$-symplectisé sous canal de déplacement gaussien $\mathcal{N}_\sigma$ sur $\sigma \in [0{,}15,\; 0{,}60]$.
- **W2.2 — Vérification 2-modes ($D_4$) et 4-modes ($E_8$)** :
  - Tableau comparatif unifié $m \in \{1, 2, 3, 4\}$ reliant $\Phi_{2m}^{\mathrm{Sp}}$, borne thêta d'erreur logique GKP et statut épistémique exact (Tier L inconditionnel pour $E_8$, Tier L réseaux / A-cond global pour $A_2$, Tier N/C pour $D_4$, Tier B obstruction pour $d=6$).
- **W2.3 — Crosstalk 2D sur puce LDPC-cat / flip-chip ($A_2$ vs $\mathbb{Z}^2$)** :
  - Calculs exacts en géométrie finie ($N \in \{64, 256, 758, 2000\}$ qubits, correspondant aux patchs `2401.09541` et à la feuille de route Carbon 2030) pour :
    1. potentiel dipolaire $1/r^3$ (mode vertical flip-chip / enveloppe isotrope ; anisotropie CPW documentée séparément comme contrôle négatif !) ;
    2. potentiel micro-onde évanescent $e^{-r/\xi}$ et Yukawa 2D $K_0(r/\xi)$ pour $\xi / a \in [0{,}1,\; 1{,}0]$ (exploitant le gain Thue $+7{,}46\%$ sur $r_{\min}$).
  - Évaluation de la compatibilité topologique avec le graphe de parité des codes LDPC-cat cellulaires (`2401.09541`, degré 4–6).

### Stub de pré-enregistrement (`prereg/QC2-P4.json`)
- **Hypothèse (H)** : (i) Arb certifie une borne inférieure explicite $\Phi_6^{\mathrm{Sp}} \ge t_6 > 0$ ; (ii) le réseau GKP 3-modes minimax réduit le pire écart log-thêta sur $\alpha \in [1/4, 4]$ par rapport à $A_2^3$ et à $E_6$ ; (iii) sur puce 2D de $N=758$ qubits à densité fixe, $A_2$ réduit le crosstalk évanescent premier voisin d'au moins $25\%$ pour $a/\xi \ge 4$ sans augmenter le degré physique au-delà de 6.
- **Critère d'arrêt (Kill)** : si la borne Arb de $\Phi_6$ échoue à exclure 0 dans le budget fixé (rapporter le volume non couvert), **ou** si l'anisotropie CPW réelle inverse l'avantage de $A_2$ sur $\mathbb{Z}^2$ pour des orientations standards (auquel cas restreindre strictement la recommandation aux géométries coaxiales / flip-chip 3D et le documenter dans `LL.md`).

---

## QC2-P5 — Packaging, passerelles QC1 / CryptoShield & Outreach Saclay / Alice & Bob ⛔

**Verrouillé par la Porte humaine `H-EXT`.**

- **W5.1 — Passerelles internes** :
  - Synchronisation de `docs/LITERATURE_REVIEW.md` (QC1) avec `2611.06278` (Faulhuber–Petersen) et `2609.17356` (Sarnak–Strömbergsson).
  - Proposition de mise à jour du feed `SocrateAI-Scientific-CryptoShield` (`arXiv:2610.37839` / `ePrint 2026/2665`).
  - Correctif préparé localement pour `qiskit-alice-bob-provider` #81 + callback `check_reported_energy` (QC1-P4.2).
- **W5.2 — Dossiers techniques & PRs upstream (après `H-EXT`)** :
  - PR 1 : `Alice-Bob-SW/schar-code` (ou dépôt compagnon lié) — preuve Lean 4 `delayed_mbu` + auditeur DAG (**W4**).
  - PR 2 : `Alice-Bob-SW/anb-estimator` — `CatQubitParams` + `LdpcCatCode` + `ElevatorConcatCode` + mode `--robust-regime` (**W1**, lien issue #1).
  - PR 3 : `Alice-Bob-SW/DiSLOUTrajectories.jl` — Schur ordonné hybride + diagnostics de conditionnement / premier passage certifié (**W3**).
  - Note de recherche conjointe **Saclay / LMF / QUANTIC / IP Paris** : W4 (LMF–QUACS) et W2-A (Inria Paris / QUANTIC).

---

## Hors périmètre de QC2-P0 (rappel)

Aucun fichier `.lean`, aucun `Cargo.toml` / `.rs`, aucun `.jl`, aucun script d'audit `.py`, aucun fork GitHub, aucune PR/issue externe et aucun dépôt Zenodo ne sont créés avant passage explicite de la porte humaine `H-GO-1` et dépôt des `prereg/QC2-Pn.json`.
