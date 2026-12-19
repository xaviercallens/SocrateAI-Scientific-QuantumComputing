# QC-W21 — Modèles de bruit communs, parité Rust↔RTL, shard à contre-exemples et vérificateur de fuite

Produit par l'agent producteur ; **non vérifié par un agent distinct** ; aucun palier promu (*proposed tier N — awaiting H-TIER*). Pré-enregistrement : `prereg/QC-W21-NOISE-MODELS-LEAKAGE-RTLPARITY.json` (rédigé **après** une première exécution exploratoire des scripts, écart à la Règle 5 déclaré dans le fichier ; hypothèses fixées par le backlog W20).

| Hyp. | Énoncé | Résultat | Verdict |
|---|---|---|---|
| H1 | Copie Python du modèle arXiv:2302.06639 = Rust `logical_error_rate_2023` (1e-12) | 4 tests verts sur une grille de 120 points ; contrôle négatif (mauvais seuil) détecté | confirmée |
| H2 | Formule du harnais Wave-10 s'écarte de plus de 10 % | écart vérifié à d=5, α²=8, κ1/κ2=1e-4 (test) | confirmée |
| H3 | Rust = RTL pour \|y\| ≤ 4096, divergence possible vers 2¹⁴–2¹⁵ | 1 687/1 687 en plage ; 300 vecteurs aléatoires par borne jusqu'à 16 383 et vecteurs de demi-fenêtres opposées jusqu'à 9 000 : 0 écart ; **EDGE (≈ 2¹⁴–2¹⁵) : 299/307 écarts** | confirmée |
| H4 | 32 tâches : chosen passe, rejected échoue (exécution) | 32/32 ; deux mutants équivalents rejetés par l'oracle pendant la construction | confirmée |
| H5 | Similarité normalisée < 0,85 vs validation/test_ext/OOD | **Shard W21 : 0,553 (confirmée).** Autres shards : q1_cpu_bootstrap 0,977 et wave4 0,851 (**dépassement signalé**, voir ci-dessous) ; planchers val 24 ≥ 16, test_ext 24 ≥ 16 | partielle |

## Détails
- **Modèles de bruit** : [`solvers/cat_noise_models/`](../solvers/cat_noise_models/) (module Python, `calibration_profiles.json` où 5 profils κ1/κ2 sur 6 sont marqués `UNSOURCED`, tests). Le modèle de référence est celui du Rust. Le choix de la bonne formule pour chaque usage reste une décision du propriétaire (LL-36) : les variantes divergentes sont reproduites, pas remplacées.
- **Parité RTL** : [`parity_rust_rtl_w20.py`](../solvers/astrolabe_qec/rtl/parity_rust_rtl_w20.py) + exemple Rust `dump_vectors`. **Limite du banc existant** : le testbench lit les valeurs attendues dans des registres de 16 bits ; un attendu Rust à 32 bits est donc tronqué modulo 2¹⁶ avant comparaison, ce qui masque les débordements purs. Seules les divergences non linéaires (arrondi, valeur absolue) apparaissent. Précondition proposée : \|y\| ≤ 4096 (vérifiée), au-delà non démontrée.
- **Shard** : `shards/wave21_hardneg_cpu.jsonl` (32 tâches Python : retenue rare 8, syndrome de Hamming 8, repli de fenêtre 8, trame de Pauli après CZ 8), scellé SHA-256 dans `.sha256.json`. Entraînement uniquement, non fusionné dans le corpus ni utilisé pour un entraînement.
- **Vérificateur de fuite** : [`independent_leakage_w21.py`](../solvers/quantumlm_loop/independent_leakage_w21.py) (AST normalisé, identifiants renommés, Jaccard sur 4-grammes ; `difflib` uniquement si Jaccard ≥ 0,5, heuristique de vitesse déclarée). **Le dépassement du shard `q1_cpu_bootstrap` (0,977) est un artefact probable de la métrique** : la paire est composée de deux constructeurs de circuits courts, différents (`imag_ghz3` et `cy_gadget`), dont la structure AST est presque identique. Ce n'est pas la preuve d'une fuite sémantique, mais le contrôle `difflib < 0,85` sur texte brut des producteurs ne détectait pas cela non plus. Sur ces snippets courts, la métrique est dominée par la structure ; elle doit être complétée (appels de portes comme tokens) avant d'être utilisée comme porte. La similarité interne du shard W21 est de 1,0 par construction (frères d'une même famille) : à ne pas mélanger entre train et val.

## Non fait
Évaluation sur ≥ 5 graines scellées ETH25/kickmix ; étiquettes de palier par carte dans le README/la démo ; test de fumée de la démo en CI ; vérification indépendante par un agent distinct.
