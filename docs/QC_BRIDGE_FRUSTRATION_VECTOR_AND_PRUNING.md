# Document de Pont Intégré (`QC-BRIDGE-1`) — Vecteur de Frustration $(A_2, D_4, E_8, \Lambda_{24}, \text{Niemeier}_{24})$, Möbius de Frustration, Élagage Quantique Certifié & Regroupement de Trajectoires $s \cdot E_8$

**Statut :** Document interne SocrateAI Lab intégré au programme `SocrateAI-Scientific-QuantumComputing` (`15 décembre 2026`). **Rien n'est envoyé à un tiers** (`H-EXT`, `H-PUB`, `H-GCP` fermées).
**Pré-enregistrement scellé :** [`prereg/QC-BRIDGE-1.json`](../prereg/QC-BRIDGE-1.json) (`tag: prereg/qc-bridge-1`).
**Artefacts exécutés :**
- **Lean `v4.34.1` (`QB-01`, `proposed tier A — awaiting H-TIER`) :** [`lean/CatCircuits/FrustrationBridgePruning.lean`](../lean/CatCircuits/FrustrationBridgePruning.lean) (`16/16` théorèmes audités, `0 sorry`, `0 native_decide`, dépendances axiomatiques $\subseteq \{\texttt{propext}, \texttt{Classical.choice}, \texttt{Quot.sound}\}$).
- **Solveur Arb 256 bits + rationnels exacts (`QB-02..QB-04`, `proposed tier B / N — awaiting H-TIER`) :** [`solvers/frustration_bridge/frustration_vector_and_pruning.py`](../solvers/frustration_bridge/frustration_vector_and_pruning.py), reçu scellé [`out_qc_bridge_1_report.json`](../solvers/frustration_bridge/out_qc_bridge_1_report.json) (`SHA-256: bba35edf71673ed288ffbb17ad89dab0419b2800975e68fe2b19feaefaccea6e`), tests [`test_frustration_bridge.py`](../solvers/frustration_bridge/test_frustration_bridge.py) (suite #11 de [`real_local_checks.py`](../solvers/quantumlm_loop/real_local_checks.py)).

---

## 1. Hygiène conceptuelle : trois notions distinctes de « frustration » à ne jamais confondre

Conformément à la Règle 7 de [`AGENTS.md`](../AGENTS.md) et aux §1–§2 du document de pont, ce dépôt manipule trois objets mathématiques distincts portant le nom de « frustration ». Aucun théorème ne les identifie :

| Objet | Symbole & définition | Valeur sur $(A_2, E_8, \Lambda_{24})$ | Rôle dans ce dépôt & Tier |
|---|---|---|---|
| **1. Regret minimax d'échelle fonctionnel** (`frustopt`) | $\Phi_d(\Lambda) = \inf_\theta \sup_{\alpha \in \Lambda} [\log C_\alpha(\theta) - \log m_\alpha]$ | $\Phi_2(A_2) = \Phi_8(E_8) = \Phi_{24}(\Lambda_{24}) = 0$ (optimalité universelle CKMRV), tandis que $\Phi_6^{\mathrm{amb,Sp}} \ge 0{,}48461653 > 0$ | Compromis physique multi-régimes des cat qubits (`QC2-W1`) et obstruction symplectique GKP 3 modes (`QC2-W2`) — **Tier B / L** |
| **2. Échappement arithmétique des zéros d'Epstein** (`FrustratedOptimality` F1) | $\varphi(L) = \sup_{Z_L(\rho)=0} \mathrm{Re}\,\rho - \frac{d}{2}$ (échappement dans le demi-plan de convergence absolue $\mathrm{Re}\,s > d/2$) | Sous GRH : $\varphi(A_2) = -\frac{1}{2}$, $\varphi(E_8) = -\frac{1}{2}$ ; **mais** $\varphi(\Lambda_{24}) \in [0{,}458999,\, 1{,}411070] > 0$ | Sépare la structure multiplicative en produit d'Euler unique ($A_2, D_4, E_8$) de la différence de deux produits d'Euler ($\Lambda_{24}$ et les 23 autres réseaux de Niemeier) — **Tier B** (certificats Arb) / **Tier C** (conjecture Hecke) |
| **3. Double échelle IR/UV ($K3 \times T^2$)** | Tension entre point de piégeage IR et attracteur UV (`766` racines contre `924`) | Seul point commun établi : apparition géométrique de $A_2$ des deux côtés | **Tier C strict** : aucun théorème ne relie $\varphi(L)$ ou $\kappa(L)$ au couple `766 / 924` |

> **Clarification mathématique majeure :** Le réseau de Leech $\Lambda_{24}$ est simultanément **universellement optimal** au sens analytique ($\Phi_{24}(\Lambda_{24}) = 0$, Cohn–Kumar–Miller–Radchenko–Viazovska, *Ann. of Math.* 196, 2022, Tier L) **et arithmétiquement frustré** au sens d'Epstein ($\varphi(\Lambda_{24}) \ge 0{,}458999 > 0$, Tier B), car l'espace des formes paraboliques $S_{12}(\mathrm{SL}_2(\mathbb{Z})) = \mathbb{C}\Delta$ est de dimension $1 \neq 0$ en poids $12$ alors que $S_4(\mathrm{SL}_2(\mathbb{Z})) = \{0\}$ en poids $4$ ($E_8$).

---

## 2. Re-certification Arb 256 bits de $\sigma^\star$ et Transition de Phase sur les 24 Réseaux de Niemeier (`QB-01` & `QB-02`)

### 2.1 Borne supérieure de dominance $\sigma^\star$ pour Leech (§3 & §5.1 — Kill criterion `NC-QB-01`)

Pour $Z_{\Lambda_{24}}(s) = \sum_{x \in \Lambda_{24}\setminus\{0\}} (\|x\|^2/2)^{-s} = \sum_{n \ge 2} a(n)\,n^{-s} = \frac{65520}{691}\bigl(\zeta(s)\zeta(s-11) - L(\Delta, s)\bigr)$, la fonction normalisée $h(\sigma) = \frac{Z_{\Lambda_{24}}(\sigma)}{a(2)2^{-\sigma}} - 1 = \sum_{n \ge 3} \frac{a(n)}{a(2)}(n/2)^{-\sigma}$ ($a(n) \ge 0$, $a(2) = 196560$) est strictement décroissante sur $(12, +\infty)$. L'unique racine $\sigma^\star$ de $Z_{\Lambda_{24}}(\sigma) = 2 a(2) 2^{-\sigma}$ interdit tout zéro dans $\mathrm{Re}\,s > \sigma^\star$.

En bornant rigoureusement la queue de $L(\Delta, \sigma)$ à $N = 1800$ par l'inégalité de Ramanujan–Petersson prouvée par Deligne (*Publ. Math. IHÉS* 43, 1974, Tier L : $|\tau(n)| \le d(n) n^{11/2} \le 2 n^6 \implies \sum_{n > N} |\tau(n)| n^{-\sigma} \le \frac{2 N^{7-\sigma}}{\sigma - 7} \le 4{,}59 \times 10^{-22}$) dans `python-flint` (`256` bits) et par rejeu indépendant `mpmath` (`100` dps, $N = 2200$) :

| Quantité | Boule certifiée Arb (`256` bits) | Rejeu `mpmath` (`100` dps) | Écart $|\Delta|$ (seuil kill `1e-6`) |
|---|---|---|---|
| **Seuil de dominance complet $\sigma^\star_Z$** | `13.41106970566101866546705 ± 1.0e-19` | `13.41106970566101866546705` | **`4.16e-54`** (`PASS`) |
| **Seuil primitif $\sigma^\star_P$ ($Z/\zeta(2s)$)** | `13.41106968802629115383502 ± 1.0e-19` | `13.41106968802629115383502` | **`< 1e-50`** (`PASS`) |
| **Encadrement certifié de $\varphi(\Lambda_{24})$** | **$[0{,}458999084,\; 1{,}411069706]$** | *(via 11e zéro certifié Krawczyk $\mathrm{Re}\,\rho_{11} \approx 12{,}459000 + 147{,}952319\,i$)* | Tier B (`proposed`) |

En complément (§5.5), le théorème Lean 4 [`leech_finite_N6_dominance_at_sigma14`](../lean/CatCircuits/FrustrationBridgePruning.lean#L126-L133) certifie au noyau (sans `native_decide`, avec `tauSmall` prouvé égal au produit de Jacobi $q(1 - 3q + 5q^3)^8 \bmod q^7$ par [`tauSmall_matches_jacobi_delta`](../lean/CatCircuits/FrustrationBridgePruning.lean#L83-L91)) la dominance entière à $N = 6$ fini en $\sigma = 14$.

### 2.2 Test falsifiable sur les 24 réseaux de Niemeier (§4 & §5.2 — Seuil d'Eisenstein $N_{\mathrm{roots}} = \frac{65520}{691} \approx 94{,}819$)

En poids $12$ et niveau $1$, $\Theta_{L_k} = E_{12} + c_k \Delta$ avec $c_k = N_{\mathrm{roots}}(L_k) - \frac{65520}{691}$.
1. **Non-propriété de Hecke au noyau Lean 4 :** [`niemeier_cusp_coeff_never_zero`](../lean/CatCircuits/FrustrationBridgePruning.lean#L24-L27) prouve $\forall N_{\mathrm{roots}} \in \mathbb{N},\; 691 \cdot N_{\mathrm{roots}} \neq 65520$. Aucun des 24 réseaux de Niemeier ($N_{\mathrm{roots}} = 24 h$) n'est forme propre de Hecke.
2. **Séparation en deux régimes autour de $\frac{65520}{691} \approx 94{,}8191$ :** Sur $\mathrm{Re}\,s \ge 12$, l'équation $Z_{L_k}(s) = 0$ équivaut à
   $$\zeta(s - 11) = W_k(s) := w_k\,\frac{L(\Delta, s)}{\zeta(s)}, \qquad w_k := 1 - \frac{691}{65520}\,N_{\mathrm{roots}}(L_k) \neq 0.$$
   En arithmétique de boules Arb 256 bits, $\left|\frac{L(\Delta, s)}{\zeta(s)} - 1\right| \le 0{,}00668$ uniformément sur tout le demi-plan $\mathrm{Re}\,s \ge 12$ : pour **chacun des 24 réseaux de Niemeier**, la cible $W_k(s)$ reste confinée dans un disque compact ne contenant pas $0$ autour de $w_k \neq 0$. Par le théorème de distribution de valeurs de Bohr (1911) combiné au théorème de Rouché, $\varphi(L_k) > 0$ analytiquement pour les 24 réseaux, mais avec une transition brutale :
   - **Régime sous-seuil en phase ($N_{\mathrm{roots}} < 94{,}82$, $w_k > 0$, 3 réseaux) — Zéros explicites certifiés par contraction de Krawczyk complexe en Arb :**
     - $\Lambda_{24}$ ($N_{\mathrm{roots}} = 0, w = +1{,}0000$) : zéros simples uniques certifiés dans $B(12{,}38401495 + 23{,}32995957\,i,\, 10^{-7})$ et $B(12{,}45900008 + 147{,}95231935\,i,\, 10^{-6}) \implies \mathbf{\varphi(\Lambda_{24}) \ge 0{,}458999084}$.
     - $24 A_1$ ($N_{\mathrm{roots}} = 48, w = +0{,}49377$) : zéro simple unique certifié dans $B(12{,}36622403 + 14{,}00819277\,i,\, 10^{-6}) \implies \mathbf{\varphi(24 A_1) \ge 0{,}366223028}$.
     - $12 A_2$ ($N_{\mathrm{roots}} = 72, w = +0{,}24066$) : zéro simple unique découvert par alignement diophantien simultané LLL sur les 12 premiers nombres premiers et certifié par Krawczyk 192 bits dans $B(12{,}01952522 + 12140638{,}44180543\,i,\, 10^{-6}) \implies \mathbf{\varphi(12 A_2) \ge 0{,}019524219}$.
   - **Régime sur-seuil en opposition de phase ($N_{\mathrm{roots}} \ge 96$, $w_k < 0$, 21 réseaux de $8 A_3$ à $D_{24}$) — Plafond uniforme certifié Arb :**
     Comme $w_k < 0$, tout zéro dans $\mathrm{Re}\,s > 12$ exige $|\mathrm{Im}\,\mathrm{Log}\,\zeta(s - 11)| \ge \pi - \arcsin(0{,}00668) \approx 3{,}1349$, or $|\mathrm{Im}\,\mathrm{Log}\,\zeta(\sigma - 11 + it)| \le \log\zeta(\sigma - 11)$. Arb 256 bits certifie $\log\zeta(1{,}045) \approx 3{,}1276 < 3{,}1349$, d'où **$\mathbf{0 < \varphi(L_k) < 0{,}045}$** uniformément pour les 21 réseaux ($8 A_3 \dots D_{24}$), expliquant pourquoi leurs premiers zéros résident à des hauteurs astronomiques ($t \gg 10^{100}$) inaccessibles à un balayage naïf.

---

## 3. Vecteur à 4 Composantes $(\varphi, \delta, \kappa, G)$ et « Möbius de Frustration » $\mu_L$ (`QB-03`)

Conformément aux §4, §4 bis et §4 ter, les définitions ont été gelées dans [`prereg/QC-BRIDGE-1.json`](../prereg/QC-BRIDGE-1.json) avant calcul, et le vecteur à 4 composantes est conservé tel quel (aucune agrégation en un scalaire artificiel) :

| Réseau $L$ | Dim $d$ | $\varphi(L)$ (Epstein) | Défaut d'Euler $\delta_{256}(L)$ | Défaut de Möbius $\mu_{\mathrm{def},256}(L)$ | Courbure $\kappa(L)$ *(indicative §7)* | Moment de Voronoï $G(L)$ (Conway–Sloane, Tier L) |
|---|---|---|---|---|---|---|
| **$\mathbb{Z}$** | $1$ | $-\frac{1}{4}$ *(GRH)* | `0` (exact) | `0` (exact) | `0.473658` | $\frac{1}{12} \approx 0{,}083333$ *(exact, CS82)* |
| **$A_2$** | $2$ | $-\frac{1}{2}$ *(GRH)* | **`0`** (`Fraction` exact) | **`0`** (`\mu = [1,0,-1,-1,0,0,...]`) | `1.071879` *($t_0 = 1/\sqrt{3}$)* | $\frac{5}{36\sqrt{3}} \approx 0{,}080188$ *(exact, CS82)* |
| **$D_4$** | $4$ | $-\frac{1}{2}$ *(GRH)* | **`0`** (`Fraction` exact) | **`0`** (`\mu = [1,-1,-4,0,-6,4,...]`) | `2.559313` *($t_0 = 1/\sqrt{2}$)* | $\frac{13}{120\sqrt{2}} \approx 0{,}076603$ *(exact, CS82)* |
| **$E_8$** | $8$ | $-\frac{1}{2}$ *(GRH)* | **`0`** (`Fraction` exact) | **`0`** (`\mu = [1,-9,-28,8,-126,252,...]`) | `6.982113` | $\frac{929}{12960} \approx 0{,}071682$ *(exact, CS82)* |
| **$24 A_1$** *(Niemeier)* | $24$ | $\ge 0{,}366223$ *(Arb)* | **`> 0`** (exact) | **`> 0`** (exact) | `39.232636` | *(non tabulé CS84)* |
| **$12 A_2$** *(Niemeier)* | $24$ | $\ge 0{,}019524$ *(Arb)* | **`> 0`** (exact) | **`> 0`** (exact) | `38.187704` | *(non tabulé CS84)* |
| **21 Niemeier ($8A_3..D_{24}$)** | $24$ | $\in (0,\, 0{,}045)$ | **`> 0` sur les 21** ($\ge 3{,}6 \times 10^{24}$) | **`> 0` sur les 21** ($\ge 1{,}06 \times 10^{25}$) | `15.721684` à `37.188205` | *(non tabulé CS84)* |
| **Leech $\Lambda_{24}$** | $24$ | $\in [0{,}458999,\, 1{,}411070]$ | Non-unitaire ($a(1)=0$) ; défaut impair `(3,5)` $= 9{,}88 \times 10^{10} > 0$ | **Non inversible** (`leech_non_unit_dirichlet_ring`) | `41.471774` | $0{,}065771 \pm 0{,}000007$ *(Monte-Carlo, CS84 / SPLAG Table 2.3)* |

- **Observation structurelle sur §4 bis ($\Lambda_{24}$ dans l'anneau de Dirichlet) :** Pour Leech, $a_{\Lambda_{24}}(1) = \frac{65520}{691}(\sigma_{11}(1) - \tau(1)) = 0$ (annulation exacte de la couche de norme $2$). Le théorème Lean 4 [`leech_non_unit_dirichlet_ring`](../lean/CatCircuits/FrustrationBridgePruning.lean#L105-L109) prouve qu'aucune suite $\mu$ ne peut vérifier $(a_{\Lambda_{24}} \star \mu)(1) = 1$, tandis que les **23 réseaux de Niemeier à racines** ont $\hat{a}(1) = 1$ avec un inverse de Dirichlet rationnel exact **strictement non multiplicatif** sur les 23 cas (`NC-QB-03` validé sans exception).
- **Limites mesurées côté compression (§4 ter & §4 quater) :** L'ordre décroissant de $G(L)$ sur la table à 10 réseaux ($\mathbb{Z} > A_2 > A_3^\ast > D_4 > E_6^\ast > E_7^\ast > E_8 > K_{12} > \Lambda_{16} > \Lambda_{24}$) suit monotone la dimension $d$ et n'établit aucun lien causal avec $\varphi(L)$ (puisque $G(\Lambda_{24}) < G(E_8)$ alors que $\varphi(\Lambda_{24}) > 0 > \varphi(E_8)$). Conformément au §4 ter, les résultats négatifs mesurés dans `HiveMind` (rapports E10/E11 : échec à débit apparié 2 bits, réfutation de $A_2$ sur le cache KV de trois modèles) sont intégralement maintenus, et le codec « Möbius par miroirs » (§4 quater) demeure une expérience de pensée **Tier C** sans implémentation revendiquée.

---

## 4. Applications Quantiques Directes : Élagage Certifié sans Faux Rejet (`QC1-P4` / `QC3`) et Regroupement $s \cdot E_8$ (`QC4` / `QC2-W3`)

### 4.1 Élagage certifié en deux étages sans faux rejet (§4 quinquies & §4 septies — `QB-04`)

1. **Résultats au noyau Lean 4 :**
   - [`certified_equality_prune_sound`](../lean/CatCircuits/FrustrationBridgePruning.lean#L152-L162) & [`valid_branch_never_pruned_equality`](../lean/CatCircuits/FrustrationBridgePruning.lean#L165-L174) : si $|\hat{H} - H| \le \varepsilon$, écarter uniquement lorsque $|\hat{H} - E_0| > \varepsilon$ ne rejette jamais une branche valide ($H = E_0$).
   - [`certified_floor_prune_sound`](../lean/CatCircuits/FrustrationBridgePruning.lean#L178-L186) : jonction directe avec les planchers énergétiques d'Anderson [`A2TriangleBracket.lean`](../lean/CatCircuits/A2TriangleBracket.lean) et [`floor_callback.py`](../solvers/qiskit_floor_callback/floor_callback.py) (`QC1-P4`) — si $|\hat{H} - H| \le \varepsilon$ et $\hat{H} + \varepsilon < E_{\mathrm{floor}}$, alors $H < E_{\mathrm{floor}}$ (branche non physique certifiée).
   - [`two_stage_exact_then_surrogate_zero_false_rejections`](../lean/CatCircuits/FrustrationBridgePruning.lean#L195-L204) : formalise l'architecture §4 septies (Étage 1 : loi de conservation discrète exacte testée sans apprentissage ; Étage 2 : filtre surrogate certifié par boules Arb).
2. **Résultats numériques & contrôles négatifs (`NC-QB-04`) :**
   - *Oscillateur harmonique rationnel exact (`20 000` branches, $\varepsilon = 9/50$)* : **`91,18 %`** des branches écartées sans calcul complet (`18 235 / 20 000`), **`0` faux rejet** sur les `1 075` branches valides ; le contrôle négatif $\varepsilon/10$ provoque **`1 075` faux rejets**.
   - *Élagage quantique à 2 étages sur dimère frustré de 2 triangles $A_2$ (`6` qubits, `4 000` branches, plancher dual d'Anderson certifié $E_{\mathrm{floor}} = -2{,}0$, secteur conservé $U(1)$ de poids de Hamming $3$, $\varepsilon = 0{,}22$ en boules Arb)* : l'Étage 1 (conservation exacte $U(1)$) élimine `1 200` branches hors secteur et l'Étage 2 (boules Arb contre $E_{\mathrm{floor}} = -2{,}0$) élimine `1 929` branches excitées ou sous-plancher (**`78,23 %` d'élagage total, `0` faux rejet** sur les `400` états fondamentaux valides ; contrôle négatif $\varepsilon/10 \implies$ **`358` faux rejets**).
   - *Limite honnête (§4 quinquies)* : le résultat repose intégralement sur la certification analytique ou par intervalles de $\varepsilon$ (bruit de tirs borné, norme opérateur d'un hamiltonien tronqué ou loi de conservation exacte). Pour un réseau de neurones libre non borné, $\varepsilon$ hors distribution reste ouvert.

### 4.2 Regroupement de trajectoires par cellule de Voronoï $s \cdot E_8$ (§4 sexies — `QB-04`)

1. **Résultats au noyau Lean 4 :** [`lipschitz_cell_trajectory_bound`](../lean/CatCircuits/FrustrationBridgePruning.lean#L228-L248) prouve $q^t d_t \le p^t (2s)$ à tout horizon $t \in \mathbb{N}$ pour $L = p/q$, et [`cptp_contractive_cell_trajectory_bound`](../lean/CatCircuits/FrustrationBridgePruning.lean#L252-L259) prouve $d_t \le 2s$ sans croissance exponentielle pour tout canal quantique CPTP contractif ($L \le 1$).
2. **Banc couplé au décodeur `Astrolabe-QEC` $E_8$ (`3 000` paires 8D par régime, $s = 0{,}25 \implies 2s = 0{,}50$) :**
   - Dynamiques $\tanh(W x)$ ($L \in \{0{,}9,\, 1{,}0,\, 1{,}6\}$, $t \le 6$) : **`0` violation** (`ratio max observé / borne` $\in [0{,}723,\, 0{,}728]$).
   - Canal quantique dissipatif de Lindblad CPTP sur vecteur de Bloch 8D d'un qutrit $\mathrm{SU}(3)$ ($L = e^{-\gamma \Delta t} \approx 0{,}9231 < 1$) : **`0` violation** de $2s$ ni de $L^t \cdot 2s$.
   - Contrôle négatif dilatant linéaire `NC-QB-05` ($x \mapsto W x$, $\|W\|_2 = 1{,}6$, fausse annonce $L = 1{,}0$) : **`15 216` violations détectées** (`0` violation contre la vraie borne $1{,}6^t \cdot 2s$).
   - *Limite honnête (§4 sexies)* : ce résultat découle directement du rayon de recouvrement $R_{\mathrm{cov}}(E_8) = 1$ et de la contractivité CPTP / constante de Lipschitz ; il ne démontre **strictement rien** sur la dynamique interne d'un LLM dont la constante de Lipschitz est inconnue.

---

## 5. Garde-fous Épistémiques du §6 et du §7 (Maintenus sans Exception)

1. **Lecture Alpöge / Sutherland / JoseBrox (§6 — Tier C, lecture uniquement) :** L'interprétation de $\varphi(\Lambda_{24}) > 0$ comme obstruction à un unique Frobenius global (décomposition $E_{12} - \frac{65520}{691}\Delta$ en deux structures d'Euler) demeure une **grille de lecture heuristique Tier C**. Aucun résultat de `QC-BRIDGE-1` ne dépend de la notion non publiée de « chtouca absolu » ni du dépôt de reconstitution cyclotomique/Habiro.
2. **Statut de $\kappa(L)$ et de la nouveauté (§7) :** La courbure auto-duale $\kappa(L) = F_L''(0)/F_L(0)$ dépend du paramétrage $\tau = \tau_0 e^u$ et n'est jamais présentée comme un théorème intrinsèque. Rien dans ce module n'a été relu par des pairs externes ; les propositions de tiers (`A`, `B`, `N`) restent soumises à la porte humaine **`H-TIER`**.
