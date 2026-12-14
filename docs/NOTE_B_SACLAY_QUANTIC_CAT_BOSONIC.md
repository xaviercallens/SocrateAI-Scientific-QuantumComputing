# Note Technique B — Optimisation Dual-Scale Minimax, Obstruction Symplectique GKP 6D Certifiée Arb & Trajectoires `DiSLOU` Schur Certifiées

**Destinataires scientifiques visés (diffusion soumise à la porte humaine `H-EXT` / `H-PUB`) :**
- **Inria QUANTIC / ENS / École Polytechnique (IP Paris) / Quantum-Saclay** (Mazyar Mirrahimi, Jérémie Guillaud, Christophe Vuillot, Anthony Leverrier, Filippo Vicentini)
- **Équipes Théorie, Architecture & Logiciel d'Alice & Bob** (`anb-estimator`, `DiSLOUTrajectories.jl`, architectures LDPC-cat / Elevator)

**Statut épistémique global (strictement balisé par chantier, conformément à [`AGENTS.md`](../AGENTS.md)) :**
- **Chantier W1 (`solvers/cat_minimax/`)** : **`proposed tier N (awaiting H-TIER)`** (solveur Rust minimax continu reproduisant 13 points publiés 2025–2026 à $\le 0,09\,\%$).
- **Chantier W2-A (`solvers/bosonic_lattices/arb_symplectic_gkp.py`, `Q2-11`)** : **`proposed tier B (awaiting H-TIER)`** (certificat en arithmétique de boules `python-flint` Arb 256 bits + constante de Bergé–Martinet $\gamma_6' = \sqrt{8/3}$ publiée par Poor & Yuen 2006).
- **Chantier W2-B (`Q2-12`, `Q2-13`)** : **`proposed tier N/L (awaiting H-TIER)`** (recherche minimax symplectique sur l'espace de Siegel $\mathbb{H}_3$ et étude de diaphonie finie-$N$ $A_2$ vs $\mathbb{Z}^2$ avec contrôle négatif d'anisotropie CPW).
- **Chantier W3 (`solvers/dislou_schur/`)** : **`proposed tier B (awaiting H-TIER)`** (encadrements de premier passage en arithmétique de boules MPFR 400 bits à arrondi dirigé & borne dissipative de Duhamel–Schur) + **`proposed tier N/L (awaiting H-TIER)`** (prototype Julia 1.11.4 hybride Diagonal/Schur ordonné & mise à l'échelle Krylov-Schur / Quantics-MPO).

---

## 1. Optimisation Dual-Scale Minimax $\Phi_{\mathrm{chip}}(\Lambda)$ pour les architectures Cat Qubits (`W1`)

Un cat qubit stabilisé à deux photons présente un compromis d'échelle asymétrique en fonction du nombre moyen de photons $\bar{n} = |\alpha|^2$ (sans involution exacte $\alpha \leftrightarrow 1/\alpha$, contrairement aux réseaux GKP symplectiques ; voir garde-fou `LL-03`) :
$$p_X(\bar{n}) \simeq c_X (\kappa_1/\kappa_2)^\beta \bar{n}^\gamma e^{-2\bar{n}} + p_X^{\mathrm{sat}}, \qquad p_Z(\bar{n}) \simeq (\kappa_1/\kappa_2)\,\bar{n}\,T_{\mathrm{cycle}}.$$

Dans [`solvers/cat_minimax/`](../solvers/cat_minimax/), nous étendons le modèle de [`Alice-Bob-SW/anb-estimator`](https://github.com/Alice-Bob-SW/anb-estimator) (commit `6700dc40`) par :
1. Un paramétrage physique continu $(\kappa_1/\kappa_2, p_X^{\mathrm{sat}}, \bar{n})$ couvrant aussi bien le régime expérimental *Helium 2* (`arXiv:2610.00643`, $T_X \in [44\text{ min}, 252\text{ min}]$) que le régime asymptotique $T_X \sim 100\text{ ans}$.
2. Trois familles de codes externes implémentées sous interface commune : répétition 1D + *Toffoli magic-state factory*, **LDPC-cat cellulaire 2D** (`arXiv:2401.09541`, 160 qubits logiques sur 758 cat qubits physiques) et **Elevator Codes** (`arXiv:2601.10786`, RSA-2048 sous $50\,000$ qubits à $T_X \approx 1,3\text{ h}$).
3. La minimisation du **regret logarithmique minimax d'architecture** sur toute la fenêtre d'incertitude matérielle $\Lambda_{\mathrm{hw}}$ :
   $$\Phi_{\mathrm{chip}}(\Lambda_{\mathrm{hw}}) = \inf_{a \in \mathcal{A}} \sup_{\lambda \in \Lambda_{\mathrm{hw}}} \ln\!\frac{Q_{\mathrm{phys}}(a, \lambda)}{\inf_{a' \in \mathcal{A}} Q_{\mathrm{phys}}(a', \lambda)}.$$
   Alors qu'une architecture de répétition dimensionnée pour $T_X = 100\text{ ans}$ (`22 593` qubits sur RSA-2048) devient infaisable sous le seuil de bit-flip dès que $p_X^{\mathrm{sat}} \ge 10^{-8}$, la conception minimax sélectionne un code concaténé Elevator robuste plafonnant l'empreinte RSA-2048 autour de `44 920` qubits sur l'ensemble de la fenêtre $p_X^{\mathrm{sat}} \in [10^{-11}, 10^{-7}]$.

---

## 2. Obstruction symplectique certifiée en dimension 6 (3 modes GKP) et diaphonie 2D (`W2`)

### 2.1 Certificat Arb $\Phi_6^{\mathrm{amb,Sp}}([1/40, 40]) \ge t_6 > 0,484 > 0$ (`Q2-11`, `proposed tier B`)
Dans l'espace des phases $\mathbb{R}^{2m}$ de $m$ modes bosoniques ($d = 2m$ toujours pair), un code GKP encodant un qumode logique correspond à un réseau symplectiquement autodual $L_0 \in \mathcal{L}_{2m}^{\mathrm{Sp}}$ ($L_0^\perp = J L_0^* = L_0$, $\det L_0 = 1$).
- Pour $m \in \{1, 2, 4\}$ ($d \in \{2, 4, 8\}$), les réseaux les plus denses connus ($A_2$, $D_4$, $E_8$) admettent une structure symplectiquement autoduale ($\Phi_2^{\mathrm{amb,Sp}} = \Phi_8^{\mathrm{amb,Sp}} = 0$).
- Pour **$m = 3$ modes ($d = 6$)**, le réseau unimodulaire optimal $E_6^{(1)} = 3^{-1/12} E_6$ possède un nombre de contact $72 \neq 54 = \tau((E_6^{(1)})^*)$ et n'appartient donc pas à $\mathcal{L}_6^{\mathrm{Sp}}$.
- Comme $J \in O(6)$ est orthogonale, tout $L_0 \in \mathcal{L}_6^{\mathrm{Sp}}$ est euclidiennement isodual ($L_0^* = -J L_0$), de sorte que sa norme carrée minimale vérifie $\mu(L_0) \le \gamma_6' = \sqrt{8/3}$ (**Poor & Yuen, *Bull. London Math. Soc.* 38(6):913–924, 2006, Theorem 2.4**). La paire antipodale minimale $\pm v_0 \in L_0 \setminus \{0\}$ impose $\Theta_{L_0}(\alpha) - 1 \ge 2 \exp(-\pi \alpha \sqrt{8/3})$ pour tout $\alpha > 0$.
- En évaluant $\Theta_{E_6^{(1)}}(40) - 1$ en arithmétique de boules 256 bits (`python-flint` Arb) avec borne analytique fermée d'intégrale sphérique d'empilement sur les couches externes ([`arb_symplectic_gkp.py`](../solvers/bosonic_lattices/arb_symplectic_gkp.py)), nous certifions inconditionnellement sur **tout** $\mathcal{L}_6^{\mathrm{Sp}}$ :
  $$\Phi_6^{\mathrm{amb,Sp}}([1/40, 40]) \ge \ln\!\frac{2\exp(-40\pi\sqrt{8/3})}{\Theta_{E_6^{(1)}}(40) - 1} \ge t_6 > 0,484 > 0.$$
- Sur le demi-espace supérieur de Siegel $\mathbb{H}_3$ (12 paramètres réels $Z = X + i Y \in \mathbb{H}_3$, $\|B^\top J B - J\|_\infty < 10^{-15}$), l'optimisation minimax (`Q2-12`) identifie un réseau symplectique couplé $\Lambda_{\mathrm{Sp},6}^\star$ réduisant significativement le regret dual-scale sur $[1/4, 4]$ et l'indicateur d'erreur gaussienne $\sigma \in [0,15;\,0,60]$ par rapport à $\mathbb{Z}^6$ et $A_2^{\oplus 3}$.

### 2.2 Diaphonie 2D finie-$N$ ($A_2$ vs $\mathbb{Z}^2$) et frontière d'anisotropie CPW (`Q2-13`, `proposed tier N`)
Sur des puces finies de $N \in \{64, 256, 758, 2000\}$ résonateurs à densité surfacique constante ([`crosstalk_2d_chip.py`](../solvers/bosonic_lattices/crosstalk_2d_chip.py)) :
- Pour les couplages isotropes **verticaux flip-chip** $1/r^3$, **évanescents** $e^{-r/\xi}$ et **Bessel 2D** $K_0(r/\xi)$, l'implantation triangulaire $A_2$ abaisse systématiquement la diaphonie totale de cœur ainsi que le couplage parasite maximal entre plus proches voisins ($\ge 25,8\,\%$ de baisse du pic voisin dès $a/\xi = 4$ et $\ge 28,8\,\%$ sur la somme totale à $a/\xi = 10$ pour $N = 758$), tout en offrant la coordinence physique $6$ compatible avec les graphes de parité LDPC-cat cellulaires (`arXiv:2401.09541`).
- **Frontière de validité obligatoire (`LL-04`) :** le contrôle négatif sur dipôles coplanaires CPW alignés dans le plan, $V_{\mathrm{CPW}}(\mathbf{r}) = (1 - 3\cos^2(\theta - \phi))/r^3$, met en évidence l'inversion de signe et la non-monotonie angulaire ; l'avantage $A_2$ est explicitement restreint aux géométries verticales flip-chip / 3D-coaxiales et aux modes évanescents écrantés.

---

## 3. Propagation Hybride Schur Ordonnée & Premier Passage Certifié pour `DiSLOUTrajectories.jl` (`W3`)

Dans [`Alice-Bob-SW/DiSLOUTrajectories.jl`](https://github.com/Alice-Bob-SW/DiSLOUTrajectories.jl) (`arXiv:2610.36067`, commit `01860e59`), la couche II diagonalise $H_{\mathrm{eff}} = H - \frac{i}{2}\sum_\mu C_\mu^\dagger C_\mu = V \Lambda V^{-1}$ (échouant par `ArgumentError` ou perte de précision en $O(\kappa_2(V)^2 \varepsilon_{\mathrm{mach}})$ près d'un point exceptionnel non-hermitien) et la recherche de saut $s(t) = u$ s'appuie sur `_clamp01` avec marge heuristique `(16N+8)*eps(Float64)`.

Le module Julia 1.11.4 [`solvers/dislou_schur/`](../solvers/dislou_schur/) apporte trois briques complémentaires :
1. **Propagateur hybride `:diagonal` / `:ordered_schur` (`Q2-08`)** : conserve la voie diagonale rapide lorsque $\kappa_1(V) < 10^4$ (surcoût mesuré $< 5\,\%$) et bascule automatiquement sur une factorisation de Schur complexe réordonnée par taux de décroissance croissants $\gamma_j = -2\operatorname{Im} T_{jj}$ (`ordschur!`, métrique exactement orthonormée $G = U^\dagger U = I$, défaut d'unitarité $< 10^{-14}$) dès que $\kappa_1(V) \ge 10^4$ ou sur un bloc de Jordan défectif exact ($\kappa_1(V) = \infty$, erreur relative $< 10^{-13}$ là où la diagonalisation naïve échoue).
2. **Borne dissipative de Duhamel–Schur & solveur de premier passage `:certified` (`Q2-09`)** :
   - Grâce à l'orthonormalité $U_1^\dagger U_1 = I_m$ et à $K = \sum_\mu C_\mu^\dagger C_\mu \succeq 0$, l'abscisse numérique du bloc réduit $-i T_{11}$ reste négative ou nulle ($\|e^{-i T_{11} s}\|_2 \le 1$), supprimant toute amplification par $\kappa_2(V)$ et fournissant une borne de troncature Layer-III non triviale ($< 0,25$) sur le modèle publié de chat à 2 modes désaccordés (§5.2, $d = 60 \to m = 20$).
   - `certified_first_passage` encadre rigoureusement $s(t^*) = u$ dans des intervalles `Float64` à arrondi dirigé `[t_lo, t_hi]` certifiés en arithmétique de boules MPFR 400 bits sur 100 % des seuils rares testés $u \in [10^{-15}, 1 - 10^{-15}]$ (largeur $< 10^{-12}$).
3. **Passage à l'échelle $|\alpha|^2 \in \{10, 20, 30\}$ (`Q2-10`)** : caractérisation du croisement mémoire/temps entre Schur dense $O(d^3)$, sous-espace de Krylov-Schur partiel $O(\mathrm{nnz}\cdot m + d m^2)$ et compression Quantics-MPO (`arXiv:2605.27515`, empreinte mémoire $< 25\,\%$ dès $d = 256$).

---

## 4. Reproduction en une commande

```bash
# W1 — Solveur Rust Dual-Scale Minimax :
cd solvers/cat_minimax && cargo test --release && cd ../..

# W2 — Certificat Arb 6D GKP, Siegel H_3 & diaphonie 2D :
pytest -q solvers/bosonic_lattices/test_bosonic_lattices.py

# W3 — Module Julia 1.11.4 DislouSchur :
julia --project=solvers/dislou_schur solvers/dislou_schur/test/runtests.jl

# QC1-P4 / Q2-14 — Callback Qiskit 2.6 plancher d'énergie & patch local #81 :
pytest -q solvers/qiskit_floor_callback/test_floor_callback.py
```
