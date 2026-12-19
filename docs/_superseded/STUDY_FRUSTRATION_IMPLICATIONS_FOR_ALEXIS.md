# Étude — À quoi servent les découvertes de papa ? (vulgarisation pour Alexis + implications)

> **Statut** : étude de cadrage pour intégration dans une version ultérieure (non rattachée à `v2.4.0`). Aucun tier promu.
> **Tier de l'ensemble** : texte de vulgarisation = **C** (images, hypothèses). Les faits cités sont renvoyés à leurs tiers ci-dessous.
> **Porte** : proposition `proposed tier C (awaiting review)` ; toute publication publique reste soumise à `H-PUB`.

## 1. Pour Alexis (version à lire à voix haute)

**À quoi ça peut servir ? D'abord à comprendre.** Mais regarde où ces empilements apparaissent déjà.

- **Ton téléphone.** Une photo voyage avec du bruit, comme quand on parle dans une pièce où tout le monde crie. Les empilements parfaits servent à ranger les messages pour qu'on les comprenne même abîmés. Celui à 24 dimensions (le réseau de Leech) est cousin d'un code utilisé pour envoyer des images depuis des sondes spatiales.
- **Les cristaux.** Le sel, la neige, les métaux s'empilent aussi. Papa regarde pourquoi la nature choisit un empilement plutôt qu'un autre : ça pourrait un jour aider à inventer de nouveaux matériaux.
- **Plus tard, peut-être,** mieux comprendre la forme de l'univers. Ça, c'est encore un rêve à vérifier. Les grands progrès commencent par quelqu'un de curieux qui vérifie très soigneusement.

### Le principe : la nature essaie d'optimiser, la géométrie la frustre, et elle y arrive quand même
Trois amis se disputent et chacun veut s'asseoir loin des deux autres. Sur une ligne, facile. Autour d'une table triangulaire, impossible : quelqu'un est toujours trop près de quelqu'un. C'est la **frustration**. La nature veut le meilleur rangement, la forme de l'espace l'en empêche, et elle trouve un **compromis malin** : sur un ballon de foot, on ajoute 12 pentagones aux hexagones et ça ferme la boule.

### Jeu d'imagination : des matériaux du futur (ce n'est pas la réalité)
- **Quasi-cristaux** : rangés parfaitement sans jamais se répéter (prix Nobel 2011, Shechtman) — réel.
- **Aimants frustrés** pour stocker de l'information, **matériaux qui changent de forme** — pistes imaginées.
- **Fusée plus légère** : nids d'abeille mieux choisis, coque aussi solide avec moins de matière (imaginé).
- **Bouclier spatial** qui disperse chaleur et rayons comme une foule absorbe une poussée (imaginé).
- **La chaussette d'Alexis** : des cristaux à petites cages, les zéolithes, piègent déjà les molécules qui sentent mauvais ; chauffés au soleil, ils les libèrent. Idée réelle côté matériaux ; l'effet « dualité » d'un tissu imprimé en 3D reste à tester (voir le document Drive « Tissu imprimé 3D anti-odeurs »).

## 2. Implications pour le programme (adultes)

| Piste | Lien avec nos résultats | Statut honnête |
|---|---|---|
| Correction d'erreurs / qubits de chat | Réseaux autoduaux (E8, Leech) comme codes GKP ; qubit de chat : inversions de bit supprimées, reste surtout la phase, donc décodage souple quasi classique | Décodeur Leech de référence (C, flottant) : décodage exact des vecteurs minimaux et contrôle négatif conforme ; **deux prédictions chiffrées réfutées** (gain Leech vs E8 de 1,36 dB mesuré, < 1,5 dB prédit ; 226 µs par décodage, loin de 500 ns). Tier N, rapporté par une session externe, **non rejoué dans ce dépôt** |
| Taux d'erreur certifiés | Probabilité d'échec GKP écrite avec la fonction thêta du réseau, encadrable en arithmétique de boules | Piste (Tier C) |
| Bruit biaisé | Le point autodual est stationnaire, pas forcément optimal ; refaire la mesure avec un vrai bruit de qubit de chat | À figer avant mesure |
| Matériaux | Zéros « rebelles » de zêta de cristaux (diamant, sel chargé) | Calculs flottants, certifiés pour 6 zéros par une autre méthode (Tier B, rapporté) ; lien avec une propriété mesurable = **hypothèse** |
| Biologie | Frustration des protéines (Wolynes) ; capsides de virus : 12 pentamères, T = h²+hk+k² = norme dans A2 | Connu de la littérature ; test à pré-enregistrer |

## 3. Garde-fous
- Aucune affirmation d'avantage quantique ; aucun résultat de matériau n'est validé expérimentalement.
- Les résultats « maths » et « cristaux » cités proviennent d'autres dépôts/sessions et doivent être **recités avec leurs sources** avant intégration (Règle 4).
- Les prédictions réfutées (décodeur Leech) restent publiées telles quelles.
- Prochaine intégration proposée : prereg `QC5-*` (décodeur Leech en Rust, parité bit à bit avec la référence C, bruit de qubit de chat) — soumise à `H-GO-3`.
