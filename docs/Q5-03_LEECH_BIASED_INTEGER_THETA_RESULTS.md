# Q5-03 — Leech : bruit biaisé, version entière sur treillis, borne thêta, décodeur indépendant

SocrateAI Lab — piste Astrolabe-QEC Λ24. Produit par un agent producteur (Antigravity) ; **non vérifié par un agent distinct** ; aucun palier promu. Tous les résultats : *proposed tier N (Monte-Carlo, RTL) / B (borne Arb) — awaiting H-TIER*.

Pré-enregistrement : [`prereg/QC-W19-Q5-LEECH-DECODER-BIASED-THETA-V25.json`](../prereg/QC-W19-Q5-LEECH-DECODER-BIASED-THETA-V25.json), tag local `prereg/qc-w19`. Code : [`solvers/leech_decoder/`](../solvers/leech_decoder/).

> **Limite de portée.** Le « bruit biaisé » est un modèle gaussien anisotrope abstrait (σ_hi = σ·η^{1/4} sur un ensemble S de coordonnées, σ_lo = σ·η^{-1/4} ailleurs, σ = moyenne géométrique). Ce n'est **pas** un canal de qubit de chat validé. Le résultat ne dit rien d'un code GKP/chat réel.

## Verdicts sur les prédictions figées

| Id | Prédiction | Résultat | Verdict |
|---|---|---|---|
| P5-1 | Réplication isotrope ±0,15 dB | Leech−E8³ 1,37 dB ; E8³−ℤ²⁴ 1,87 dB (Q5-02 : 1,36 / 1,95) | confirmée |
| P5-2 | Gain Leech−E8³ à η=64 inférieur d'au moins 0,30 dB à celui de η=1 | **Il augmente** : 2,54 dB (S=pair) et 2,96 dB (S=premiers 12) contre 1,37 dB | **réfutée** |
| P5-3 | Gain Leech sur E8³ > 0 pour tout η | 1,37 → 2,48 → 2,53 → 2,54 dB (S=pair) ; 2,93 → 2,99 → 2,96 (S=premiers) | confirmée |
| P5-4 | Décodeur adapté bat le décodeur euclidien d'au moins 0,5 dB (Leech, η=64) | 0,32 dB (pair) et 0,24 dB (premiers) | **réfutée** |
| P5-5 | Entier exhaustif = entier treillis (coût) ; vecteurs flottant = entier ≥ 99,5 % | Coûts : 0 écart sur 100 000. Vecteurs flottant/entier : 6,47 % de différences à σ=3 (bruit très élevé) ; ≤ 0,5 % à σ=0,6 (test `p5_parity_integer_paths`, 3000 tirages) | coût : confirmée ; vecteurs : **réfutée à σ=3**, confirmée à σ=0,6 |
| P5-6 | Treillis ≤ 6000 add/compare par bloc | 57 264 (deux cosets), 28 632 par coset | **réfutée** (facteur ≈ 10 au-dessus) |
| P5-7 | Borne thêta ≥ chaque estimation MC | σ certifié (P ≤ 10⁻³) ≤ σ MC pour les trois réseaux (voir ci-dessous) | confirmée |
| P5-8 | Décodeur indépendant = Rust sur 20 000 entrées | 0 écart, 0 égalité de coût (sha256 des entrées dans `out_independent_q502b.json`) | confirmée |

Contrôles négatifs : Golay permuté → les vecteurs minimaux ne sont plus décodés (`nc1_…`), σ→0 → 0 erreur. Le contrôle « coefficient N₄ décalé de 1 » prévu dans la lecture initiale **n'a pas été exécuté**.

## 1. Gain à 10⁻³ par bloc de 24 dimensions (Tier N)

`out_gain_biased.json`, graine 20261218, 30 000 à 60 000 tirages par point, 5 points σ par courbe, ajustement log-log pondéré. Incertitude statistique ≈ 0,01 à 0,03 dB. Gain exprimé à moyenne géométrique σ fixée.

| η | S | Leech−E8³ (dB) | E8³−ℤ²⁴ (dB) | Leech−ℤ²⁴ (dB) |
|---|---|---|---|---|
| 1 | — | 1,37 | 1,87 | 3,24 |
| 4 | pair | 2,48 | 2,40 | 4,87 |
| 16 | pair | 2,53 | 2,40 | 4,93 |
| 64 | pair | 2,54 | 2,39 | 4,93 |
| 4 | premiers 12 | 2,93 | 1,91 | 4,84 |
| 16 | premiers 12 | 2,99 | 1,90 | 4,89 |
| 64 | premiers 12 | 2,96 | 1,94 | 4,89 |

**Lecture.** Dans ce modèle abstrait, l'avance de Leech sur E8³ ne fond pas : elle double environ dès η=4 puis sature. Une partie de l'effet vient sans doute de ce que les trois blocs E8 sont alignés sur des index consécutifs alors que le code de Golay mélange les 24 coordonnées (non testé : pas d'expérience qui sépare cette explication d'une autre). Les gains sur ℤ²⁴ augmentent aussi, car l'anisotropie dégrade surtout ℤ²⁴ à σ géométrique fixé. Le décodeur E8 pondéré est exact (arrondi par coordonnée indépendant du poids, correction de parité par le coût pondéré minimal) ; le décodeur Leech pondéré est vérifié égal à l'exhaustif pondéré par test.

