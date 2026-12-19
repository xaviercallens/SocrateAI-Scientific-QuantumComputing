# Q5-02 — Décodeur de référence du réseau de Leech : résultats

SocrateAI Lab — dépôt QuantumComputing, piste Astrolabe-QEC Λ24
Produit par Claude (Anthropic) pour X. Callens ; **non vérifié par un tiers ; aucun palier promu** (`proposed tier N — awaiting review`).
Date : 18 décembre 2026, 22 h. Étude destinée à une version ultérieure (non rattachée à `v2.4.0`).

- Pré-enregistrement : `PREREG_Q5.md`, sha256 `11eced86…6701`, figé avant le code.
- Code : `leech.c` (C, flottant), sha256 `c33a1cd3…f055`.
- Données : `mc_all.txt`, sha256 `2918f969…2ed3`.
- Les artefacts et empreintes complètes sont à verser avec l'archive ; ils ne sont **pas rejoués dans ce dépôt** à ce jour.

## Ce qui a été fait
Le décodeur au plus proche point du réseau de Leech est écrit en C, avec deux bases de comparaison : E8³ et ℤ²⁴. Le réseau est construit à partir du code de Golay étendu [24, 12, 8], dont la distribution des poids est vérifiée : 1, 759, 2576, 759, 1. Le décodeur parcourt les 2 × 4096 classes. Dans chacune, il arrondit coordonnée par coordonnée, puis corrige la parité par la coordonnée la moins chère. Les 196 560 vecteurs minimaux sont tous engendrés par la construction (97 152 + 1 104 + 98 304), tous de norme 32.

## Verdict sur les prédictions figées
| Prédiction | Résultat | Verdict |
|---|---|---|
| P1 : 196 560 vecteurs minimaux bruités, décodés exactement | 0 erreur sur 196 560 | confirmée |
| P2 : sorties dans le réseau (test exact en entiers) | 0 hors du réseau sur 100 000 | confirmée |
| P3 : aucune sortie améliorable par un vecteur minimal | 0 sur 2 000 | confirmée |
| NC1 : code de Golay permuté → P1 doit échouer | 195 232 erreurs sur 196 560 | contrôle réussi |
| NC2 : σ → 0 → 0 erreur | 0 sur 1 000 | contrôle réussi |
| P4a : gain de Leech sur E8³ ≥ 1,5 dB à P = 10⁻³ | 1,36 dB | **réfutée** |
| P4b : gain de E8³ sur ℤ²⁴ entre 2,0 et 3,0 dB | 1,95 dB | **réfutée de justesse** |

Mesure : bruit gaussien isotrope, réseaux normalisés à un volume de maille 1, erreur par bloc de 24 dimensions, 100 000 tirages par valeur de σ. σ pour une probabilité d'erreur par bloc de 10⁻³ :

| Réseau | σ à 10⁻³ | Gain sur ℤ²⁴ |
|---|---|---|
| ℤ²⁴ | 0,1217 | référence |
| E8³ | 0,1523 | 1,95 dB |
| Leech | 0,1781 | 3,31 dB |

Incertitude statistique : environ ±0,05 dB (Poisson, 60 à 280 erreurs par point d'interpolation).

## Lecture
Le décodeur est correct sur tous les tests figés, et le contrôle négatif fait échouer un code cassé. Le gain réel à 10⁻³ est nettement sous les gains nominaux (3,01 dB pour E8, 6,02 dB pour Leech). Hypothèse (Tier C) : à taux d'erreur modéré, le très grand nombre de voisins de Leech (196 560) consomme une partie du gain ; la prédiction ne l'avait pas assez pris en compte. Leech reste le meilleur des trois, avec 1,36 dB de plus que E8 au même taux d'erreur, et l'écart devrait croître à taux plus bas (à vérifier en Q5-02b).

Cette mesure porte sur un canal gaussien classique. Elle n'évalue pas encore un code GKP sur Leech avec un modèle de bruit de qubits.

**Coût.** 226 µs par décodage en C sur un cœur, par recherche exhaustive des 8192 classes, très loin de la cible FPGA de 500 ns. Suite naturelle : un algorithme de la famille Vardy–Be'ery (de l'ordre de quelques milliers d'opérations), puis une version entière sans multiplieur avec table de carrés, comme pour E8.

## Suite (tours suivants, chacun pré-enregistré)
- **Q5-02b** : comparer à un décodeur indépendant écrit par une autre famille de modèles ; vérifier P4 à 10⁻⁴ et 10⁻⁵.
- **Q5-03** : version entière sans multiplieur, avec preuve Lean d'optimalité.
- **Q5-04** : RTL et latence mesurée.
- **Piste 2** : borne certifiée par la fonction thêta, à comparer aux courbes Monte-Carlo.
- Avant chaque tour, chercher d'abord dans l'article du dépôt et dans la littérature si la quantité est déjà connue (leçon LL-20).

> Portes : tout démarrage de VM cloud reste soumis à `H-GCP`, toute publication externe à `H-EXT` / `H-PUB`, toute implémentation `solvers/astrolabe_qec/` à `H-GO-3`.