## 2. Treillis, version entière, coût (Tier N)

- Décodeur : Viterbi sur treillis minimal du code de Golay avec un bit de parité, ordre de coordonnées trouvé par recuit simulé (`order.json`) : 512 états maximum, 3580 arêtes. **Écart déclaré : ce n'est pas Vardy–Be'ery.**
- Arithmétique : virgule fixe Q=16, table de carrés, aucune multiplication.
- Opérations : 57 264 add/compare par bloc (28 632 par coset), contre 589 824 pour l'exhaustif (8192 classes). Gain d'un facteur ≈ 10, mais loin de la prédiction P5-6.
- Logiciel : 165,5 µs par décodage (entier, treillis, un cœur), contre 226 µs pour le C exhaustif de Q5-02 (matériel différent, comparaison indicative). **Cible FPGA 500 ns non atteinte.**
- Référence « version C » demandée : `leech.c` n'est pas dans le dépôt. La référence de parité est le décodeur exhaustif Rust (flottant) ; le décodeur indépendant Python (§4) fournit le second chemin.

## 3. Borne thêta certifiée (Tier B, `theta_bound_arb.py`)

Borne de l'union sur les vecteurs minimaux de chaque classe de norme, coefficients exacts (E8³ = E4³ ; Leech par σ₁₁ et τ de Ramanujan), queue bornée analytiquement (Deligne, Γ(12,z) fermée), arithmétique Arb. ℤ²⁴ est exact.

| Réseau | σ certifié (P ≤ 10⁻³) | σ MC à 10⁻³ | Écart relatif |
|---|---|---|---|
| Leech | 0,17449 | 0,17811 | 2,1 % |
| E8³ | 0,15086 | 0,15205 | 0,8 % |
| ℤ²⁴ | 0,12201 (exact) | 0,12264 | 0,5 % |

Gains certifiés sur ℤ²⁴ (bornes inférieures) : Leech ≥ 3,107 dB, E8³ ≥ 1,843 dB, à comparer aux 3,24 et 1,87 dB mesurés. Une borne de l'union majore l'erreur du décodeur à maximum de vraisemblance ; les décodeurs utilisés ici sont exacts (égaux à l'exhaustif), donc la comparaison est licite. Cette borne ne couvre que le cas isotrope.

## 4. Décodeur indépendant Q5-02b (Tier N)

[`independent_decoder.py`](../solvers/leech_decoder/independent_decoder.py) : Python/numpy, polynôme réciproque du Golay (exposants {0,1,5,6,7,9,11}, coordonnées remises dans l'ordre), énumération exhaustive des 4096 mots, sans treillis. 0 écart sur 20 000 entrées de `dump --seed 777`. La même description du réseau (classes mod 4, parité mod 8) est utilisée des deux côtés : un défaut dans cette description ne serait pas détecté (voir tests `P1` : les 196 560 vecteurs minimaux sont de norme 32 et appartiennent au réseau, ce qui couvre une partie du risque). **Un agent vérificateur distinct reste requis (Règle 2).**

## 5. RTL partiel et latence (Q5-04, Tier N, partiel)

[`rtl/leech_trellis_stage.v`](../solvers/leech_decoder/rtl/leech_trellis_stage.v) : **une seule section** du treillis (4 consultations de table de carrés + voies add-compare-select 24 bits), sans contrôle ni traceback, étiquettes d'arêtes en entrée. Pas un décodeur complet ; non comparé au modèle logiciel.

- 512 voies (taille maximale du treillis) : Yosys → 81 136 LUT4, 18 456 CCU2C, 12 848 bascules, 6 blocs mémoire, **0 DSP**. Le placement-routage nextpnr (ECP5-85k) n'a pas abouti dans la limite de 900 s : **aucune fréquence mesurée à 512 voies**. Une section occupe à elle seule la quasi-totalité d'un ECP5-85k (84 k LUT).
- 32 voies : 5107 LUT4, 848 bascules, 0 DSP ; nextpnr : **57,2 MHz** (échec à l'objectif 100 MHz ; 48,7 MHz avant routage), soit ≈ 17,5 ns par section.
- Extrapolation (**Tier C, non mesurée**) : 24 sections en pipeline à ≈ 17,5 ns donneraient ≈ 420 ns de latence, mais cela suppose 24 sections de 512 voies, soit ≈ 24 FPGA de cette taille, et ignore la hausse du fan-out de la table de branches avec le nombre de voies. **Aucune latence sub-microseconde n'est démontrée.**

## Suite proposée
1. Vérification indépendante par un agent distinct (rejeu `cargo test`, Arb, décodeur Python).
2. Contrôle négatif « N₄ décalé » sur le script thêta.
3. Test de la cause de l'avance de Leech sous biais (permutation des coordonnées de S par rapport aux blocs E8).
4. Algorithme Vardy–Be'ery ou treillis plus compact avant tout RTL complet ; modèle de bruit dérivé d'un canal de chat documenté (source arXiv exacte requise).
